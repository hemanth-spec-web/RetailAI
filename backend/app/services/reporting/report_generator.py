from datetime import datetime, timezone
from typing import Dict, Any

class ReportGeneratorService:
    def generate_daily_executive_summary(self, store_name: str, metrics: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "report_id": f"REP-DAILY-{now.strftime('%Y%m%d')}",
            "store_name": store_name,
            "generated_at": now.isoformat(),
            "report_type": "Daily Operations & AI Performance Audit",
            "executive_summary": (
                f"{store_name} recorded  in revenue across "
                f"{metrics.get('visitors', 412)} footfall visits with an average transaction value of "
                f". AI observation detected 4 operational risks, "
                f"of which 3 were resolved within target SLA, protecting an estimated  in revenue."
            ),
            "operational_highlights": [
                {"title": "Queue Surge Contained", "detail": "Opened Counter 3 during 6:30 PM rush; wait time dropped from 8.2m to 3.8m (53% gain)."},
                {"title": "Inventory Stockout Averted", "detail": "Auto-flagged Milk 1L low stock; replenishment arrived 2 hours before complete depletion."},
                {"title": "Cold Storage Telemetry", "detail": "Freezer 2 temperature drift caught at 3.8 C before threshold breach, saving perishable stock."}
            ],
            "kpi_table": {
                "Revenue": f"",
                "Visitors": metrics.get('visitors', 412),
                "Conversion Rate": f"{metrics.get('conversion', 43.8)}%",
                "Peak Traffic Hour": "18:30 - 19:30 (142 visits/hr)",
                "AI Recommendations Executed": "4 of 5 (80%)",
                "Net Estimated Value Generated": f""
            },
            "tomorrow_outlook": [
                "Expected Saturday traffic increase (+22% vs weekday).",
                "Pre-schedule 2 additional checkout staff for 12:00 PM - 3:00 PM and 6:00 PM - 8:30 PM.",
                "Review Bakery & Dairy inventory levels before 08:00 AM opening."
            ]
        }

report_service = ReportGeneratorService()
