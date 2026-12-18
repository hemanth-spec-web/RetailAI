from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.models import Alert
from typing import Dict, Any, List

async def get_active_alerts(store_id: str, db: AsyncSession) -> List[Dict[str, Any]]:
    """Retrieves all currently active and unresolved alerts for the store."""
    res = await db.execute(select(Alert).where(Alert.store_id == store_id, Alert.status == 'active'))
    alerts = res.scalars().all()
    
    return [
        {
            "alert_id": a.id,
            "title": a.title,
            "category": a.category,
            "severity": a.severity,
            "description": a.description,
            "status": a.status,
            "created_at": a.created_at.isoformat() if a.created_at else None
        }
        for a in alerts
    ]

async def get_recent_alerts(store_id: str, db: AsyncSession, limit: int = 5) -> List[Dict[str, Any]]:
    """Retrieves recent alerts including resolved events to evaluate operational trend."""
    res = await db.execute(
        select(Alert)
        .where(Alert.store_id == store_id)
        .order_by(Alert.created_at.desc())
        .limit(limit)
    )
    alerts = res.scalars().all()
    return [
        {
            "alert_id": a.id,
            "title": a.title,
            "category": a.category,
            "severity": a.severity,
            "status": a.status,
            "description": a.description
        }
        for a in alerts
    ]
