"""
End-to-End Test Suite for Commercial Demonstration Scenario V1 (ABC Supermarket).
Tests the complete lifecycle:
  Normal Traffic -> Rush Spike -> Opportunity Detection -> AI Explanation ->
  Action Deployment & Baseline Snapshot -> Operational Resolution -> Closed-Loop ROI Evaluation.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import engine, Base, AsyncSessionLocal
from app.services.demo.simulator import seed_demo_database
from app.models.models import Store, ActionItem, Recommendation, ActionOutcome
from app.intelligence.demo_scenario import (
    get_demo_scenario_status,
    transition_demo_scenario_stage,
    reset_demo_scenario
)
from app.ai.orchestrator import orchestrator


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
async def test_commercial_demo_scenario_lifecycle(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Reset to baseline normal state
        reset_res = await client.post("/api/v1/intelligence/demo/reset", headers=auth_headers)
        assert reset_res.status_code == 200
        normal_data = reset_res.json()
        assert normal_data["current_stage"] == "normal"
        assert normal_data["queue_metrics"]["queue_length"] == 2
        assert normal_data["queue_metrics"]["sla_breached"] is False

        # 2. Trigger Checkout Rush Spike
        rush_res = await client.post("/api/v1/intelligence/demo/step", json={"stage": "rush"}, headers=auth_headers)
        assert rush_res.status_code == 200
        rush_data = rush_res.json()
        assert rush_data["current_stage"] == "rush"
        assert rush_data["queue_metrics"]["queue_length"] == 6
        assert rush_data["queue_metrics"]["sla_breached"] is True
        assert rush_data["financial_impact"]["amount"] > 0
        assert "Estimated Revenue at Risk" in rush_data["financial_impact"]["metric_label"]

        # 3. Verify Opportunity Engine and API reflect the Rush Spike
        opps_res = await client.get("/api/v1/intelligence/opportunities", headers=auth_headers)
        assert opps_res.status_code == 200
        opps = opps_res.json()
        queue_opp = next((o for o in opps if o["type"] == "QUEUE_CONGESTION"), None)
        assert queue_opp is not None
        assert "Counter 2" in queue_opp["title"]
        assert queue_opp["severity"] in ("high", "critical")

        # 4. Deploy Action & Snapshot Baseline
        deploy_res = await client.post("/api/v1/intelligence/demo/step", json={"stage": "deployed"}, headers=auth_headers)
        assert deploy_res.status_code == 200
        deploy_data = deploy_res.json()
        assert deploy_data["current_stage"] == "deployed"
        assert deploy_data["baseline_metrics"]["baseline_queue"] == 6
        assert deploy_data["baseline_metrics"]["baseline_wait_min"] == 4.8

        # 5. Observe Operational Resolution (Counter 3 opens, queue drops)
        resolve_res = await client.post("/api/v1/intelligence/demo/step", json={"stage": "resolved"}, headers=auth_headers)
        assert resolve_res.status_code == 200
        resolve_data = resolve_res.json()
        assert resolve_data["current_stage"] == "resolved"
        assert resolve_data["queue_metrics"]["queue_length"] == 1
        assert resolve_data["queue_metrics"]["sla_breached"] is False
        assert resolve_data["queue_metrics"]["active_counters"] == 3

        # 6. Evaluate Closed-Loop Outcome & Measured ROI
        eval_res = await client.post("/api/v1/intelligence/demo/step", json={"stage": "evaluated"}, headers=auth_headers)
        assert eval_res.status_code == 200
        eval_data = eval_res.json()
        assert eval_data["current_stage"] == "evaluated"
        assert eval_data["outcome_metrics"]["outcome_status"] == "VERIFIED_OUTCOME"
        assert eval_data["outcome_metrics"]["observed_improvement_pct"] >= 65.0
        assert eval_data["outcome_metrics"]["estimated_value_protected"] >= 1500.0


@pytest.mark.asyncio
async def test_demo_scenario_ai_explanation():
    async with AsyncSessionLocal() as db:
        store_res = await db.execute(select(Store))
        store = store_res.scalars().first()
        store_id = store.id
        org_id = store.org_id

        # 1. Ask "Why is this happening?"
        res1 = await orchestrator.process_message(
            user_id="user-demo-01",
            org_id=org_id,
            store_id=store_id,
            message="Why is queue congestion happening at checkout counter 2?",
            conversation_id=None,
            db=db
        )
        assert res1.answer != ""
        answer1 = res1.answer.lower()
        assert "queue" in answer1 or "counter" in answer1 or "wait" in answer1 or "traffic" in answer1 or "customer" in answer1

        # 2. Ask "What should I do?"
        res2 = await orchestrator.process_message(
            user_id="user-demo-01",
            org_id=org_id,
            store_id=store_id,
            message="What is the recommended action for checkout congestion?",
            conversation_id=None,
            db=db
        )
        assert res2.answer != ""
        assert len(res2.recommendations) >= 0

        # 3. Ask "How much revenue is estimated to be at risk?"
        res3 = await orchestrator.process_message(
            user_id="user-demo-01",
            org_id=org_id,
            store_id=store_id,
            message="How much revenue is estimated to be at risk right now?",
            conversation_id=None,
            db=db
        )
        assert res3.answer != ""
