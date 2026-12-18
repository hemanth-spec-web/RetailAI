"""
Tool Registry and Dispatcher for Retail AI Assistant.
Manages tool definitions, metadata schemas, declarative Gemini function definitions, and safe scoped dispatch.
"""

from typing import Dict, Any, List, Callable
from sqlalchemy.ext.asyncio import AsyncSession
import app.ai.tools as ai_tools


# Declarative registry mapping tool names to functions and descriptions
TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    # Sales Tools
    "get_sales_summary": {
        "fn": ai_tools.get_sales_summary,
        "description": "Get current store sales total, transaction count, average order value, and comparison to prior period.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday", "7d", "30d"], "description": "Time period"}
            }
        },
        "keywords": ["sale", "revenue", "income", "money", "performance", "today", "yesterday", "how much", "financial"]
    },
    "get_sales_trend": {
        "fn": ai_tools.get_sales_trend,
        "description": "Get daily sales revenue trend for the store over the past N days.",
        "parameters": {
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Number of days in the past (default 7)"}
            }
        },
        "keywords": ["trend", "history", "trajectory", "growth", "over time", "past week", "past month"]
    },
    "get_category_sales": {
        "fn": ai_tools.get_category_sales,
        "description": "Get sales breakdown and percentages grouped by product category.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday", "7d", "30d"], "description": "Time period"}
            }
        },
        "keywords": ["category", "categories", "department", "produce", "bakery", "dairy", "meat"]
    },
    "get_top_products": {
        "fn": ai_tools.get_top_products,
        "description": "Get top-selling products ranked by revenue or units sold.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of top products (default 5)"},
                "period": {"type": "string", "enum": ["today", "yesterday", "7d", "30d"], "description": "Time period"}
            }
        },
        "keywords": ["top", "best seller", "best-selling", "popular", "top product", "item"]
    },
    "get_average_basket": {
        "fn": ai_tools.get_average_basket,
        "description": "Get average basket size (items per transaction) and average basket value.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday", "7d", "30d"], "description": "Time period"}
            }
        },
        "keywords": ["basket", "aov", "average order", "items per transaction", "cart size"]
    },

    # Inventory Tools
    "get_inventory_status": {
        "fn": ai_tools.get_inventory_status,
        "description": "Get overall inventory valuation, SKU count, and healthy vs low stock item counts.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["inventory", "stock", "warehouse", "valuation", "skus", "total stock"]
    },
    "get_low_stock_items": {
        "fn": ai_tools.get_low_stock_items,
        "description": "List items whose current stock is at or below minimum threshold.",
        "parameters": {
            "type": "object",
            "properties": {
                "threshold": {"type": "integer", "description": "Custom threshold filter"}
            }
        },
        "keywords": ["low stock", "running out", "reorder", "shortage", "depleted"]
    },
    "get_stockout_risks": {
        "fn": ai_tools.get_stockout_risks,
        "description": "Get items with high risk of stockout within the next 24-72 hours based on burn rate.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["stockout", "out of stock", "run out", "danger", "risk", "critical stock"]
    },
    "get_inventory_velocity": {
        "fn": ai_tools.get_inventory_velocity,
        "description": "Get fast-moving vs slow-moving/dead-stock items.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Max items to return (default 10)"}
            }
        },
        "keywords": ["velocity", "fast moving", "slow moving", "dead stock", "turnover"]
    },
    "get_expiry_risks": {
        "fn": ai_tools.get_expiry_risks,
        "description": "Get perishable products nearing expiration date requiring markdowns or rotation.",
        "parameters": {
            "type": "object",
            "properties": {
                "days_ahead": {"type": "integer", "description": "Days until expiration (default 7)"}
            }
        },
        "keywords": ["expiry", "expiration", "perishable", "spoilage", "markdown", "waste"]
    },

    # Footfall & Customer Flow
    "get_footfall_summary": {
        "fn": ai_tools.get_footfall_summary,
        "description": "Get total visitor traffic, conversion rate, and store entry counts.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday", "7d", "30d"], "description": "Time period"}
            }
        },
        "keywords": ["footfall", "traffic", "visitors", "customers", "entries", "walk-in", "conversion"]
    },
    "get_hourly_traffic": {
        "fn": ai_tools.get_hourly_traffic,
        "description": "Get hourly breakdown of customer visits and store occupancy.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday"], "description": "Time period"}
            }
        },
        "keywords": ["hourly", "traffic by hour", "rush", "occupancy"]
    },
    "get_peak_hours": {
        "fn": ai_tools.get_peak_hours,
        "description": "Get identified peak traffic hours and recommended staffing alignment.",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "yesterday", "7d"], "description": "Time period"}
            }
        },
        "keywords": ["peak", "busy hour", "rush hour", "busiest", "staffing"]
    },
    "get_customer_flow": {
        "fn": ai_tools.get_customer_flow,
        "description": "Get zone-by-zone customer flow, dwell time, and heatmap bottleneck data.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["flow", "dwell", "zones", "heatmap", "aisle", "bottleneck"]
    },

    # Queues & Checkout
    "get_queue_status": {
        "fn": ai_tools.get_queue_status,
        "description": "Get real-time checkout queue lengths, active lanes, and current wait times.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["queue", "line", "checkout", "cashier", "registers", "lanes"]
    },
    "get_queue_wait_times": {
        "fn": ai_tools.get_queue_wait_times,
        "description": "Get current and average customer queue wait times and SLA breaches.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["wait time", "waiting", "sla", "delay", "long line"]
    },
    "get_queue_history": {
        "fn": ai_tools.get_queue_history,
        "description": "Get historical queue congestion incidents over the past N hours.",
        "parameters": {
            "type": "object",
            "properties": {
                "hours": {"type": "integer", "description": "Hours of history (default 24)"}
            }
        },
        "keywords": ["queue history", "congestion history", "past queues"]
    },

    # Margins & Profitability
    "get_margin_summary": {
        "fn": ai_tools.get_margin_summary,
        "description": "Get store gross profit margin %, total gross profit, and cost of goods sold.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["margin", "profit", "cogs", "gross margin", "profitability", "earnings"]
    },
    "get_category_margin": {
        "fn": ai_tools.get_category_margin,
        "description": "Get gross profit margin breakdown by product category.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["category margin", "department profit", "margin by category"]
    },
    "get_high_sales_low_margin_products": {
        "fn": ai_tools.get_high_sales_low_margin_products,
        "description": "Identify high-volume products with thin margins that may erode profitability.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Max items (default 5)"}
            }
        },
        "keywords": ["low margin high sales", "thin margin", "unprofitable volume", "loss leader"]
    },
    "get_high_margin_low_sales_products": {
        "fn": ai_tools.get_high_margin_low_sales_products,
        "description": "Identify high-margin products with low sales volume (promotion opportunities).",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Max items (default 5)"}
            }
        },
        "keywords": ["high margin low sales", "promotion opportunity", "hidden gem", "boost"]
    },

    # Alerts & Anomaly Tools
    "get_active_alerts": {
        "fn": ai_tools.get_active_alerts,
        "description": "Get active unacknowledged store operational, inventory, and IoT alerts.",
        "parameters": {
            "type": "object",
            "properties": {
                "severity": {"type": "string", "enum": ["critical", "high", "medium", "low"], "description": "Filter by severity"}
            }
        },
        "keywords": ["alert", "warning", "issue", "problem", "incident", "anomaly", "critical", "danger"]
    },
    "get_recent_alerts": {
        "fn": ai_tools.get_recent_alerts,
        "description": "Get recent alert history across all categories.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of alerts (default 10)"}
            }
        },
        "keywords": ["recent alerts", "past alerts", "incident log"]
    },

    # Predictive & Forecasting Tools
    "get_demand_forecast": {
        "fn": ai_tools.get_demand_forecast,
        "description": "Get predicted sales demand and traffic forecasts for the upcoming days.",
        "parameters": {
            "type": "object",
            "properties": {
                "days_ahead": {"type": "integer", "description": "Forecast horizon in days (default 7)"}
            }
        },
        "keywords": ["forecast", "prediction", "upcoming", "tomorrow", "next week", "future demand", "expected"]
    },
    "get_stockout_forecast": {
        "fn": ai_tools.get_stockout_forecast,
        "description": "Get predicted SKU stockout timeline over next 3-7 days.",
        "parameters": {
            "type": "object",
            "properties": {
                "horizon_days": {"type": "integer", "description": "Horizon in days (default 3)"}
            }
        },
        "keywords": ["stockout forecast", "predicted stockout", "run out soon"]
    },

    # Revenue Intelligence & Closed-Loop ROI Tools
    "get_revenue_opportunities": {
        "fn": ai_tools.get_revenue_opportunities,
        "description": "Get all active operational opportunities and revenue optimization levers.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["opportunity", "opportunities", "levers", "upside", "revenue opportunity", "money on the table", "improve sales"]
    },
    "get_revenue_at_risk": {
        "fn": ai_tools.get_revenue_at_risk,
        "description": "Get total estimated revenue at risk and breakdown across queues, stockouts, and perishables.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["costing us money", "revenue at risk", "losing money", "risk", "financial risk", "how much at risk", "lost revenue"]
    },
    "get_value_protected": {
        "fn": ai_tools.get_value_protected,
        "description": "Get measured value protected and financial ROI from completed store manager actions.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["value protected", "money saved", "roi", "saved", "protected", "recovered", "did opening", "help", "impact of action"]
    },
    "get_action_effectiveness": {
        "fn": ai_tools.get_action_effectiveness,
        "description": "Get resolution rate, average response time, and wait-time reduction metrics of deployed actions.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["effectiveness", "action performance", "how well", "resolution time", "efficacy", "did it work"]
    },
    "get_top_business_risks": {
        "fn": ai_tools.get_top_business_risks,
        "description": "Get top prioritized business risks ranked by financial impact that should be solved first.",
        "parameters": {"type": "object", "properties": {}},
        "keywords": ["solve first", "top risk", "priority", "worst problem", "biggest issue", "what should i do first", "urgent problem"]
    },
}


