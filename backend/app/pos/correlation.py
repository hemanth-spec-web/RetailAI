"""
CV + POS Temporal Correlation Engine.
Correlates Computer Vision Queue/Footfall events with POS transaction timestamps.
Strictly reports findings as OBSERVED CORRELATION without making unverified causal claims.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.models.models import QueueEvent, CustomerEvent, POSTransaction, Sale

logger = logging.getLogger(__name__)


async def compute_cv_pos_correlation(
    store_id: str,
    db: AsyncSession,
    window_hours: int = 24,
    bucket_minutes: int = 60
) -> Dict[str, Any]:
    """
    Buckets CV queue metrics and POS transactions into aligned time windows.
    Computes statistical correlation and returns structured evidence clearly labeled OBSERVED CORRELATION.
    """
    now = datetime.now(timezone.utc)
    start_time = now - timedelta(hours=window_hours)

    # 1. Fetch Queue Events in time range
    q_stmt = select(QueueEvent).where(
        and_(
            QueueEvent.store_id == store_id,
            QueueEvent.timestamp >= start_time
        )
    ).order_by(QueueEvent.timestamp.asc())
    q_res = await db.execute(q_stmt)
    queue_events = q_res.scalars().all()

    # 2. Fetch POS Transactions in time range
    pos_stmt = select(POSTransaction).where(
        and_(
            POSTransaction.store_id == store_id,
            POSTransaction.transaction_time >= start_time
        )
    ).order_by(POSTransaction.transaction_time.asc())
    pos_res = await db.execute(pos_stmt)
    pos_transactions = pos_res.scalars().all()

    # Fallback to Sale if pos_transactions empty
    if not pos_transactions:
        sale_stmt = select(Sale).where(
            and_(
                Sale.store_id == store_id,
                Sale.timestamp >= start_time
            )
        ).order_by(Sale.timestamp.asc())
        sale_res = await db.execute(sale_stmt)
        sales = sale_res.scalars().all()
    else:
        sales = []

    # 3. Time Bucket Aggregation
    bucket_delta = timedelta(minutes=bucket_minutes)
    current_bucket_start = start_time.replace(minute=(start_time.minute // bucket_minutes) * bucket_minutes, second=0, microsecond=0)
    
    buckets: List[Dict[str, Any]] = []
    
    while current_bucket_start < now:
        bucket_end = current_bucket_start + bucket_delta
        
        # Filter queue events in bucket
        b_q = [q for q in queue_events if current_bucket_start <= q.timestamp.replace(tzinfo=timezone.utc if q.timestamp.tzinfo is None else q.timestamp.tzinfo) < bucket_end]
        # Filter transactions in bucket
        if pos_transactions:
            b_tx = [t for t in pos_transactions if current_bucket_start <= t.transaction_time.replace(tzinfo=timezone.utc if t.transaction_time.tzinfo is None else t.transaction_time.tzinfo) < bucket_end]
            tx_count = len(b_tx)
            tx_sales = sum(t.net_amount for t in b_tx)
        else:
            b_s = [s for s in sales if current_bucket_start <= s.timestamp.replace(tzinfo=timezone.utc if s.timestamp.tzinfo is None else s.timestamp.tzinfo) < bucket_end]
            tx_count = len(b_s)
            tx_sales = sum(s.total_amount for s in b_s)

        avg_wait_sec = (sum(q.avg_wait_time_sec for q in b_q) / len(b_q)) if b_q else 0.0
        avg_queue_len = (sum(q.queue_length for q in b_q) / len(b_q)) if b_q else 0.0

        if tx_count > 0 or b_q:
            buckets.append({
                "time_window_start": current_bucket_start.isoformat(),
                "time_window_end": bucket_end.isoformat(),
                "label": current_bucket_start.strftime("%H:%M"),
                "avg_queue_wait_sec": round(avg_wait_sec, 1),
                "avg_queue_wait_min": round(avg_wait_sec / 60.0, 2),
                "avg_queue_length": round(avg_queue_len, 1),
                "transaction_count": tx_count,
                "total_sales": round(tx_sales, 2),
                "average_basket_value": round(tx_sales / tx_count, 2) if tx_count > 0 else 0.0
            })

        current_bucket_start = bucket_end

    # 4. Statistical Correlation Calculation
    valid_points = [b for b in buckets if b["avg_queue_wait_min"] > 0 and b["transaction_count"] > 0]
    
    correlation_coefficient = 0.0
    correlation_label = "INSUFFICIENT_DATA"
    insight_text = "Insufficient overlapping CV queue and POS transaction events to compute statistical correlation."

    if len(valid_points) >= 2:
        x_vals = [p["avg_queue_wait_min"] for p in valid_points]
        y_vals = [p["transaction_count"] for p in valid_points]
        
        n = len(valid_points)
        mean_x = sum(x_vals) / n
        mean_y = sum(y_vals) / n
        
        numerator = sum((x_vals[i] - mean_x) * (y_vals[i] - mean_y) for i in range(n))
        denom_x = sum((x - mean_x) ** 2 for x in x_vals)
        denom_y = sum((y - mean_y) ** 2 for y in y_vals)
        
        if denom_x > 0 and denom_y > 0:
            r = numerator / ((denom_x * denom_y) ** 0.5)
            correlation_coefficient = round(r, 3)
            
            if correlation_coefficient <= -0.5:
                correlation_label = "STRONG_NEGATIVE_CORRELATION"
                insight_text = (
                    f"Elevated queue wait times correlate strongly with reduced transaction completions "
                    f"(Pearson r = {correlation_coefficient}). As checkout wait exceeds normal levels, "
                    f"completed POS transaction rate decreases."
                )
            elif correlation_coefficient < -0.2:
                correlation_label = "MODERATE_NEGATIVE_CORRELATION"
                insight_text = (
                    f"Moderate negative correlation observed between queue wait time and transaction velocity "
                    f"(Pearson r = {correlation_coefficient})."
                )
            elif correlation_coefficient > 0.3:
                correlation_label = "POSITIVE_CORRELATION"
                insight_text = (
                    f"Higher transaction volumes coincide with longer queues during peak customer arrival hours "
                    f"(Pearson r = {correlation_coefficient})."
                )
            else:
                correlation_label = "NEUTRAL_CORRELATION"
                insight_text = f"No significant linear correlation observed (Pearson r = {correlation_coefficient})."

    return {
        "analysis_type": "OBSERVED CORRELATION",
        "evidence_classification": "FACTUAL_OBSERVATION",
        "correlation_disclaimer": (
            "Temporal alignment indicates observed statistical association between CV queue duration "
            "and POS transaction rates. Causality is not assumed without controlled intervention testing."
        ),
        "correlation_coefficient": correlation_coefficient,
        "correlation_rating": correlation_label,
        "sample_windows_evaluated": len(valid_points),
        "total_windows": len(buckets),
        "summary_insight": insight_text,
        "timeline_data": buckets
    }
