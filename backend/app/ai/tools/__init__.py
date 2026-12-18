from app.ai.tools.sales import (
    get_sales_summary,
    get_sales_trend,
    get_category_sales,
    get_top_products,
    get_average_basket,
)
from app.ai.tools.inventory import (
    get_inventory_status,
    get_low_stock_items,
    get_stockout_risks,
    get_inventory_velocity,
    get_expiry_risks,
)
from app.ai.tools.footfall import (
    get_footfall_summary,
    get_hourly_traffic,
    get_peak_hours,
    get_customer_flow,
)
from app.ai.tools.queues import (
    get_queue_status,
    get_queue_history,
    get_queue_wait_times,
)
from app.ai.tools.margins import (
    get_margin_summary,
    get_category_margin,
    get_high_sales_low_margin_products,
    get_high_margin_low_sales_products,
)
from app.ai.tools.alerts import (
    get_active_alerts,
    get_recent_alerts,
)
from app.ai.tools.forecasts import (
    get_demand_forecast,
    get_stockout_forecast,
)
from app.ai.tools.revenue_intelligence import (
    get_revenue_opportunities,
    get_revenue_at_risk,
    get_value_protected,
    get_action_effectiveness,
    get_top_business_risks,
)
