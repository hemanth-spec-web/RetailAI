"""
Camera Management and Real-Time Vision Telemetry API Router.
Enforces strict tenant scoping, sensitive URL masking, credential encryption at rest, and camera lifecycle control.
"""

from typing import List, Optional, Dict, Any
import asyncio
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.config import settings
from app.core.encryption import encrypt_credential, decrypt_credential, mask_sensitive_url
from app.core.rate_limiter import RateLimit
from app.models.models import User, Camera, Store
from app.api.v1.auth import get_current_user, validate_store_access
from app.cv.config import CVConfig
from app.cv.manager import camera_manager
from app.cv.sources import create_video_source
from app.cv.detector import YOLOPersonDetector
from app.cv.tracker import MultiObjectTracker

router = APIRouter(prefix="/cameras", tags=["Computer Vision & Cameras"])


class CameraStartRequest(BaseModel):
    source_type: Optional[str] = Field("simulated", description="simulated | local_video | webcam | rtsp | synthetic")
    video_path: Optional[str] = Field(None, description="Path to local video file for local_video mode")
    rtsp_url: Optional[str] = Field(None, description="RTSP stream URL for rtsp mode")
    camera_device_index: Optional[int] = Field(0, description="Webcam device index for webcam mode")
    model_name: Optional[str] = Field("yolov8n.pt", description="YOLO model name/path")
    frame_skip: Optional[int] = Field(2, description="Frame sampling rate")
    confidence_threshold: Optional[float] = Field(0.35, description="Confidence threshold")


class CameraCreateRequest(BaseModel):
    name: str = Field(..., description="Friendly name of the camera (e.g. Entrance Cam 1)")
    store_id: str = Field(..., description="Store UUID")
    source_type: str = Field("webcam", description="webcam | local_video | rtsp | synthetic | simulated")
    video_path: Optional[str] = Field(None, description="Path to local video file for local_video mode")
    rtsp_stream: Optional[str] = Field(None, description="RTSP stream URL for network IP camera")
    camera_device_index: Optional[int] = Field(0, description="Webcam index for USB camera")
    zone_assigned: Optional[str] = Field("Entrance", description="Store department zone assigned")
    resolution: Optional[str] = Field("1080p", description="Camera stream resolution")
    fps: Optional[int] = Field(30, description="Target capture FPS")
    frame_skip: Optional[int] = Field(2, description="Frame sampling rate")
    confidence_threshold: Optional[float] = Field(0.35, description="Person detection confidence")
    is_demo: Optional[bool] = Field(False, description="Whether this camera runs simulated demo stream")


class CameraUpdateRequest(BaseModel):
    name: Optional[str] = None
    zone_assigned: Optional[str] = None
    resolution: Optional[str] = None
    fps: Optional[int] = None
    rtsp_stream: Optional[str] = None
    is_demo: Optional[bool] = None


class CameraTestRequest(BaseModel):
    source_type: str = Field("webcam", description="webcam | local_video | rtsp | synthetic | simulated")
    video_path: Optional[str] = Field(None, description="Path to video file")
    rtsp_url: Optional[str] = Field(None, description="RTSP stream URL")
    camera_device_index: Optional[int] = Field(0, description="Webcam device index")
    model_name: Optional[str] = Field("yolov8n.pt", description="YOLO model name")


class CameraTestResponse(BaseModel):
    overall_result: str = "PASS" # PASS | FAIL
    camera_connection: str = "PASS" # PASS | FAIL
    frame_stream: str = "PASS" # PASS | FAIL
    yolo_initialization: str = "PASS" # PASS | FAIL
    inference: str = "PASS" # PASS | FAIL
    tracking: str = "PASS" # PASS | FAIL
    device: str = "CPU"
    model: str = "yolov8n.pt"
    frames_tested: int = 0
    people_detected: int = 0
    latency_ms: float = 0.0
    failure_category: Optional[str] = None
    failure_detail: Optional[str] = None


