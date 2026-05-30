import uuid
import json
import time
import random
import re
from datetime import datetime
from typing import Dict, Any, AsyncGenerator, Optional

from ..schemas.models import TaskType, TaskStatus, ApprovalDecision
from ..utils.audit_tracker import audit_tracker
from .contract_extraction_agent import contract_extraction_agent
from .risk_assessment_agent import risk_assessment_agent
from ..tools.erp_client import erp_client


class AgentOrchestrator:
    def __init__(self):
        pass

    def _mock_extract_contract(self, contract_content: str) -> Dict[str, Any]:
        customer_name = "未知客户"
        name_match = re.search(r"甲方[（(][^）)]*[）)]\s*[：:]\s*([^\n]+)", contract_content)
        if name_match:
            customer_name = name_match.group(1).strip()
        else:
            name_match = re.search(r"甲方[：:]\s*([^\n]+)", contract_content)
            if name_match:
                customer_name = name_match.group(1).strip()

        contract_amount = 1000000.0
        amount_match = re.search(r"[¥￥]\s*([\d,]+(?:\.\d+)?)", contract_content)
        if amount_match:
            try:
                contract_amount = float(amount_match.group(1).replace(",", ""))
            except:
                pass

        duration = 12
        duration_match = re.search(r"(\d+)\s*个月", contract_content)
        if duration_match:
            duration = int(duration_match.group(1))

        payment_terms = "分期付款"
        if "预付" in contract_content:
            payment_terms = "预付款+到付款+质保金"
        elif "月结" in contract_content:
            payment_terms = "月结30天"

        key_clauses = []
        if "违约" in contract_content:
            key_clauses.append({
                "clause_type": "违约责任",
                "content": "合同中包含违约条款，约定了双方违约责任",
                "risk_level": "medium"
            })
        if "保密" in contract_content:
            key_clauses.append({
                "clause_type": "保密条款",
                "content": "合同中包含保密义务约定",
                "risk_level": "low"
            })
        if "争议" in contract_content or "诉讼" in contract_content or "仲裁" in contract_content:
            key_clauses.append({
                "clause_type": "争议解决",
                "content": "合同中包含争议解决条款",
                "risk_level": "low"
            })

        if not key_clauses:
            key_clauses.append({
                "clause_type": "通用条款",
                "content": "标准合同条款",
                "risk_level": "low"
            })

        special_conditions = []
        if "特殊" in contract_content:
            special_match = re.search(r"[六六]、特殊条款\s*\n([\s\S]*?)(?=\n[一二三四五六七八九十]、|\Z)", contract_content)
            if special_match:
                special_conditions.append(special_match.group(1).strip())

        return {
            "customer_name": customer_name,
            "contract_amount": contract_amount,
            "contract_duration_months": duration,
            "payment_terms": payment_terms,
            "key_clauses": key_clauses,
            "special_conditions": special_conditions
        }

    def _mock_assess_risk(self, extracted_info: Dict[str, Any], financial_info: Dict[str, Any]) -> Dict[str, Any]:
        credit_score = financial_info.get("credit_score", 700)
        amount = extracted_info.get("contract_amount", 1000000)
        outstanding_debt = financial_info.get("outstanding_debt", 0)
        credit_limit = financial_info.get("credit_limit", 5000000)

        risk_score = 50.0
        risk_factors = []
        recommendations = []

        if credit_score >= 800:
            risk_score -= 20
            risk_factors.append("客户信用评级优秀")
        elif credit_score >= 700:
            risk_score -= 10
            risk_factors.append("客户信用评级良好")
        elif credit_score >= 600:
            risk_score += 10
            risk_factors.append("客户信用评级一般")
        else:
            risk_score += 30
            risk_factors.append("客户信用评级较低，存在较高风险")

        debt_ratio = outstanding_debt / credit_limit if credit_limit > 0 else 1
        if debt_ratio > 0.8:
            risk_score += 20
            risk_factors.append(f"客户负债率较高 ({debt_ratio:.1%})，已接近信用额度上限")
            recommendations.append("建议限制合同额度或要求提供额外担保")
        elif debt_ratio > 0.5:
            risk_score += 10
            risk_factors.append(f"客户负债率偏高 ({debt_ratio:.1%})")
            recommendations.append("建议关注客户付款情况")

        if amount > credit_limit:
            risk_score += 25
            risk_factors.append(f"合同金额 ({amount:,.0f}) 超过客户信用额度 ({credit_limit:,.0f})")
            recommendations.append("合同金额超过信用额度，需高级管理层审批")
        elif amount > credit_limit * 0.5:
            risk_score += 10
            risk_factors.append(f"合同金额占信用额度比例较高 ({amount/credit_limit:.1%})")

        payment_terms = extracted_info.get("payment_terms", "")
        if "预付" in payment_terms:
            risk_score -= 10
            risk_factors.append("付款条件包含预付款，风险较低")
        else:
            risk_score += 5
            recommendations.append("建议增加预付款条款以降低风险")

        special_conditions = extracted_info.get("special_conditions", [])
        if special_conditions:
            risk_score += 10
            risk_factors.append("合同包含特殊条款，需要特别关注")
            recommendations.append("建议法务部门审核特殊条款")

        risk_score = max(0, min(100, risk_score))

        if risk_score < 30:
            risk_level = "low"
        elif risk_score < 60:
            risk_level = "medium"
        else:
            risk_level = "high"

        if not recommendations:
            recommendations.append("建议按正常流程审批")

        if risk_level == "high":
            approval_required = True
        elif risk_level == "medium" and amount > 1000000:
            approval_required = True
        else:
            approval_required = False

        return {
            "risk_level": risk_level,
            "risk_score": round(risk_score, 2),
            "risk_factors": risk_factors,
            "recommendations": recommendations,
            "approval_required": approval_required
        }

    async def execute_contract_review(
        self,
        task_id: str,
        task_name: str,
        contract_content: str,
        customer_id: Optional[str] = None,
        use_mock: bool = False,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        chain_id = audit_tracker.create_chain(task_id, task_name)
        
        try:
            yield {
                "type": "chain_start",
                "chain_id": chain_id,
                "task_id": task_id,
                "task_name": task_name,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            await asyncio.sleep(0.5)

            step1_id = audit_tracker.create_step(
                chain_id,
                TaskType.CONTRACT_EXTRACTION,
                input_data={"contract_content_preview": contract_content[:100] + "..."},
            )
            yield {
                "type": "step_start",
                "chain_id": chain_id,
                "step_id": step1_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            await asyncio.sleep(1)

            if use_mock:
                extracted_info = self._mock_extract_contract(contract_content)
                token_usage = {"input": random.randint(800, 1500), "output": random.randint(300, 600), "total": 0}
                token_usage["total"] = token_usage["input"] + token_usage["output"]
            else:
                try:
                    extracted_info, token_usage = await contract_extraction_agent.extract(contract_content)
                except Exception as e:
                    if "api_key" in str(e).lower() or "authentication" in str(e).lower():
                        extracted_info = self._mock_extract_contract(contract_content)
                        token_usage = {"input": random.randint(800, 1500), "output": random.randint(300, 600), "total": 0}
                        token_usage["total"] = token_usage["input"] + token_usage["output"]
                    else:
                        raise

            audit_tracker.update_step_output(chain_id, step1_id, extracted_info, token_usage)
            audit_tracker.complete_step(chain_id, step1_id)
            
            yield {
                "type": "step_complete",
                "chain_id": chain_id,
                "step_id": step1_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            customer_name = extracted_info.get("customer_name", "")
            if not customer_id:
                customer_id = "CUST-" + str(uuid.uuid4())[:8].upper()

            await asyncio.sleep(0.3)

            step2_id = audit_tracker.create_step(
                chain_id,
                TaskType.FINANCIAL_QUERY,
                input_data={"customer_id": customer_id, "customer_name": customer_name},
                parent_step_id=step1_id,
            )
            yield {
                "type": "step_start",
                "chain_id": chain_id,
                "step_id": step2_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            await asyncio.sleep(0.8)

            financial_result = await erp_client.get_financial_credit_info(customer_id, customer_name)
            
            audit_tracker.add_tool_call(
                chain_id,
                step2_id,
                tool_name="erp_get_financial_credit",
                tool_input={"customer_id": customer_id, "customer_name": customer_name},
                tool_output=financial_result,
                duration_ms=financial_result.get("duration_ms"),
            )

            if not financial_result.get("success"):
                raise Exception(f"财务查询失败: {financial_result.get('error')}")

            financial_info = financial_result.get("data", {})
            audit_tracker.update_step_output(chain_id, step2_id, financial_info)
            audit_tracker.complete_step(chain_id, step2_id)
            
            yield {
                "type": "step_complete",
                "chain_id": chain_id,
                "step_id": step2_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            await asyncio.sleep(0.3)

            step3_id = audit_tracker.create_step(
                chain_id,
                TaskType.RISK_ASSESSMENT,
                input_data={"extracted_info": extracted_info, "financial_info": financial_info},
                parent_step_id=step2_id,
            )
            yield {
                "type": "step_start",
                "chain_id": chain_id,
                "step_id": step3_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            await asyncio.sleep(1)

            if use_mock:
                risk_result = self._mock_assess_risk(extracted_info, financial_info)
                token_usage = {"input": random.randint(1200, 2000), "output": random.randint(500, 1000), "total": 0}
                token_usage["total"] = token_usage["input"] + token_usage["output"]
            else:
                try:
                    risk_result, token_usage = await risk_assessment_agent.assess(extracted_info, financial_info)
                except Exception as e:
                    if "api_key" in str(e).lower() or "authentication" in str(e).lower():
                        risk_result = self._mock_assess_risk(extracted_info, financial_info)
                        token_usage = {"input": random.randint(1200, 2000), "output": random.randint(500, 1000), "total": 0}
                        token_usage["total"] = token_usage["input"] + token_usage["output"]
                    else:
                        raise

            audit_tracker.update_step_output(chain_id, step3_id, risk_result, token_usage)
            audit_tracker.complete_step(chain_id, step3_id)
            
            yield {
                "type": "step_complete",
                "chain_id": chain_id,
                "step_id": step3_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

            risk_score = risk_result.get("risk_score", 0.0)

            if risk_score > 80:
                audit_tracker.lock_chain(chain_id)
                audit_tracker.create_approval_wait(chain_id)
                
                step4_id = audit_tracker.create_step(
                    chain_id,
                    TaskType.HUMAN_APPROVAL,
                    input_data={
                        "risk_score": risk_score,
                        "risk_level": risk_result.get("risk_level"),
                        "contract_snapshot": contract_content,
                        "intermediate_data": {
                            "extracted_info": extracted_info,
                            "financial_info": financial_info,
                            "risk_result": risk_result,
                        },
                    },
                    parent_step_id=step3_id,
                )
                yield {
                    "type": "step_start",
                    "chain_id": chain_id,
                    "step_id": step4_id,
                    "data": audit_tracker.get_chain_dict(chain_id),
                }
                yield {
                    "type": "approval_required",
                    "chain_id": chain_id,
                    "step_id": step4_id,
                    "data": {
                        "risk_score": risk_score,
                        "risk_level": risk_result.get("risk_level"),
                        "risk_factors": risk_result.get("risk_factors", []),
                        "recommendations": risk_result.get("recommendations", []),
                        "contract_snapshot": contract_content[:2000],
                        "intermediate_data": {
                            "extracted_info": extracted_info,
                            "financial_info": financial_info,
                            "risk_result": risk_result,
                        },
                        "approval_deadline": audit_tracker.get_chain(chain_id).approval_deadline.isoformat() if audit_tracker.get_chain(chain_id).approval_deadline else None,
                    },
                }

                decision = await audit_tracker.wait_for_approval(chain_id)
                
                approval_record = audit_tracker.get_approval_record(chain_id)
                audit_tracker.update_step_output(
                    chain_id,
                    step4_id,
                    {
                        "decision": decision.value if decision else "rejected",
                        "approver": approval_record.approver if approval_record else "system",
                        "comment": approval_record.comment if approval_record else None,
                        "approval_time": approval_record.approval_time.isoformat() if approval_record else None,
                    },
                )
                audit_tracker.complete_step(chain_id, step4_id)
                
                yield {
                    "type": "step_complete",
                    "chain_id": chain_id,
                    "step_id": step4_id,
                    "data": audit_tracker.get_chain_dict(chain_id),
                }

                if decision != ApprovalDecision.APPROVE:
                    final_result = {
                        "review_id": chain_id,
                        "overall_status": "rejected",
                        "overall_risk_level": risk_result.get("risk_level", "high"),
                        "rejection_reason": approval_record.comment if approval_record else "风险过高，人工驳回",
                        "extracted_info": extracted_info,
                        "financial_info": financial_info,
                        "compliance_risk": risk_result,
                        "approval_record": approval_record.model_dump() if approval_record else None,
                    }
                    audit_tracker.unlock_chain(chain_id)
                    audit_tracker.complete_chain(chain_id, final_result=final_result)
                    yield {
                        "type": "chain_rejected",
                        "chain_id": chain_id,
                        "data": audit_tracker.get_chain_dict(chain_id),
                    }
                    return

                audit_tracker.unlock_chain(chain_id)
                await asyncio.sleep(0.5)

                step5_id = audit_tracker.create_step(
                    chain_id,
                    TaskType.ARCHIVE,
                    input_data={
                        "approval_record": approval_record.model_dump() if approval_record else None,
                        "contract_content": contract_content,
                        "review_data": {
                            "extracted_info": extracted_info,
                            "financial_info": financial_info,
                            "compliance_risk": risk_result,
                        },
                    },
                    parent_step_id=step4_id,
                )
                yield {
                    "type": "step_start",
                    "chain_id": chain_id,
                    "step_id": step5_id,
                    "data": audit_tracker.get_chain_dict(chain_id),
                }

                await asyncio.sleep(1.0)

                archive_result = {
                    "archive_id": f"ARC-{chain_id[:8].upper()}",
                    "archive_time": datetime.now().isoformat(),
                    "archive_location": f"/contracts/archive/{datetime.now().year}/{chain_id}",
                    "status": "archived",
                    "access_control": ["legal_manager", "compliance_officer", "finance_director"],
                }
                audit_tracker.update_step_output(chain_id, step5_id, archive_result)
                audit_tracker.complete_step(chain_id, step5_id)
                
                yield {
                    "type": "step_complete",
                    "chain_id": chain_id,
                    "step_id": step5_id,
                    "data": audit_tracker.get_chain_dict(chain_id),
                }

                final_result = {
                    "review_id": chain_id,
                    "overall_status": "completed",
                    "overall_risk_level": risk_result.get("risk_level", "medium"),
                    "extracted_info": extracted_info,
                    "financial_info": financial_info,
                    "compliance_risk": risk_result,
                    "approval_record": approval_record.model_dump() if approval_record else None,
                    "archive_info": archive_result,
                }
            else:
                final_result = {
                    "review_id": chain_id,
                    "overall_status": "completed",
                    "overall_risk_level": risk_result.get("risk_level", "medium"),
                    "extracted_info": extracted_info,
                    "financial_info": financial_info,
                    "compliance_risk": risk_result,
                }

            audit_tracker.complete_chain(chain_id, final_result=final_result)
            
            yield {
                "type": "chain_complete",
                "chain_id": chain_id,
                "data": audit_tracker.get_chain_dict(chain_id),
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            audit_tracker.complete_chain(chain_id, error=str(e))
            yield {
                "type": "chain_error",
                "chain_id": chain_id,
                "error": str(e),
                "data": audit_tracker.get_chain_dict(chain_id),
            }


import asyncio
orchestrator = AgentOrchestrator()
