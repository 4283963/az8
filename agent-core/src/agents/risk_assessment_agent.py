import os
import json
from typing import Dict, Any, Tuple
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.callbacks import get_openai_callback

from ..schemas.models import ComplianceRisk


class RiskAssessmentAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview"),
            temperature=0,
        )
        self.parser = PydanticOutputParser(pydantic_object=ComplianceRisk)
        
        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "你是一名专业的合规风险评估专家。请根据合同条款和客户财务征信信息，"
                "评估该合同的合规风险等级，并提供具体的风险因素和建议。\n"
                "风险等级分为: low(低), medium(中), high(高)\n"
                "{format_instructions}"
            ),
            (
                "human",
                "请评估以下合同的合规风险:\n\n"
                "合同信息:\n{contract_info}\n\n"
                "客户财务征信信息:\n{financial_info}"
            ),
        ])
        
        self.chain = self.prompt | self.llm | self.parser

    async def assess(
        self,
        contract_info: Dict[str, Any],
        financial_info: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], Dict[str, int]]:
        format_instructions = self.parser.get_format_instructions()
        
        with get_openai_callback() as cb:
            result = await self.chain.ainvoke({
                "contract_info": json.dumps(contract_info, ensure_ascii=False, indent=2),
                "financial_info": json.dumps(financial_info, ensure_ascii=False, indent=2),
                "format_instructions": format_instructions,
            })
            
            token_usage = {
                "input": cb.prompt_tokens,
                "output": cb.completion_tokens,
                "total": cb.total_tokens,
            }
        
        return result.model_dump(), token_usage


risk_assessment_agent = RiskAssessmentAgent()
