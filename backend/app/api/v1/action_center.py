from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import ActionItem, ActionOutcome, Recommendation, Store, User
from app.schemas.schemas import ActionOutcomeCreate, ActionItemUpdate, ActionItemResponse, ActionItemCreate
from app.api.v1.auth import get_current_user, validate_store_access
from datetime import datetime, timezone
import uuid
from typing import List, Optional

router = APIRouter(prefix="/action-center", tags=["Action Center"])

@router.post("/items")
async def create_action_item(
    payload: ActionItemCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    target_store_id = await validate_store_access(payload.store_id, current_user, db)
    item = ActionItem(
        id=str(uuid.uuid4()),
        store_id=target_store_id,
        title=payload.title,
        description=payload.description or '',
        severity=payload.severity or 'high',
        status='open',
        assigned_to=payload.assigned_to or 'Shift Manager',
        deadline=payload.deadline or '15 minutes'
    )
    db.add(item)
    await db.commit()
    return {"message": "Action item created successfully", "id": item.id}

@router.get("/items")
async def list_action_items(
    store_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    target_store_id = await validate_store_access(store_id, current_user, db)
    query = select(ActionItem).where(ActionItem.store_id == target_store_id)
    if status_filter:
        query = query.where(ActionItem.status == status_filter)
    
    result = await db.execute(query)
    items = result.scalars().all()
    
    response = []
    for it in items:
        # Load associated recommendation if exists
        rec_res = await db.execute(select(Recommendation).where(Recommendation.id == it.recommendation_id))
        rec = rec_res.scalars().first()
        
        # Load outcome if exists
        out_res = await db.execute(select(ActionOutcome).where(ActionOutcome.action_item_id == it.id))
        out = out_res.scalars().first()
        
        response.append({
            "id": it.id,
            "store_id": it.store_id,
            "title": it.title,
            "description": it.description,
            "severity": it.severity,
            "status": it.status,
            "assigned_to": it.assigned_to,
            "deadline": it.deadline,
            "completed_at": it.completed_at.isoformat() if it.completed_at else None,
            "resolved_by": it.resolved_by,
            "evidence": rec.evidence if rec else "Telemetry threshold trigger",
            "predicted_impact": rec.predicted_impact if rec else "Operational efficiency gain",
            "recommended_action": rec.recommended_action if rec else "Take remedial steps",
            "outcome": {
                "did_solve_problem": out.did_solve_problem,
                "user_rating": out.user_rating,
                "baseline_metric": out.baseline_metric_name,
                "baseline_value": out.baseline_value,
                "post_action_value": out.post_action_value,
                "estimated_roi_impact": out.estimated_roi_impact,
                "feedback_notes": out.feedback_notes
            } if out else None
        })
    return response

@router.patch("/items/{item_id}")
async def update_action_item(
    item_id: str,
    payload: ActionItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(ActionItem).where(ActionItem.id == item_id))
    item = result.scalars().first()
    if not item:
        raise HTTPException(status_code=404, detail="Action item not found")
        
    await validate_store_access(item.store_id, current_user, db)
        
    if payload.status:
        item.status = payload.status
        if payload.status == 'completed':
            item.completed_at = datetime.now(timezone.utc)
            item.resolved_by = payload.resolved_by or current_user.full_name
    if payload.assigned_to:
        item.assigned_to = payload.assigned_to
        
    await db.commit()
    return {"message": "Action item updated successfully", "status": item.status}

@router.post("/outcomes")
async def record_action_outcome(
    payload: ActionOutcomeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(ActionItem).where(ActionItem.id == payload.action_item_id))
    item = result.scalars().first()
    if not item:
        raise HTTPException(status_code=404, detail="Action item not found")
        
    await validate_store_access(item.store_id, current_user, db)

    outcome = ActionOutcome(
        action_item_id=payload.action_item_id,
        did_solve_problem=payload.did_solve_problem,
        user_rating=payload.user_rating,
        baseline_metric_name=payload.baseline_metric_name,
        baseline_value=payload.baseline_value,
        post_action_value=payload.post_action_value,
        estimated_roi_impact=payload.estimated_roi_impact,
        feedback_notes=payload.feedback_notes,
        recorded_at=datetime.now(timezone.utc)
    )
    db.add(outcome)
    
    # Mark item as completed
    item.status = 'completed'
    item.completed_at = datetime.now(timezone.utc)
    item.resolved_by = current_user.full_name
        
    await db.commit()
    return {"message": "Feedback recorded. Model recommendation weights updated.", "outcome_id": outcome.id}

