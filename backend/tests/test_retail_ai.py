import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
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
async def test_root():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/")
        assert res.status_code == 200
        data = res.json()
        assert data["platform"] == "Retail AI - AI Operating System for Physical Retail"

@pytest.mark.asyncio
async def test_auth_login_manager():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "manager@abcretail.com",
            "password": "Manager@1234"
        })
        assert login_res.status_code == 200
        token_data = login_res.json()
        assert "access_token" in token_data
        assert token_data["role"] == "store_manager"

@pytest.mark.asyncio
async def test_dashboard_kpis(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/dashboard/kpis", headers=auth_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["store_status"] == "Open"
        assert data["today_sales"] > 0
        assert data["conversion_rate_pct"] > 0

@pytest.mark.asyncio
async def test_action_center_workflow(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        items_res = await ac.get("/api/v1/action-center/items", headers=auth_headers)
        assert items_res.status_code == 200
        items = items_res.json()
        assert len(items) > 0
        
        target_item = items[0]
        item_id = target_item["id"]
        
        outcome_res = await ac.post("/api/v1/action-center/outcomes", headers=auth_headers, json={
            "action_item_id": item_id,
            "did_solve_problem": True,
            "user_rating": 5,
            "baseline_metric_name": "Queue Wait Time",
            "baseline_value": 4.8,
            "post_action_value": 2.1,
            "estimated_roi_impact": "56% wait time reduction; $180 revenue protected",
            "feedback_notes": "Counter 3 deployment immediately cleared queue surge."
        })
        assert outcome_res.status_code == 200
        assert "outcome_id" in outcome_res.json()

@pytest.mark.asyncio
async def test_inventory_and_forecast(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        inv_res = await ac.get("/api/v1/inventory/items", headers=auth_headers)
        assert inv_res.status_code == 200
        items = inv_res.json()
        assert len(items) > 0
        
        fc_res = await ac.get("/api/v1/forecasting/demand-curve?product_name=Fresh%20Whole%20Milk%201L", headers=auth_headers)
        assert fc_res.status_code == 200
        fc = fc_res.json()
        assert len(fc["forecast_points"]) == 7

@pytest.mark.asyncio
async def test_ai_business_assistant(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        chat_res = await ac.post("/api/v1/ai-assistant/query", headers=auth_headers, json={
            "question": "Which products may stock out?"
        })
        assert chat_res.status_code == 200
        ans = chat_res.json()
        assert "Milk" in ans["answer"]
        assert len(ans["action_suggestions"]) > 0

@pytest.mark.asyncio
async def test_store_layout_and_simulation(auth_headers):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Fetch stores list first to get valid store id
        stores_res = await ac.get("/api/v1/stores", headers=auth_headers)
        assert stores_res.status_code == 200
        stores = stores_res.json()
        store_id = stores[0]["id"]

        layout_res = await ac.get(f"/api/v1/stores/{store_id}/layout", headers=auth_headers)
        assert layout_res.status_code == 200
        layout = layout_res.json()
        assert len(layout["zones"]) > 0
        
        sim_res = await ac.post("/api/v1/stores/what-if-simulation", headers=auth_headers, json={
            "source_zone": "Aisle 3",
            "target_zone": "Entrance Promenade",
            "item_category": "Snacks & Confectionery"
        })
        assert sim_res.status_code == 200
        sim_data = sim_res.json()
        assert sim_data["estimated_sales_impact_usd"] > 0