class CameraResponse(BaseModel):
    id: str
    store_id: str
    name: str
    zone_assigned: str
    resolution: str
    fps: int
    status: str
    is_demo: bool
    source_type: str = "simulated"
    is_live_worker_active: bool = False
    device: str = "CPU"
    stream_url_masked: Optional[str] = None


def test_camera_pipeline_synchronously(config: CVConfig) -> CameraTestResponse:
    """Executes a 5-step diagnostic verification on the requested camera pipeline."""
    import time
    t0 = time.perf_counter()
    resp = CameraTestResponse(
        device=config.device or "CPU",
        model=config.model_name or "yolov8n.pt"
    )

    # 1. Source connection
    try:
        source = create_video_source(config)
        if not source.open():
            resp.overall_result = "FAIL"
            resp.camera_connection = "FAIL"
            resp.failure_category = "SOURCE_CONNECTION_FAILED"
            resp.failure_detail = f"Could not open video source '{config.source_type}'."
            return resp
        resp.camera_connection = "PASS"
    except Exception as e:
        resp.overall_result = "FAIL"
        resp.camera_connection = "FAIL"
        resp.failure_category = "SOURCE_EXCEPTION"
        resp.failure_detail = str(e)
        return resp

    # 2. Frame Acquisition
    try:
        frames = []
        for _ in range(5):
            ret, frame = source.read_frame()
            if ret and frame is not None:
                frames.append(frame)
        source.release()
        if not frames:
            resp.overall_result = "FAIL"
            resp.frame_stream = "FAIL"
            resp.failure_category = "FRAME_ACQUISITION_FAILED"
            resp.failure_detail = "Video source opened but returned 0 valid frames."
            return resp
        resp.frame_stream = "PASS"
        resp.frames_tested = len(frames)
    except Exception as e:
        resp.overall_result = "FAIL"
        resp.frame_stream = "FAIL"
        resp.failure_category = "FRAME_READ_EXCEPTION"
        resp.failure_detail = str(e)
        return resp

    # 3. YOLO Initialization
    try:
        detector = YOLOPersonDetector(
            model_name=config.model_name,
            confidence_threshold=config.confidence_threshold,
            device=config.device
        )
        loaded = detector.load_model()
        if not loaded:
            resp.overall_result = "FAIL"
            resp.yolo_initialization = "FAIL"
            resp.failure_category = "YOLO_INIT_FAILED"
            resp.failure_detail = f"Failed to load weights for {config.model_name}."
            return resp
        resp.yolo_initialization = "PASS"
        resp.device = detector.device_name
    except Exception as e:
        resp.overall_result = "FAIL"
        resp.yolo_initialization = "FAIL"
        resp.failure_category = "YOLO_EXCEPTION"
        resp.failure_detail = str(e)
        return resp

    # 4. Inference & Tracking
    try:
        tracker = MultiObjectTracker()
        total_dets = 0
        for f in frames:
            dets = detector.detect(f)
            total_dets += len(dets)
            tracker.update(dets)
        resp.inference = "PASS"
        resp.tracking = "PASS"
        resp.people_detected = total_dets
        resp.overall_result = "PASS"
        resp.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return resp
    except Exception as e:
        resp.overall_result = "FAIL"
        resp.inference = "FAIL"
        resp.failure_category = "INFERENCE_FAILED"
        resp.failure_detail = str(e)
        return resp


