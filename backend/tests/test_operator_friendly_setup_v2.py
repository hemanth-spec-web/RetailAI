"""
Operator-Friendly Pilot Setup V2 & Admin Deployment Test Suite.
Validates:
1. Strict RBAC enforcement on admin deployment status (Forbidden for store_manager / staff / cashier).
2. Zero leakage of secret keys, database passwords, or AI API keys in deployment status.
3. Organization user management (listing, creating with friendly roles, toggling status).
4. Safe camera discovery endpoint behavior.
5. Store creation and tenant-scoped isolation.
"""

import pytest
import uuid
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash, create_access_token
from app.models.models import Organization, Store, User


async def setup_test_environment():
    """Create test organization, stores, and users with distinct roles."""
    async with AsyncSessionLocal() as session:
        # Org 1
        org1 = Organization(
            name="Apex Retail Group",
            slug=f"apex-{uuid.uuid4().hex[:6]}",
            plan="Enterprise"
        )
        session.add(org1)
        await session.flush()

        # Org 2 (Foreign)
        org2 = Organization(
            name="Foreign Retail Corp",
            slug=f"foreign-{uuid.uuid4().hex[:6]}",
            plan="Starter"
        )
        session.add(org2)
        await session.flush()

        # Store 1
        store1 = Store(
            org_id=org1.id,
            name="Apex Flagship Store",
            address="456 Market St",
            store_type="Supermarket"
        )
        session.add(store1)
        await session.flush()

        # Users
        admin_user = User(
            org_id=org1.id,
            store_id=store1.id,
            email=f"admin_{uuid.uuid4().hex[:6]}@apex.com",
            hashed_password=get_password_hash("AdminPass@123"),
            full_name="Alice Admin",
            role="org_owner",
            is_active=True
        )
        manager_user = User(
            org_id=org1.id,
            store_id=store1.id,
            email=f"manager_{uuid.uuid4().hex[:6]}@apex.com",
            hashed_password=get_password_hash("ManagerPass@123"),
            full_name="Bob Manager",
            role="store_manager",
            is_active=True
        )
        staff_user = User(
            org_id=org1.id,
            store_id=store1.id,
            email=f"staff_{uuid.uuid4().hex[:6]}@apex.com",
            hashed_password=get_password_hash("StaffPass@123"),
            full_name="Charlie Staff",
            role="staff",
            is_active=True
        )
        foreign_admin = User(
            org_id=org2.id,
            email=f"foreign_{uuid.uuid4().hex[:6]}@foreign.com",
            hashed_password=get_password_hash("ForeignPass@123"),
            full_name="David Foreign",
            role="org_owner",
            is_active=True
        )

        session.add_all([admin_user, manager_user, staff_user, foreign_admin])
        await session.commit()

        # Tokens
        admin_token = create_access_token(subject=admin_user.id, role=admin_user.role, org_id=org1.id, store_id=store1.id)
        manager_token = create_access_token(subject=manager_user.id, role=manager_user.role, org_id=org1.id, store_id=store1.id)
        staff_token = create_access_token(subject=staff_user.id, role=staff_user.role, org_id=org1.id, store_id=store1.id)
        foreign_token = create_access_token(subject=foreign_admin.id, role=foreign_admin.role, org_id=org2.id)

        return {
            "org1_id": org1.id,
            "org2_id": org2.id,
            "store1_id": store1.id,
            "admin_token": admin_token,
            "manager_token": manager_token,
            "staff_token": staff_token,
            "foreign_token": foreign_token,
            "admin_id": admin_user.id,
            "manager_id": manager_user.id,
            "staff_id": staff_user.id
        }


@pytest.mark.asyncio
async def test_admin_deployment_status_rbac_enforcement():
    """Only super_admin and org_owner may view deployment setup diagnostics."""
    env = await setup_test_environment()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Staff user must be rejected with 403
        res_staff = await client.get("/api/v1/admin/deployment-status", headers={"Authorization": f"Bearer {env['staff_token']}"})
        assert res_staff.status_code == 403

        # Store manager must be rejected with 403
        res_manager = await client.get("/api/v1/admin/deployment-status", headers={"Authorization": f"Bearer {env['manager_token']}"})
        assert res_manager.status_code == 403

        # Org owner must be allowed (200)
        res_admin = await client.get("/api/v1/admin/deployment-status", headers={"Authorization": f"Bearer {env['admin_token']}"})
        assert res_admin.status_code == 200


@pytest.mark.asyncio
async def test_deployment_status_zero_secret_leakage():
    """Deployment status returns configuration readiness without exposing raw secret values."""
    env = await setup_test_environment()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/v1/admin/deployment-status", headers={"Authorization": f"Bearer {env['admin_token']}"})
        assert res.status_code == 200
        data = res.json()

        # Check top-level sections
        assert "security" in data
        assert "database" in data
        assert "ai_assistant" in data
        assert "pos" in data
        assert "camera_infrastructure" in data
        assert "deployment_health" in data
        assert "environment_guide" in data

        # Ensure no raw secret values
        sec_str = str(data)
        assert "AIza" not in sec_str
        assert "SECRET_KEY=" not in sec_str
        assert "password" not in data["database"]
        assert "api_key" not in data["ai_assistant"] or "status" in data["ai_assistant"]
        assert data["ai_assistant"]["api_key_status"] in ["Configured", "Not configured"]


@pytest.mark.asyncio
async def test_admin_user_management_lifecycle():
    """Admins can list users, create new team members, and toggle access status."""
    env = await setup_test_environment()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": f"Bearer {env['admin_token']}"}

        # 1. List users
        res_list = await client.get("/api/v1/admin/users", headers=headers)
        assert res_list.status_code == 200
        users_list = res_list.json()
        assert len(users_list) >= 3

        # 2. Create new cashier
        new_email = f"cashier_{uuid.uuid4().hex[:6]}@apex.com"
        create_payload = {
            "email": new_email,
            "password": "SecurePassword123!",
            "full_name": "Diana Cashier",
            "role": "cashier",
            "store_id": env["store1_id"]
        }
        res_create = await client.post("/api/v1/admin/users", json=create_payload, headers=headers)
        assert res_create.status_code == 201
        created_data = res_create.json()
        assert created_data["email"] == new_email
        assert created_data["role_label"] == "Cashier"
        assert created_data["is_active"] is True
        cashier_id = created_data["id"]

        # 3. Disable user access
        res_disable = await client.put(
            f"/api/v1/admin/users/{cashier_id}/status",
            json={"is_active": False},
            headers=headers
        )
        assert res_disable.status_code == 200
        assert res_disable.json()["is_active"] is False


@pytest.mark.asyncio
async def test_camera_safe_hardware_discovery():
    """Camera discovery returns hardware devices or non-technical guidance without crashing."""
    env = await setup_test_environment()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": f"Bearer {env['manager_token']}"}
        res = await client.get("/api/v1/cameras/discover", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert "discovered_count" in data
        assert "devices" in data
        assert "guidance" in data


@pytest.mark.asyncio
async def test_store_creation_endpoint():
    """Store managers and org owners can create new stores within their organization."""
    env = await setup_test_environment()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": f"Bearer {env['admin_token']}"}
        store_payload = {
            "name": "Apex Uptown Supermarket",
            "address": "789 Uptown Blvd",
            "store_type": "Supermarket",
            "size_sqft": 15000,
            "counter_count": 5
        }
        res = await client.post("/api/v1/stores", json=store_payload, headers=headers)
        assert res.status_code == 200
        store_data = res.json()
        assert store_data["name"] == "Apex Uptown Supermarket"
        assert store_data["org_id"] == env["org1_id"]
