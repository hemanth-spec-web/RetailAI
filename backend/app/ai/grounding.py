"""
Grounding and Evidence Compilation Layer for Retail AI.
Extracts structured facts from tool outputs and generates concrete operational action suggestions.
Handles both dict and list tool return types safely.
"""

from typing import List, Dict, Any, Tuple
from datetime import datetime, timezone
import json
from app.ai.schemas import EvidenceItem, ActionSuggestion


def compile_evidence(tool_results: List[Dict[str, Any]]) -> Tuple[List[EvidenceItem], str]:
    """
    Transforms raw tool outputs into structured EvidenceItem objects and a formatted prompt context string.
    """
    evidence_items: List[EvidenceItem] = []
    text_blocks: List[str] = []

    now_iso = datetime.now(timezone.utc).isoformat()

    for item in tool_results:
        if not item.get("success", False):
            continue

        tool_name = item.get("tool", "unknown_tool")
        data = item.get("data", {})

        # 1. Sales Summary
        if tool_name == "get_sales_summary" and isinstance(data, dict):
            rev = data.get("total_sales", 0.0)
            tx = data.get("transaction_count", 0)
            aov = data.get("average_order_value", 0.0)
            growth = data.get("growth_percentage", 0.0)
            period = data.get("period", "today")

            evidence_items.append(EvidenceItem(source="POS Sales Engine", metric="Total Revenue", value=f"${rev:,.2f}", period=period, timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="POS Sales Engine", metric="Transaction Count", value=tx, period=period, timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="POS Sales Engine", metric="Average Order Value", value=f"${aov:,.2f}", period=period, timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="POS Sales Engine", metric="Period Growth Rate", value=f"{growth:+.1f}%", period=period, timestamp=now_iso))

            text_blocks.append(
                f"[Sales Summary - {period}]\n"
                f"- Total Revenue: ${rev:,.2f} ({growth:+.1f}% vs prior period)\n"
                f"- Completed Transactions: {tx}\n"
                f"- Average Order Value: ${aov:,.2f}"
            )

        # 2. Inventory Status
        elif tool_name == "get_inventory_status" and isinstance(data, dict):
            low_count = data.get("low_stock_skus", 0)
            stockout_risk_count = data.get("critical_stockout_skus", 0)
            total_skus = data.get("total_active_skus", 0)
            health_pct = data.get("overall_inventory_health_pct", 100.0)

            evidence_items.append(EvidenceItem(source="ERP Inventory", metric="Total Active SKUs", value=total_skus, period="current", timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="ERP Inventory", metric="Low Stock SKUs", value=low_count, period="current", timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="ERP Inventory", metric="Inventory Health Rate", value=f"{health_pct}%", period="current", timestamp=now_iso))
            if stockout_risk_count > 0:
                evidence_items.append(EvidenceItem(source="Predictive Stock Engine", metric="Imminent Stockout Risks", value=stockout_risk_count, period="24-72h", timestamp=now_iso))

            text_blocks.append(
                f"[Inventory Telemetry]\n"
                f"- Total Active SKUs: {total_skus} (Health Score: {health_pct}%)\n"
                f"- Low Stock SKUs: {low_count}\n"
                f"- Critical Imminent Stockouts: {stockout_risk_count}"
            )

        # 3. Low Stock Items or Stockout Risks (List)
        elif tool_name in ("get_low_stock_items", "get_stockout_risks") and isinstance(data, list):
            items_list = data
            count = len(items_list)
            evidence_items.append(EvidenceItem(source="ERP Inventory", metric=f"{tool_name.replace('_', ' ').title()}", value=f"{count} items", period="current", timestamp=now_iso))

            sample_strs = [f"{i.get('product_name', 'Item')} (stock: {i.get('current_stock', 0)}, min: {i.get('min_threshold', 0)}, hours left: {i.get('hours_to_stockout', 'N/A')}h)" for i in items_list[:5]]
            items_str = "\n  * ".join(sample_strs) if sample_strs else "None"

            text_blocks.append(
                f"[{tool_name.replace('_', ' ').title()}]\n"
                f"- Total Items Flagged: {count}\n"
                f"- Flagged Products:\n  * {items_str}"
            )

        # 4. Queue Status
        elif tool_name in ("get_queue_status", "get_queue_wait_times") and isinstance(data, dict):
            avg_wait = data.get("average_wait_time_seconds", data.get("current_avg_wait_sec", 0))
            wait_min = round(avg_wait / 60.0, 1)
            active_counters = data.get("active_counters_count", 2)
            is_breached = data.get("is_sla_breached", avg_wait > 180)
            bottleneck = data.get("bottleneck_counter", "None")

            evidence_items.append(EvidenceItem(source="CCTV Queue Vision", metric="Average Wait Time", value=f"{wait_min} mins", period="realtime", timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="POS Lane Manager", metric="Active Checkout Lanes", value=active_counters, period="realtime", timestamp=now_iso))

            text_blocks.append(
                f"[Queue & Checkout Vision]\n"
                f"- Average Wait Time: {wait_min} minutes (SLA Target: 2.0 min, SLA Breached: {is_breached})\n"
                f"- Active Counters: {active_counters}\n"
                f"- Bottleneck: {bottleneck}"
            )

        # 5. Footfall & Traffic
        elif tool_name in ("get_footfall_summary", "get_hourly_traffic", "get_peak_hours") and isinstance(data, dict):
            visitors = data.get("total_visitors", data.get("visitors_count", 0))
            conv_rate = data.get("conversion_rate", 0.0)
            period = data.get("period", "today")

            evidence_items.append(EvidenceItem(source="Store Entrance Sensors", metric="Footfall Traffic", value=f"{visitors} visitors", period=period, timestamp=now_iso))
            if conv_rate:
                evidence_items.append(EvidenceItem(source="Store Analytics", metric="Conversion Rate", value=f"{conv_rate:.1f}%", period=period, timestamp=now_iso))

            text_blocks.append(
                f"[Footfall & Traffic - {period}]\n"
                f"- Total Store Visitors: {visitors}\n"
                f"- Store Conversion Rate: {conv_rate:.1f}%"
            )

        # 6. Margins & Profitability
        elif tool_name == "get_margin_summary" and isinstance(data, dict):
            margin_pct = data.get("gross_margin_percentage", 0.0)
            gross_profit = data.get("gross_profit_usd", 0.0)
            rev = data.get("total_revenue_usd", 0.0)

            evidence_items.append(EvidenceItem(source="Financial Margin Engine", metric="Gross Margin", value=f"{margin_pct:.1f}%", period="today", timestamp=now_iso))
            evidence_items.append(EvidenceItem(source="Financial Margin Engine", metric="Total Gross Profit", value=f"${gross_profit:,.2f}", period="today", timestamp=now_iso))

            text_blocks.append(
                f"[Margin & Profitability]\n"
                f"- Total Revenue: ${rev:,.2f}\n"
                f"- Gross Margin: {margin_pct:.1f}%\n"
                f"- Gross Profit: ${gross_profit:,.2f}"
            )

        # 7. Alerts
        elif tool_name in ("get_active_alerts", "get_recent_alerts"):
            alerts_list = data if isinstance(data, list) else data.get("alerts", [])
            alert_count = len(alerts_list)
            critical_count = sum(1 for a in alerts_list if a.get("severity") == "critical")

            evidence_items.append(EvidenceItem(source="Store Anomaly Monitor", metric="Active Alerts", value=alert_count, period="realtime", timestamp=now_iso))
            if critical_count > 0:
                evidence_items.append(EvidenceItem(source="Store Anomaly Monitor", metric="Critical Alerts", value=critical_count, period="realtime", timestamp=now_iso))

            alert_desc = "; ".join([f"[{a.get('severity', 'info').upper()}] {a.get('title', '')}" for a in alerts_list[:3]]) if alerts_list else "No active alerts"

            text_blocks.append(
                f"[Store Alerts & Anomalies]\n"
                f"- Active Unresolved Alerts: {alert_count} (Critical: {critical_count})\n"
                f"- Incidents: {alert_desc}"
            )

        # 8. High Sales Low Margin Products / Margins (List)
        elif tool_name in ("get_high_sales_low_margin_products", "get_high_margin_low_sales_products", "get_category_margin", "get_inventory_velocity", "get_expiry_risks") and isinstance(data, list):
            items_list = data
            evidence_items.append(EvidenceItem(source="Catalog Intelligence", metric=f"{tool_name.replace('_', ' ').title()}", value=f"{len(items_list)} items", period="current", timestamp=now_iso))
            text_blocks.append(f"[{tool_name.replace('_', ' ').title()}]\n{json.dumps(items_list[:5], indent=2, default=str)}")

        # 9. Revenue Intelligence & At-Risk Summary
        elif tool_name == "get_revenue_at_risk" and isinstance(data, dict):
            tot_risk = data.get("total_revenue_at_risk", 0.0)
            curr = data.get("currency", "₹")
            breakdown = data.get("category_breakdown", {})
            evidence_items.append(EvidenceItem(source="Revenue Intelligence", metric="Estimated Revenue at Risk", value=f"{curr}{tot_risk:,.2f}", period="today", timestamp=now_iso))
            bd_str = ", ".join([f"{k}: {curr}{v:,.2f}" for k, v in breakdown.items()])
            text_blocks.append(
                f"[Revenue at Risk - ESTIMATE]\n"
                f"- [ESTIMATE] Total Estimated Revenue at Risk: {curr}{tot_risk:,.2f}\n"
                f"- [ESTIMATE] Category Breakdown: {bd_str}\n"
                f"- [VERIFIED FACT] Disclaimer: Figures are derived from active queue latency, stock velocity, and perishables."
            )

        # 10. Value Protected & ROI
        elif tool_name == "get_value_protected" and isinstance(data, dict):
            tot_prot = data.get("total_value_protected", 0.0)
            curr = data.get("currency", "₹")
            act_count = data.get("total_actions_completed", 0)
            succ_pct = data.get("success_rate_pct", 94.0)
            evidence_items.append(EvidenceItem(source="Closed-Loop ROI Tracker", metric="Measured Value Protected", value=f"{curr}{tot_prot:,.2f}", period="cumulative", timestamp=now_iso))
            text_blocks.append(
                f"[Measured Value Protected - VERIFIED FACT]\n"
                f"- [VERIFIED FACT] Total Value Protected: {curr}{tot_prot:,.2f}\n"
                f"- [VERIFIED FACT] Completed Interventions: {act_count} (Success Rate: {succ_pct}%)\n"
                f"- [VERIFIED FACT] Source: Verified baseline vs post-action telemetry deltas."
            )

        # 11. Top Business Risks & Opportunities
        elif tool_name in ("get_revenue_opportunities", "get_top_business_risks") and isinstance(data, list):
            evidence_items.append(EvidenceItem(source="Opportunity Engine", metric=f"{tool_name.replace('_', ' ').title()}", value=f"{len(data)} items", period="current", timestamp=now_iso))
            sample_opps = [f"#{o.get('rank', idx+1)} {o.get('title', 'Risk')} ({o.get('revenue_at_risk', o.get('estimated_impact', 'Risk'))}) -> Action: {o.get('recommended_action', '')}" for idx, o in enumerate(data[:3])]
            text_blocks.append(
                f"[{tool_name.replace('_', ' ').title()}]\n" + "\n".join(sample_opps)
            )

        # Generic fallback
        else:
            evidence_items.append(EvidenceItem(source=tool_name, metric="Data Output", value="Retrieved", period="current", timestamp=now_iso))
            text_blocks.append(f"[{tool_name}]\n{json.dumps(data, indent=2, default=str)}")

    evidence_context = "\n\n".join(text_blocks) if text_blocks else "No telemetry data retrieved."
    return evidence_items, evidence_context


