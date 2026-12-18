"""
Data Retention and Privacy Cleanup Service for Retail AI.
Enforces pilot data privacy compliance by periodically purging raw/transient telemetry records
(customer events, queue events, resolved alerts) beyond the retention window.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
import logging

from app.core.config import settings
from app.models.models import CustomerEvent, QueueEvent, Alert

logger = logging.getLogger("retail_ai.retention")


async def purge_stale_telemetry(
    db: AsyncSession,
    retention_days: int = None
) -> Dict[str, int]:
    """
    Deletes transient telemetry and raw event rows older than retention_days.
    Returns a dictionary of deleted row counts per entity.
    """
    days = retention_days if retention_days is not None else getattr(settings, "DATA_RETENTION_DAYS_RAW_TELEMETRY", 30)
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
    logger.info(f"Running telemetry retention cleanup for records older than {cutoff_date.isoformat()} ({days} days)...")

    results = {}

    try:
        # 1. Customer events
        res_ce = await db.execute(delete(CustomerEvent).where(CustomerEvent.timestamp < cutoff_date))
        results["customer_events"] = res_ce.rowcount if hasattr(res_ce, "rowcount") else 0

        # 2. Queue events
        res_qe = await db.execute(delete(QueueEvent).where(QueueEvent.timestamp < cutoff_date))
        results["queue_events"] = res_qe.rowcount if hasattr(res_qe, "rowcount") else 0

        # 3. Resolved alerts older than audit retention
        audit_days = getattr(settings, "DATA_RETENTION_DAYS_AUDIT_LOGS", 90)
        audit_cutoff = datetime.now(timezone.utc) - timedelta(days=audit_days)
        res_al = await db.execute(delete(Alert).where(Alert.created_at < audit_cutoff))
        results["alerts"] = res_al.rowcount if hasattr(res_al, "rowcount") else 0

        await db.commit()
        logger.info(f"Retention cleanup completed: {results}")
        return results
    except Exception as e:
        logger.error(f"Error executing telemetry retention purge: {e}", exc_info=True)
        await db.rollback()
        raise
