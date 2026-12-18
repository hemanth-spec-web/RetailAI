"""
YOLO Person Detector for Retail AI.
Loads YOLO models (e.g. yolo11n.pt, yolov8n.pt), detects person class with bounding boxes and centroids,
and auto-selects CPU or CUDA device with graceful degradation.
"""

from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
import logging
import time

logger = logging.getLogger(__name__)

# Check for ultralytics and torch availability
try:
    import torch
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False
    YOLO = None
    torch = None

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None
    np = None


@dataclass
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[float, float, float, float] # (x1, y1, x2, y2) in pixels
    center: Tuple[float, float] # (cx, cy) in pixels
    norm_bbox: Tuple[float, float, float, float] # (x1, y1, x2, y2) normalized [0, 1]
    norm_center: Tuple[float, float] # (cx, cy) normalized [0, 1]


class YOLOPersonDetector:
    """
    Person-only object detector using Ultralytics YOLO with automatic CPU/CUDA support.
    Strictly filters out non-person classes to avoid capturing irrelevant items.
    """

    def __init__(
        self,
        model_name: str = "yolo11n.pt",
        confidence_threshold: float = 0.40,
        iou_threshold: float = 0.45,
        inference_width: int = 640,
        device: Optional[str] = None
    ):
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.inference_width = inference_width
        self._requested_device = device
        self._model = None
        self._is_ready = False
        self._device_str = "CPU"
        self._last_inference_time_ms = 0.0

    def load_model(self) -> bool:
        """Initialize and warm up the YOLO model."""
        if not ULTRALYTICS_AVAILABLE:
            logger.warning("Ultralytics / PyTorch not installed. YOLOPersonDetector will operate in mock mode.")
            self._is_ready = False
            return False

        try:
            # Determine inference device
            if self._requested_device:
                target_device = self._requested_device
            elif torch is not None and torch.cuda.is_available():
                target_device = "cuda:0"
                self._device_str = f"CUDA ({torch.cuda.get_device_name(0)})"
            else:
                target_device = "cpu"
                self._device_str = "CPU"

            logger.info(f"Loading YOLO model '{self.model_name}' on device: {self._device_str}...")
            self._model = YOLO(self.model_name)
            self._device = target_device
            self._is_ready = True
            logger.info(f"YOLO Person Detector initialized successfully on {self._device_str}.")
            return True
        except Exception as e:
            logger.error(f"Failed to load YOLO model '{self.model_name}': {e}. CV pipeline will be unavailable.")
            self._model = None
            self._is_ready = False
            return False

    def detect(self, frame: Any) -> List[Detection]:
        """
        Run inference on frame and return detected persons.
        """
        if not self._is_ready or self._model is None or frame is None:
            return []

        if not CV2_AVAILABLE or not isinstance(frame, np.ndarray):
            return []

        h, w = frame.shape[:2]
        start_t = time.perf_counter()

        try:
            # Ultralytics inference with person-only filter (class 0 = person)
            results = self._model(
                source=frame,
                classes=[0], # 0 is 'person' in COCO
                conf=self.confidence_threshold,
                iou=self.iou_threshold,
                imgsz=self.inference_width,
                device=self._device,
                verbose=False
            )

            self._last_inference_time_ms = (time.perf_counter() - start_t) * 1000.0
            detections: List[Detection] = []

            for r in results:
                boxes = r.boxes
                if boxes is None:
                    continue

                for box in boxes:
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    xyxy = box.xyxy[0].tolist()

                    x1, y1, x2, y2 = xyxy[0], xyxy[1], xyxy[2], xyxy[3]
                    cx = (x1 + x2) / 2.0
                    cy = (y1 + y2) / 2.0

                    norm_x1 = max(0.0, min(1.0, x1 / w))
                    norm_y1 = max(0.0, min(1.0, y1 / h))
                    norm_x2 = max(0.0, min(1.0, x2 / w))
                    norm_y2 = max(0.0, min(1.0, y2 / h))
                    norm_cx = max(0.0, min(1.0, cx / w))
                    norm_cy = max(0.0, min(1.0, cy / h))

                    detections.append(Detection(
                        class_id=cls_id,
                        class_name="person",
                        confidence=round(conf, 3),
                        bbox=(x1, y1, x2, y2),
                        center=(cx, cy),
                        norm_bbox=(norm_x1, norm_y1, norm_x2, norm_y2),
                        norm_center=(norm_cx, norm_cy)
                    ))

            return detections
        except Exception as e:
            logger.error(f"Inference error during YOLO detection: {e}", exc_info=True)
            return []

    @property
    def is_ready(self) -> bool:
        return self._is_ready

    @property
    def device_name(self) -> str:
        return self._device_str

    @property
    def last_inference_time_ms(self) -> float:
        return self._last_inference_time_ms
