"""
Comprehensive Test Suite for POS Integration Layer V1.
Covers CSV validation, normalization, data quality issues, idempotency, dry-run mode,
Generic REST adapter, RBAC/security, CV+POS correlation, and demo/real mode tagging.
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
    Organization, Store, User, Product, Category, Sale, SaleItem,
    POSTransaction, POSTransactionItem, POSDataImport, POSDataQualityIssue,
    POSConnection, QueueEvent
)
from app.pos.generic_rest import GenericRESTPOSProvider
from app.pos.csv_importer import import_pos_csv
from app.pos.correlation import compute_cv_pos_correlation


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
async def test_pos_csv_valid_import_and_normalization():
    """Tests importing valid CSV data, verifying POSTransaction, Sale, and SaleItem creation."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"POS Test Org {uid}", slug=f"pos-org-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"POS Store {uid}")
        session.add(store)
        await session.flush()

        category = Category(store_id=store.id, name="Beverages")
        session.add(category)
        await session.flush()

        product = Product(
            store_id=store.id,
            category_id=category.id,
            sku=f"BEV-{uid}",
            name="Mineral Water 1L",
            cost_price=0.80,
            selling_price=1.99
        )
        session.add(product)

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    csv_data = f"""transaction_id,timestamp,sku,product_name,category,quantity,unit_price,discount,tax,total,cost,cashier_id,counter_number,payment_method
TX-POS-{uid}-1,{now_str},BEV-{uid},Mineral Water 1L,Beverages,2,1.99,0.0,0.20,4.18,0.80,Cashier_1,1,credit_card
TX-POS-{uid}-2,{now_str},BEV-{uid},Mineral Water 1L,Beverages,1,1.99,0.0,0.10,2.09,0.80,Cashier_1,1,cash
"""

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("transactions.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "completed"
        assert data["records_received"] == 2
        assert data["records_valid"] == 2
        assert data["records_rejected"] == 0
        assert data["total_sales"] == 6.27
        assert data["total_units"] == 3

    # Verify Database records
    async with AsyncSessionLocal() as session:
        # Check POSTransactions
        pos_txs = (await session.execute(
            select(POSTransaction).where(POSTransaction.store_id == store.id)
        )).scalars().all()
        assert len(pos_txs) == 2

        # Check Sales
        sales = (await session.execute(
            select(Sale).where(Sale.store_id == store.id)
        )).scalars().all()
        assert len(sales) == 2

        # Check POSDataImport record
        imports = (await session.execute(
            select(POSDataImport).where(POSDataImport.store_id == store.id)
        )).scalars().all()
        assert len(imports) == 1
        assert imports[0].status == "completed"


@pytest.mark.asyncio
async def test_pos_csv_idempotency_duplicate_rejection():
    """Tests that re-importing the same transaction ID does not duplicate POSTransaction or Sale records."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"POS Idem Org {uid}", slug=f"pos-idem-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"POS Idem Store {uid}")
        session.add(store)
        await session.flush()

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_idem_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    tx_id = f"TX-IDEM-{uid}"
    csv_data = f"""transaction_id,timestamp,sku,product_name,category,quantity,unit_price
{tx_id},{now_str},SKU-IDEM-{uid},Snack Bar,Snacks,2,2.50
"""

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # First import
        res1 = await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("test_idem.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res1.status_code == 200
        assert res1.json()["records_valid"] == 1

        # Second import with identical transaction ID
        res2 = await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("test_idem_reimport.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["duplicates"] == 1
        assert any("duplicate" in w.lower() for w in data2["warnings"])

    # Verify DB has exactly 1 POSTransaction and 1 Sale
    async with AsyncSessionLocal() as session:
        pos_tx_count = (await session.execute(
            select(func.count(POSTransaction.id)).where(POSTransaction.store_id == store.id)
        )).scalar()
        sale_count = (await session.execute(
            select(func.count(Sale.id)).where(Sale.store_id == store.id)
        )).scalar()
        assert pos_tx_count == 1
        assert sale_count == 1


@pytest.mark.asyncio
async def test_pos_csv_malformed_rows_and_data_quality():
    """Tests handling of malformed rows (bad dates, negative prices, missing columns)."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"POS Mal Org {uid}", slug=f"pos-mal-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"POS Mal Store {uid}")
        session.add(store)
        await session.flush()

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_mal_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    # CSV with 1 valid row, 1 bad date row, 1 negative price row
    csv_data = f"""transaction_id,timestamp,sku,quantity,unit_price
TX-MAL-{uid}-1,2026-09-14 10:00:00,SKU-OK-{uid},1,5.00
TX-MAL-{uid}-2,INVALID_DATE_FORMAT,SKU-BAD-DATE,1,5.00
TX-MAL-{uid}-3,2026-09-14 10:05:00,SKU-NEG-PRICE,1,-10.00
"""

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("malformed.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["records_received"] == 3
        assert data["records_valid"] == 1
        assert data["records_rejected"] == 2
        assert len(data["issues"]) >= 2
        assert any(iss["issue_type"] == "invalid_timestamp" for iss in data["issues"])
        assert any(iss["issue_type"] == "invalid_numeric" for iss in data["issues"])


@pytest.mark.asyncio
async def test_pos_csv_dry_run_mode():
    """Tests dry-run validation mode ensuring zero records are persisted to the database."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"POS Dry Org {uid}", slug=f"pos-dry-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"POS Dry Store {uid}")
        session.add(store)
        await session.flush()

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_dry_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    csv_data = f"""transaction_id,timestamp,sku,quantity,unit_price
TX-DRY-{uid},2026-09-14 12:00:00,SKU-DRY-{uid},5,10.00
"""

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/api/v1/pos/import?dry_run=true",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("dry_run.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["dry_run"] is True
        assert data["records_valid"] == 1
        assert data["total_sales"] == 50.00

    # Verify nothing was written to database
    async with AsyncSessionLocal() as session:
        pos_count = (await session.execute(
            select(func.count(POSTransaction.id)).where(POSTransaction.store_id == store.id)
        )).scalar()
        sale_count = (await session.execute(
            select(func.count(Sale.id)).where(Sale.store_id == store.id)
        )).scalar()
        assert pos_count == 0
        assert sale_count == 0


@pytest.mark.asyncio
async def test_pos_rbac_and_tenant_isolation():
    """Tests RBAC (cashier cannot import) and tenant isolation (cannot access another org's store)."""
    uid1 = uuid.uuid4().hex[:8]
    uid2 = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        # Org 1
        org1 = Organization(name=f"Org 1 {uid1}", slug=f"org-1-{uid1}")
        session.add(org1)
        await session.flush()
        store1 = Store(org_id=org1.id, name=f"Store 1 {uid1}")
        session.add(store1)
        await session.flush()

        cashier = User(
            org_id=org1.id,
            store_id=store1.id,
            full_name="Test Cashier",
            email=f"cashier_{uid1}@test.com",
            hashed_password=get_password_hash("pass"),
            role="cashier"
        )
        session.add(cashier)

        # Org 2
        org2 = Organization(name=f"Org 2 {uid2}", slug=f"org-2-{uid2}")
        session.add(org2)
        await session.flush()
        store2 = Store(org_id=org2.id, name=f"Store 2 {uid2}")
        session.add(store2)
        await session.flush()

        manager2 = User(
            org_id=org2.id,
            store_id=store2.id,
            full_name="Test Manager 2",
            email=f"manager2_{uid2}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(manager2)
        await session.commit()

        cashier_token = create_access_token(subject=cashier.id, role=cashier.role, org_id=org1.id, store_id=store1.id)
        manager2_token = create_access_token(subject=manager2.id, role=manager2.role, org_id=org2.id, store_id=store2.id)

    csv_data = f"transaction_id,timestamp,sku,quantity,unit_price\nTX-{uid1},2026-09-14 12:00:00,SKU-1,1,5.00"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Cashier attempts import -> 403 Forbidden
        res_cashier = await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {cashier_token}"},
            files={"file": ("test.csv", csv_data.encode("utf-8"), "text/csv")}
        )
        assert res_cashier.status_code == 403

        # 2. Manager 2 attempts to query store 1 -> 403 Forbidden (cross-tenant access)
        res_cross = await client.get(
            f"/api/v1/pos/status?store_id={store1.id}",
            headers={"Authorization": f"Bearer {manager2_token}"}
        )
        assert res_cross.status_code == 403


@pytest.mark.asyncio
async def test_pos_status_and_demo_tagging():
    """Tests GET /api/v1/pos/status and verifies DEMO POS DATA vs REAL POS DATA labeling."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"Status Org {uid}", slug=f"status-org-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"Status Store {uid}")
        session.add(store)
        await session.flush()

        manager = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_status_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(manager)
        await session.commit()

        token = create_access_token(subject=manager.id, role=manager.role, org_id=org.id, store_id=store.id)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Initially demo mode
        res1 = await client.get("/api/v1/pos/status", headers={"Authorization": f"Bearer {token}"})
        assert res1.status_code == 200
        assert res1.json()["data_mode"] == "DEMO POS DATA"
        assert res1.json()["is_demo"] is True

        # Import real CSV
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        csv_data = f"transaction_id,timestamp,sku,quantity,unit_price\nTX-REAL-{uid},{now_str},SKU-R1-{uid},2,12.50"
        await client.post(
            "/api/v1/pos/import",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("real_data.csv", csv_data.encode("utf-8"), "text/csv")}
        )

        # Re-check status -> REAL POS DATA
        res2 = await client.get("/api/v1/pos/status", headers={"Authorization": f"Bearer {token}"})
        assert res2.status_code == 200
        assert res2.json()["data_mode"] == "REAL POS DATA"
        assert res2.json()["is_demo"] is False
        assert res2.json()["metrics"]["transactions_imported"] >= 1
        assert res2.json()["metrics"]["sales_imported"] >= 25.0


@pytest.mark.asyncio
async def test_cv_pos_correlation_engine():
    """Tests CV Queue telemetry + POS transaction timestamp correlation calculation."""
    uid = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as session:
        org = Organization(name=f"Correlation Org {uid}", slug=f"corr-org-{uid}")
        session.add(org)
        await session.flush()

        store = Store(org_id=org.id, name=f"Correlation Store {uid}")
        session.add(store)
        await session.flush()

        now = datetime.now(timezone.utc)

        # Add Queue Events
        q1 = QueueEvent(store_id=store.id, counter_number=1, queue_length=8, avg_wait_time_sec=420, timestamp=now - timedelta(minutes=90))
        q2 = QueueEvent(store_id=store.id, counter_number=1, queue_length=2, avg_wait_time_sec=120, timestamp=now - timedelta(minutes=30))
        session.add_all([q1, q2])

        # Add POS Transactions
        tx1 = POSTransaction(
            store_id=store.id,
            external_transaction_id=f"TX-CORR-{uid}-1",
            receipt_number=f"TX-CORR-{uid}-1",
            transaction_time=now - timedelta(minutes=90),
            gross_amount=30.0,
            net_amount=30.0,
            is_demo=False
        )
        tx2 = POSTransaction(
            store_id=store.id,
            external_transaction_id=f"TX-CORR-{uid}-2",
            receipt_number=f"TX-CORR-{uid}-2",
            transaction_time=now - timedelta(minutes=30),
            gross_amount=95.0,
            net_amount=95.0,
            is_demo=False
        )
        session.add_all([tx1, tx2])

        user = User(
            org_id=org.id,
            store_id=store.id,
            full_name="Test Manager",
            email=f"manager_corr_{uid}@test.com",
            hashed_password=get_password_hash("pass"),
            role="store_manager"
        )
        session.add(user)
        await session.commit()

        token = create_access_token(subject=user.id, role=user.role, org_id=org.id, store_id=store.id)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/pos/correlation", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["analysis_type"] == "OBSERVED CORRELATION"
        assert "correlation_coefficient" in data
        assert "correlation_disclaimer" in data
        assert len(data["timeline_data"]) >= 1


@pytest.mark.asyncio
async def test_generic_rest_pos_provider():
    """Tests the GenericRESTPOSProvider helper methods and masked config."""
    provider = GenericRESTPOSProvider(
        base_url="https://pos.retail-mock.io/v1",
        api_key="secret_pos_api_key_12345678",
        store_id="store-123"
    )

    masked = provider.get_masked_config()
    assert masked["provider"] == "generic_rest"
    assert "secret_pos_api_key_12345678" not in str(masked)
    assert masked["api_key_masked"].startswith("secr")

    # Normalize a mock raw POS payload
    raw_payload = {
        "transaction_id": "REST-TX-990",
        "timestamp": "2026-09-14T15:30:00Z",
        "items": [
            {"sku": "SKU-99", "name": "Fresh Orange Juice", "quantity": 2, "unit_price": 3.50, "category": "Beverages"}
        ],
        "payment_method": "apple_pay"
    }
    normalized = provider.normalize_transaction(raw_payload)
    assert normalized.external_transaction_id == "REST-TX-990"
    assert normalized.payment_method == "apple_pay"
    assert len(normalized.items) == 1
    assert normalized.items[0].sku == "SKU-99"
    assert normalized.items[0].total_price == 7.0
