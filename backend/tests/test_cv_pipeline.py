import pytest
import pytest_asyncio
import time
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.cv.config import CVConfig
from app.cv.tracker import MultiObjectTracker, Track
from app.cv.detector import Detection
from app.cv.spatial import VirtualLine, StoreZoneManager, point_in_polygon
from app.cv.analytics import CVAnalyticsAggregator
from app.cv.sources import SyntheticVideoSource
from app.cv.manager import camera_manager


@pytest_asyncio.fixture
async def auth_headers():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "manager@abcretail.com",
            "password": "Manager@1234"
        })
        token = login_res.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}


def test_point_in_polygon():
    # Square polygon from (0.1, 0.1) to (0.5, 0.5)
    polygon = [(0.1, 0.1), (0.5, 0.1), (0.5, 0.5), (0.1, 0.5)]
    
    assert point_in_polygon((0.3, 0.3), polygon) is True
    assert point_in_polygon((0.05, 0.3), polygon) is False
    assert point_in_polygon((0.8, 0.8), polygon) is False


def test_virtual_line_crossing_and_debouncing():
    # Horizontal line at y=0.5
    line = VirtualLine(p1=(0.0, 0.5), p2=(1.0, 0.5), line_name="test_entry", debounce_seconds=2.0)
    
    # Track moving from y=0.4 to y=0.6 (downwards crossing)
    track1 = Track(
        track_id=101,
        first_seen=time.time(),
        last_seen=time.time(),
        current_bbox=(100, 100, 200, 200),
        current_center=(150, 150),
        norm_center=(0.5, 0.6),
        confidence=0.95,
        trajectory=[(0.5, 0.4), (0.5, 0.6)]
    )

    crossing = line.check_crossing(track1)
    assert crossing in ("entry", "exit")
    initial_entries = line.total_entries
    initial_exits = line.total_exits
    assert initial_entries + initial_exits == 1

    # Immediate second check should be debounced (no double count)
    track1.trajectory.append((0.5, 0.65))
    crossing_debounce = line.check_crossing(track1)
    assert crossing_debounce is None
    assert line.total_entries == initial_entries
    assert line.total_exits == initial_exits


def test_store_zone_and_queue_analytics():
    zones = {
        "Entrance": [(0.0, 0.0), (1.0, 0.0), (1.0, 0.3), (0.0, 0.3)],
        "Checkout": [(0.0, 0.7), (1.0, 0.7), (1.0, 1.0), (0.0, 1.0)]
    }
    queue_zones = {
        "Counter 1 Queue": [(0.1, 0.75), (0.4, 0.75), (0.4, 0.95), (0.1, 0.95)]
    }

    manager = StoreZoneManager(store_zones=zones, queue_zones=queue_zones, service_rate_seconds=30.0)

    # Track inside Entrance
    track_entrance = Track(
        track_id=1,
        first_seen=time.time(),
        last_seen=time.time(),
        current_bbox=(100, 50, 150, 100),
        current_center=(125, 75),
        norm_center=(0.5, 0.15),
        confidence=0.90
    )

    # Track inside Counter 1 Queue
    track_queue = Track(
        track_id=2,
        first_seen=time.time() - 40,
        last_seen=time.time(),
        current_bbox=(150, 380, 200, 440),
        current_center=(175, 410),
        norm_center=(0.25, 0.85),
        confidence=0.92
    )

    res = manager.update_spatial_tracking([track_entrance, track_queue])
    assert res["zone_distribution"]["Entrance"] == 1
    assert res["zone_distribution"]["Checkout"] == 1
    assert res["total_in_queue"] == 1
    assert res["queue_stats"][0]["customer_count"] == 1
    assert res["queue_stats"][0]["estimated_wait_seconds"] == 30


def test_multi_object_tracker_associations_and_aging():
    tracker = MultiObjectTracker(max_track_age=5, min_hits=1, iou_threshold=0.2)

    # Frame 1: Single detection at (100, 100, 160, 220)
    det1 = Detection(
        class_id=0,
        class_name="person",
        confidence=0.92,
        bbox=(100, 100, 160, 220),
        center=(130, 160),
        norm_bbox=(0.15, 0.20, 0.25, 0.45),
        norm_center=(0.20, 0.32)
    )
    active_tracks1 = tracker.update([det1])
    assert len(active_tracks1) == 1
    track_id = active_tracks1[0].track_id

    # Frame 2: Person moves slightly to (105, 102, 165, 222)
    det2 = Detection(
        class_id=0,
        class_name="person",
        confidence=0.94,
        bbox=(105, 102, 165, 222),
        center=(135, 162),
        norm_bbox=(0.16, 0.21, 0.26, 0.46),
        norm_center=(0.21, 0.33)
    )
    active_tracks2 = tracker.update([det2])
    assert len(active_tracks2) == 1
    assert active_tracks2[0].track_id == track_id # Stable anonymous ID maintained

    # Simulate 6 empty frames (exceeds max_track_age=5)
    for _ in range(6):
        tracker.update([])

    assert len(tracker.tracks) == 0 # Expired and cleaned up


def test_synthetic_source_lifecycle():
    source = SyntheticVideoSource(width=640, height=480, fps=25.0)
    assert source.open() is True
    assert source.is_opened is True

    ret, frame = source.read_frame()
    assert ret is True
    assert frame is not None

    source.release()
    assert source.is_opened is False


@pytest.mark.asyncio
async def test_cameras_api_unauthenticated():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/cameras")
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_cameras_api_lifecycle_and_telemetry(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. List cameras
        list_res = await ac.get("/api/v1/cameras", headers=auth_headers)
        assert list_res.status_code == 200
        cameras = list_res.json()
        assert len(cameras) > 0
        cam_id = cameras[0]["id"]

        # 2. Get camera detail
        detail_res = await ac.get(f"/api/v1/cameras/{cam_id}", headers=auth_headers)
        assert detail_res.status_code == 200
        cam_detail = detail_res.json()
        assert cam_detail["id"] == cam_id
        assert "stream_url_masked" in cam_detail

        # 3. Start camera in synthetic mode
        start_res = await ac.post(
            f"/api/v1/cameras/{cam_id}/start",
            headers=auth_headers,
            json={"source_type": "synthetic"}
        )
        assert start_res.status_code == 200

        # 4. Check worker status & telemetry
        time.sleep(0.3)
        status_res = await ac.get(f"/api/v1/cameras/{cam_id}/status", headers=auth_headers)
        assert status_res.status_code == 200

        telem_res = await ac.get(f"/api/v1/cameras/{cam_id}/telemetry", headers=auth_headers)
        assert telem_res.status_code == 200
        telem = telem_res.json()
        assert "current_occupancy" in telem
        assert "zone_distribution" in telem
        assert "queue_stats" in telem

        # 5. Stop camera
        stop_res = await ac.post(f"/api/v1/cameras/{cam_id}/stop", headers=auth_headers)
        assert stop_res.status_code == 200
        assert stop_res.json()["status"] == "stopped"
