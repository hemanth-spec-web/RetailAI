from fastapi import APIRouter, Depends
from app.services.reporting.report_generator import report_service
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/daily-summary")
async def get_daily_report(current_user: User = Depends(get_current_user)):
    metrics = {
        "sales": 5420.50,
        "visitors": 412,
        "avg_bill": 28.53,
        "conversion": 46.1,
        "roi_protected": 580.0
    }
    return report_service.generate_daily_executive_summary("ABC Supermarket (Downtown)", metrics)

