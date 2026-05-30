import os
import httpx
from typing import Optional, Dict, Any
import time


class ERPClient:
    def __init__(self, base_url: Optional[str] = None, timeout: int = 30):
        self.base_url = base_url or os.getenv("ERP_SERVICE_URL", "http://localhost:8080")
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    async def get_financial_credit_info(self, customer_id: str, customer_name: Optional[str] = None) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            params = {"customerId": customer_id}
            if customer_name:
                params["customerName"] = customer_name
            
            response = await self.client.get(
                f"{self.base_url}/api/financial/credit",
                params=params,
            )
            response.raise_for_status()
            
            duration_ms = (time.time() - start_time) * 1000
            result = response.json()
            
            return {
                "success": True,
                "data": result.get("data", {}),
                "duration_ms": duration_ms,
            }
        except httpx.HTTPStatusError as e:
            duration_ms = (time.time() - start_time) * 1000
            return {
                "success": False,
                "error": f"HTTP Error: {e.response.status_code} - {e.response.text}",
                "duration_ms": duration_ms,
            }
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return {
                "success": False,
                "error": str(e),
                "duration_ms": duration_ms,
            }

    async def get_customer_transactions(
        self,
        customer_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            params = {"customerId": customer_id}
            if start_date:
                params["startDate"] = start_date
            if end_date:
                params["endDate"] = end_date
            
            response = await self.client.get(
                f"{self.base_url}/api/financial/transactions",
                params=params,
            )
            response.raise_for_status()
            
            duration_ms = (time.time() - start_time) * 1000
            result = response.json()
            
            return {
                "success": True,
                "data": result.get("data", {}),
                "duration_ms": duration_ms,
            }
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return {
                "success": False,
                "error": str(e),
                "duration_ms": duration_ms,
            }

    async def close(self):
        await self.client.aclose()


erp_client = ERPClient()
