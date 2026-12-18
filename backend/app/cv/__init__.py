"""
Retail AI Computer Vision Subsystem.
"""

from app.cv.config import CVConfig, mask_sensitive_url
from app.cv.sources import (
    VideoSourceBase,
    LocalVideoSource,
    WebcamSource,
    RTSPSource,
    SyntheticVideoSource,
    create_video_source
)
from app.cv.detector import YOLOPersonDetector, Detection
from app.cv.tracker import MultiObjectTracker, Track
from app.cv.spatial import VirtualLine, StoreZoneManager, point_in_polygon
from app.cv.analytics import CVAnalyticsAggregator, CVTelemetrySnapshot
from app.cv.manager import CameraWorker, CameraManager, camera_manager
from app.cv.telemetry_hub import telemetry_hub

__all__ = [
    "CVConfig",
    "mask_sensitive_url",
    "VideoSourceBase",
    "LocalVideoSource",
    "WebcamSource",
    "RTSPSource",
    "SyntheticVideoSource",
    "create_video_source",
    "YOLOPersonDetector",
    "Detection",
    "MultiObjectTracker",
    "Track",
    "VirtualLine",
    "StoreZoneManager",
    "point_in_polygon",
    "CVAnalyticsAggregator",
    "CVTelemetrySnapshot",
    "CameraWorker",
    "CameraManager",
    "camera_manager",
    "telemetry_hub"
]
