import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .schemas.models import (
    TaskRequest, TaskResponse, TaskStatus,
    ApprovalRequest, ApprovalResponse, TaskType,
)
from .agents.orchestrator import orchestrator
from .utils.audit_tracker import audit_tracker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Agent Core API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def safe_json_dumps(obj):
    try:
        return json.dumps(obj, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"JSON serialization error: {e}")
        return json.dumps({
            "type": "error",
            "message": f"数据序列化失败: {str(e)}"
        }, ensure_ascii=False)


async def safe_send_json(websocket: WebSocket, data: dict):
    try:
        json_str = safe_json_dumps(data)
        await websocket.send_text(json_str)
        logger.info(f"Sent message type: {data.get('type')}")
        return True
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected during send")
        return False
    except Exception as e:
        logger.error(f"Failed to send message: {e}")
        return False


@app.post("/api/tasks/submit", response_model=TaskResponse)
async def submit_task(request: TaskRequest):
    chain_id = audit_tracker.create_chain(request.task_id, request.task_name)
    return TaskResponse(
        chain_id=chain_id,
        status=TaskStatus.PENDING,
        message="任务已提交，请通过WebSocket监听执行状态",
    )


@app.websocket("/ws/execute")
async def websocket_execute(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection accepted")
    
    try:
        raw_data = await websocket.receive_text()
        logger.info(f"Received request: {raw_data[:100]}...")
        
        if not raw_data or not raw_data.strip():
            await safe_send_json(websocket, {
                "type": "error",
                "message": "请求数据为空",
            })
            return
        
        try:
            request_data = json.loads(raw_data)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            await safe_send_json(websocket, {
                "type": "error",
                "message": f"请求数据格式错误: {str(e)}",
            })
            return
        
        task_id = request_data.get("task_id")
        task_name = request_data.get("task_name", "合同审查任务")
        contract_content = request_data.get("contract_content")
        customer_id = request_data.get("customer_id")
        use_mock = request_data.get("use_mock", False)
        
        if not contract_content:
            await safe_send_json(websocket, {
                "type": "error",
                "message": "缺少合同内容",
            })
            return

        event_count = 0
        async for event in orchestrator.execute_contract_review(
            task_id=task_id,
            task_name=task_name,
            contract_content=contract_content,
            customer_id=customer_id,
            use_mock=use_mock,
        ):
            event_count += 1
            success = await safe_send_json(websocket, event)
            if not success:
                logger.warning(f"Failed to send event {event_count}, stopping")
                break
        
        logger.info(f"Execution completed, sent {event_count} events")

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected by client")
    except Exception as e:
        logger.exception(f"WebSocket execution error")
        await safe_send_json(websocket, {
            "type": "chain_error",
            "error": str(e),
            "data": None,
        })
    finally:
        try:
            await websocket.close()
            logger.info("WebSocket connection closed")
        except Exception:
            pass


@app.get("/api/chains")
async def get_all_chains():
    return JSONResponse(content={"chains": audit_tracker.get_all_chains()})


@app.get("/api/chains/{chain_id}")
async def get_chain(chain_id: str):
    chain_data = audit_tracker.get_chain_dict(chain_id)
    if not chain_data:
        return JSONResponse(
            status_code=404,
            content={"error": "Chain not found"},
        )
    return JSONResponse(content={"chain": chain_data})


@app.post("/api/approvals", response_model=ApprovalResponse)
async def submit_approval(request: ApprovalRequest):
    logger.info(f"Received approval: chain={request.chain_id}, decision={request.decision}, approver={request.approver}")
    
    if not audit_tracker.is_chain_waiting_approval(request.chain_id):
        return ApprovalResponse(
            success=False,
            message=f"该任务当前不处于待审批状态",
            chain_id=request.chain_id,
            decision=None,
        )
    
    chain = audit_tracker.get_chain(request.chain_id)
    contract_snapshot = {}
    intermediate_data = {}
    
    for step in chain.steps:
        if step.task_type == TaskType.HUMAN_APPROVAL and step.input_data:
            contract_snapshot = step.input_data.get("contract_snapshot", {})
            intermediate_data = step.input_data.get("intermediate_data", {})
            break
    
    approval_record = audit_tracker.resolve_approval(
        chain_id=request.chain_id,
        decision=request.decision,
        approver=request.approver,
        comment=request.comment,
        contract_snapshot=contract_snapshot,
        intermediate_data=intermediate_data,
    )
    
    if not approval_record:
        return ApprovalResponse(
            success=False,
            message="审批失败，请稍后重试",
            chain_id=request.chain_id,
            decision=None,
        )
    
    logger.info(f"Approval resolved: {request.chain_id} -> {request.decision} by {request.approver}")
    
    return ApprovalResponse(
        success=True,
        message=f"审批已提交: {request.decision.value}",
        chain_id=request.chain_id,
        decision=request.decision,
        approval_id=approval_record.approval_id,
    )


@app.get("/api/approvals/pending")
async def get_pending_approvals():
    return JSONResponse(content={"approvals": audit_tracker.get_pending_approvals()})


@app.get("/api/approvals/{chain_id}")
async def get_approval_status(chain_id: str):
    approval_record = audit_tracker.get_approval_record(chain_id)
    if not approval_record:
        chain = audit_tracker.get_chain(chain_id)
        if chain:
            return JSONResponse(content={
                "chain_id": chain_id,
                "is_waiting_approval": audit_tracker.is_chain_waiting_approval(chain_id),
                "approval_record": None,
                "chain_status": chain.status.value,
            })
        return JSONResponse(
            status_code=404,
            content={"error": "Chain not found"},
        )
    return JSONResponse(content={
        "chain_id": chain_id,
        "is_waiting_approval": audit_tracker.is_chain_waiting_approval(chain_id),
        "approval_record": approval_record.model_dump(),
    })


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "agent-core"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("AGENT_CORE_PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
