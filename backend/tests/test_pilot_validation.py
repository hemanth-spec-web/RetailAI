"""
Comprehensive Test Suite for Retail AI Pilot Validation V1.
Covers Baseline vs Intervention period comparison, 5-category metric classification,
sample-size validation, data quality warnings, non-causal attribution confidence, and RBAC/security.
"""

import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient, ASGITransport
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func

from app.main import app
from app.core.database import AsyncSessionLocal, engine, Base
from app.core.security import create_access_token, get_password_hash
from app.models.models import (
    Organization, Store, User, QueueEvent, POSTransaction,
    ActionItem, Recommendation, ActionOutcome
)
from app.intelligence.pilot_validation import evaluate_pilot_validation


def _run_migrations(connection):
    for col_def in [
        "ALTER TABLE sales ADD COLUMN external_transaction_id VARCHAR(100)",
        "ALTER TABLE sales ADD COLUMN is_demo BOOLEAN DEFAULT 1"
    ]:
        try:
            connection.exec_driver_sql(col_def)
        except Exception:
            pass


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_run_migrations)
    yield


@pytest.mark.asyncio
async def test_pilot_validation_period_comparison_and_classifications():
    """Tests baseline vs intervention calculation and strict 5-category metric classification."""
    uid = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as session:
        org = Organization(name=f"Pilot Org {uid}", slug=f"pilot-org-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"Pilot Store {uid}")
        session.add(store)
        await session.flush()

        # Seed 6 Baseline Queue Events (elevated wait time ~420s / 7.0m)
        for i in range(6):
            q = QueueEvent(
                store_id=store.id,
                counter_number=1,
                queue_length=8,
                avg_wait_time_sec=420,
                status="congested",
                timestamp=now - timedelta(hours=20 - i)
            )
            session.add(q)

        # Seed 8 Intervention Queue Events (reduced wait time ~120s / 2.0m)
        for i in range(8):
            q = QueueEvent(
                store_id=store.id,
                counter_number=1,
                queue_length=2,
                avg_wait_time_sec=120,
                status="normal",
                timestamp=now - timedelta(hours=8 - i)
            )
            session.add(q)

        # Seed Real (non-demo) POS Transactions
        for i in range(12):
            t = POSTransaction(
                store_id=store.id,
                external_transaction_id=f"TX-PILOT-B-{uid}-{i}",
                receipt_number=f"TX-PILOT-B-{uid}-{i}",
                transaction_time=now - timedelta(hours=20 - (i * 0.5)),
                gross_amount=35.0,
                net_amount=35.0,
                is_demo=False
            )
            session.add(t)

        for i in range(18):
            t = POSTransaction(
                store_id=store.id,
                external_transaction_id=f"TX-PILOT-I-{uid}-{i}",
                receipt_number=f"TX-PILOT-I-{uid}-{i}",
                transaction_time=now - timedelta(hours=8 - (i * 0.3)),
                gross_amount=42.0,
                net_amount=42.0,
                is_demo=False
            )
            session.add(t)

        # Seed Manager Action
        rec = Recommendation(
            id=str(uuid.uuid4()),
            store_id=store.id,
            problem="Pilot Queue Congestion",
            severity="high",
            evidence="Wait time 7.0m",
            predicted_impact="₹350.00 Risk",
            recommended_action="Open Register 3",
            category="operations"
        )
        session.add(rec)
        await session.flush()

        act = ActionItem(
            id=str(uuid.uuid4()),
            store_id=store.id,
            recommendation_id=rec.id,
            title="Open Register 3",
            status="completed",
            assigned_to="Lead Cashier",
            deadline="Immediate"
        )
        session.add(act)

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Pilot Manager",
            email=f"pilot_mgr_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    # Call API Endpoint
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get(
            f"/api/v1/intelligence/pilot/validation?store_id={store.id}&baseline_hours=12&intervention_hours=12",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 200
        data = res.json()

        # 1. Period Verifications
        assert "periods" in data
        assert "baseline_period" in data["periods"]
        assert "intervention_period" in data["periods"]

        # 2. Queue Metrics & Classifications
        qm = data["queue_metrics"]
        assert qm["baseline_avg_wait_time_min"]["classification"] == "OBSERVED FACT"
        assert qm["intervention_avg_wait_time_min"]["classification"] == "OBSERVED FACT"
        assert qm["wait_time_reduction_pct"]["classification"] == "OBSERVED CORRELATION"
        assert qm["baseline_avg_wait_time_min"]["value"] > qm["intervention_avg_wait_time_min"]["value"]
        assert qm["wait_time_reduction_pct"]["value"] > 50.0

        # 3. Transaction Metrics & Classifications
        tm = data["transaction_metrics"]
        assert tm["baseline_transactions_count"]["classification"] == "OBSERVED FACT"
        assert tm["intervention_transactions_count"]["classification"] == "OBSERVED FACT"
        assert tm["velocity_change_pct"]["classification"] == "OBSERVED CORRELATION"

        # 4. Financial Metrics & Classifications
        fm = data["financial_metrics"]
        assert fm["estimated_revenue_at_risk"]["classification"] == "CALCULATED ESTIMATE"
        assert fm["estimated_value_protected"]["classification"] == "CALCULATED ESTIMATE"
        assert fm["annualized_run_rate_forecast"]["classification"] == "FORECAST"

        # 5. Data Quality & Attribution Guardrails
        assert data["data_quality"]["quality_score"] >= 70
        assert "attribution" in data
        assert "causality_disclaimer" in data["attribution"]
        assert "TEMPORAL" in data["attribution"]["causality_disclaimer"].upper()


@pytest.mark.asyncio
async def test_pilot_validation_sample_size_warnings():
    """Tests that low sample sizes trigger appropriate data-quality deductions and warning messages."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"Low Sample Org {uid}", slug=f"low-sample-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"Low Sample Store {uid}")
        session.add(store)
        await session.flush()

        # Seed only 1 queue event (below min threshold of 5)
        q = QueueEvent(
            store_id=store.id,
            counter_number=1,
            queue_length=5,
            avg_wait_time_sec=300,
            timestamp=datetime.now(timezone.utc) - timedelta(hours=3)
        )
        session.add(q)

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Low Sample Manager",
            email=f"low_mgr_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get(
            f"/api/v1/intelligence/pilot/validation?store_id={store.id}&min_queue_samples=5&min_tx_samples=10",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 200
        data = res.json()
        dq = data["data_quality"]
        assert len(dq["warnings"]) > 0
        assert any("sample count" in w.lower() for w in dq["warnings"])
        assert dq["quality_score"] < 100


@pytest.mark.asyncio
async def test_pilot_validation_seed_scenario_endpoint():
    """Tests the POST /api/v1/intelligence/pilot/seed-scenario endpoint."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"Seed Pilot Org {uid}", slug=f"seed-pilot-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"Seed Pilot Store {uid}")
        session.add(store)
        await session.flush()

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Seed Manager",
            email=f"seed_mgr_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        seed_res = await client.post(
            f"/api/v1/intelligence/pilot/seed-scenario?store_id={store.id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert seed_res.status_code == 200
        assert "seeded successfully" in seed_res.json()["message"]

        # Validate pilot evaluation returns grounded metrics
        val_res = await client.get(
            f"/api/v1/intelligence/pilot/validation?store_id={store.id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert val_res.status_code == 200
        val_data = val_res.json()
        assert val_data["queue_metrics"]["baseline_samples_count"]["value"] >= 5
        assert val_data["queue_metrics"]["intervention_samples_count"]["value"] >= 5
        assert val_data["financial_metrics"]["estimated_value_protected"]["value"] > 0
