import random
import time
from typing import List, Dict, Any

class IoTSensorService:
    """
    Manages telemetry from IoT edge sensors (Chillers, HVAC, Energy meters, Air quality).
    Provides anomaly detection and predictive maintenance alerts.
    """
    def get_realtime_readings(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": "sensor-temp-01",
                "name": "Dairy Walk-in Chiller",
                "sensor_type": "temperature",
                "location": "Cold Storage A",
                "current_value": round(3.4 + random.uniform(-0.3, 0.4), 1),
                "unit": "°C",
                "min_threshold": 1.0,
                "max_threshold": 4.5,
                "status": "normal",
                "trend": "stable"
            },
            {
                "id": "sensor-temp-02",
                "name": "Ice Cream Freezer 2",
                "sensor_type": "temperature",
                "location": "Aisle 4 - Frozen",
                "current_value": round(-16.2 + random.uniform(-0.8, 1.2), 1),
                "unit": "°C",
                "min_threshold": -22.0,
                "max_threshold": -15.0,
                "status": "warning" if random.random() > 0.6 else "normal",
                "trend": "drifting"
            },
            {
                "id": "sensor-energy-01",
                "name": "Main Electrical Panel",
                "sensor_type": "energy",
                "location": "Utility Room",
                "current_value": round(42.8 + random.uniform(-2.0, 3.5), 1),
                "unit": "kW",
                "min_threshold": 10.0,
                "max_threshold": 65.0,
                "status": "normal",
                "trend": "rising"
            },
            {
                "id": "sensor-co2-01",
                "name": "Sales Floor Air Quality",
                "sensor_type": "air_quality",
                "location": "Central Sales Floor",
                "current_value": round(560 + random.uniform(-20, 40), 0),
                "unit": "ppm",
                "min_threshold": 350.0,
                "max_threshold": 1000.0,
                "status": "normal",
                "trend": "stable"
            }
        ]

sensor_service = IoTSensorService()
