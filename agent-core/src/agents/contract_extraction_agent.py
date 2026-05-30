import os
import json
from typing import Dict, Any, Tuple
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.callbacks import get_openai_callback

from ..schemas.models import ExtractedContractInfo


class ContractExtractionAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview"),
            temperature=0,
        )
        self.parser = PydanticOutputParser(pydantic_object=ExtractedContractInfo)
        
        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "你是一名专业的合同条款提取专家。请从合同文本中提取关键信息，"
                "包括客户名称、合同金额、合同期限、付款条款、关键条款和特殊条件。\n"
                "{format_instructions}"
            ),
            (
                "human",
                "请提取以下合同文本的关键信息:\n\n{contract_content}"
            ),
        ])
        
        self.chain = self.prompt | self.llm | self.parser

    async def extract(self, contract_content: str) -> Tuple[Dict[str, Any], Dict[str, int]]:
        format_instructions = self.parser.get_format_instructions()
        
        with get_openai_callback() as cb:
            result = await self.chain.ainvoke({
                "contract_content": contract_content,
                "format_instructions": format_instructions,
            })
            
            token_usage = {
                "input": cb.prompt_tokens,
                "output": cb.completion_tokens,
                "total": cb.total_tokens,
            }
        
        return result.model_dump(), token_usage


contract_extraction_agent = ContractExtractionAgent()
