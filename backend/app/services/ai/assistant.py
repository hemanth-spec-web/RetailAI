from typing import Dict, Any, List

class AIAssistantService:
    def answer_query(self, question: str, store_context: Dict[str, Any]) -> Dict[str, Any]:
        q_lower = question.lower()
        sales = store_context.get('sales', 4850.0)
        visitors = store_context.get('visitors', 382)
        occupancy = store_context.get('occupancy', 44)
        avg_bill = store_context.get('avg_bill', 28.50)
        conversion = store_context.get('conversion', 44.5)
        critical_alerts = store_context.get('critical_alerts', 2)
        
        if 'how is' in q_lower or 'status' in q_lower or 'doing' in q_lower or 'overview' in q_lower:
            answer = (
                f"Your store is operating normally with {occupancy} active shoppers. "
                f"Today's revenue is currently  across {visitors} visitors "
                f"(conversion rate: {conversion}% and avg bill: ). "
                f"There are {critical_alerts} urgent items requiring attention in the Action Center, "
                "principally Counter 2 queue congestion and low stock on Fresh Whole Milk 1L."
            )
            actions = ["View Action Center", "Open Counter 3", "Review Milk Reorder"]
            
        elif 'stock' in q_lower or 'inventory' in q_lower or 'out of stock' in q_lower or 'milk' in q_lower:
            answer = (
                "Based on current velocity (14 units/hour) and current shelf stock (24 units), "
                "Fresh Whole Milk 1L has a 94% probability of stocking out within 3.2 hours. "
                "Recommended action: Dispatch an expedited replenishment order of 80 units immediately."
            )
            actions = ["Reorder 80 Units Milk", "Check Backroom Stock", "Notify Dairy Lead"]
            
        elif 'queue' in q_lower or 'wait' in q_lower or 'counter' in q_lower or 'cashier' in q_lower:
            answer = (
                "Counter 2 is experiencing a queue buildup of 6 customers with an estimated wait time of 4.8 minutes. "
                "The queue prediction model estimates line expansion to 9+ customers within 15 minutes due to evening footfall. "
                "Recommendation: Open Counter 3 and assign John D. to billing."
            )
            actions = ["Open Billing Counter 3", "Reallocate Staff", "Send Line Notification"]
            
        elif 'sales' in q_lower or 'revenue' in q_lower or 'profit' in q_lower:
            answer = (
                f"Today's total sales are , which is +12.4% higher than yesterday at the same time. "
                "Top contributing category is Dairy & Refrigerated (,420), followed by Snacks & Beverages (,180). "
                "Gross margin is holding strong at 34.2%."
            )
            actions = ["View Sales Breakdown", "Analyze High-Margin Products", "Export Daily Sales"]
            
        elif 'peak' in q_lower or 'traffic' in q_lower or 'busy' in q_lower:
            answer = (
                "Historical and today's sensor tracking indicates your primary evening peak is between 6:30 PM and 8:00 PM, "
                "with an expected traffic influx of ~140 visitors/hour. Morning peak was 11:30 AM to 1:00 PM."
            )
            actions = ["Schedule Staff for 6:30 PM", "Pre-open Counters", "View Traffic Curve"]
            
        elif 'fix' in q_lower or 'priority' in q_lower or 'attention' in q_lower:
            answer = (
                "Top 2 priority items in your Action Center right now: "
                "1. [HIGH] Counter 2 queue congestion (predicted 9 min wait unless Counter 3 opened). "
                "2. [HIGH] Freezer Chiller 1 temperature drift (3.2 C drifting towards 5.0 C threshold). "
                "3. [CRITICAL] Fresh Whole Milk 1L stockout in ~3.2 hours."
            )
            actions = ["Resolve Queue Alert", "Inspect Freezer", "Approve Milk Reorder"]
            
        else:
            answer = (
                f"I have analyzed your store's live telemetry ({occupancy} shoppers,  revenue, {critical_alerts} alerts). "
                "I can provide insights on traffic, queues, stock levels, equipment temperature drift, sales margins, and staff optimization. "
                "What specific area would you like to drill into?"
            )
            actions = ["Check Stockout Risk", "Review Queue Congestion", "View Equipment Status"]
            
        return {
            "answer": answer,
            "grounded_metrics": {
                "sales_today": sales,
                "visitors_today": visitors,
                "current_occupancy": occupancy,
                "conversion_rate": conversion,
                "critical_alerts": critical_alerts
            },
            "action_suggestions": actions,
            "confidence": 0.95,
            "is_simulated_hardware": True
        }

assistant_service = AIAssistantService()
