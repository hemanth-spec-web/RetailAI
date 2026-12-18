from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, ConfigDict

# Auth & User
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    org_id: str
    store_id: Optional[str] = None
    user_id: str
    full_name: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    org_id: Optional[str] = None
    store_id: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = 'store_manager' # super_admin, org_owner, store_manager, staff
    org_id: Optional[str] = None
    store_id: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    org_id: str
    store_id: Optional[str] = None
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Organization & Store
class OrgCreate(BaseModel):
    name: str
    plan: str = 'Professional'

class OrgResponse(BaseModel):
    id: str
    name: str
    slug: str
    plan: str
    created_at: datetime
    settings: Dict[str, Any] = {}

    model_config = ConfigDict(from_attributes=True)

class StoreCreate(BaseModel):
    name: str
    address: str = '123 Market St, Downtown'
    store_type: str = 'Supermarket'
    size_sqft: int = 12500
    opening_time: str = '08:00'
    closing_time: str = '22:00'
    counter_count: int = 4

class StoreResponse(BaseModel):
    id: str
    org_id: str
    name: str
    address: str
    store_type: str
    size_sqft: int
    opening_time: str
    closing_time: str
    counter_count: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Dashboard KPI & Live Pulse
class DashboardKPIs(BaseModel):
    store_status: str # Open, Closed
    current_occupancy: int
    max_capacity: int
    today_sales: float
    sales_growth_pct: float
    today_visitors: int
    visitor_growth_pct: float
    today_transactions: int
    avg_bill_value: float
    conversion_rate_pct: float
    active_queues_count: int
    avg_wait_time_sec: int
    active_alerts_count: int
    critical_alerts_count: int
    edge_device_health: str # optimal, degraded, offline
    camera_health_pct: float
    pos_sync_status: str # live, delayed, offline
    estimated_roi_gain: float

class HourlyTrafficPoint(BaseModel):
    hour: str
    current_today: int
    yesterday: int
    last_week_avg: int
    predicted: int

class TopAIInsight(BaseModel):
    id: str
    severity: str # critical, high, medium, low
    category: str
    title: str
    problem: str
    explanation: str
    recommendation: str
    expected_impact: str
    action_id: Optional[str] = None
    created_at: str

# Action Center
class ActionItemCreate(BaseModel):
    title: str
    description: Optional[str] = ''
    severity: str = 'high'
    assigned_to: Optional[str] = 'Shift Manager'
    deadline: Optional[str] = '15 minutes'
    store_id: Optional[str] = None

class ActionOutcomeCreate(BaseModel):
    action_item_id: str
    did_solve_problem: bool
    user_rating: int = 5
    baseline_metric_name: str
    baseline_value: float
    post_action_value: float
    estimated_roi_impact: str
    feedback_notes: str = ''

class ActionItemUpdate(BaseModel):
    status: Optional[str] = None # open, in_progress, completed, dismissed
    assigned_to: Optional[str] = None
    resolved_by: Optional[str] = None

class ActionItemResponse(BaseModel):
    id: str
    store_id: str
    recommendation_id: Optional[str] = None
    title: str
    description: str
    severity: str
    status: str
    assigned_to: str
    deadline: str
    completed_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    evidence: Optional[str] = None
    predicted_impact: Optional[str] = None
    recommended_action: Optional[str] = None
    outcome: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

# Customer Analytics
class ZoneTraffic(BaseModel):
    zone_name: str
    visitor_count: int
    avg_dwell_sec: int
    congestion_score: float

class CustomerJourneyFlow(BaseModel):
    path_name: str
    percentage: float
    avg_total_dwell_min: float
    steps: List[str]

# Queue Analytics
class CounterQueueStatus(BaseModel):
    counter_number: int
    cashier_name: str
    status: str # active, closed, congested
    current_queue_len: int
    avg_wait_time_sec: int
    predicted_surge_in_mins: Optional[int] = None
    recommendation: Optional[str] = None

# Inventory & Expiry
class InventoryItemSummary(BaseModel):
    product_id: str
    name: str
    sku: str
    category: str
    current_stock: int
    min_stock_threshold: int
    predicted_stockout_hours: Optional[float] = None
    stockout_risk: str # high, medium, low
    recommended_reorder_qty: int
    lead_time_days: int
    reasoning: str
    expiry_date: Optional[str] = None
    days_to_expiry: Optional[int] = None

# Sales & Margin Intelligence
class ProductMarginAnalysis(BaseModel):
    product_name: str
    category: str
    units_sold: int
    revenue: float
    cost: float
    gross_margin_pct: float
    quadrant: str # High-Sales/High-Margin, High-Sales/Low-Margin, Low-Sales/High-Margin, Low-Sales/Low-Margin
    recommendation: str

# Forecast Point
class ForecastPoint(BaseModel):
    date: str
    actual_demand: Optional[int] = None
    forecast_demand: int
    upper_bound: int
    lower_bound: int
    confidence_score: float

# IoT Sensor
class SensorReading(BaseModel):
    id: str
    name: str
    sensor_type: str
    location: str
    current_value: float
    unit: str
    min_threshold: float
    max_threshold: float
    status: str
    trend: str # stable, rising, drifting, falling

# AI Assistant Chat
class AIChatQuery(BaseModel):
    question: str
    context_filters: Optional[Dict[str, Any]] = None

class AIChatResponse(BaseModel):
    answer: str
    grounded_metrics: Dict[str, Any]
    action_suggestions: List[str]
    confidence: float
    is_simulated_hardware: bool = True

# Store Layout & Digital Twin
class LayoutZoneDTO(BaseModel):
    id: str
    name: str
    zone_type: str
    x: float
    y: float
    width: float
    height: float
    color: str
    current_occupancy: int
    dwell_intensity: float

class WhatIfSimulationRequest(BaseModel):
    source_zone: str
    target_zone: str
    item_category: str

class WhatIfSimulationResult(BaseModel):
    estimated_traffic_change_pct: float
    estimated_sales_impact_usd: float
    projected_dwell_time_change_sec: int
    confidence_level: float
    analysis_explanation: str
