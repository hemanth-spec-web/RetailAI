"""
Camera Lifecycle Manager and Background Worker for Retail AI.
Orchestrates Video Capture, YOLO Inference, Multi-Object Tracking, and Spatial Telemetry in non-blocking threads.
Enforces Production Pilot reliability, heartbeat keepalive, stale stream detection, auto-reconnect backoff, and resource limits.
"""

import threading
import time
import logging
from typing import Dict, Any, Optional, Callable
from app.core.config import settings
from app.core.encryption import mask_sensitive_url
from app.cv.config import CVConfig
from app.cv.sources import create_video_source, VideoSourceBase
from app.cv.detector import YOLOPersonDetector
from app.cv.tracker import MultiObjectTracker
from app.cv.spatial import VirtualLine, StoreZoneManager
from app.cv.analytics import CVAnalyticsAggregator, CVTelemetrySnapshot

logger = logging.getLogger("retail_ai.cv_manager")


class CameraWorker(threading.Thread):
    """
    Dedicated background worker thread for a single camera feed.
    Features auto-reconnection with bounded backoff, stale stream detection,
    and heartbeat telemetry updates.
    """

    # Formal Worker States
    STATE_OFFLINE = "offline"
    STATE_STARTING = "starting"
    STATE_ONLINE = "online"
    STATE_DEGRADED = "degraded"
    STATE_STALE = "stale"
    STATE_ERROR = "error"
    STATE_STOPPED = "stopped"

    def __init__(
        self,
        camera_id: str,
        store_id: str,
        config: CVConfig,
        telemetry_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        super().__init__(name=f"CameraWorker-{camera_id}", daemon=True)
        self.camera_id = camera_id
        self.store_id = store_id
        self.config = config
        self.telemetry_callback = telemetry_callback

        self._stop_requested = threading.Event()
        self._is_running = False
        self._status = self.STATE_OFFLINE
        self._source: Optional[VideoSourceBase] = None
        self._detector: Optional[YOLOPersonDetector] = None
        self._tracker: Optional[MultiObjectTracker] = None
        self._entry_line: Optional[VirtualLine] = None
        self._zone_manager: Optional[StoreZoneManager] = None
        self._aggregator: Optional[CVAnalyticsAggregator] = None

        # Health & Telemetry Keepalive
        self._heartbeat_at: float = time.time()
        self._last_frame_at: Optional[float] = None
        self._reconnect_attempts: int = 0
        self._error_count: int = 0
        self._last_error: Optional[str] = None
        self._stale_threshold_sec: float = 10.0

        # Lock for thread-safe snapshot access
        self._snapshot_lock = threading.Lock()
        self._latest_snapshot: Optional[CVTelemetrySnapshot] = None

    def run(self) -> None:
        self._is_running = True
        self._status = self.STATE_STARTING
        masked_source = mask_sensitive_url(self.config.rtsp_url) if self.config.rtsp_url else self.config.source_type
        logger.info(f"Starting CameraWorker for camera '{self.camera_id}' (Source: {masked_source})...")

        try:
            # 1. Initialize Video Source
            self._source = create_video_source(self.config)
            if not self._source.open():
                self._status = self.STATE_ERROR
                self._last_error = f"Failed to open video source: {masked_source}"
                logger.error(f"CameraWorker '{self.camera_id}': {self._last_error}")
                self._is_running = False
                return

            # 2. Initialize YOLO Detector
            device_choice = self.config.device or settings.CV_DEVICE
            self._detector = YOLOPersonDetector(
                model_name=self.config.model_name,
                confidence_threshold=self.config.confidence_threshold,
                iou_threshold=self.config.iou_threshold,
                inference_width=self.config.inference_width,
                device=device_choice
            )
            detector_loaded = self._detector.load_model()
            if not detector_loaded:
                self._status = self.STATE_DEGRADED
                logger.warning(f"CameraWorker '{self.camera_id}': YOLO model unavailable. Operating in degraded state.")
            else:
                self._status = self.STATE_ONLINE

            # 3. Initialize Tracker & Spatial Modules
            self._tracker = MultiObjectTracker(
                max_track_age=self.config.max_track_age,
                min_hits=self.config.min_hits
            )
            self._entry_line = VirtualLine(
                p1=self.config.entry_line[0],
                p2=self.config.entry_line[1],
                line_name="entry_line"
            )
            self._zone_manager = StoreZoneManager(
                store_zones=self.config.store_zones,
                queue_zones=self.config.queue_zones,
                service_rate_seconds=self.config.service_rate_seconds_per_customer
            )
            self._aggregator = CVAnalyticsAggregator(
                camera_id=self.camera_id,
                store_id=self.store_id,
                source_type=self.config.source_type
            )

            logger.info(f"CameraWorker '{self.camera_id}' is {self._status.upper()}. Processing stream.")

            # Frame Processing Loop
            frame_counter = 0
            fps_timer = time.time()
            fps_counter = 0
            current_fps = self._source.fps
            inference_fps = 0.0
            consecutive_empty_frames = 0
            backoff_sec = 1.0

            while not self._stop_requested.is_set():
                self._heartbeat_at = time.time()

                ret, frame = self._source.read_frame()
                if not ret or frame is None:
                    consecutive_empty_frames += 1
                    # Stale detection
                    if self._last_frame_at and (time.time() - self._last_frame_at > self._stale_threshold_sec):
                        if self._status != self.STATE_STALE:
                            self._status = self.STATE_STALE
                            logger.warning(f"CameraWorker '{self.camera_id}' stream is STALE (no frames for {self._stale_threshold_sec}s).")

                    # Reconnect backoff for network/RTSP streams
                    if consecutive_empty_frames > 25 and self.config.source_type == "rtsp":
                        self._reconnect_attempts += 1
                        logger.info(f"Camera '{self.camera_id}' stream disconnected. Reconnecting (attempt {self._reconnect_attempts}, backoff={backoff_sec}s)...")
                        time.sleep(backoff_sec)
                        backoff_sec = min(30.0, backoff_sec * 2.0)
                        if self._source.open():
                            consecutive_empty_frames = 0
                            backoff_sec = 1.0
                            self._status = self.STATE_ONLINE
                            logger.info(f"Camera '{self.camera_id}' successfully reconnected.")
                    else:
                        time.sleep(0.04)
                    continue

                # Successful frame read
                consecutive_empty_frames = 0
                backoff_sec = 1.0
                self._last_frame_at = time.time()
                if self._status == self.STATE_STALE:
                    self._status = self.STATE_ONLINE

                frame_counter += 1
                fps_counter += 1

                # Update measured stream FPS every second
                if time.time() - fps_timer >= 1.0:
                    current_fps = fps_counter / (time.time() - fps_timer)
                    fps_counter = 0
                    fps_timer = time.time()

                # Frame Sampling / Skip
                if frame_counter % self.config.frame_skip != 0:
                    continue

                # Run Inference
                inf_start = time.perf_counter()
                detections = self._detector.detect(frame) if self._detector and self._detector.is_ready else []
                inf_duration = time.perf_counter() - inf_start
                inference_fps = 1.0 / max(1e-4, inf_duration)

                # Multi-Object Tracking
                active_tracks = self._tracker.update(detections)

                # Line Crossing Detection
                for t in active_tracks:
                    self._entry_line.check_crossing(t)

                # Zone & Queue Analytics
                spatial_data = self._zone_manager.update_spatial_tracking(active_tracks)

                # Aggregate Telemetry Snapshot
                snapshot = self._aggregator.compile_snapshot(
                    tracks=active_tracks,
                    spatial_data=spatial_data,
                    entries=self._entry_line.total_entries,
                    exits=self._entry_line.total_exits,
                    fps=current_fps,
                    inference_fps=inference_fps,
                    device_name=self._detector.device_name if self._detector else "CPU",
                    is_real=True,
                    status=self._status
                )

                with self._snapshot_lock:
                    self._latest_snapshot = snapshot

                # Dispatch callback if registered
                if self.telemetry_callback:
                    try:
                        self.telemetry_callback(snapshot.to_dict())
                    except Exception as cb_err:
                        logger.debug(f"Telemetry callback error: {cb_err}")

                # Maintain realistic playback pacing for local video
                if self.config.source_type == "local_video":
                    target_delay = (1.0 / max(1.0, self._source.fps)) * self.config.frame_skip
                    elapsed = inf_duration
                    if target_delay > elapsed:
                        time.sleep(target_delay - elapsed)

        except Exception as e:
            self._error_count += 1
            self._last_error = str(e)
            self._status = self.STATE_ERROR
            logger.error(f"Fatal error in CameraWorker '{self.camera_id}': {e}", exc_info=True)
        finally:
            self._cleanup()

    def stop(self) -> None:
        """Signal worker to stop and wait for clean termination."""
        logger.info(f"Stopping CameraWorker for camera '{self.camera_id}'...")
        self._stop_requested.set()
        if self.is_alive():
            self.join(timeout=3.0)
        self._cleanup()

    def _cleanup(self) -> None:
        if self._source is not None:
            try:
                self._source.release()
            except Exception as e:
                logger.error(f"Error releasing video source for '{self.camera_id}': {e}")
            self._source = None

        self._is_running = False
        self._status = self.STATE_STOPPED
        logger.info(f"CameraWorker '{self.camera_id}' terminated cleanly.")

    def get_latest_snapshot(self) -> Optional[CVTelemetrySnapshot]:
        with self._snapshot_lock:
            return self._latest_snapshot

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def status(self) -> str:
        # Check if stale dynamically
        if self._is_running and self._last_frame_at:
            if time.time() - self._last_frame_at > self._stale_threshold_sec:
                return self.STATE_STALE
        return self._status

    @property
    def health_details(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "is_running": self._is_running,
            "heartbeat_at": self._heartbeat_at,
            "last_frame_at": self._last_frame_at,
            "reconnect_attempts": self._reconnect_attempts,
            "error_count": self._error_count,
            "last_error": self._last_error
        }


class CameraManager:
    """
    Central Singleton Manager for all retail store camera workers.
    Ensures single worker per camera, resource concurrency limits, and global lifecycle control.
    """

    def __init__(self):
        self._workers: Dict[str, CameraWorker] = {}
        self._lock = threading.Lock()

    def start_camera(
        self,
        camera_id: str,
        store_id: str,
        config: CVConfig,
        telemetry_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> bool:
        """Start a camera worker if not already running, respecting concurrency limits."""
        with self._lock:
            if camera_id in self._workers and self._workers[camera_id].is_running:
                logger.warning(f"Camera '{camera_id}' is already running.")
                return True

            active_workers = sum(1 for w in self._workers.values() if w.is_running)
            max_cams = getattr(settings, "MAX_CONCURRENT_CAMERAS", 8)
            if active_workers >= max_cams:
                logger.error(f"Cannot start camera '{camera_id}': Reached maximum concurrent camera limit ({max_cams}).")
                return False

            worker = CameraWorker(
                camera_id=camera_id,
                store_id=store_id,
                config=config,
                telemetry_callback=telemetry_callback
            )
            worker.start()
            self._workers[camera_id] = worker
            return True

    def stop_camera(self, camera_id: str) -> bool:
        """Stop a running camera worker."""
        with self._lock:
            if camera_id not in self._workers:
                return False
            worker = self._workers[camera_id]
            worker.stop()
            del self._workers[camera_id]
            return True

    def get_camera_telemetry(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve latest telemetry snapshot from active camera worker."""
        with self._lock:
            if camera_id not in self._workers:
                return None
            snapshot = self._workers[camera_id].get_latest_snapshot()
            return snapshot.to_dict() if snapshot else None

    def get_camera_status(self, camera_id: str) -> Dict[str, Any]:
        """Get live health and status information for a camera."""
        with self._lock:
            if camera_id not in self._workers:
                return {
                    "camera_id": camera_id,
                    "is_running": False,
                    "status": "stopped",
                    "heartbeat_at": None,
                    "last_frame_at": None
                }
            worker = self._workers[camera_id]
            snapshot = worker.get_latest_snapshot()
            health = worker.health_details
            return {
                "camera_id": camera_id,
                "is_running": worker.is_running,
                "status": worker.status,
                "device": snapshot.device if snapshot else "CPU",
                "fps": snapshot.fps if snapshot else 0.0,
                "inference_fps": snapshot.inference_fps if snapshot else 0.0,
                "occupancy": snapshot.current_occupancy if snapshot else 0,
                "total_entries": snapshot.total_entries if snapshot else 0,
                "total_exits": snapshot.total_exits if snapshot else 0,
                "last_pulse": snapshot.timestamp if snapshot else None,
                "heartbeat_at": health.get("heartbeat_at"),
                "last_frame_at": health.get("last_frame_at"),
                "reconnect_attempts": health.get("reconnect_attempts", 0),
                "error_count": health.get("error_count", 0),
                "last_error": health.get("last_error")
            }

    def get_all_workers_summary(self) -> Dict[str, Any]:
        """Returns summary of all active camera workers for system health probes."""
        with self._lock:
            total = len(self._workers)
            online = sum(1 for w in self._workers.values() if w.status == CameraWorker.STATE_ONLINE)
            stale = sum(1 for w in self._workers.values() if w.status == CameraWorker.STATE_STALE)
            degraded = sum(1 for w in self._workers.values() if w.status == CameraWorker.STATE_DEGRADED)
            error = sum(1 for w in self._workers.values() if w.status == CameraWorker.STATE_ERROR)
            return {
                "total_workers": total,
                "online": online,
                "stale": stale,
                "degraded": degraded,
                "error": error,
                "max_allowed": getattr(settings, "MAX_CONCURRENT_CAMERAS", 8)
            }

    def stop_all(self) -> None:
        """Stop all active camera workers on application shutdown."""
        with self._lock:
            for camera_id, worker in list(self._workers.items()):
                logger.info(f"Stopping camera '{camera_id}' during shutdown...")
                worker.stop()
            self._workers.clear()


# Global Singleton Instance
camera_manager = CameraManager()
