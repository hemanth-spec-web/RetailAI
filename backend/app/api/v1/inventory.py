from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import Product, InventoryItem, Category, User
from app.api.v1.auth import get_current_user, validate_store_access
from datetime import datetime, timezone, timedelta
from typing import Optional

router = APIRouter(prefix="/inventory", tags=["Inventory"])

@router.get("/items")
async def get_inventory_items(
    store_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    target_store_id = await validate_store_access(store_id, current_user, db)
    result = await db.execute(
        select(Product, InventoryItem, Category)
        .join(InventoryItem, Product.id == InventoryItem.product_id)
        .join(Category, Product.category_id == Category.id)
        .where(InventoryItem.store_id == target_store_id)
    )
    rows = result.all()
    
    items = []
    for prod, inv, cat in rows:
        velocity = 14.0 if "Milk" in prod.name else (8.5 if "Bread" in prod.name else 4.0)
        hours_left = round(inv.current_stock / velocity, 1) if velocity > 0 else 99
        risk = "critical" if hours_left < 4 else ("high" if inv.current_stock <= prod.min_stock_threshold else "optimal")
        
        items.append({
            "product_id": prod.id,
            "name": prod.name,
            "sku": prod.sku,
            "category": cat.name,
            "cost_price": prod.cost_price,
            "selling_price": prod.selling_price,
            "current_stock": inv.current_stock,
            "min_stock_threshold": prod.min_stock_threshold,
            "max_stock_level": prod.max_stock_level,
            "predicted_stockout_hours": hours_left,
            "stockout_risk": risk,
            "recommended_reorder_qty": max(0, prod.max_stock_level - inv.current_stock),
            "lead_time_days": prod.lead_time_days,
            "batch_number": inv.batch_number,
            "expiry_date": inv.expiry_date.strftime("%Y-%m-%d") if inv.expiry_date else "N/A",
            "location_zone": prod.location_zone,
            "reasoning": f"Velocity: {velocity} units/hr. Reorder advised to maintain {prod.lead_time_days}-day buffer."
        })
    return items

@router.get("/expiry-alerts")
async def get_expiry_alerts(
    store_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    target_store_id = await validate_store_access(store_id, current_user, db)
    now = datetime.now(timezone.utc)
    in_7_days = now + timedelta(days=7)
    
    result = await db.execute(
        select(Product, InventoryItem)
        .join(InventoryItem, Product.id == InventoryItem.product_id)
        .where(InventoryItem.store_id == target_store_id)
        .where(InventoryItem.expiry_date <= in_7_days)
    )
    rows = result.all()
    
    alerts = []
    for prod, inv in rows:
        days_left = max(1, (inv.expiry_date - now).days) if inv.expiry_date else 1
        alerts.append({
            "product_name": prod.name,
            "batch": inv.batch_number,
            "qty": inv.current_stock,
            "days_left": days_left,
            "risk": "critical" if days_left <= 3 else "warning",
            "action": f"Prioritize front shelf rotation + {15 if days_left <= 3 else 10}% quick-sale promotion"
        })
    return alerts

