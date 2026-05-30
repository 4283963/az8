import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict

from ..schemas.models import (
    ExecutionChain,
    ExecutionStep,
    TaskStatus,
    TaskType,
    ApprovalRecord,
    ApprovalDecision,
)


class AuditTracker:
    def __init__(self):
        self.chains: Dict[str, ExecutionChain] = {}
        self.approvals: Dict[str, ApprovalRecord] = {}
        self.waiting_approvals: Dict[str, asyncio.Event] = {}
        self.current_step_id: Optional[str] = None
        self.token_usage_buffer: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"input": 0, "output": 0, "total": 0}
        )

    def create_chain(self, task_id: str, task_name: str) -> str:
        chain_id = str(uuid.uuid4())
        chain = ExecutionChain(
            chain_id=chain_id,
            task_id=task_id,
            task_name=task_name,
            status=TaskStatus.RUNNING,
            start_time=datetime.now(),
            steps=[],
        )
        self.chains[chain_id] = chain
        return chain_id

    def create_step(
        self,
        chain_id: str,
        task_type: TaskType,
        input_data: Optional[Dict[str, Any]] = None,
        parent_step_id: Optional[str] = None,
    ) -> str:
        step_id = str(uuid.uuid4())
        step = ExecutionStep(
            step_id=step_id,
            task_type=task_type,
            status=TaskStatus.RUNNING,
            start_time=datetime.now(),
            input_data=input_data,
            parent_step_id=parent_step_id,
        )
        
        if chain_id in self.chains:
            self.chains[chain_id].steps.append(step)
        
        if parent_step_id and chain_id in self.chains:
            for s in self.chains[chain_id].steps:
                if s.step_id == parent_step_id:
                    s.child_steps.append(step_id)
                    break
        
        self.current_step_id = step_id
        return step_id

    def update_step_output(
        self,
        chain_id: str,
        step_id: str,
        output_data: Dict[str, Any],
        token_usage: Optional[Dict[str, int]] = None,
    ):
        if chain_id not in self.chains:
            return
        
        for step in self.chains[chain_id].steps:
            if step.step_id == step_id:
                step.output_data = output_data
                if token_usage:
                    step.token_usage = token_usage
                    self.chains[chain_id].total_token_usage["input"] += token_usage.get("input", 0)
                    self.chains[chain_id].total_token_usage["output"] += token_usage.get("output", 0)
                    self.chains[chain_id].total_token_usage["total"] += token_usage.get("total", 0)
                break

    def add_tool_call(
        self,
        chain_id: str,
        step_id: str,
        tool_name: str,
        tool_input: Dict[str, Any],
        tool_output: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
    ):
        if chain_id not in self.chains:
            return
        
        for step in self.chains[chain_id].steps:
            if step.step_id == step_id:
                step.tool_calls.append({
                    "tool_name": tool_name,
                    "input": tool_input,
                    "output": tool_output,
                    "duration_ms": duration_ms,
                    "timestamp": datetime.now().isoformat(),
                })
                break

    def complete_step(self, chain_id: str, step_id: str, error_message: Optional[str] = None):
        if chain_id not in self.chains:
            return
        
        for step in self.chains[chain_id].steps:
            if step.step_id == step_id:
                step.end_time = datetime.now()
                step.status = TaskStatus.FAILED if error_message else TaskStatus.COMPLETED
                step.error_message = error_message
                break

    def complete_chain(self, chain_id: str, final_result: Optional[Dict[str, Any]] = None, error: Optional[str] = None):
        if chain_id not in self.chains:
            return
        
        chain = self.chains[chain_id]
        chain.end_time = datetime.now()
        chain.status = TaskStatus.FAILED if error else TaskStatus.COMPLETED
        chain.final_result = final_result
        
        if error:
            for step in reversed(chain.steps):
                if step.status == TaskStatus.RUNNING:
                    step.status = TaskStatus.FAILED
                    step.error_message = error
                    step.end_time = datetime.now()
                    break

    def get_chain(self, chain_id: str) -> Optional[ExecutionChain]:
        return self.chains.get(chain_id)

    def get_chain_dict(self, chain_id: str) -> Optional[Dict[str, Any]]:
        chain = self.get_chain(chain_id)
        if chain:
            return self._chain_to_dict(chain)
        return None

    def _step_to_dict(self, step: ExecutionStep) -> Dict[str, Any]:
        return {
            "step_id": step.step_id,
            "task_type": step.task_type.value,
            "status": step.status.value,
            "start_time": step.start_time.isoformat() if step.start_time else None,
            "end_time": step.end_time.isoformat() if step.end_time else None,
            "input_data": step.input_data,
            "output_data": step.output_data,
            "token_usage": step.token_usage,
            "tool_calls": step.tool_calls,
            "error_message": step.error_message,
            "parent_step_id": step.parent_step_id,
            "child_steps": step.child_steps,
        }

    def lock_chain(self, chain_id: str) -> bool:
        if chain_id not in self.chains:
            return False
        chain = self.chains[chain_id]
        chain.is_locked = True
        chain.locked_at = datetime.now()
        chain.status = TaskStatus.WAITING_APPROVAL
        chain.approval_deadline = datetime.now() + timedelta(hours=24)
        return True

    def unlock_chain(self, chain_id: str) -> bool:
        if chain_id not in self.chains:
            return False
        chain = self.chains[chain_id]
        chain.is_locked = False
        return True

    def create_approval_wait(self, chain_id: str):
        if chain_id not in self.waiting_approvals:
            self.waiting_approvals[chain_id] = asyncio.Event()
        self.waiting_approvals[chain_id].clear()

    async def wait_for_approval(self, chain_id: str, timeout: int = 86400) -> Optional[ApprovalDecision]:
        if chain_id not in self.waiting_approvals:
            return None
        try:
            await asyncio.wait_for(self.waiting_approvals[chain_id].wait(), timeout=timeout)
            approval = self.approvals.get(chain_id)
            return approval.decision if approval else None
        except asyncio.TimeoutError:
            return ApprovalDecision.REJECT

    def resolve_approval(
        self,
        chain_id: str,
        decision: ApprovalDecision,
        approver: str,
        comment: Optional[str] = None,
        contract_snapshot: Optional[Dict[str, Any]] = None,
        intermediate_data: Optional[Dict[str, Any]] = None,
    ) -> Optional[ApprovalRecord]:
        if chain_id not in self.chains:
            return None
        
        chain = self.chains[chain_id]
        risk_score = 0.0
        
        for step in chain.steps:
            if step.task_type == TaskType.RISK_ASSESSMENT and step.output_data:
                risk_score = step.output_data.get("risk_score", 0.0)
                break
        
        approval = ApprovalRecord(
            approval_id=str(uuid.uuid4()),
            chain_id=chain_id,
            decision=decision,
            approver=approver,
            comment=comment,
            risk_score_at_approval=risk_score,
            approval_time=datetime.now(),
            contract_snapshot=contract_snapshot or {},
            intermediate_data=intermediate_data or {},
        )
        
        self.approvals[chain_id] = approval
        chain.approval_record = approval
        
        if decision == ApprovalDecision.APPROVE:
            chain.status = TaskStatus.APPROVED
        else:
            chain.status = TaskStatus.REJECTED
        
        if chain_id in self.waiting_approvals:
            self.waiting_approvals[chain_id].set()
        
        return approval

    def is_chain_waiting_approval(self, chain_id: str) -> bool:
        if chain_id not in self.chains:
            return False
        return self.chains[chain_id].status == TaskStatus.WAITING_APPROVAL

    def get_approval_record(self, chain_id: str) -> Optional[ApprovalRecord]:
        return self.approvals.get(chain_id)

    def _chain_to_dict(self, chain: ExecutionChain) -> Dict[str, Any]:
        return {
            "chain_id": chain.chain_id,
            "task_id": chain.task_id,
            "task_name": chain.task_name,
            "status": chain.status.value,
            "start_time": chain.start_time.isoformat(),
            "end_time": chain.end_time.isoformat() if chain.end_time else None,
            "steps": [self._step_to_dict(s) for s in chain.steps],
            "total_token_usage": chain.total_token_usage,
            "final_result": chain.final_result,
            "is_locked": chain.is_locked,
            "locked_at": chain.locked_at.isoformat() if chain.locked_at else None,
            "approval_deadline": chain.approval_deadline.isoformat() if chain.approval_deadline else None,
            "approval_record": chain.approval_record.model_dump() if chain.approval_record else None,
        }

    def get_all_chains(self) -> List[Dict[str, Any]]:
        return [self._chain_to_dict(c) for c in self.chains.values()]

    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        pending = []
        for chain in self.chains.values():
            if chain.status == TaskStatus.WAITING_APPROVAL:
                pending.append(self._chain_to_dict(chain))
        return pending


import asyncio
audit_tracker = AuditTracker()
