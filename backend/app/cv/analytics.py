"""
Analytics aggregation and telemetry snapshot engine for Retail AI Computer Vision.
Compiles detections, track trajectories, virtual line crossings, and queue latencies into structured payloads.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import time
from app.cv.tracker import Track


@dataclass
class CVTelemetrySnapshot:
    camera_id: str
    store_id: str
    source_type: str
    status: str
    device: str
    fps: float
    inference_fps: float
    total_detected: int
    total_entries: int
    total_exits: int
    current_occupancy: int
    peak_occupancy: int
    zone_distribution: Dict[str, int]
    queue_stats: List[Dict[str, Any]]
    active_tracks: List[Dict[str, Any]]
    timestamp: float
    is_real_cv: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "camera_id": self.camera_id,
            "store_id": self.store_id,
            "source_type": self.source_type,
            "status": self.status,
            "device": self.device,
            "fps": round(self.fps, 1),
            "inference_fps": round(self.inference_fps, 1),
            "total_detected": self.total_detected,
            "total_entries": self.total_entries,
            "total_exits": self.total_exits,
            "current_occupancy": self.current_occupancy,
            "peak_occupancy": self.peak_occupancy,
            "zone_distribution": self.zone_distribution,
            "queue_stats": self.queue_stats,
            "active_tracks": self.active_tracks,
            "timestamp": self.timestamp,
            "is_real_cv": self.is_real_cv
        }


class CVAnalyticsAggregator:
    """
    Maintains continuous operational metrics for a camera or store location.
    """

    def __init__(self, camera_id: str, store_id: str, source_type: str = "simulated"):
        self.camera_id = camera_id
        self.store_id = store_id
        self.source_type = source_type
        self.status = "idle"
        self.device = "CPU"
        self.baseline_entries = 0
        self.baseline_exits = 0
        self.peak_occupancy = 0
        self._last_snapshot: Optional[CVTelemetrySnapshot] = None

    def compile_snapshot(
        self,
        tracks: List[Track],
        spatial_data: Dict[str, Any],
        entries: int,
        exits: int,
        fps: float,
        inference_fps: float,
        device_name: str,
        is_real: bool = True,
        status: str = "live"
    ) -> CVTelemetrySnapshot:
        """
        Produce a point-in-time telemetry snapshot from active tracks and line counts.
        """
        now = time.time()
        total_entries = self.baseline_entries + entries
        total_exits = self.baseline_exits + exits
        tripwire_occupancy = max(0, total_entries - total_exits)
        # Store occupancy reflects visible active tracks or cumulative tripwire count
        occupancy = max(len(tracks), tripwire_occupancy)

        if occupancy > self.peak_occupancy:
            self.peak_occupancy = occupancy

        # Format anonymized active tracks
        anonymized_tracks = [
            {
                "track_id": t.track_id,
                "bbox": [round(c, 1) for c in t.current_bbox],
                "center": [round(c, 1) for c in t.current_center],
                "confidence": t.confidence,
                "zone": t.zone,
                "in_queue": t.in_queue,
                "queue_name": t.queue_name,
                "dwell_sec": int(now - t.first_seen)
            }
            for t in tracks
        ]

        snapshot = CVTelemetrySnapshot(
            camera_id=self.camera_id,
            store_id=self.store_id,
            source_type=self.source_type,
            status=status,
            device=device_name,
            fps=fps,
            inference_fps=inference_fps,
            total_detected=len(tracks),
            total_entries=total_entries,
            total_exits=total_exits,
            current_occupancy=occupancy,
            peak_occupancy=self.peak_occupancy,
            zone_distribution=spatial_data.get("zone_distribution", {}),
            queue_stats=spatial_data.get("queue_stats", []),
            active_tracks=anonymized_tracks,
            timestamp=now,
            is_real_cv=is_real
        )

        self._last_snapshot = snapshot
        return snapshot

    def get_latest_snapshot(self) -> Optional[CVTelemetrySnapshot]:
        return self._last_snapshot
