from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
import asyncio
import json
import random
from app.services.ai.cv_engine import cv_service
from app.core.security import decode_access_token
from app.core.config import settings

router = APIRouter(tags=["WebSockets"])

@router.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(
    websocket: WebSocket,
    token: str = Query(None)
):
    if token:
        payload = decode_access_token(token)
        if not payload:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    await websocket.accept()
    try:
        while True:
            # Broadcast live sensor and vision telemetry pulse
            from app.cv.telemetry_hub import telemetry_hub
            pulse = telemetry_hub.get_latest_vision_pulse()
            if pulse and pulse.get("is_real_cv"):
                counter_2_q = next((q["customer_count"] for q in pulse.get("queue_stats", []) if "2" in q.get("queue_name", "") or "Counter" in q.get("queue_name", "")), 0)
                payload = {
                    "type": "TELEMETRY_PULSE",
                    "timestamp": pulse["timestamp"],
                    "occupancy": pulse.get("current_occupancy", 0),
                    "counter_2_queue": counter_2_q,
                    "freezer_temp": round(3.4 + random.uniform(-0.4, 0.4), 1),
                    "recent_detections": pulse.get("active_tracks", [])[:6],
                    "is_real_cv": True,
                    "camera_id": pulse.get("camera_id"),
                    "source_type": pulse.get("source_type", "live"),
                    "fps": pulse.get("fps", 0.0),
                    "device": pulse.get("device", "CPU"),
                    "total_entries": pulse.get("total_entries", 0),
                    "total_exits": pulse.get("total_exits", 0),
                    "zone_distribution": pulse.get("zone_distribution", {}),
                    "queue_stats": pulse.get("queue_stats", [])
                }
            else:
                detections = cv_service.detect_persons()
                payload = {
                    "type": "TELEMETRY_PULSE",
                    "timestamp": detections["timestamp"],
                    "occupancy": detections["total_detected"],
                    "counter_2_queue": random.randint(4, 7),
                    "freezer_temp": round(3.4 + random.uniform(-0.4, 0.4), 1),
                    "recent_detections": detections["detections"][:6],
                    "is_real_cv": False
                }
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(2.5) # 2.5s telemetry interval
    except WebSocketDisconnect:
        pass

