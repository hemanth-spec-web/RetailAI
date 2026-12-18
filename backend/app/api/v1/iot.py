from fastapi import APIRouter, Depends
from app.services.iot.sensor_service import sensor_service
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/iot", tags=["IoT & Equipment Health"])

@router.get("/readings")
async def get_sensor_readings(current_user: User = Depends(get_current_user)):
    return sensor_service.get_realtime_readings()

@router.get("/equipment-health")
async def get_equipment_health(current_user: User = Depends(get_current_user)):
    return [
        {"equipment": "Chiller Unit 1 (Walk-in)", "type": "Refrigeration", "health_score": 98, "status": "optimal", "last_inspected": "2026-08-28", "next_service_due": "2026-11-28"},
        {"equipment": "Ice Cream Freezer 2", "type": "Refrigeration", "health_score": 82, "status": "warning", "last_inspected": "2026-07-15", "next_service_due": "Immediate inspection advised"},
        {"equipment": "HVAC Central Rooftop Unit", "type": "Climate", "health_score": 94, "status": "optimal", "last_inspected": "2026-09-01", "next_service_due": "2026-12-01"},
        {"equipment": "POS Terminal 1-4 Hub", "type": "Hardware", "health_score": 100, "status": "optimal", "last_inspected": "2026-09-10", "next_service_due": "2027-03-10"}
    ]

