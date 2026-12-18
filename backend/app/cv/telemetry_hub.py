"""
Telemetry Hub for Retail AI Computer Vision.
Aggregates live camera data across store zones, bridges to WebSocket broadcaster, and provides fallback logic.
"""

from typing import Dict, Any, Optional, List
import time
from app.cv.manager import camera_manager

class TelemetryHub:
    """
    Coordinates store-level vision telemetry snapshots and WebSocket broadcasting.
    """

    def get_store_vision_telemetry(self, store_id: str) -> Optional[Dict[str, Any]]:
        """
        Gathers live telemetry from any active camera workers for the given store.
        If no real cameras are active, returns None so callers can fall back appropriately.
        """
        # Search active workers for this store
        for cam_id, worker in camera_manager._workers.items():
            if worker.store_id == store_id and worker.is_running:
                snapshot = worker.get_latest_snapshot()
                if snapshot:
                    return snapshot.to_dict()
        return None

    def get_latest_vision_pulse(self) -> Optional[Dict[str, Any]]:
        """
        Returns latest available real camera telemetry pulse across any active worker.
        """
        for cam_id, worker in camera_manager._workers.items():
            if worker.is_running:
                snapshot = worker.get_latest_snapshot()
                if snapshot:
                    return snapshot.to_dict()
        return None


telemetry_hub = TelemetryHub()
