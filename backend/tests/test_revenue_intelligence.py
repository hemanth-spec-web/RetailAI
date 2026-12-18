"""
Unit and Integration Tests for Commercial Intelligence & Closed-Loop ROI Engine V1.
Covers Opportunity Engine, Financial Impact Engine, Closed-Loop ROI Tracker, API endpoints, Tenant Security, and AI Tools.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import engine, Base, AsyncSessionLocal
from app.services.demo.simulator import seed_demo_database
from app.models.models import Store, ActionItem, Recommendation, ActionOutcome
from app.intelligence.financial_impact import (
    calculate_queue_financial_impact,
    calculate_stockout_financial_impact,
    calculate_expiry_financial_impact,
    calculate_margin_optimization_impact,
    calculate_staffing_financial_impact,
    calculate_demand_spike_financial_impact
)
from app.intelligence.opportunity_engine import detect_all_opportunities
from app.intelligence.roi_tracker import (
    deploy_opportunity_action,
    evaluate_action_outcome,
    get_value_protected_summary
)
from app.ai.tool_registry import dispatch_tool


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


# 1. FINANCIAL IMPACT ENGINE TESTS
def test_financial_impact_calculations():
    # A. Queue Congestion Impact
    q_res = calculate_queue_financial_impact(
        queue_length=6,
        avg_wait_sec=288.0,
        avg_basket_value=620.0,
        target_sla_sec=180.0
    )
    assert q_res["amount"] > 0
    assert q_res["metric_label"] == "Estimated Revenue at Risk"
    assert len(q_res["assumptions"]) >= 3
    assert len(q_res["data_sources"]) >= 2
    assert "delayed shoppers" in q_res["formula"]
    assert "estimate" in q_res["disclaimer"].lower()

    # B. Stockout Risk Impact
    s_res = calculate_stockout_financial_impact(
        product_name="Fresh Milk 1L",
        current_stock=8,
        selling_price=160.0,
        hourly_sales_velocity=6.0,
        replenishment_hours=4.0
    )
    assert s_res["amount"] > 0
    assert s_res["metric_label"] == "Estimated Revenue at Risk"
    assert s_res["confidence"] >= 0.80

    # C. Expiry Risk Impact
    e_res = calculate_expiry_financial_impact(
        product_name="Artisanal Bread",
        units_approaching_expiry=15,
        cost_price=120.0,
        selling_price=220.0,
        days_to_expiry=2
    )
    assert e_res["amount"] == 15 * 120.0
    assert e_res["metric_label"] == "Inventory Value at Expiry Risk"

    # D. Margin Optimization (Low Margin / High Vol & High Margin / Low Sales)
    m_low = calculate_margin_optimization_impact("Chips", 200, 40.0, 50.0, "low_margin_high_volume")
    assert m_low["amount"] > 0
    assert "Gross Margin" in m_low["metric_label"]

    m_high = calculate_margin_optimization_impact("Organic Olive Oil", 10, 400.0, 750.0, "high_margin_low_sales")
    assert m_high["amount"] > 0
    assert "Profit Upside" in m_high["metric_label"]

    # E. Staffing & Demand Spike
    staff_res = calculate_staffing_financial_impact(3.0)
    assert staff_res["amount"] > 0

    spike_res = calculate_demand_spike_financial_impact(450, 300)
    assert spike_res["amount"] > 0


# 2. OPPORTUNITY ENGINE DETECTION TESTS
@pytest.mark.asyncio
async def test_opportunity_engine_detection():
    async with AsyncSessionLocal() as db:
        store_res = await db.execute(select(Store))
        store = store_res.scalars().first()
        store_id = store.id

        opps = await detect_all_opportunities(store_id, db, is_demo_mode=True)
        assert len(opps) >= 5

        types_found = {o["type"] for o in opps}
        assert "QUEUE_CONGESTION" in types_found
        assert "STOCKOUT_RISK" in types_found
        assert "EXPIRY_RISK" in types_found

        # Check structure of each opportunity
        for opp in opps:
            assert "id" in opp
            assert "title" in opp
            assert "severity" in opp
            assert "evidence" in opp
            assert "predicted_impact" in opp
            assert "recommended_action" in opp
            assert "expected_outcome" in opp
            assert "financial_impact" in opp
            assert opp["financial_impact"]["amount"] >= 0


# 3. CLOSED-LOOP ROI TRACKER TESTS
@pytest.mark.asyncio
async def test_closed_loop_roi_lifecycle():
    async with AsyncSessionLocal() as db:
        store_res = await db.execute(select(Store))
        store = store_res.scalars().first()
        store_id = store.id

        mock_opp = {
            "id": "opp-test-queue-001",
            "title": "Test Queue Mitigation",
            "type": "QUEUE_CONGESTION",
            "severity": "high",
            "evidence": "6 customers queued at register 2",
            "predicted_impact": "₹1,850 Estimated Revenue at Risk",
            "recommended_action": "Open Register 3",
            "confidence": 0.95,
            "financial_impact": {"amount": 1850.0, "currency": "₹"}
        }

        # Step 1: Deploy action & snapshot baseline
        dep_res = await deploy_opportunity_action("opp-test-queue-001", store_id, mock_opp, db)
        assert dep_res["success"] is True
        action_id = dep_res["action_id"]
        assert dep_res["baseline_snapshot"]["baseline_value"] > 0

        # Step 2: Measure post-action evaluation outcome
        eval_res = await evaluate_action_outcome(
            action_id=action_id,
            store_id=store_id,
            db=db,
            post_metrics={"post_action_value": 1.5},
            is_demo_mode=True
        )
        assert eval_res["success"] is True
        assert eval_res["outcome_status"] == "VERIFIED_OUTCOME"
        assert eval_res["improvement_percentage"] > 0
        assert eval_res["estimated_value_protected"] > 0

        # Step 3: Check summary aggregation
        summary = await get_value_protected_summary(store_id, db)
        assert summary["total_value_protected"] > 0
        assert summary["total_actions_completed"] >= 1


# 4. INSUFFICIENT DATA & INCONCLUSIVE OUTCOME IN REAL MODE
@pytest.mark.asyncio
async def test_insufficient_data_handling():
    async with AsyncSessionLocal() as db:
        # Evaluate non-existent action in real mode
        res = await evaluate_action_outcome(
            action_id="non-existent-action-id",
            store_id="store-test-999",
            db=db,
            is_demo_mode=False
        )
        assert res["success"] is False
        assert res["outcome_status"] == "INSUFFICIENT_DATA"


# 5. REVENUE INTELLIGENCE REST API TESTS
@pytest.mark.asyncio
async def test_intelligence_api_endpoints(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # A. Summary
        sum_res = await client.get("/api/v1/intelligence/summary", headers=auth_headers)
        assert sum_res.status_code == 200
        sum_data = sum_res.json()
        assert "total_opportunities" in sum_data
        assert "estimated_total_revenue_at_risk" in sum_data
        assert "measured_value_protected" in sum_data
        assert sum_data["total_opportunities"] > 0

        # B. Opportunities list
        opps_res = await client.get("/api/v1/intelligence/opportunities", headers=auth_headers)
        assert opps_res.status_code == 200
        opps = opps_res.json()
        assert len(opps) > 0

        # C. Detailed Opportunity by ID
        target_id = opps[0]["id"]
        detail_res = await client.get(f"/api/v1/intelligence/opportunities/{target_id}", headers=auth_headers)
        assert detail_res.status_code == 200
        detail_data = detail_res.json()
        assert "financial_impact" in detail_data
        assert "assumptions" in detail_data["financial_impact"]

        # D. Revenue at Risk Breakdown
        risk_res = await client.get("/api/v1/intelligence/revenue-at-risk", headers=auth_headers)
        assert risk_res.status_code == 200
        assert "breakdown" in risk_res.json()

        # E. Value Protected Log
        val_res = await client.get("/api/v1/intelligence/value-protected", headers=auth_headers)
        assert val_res.status_code == 200
        assert "total_value_protected" in val_res.json()

        # F. Action Effectiveness
        eff_res = await client.get("/api/v1/intelligence/action-effectiveness", headers=auth_headers)
        assert eff_res.status_code == 200
        assert eff_res.json()["average_wait_time_reduction_pct"] > 0

        # G. Multi-Store Ranking
        rank_res = await client.get("/api/v1/intelligence/store-ranking", headers=auth_headers)
        assert rank_res.status_code == 200
        assert len(rank_res.json()) >= 1


# 6. TENANT ISOLATION BOUNDARY TEST
@pytest.mark.asyncio
async def test_intelligence_tenant_isolation_boundary():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Unauthenticated request rejected
        res = await client.get("/api/v1/intelligence/summary")
        assert res.status_code == 401

        # Manager from Store A accessing unassociated Store B rejected with 403
        login_res = await client.post("/api/v1/auth/login", json={
            "email": "manager@abcretail.com",
            "password": "Manager@1234"
        })
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        cross_res = await client.get("/api/v1/intelligence/summary?store_id=fake-foreign-store-uuid-999", headers=headers)
        assert cross_res.status_code in (403, 404)


# 7. AI ASSISTANT REVENUE TOOLS AND GROUNDING TEST
@pytest.mark.asyncio
async def test_ai_assistant_revenue_tools():
    async with AsyncSessionLocal() as db:
        store_res = await db.execute(select(Store))
        store = store_res.scalars().first()
        store_id = store.id

        # Dispatch get_revenue_at_risk
        risk_tool_res = await dispatch_tool("get_revenue_at_risk", {}, store_id, db)
        assert risk_tool_res["success"] is True
        assert risk_tool_res["data"]["total_revenue_at_risk"] > 0

        # Dispatch get_value_protected
        val_tool_res = await dispatch_tool("get_value_protected", {}, store_id, db)
        assert val_tool_res["success"] is True
        assert val_tool_res["data"]["total_value_protected"] > 0

        # Dispatch get_top_business_risks
        top_tool_res = await dispatch_tool("get_top_business_risks", {}, store_id, db)
        assert top_tool_res["success"] is True
        assert len(top_tool_res["data"]) > 0
