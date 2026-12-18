from fastapi import APIRouter, Depends
from typing import List, Dict, Any, Optional
from app.services.ai.cv_engine import cv_service
from app.models.models import User
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/visitors/summary")
async def get_visitor_summary(current_user: User = Depends(get_current_user)):
    return {
        "today_entries": 412,
        "today_exits": 364,
        "current_occupancy": 48,
        "peak_hour": "18:00 - 19:30",
        "avg_dwell_time_mins": 18.4,
        "yesterday_total": 380,
        "last_week_same_day": 372
    }

@router.get("/zones/traffic")
async def get_zone_traffic(current_user: User = Depends(get_current_user)):
    return [
        {"zone_name": "Entrance & Turnstiles", "visitor_count": 412, "avg_dwell_sec": 45, "congestion_score": 0.22, "color": "#10b981"},
        {"zone_name": "Dairy & Cold Storage", "visitor_count": 310, "avg_dwell_sec": 240, "congestion_score": 0.58, "color": "#3b82f6"},
        {"zone_name": "Snacks & Beverages", "visitor_count": 285, "avg_dwell_sec": 190, "congestion_score": 0.42, "color": "#8b5cf6"},
        {"zone_name": "Bakery & Fresh Bread", "visitor_count": 220, "avg_dwell_sec": 160, "congestion_score": 0.35, "color": "#f59e0b"},
        {"zone_name": "Produce Central Island", "visitor_count": 260, "avg_dwell_sec": 210, "congestion_score": 0.48, "color": "#ec4899"},
        {"zone_name": "Checkout Counters", "visitor_count": 190, "avg_dwell_sec": 285, "congestion_score": 0.74, "color": "#ef4444"}
    ]

@router.get("/customer-journeys")
async def get_customer_journeys(current_user: User = Depends(get_current_user)):
    return [
        {"path_name": "Quick Grocery Run", "percentage": 38.5, "avg_total_dwell_min": 12.4, "steps": ["Entrance", "Dairy", "Checkout", "Exit"]},
        {"path_name": "Full Pantry Shop", "percentage": 32.0, "avg_total_dwell_min": 26.8, "steps": ["Entrance", "Produce", "Bakery", "Dairy", "Snacks", "Checkout", "Exit"]},
        {"path_name": "Beverage & Snack Grab", "percentage": 18.2, "avg_total_dwell_min": 8.5, "steps": ["Entrance", "Snacks", "Checkout", "Exit"]},
        {"path_name": "Browsing / Low Intent", "percentage": 11.3, "avg_total_dwell_min": 15.1, "steps": ["Entrance", "Produce", "Aisles", "Exit"]}
    ]

@router.get("/queues/status")
async def get_queue_status(current_user: User = Depends(get_current_user)):
    return [
        {
            "counter_number": 1,
            "cashier_name": "Sarah T.",
            "status": "active",
            "current_queue_len": 2,
            "avg_wait_time_sec": 110,
            "predicted_surge_in_mins": None,
            "recommendation": "Optimal throughput"
        },
        {
            "counter_number": 2,
            "cashier_name": "Marcus Chen",
            "status": "congested",
            "current_queue_len": 6,
            "avg_wait_time_sec": 288,
            "predicted_surge_in_mins": 12,
            "recommendation": "Open Counter 3 to relieve load"
        },
        {
            "counter_number": 3,
            "cashier_name": "Unassigned",
            "status": "closed",
            "current_queue_len": 0,
            "avg_wait_time_sec": 0,
            "predicted_surge_in_mins": None,
            "recommendation": "Ready for instant deployment"
        },
        {
            "counter_number": 4,
            "cashier_name": "Self-Checkout Bay",
            "status": "active",
            "current_queue_len": 3,
            "avg_wait_time_sec": 95,
            "predicted_surge_in_mins": None,
            "recommendation": "Station floor assistant for scan help"
        }
    ]

@router.get("/heatmap-grid")
async def get_heatmap_grid(current_user: User = Depends(get_current_user)):
    grid = cv_service.generate_heatmap_grid(24, 16)
    return {"grid": grid, "width": 24, "height": 16, "timestamp": "live"}

