from fastapi import APIRouter, Depends
from app.services.ai.forecasting import forecasting_service
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/forecasting", tags=["Forecasting"])

@router.get("/demand-curve")
async def get_demand_curve(
    product_name: str = "Fresh Whole Milk 1L",
    current_user: User = Depends(get_current_user)
):
    history = [42, 45, 48, 52, 68, 74, 55]
    forecast = forecasting_service.forecast_product_demand(product_name, history, days_ahead=7)
    return {
        "product_name": product_name,
        "historical_7d": history,
        "forecast_points": forecast,
        "external_factors": {
            "weather": "Mild & Sunny (Low rain impact)",
            "weekend_multiplier": "+35%",
            "active_promotions": "None"
        }
    }