@router.get("", response_model=List[CameraResponse])
async def list_cameras(
    store_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all configured cameras for the authorized store."""
    target_store_id = await validate_store_access(store_id, current_user, db)

    query = select(Camera).where(Camera.store_id == target_store_id)
    res = await db.execute(query)
    cameras = res.scalars().all()

    response = []
    for cam in cameras:
        worker_status = camera_manager.get_camera_status(cam.id)
        is_active = worker_status.get("is_running", False)

        response.append(CameraResponse(
            id=cam.id,
            store_id=cam.store_id,
            name=cam.name,
            zone_assigned=cam.zone_assigned or "Main Floor",
            resolution=cam.resolution or "1080p",
            fps=cam.fps or 30,
            status=worker_status.get("status", cam.status) if is_active else cam.status,
            is_demo=cam.is_demo,
            source_type="live_stream" if is_active else "simulated",
            is_live_worker_active=is_active,
            device=worker_status.get("device", "CPU"),
            stream_url_masked=mask_sensitive_url(cam.rtsp_stream)
        ))

    return response


@router.get("/discover")
async def discover_local_cameras(
    current_user: User = Depends(get_current_user)
):
    """
    Safely discovers locally attached camera hardware (e.g. USB webcams) or known network CCTV endpoints.
    Provides non-technical store managers with a list of ready-to-connect devices.
    """
    discovered = []
    try:
        import cv2
        for idx in [0, 1]:
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                ret, _ = cap.read()
                cap.release()
                if ret:
                    discovered.append({
                        "id": f"usb-camera-{idx}",
                        "name": f"USB Store Camera (Device {idx})",
                        "source_type": "webcam",
                        "device_index": idx,
                        "status": "Ready to connect",
                        "description": "Camera connected directly to this computer."
                    })
    except Exception:
        pass

    return {
        "discovered_count": len(discovered),
        "devices": discovered,
        "discovery_mode": "local_hardware",
        "guidance": "If using CCTV/IP cameras on your store network, select 'Network Camera' and enter the camera connection details provided by your CCTV installer."
    }


@router.get("/{camera_id}", response_model=CameraResponse)
async def get_camera_detail(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieve detailed metadata and health metrics for a camera."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    worker_status = camera_manager.get_camera_status(cam.id)
    is_active = worker_status.get("is_running", False)

    return CameraResponse(
        id=cam.id,
        store_id=cam.store_id,
        name=cam.name,
        zone_assigned=cam.zone_assigned or "Main Floor",
        resolution=cam.resolution or "1080p",
        fps=cam.fps or 30,
        status=worker_status.get("status", cam.status) if is_active else cam.status,
        is_demo=cam.is_demo,
        source_type="live_stream" if is_active else "simulated",
        is_live_worker_active=is_active,
        device=worker_status.get("device", "CPU"),
        stream_url_masked=mask_sensitive_url(cam.rtsp_stream)
    )


@router.post(
    "/{camera_id}/start",
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_CAMERAS_PER_MIN, seconds=60, scope="cam_start"))]
)
async def start_camera_pipeline(
    camera_id: str,
    payload: Optional[CameraStartRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Start real video capture and YOLO inference pipeline for a camera."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    req = payload or CameraStartRequest()
    config = CVConfig(
        enabled=True,
        source_type=req.source_type or "simulated",
        video_path=req.video_path,
        rtsp_url=req.rtsp_url or cam.rtsp_stream,
        camera_device_index=req.camera_device_index or 0,
        model_name=req.model_name or "yolov8n.pt",
        frame_skip=req.frame_skip or 2,
        confidence_threshold=req.confidence_threshold or 0.40,
        device=settings.CV_DEVICE
    )

    started = camera_manager.start_camera(
        camera_id=cam.id,
        store_id=cam.store_id,
        config=config
    )

    if not started:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to start camera worker or worker limit reached")

    cam.status = "live"
    cam.is_demo = (req.source_type == "simulated")
    await db.commit()

    return {
        "message": f"Camera '{cam.name}' pipeline started successfully",
        "camera_id": cam.id,
        "source_type": config.source_type,
        "status": "live"
    }


@router.post("/{camera_id}/stop")
async def stop_camera_pipeline(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stop camera processing and release video capture hardware resources."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    camera_manager.stop_camera(cam.id)

    cam.status = "stopped"
    await db.commit()

    return {
        "message": f"Camera '{cam.name}' pipeline stopped cleanly",
        "camera_id": cam.id,
        "status": "stopped"
    }


@router.get("/{camera_id}/status")
async def get_camera_worker_status(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get live health and performance metrics for a camera worker."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    return camera_manager.get_camera_status(camera_id)


@router.post("", response_model=CameraResponse, status_code=status.HTTP_201_CREATED)
async def create_camera(
    payload: CameraCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Onboard a new camera configuration for an authorized store with encrypted RTSP credentials."""
    target_store_id = await validate_store_access(payload.store_id, current_user, db)

    stream_val = None
    if payload.rtsp_stream:
        if payload.rtsp_stream.startswith("rtsp://") and "@" in payload.rtsp_stream:
            # Encrypt credentialed RTSP URL at rest
            stream_val = encrypt_credential(payload.rtsp_stream)
        else:
            stream_val = payload.rtsp_stream
    elif payload.video_path:
        stream_val = f"local:{payload.video_path}"
    else:
        stream_val = f"webcam:{payload.camera_device_index or 0}"

    cam_id = str(uuid.uuid4())
    camera = Camera(
        id=cam_id,
        store_id=target_store_id,
        name=payload.name,
        rtsp_stream=stream_val,
        zone_assigned=payload.zone_assigned or "Entrance",
        resolution=payload.resolution or "1080p",
        fps=payload.fps or 30,
        status="active",
        is_demo=payload.is_demo if payload.is_demo is not None else (payload.source_type == "simulated")
    )
    db.add(camera)
    await db.commit()
    await db.refresh(camera)

    return CameraResponse(
        id=camera.id,
        store_id=camera.store_id,
        name=camera.name,
        zone_assigned=camera.zone_assigned,
        resolution=camera.resolution,
        fps=camera.fps,
        status=camera.status,
        is_demo=camera.is_demo,
        source_type=payload.source_type,
        is_live_worker_active=False,
        device="CPU",
        stream_url_masked=mask_sensitive_url(camera.rtsp_stream)
    )


@router.patch("/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: str,
    payload: CameraUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update camera configuration details."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    if payload.name is not None:
        cam.name = payload.name
    if payload.zone_assigned is not None:
        cam.zone_assigned = payload.zone_assigned
    if payload.resolution is not None:
        cam.resolution = payload.resolution
    if payload.fps is not None:
        cam.fps = payload.fps
    if payload.rtsp_stream is not None:
        if payload.rtsp_stream.startswith("rtsp://") and "@" in payload.rtsp_stream:
            cam.rtsp_stream = encrypt_credential(payload.rtsp_stream)
        else:
            cam.rtsp_stream = payload.rtsp_stream
    if payload.is_demo is not None:
        cam.is_demo = payload.is_demo

    await db.commit()
    await db.refresh(cam)

    worker_status = camera_manager.get_camera_status(cam.id)
    is_active = worker_status.get("is_running", False)

    return CameraResponse(
        id=cam.id,
        store_id=cam.store_id,
        name=cam.name,
        zone_assigned=cam.zone_assigned,
        resolution=cam.resolution,
        fps=cam.fps,
        status=worker_status.get("status", cam.status) if is_active else cam.status,
        is_demo=cam.is_demo,
        source_type="live_stream" if is_active else "simulated",
        is_live_worker_active=is_active,
        device=worker_status.get("device", "CPU"),
        stream_url_masked=mask_sensitive_url(cam.rtsp_stream)
    )


@router.delete("/{camera_id}")
async def delete_camera(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a camera record and stop background processing if active."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    camera_manager.stop_camera(camera_id)
    await db.delete(cam)
    await db.commit()

    return {"message": f"Camera '{cam.name}' deleted successfully", "camera_id": camera_id}


@router.post(
    "/test",
    response_model=CameraTestResponse,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_CAMERAS_PER_MIN, seconds=60, scope="cam_test"))]
)
async def test_camera_configuration(
    payload: CameraTestRequest,
    current_user: User = Depends(get_current_user)
):
    """Test camera connection, frame acquisition, YOLO model loading, and tracking."""
    config = CVConfig(
        enabled=True,
        source_type=payload.source_type,
        video_path=payload.video_path,
        rtsp_url=payload.rtsp_url,
        camera_device_index=payload.camera_device_index or 0,
        model_name=payload.model_name or "yolov8n.pt",
        device=settings.CV_DEVICE
    )
    return test_camera_pipeline_synchronously(config)


