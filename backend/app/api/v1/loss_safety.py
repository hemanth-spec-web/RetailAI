from fastapi import APIRouter, Depends
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/safety", tags=["Loss Prevention & Safety"])

@router.get("/events")
async def get_safety_events(current_user: User = Depends(get_current_user)):
    return [
        {
            "id": "safe-01",
            "type": "Safety Hazard / Obstruction",
            "zone": "Emergency Exit A (Loading Bay)",
            "severity": "medium",
            "description": "2 pallets temporarily blocking emergency egress pathway.",
            "detected_at": "12 mins ago",
            "action_taken": "Floor manager notified to clear path",
            "privacy_mode": "Strictly anonymous CV detection (No facial data)"
        },
        {
            "id": "safe-02",
            "type": "Spill / Slip Hazard",
            "zone": "Beverages Aisle 3",
            "severity": "low",
            "description": "Liquid reflection detected on floor surface.",
            "detected_at": "35 mins ago",
            "action_taken": "Resolved - Cleaned & yellow hazard cone placed",
            "privacy_mode": "Strictly anonymous CV detection"
        },
        {
            "id": "safe-03",
            "type": "Restricted Area Access",
            "zone": "Backroom Safe & Server Locker",
            "severity": "info",
            "description": "Authorized badge scan verified at 15:42.",
            "detected_at": "2 hours ago",
            "action_taken": "Logged in security audit",
            "privacy_mode": "Badge Telemetry Sync"
        }
    ]

