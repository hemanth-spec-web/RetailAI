"""
Unit and Integration Tests for Commercial Camera Management, Setup Diagnostics, and Queue Action Center Trigger.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.security import create_access_token


from app.core.database import engine, Base, AsyncSessionLocal
from app.services.demo.simulator import seed_demo_database


@pytest_asyncio.fixture(scope="session", autouse=True)
async def init_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_demo_database(session)
    yield


@pytest_asyncio.fixture
async def auth_headers():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "manager@abcretail.com",
            "password": "Manager@1234"
        })
        token = login_res.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_camera_onboarding_and_diagnostics_flow(auth_headers):
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Get active store
        stores_res = await client.get("/api/v1/stores", headers=auth_headers)
        assert stores_res.status_code == 200
        store_id = stores_res.json()[0]["id"]

        # 1. Test Camera Diagnostics Endpoint (Synthetic)
        test_payload = {
            "source_type": "synthetic",
            "model_name": "yolov8n.pt"
        }
        diag_res = await client.post("/api/v1/cameras/test", json=test_payload, headers=auth_headers)
        assert diag_res.status_code == 200
        diag_data = diag_res.json()
        assert diag_data["overall_result"] == "PASS"
        assert diag_data["camera_connection"] == "PASS"
        assert diag_data["frame_stream"] == "PASS"
        assert diag_data["yolo_initialization"] == "PASS"
        assert diag_data["inference"] == "PASS"
        assert diag_data["tracking"] == "PASS"

        # 2. Onboard a New Camera
        create_payload = {
            "name": "Checkout Counter 2 Live Cam",
            "store_id": store_id,
            "source_type": "synthetic",
            "zone_assigned": "Checkout Area",
            "resolution": "1080p",
            "fps": 30,
            "is_demo": False
        }
        create_res = await client.post("/api/v1/cameras", json=create_payload, headers=auth_headers)
        assert create_res.status_code == 201
        cam_data = create_res.json()
        cam_id = cam_data["id"]
        assert cam_data["name"] == "Checkout Counter 2 Live Cam"

        # 3. Test the Onboarded Camera via {id}/test
        cam_test_res = await client.post(f"/api/v1/cameras/{cam_id}/test", headers=auth_headers)
        assert cam_test_res.status_code == 200
        assert cam_test_res.json()["overall_result"] == "PASS"

        # 4. Update Camera
        update_res = await client.patch(f"/api/v1/cameras/{cam_id}", json={"name": "Checkout Front Aisle Cam"}, headers=auth_headers)
        assert update_res.status_code == 200
        assert update_res.json()["name"] == "Checkout Front Aisle Cam"

        # 5. Delete Camera
        del_res = await client.delete(f"/api/v1/cameras/{cam_id}", headers=auth_headers)
        assert del_res.status_code == 200


@pytest.mark.asyncio
async def test_queue_action_center_trigger_integration():
    from app.cv.action_trigger import check_and_trigger_queue_recommendation, _TRIGGER_COOLDOWN
    from app.core.database import AsyncSessionLocal
    from app.models.models import ActionItem, Recommendation, Store
    from sqlalchemy import select

    _TRIGGER_COOLDOWN.clear()

    async with AsyncSessionLocal() as db:
        store_res = await db.execute(select(Store))
        store = store_res.scalars().first()
        store_id = store.id

    high_queue_stats = [
        {
            "queue_name": "Checkout Counter 1 Queue",
            "customer_count": 5,
            "estimated_wait_minutes": 3.8,
            "sla_breached": True
        }
    ]

    action_id = await check_and_trigger_queue_recommendation(
        store_id=store_id,
        camera_id="CAM-TEST-01",
        queue_stats=high_queue_stats
    )
    assert action_id is not None

    async with AsyncSessionLocal() as db:
        item_res = await db.execute(select(ActionItem).where(ActionItem.id == action_id))
        item = item_res.scalar_one_or_none()
        assert item is not None
        assert "Checkout" in item.title
        assert item.status == "open"

        rec_res = await db.execute(select(Recommendation).where(Recommendation.id == item.recommendation_id))
        rec = rec_res.scalar_one_or_none()
        assert rec is not None
        assert rec.severity in ["high", "critical"]
        assert "CAM-TEST-01" in rec.evidence