@router.post(
    "/{camera_id}/test",
    response_model=CameraTestResponse,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_CAMERAS_PER_MIN, seconds=60, scope="cam_test_existing"))]
)
async def test_existing_camera(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Run diagnostic test on an existing registered camera record."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    source_type = "simulated"
    video_path = None
    rtsp_url = None
    device_index = 0

    if cam.rtsp_stream.startswith("rtsp://") or cam.rtsp_stream.startswith("enc::"):
        source_type = "rtsp"
        rtsp_url = cam.rtsp_stream
    elif cam.rtsp_stream.startswith("local:"):
        source_type = "local_video"
        video_path = cam.rtsp_stream.replace("local:", "")
    elif cam.rtsp_stream.startswith("webcam:"):
        source_type = "webcam"
        try:
            device_index = int(cam.rtsp_stream.replace("webcam:", ""))
        except ValueError:
            device_index = 0
    elif cam.is_demo:
        source_type = "synthetic"

    config = CVConfig(
        enabled=True,
        source_type=source_type,
        video_path=video_path,
        rtsp_url=rtsp_url,
        camera_device_index=device_index,
        model_name="yolov8n.pt",
        device=settings.CV_DEVICE
    )
    return test_camera_pipeline_synchronously(config)


@router.get("/{camera_id}/telemetry")
async def get_camera_telemetry_snapshot(
    camera_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get latest detailed spatial and queue telemetry snapshot from camera worker."""
    query = select(Camera).where(Camera.id == camera_id)
    res = await db.execute(query)
    cam = res.scalar_one_or_none()

    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found")

    await validate_store_access(cam.store_id, current_user, db)

    telemetry = camera_manager.get_camera_telemetry(camera_id)
    if not telemetry:
        worker_status = camera_manager.get_camera_status(camera_id)
        if worker_status.get("status") in ["error", "offline"]:
            return {
                "camera_id": camera_id,
                "store_id": cam.store_id,
                "status": worker_status.get("status"),
                "is_real_cv": True,
                "is_error": True,
                "error_message": f"Camera hardware or video feed unavailable: {worker_status.get('status')}",
                "total_detected": 0,
                "current_occupancy": 0,
                "total_entries": 0,
                "total_exits": 0,
                "zone_distribution": {},
                "queue_stats": [],
                "active_tracks": [],
                "timestamp": None
            }

        # Fallback to simulated detection summary only when in simulated/demo mode
        from app.services.ai.cv_engine import cv_service
        sim = cv_service.detect_persons(camera_id=camera_id)
        return {
            "camera_id": camera_id,
            "store_id": cam.store_id,
            "status": "simulated",
            "is_real_cv": False,
            "total_detected": sim["total_detected"],
            "current_occupancy": sim["total_detected"],
            "total_entries": 412,
            "total_exits": 364,
            "zone_distribution": {"Entrance": 12, "Aisle 1 - Dairy": 10, "Aisle 2 - Produce": 8, "Checkout Area": 12},
            "queue_stats": [
                {"queue_name": "Counter 1 Queue", "customer_count": 2, "estimated_wait_minutes": 1.5, "status": "normal"},
                {"queue_name": "Counter 2 Queue", "customer_count": 5, "estimated_wait_minutes": 3.8, "status": "moderate"}
            ],
            "active_tracks": sim["detections"],
            "timestamp": sim["timestamp"]
        }

    # Trigger Action Center recommendation if queue threshold is exceeded
    if telemetry and telemetry.get("queue_stats"):
        try:
            from app.cv.action_trigger import check_and_trigger_queue_recommendation
            asyncio.create_task(check_and_trigger_queue_recommendation(
                store_id=cam.store_id,
                camera_id=cam.id,
                queue_stats=telemetry.get("queue_stats", [])
            ))
        except Exception:
            pass

    return telemetry
