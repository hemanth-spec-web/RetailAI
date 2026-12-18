"""
Generic REST POS Adapter for Retail AI.
Connects to standard REST POS APIs via HTTP, normalizes transaction & catalog payloads.
Never exposes secret credentials in logs or responses.
"""

from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import httpx
import logging
import os

from app.pos.base import POSProvider, NormalizedPOSTransaction, NormalizedPOSItem

logger = logging.getLogger(__name__)


class GenericRESTPOSProvider(POSProvider):
    """
    Generic HTTP REST POS Provider.
    Works with standard REST endpoints (e.g. /transactions, /products, /health).
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        auth_type: str = "bearer_token",
        auth_header_name: str = "Authorization",
        api_key: Optional[str] = None,
        timeout_sec: float = 10.0,
        store_id: str = ""
    ):
        self.base_url = (base_url or os.getenv("POS_API_BASE_URL", "http://localhost:8000/mock-pos")).rstrip("/")
        self.auth_type = auth_type
        self.auth_header_name = auth_header_name
        self.api_key = api_key or os.getenv("POS_API_KEY", "")
        self.timeout_sec = timeout_sec
        self.store_id = store_id

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            if self.auth_type == "bearer_token":
                headers[self.auth_header_name] = f"Bearer {self.api_key}"
            else:
                headers[self.auth_header_name] = self.api_key
        return headers

    def get_masked_config(self) -> Dict[str, Any]:
        """Returns safe connection summary with masked credentials."""
        masked_key = ""
        if self.api_key:
            if len(self.api_key) > 8:
                masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            else:
                masked_key = "****"
        return {
            "provider": "generic_rest",
            "base_url": self.base_url,
            "auth_type": self.auth_type,
            "auth_header_name": self.auth_header_name,
            "api_key_masked": masked_key,
            "configured": bool(self.base_url)
        }

    async def test_connection(self) -> Dict[str, Any]:
        """Tests connectivity to POS health or status endpoint."""
        url = f"{self.base_url}/health"
        headers = self._get_headers()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                res = await client.get(url, headers=headers)
                if res.status_code in (200, 204):
                    return {
                        "connected": True,
                        "status_code": res.status_code,
                        "message": "POS connection verified successfully"
                    }
                return {
                    "connected": False,
                    "status_code": res.status_code,
                    "message": f"POS server returned status {res.status_code}"
                }
        except httpx.RequestError as e:
            logger.warning(f"POS connection test failed for {self.base_url}: {e}")
            return {
                "connected": False,
                "status_code": None,
                "message": f"Failed to connect to POS endpoint at {self.base_url}"
            }

    async def health_check(self) -> Dict[str, Any]:
        start = datetime.now(timezone.utc)
        test_res = await self.test_connection()
        latency_ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000.0
        return {
            "status": "healthy" if test_res["connected"] else "unreachable",
            "latency_ms": round(latency_ms, 2),
            "details": test_res
        }

    async def fetch_transactions(
        self,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[NormalizedPOSTransaction]:
        url = f"{self.base_url}/transactions"
        params: Dict[str, Any] = {"limit": limit}
        if since:
            params["since"] = since.isoformat()
        if self.store_id:
            params["store_id"] = self.store_id

        headers = self._get_headers()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                res = await client.get(url, headers=headers, params=params)
                if res.status_code != 200:
                    logger.warning(f"Failed to fetch transactions from POS: {res.status_code}")
                    return []
                data = res.json()
                raw_list = data if isinstance(data, list) else data.get("transactions", data.get("data", []))
                return [self.normalize_transaction(tx) for tx in raw_list]
        except Exception as e:
            logger.error(f"Error fetching transactions from POS {self.base_url}: {e}")
            return []

    async def fetch_products(self) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/products"
        headers = self._get_headers()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                res = await client.get(url, headers=headers)
                if res.status_code != 200:
                    return []
                data = res.json()
                return data if isinstance(data, list) else data.get("products", data.get("data", []))
        except Exception as e:
            logger.error(f"Error fetching products from POS: {e}")
            return []

    def normalize_transaction(self, raw_tx: Dict[str, Any]) -> NormalizedPOSTransaction:
        """
        Parses various standard JSON keys (id/transaction_id, timestamp/created_at, items/line_items).
        """
        tx_id = str(raw_tx.get("transaction_id") or raw_tx.get("id") or raw_tx.get("order_id") or "TX-UNKNOWN")
        receipt_no = str(raw_tx.get("receipt_number") or raw_tx.get("receipt_no") or tx_id)
        
        # Parse timestamp
        raw_time = raw_tx.get("timestamp") or raw_tx.get("created_at") or raw_tx.get("time")
        parsed_time = datetime.now(timezone.utc)
        if raw_time:
            try:
                if isinstance(raw_time, (int, float)):
                    parsed_time = datetime.fromtimestamp(raw_time, tz=timezone.utc)
                else:
                    parsed_time = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
            except Exception:
                parsed_time = datetime.now(timezone.utc)

        raw_items = raw_tx.get("items") or raw_tx.get("line_items") or []
        normalized_items: List[NormalizedPOSItem] = []
        gross_sum = 0.0
        cost_sum = 0.0

        for item in raw_items:
            sku = str(item.get("sku") or item.get("product_id") or item.get("code") or "SKU-UNKNOWN")
            name = str(item.get("name") or item.get("product_name") or sku)
            category = str(item.get("category") or "")
            qty = int(item.get("quantity") or item.get("qty") or 1)
            unit_price = float(item.get("unit_price") or item.get("price") or 0.0)
            cost_price = float(item.get("cost_price") or item.get("cost") or 0.0)
            discount = float(item.get("discount") or 0.0)
            tax = float(item.get("tax") or 0.0)
            total = float(item.get("total") or item.get("total_price") or ((unit_price * qty) - discount + tax))

            gross_sum += unit_price * qty
            cost_sum += cost_price * qty

            normalized_items.append(NormalizedPOSItem(
                sku=sku,
                product_name=name,
                category=category,
                quantity=qty,
                unit_price=unit_price,
                cost_price=cost_price,
                discount=discount,
                tax=tax,
                total_price=total,
                raw_data=item
            ))

        net = float(raw_tx.get("total") or raw_tx.get("net_amount") or raw_tx.get("total_amount") or gross_sum)
        discount_val = float(raw_tx.get("discount") or raw_tx.get("discount_amount") or 0.0)
        tax_val = float(raw_tx.get("tax") or raw_tx.get("tax_amount") or 0.0)
        cost_val = float(raw_tx.get("total_cost") or cost_sum)

        return NormalizedPOSTransaction(
            external_transaction_id=tx_id,
            receipt_number=receipt_no,
            timestamp=parsed_time,
            store_id=self.store_id or str(raw_tx.get("store_id") or ""),
            items=normalized_items,
            gross_amount=gross_sum,
            discount_amount=discount_val,
            tax_amount=tax_val,
            net_amount=net,
            cost_amount=cost_val,
            cashier_id=str(raw_tx.get("cashier_id") or ""),
            cashier_name=str(raw_tx.get("cashier_name") or "Staff A"),
            counter_number=int(raw_tx.get("counter_number") or 1),
            payment_method=str(raw_tx.get("payment_method") or "credit_card"),
            status=str(raw_tx.get("status") or "completed"),
            is_demo=False,
            source="generic_rest",
            raw_payload=raw_tx
        )
