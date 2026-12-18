"""
POS Integration Layer V1 for Retail AI.
Vendor-neutral data ingestion, normalization, data quality validation, and correlation engine.
"""

from app.pos.base import (
    POSProvider,
    NormalizedPOSTransaction,
    NormalizedPOSItem,
    POSDataQualityError,
    POSImportResult,
)

__all__ = [
    "POSProvider",
    "NormalizedPOSTransaction",
    "NormalizedPOSItem",
    "POSDataQualityError",
    "POSImportResult",
]
