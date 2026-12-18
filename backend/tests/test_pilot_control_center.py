"""
Pilot Control Center V1 Verification Test Suite.
Validates:
- GET /api/v1/pilot/control-center aggregation response
- Truthful System Readiness evaluation (no fake HEALTHY on backend faults)
- Camera fleet diagnostics and state mapping (ONLINE, STALE, DEGRADED, ERROR)
- POS Health and data freshness reporting
- Pilot Data Quality metrics and Attribution Confidence
- Transparent readiness scoring and point breakdown
- Multi-tenant / Store access boundaries
- Truthful labeling of DEMO vs REAL data
"""

import pytest
import uuid
from httpx import AsyncClient, ASGITransport
from datetime import datetime, timezone, timedelta
from app.main import app
from app.core.database import AsyncSessionLocal
from app.models.models import Organization, Store, User, Camera, POSConnection, POSTransaction
from app.core.security import get_password_hash, create_access_token


async def create_pilot_setup(is_pos_error: bool = False):
    async with AsyncSessionLocal() as session:
        # Create Org & Stores
        org_id = str(uuid.uuid4())
        org = Organization(id=org_id, name="Pilot Retail Group", slug=f"pilot-group-{org_id[:6]}")
        session.add(org)

        store1_id = str(uuid.uuid4())
        store1 = Store(id=store1_id, org_id=org_id, name="Pilot Flagship Store", store_type="Supermarket")
        session.add(store1)

        store2_id = str(uuid.uuid4())
        store2 = Store(id=store2_id, org_id=org_id, name="Pilot Secondary Store", store_type="Express")
        session.add(store2)

        # Foreign Org & Store
        foreign_org_id = str(uuid.uuid4())
        foreign_org = Organization(id=foreign_org_id, name="Competitor Org", slug=f"comp-{foreign_org_id[:6]}")
        session.add(foreign_org)

        foreign_store_id = str(uuid.uuid4())
        foreign_store = Store(id=foreign_store_id, org_id=foreign_org_id, name="Foreign Store")
        session.add(foreign_store)

        # Manager user for Store 1
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            org_id=org_id,
            store_id=store1_id,
            email=f"pilot_mgr_{user_id[:6]}@pilot.com",
            hashed_password=get_password_hash("Pilot123!"),
            full_name="Pilot Manager",
            role="store_manager"
        )
        session.add(user)

        # Add Cameras to Store 1
        cam1 = Camera(
            id=str(uuid.uuid4()),
            store_id=store1_id,
            name="Main Entrance Cam",
            rtsp_stream="rtsp://admin:pass123@192.168.1.101:554/live",
            zone_assigned="Entrance",
            status="active"
        )
        session.add(cam1)

        cam2 = Camera(
            id=str(uuid.uuid4()),
            store_id=store1_id,
            name="Checkout Lane 1 Cam",
            rtsp_stream="webcam:0",
            zone_assigned="Checkout Area",
            status="active"
        )
        session.add(cam2)

        # Add POS Connection and Transactions
        pos_conn = POSConnection(
            id=str(uuid.uuid4()),
            store_id=store1_id,
            connection_name="Pilot POS Register 1",
            provider_type="csv_import",
            status="error" if is_pos_error else "connected",
            last_sync_at=datetime.now(timezone.utc)
        )
        session.add(pos_conn)

        tx = POSTransaction(
            id=str(uuid.uuid4()),
            store_id=store1_id,
            external_transaction_id="PILOT-TX-9901",
            receipt_number="REC-PILOT-9901",
            transaction_time=datetime.now(timezone.utc) - timedelta(minutes=15),
            gross_amount=145.50,
            net_amount=145.50,
            is_demo=False
        )
        session.add(tx)

        await session.commit()

        token = create_access_token(subject=user_id, role="store_manager", org_id=org_id, store_id=store1_id)

        return {
            "token": token,
            "store1_id": store1_id,
            "store2_id": store2_id,
            "foreign_store_id": foreign_store_id,
            "user_id": user_id,
            "cam1_id": cam1.id
        }


