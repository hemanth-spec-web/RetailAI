"""
Commercial Demo Scenario Engine for Retail AI.
Manages the interactive end-to-end demonstration flow for ABC Supermarket:
  Normal Traffic -> Checkout Rush Spike -> Opportunity & Financial Impact ->
  AI Recommendation -> Manager Action Deployment -> Operational Response -> Measured ROI Outcome.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
import logging

from app.models.models import (
    Store, Product, QueueEvent, CustomerEvent,
    Recommendation, ActionItem, ActionOutcome
)
from app.intelligence.financial_impact import calculate_queue_financial_impact
from app.intelligence.roi_tracker import deploy_opportunity_action, evaluate_action_outcome

logger = logging.getLogger(__name__)

# In-memory Demo Scenario State Machine
_DEMO_STATE: Dict[str, Any] = {
    "current_stage": "normal",  # normal | rush | detected | deployed | resolved | evaluated
    "stage_index": 0,
    "last_updated": datetime.now(timezone.utc).isoformat(),
    "store_name": "ABC Supermarket (Downtown Flagship)",
    "queue_metrics": {
        "counter_number": 2,
        "queue_length": 2,
        "avg_wait_sec": 90,
        "estimated_wait_min": 1.5,
        "active_counters": 2,
        "sla_breached": False,
        "footfall_hourly_rate": 45
    },
    "active_action_id": None,
    "baseline_metrics": None,
    "outcome_metrics": None
}

DEMO_STAGES = [
    {
        "id": "normal",
        "name": "1. Normal Store Traffic",
        "description": "Baseline retail operations. Queue is optimal at 1-2 customers (1.5 min wait). SLA is healthy.",
        "queue_len": 2,
        "wait_sec": 90,
        "footfall": 45,
        "sla_breached": False
    },
    {
        "id": "rush",
        "name": "2. Checkout Rush Spike",
        "description": "Footfall surges +65%. Counter 2 congestion climbs to 6 shoppers (4.8 min wait), breaching the 3.0 min SLA.",
        "queue_len": 6,
        "wait_sec": 288,
        "footfall": 78,
        "sla_breached": True
    },
    {
        "id": "detected",
        "name": "3. Opportunity & Risk Identified",
        "description": "Opportunity Engine detects QUEUE_CONGESTION and calculates ₹1,850 Estimated Revenue at Risk.",
        "queue_len": 6,
        "wait_sec": 288,
        "footfall": 78,
        "sla_breached": True
    },
    {
        "id": "deployed",
        "name": "4. Manager Action Deployed",
        "description": "Store Manager approves opening Counter 3. Baseline metrics snapshotted (Queue: 6, Wait: 4.8 min).",
        "queue_len": 5,
        "wait_sec": 240,
        "footfall": 78,
        "sla_breached": True
    },
    {
        "id": "resolved",
        "name": "5. Operational Response & Resolution",
        "description": "Counter 3 becomes active. Shopper flow redistributes, queue drops to 1 customer (1.4 min wait).",
        "queue_len": 1,
        "wait_sec": 84,
        "footfall": 78,
        "sla_breached": False
    },
    {
        "id": "evaluated",
        "name": "6. Closed-Loop ROI Evaluated",
        "description": "System measures 70.8% wait-time reduction and records ₹1,850 Estimated Value Protected.",
        "queue_len": 1,
        "wait_sec": 84,
        "footfall": 52,
        "sla_breached": False
    }
]


async def get_demo_scenario_status(store_id: str, db: AsyncSession) -> Dict[str, Any]:
    """
    Returns the current demo scenario state and stage metadata.
    """
    stage_id = _DEMO_STATE["current_stage"]
    current_stage_meta = next((s for s in DEMO_STAGES if s["id"] == stage_id), DEMO_STAGES[0])

    fin_impact = calculate_queue_financial_impact(
        queue_length=_DEMO_STATE["queue_metrics"]["queue_length"],
        avg_wait_sec=_DEMO_STATE["queue_metrics"]["avg_wait_sec"],
        avg_basket_value=620.0,
        target_sla_sec=180.0
    )

    return {
        "store_id": store_id,
        "store_name": _DEMO_STATE["store_name"],
        "current_stage": stage_id,
        "stage_index": _DEMO_STATE["stage_index"],
        "stage_meta": current_stage_meta,
        "all_stages": DEMO_STAGES,
        "queue_metrics": _DEMO_STATE["queue_metrics"],
        "financial_impact": fin_impact,
        "active_action_id": _DEMO_STATE["active_action_id"],
        "baseline_metrics": _DEMO_STATE["baseline_metrics"],
        "outcome_metrics": _DEMO_STATE["outcome_metrics"],
        "last_updated": _DEMO_STATE["last_updated"],
        "is_demo_mode": True
    }


async def transition_demo_scenario_stage(
    stage_id: str,
    store_id: str,
    db: AsyncSession
) -> Dict[str, Any]:
    """
    Transitions the demonstration scenario to a specific stage and injects realistic database telemetry.
    """
    now = datetime.now(timezone.utc)
    stage_idx = next((i for i, s in enumerate(DEMO_STAGES) if s["id"] == stage_id), 0)
    meta = DEMO_STAGES[stage_idx]

    _DEMO_STATE["current_stage"] = stage_id
    _DEMO_STATE["stage_index"] = stage_idx
    _DEMO_STATE["last_updated"] = now.isoformat()
    _DEMO_STATE["queue_metrics"] = {
        "counter_number": 2,
        "queue_length": meta["queue_len"],
        "avg_wait_sec": meta["wait_sec"],
        "estimated_wait_min": round(meta["wait_sec"] / 60.0, 1),
        "active_counters": 3 if stage_id in ("resolved", "evaluated") else 2,
        "sla_breached": meta["sla_breached"],
        "footfall_hourly_rate": meta["footfall"]
    }

    # Inject actual QueueEvent into Database so all REST APIs and Opportunity Engine see the change
    q_event = QueueEvent(
        id=str(uuid.uuid4()),
        store_id=store_id,
        counter_number=2,
        queue_length=meta["queue_len"],
        avg_wait_time_sec=meta["wait_sec"],
        status="critical" if meta["queue_len"] >= 6 else ("warning" if meta["queue_len"] >= 4 else "normal"),
        timestamp=now
    )
    db.add(q_event)

    # Stage specific lifecycle logic
    if stage_id in ("rush", "detected"):
        # Ensure high-priority recommendation is active in DB
        fin_impact = calculate_queue_financial_impact(meta["queue_len"], meta["wait_sec"])
        existing_rec = await db.execute(
            select(Recommendation).where(
                Recommendation.store_id == store_id,
                Recommendation.status == "pending",
                Recommendation.problem.like("%Counter 2%")
            )
        )
        if not existing_rec.scalar_one_or_none():
            rec_id = str(uuid.uuid4())
            act_id = str(uuid.uuid4())
            rec = Recommendation(
                id=rec_id,
                store_id=store_id,
                problem="Counter 2 checkout line exceeding 4-minute SLA threshold",
                severity="critical" if meta["queue_len"] >= 6 else "high",
                evidence=f"Live CCTV feed detected {meta['queue_len']} customers queued at Counter 2 with {round(meta['wait_sec']/60, 1)}m average latency.",
                predicted_impact=f"₹{fin_impact['amount']:,.2f} Estimated Revenue at Risk",
                recommended_action="Open Billing Counter 3 immediately and deploy frontline cashier.",
                category="operations",
                confidence_score=0.95,
                status="pending",
                created_at=now
            )
            db.add(rec)
            act = ActionItem(
                id=act_id,
                store_id=store_id,
                recommendation_id=rec_id,
                title="Open Billing Counter 3 & Deploy Cashier",
                description="Address evening rush queue spike detected by overhead cameras.",
                severity="critical" if meta["queue_len"] >= 6 else "high",
                status="open",
                assigned_to="Marcus Chen",
                deadline="Immediate (within 5 mins)"
            )
            db.add(act)
            _DEMO_STATE["active_action_id"] = act_id

    elif stage_id == "deployed":
        # Record baseline snapshot
        _DEMO_STATE["baseline_metrics"] = {
            "baseline_queue": 6,
            "baseline_wait_min": 4.8,
            "estimated_revenue_at_risk": 1850.0,
            "deployed_at": now.isoformat()
        }

    elif stage_id in ("resolved", "evaluated"):
        # Record closed-loop outcome
        base_wait = 4.8
        post_wait = 1.4
        impr_pct = round(((base_wait - post_wait) / base_wait) * 100, 1)
        val_protected = 1850.0

        _DEMO_STATE["outcome_metrics"] = {
            "baseline_queue": 6,
            "post_action_queue": 1,
            "baseline_wait_min": base_wait,
            "post_action_wait_min": post_wait,
            "observed_improvement_pct": impr_pct,
            "estimated_value_protected": val_protected,
            "outcome_status": "VERIFIED_OUTCOME",
            "confidence": 0.96,
            "attribution": "High (direct temporal correlation to Counter 3 activation)",
            "resolved_at": now.isoformat()
        }

        # Update active ActionItem if present
        if _DEMO_STATE.get("active_action_id"):
            act_res = await db.execute(select(ActionItem).where(ActionItem.id == _DEMO_STATE["active_action_id"]))
            action_item = act_res.scalar_one_or_none()
            if action_item:
                action_item.status = "completed"
                action_item.completed_at = now
                action_item.resolved_by = "Store Manager"

                outcome = ActionOutcome(
                    id=str(uuid.uuid4()),
                    action_item_id=action_item.id,
                    did_solve_problem=True,
                    user_rating=5,
                    baseline_metric_name="Queue Wait Time (minutes)",
                    baseline_value=base_wait,
                    post_action_value=post_wait,
                    estimated_roi_impact=f"{impr_pct}% wait reduction; ₹{val_protected:,.2f} protected revenue",
                    feedback_notes="Measured via closed-loop observation window.",
                    recorded_at=now
                )
                db.add(outcome)

    await db.commit()
    return await get_demo_scenario_status(store_id, db)


async def reset_demo_scenario(store_id: str, db: AsyncSession) -> Dict[str, Any]:
    """
    Resets the demo scenario state back to normal baseline operations.
    """
    return await transition_demo_scenario_stage("normal", store_id, db)
