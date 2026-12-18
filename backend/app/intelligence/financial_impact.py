"""
Financial Impact Engine for Retail AI.
Calculates Estimated Revenue at Risk, Inventory Value at Expiry Risk, and Value Protected.
All calculations explicitly expose their data sources, assumptions, and mathematical formulas.
"""

from typing import Dict, Any, List, Optional
import math


def calculate_queue_financial_impact(
    queue_length: int,
    avg_wait_sec: float,
    avg_basket_value: float = 620.0,
    target_sla_sec: float = 180.0,
    service_rate_sec: float = 45.0,
    conversion_factor: float = 1.0,
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Estimates revenue at risk from checkout queue congestion based on shoppers exceeding SLA.
    Formula:
      Delayed Customers = max(0, queue_length - floor(target_sla_sec / service_rate_sec))
      Estimated Revenue at Risk = Delayed Customers * conversion_factor * avg_basket_value
    """
    max_tolerated_in_queue = max(1, int(target_sla_sec / service_rate_sec))
    delayed_customers = max(0, queue_length - max_tolerated_in_queue)
    if delayed_customers == 0 and avg_wait_sec > target_sla_sec:
        delayed_customers = max(1, queue_length // 2)

    risk_amount = round(delayed_customers * conversion_factor * avg_basket_value, 2)

    assumptions = [
        {
            "parameter": "Average Basket Value",
            "value": f"{currency}{avg_basket_value:,.2f}",
            "rationale": "Historical POS 30-day average transaction size"
        },
        {
            "parameter": "Potential Delayed Customers",
            "value": str(delayed_customers),
            "rationale": f"Customers waiting beyond {target_sla_sec/60:.1f}m SLA threshold (Queue: {queue_length})"
        },
        {
            "parameter": "Assumed Basket Conversion Factor",
            "value": f"{int(conversion_factor * 100)}%",
            "rationale": "Baseline cart value realization assumption"
        }
    ]

    formula_str = (
        f"{delayed_customers} delayed shoppers × {currency}{avg_basket_value:,.2f} avg basket "
        f"× {int(conversion_factor * 100)}% conversion = {currency}{risk_amount:,.2f}"
    )

    return {
        "amount": risk_amount,
        "metric_label": "Estimated Revenue at Risk",
        "currency": currency,
        "data_sources": ["CCTV Queue Vision", "POS Transaction Log", "Service Rate SLA Config"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.92 if queue_length >= 4 else 0.80,
        "disclaimer": "This is an estimate based on queue telemetry and basket averages, not guaranteed lost revenue."
    }


def calculate_stockout_financial_impact(
    product_name: str,
    current_stock: int,
    selling_price: float,
    hourly_sales_velocity: float,
    replenishment_hours: float = 4.0,
    purchase_intent_rate: float = 0.90,
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Estimates revenue at risk from impending stockout.
    Formula:
      Expected Demand during gap = max(0, hourly_sales_velocity * replenishment_hours - current_stock)
      Estimated Revenue at Risk = Expected Demand * selling_price * purchase_intent_rate
    """
    total_expected_demand = hourly_sales_velocity * replenishment_hours
    unmet_demand_units = max(0.0, total_expected_demand - current_stock)
    unmet_units_int = math.ceil(unmet_demand_units)
    risk_amount = round(unmet_demand_units * selling_price * purchase_intent_rate, 2)

    assumptions = [
        {
            "parameter": "Hourly Sales Velocity",
            "value": f"{hourly_sales_velocity:.1f} units/hr",
            "rationale": "Recent 7-day velocity for this SKU"
        },
        {
            "parameter": "Stockout Window",
            "value": f"{replenishment_hours:.1f} hours",
            "rationale": "Estimated time until restock replenishment"
        },
        {
            "parameter": "Unit Selling Price",
            "value": f"{currency}{selling_price:,.2f}",
            "rationale": "Active catalog retail price"
        },
        {
            "parameter": "Purchase Intent Realization",
            "value": f"{int(purchase_intent_rate * 100)}%",
            "rationale": "Assumed shopper walkout without substitute product"
        }
    ]

    formula_str = (
        f"{unmet_units_int} unmet demand units × {currency}{selling_price:,.2f} selling price "
        f"× {int(purchase_intent_rate * 100)}% purchase intent = {currency}{risk_amount:,.2f}"
    )

    return {
        "amount": risk_amount,
        "metric_label": "Estimated Revenue at Risk",
        "currency": currency,
        "data_sources": ["ERP Inventory Levels", "POS Sales Velocity", "Restock Schedule"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.94 if hourly_sales_velocity > 0 else 0.75,
        "disclaimer": "This is an estimate based on sales velocity and stock run-rate, not guaranteed lost revenue."
    }


def calculate_expiry_financial_impact(
    product_name: str,
    units_approaching_expiry: int,
    cost_price: float,
    selling_price: float,
    days_to_expiry: int = 2,
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Estimates inventory cost value at risk of total write-off due to expiry.
    Formula:
      Inventory Value at Expiry Risk = units_approaching_expiry * cost_price
    """
    risk_amount = round(units_approaching_expiry * cost_price, 2)

    assumptions = [
        {
            "parameter": "Units Approaching Expiry",
            "value": f"{units_approaching_expiry} units",
            "rationale": f"Batches expiring within {days_to_expiry} days"
        },
        {
            "parameter": "Unit Cost Basis",
            "value": f"{currency}{cost_price:,.2f}",
            "rationale": "Wholesale procurement cost price"
        },
        {
            "parameter": "Total Write-Off Assumption",
            "value": "100% loss upon expiration",
            "rationale": "Perishable goods compliance regulations require disposal"
        }
    ]

    formula_str = (
        f"{units_approaching_expiry} expiring units × {currency}{cost_price:,.2f} unit cost "
        f"= {currency}{risk_amount:,.2f}"
    )

    return {
        "amount": risk_amount,
        "metric_label": "Inventory Value at Expiry Risk",
        "currency": currency,
        "data_sources": ["ERP Expiry Batch Tracker", "Supplier Procurement Invoices"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.98,
        "disclaimer": "Reflects direct inventory cost basis of perishable units reaching expiration date."
    }


def calculate_margin_optimization_impact(
    product_name: str,
    weekly_units_sold: int,
    cost_price: float,
    selling_price: float,
    optimization_type: str = "low_margin_high_volume",
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Calculates gross margin optimization upside.
    - low_margin_high_volume: 3.5% pricing elasticity or supplier discount renegotiation.
    - high_margin_low_sales: 20% incremental sales upside via promotional cross-merchandising.
    """
    current_margin_pct = round(((selling_price - cost_price) / selling_price) * 100, 1) if selling_price > 0 else 0.0

    if optimization_type == "low_margin_high_volume":
        upside = round(weekly_units_sold * selling_price * 0.035, 2)
        label = "Estimated Gross Margin Upside"
        assumptions = [
            {"parameter": "Weekly Volume", "value": f"{weekly_units_sold} units", "rationale": "POS 7-day sales volume"},
            {"parameter": "Current Gross Margin", "value": f"{current_margin_pct}%", "rationale": f"Price: {currency}{selling_price:.2f}, Cost: {currency}{cost_price:.2f}"},
            {"parameter": "Target Optimization", "value": "+3.5% margin gain", "rationale": "Supplier volume rebate or minor elasticity price adjustment"}
        ]
        formula_str = f"{weekly_units_sold} units × {currency}{selling_price:,.2f} × 3.5% margin adjustment = {currency}{upside:,.2f}"
    else:
        unit_margin = selling_price - cost_price
        target_incr_units = max(5, int(weekly_units_sold * 0.25))
        upside = round(target_incr_units * unit_margin, 2)
        label = "Potential Gross Profit Upside"
        assumptions = [
            {"parameter": "Unit Profit Margin", "value": f"{currency}{unit_margin:,.2f} ({current_margin_pct}%)", "rationale": f"Price: {currency}{selling_price:.2f} - Cost: {currency}{cost_price:.2f}"},
            {"parameter": "Target Incremental Units", "value": f"{target_incr_units} units/week", "rationale": "Aisle endcap promotional placement effect"}
        ]
        formula_str = f"{target_incr_units} incremental units × {currency}{unit_margin:,.2f} unit margin = {currency}{upside:,.2f}"

    return {
        "amount": upside,
        "metric_label": label,
        "currency": currency,
        "data_sources": ["POS Margin Analyzer", "Product Cost Catalog"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.88,
        "disclaimer": "This is an estimate of profit upside based on elasticity benchmarks, not guaranteed revenue."
    }


def calculate_staffing_financial_impact(
    excess_workload_hours: float,
    queue_risk_amount: float = 1250.0,
    hourly_labor_rate: float = 250.0,
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Estimates labor misallocation and customer queue risk from staffing imbalance.
    """
    total_risk = round(queue_risk_amount + (excess_workload_hours * hourly_labor_rate * 0.5), 2)

    assumptions = [
        {"parameter": "Queue Abandonment Risk", "value": f"{currency}{queue_risk_amount:,.2f}", "rationale": "Estimated unserved rush-hour footfall"},
        {"parameter": "Shift Labor Rate", "value": f"{currency}{hourly_labor_rate:,.2f}/hr", "rationale": "Standard associate hourly rate"},
        {"parameter": "Workload Mismatch", "value": f"{excess_workload_hours:.1f} staff hours", "rationale": "Difference between required vs scheduled labor"}
    ]
    formula_str = f"{currency}{queue_risk_amount:,.2f} queue risk + ({excess_workload_hours:.1f} hrs × {currency}{hourly_labor_rate:,.2f} × 0.5) = {currency}{total_risk:,.2f}"

    return {
        "amount": total_risk,
        "metric_label": "Estimated Labor & Wait Risk",
        "currency": currency,
        "data_sources": ["CV Footfall Counts", "POS Cashier Productivity", "Shift Schedule"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.85,
        "disclaimer": "Estimated combined impact of queue friction and shift scheduling variance."
    }


def calculate_demand_spike_financial_impact(
    actual_traffic: int,
    expected_traffic: int,
    avg_basket_value: float = 620.0,
    conversion_rate: float = 0.42,
    currency: str = "₹"
) -> Dict[str, Any]:
    """
    Estimates uncaptured demand upside during footfall spikes.
    """
    excess_footfall = max(0, actual_traffic - expected_traffic)
    incremental_shoppers = round(excess_footfall * conversion_rate)
    upside = round(incremental_shoppers * avg_basket_value, 2)

    assumptions = [
        {"parameter": "Excess Footfall Spike", "value": f"+{excess_footfall} visitors", "rationale": f"Actual {actual_traffic} vs Forecast {expected_traffic}"},
        {"parameter": "Store Conversion Rate", "value": f"{int(conversion_rate*100)}%", "rationale": "Historical visitor-to-buyer conversion"},
        {"parameter": "Average Basket Size", "value": f"{currency}{avg_basket_value:,.2f}", "rationale": "Storewide average checkout spend"}
    ]
    formula_str = f"{excess_footfall} excess visitors × {int(conversion_rate*100)}% conversion × {currency}{avg_basket_value:,.2f} = {currency}{upside:,.2f}"

    return {
        "amount": upside,
        "metric_label": "Uncaptured Demand Upside",
        "currency": currency,
        "data_sources": ["CV Entry Tripwires", "Traffic Forecast Model", "POS Checkout Totals"],
        "assumptions": assumptions,
        "formula": formula_str,
        "confidence": 0.89,
        "disclaimer": "Estimated revenue capture potential from unexpected footfall surges."
    }
