from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import Integration, User, Store
from app.api.v1.auth import get_current_user, validate_store_access
from typing import Optional

router = APIRouter(prefix="/integrations", tags=["Integrations Hub"])

@router.get("")
async def list_integrations(
    store_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    target_store_id = await validate_store_access(store_id, current_user, db)
    res = await db.execute(select(Integration).where(Integration.store_id == target_store_id))
    return res.scalars().all()

