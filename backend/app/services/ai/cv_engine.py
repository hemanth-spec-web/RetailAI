"""
Computer Vision Engine for Retail AI.
Provides real-time vision telemetry from active camera pipelines, with graceful fallback to the simulated engine in demo mode.
"""

import random
import time
from typing import List, Dict, Any, Optional
from app.cv.telemetry_hub import telemetry_hub


class ComputerVisionEngine:
    """
    Abstracts Computer Vision inference for physical retail cameras.
    Prioritizes real video/camera telemetry when an active CameraWorker exists.
    Seamlessly falls back to simulated telemetry in demo mode when no real hardware is streaming.
    """
    def __init__(self):
        self.model_version = "YOLO (Real/Simulated Unified Engine)"

    def detect_persons(self, frame_id: int = 0, camera_id: str = "CAM-01") -> Dict[str, Any]:
        """
        Retrieves real CV telemetry if available, or returns high-fidelity simulated telemetry.
        Returns anonymized bounding boxes (x, y, w, h, confidence, track_id).
        Strictly zero biometric or facial recognition data stored.
        """
        # 1. Check for real live CV telemetry from TelemetryHub
        real_pulse = telemetry_hub.get_latest_vision_pulse()
        if real_pulse and real_pulse.get("is_real_cv"):
            tracks = real_pulse.get("active_tracks", [])
            detections = []
            for t in tracks:
                b = t.get("bbox", [100, 100, 50, 100])
                # Convert (x1, y1, x2, y2) to (x, y, w, h)
                w = b[2] - b[0] if len(b) >= 4 else 50
                h = b[3] - b[1] if len(b) >= 4 else 100
                detections.append({
                    "track_id": t.get("track_id", 1),
                    "bbox": [round(b[0], 1), round(b[1], 1), round(w, 1), round(h, 1)],
                    "confidence": t.get("confidence", 0.90),
                    "zone": t.get("zone", "Entrance"),
                    "in_queue": t.get("in_queue", False),
                    "queue_name": t.get("queue_name")
                })

            return {
                "camera_id": real_pulse.get("camera_id", camera_id),
                "timestamp": real_pulse.get("timestamp", time.time()),
                "model": "YOLO11 Person Detector + ByteTrack",
                "total_detected": real_pulse.get("total_detected", len(detections)),
                "current_occupancy": real_pulse.get("current_occupancy", len(detections)),
                "total_entries": real_pulse.get("total_entries", 0),
                "total_exits": real_pulse.get("total_exits", 0),
                "device": real_pulse.get("device", "CPU"),
                "fps": real_pulse.get("fps", 0.0),
                "inference_fps": real_pulse.get("inference_fps", 0.0),
                "detections": detections,
                "is_simulated_stream": False,
                "status": real_pulse.get("status", "live")
            }

        # 2. Simulated Fallback (when no real camera worker is active)
        base_occupancy = 42
        current_count = base_occupancy + random.randint(-4, 6)
        
        detections = []
        for i in range(min(current_count, 15)):
            detections.append({
                "track_id": 1000 + i,
                "bbox": [
                    round(random.uniform(50, 700), 1),
                    round(random.uniform(50, 450), 1),
                    round(random.uniform(30, 60), 1),
                    round(random.uniform(70, 140), 1)
                ],
                "confidence": round(random.uniform(0.88, 0.98), 2),
                "zone": random.choice(["Entrance", "Dairy", "Snacks", "Produce", "Billing Counter 1", "Billing Counter 2"]),
                "in_queue": False,
                "queue_name": None
            })
            
        return {
            "camera_id": camera_id,
            "timestamp": time.time(),
            "model": "Simulated Demo Vision Stream",
            "total_detected": current_count,
            "current_occupancy": current_count,
            "total_entries": 412,
            "total_exits": 364,
            "device": "CPU (Simulated)",
            "fps": 25.0,
            "inference_fps": 10.0,
            "detections": detections,
            "is_simulated_stream": True,
            "status": "simulated"
        }

    def generate_heatmap_grid(self, width: int = 20, height: int = 15) -> List[List[float]]:
        grid = [[0.1 for _ in range(width)] for _ in range(height)]
        for r in range(12, 15):
            for c in range(1, 5):
                grid[r][c] = min(1.0, grid[r][c] + random.uniform(0.6, 0.9))
        for r in range(3, 8):
            for c in range(4, 9):
                grid[r][c] = min(1.0, grid[r][c] + random.uniform(0.5, 0.85))
        for r in range(9, 13):
            for c in range(14, 18):
                grid[r][c] = min(1.0, grid[r][c] + random.uniform(0.7, 0.95))
        return grid


cv_service = ComputerVisionEngine()