def get_gemini_tool_declarations() -> List[Dict[str, Any]]:
    """
    Export all registered tools formatted as Google Gemini function declarations.
    """
    declarations = []
    for name, meta in TOOL_REGISTRY.items():
        declarations.append({
            "name": name,
            "description": meta["description"],
            "parameters": meta.get("parameters", {"type": "object", "properties": {}})
        })
    return declarations


def select_tools_by_intent(query: str, max_tools: int = 4) -> List[str]:
    """
    Deterministic/heuristic tool selector that matches user query tokens and intents
    to relevant database tools. Always provides fallback tool discovery.
    """
    q_lower = query.lower()
    scores: Dict[str, int] = {}

    # Check for general overview queries
    if any(term in q_lower for term in ["overview", "summary", "how is the store doing", "status", "everything", "report", "dashboard"]):
        return ["get_sales_summary", "get_inventory_status", "get_queue_status", "get_active_alerts"]

    for tool_name, meta in TOOL_REGISTRY.items():
        score = 0
        for kw in meta.get("keywords", []):
            if kw in q_lower:
                score += 3
        # Check tool name tokens
        for token in tool_name.split("_"):
            if len(token) > 2 and token in q_lower:
                score += 1
        if score > 0:
            scores[tool_name] = score

    if not scores:
        # Default essential operational baseline
        return ["get_sales_summary", "get_active_alerts"]

    # Sort tools by match score descending
    sorted_tools = sorted(scores.keys(), key=lambda t: scores[t], reverse=True)
    return sorted_tools[:max_tools]


async def dispatch_tool(tool_name: str, params: Dict[str, Any], store_id: str, db: AsyncSession) -> Dict[str, Any]:
    """
    Safely execute a tool with the authorized store_id and active database session.
    The LLM cannot override or forge store_id or db.
    """
    if tool_name not in TOOL_REGISTRY:
        return {
            "error": f"Tool '{tool_name}' not found in registry.",
            "success": False
        }

    tool_info = TOOL_REGISTRY[tool_name]
    fn: Callable = tool_info["fn"]

    try:
        # Pass store_id, db, and any valid keyword parameters
        valid_props = tool_info.get("parameters", {}).get("properties", {})
        filtered_params = {k: v for k, v in params.items() if k in valid_props}
        
        result = await fn(store_id=store_id, db=db, **filtered_params)
        return {
            "tool": tool_name,
            "success": True,
            "data": result
        }
    except Exception as e:
        return {
            "tool": tool_name,
            "success": False,
            "error": str(e)
        }