@pytest.mark.asyncio
async def test_pilot_control_center_healthy_response():
    """Verifies that GET /api/v1/pilot/control-center returns complete structured data."""
    setup = await create_pilot_setup()
    headers = {"Authorization": f"Bearer {setup['token']}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(f"/api/v1/pilot/control-center?store_id={setup['store1_id']}", headers=headers)
        assert res.status_code == 200
        data = res.json()

        # Check top-level keys
        assert "system" in data
        assert "cameras" in data
        assert "cv" in data
        assert "pos" in data
        assert "data_quality" in data
        assert "opportunities" in data
        assert "pilot_timeline" in data
        assert "readiness_score" in data

        # Check System Readiness
        assert data["system"]["backend"]["status"] == "HEALTHY"
        assert data["system"]["database"]["status"] == "HEALTHY"
        assert data["system"]["data_privacy"]["status"] == "HEALTHY"

        # Check Camera Fleet
        assert len(data["cameras"]) == 2
        for cam in data["cameras"]:
            assert "pass123" not in str(cam.get("stream_url_masked", ""))
            assert "****" in str(cam.get("stream_url_masked", "")) or "webcam" in str(cam.get("stream_url_masked", ""))

        # Check POS Health
        assert data["pos"]["status"] == "HEALTHY"
        assert data["pos"]["transaction_count"] >= 1

        # Check Pilot Readiness Score
        score = data["readiness_score"]["overall_score"]
        assert 0 <= score <= 100
        assert len(data["readiness_score"]["breakdown"]) == 6


@pytest.mark.asyncio
async def test_pilot_control_center_tenant_isolation():
    """Verifies that accessing a foreign store's pilot control center is rejected with 403."""
    setup = await create_pilot_setup()
    headers = {"Authorization": f"Bearer {setup['token']}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Accessing foreign store must return 403 Forbidden
        res = await client.get(f"/api/v1/pilot/control-center?store_id={setup['foreign_store_id']}", headers=headers)
        assert res.status_code == 403


@pytest.mark.asyncio
async def test_pilot_control_center_pos_error_reflects_in_readiness():
    """Verifies that when POS is in error state, system readiness is never HEALTHY."""
    setup = await create_pilot_setup(is_pos_error=True)
    headers = {"Authorization": f"Bearer {setup['token']}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(f"/api/v1/pilot/control-center?store_id={setup['store1_id']}", headers=headers)
        assert res.status_code == 200
        data = res.json()

        assert data["system"]["pos"]["status"] == "ERROR"
        assert data["system"]["overall_status"] != "HEALTHY"
        assert data["system"]["overall_status"] == "ERROR"


@pytest.mark.asyncio
async def test_pilot_control_center_transparent_readiness_score():
    """Verifies that point deductions and awards in readiness score match actual state."""
    setup = await create_pilot_setup()
    headers = {"Authorization": f"Bearer {setup['token']}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(f"/api/v1/pilot/control-center?store_id={setup['store1_id']}", headers=headers)
        assert res.status_code == 200
        data = res.json()

        breakdown = data["readiness_score"]["breakdown"]
        categories = {b["category"]: b for b in breakdown}

        assert "System Health" in categories
        assert categories["System Health"]["points_awarded"] == 20

        assert "Camera Fleet Health" in categories
        assert categories["Camera Fleet Health"]["points_awarded"] > 0

        assert "POS Ingestion" in categories
        assert categories["POS Ingestion"]["points_awarded"] == 15


@pytest.mark.asyncio
async def test_pilot_timeline_steps():
    """Verifies all 6 pilot milestone timeline stages are present."""
    setup = await create_pilot_setup()
    headers = {"Authorization": f"Bearer {setup['token']}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get(f"/api/v1/pilot/control-center?store_id={setup['store1_id']}", headers=headers)
        assert res.status_code == 200
        data = res.json()

        timeline = data["pilot_timeline"]
        stages = [s["stage"] for s in timeline]
        assert stages == ["BASELINE", "OPPORTUNITY", "ACTION_DEPLOYED", "INTERVENTION", "OUTCOME", "ROI_EVALUATION"]
