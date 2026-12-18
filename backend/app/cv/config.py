"""
Computer Vision Configuration for Retail AI.
Defines parameters for video capture, YOLO inference, multi-object tracking, and spatial zones.
"""

from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel, Field
from app.core.encryption import mask_sensitive_url


class CVConfig(BaseModel):
    enabled: bool = Field(False, description="Enable real CV pipeline")
    source_type: str = Field("simulated", description="Source type: 'simulated' | 'local_video' | 'webcam' | 'rtsp'")
    video_path: Optional[str] = Field(None, description="Path to local video file (.mp4, .avi, .mkv)")
    rtsp_url: Optional[str] = Field(None, description="RTSP camera stream URL (can be plaintext or encrypted enc::)")
    camera_device_index: int = Field(0, description="Webcam device index (default: 0)")
    
    # Model & Inference Settings
    model_name: str = Field("yolo11n.pt", description="YOLO model path or identifier (e.g. yolo11n.pt, yolov8n.pt)")
    confidence_threshold: float = Field(0.40, ge=0.05, le=1.0, description="Minimum detection confidence for person class")
    iou_threshold: float = Field(0.45, ge=0.05, le=1.0, description="NMS IoU threshold")
    frame_skip: int = Field(2, ge=1, le=10, description="Process 1 out of every N frames to optimize CPU/GPU usage")
    inference_width: int = Field(640, ge=320, le=1920, description="Frame resizing width for YOLO inference")
    device: Optional[str] = Field(None, description="Inference device: 'cpu' | 'cuda:0' | 'mps' | None (auto-detect)")

    # Tracking & State Expiration
    tracker_type: str = Field("bytetrack", description="Tracker algorithm: 'bytetrack' | 'centroid'")
    max_track_age: int = Field(30, description="Maximum inactive frames before track ID is pruned")
    min_hits: int = Field(3, description="Minimum consecutive detections before track is confirmed")

    # Spatial Analytics Configuration
    # Lines are defined as ((x1, y1), (x2, y2)) in normalized [0.0 - 1.0] coordinates
    entry_line: Tuple[Tuple[float, float], Tuple[float, float]] = Field(
        ((0.1, 0.5), (0.9, 0.5)),
        description="Virtual entry line for footfall counting"
    )
    exit_line: Optional[Tuple[Tuple[float, float], Tuple[float, float]]] = Field(
        None,
        description="Optional separate virtual exit line (if None, entry line bidirectional crossing is used)"
    )

    # Zones defined as polygons: list of (x, y) normalized coordinates
    store_zones: Dict[str, List[Tuple[float, float]]] = Field(
        default_factory=lambda: {
            "Entrance": [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)],
            "Aisle 1 - Dairy": [(0.0, 0.25), (0.5, 0.25), (0.5, 0.70), (0.0, 0.70)],
            "Aisle 2 - Produce": [(0.5, 0.25), (1.0, 0.25), (1.0, 0.70), (0.5, 0.70)],
            "Checkout Area": [(0.0, 0.70), (1.0, 0.70), (1.0, 1.0), (0.0, 1.0)]
        },
        description="Store zone bounding polygons for aggregate spatial footfall mapping"
    )

    queue_zones: Dict[str, List[Tuple[float, float]]] = Field(
        default_factory=lambda: {
            "Counter 1 Queue": [(0.05, 0.75), (0.45, 0.75), (0.45, 0.98), (0.05, 0.98)],
            "Counter 2 Queue": [(0.55, 0.75), (0.95, 0.75), (0.95, 0.98), (0.55, 0.98)]
        },
        description="Checkout queue polygons for customer queue count and latency estimation"
    )

    # Queue wait time estimation parameters
    service_rate_seconds_per_customer: float = Field(
        45.0,
        description="Estimated average cashier service duration in seconds per customer"
    )
