"""
Queue Action Center Trigger for Retail AI.
Connects Real Computer Vision Queue Analytics to the Action Center and Recommendations.
"""

import time
import uuid
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.models import ActionItem, Recommendation, QueueEvent

logger = logging.getLogger(__name__)

# Cooldown map: {(store_id, queue_name): last_triggered_timestamp}
_TRIGGER_COOLDOWN: Dict[tuple, float] = {}
COOLDOWN_SECONDS = 300.0  # 5 minutes


async def check_and_trigger_queue_recommendation(
    store_id: str,
    camera_id: str,
    queue_stats: List[Dict[str, Any]]
) -> Optional[str]:
    """
    Inspects real CV queue analytics.
    If queue length >= 4 or SLA is breached, generates an ActionItem + Recommendation in the Action Center.
    Returns the created action_item_id if triggered, otherwise None.
    """
    now = time.time()

    for q in queue_stats:
        count = q.get("customer_count", 0)
        sla_breached = q.get("sla_breached", False)
        q_name = q.get("queue_name", "Checkout Queue")
        est_wait_min = q.get("estimated_wait_minutes", round((count * 45.0) / 60.0, 1))

        # Trigger condition: count >= 4 or SLA breached
        if count >= 4 or sla_breached:
            key = (store_id, q_name)
            last_time = _TRIGGER_COOLDOWN.get(key, 0.0)
            if now - last_time < COOLDOWN_SECONDS:
                continue

            _TRIGGER_COOLDOWN[key] = now

            try:
                async with AsyncSessionLocal() as dc:
                    # Check if an active/open action item already exists for this queue
                    existing_query = select(ActionItem).where(
                        ActionItem.store_id == store_id,
                        ActionItem.status == "open",
                        ActionItem.title.like(f"%{q_name}%")
                    )
                    res = await dc.execute(existing_query)
                    existing_item = res.scalars().first()
                    if existing_item:
                        logger.info(f"Open action item already active for queue {q_name}: {existing_item.id}")
                        return existing_item.id

                    rec_id = str(uuid.uuid4())
                    action_id = str(uuid.uuid4())

                    evidence_text = (
                        f"Live camera {camera_id} detected {count} customers in {q_name} "
                        f"with an estimated wait time of {est_wait_min} mins "
                        f"(service rate: 45s/person). Target SLA: 3.0 mins."
                    )
                    impact_text = (
                        f"Deploying an additional cashier reduces wait time from "
                        f"{est_wait_min}m to under 1.5m and prevents cart abandonment."
                    )
                    rec_action_text = f"Open backup register and deploy frontline cashier to {q_name}."

                    rec = Recommendation(
                        id=rec_id,
                        store_id=store_id,
                        problem=f"High Queue Congestion at {q_name} ({count} customers)",
                        severity="high" if count < 6 else "critical",
                        evidence=evidence_text,
                        predicted_impact=impact_text,
                        recommended_action=rec_action_text,
                        category="operations",
                        confidence_score=0.94,
                        status="pending",
                        created_at=datetime.now(timezone.utc)
                    )
                    dc.add(rec)

                    item = ActionItem(
                        id=action_id,
                        store_id=store_id,
                        recommendation_id=rec_id,
                        title=f"Open Checkout Register - {q_name}",
                        description=evidence_text,
                        severity="high" if count < 6 else "critical",
                        status="open",
                        assigned_to="Front Desk / Shift Manager",
                        deadline="5 minutes"
                    )
                    dc.add(item)

                    q_event = QueueEvent(
                        id=str(uuid.uuid4()),
                        store_id=store_id,
                        counter_number=1 if "1" in q_name else 2,
                        queue_length=count,
                        avg_wait_time_sec=int(est_wait_min * 60),
                        status="high" if count >= 4 else "normal",
                        timestamp=datetime.now(timezone.utc)
                    )
                    dc.add(q_event)

                    await dc.commit()
                    logger.info(f"Generated queue recommendation {rec_id} for store {store_id}")
                    return action_id
            except Exception as e:
                logger.error(f"Failed to record queue action item: {e}", exc_info=True)

    return None

