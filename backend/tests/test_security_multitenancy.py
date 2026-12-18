import pytest
import pytest_asyncio
import uuid
from httpx import AsyncClient, ASGITransport
from datetime import timedelta
from app.main import app
from app.core.database import engine, Base, AsyncSessionLocal
from app.core.security import get_password_hash, create_access_token
from app.models.models import Organization, Store, User, Product, InventoryItem, Category
from app.services.demo.simulator import seed_demo_database

@pytest_asyncio.fixture(scope="session", autouse=True)
async def init_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_demo_database(session)
    yield

@pytest_asyncio.fixture
async def tenant_setup():
    """Sets up a separate Organization B with a Store and Manager for multi-tenancy testing."""
    async with AsyncSessionLocal() as db:
        # Check if Org B already exists
        from sqlalchemy import select
        existing = await db.execute(select(Organization).where(Organization.slug == "xyz-retail-corp"))
        org_b = existing.scalars().first()
        if not org_b:
            org_b_id = str(uuid.uuid4())
            org_b = Organization(
                id=org_b_id,
                name="XYZ Retail Corp",
                slug="xyz-retail-corp",
                plan="Standard"
            )
            db.add(org_b)

            store_b_id = str(uuid.uuid4())
            store_b = Store(
                id=store_b_id,
                org_id=org_b_id,
                name="XYZ Corner Mart",
                store_type="Convenience"
            )
            db.add(store_b)

            user_b = User(
                id=str(uuid.uuid4()),
                org_id=org_b_id,
                store_id=store_b_id,
                email="manager@xyzretail.com",
                hashed_password=get_password_hash("XyzManager@1234"),
                full_name="Alex Rivera (XYZ Manager)",
                role="store_manager",
                is_active=True
            )
            db.add(user_b)
            await db.commit()

        # Find Org A primary store
        org_a_store_res = await db.execute(select(Store).where(Store.name.like("%Downtown%")))
        org_a_store = org_a_store_res.scalars().first()
        
        org_a_store2_res = await db.execute(select(Store).where(Store.name.like("%Metro%")))
        org_a_store2 = org_a_store2_res.scalars().first()

        org_b_store_res = await db.execute(select(Store).where(Store.name.like("%XYZ%")))
        org_b_store = org_b_store_res.scalars().first()

        return {
            "org_a_store_id": org_a_store.id,
            "org_a_store2_id": org_a_store2.id if org_a_store2 else None,
            "org_b_store_id": org_b_store.id
        }

@pytest.mark.asyncio
async def test_unauthenticated_endpoints_rejected():
    """Verify that all protected business endpoints reject requests without a token."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        endpoints = [
            ("GET", "/api/v1/dashboard/kpis"),
            ("GET", "/api/v1/dashboard/hourly-traffic"),
            ("GET", "/api/v1/dashboard/top-insights"),
            ("GET", "/api/v1/action-center/items"),
            ("GET", "/api/v1/inventory/items"),
            ("GET", "/api/v1/inventory/expiry-alerts"),
            ("GET", "/api/v1/sales/summary"),
            ("GET", "/api/v1/sales/category-performance"),
            ("GET", "/api/v1/sales/margin-quadrants"),
            ("GET", "/api/v1/stores"),
            ("GET", "/api/v1/organizations/chain-comparison"),
            ("GET", "/api/v1/analytics/visitors/summary"),
            ("GET", "/api/v1/analytics/queues/status"),
            ("GET", "/api/v1/staff/recommendations"),
            ("GET", "/api/v1/iot/readings"),
            ("GET", "/api/v1/safety/events"),
            ("POST", "/api/v1/ai-assistant/query"),
            ("GET", "/api/v1/integrations"),
            ("GET", "/api/v1/reports/daily-summary"),
            ("GET", "/api/v1/health/roi-summary")
        ]

        for method, endpoint in endpoints:
            if method == "GET":
                res = await ac.get(endpoint)
            else:
                res = await ac.post(endpoint, json={"question": "hello"})
            assert res.status_code == 401, f"Expected 401 for unauthenticated {method} {endpoint}, got {res.status_code}"

@pytest.mark.asyncio
async def test_invalid_and_expired_jwt_rejected():
    """Verify that invalid tokens and expired tokens are rejected with 401."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Invalid signature / format
        bad_headers = {"Authorization": "Bearer invalid.token.signature"}
        res = await ac.get("/api/v1/dashboard/kpis", headers=bad_headers)
        assert res.status_code == 401

        # Expired token
        expired_token = create_access_token(
            subject="test-user-id",
            role="store_manager",
            org_id="test-org-id",
            expires_delta=timedelta(seconds=-60)
        )
        expired_headers = {"Authorization": f"Bearer {expired_token}"}
        res = await ac.get("/api/v1/dashboard/kpis", headers=expired_headers)
        assert res.status_code == 401

@pytest.mark.asyncio
async def test_cross_tenant_isolation_forbidden(tenant_setup):
    """Verify that Tenant B manager cannot access Tenant A store data (Returns 403 Forbidden)."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as XYZ (Tenant B) manager
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "manager@xyzretail.com",
            "password": "XyzManager@1234"
        })
        assert login_res.status_code == 200
        token_b = login_res.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        target_store_a = tenant_setup["org_a_store_id"]

        # Attempt to access Org A's store KPIs
        res_kpis = await ac.get(f"/api/v1/dashboard/kpis?store_id={target_store_a}", headers=headers_b)
        assert res_kpis.status_code == 403, f"Expected 403 Forbidden for cross-tenant KPIs, got {res_kpis.status_code}"

        # Attempt to access Org A's store layout
        res_layout = await ac.get(f"/api/v1/stores/{target_store_a}/layout", headers=headers_b)
        assert res_layout.status_code == 403

        # Attempt to access Org A's inventory
        res_inv = await ac.get(f"/api/v1/inventory/items?store_id={target_store_a}", headers=headers_b)
        assert res_inv.status_code == 403

        # Attempt to access Org A's sales
        res_sales = await ac.get(f"/api/v1/sales/summary?store_id={target_store_a}", headers=headers_b)
        assert res_sales.status_code == 403

@pytest.mark.asyncio
async def test_org_owner_multi_store_access(tenant_setup):
    """Verify that Org Owner can access all stores within their own organization."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as Org Owner of ABC Retail Group
        login_res = await ac.post("/api/v1/auth/login", json={
            "email": "owner@abcretail.com",
            "password": "Owner@1234"
        })
        assert login_res.status_code == 200
        token_owner = login_res.json()["access_token"]
        headers_owner = {"Authorization": f"Bearer {token_owner}"}

        store_a1 = tenant_setup["org_a_store_id"]
        store_a2 = tenant_setup["org_a_store2_id"]

        # Owner accesses Store 1
        res1 = await ac.get(f"/api/v1/dashboard/kpis?store_id={store_a1}", headers=headers_owner)
        assert res1.status_code == 200

        # Owner accesses Store 2
        if store_a2:
            res2 = await ac.get(f"/api/v1/dashboard/kpis?store_id={store_a2}", headers=headers_owner)
            assert res2.status_code == 200

        # Owner gets multi-store chain comparison
        res_chain = await ac.get("/api/v1/organizations/chain-comparison", headers=headers_owner)
        assert res_chain.status_code == 200
        chain_stores = res_chain.json()
        assert len(chain_stores) >= 2