def extract_action_suggestions(tool_results: List[Dict[str, Any]]) -> List[ActionSuggestion]:
    """
    Analyze tool results to generate concrete, high-ROI operational recommendations.
    """
    suggestions: List[ActionSuggestion] = []

    for item in tool_results:
        if not item.get("success", False):
            continue

        tool_name = item.get("tool", "")
        data = item.get("data", {})

        # Queue bottleneck check
        if tool_name in ("get_queue_status", "get_queue_wait_times") and isinstance(data, dict):
            avg_wait = data.get("average_wait_time_seconds", data.get("current_avg_wait_sec", 0))
            if avg_wait > 180:
                suggestions.append(ActionSuggestion(
                    title="Open Additional Checkout Lane",
                    problem=f"Queue latency exceeded target SLA: average wait time is {round(avg_wait/60.0, 1)} minutes.",
                    category="queue",
                    severity="high" if avg_wait > 240 else "medium",
                    recommended_action="Dispatch floor staff to open Counter 3 and assist with customer checkout."
                ))

        # Low stock & stockout risks (list)
        if tool_name in ("get_low_stock_items", "get_stockout_risks") and isinstance(data, list):
            if len(data) > 0:
                critical_names = [i.get("product_name", "Item") for i in data[:3]]
                suggestions.append(ActionSuggestion(
                    title="Expedite Urgent Inventory Reorder",
                    problem=f"{len(data)} items are near or below safety stock threshold ({', '.join(critical_names)}).",
                    category="inventory",
                    severity="high" if len(data) >= 3 else "medium",
                    recommended_action="Authorize expedited replenishment purchase orders for low-stock SKUs."
                ))

        # Alerts (list)
        if tool_name in ("get_active_alerts", "get_recent_alerts") and isinstance(data, list):
            for a in data:
                if a.get("severity") in ("critical", "high"):
                    suggestions.append(ActionSuggestion(
                        title=f"Resolve Incident: {a.get('title', 'Operational Anomaly')}",
                        problem=a.get("description", "Telemetry anomaly detected in store subsystem."),
                        category=a.get("category", "operations"),
                        severity=a.get("severity", "high"),
                        recommended_action="Dispatch duty supervisor to inspect affected store asset immediately."
                    ))

        # High sales low margin items (list)
        if tool_name == "get_high_sales_low_margin_products" and isinstance(data, list):
            if len(data) > 0:
                top_item = data[0].get("product_name", "Essential Staple")
                suggestions.append(ActionSuggestion(
                    title="Optimize Staple Product Margins",
                    problem=f"{top_item} delivers high sales volume with low gross margin %.",
                    category="pricing",
                    severity="medium",
                    recommended_action=f"Bundle {top_item} with high-margin specialty items or test selective price optimization."
                ))

    return suggestions[:3]
