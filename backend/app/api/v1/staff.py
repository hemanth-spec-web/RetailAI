from fastapi import APIRouter, Depends
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/staff", tags=["Staff Optimization"])

@router.get("/recommendations")
async def get_staff_recommendations(current_user: User = Depends(get_current_user)):
    return {
        "current_on_duty": 6,
        "recommended_count": 7,
        "peak_window": "18:00 - 20:00",
        "counter_allocation": [
            {"counter": "Counter 1", "staff_assigned": "Sarah T.", "status": "Active"},
            {"counter": "Counter 2", "staff_assigned": "Marcus Chen", "status": "Active"},
            {"counter": "Counter 3", "staff_assigned": "Recommended: Deploy John D.", "status": "Urgent Opening Needed"},
            {"counter": "Counter 4 (Self-checkout)", "staff_assigned": "Roaming: Lisa K.", "status": "Active"}
        ],
        "hourly_roster_recommendations": [
            {"time_slot": "14:00 - 16:00", "required_cashiers": 2, "floor_staff": 3, "demand_level": "Moderate"},
            {"time_slot": "16:00 - 18:00", "required_cashiers": 2, "floor_staff": 4, "demand_level": "Building"},
            {"time_slot": "18:00 - 20:00", "required_cashiers": 4, "floor_staff": 3, "demand_level": "Peak Rush"},
            {"time_slot": "20:00 - 22:00", "required_cashiers": 2, "floor_staff": 2, "demand_level": "Winding Down"}
        ]
    }

