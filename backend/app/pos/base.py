"""
Abstract Base Provider and Data Structures for POS Integration Layer V1.
Vendor-neutral interface for external POS systems (REST API, CSV, proprietary adapters).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class NormalizedPOSItem:
    sku: str
    product_name: str
    category: str = ""
    quantity: int = 1
    unit_price: float = 0.0
    cost_price: float = 0.0
    discount: float = 0.0
    tax: float = 0.0
    total_price: float = 0.0
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NormalizedPOSTransaction:
    external_transaction_id: str
    receipt_number: str
    timestamp: datetime
    store_id: str
    items: List[NormalizedPOSItem] = field(default_factory=list)
    gross_amount: float = 0.0
    discount_amount: float = 0.0
    tax_amount: float = 0.0
    net_amount: float = 0.0
    cost_amount: float = 0.0
    cashier_id: str = ""
    cashier_name: str = "Staff"
    counter_number: int = 1
    payment_method: str = "credit_card"
    status: str = "completed"
    is_demo: bool = False
    source: str = "generic_rest"
    raw_payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class POSDataQualityError:
    row_number: Optional[int]
    transaction_id: str
    sku: str
    issue_type: str  # 'missing_required_field', 'invalid_numeric', 'invalid_timestamp', 'unknown_sku', 'duplicate_transaction', 'negative_quantity'
    severity: str    # 'critical', 'warning', 'info'
    description: str
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class POSImportResult:
    import_id: str
    status: str  # 'completed', 'validating', 'failed', 'partial'
    dry_run: bool
    records_received: int = 0
    records_valid: int = 0
    records_rejected: int = 0
    duplicates: int = 0
    unknown_products: int = 0
    total_sales: float = 0.0
    total_units: int = 0
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    warnings: List[str] = field(default_factory=list)
    issues: List[POSDataQualityError] = field(default_factory=list)


class POSProvider(ABC):
    """
    Vendor-neutral abstract base interface for POS providers.
    """

    @abstractmethod
    async def test_connection(self) -> Dict[str, Any]:
        """Test authentication and connectivity to the POS endpoint."""
        pass

    @abstractmethod
    async def fetch_transactions(
        self,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[NormalizedPOSTransaction]:
        """Fetch and normalize transaction batch from POS system."""
        pass

    @abstractmethod
    async def fetch_products(self) -> List[Dict[str, Any]]:
        """Fetch product/catalog catalog from POS system."""
        pass

    @abstractmethod
    def normalize_transaction(self, raw_tx: Dict[str, Any]) -> NormalizedPOSTransaction:
        """Parse and normalize a single raw POS transaction payload."""
        pass

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check provider health and latency."""
        pass
