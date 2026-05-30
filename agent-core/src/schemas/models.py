from enum import Enum
from typing import List, Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    WAITING_APPROVAL = "waiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class TaskType(str, Enum):
    CONTRACT_EXTRACTION = "contract_extraction"
    FINANCIAL_QUERY = "financial_query"
    RISK_ASSESSMENT = "risk_assessment"
    HUMAN_APPROVAL = "human_approval"
    ARCHIVE = "archive"
    FINAL_REPORT = "final_report"


class ApprovalDecision(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"


class ApprovalRecord(BaseModel):
    approval_id: str
    chain_id: str
    decision: ApprovalDecision
    approver: str
    comment: Optional[str] = None
    risk_score_at_approval: float
    approval_time: datetime
    contract_snapshot: Dict[str, Any]
    intermediate_data: Dict[str, Any]


class ExecutionStep(BaseModel):
    step_id: str
    task_type: TaskType
    status: TaskStatus
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    token_usage: Dict[str, int] = Field(default_factory=lambda: {"input": 0, "output": 0, "total": 0})
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    error_message: Optional[str] = None
    parent_step_id: Optional[str] = None
    child_steps: List[str] = Field(default_factory=list)


class ContractClause(BaseModel):
    clause_type: str
    content: str
    risk_level: Optional[str] = None


class ExtractedContractInfo(BaseModel):
    customer_name: str
    contract_amount: float
    contract_duration_months: int
    payment_terms: str
    key_clauses: List[ContractClause]
    special_conditions: List[str]


class FinancialCreditInfo(BaseModel):
    customer_id: str
    credit_score: int
    credit_level: str
    outstanding_debt: float
    payment_history_score: float
    risk_indicators: List[str]
    last_audit_date: str


class ComplianceRisk(BaseModel):
    risk_level: str
    risk_score: float
    risk_factors: List[str]
    recommendations: List[str]
    approval_required: bool


class ContractReviewResult(BaseModel):
    review_id: str
    overall_status: str
    overall_risk_level: str
    extracted_info: ExtractedContractInfo
    financial_info: FinancialCreditInfo
    compliance_risk: ComplianceRisk


class ExecutionChain(BaseModel):
    chain_id: str
    task_id: str
    task_name: str
    status: TaskStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    steps: List[ExecutionStep]
    total_token_usage: Dict[str, int] = Field(default_factory=lambda: {"input": 0, "output": 0, "total": 0})
    final_result: Optional[Dict[str, Any]] = None
    approval_record: Optional[ApprovalRecord] = None
    is_locked: bool = False
    locked_at: Optional[datetime] = None
    approval_deadline: Optional[datetime] = None


class TaskRequest(BaseModel):
    task_id: str
    task_name: str
    contract_content: str
    customer_id: Optional[str] = None


class TaskResponse(BaseModel):
    chain_id: str
    status: TaskStatus
    message: str


class ApprovalRequest(BaseModel):
    chain_id: str
    decision: ApprovalDecision
    approver: str
    comment: Optional[str] = None


class ApprovalResponse(BaseModel):
    success: bool
    message: str
    chain_id: str
    decision: Optional[ApprovalDecision]
    approval_id: Optional[str] = None
