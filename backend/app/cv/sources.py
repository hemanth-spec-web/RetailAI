"""
Video source abstractions for Retail AI Computer Vision.
Supports Local MP4/AVI files, Webcams, RTSP network streams, and Synthetic test sources.
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple, Any
import time
import logging
from app.cv.config import CVConfig
from app.core.encryption import mask_sensitive_url, decrypt_credential

logger = logging.getLogger(__name__)

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None
    np = None


class VideoSourceBase(ABC):
    """Abstract interface for all camera and video inputs."""

    def __init__(self, source_name: str):
        self.source_name = source_name
        self._fps: float = 25.0
        self._width: int = 640
        self._height: int = 480
        self._is_opened: bool = False
        self._frame_count: int = 0

    @abstractmethod
    def open(self) -> bool:
        """Open the video stream or device."""
        pass

    @abstractmethod
    def read_frame(self) -> Tuple[bool, Any]:
        """
        Read the next frame.
        Returns (success: bool, frame: Optional[np.ndarray]).
        """
        pass

    @abstractmethod
    def release(self) -> None:
        """Release video capture resources."""
        pass

    @property
    def is_opened(self) -> bool:
        return self._is_opened

    @property
    def fps(self) -> float:
        return self._fps

    @property
    def dimensions(self) -> Tuple[int, int]:
        return self._width, self._height

    @property
    def frame_count(self) -> int:
        return self._frame_count


class LocalVideoSource(VideoSourceBase):
    """Streams frames from a local video file (.mp4, .avi, .mkv) with optional auto-looping."""

    def __init__(self, file_path: str, loop: bool = True):
        super().__init__(source_name=f"local_file:{file_path}")
        self.file_path = file_path
        self.loop = loop
        self._cap: Optional[Any] = None

    def open(self) -> bool:
        if not CV2_AVAILABLE:
            logger.error("OpenCV (cv2) is not installed. Cannot open local video file.")
            return False

        try:
            self._cap = cv2.VideoCapture(self.file_path)
            if not self._cap.isOpened():
                logger.error(f"Failed to open video file at path: {self.file_path}")
                self._is_opened = False
                return False

            self._fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
            self._width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            self._height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
            self._is_opened = True
            logger.info(f"Local video source opened: {self.file_path} ({self._width}x{self._height} @ {self._fps:.1f} FPS)")
            return True
        except Exception as e:
            logger.error(f"Error opening local video file {self.file_path}: {e}", exc_info=True)
            self._is_opened = False
            return False

    def read_frame(self) -> Tuple[bool, Any]:
        if not self._is_opened or self._cap is None:
            return False, None

        ret, frame = self._cap.read()
        if not ret:
            if self.loop:
                # Rewind to frame 0
                self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self._cap.read()
                if not ret:
                    return False, None
            else:
                return False, None

        self._frame_count += 1
        return True, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._is_opened = False
        logger.info(f"Local video source released: {self.file_path}")


class WebcamSource(VideoSourceBase):
    """Streams frames from a physical USB / integrated laptop webcam."""

    def __init__(self, device_index: int = 0):
        super().__init__(source_name=f"webcam:{device_index}")
        self.device_index = device_index
        self._cap: Optional[Any] = None

    def open(self) -> bool:
        if not CV2_AVAILABLE:
            logger.error("OpenCV (cv2) is not installed. Cannot open webcam.")
            return False

        try:
            self._cap = cv2.VideoCapture(self.device_index)
            if not self._cap.isOpened():
                logger.error(f"Cannot access webcam device index {self.device_index}")
                self._is_opened = False
                return False

            self._fps = self._cap.get(cv2.CAP_PROP_FPS) or 30.0
            self._width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            self._height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
            self._is_opened = True
            logger.info(f"Webcam source opened: device {self.device_index} ({self._width}x{self._height} @ {self._fps:.1f} FPS)")
            return True
        except Exception as e:
            logger.error(f"Error opening webcam device {self.device_index}: {e}", exc_info=True)
            self._is_opened = False
            return False

    def read_frame(self) -> Tuple[bool, Any]:
        if not self._is_opened or self._cap is None:
            return False, None

        ret, frame = self._cap.read()
        if not ret:
            return False, None

        self._frame_count += 1
        return True, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._is_opened = False
        logger.info(f"Webcam source released: device {self.device_index}")


class RTSPSource(VideoSourceBase):
    """Streams frames from a CCTV network IP camera over RTSP with automatic reconnect."""

    def __init__(self, rtsp_url: str, reconnect_interval_sec: float = 5.0):
        super().__init__(source_name=f"rtsp:{mask_sensitive_url(rtsp_url)}")
        self._raw_rtsp_url = rtsp_url
        self.reconnect_interval_sec = reconnect_interval_sec
        self._cap: Optional[Any] = None
        self._last_reconnect_attempt: float = 0.0

    @property
    def connection_url(self) -> str:
        """Returns the decrypted plaintext stream URL for connection purposes."""
        decrypted = decrypt_credential(self._raw_rtsp_url)
        return decrypted if decrypted else self._raw_rtsp_url

    def open(self) -> bool:
        if not CV2_AVAILABLE:
            logger.error("OpenCV (cv2) is not installed. Cannot connect to RTSP stream.")
            return False

        masked = mask_sensitive_url(self._raw_rtsp_url)
        actual_url = self.connection_url
        try:
            logger.info(f"Connecting to RTSP stream: {masked}")
            self._cap = cv2.VideoCapture(actual_url)
            if not self._cap.isOpened():
                logger.warning(f"RTSP stream {masked} failed to open.")
                self._is_opened = False
                return False

            self._fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
            self._width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
            self._height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
            self._is_opened = True
            logger.info(f"RTSP stream connected: {masked} ({self._width}x{self._height} @ {self._fps:.1f} FPS)")
            return True
        except Exception as e:
            logger.error(f"Error opening RTSP stream {masked}: {e}")
            self._is_opened = False
            return False

    def read_frame(self) -> Tuple[bool, Any]:
        if not self._is_opened or self._cap is None:
            # Attempt reconnect if interval elapsed
            now = time.time()
            if now - self._last_reconnect_attempt > self.reconnect_interval_sec:
                self._last_reconnect_attempt = now
                logger.info(f"Attempting RTSP reconnection to {mask_sensitive_url(self._raw_rtsp_url)}...")
                if self.open():
                    return self.read_frame()
            return False, None

        ret, frame = self._cap.read()
        if not ret:
            logger.warning(f"RTSP stream frame drop/disconnect on {mask_sensitive_url(self._raw_rtsp_url)}")
            self.release()
            return False, None

        self._frame_count += 1
        return True, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._is_opened = False
        logger.info(f"RTSP stream released: {mask_sensitive_url(self._raw_rtsp_url)}")


class SyntheticVideoSource(VideoSourceBase):
    """Generates synthetic RGB frames with simulated moving objects for headless testing."""

    def __init__(self, width: int = 640, height: int = 480, fps: float = 25.0):
        super().__init__(source_name="synthetic_generator")
        self._width = width
        self._height = height
        self._fps = fps
        self._is_opened = False
        self._tick = 0

    def open(self) -> bool:
        self._is_opened = True
        return True

    def read_frame(self) -> Tuple[bool, Any]:
        if not self._is_opened:
            return False, None

        self._frame_count += 1
        self._tick += 1

        if CV2_AVAILABLE and np is not None:
            frame = np.zeros((self._height, self._width, 3), dtype=np.uint8)
            frame[:] = (30, 30, 35) # Dark gray background
            
            # Synthetic moving person 1
            y_pos1 = int((self._tick * 4) % (self._height - 100)) + 50
            cv2.rectangle(frame, (200, y_pos1), (250, y_pos1 + 80), (0, 200, 100), -1)
            
            # Synthetic customer 2 in queue zone
            cv2.rectangle(frame, (450, 380), (500, 460), (200, 150, 0), -1)
            return True, frame
        else:
            return True, {"mock_frame_id": self._frame_count, "width": self._width, "height": self._height}

    def release(self) -> None:
        self._is_opened = False


def create_video_source(config: CVConfig) -> VideoSourceBase:
    """Factory function to build the appropriate video source from configuration."""
    source_type = config.source_type.lower()

    if source_type == "local_video":
        if not config.video_path:
            logger.warning("No video_path configured for local_video. Using synthetic fallback.")
            return SyntheticVideoSource(width=config.inference_width)
        return LocalVideoSource(file_path=config.video_path)

    elif source_type == "webcam":
        return WebcamSource(device_index=config.camera_device_index)

    elif source_type == "rtsp":
        if not config.rtsp_url:
            logger.warning("No rtsp_url configured for RTSP stream. Using synthetic fallback.")
            return SyntheticVideoSource(width=config.inference_width)
        return RTSPSource(rtsp_url=config.rtsp_url)

    elif source_type == "synthetic":
        return SyntheticVideoSource(width=config.inference_width)

    else:
        return SyntheticVideoSource(width=config.inference_width)
