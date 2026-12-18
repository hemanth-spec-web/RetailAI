from typing import List, Dict, Any

class RecommendationEngine:
    def evaluate_store_rules(self, store_state: Dict[str, Any]) -> List[Dict[str, Any]]:
        recommendations = []
        
        max_queue = store_state.get('max_queue_len', 0)
        avg_wait = store_state.get('avg_wait_sec', 0)
        if max_queue >= 4 or avg_wait > 200:
            recommendations.append({
                "id": "rec-queue-01",
                "problem": "Billing Counter Congestion & Wait-Time Spike",
                "severity": "high",
                "category": "queue",
                "evidence": f"Counter 2 has {max_queue} customers waiting; average checkout latency reached {avg_wait // 60}m {avg_wait % 60}s.",
                "predicted_impact": "Reduces customer checkout abandonment by ~28% and protects ~ in immediate cart value.",
                "recommended_action": "Open Counter 3 immediately and reallocate Staff member (John D.) from aisle restocking to billing.",
                "confidence_score": 0.94
            })

        low_stock_items = store_state.get('critical_stock_items', [])
        for item in low_stock_items:
            recommendations.append({
                "id": f"rec-stock-{item.get('sku', '01')}",
                "problem": f"Projected Stockout for {item.get('name', 'Product')}",
                "severity": "critical",
                "category": "inventory",
                "evidence": f"Current stock is {item.get('current_stock', 0)} units with sales velocity of {item.get('velocity', 12)} units/hr. Estimated stockout in {item.get('hours_left', 3.5)} hours.",
                "predicted_impact": f"Prevents stockout loss of ~ today and maintains customer dairy basket completion.",
                "recommended_action": f"Trigger urgent replenishment order for {item.get('recommended_reorder', 80)} units from primary supplier with expedited 24h dispatch.",
                "confidence_score": 0.96
            })

        freezer_temp = store_state.get('freezer_temp', 3.2)
        if freezer_temp > 5.0:
            recommendations.append({
                "id": "rec-iot-freezer",
                "problem": "Freezer Chiller 1 Temperature Drift Warning",
                "severity": "high",
                "category": "equipment",
                "evidence": f"Sensor reading is {freezer_temp}°C (Safe threshold is 1.0°C - 4.5°C) sustained over the last 20 minutes.",
                "predicted_impact": "Prevents spoilage risk for ,450 worth of dairy/frozen merchandise.",
                "recommended_action": "Inspect condenser ventilation and door seals immediately; verify temperature sensor reading.",
                "confidence_score": 0.98
            })

        recommendations.append({
            "id": "rec-merch-bread-butter",
            "problem": "Under-Optimized Cross-Merchandising Layout",
            "severity": "low",
            "category": "merchandising",
            "evidence": "Basket analysis indicates 64% of customers buying Artisanal Bread also search for Butter, but categories are separated by 3 aisles.",
            "predicted_impact": "Estimated +8.5% attachment rate boost and ~ weekly incremental margin.",
            "recommended_action": "Place promotional secondary display basket of Premium Butter adjacent to the Bakery section.",
            "confidence_score": 0.88
        })

        return recommendations

recommendations_service = RecommendationEngine()
