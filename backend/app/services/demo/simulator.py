import random
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.models import (
    Organization, Store, User, Camera, EdgeDevice, Sensor, Category,
    Product, InventoryItem, Supplier, PurchaseOrder, Sale, SaleItem,
    CustomerEvent, QueueEvent, Alert, Recommendation, ActionItem,
    ActionOutcome, StoreZone, StoreLayoutElement, Report, Integration,
    POSConnection, POSTransaction, POSTransactionItem, POSDataImport
)
from app.core.security import get_password_hash

async def seed_demo_database(db: AsyncSession):
    # Check if already seeded
    existing_org = await db.execute(select(Organization).where(Organization.slug == 'abc-retail-group'))
    if existing_org.scalars().first():
        return

    # 1. Organization
    org_id = str(uuid.uuid4())
    org = Organization(
        id=org_id,
        name="ABC Retail Group",
        slug="abc-retail-group",
        plan="Enterprise",
        settings={"currency": "USD", "timezone": "America/New_York", "demo_mode": True}
    )
    db.add(org)

    # 2. Store: ABC Supermarket (Downtown)
    store_id = str(uuid.uuid4())
    store = Store(
        id=store_id,
        org_id=org_id,
        name="ABC Supermarket (Downtown)",
        address="450 Grand Avenue, Downtown",
        store_type="Supermarket",
        size_sqft=14500,
        opening_time="08:00",
        closing_time="22:00",
        counter_count=4,
        is_active=True
    )
    db.add(store)

    # Secondary Store for Multi-Store Chain Comparison
    store2_id = str(uuid.uuid4())
    store2 = Store(
        id=store2_id,
        org_id=org_id,
        name="ABC Express (Metro Station)",
        address="12 Subway Plaza, Midtown",
        store_type="Convenience / Express",
        size_sqft=4200,
        opening_time="06:00",
        closing_time="23:00",
        counter_count=2,
        is_active=True
    )
    db.add(store2)

    # 3. Users: Super Admin, Org Owner, Store Manager, Staff
    users = [
        User(
            id=str(uuid.uuid4()),
            org_id=org_id,
            store_id=None,
            email="admin@retailai.io",
            hashed_password=get_password_hash("Admin@1234"),
            full_name="Sarah Jenkins (Super Admin)",
            role="super_admin",
            is_active=True
        ),
        User(
            id=str(uuid.uuid4()),
            org_id=org_id,
            store_id=None,
            email="owner@abcretail.com",
            hashed_password=get_password_hash("Owner@1234"),
            full_name="David Vance (Org Owner)",
            role="org_owner",
            is_active=True
        ),
        User(
            id=str(uuid.uuid4()),
            org_id=org_id,
            store_id=store_id,
            email="manager@abcretail.com",
            hashed_password=get_password_hash("Manager@1234"),
            full_name="Elena Rostova (Store Manager)",
            role="store_manager",
            is_active=True
        ),
        User(
            id=str(uuid.uuid4()),
            org_id=org_id,
            store_id=store_id,
            email="staff@abcretail.com",
            hashed_password=get_password_hash("Staff@1234"),
            full_name="Marcus Chen (Lead Cashier)",
            role="staff",
            is_active=True
        )
    ]
    for u in users:
        db.add(u)

    # 4. Cameras
    cameras = [
        Camera(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="CAM-01 Entrance & Turnstiles",
            ip_url="192.168.1.101",
            rtsp_stream="rtsp://demo:stream@192.168.1.101/ch0",
            zone_assigned="Entrance",
            resolution="4K / 30fps",
            status="active",
            is_demo=True
        ),
        Camera(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="CAM-02 Dairy & Cold Section",
            ip_url="192.168.1.102",
            rtsp_stream="rtsp://demo:stream@192.168.1.102/ch0",
            zone_assigned="Dairy & Refrigerated",
            resolution="1080p / 30fps",
            status="active",
            is_demo=True
        ),
        Camera(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="CAM-03 Snacks & Beverages Aisle",
            ip_url="192.168.1.103",
            rtsp_stream="rtsp://demo:stream@192.168.1.103/ch0",
            zone_assigned="Snacks & Drinks",
            resolution="1080p / 30fps",
            status="active",
            is_demo=True
        ),
        Camera(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="CAM-04 Billing Counters 1-4 Overhead",
            ip_url="192.168.1.104",
            rtsp_stream="rtsp://demo:stream@192.168.1.104/ch0",
            zone_assigned="Billing Counters",
            resolution="4K / 30fps",
            status="active",
            is_demo=True
        ),
        Camera(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="CAM-05 Emergency Exit & Loading Dock",
            ip_url="192.168.1.105",
            rtsp_stream="rtsp://demo:stream@192.168.1.105/ch0",
            zone_assigned="Backroom & Exit",
            resolution="1080p / 30fps",
            status="active",
            is_demo=True
        )
    ]
    for c in cameras:
        db.add(c)

    # 5. Edge Devices
    edge_device = EdgeDevice(
        id=str(uuid.uuid4()),
        store_id=store_id,
        name="EDGE-BOX-01 (NVIDIA Jetson AGX Orin)",
        device_type="Edge AI Server",
        ip_address="192.168.1.50",
        status="online",
        cpu_usage=28.4,
        memory_usage=41.2,
        ai_model_version="retail-yolov8x-person-tracker-v2.4",
        last_sync=datetime.now(timezone.utc)
    )
    db.add(edge_device)

    # 6. Sensors
    sensors = [
        Sensor(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="Dairy Walk-in Chiller 1",
            sensor_type="temperature",
            location="Cold Storage Zone",
            current_value=3.4,
            unit="°C",
            min_threshold=1.0,
            max_threshold=4.5,
            status="normal"
        ),
        Sensor(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="Ice Cream Freezer 2",
            sensor_type="temperature",
            location="Frozen Aisle 4",
            current_value=-15.8,
            unit="°C",
            min_threshold=-22.0,
            max_threshold=-16.0,
            status="warning"
        ),
        Sensor(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name="Main HVAC Power Meter",
            sensor_type="energy",
            location="Electrical Room",
            current_value=46.5,
            unit="kW",
            min_threshold=15.0,
            max_threshold=65.0,
            status="normal"
        )
    ]
    for s in sensors:
        db.add(s)

    # 7. Categories & Products
    categories_data = [
        ("Dairy & Refrigerated", "Milk, yogurt, cheese, butter"),
        ("Bakery & Breakfast", "Fresh bread, pastries, cereals"),
        ("Snacks & Confectionery", "Chips, cookies, chocolates, nuts"),
        ("Beverages", "Juices, sparkling water, soda, iced tea"),
        ("Fresh Produce", "Organic fruits and vegetables")
    ]
    cat_objs = {}
    for name, desc in categories_data:
        c = Category(id=str(uuid.uuid4()), store_id=store_id, name=name, description=desc)
        db.add(c)
        cat_objs[name] = c

    products_data = [
        ("Fresh Whole Milk 1L", "Dairy & Refrigerated", "SKU-MLK-001", 1.20, 2.49, 25, 120, 1, 24, "Aisle 1 - Cold Case", 3),
        ("Artisanal Sourdough Bread", "Bakery & Breakfast", "SKU-BRD-101", 1.80, 4.29, 15, 60, 1, 38, "Aisle 2 - Bakery Shelf", 1),
        ("Creamery Salted Butter 250g", "Dairy & Refrigerated", "SKU-BTR-002", 2.10, 3.89, 20, 80, 2, 45, "Aisle 1 - Dairy Shelf", 14),
        ("Sea Salt Potato Chips 150g", "Snacks & Confectionery", "SKU-CHP-201", 0.90, 2.29, 30, 150, 3, 92, "Aisle 3 - Snacks", 60),
        ("Organic Sparkling Lemonade 1L", "Beverages", "SKU-BEV-301", 1.10, 2.99, 20, 100, 2, 64, "Aisle 3 - Drinks Display", 45),
        ("Organic Gala Apples 1kg", "Fresh Produce", "SKU-APL-401", 1.50, 3.49, 20, 90, 1, 52, "Produce Island 1", 7)
    ]
    prod_map = {}
    for name, cat_name, sku, cost, price, min_stock, max_stock, lead, stock_qty, loc, exp_days in products_data:
        p = Product(
            id=str(uuid.uuid4()),
            store_id=store_id,
            category_id=cat_objs[cat_name].id,
            sku=sku,
            barcode=f"079357{random.randint(100000, 999999)}",
            name=name,
            cost_price=cost,
            selling_price=price,
            min_stock_threshold=min_stock,
            max_stock_level=max_stock,
            lead_time_days=lead,
            location_zone=loc
        )
        db.add(p)
        prod_map[sku] = p
        
        expiry = datetime.now(timezone.utc) + timedelta(days=exp_days)
        inv = InventoryItem(
            id=str(uuid.uuid4()),
            product_id=p.id,
            store_id=store_id,
            batch_number=f"BATCH-2026-{random.randint(100, 999)}",
            current_stock=stock_qty,
            expiry_date=expiry,
            status="low_stock" if stock_qty <= min_stock else "optimal"
        )
        db.add(inv)

    # 8. Seed Realistic Sales & Transactions
    now = datetime.now(timezone.utc)
    for i in range(1, 191):
        sale_time = now - timedelta(minutes=random.randint(5, 720))
        sale_amount = round(random.uniform(12.50, 68.00), 2)
        sale_cost = round(sale_amount * 0.658, 2)
        s = Sale(
            id=str(uuid.uuid4()),
            store_id=store_id,
            receipt_number=f"REC-2026-{1000+i}",
            total_amount=sale_amount,
            total_cost=sale_cost,
            total_discount=round(random.uniform(0.0, 3.50), 2),
            payment_method=random.choice(["credit_card", "apple_pay", "cash"]),
            counter_number=random.choice([1, 2, 4]),
            cashier_name=random.choice(["Marcus Chen", "Sarah T.", "Self-Checkout"]),
            timestamp=sale_time
        )
        db.add(s)

    # 9. Seed Realistic Customer & Queue Events
    for i in range(412):
        event_time = now - timedelta(minutes=random.randint(1, 720))
        db.add(CustomerEvent(
            id=str(uuid.uuid4()),
            store_id=store_id,
            event_type="entry" if i < 380 else "exit",
            zone_name=random.choice(["Entrance", "Dairy", "Snacks", "Bakery", "Produce", "Checkout"]),
            dwell_duration_sec=random.randint(30, 900),
            timestamp=event_time,
            confidence=0.96
        ))

    # Queue status events
    for counter_num, length, wait in [(1, 2, 110), (2, 6, 288), (3, 0, 0), (4, 3, 95)]:
        db.add(QueueEvent(
            id=str(uuid.uuid4()),
            store_id=store_id,
            counter_number=counter_num,
            queue_length=length,
            avg_wait_time_sec=wait,
            status="critical" if length >= 6 else ("warning" if length >= 4 else "normal"),
            timestamp=now
        ))

    # 10. Suppliers
    supplier1 = Supplier(
        id=str(uuid.uuid4()),
        org_id=org_id,
        name="Metro Valley Dairy & Fresh Co.",
        contact_email="orders@metrovalleydairy.com",
        phone="+1 (555) 234-5678",
        reliability_score=96.4,
        avg_lead_time_days=1.2,
        quality_score=98.0
    )
    supplier2 = Supplier(
        id=str(uuid.uuid4()),
        org_id=org_id,
        name="Global Direct Wholesale Logistics",
        contact_email="fulfillment@globaldirect.com",
        phone="+1 (555) 876-5432",
        reliability_score=91.2,
        avg_lead_time_days=2.8,
        quality_score=94.5
    )
    db.add(supplier1)
    db.add(supplier2)

    # 11. Alerts, Recommendations, Action Items (The core Action Center loop!)
    alert1 = Alert(
        id=str(uuid.uuid4()),
        store_id=store_id,
        title="Billing Counter Congestion & Wait-Time Spike",
        category="queue",
        severity="high",
        description="Counter 2 line reached 6 customers with 4.8 min average latency.",
        status="active"
    )
    db.add(alert1)

    rec1 = Recommendation(
        id=str(uuid.uuid4()),
        store_id=store_id,
        alert_id=alert1.id,
        problem="Counter 2 checkout line exceeding 4-minute threshold",
        severity="high",
        category="queue",
        evidence="CV overhead feed detected 6 customers waiting at Counter 2. Growth rate is +2 customers every 4 minutes due to evening commute footfall.",
        predicted_impact="Reduces average wait time by ~48% and prevents ~$220 in walk-out / cart abandonment.",
        recommended_action="Open Counter 3 immediately. Reassign Marcus Chen to cashier station.",
        confidence_score=0.95,
        status="pending"
    )
    db.add(rec1)

    act1 = ActionItem(
        id=str(uuid.uuid4()),
        store_id=store_id,
        recommendation_id=rec1.id,
        title="Open Billing Counter 3 & Deploy Cashier",
        description="Address evening rush queue spike detected by overhead cameras.",
        severity="high",
        status="open",
        assigned_to="Marcus Chen",
        deadline="Immediate (within 5 mins)"
    )
    db.add(act1)

    alert2 = Alert(
        id=str(uuid.uuid4()),
        store_id=store_id,
        title="Predicted Stockout: Fresh Whole Milk 1L",
        category="inventory",
        severity="critical",
        description="Stock velocity exceeds remaining shelf count. Stockout anticipated in 3.2 hours.",
        status="active"
    )
    db.add(alert2)

    rec2 = Recommendation(
        id=str(uuid.uuid4()),
        store_id=store_id,
        alert_id=alert2.id,
        problem="Fresh Whole Milk 1L risk of 0 inventory before 7:00 PM peak",
        severity="critical",
        category="inventory",
        evidence="Current stock: 24 units. Evening velocity: 14 units/hr. Stock depletion model projects zero stock at 18:42.",
        predicted_impact="Protects $199.20 in direct revenue and avoids dairy cart abandonment cascade.",
        recommended_action="Create emergency purchase order for 80 units from Metro Valley Dairy with same-day 2hr delivery.",
        confidence_score=0.96,
        status="pending"
    )
    db.add(rec2)

    act2 = ActionItem(
        id=str(uuid.uuid4()),
        store_id=store_id,
        recommendation_id=rec2.id,
        title="Approve Expedited Reorder for 80 Units Milk 1L",
        description="Prevent evening stockout on high-velocity staple item.",
        severity="critical",
        status="open",
        assigned_to="Elena Rostova",
        deadline="Today, 4:00 PM"
    )
    db.add(act2)

    alert3 = Alert(
        id=str(uuid.uuid4()),
        store_id=store_id,
        title="Produce Island Congestion Bottleneck",
        category="operations",
        severity="medium",
        description="Shopper bottleneck around organic fruit scale.",
        status="resolved"
    )
    db.add(alert3)

    rec3 = Recommendation(
        id=str(uuid.uuid4()),
        store_id=store_id,
        alert_id=alert3.id,
        problem="Single weighing scale creating aisle block at Fresh Produce",
        severity="medium",
        category="operations",
        evidence="Dwell times exceeded 6.5 minutes per shopper at scale location.",
        predicted_impact="Improves customer throughput in produce section by ~35%.",
        recommended_action="Reposition second digital scale to island B.",
        confidence_score=0.91,
        status="applied"
    )
    db.add(rec3)

    act3 = ActionItem(
        id=str(uuid.uuid4()),
        store_id=store_id,
        recommendation_id=rec3.id,
        title="Relocate Secondary Produce Weighing Station",
        description="Split customer scale traffic to eliminate aisle blockage.",
        severity="medium",
        status="completed",
        assigned_to="Floor Team",
        deadline="Completed",
        completed_at=datetime.now(timezone.utc) - timedelta(hours=3),
        resolved_by="Elena Rostova"
    )
    db.add(act3)

    outcome3 = ActionOutcome(
        id=str(uuid.uuid4()),
        action_item_id=act3.id,
        did_solve_problem=True,
        user_rating=5,
        baseline_metric_name="Produce Dwell Time",
        baseline_value=6.5,
        post_action_value=3.2,
        estimated_roi_impact="50.7% dwell congestion reduction; ₹2,450 protected revenue",
        feedback_notes="Customer movement is now fluid and produce complaints dropped to zero."
    )
    db.add(outcome3)

    # Historical Action 4: Queue Mitigation
    rec4 = Recommendation(
        id=str(uuid.uuid4()),
        store_id=store_id,
        problem="Morning peak queue bottleneck at Counter 1",
        severity="high",
        evidence="CV cameras detected 7 customers queued with 5.4m latency.",
        predicted_impact="₹3,850 Estimated Revenue at Risk",
        recommended_action="Open Express Register 2",
        category="operations",
        confidence_score=0.95,
        status="resolved",
        created_at=datetime.now(timezone.utc) - timedelta(hours=6)
    )
    db.add(rec4)

    act4 = ActionItem(
        id=str(uuid.uuid4()),
        store_id=store_id,
        recommendation_id=rec4.id,
        title="Open Express Checkout Register 2",
        description="Deploy backup cashier during morning rush.",
        severity="high",
        status="completed",
        assigned_to="Marcus Chen",
        deadline="Completed",
        completed_at=datetime.now(timezone.utc) - timedelta(hours=5),
        resolved_by="Marcus Chen"
    )
    db.add(act4)

    outcome4 = ActionOutcome(
        id=str(uuid.uuid4()),
        action_item_id=act4.id,
        did_solve_problem=True,
        user_rating=5,
        baseline_metric_name="Queue Wait Time (minutes)",
        baseline_value=5.4,
        post_action_value=1.5,
        estimated_roi_impact="72.2% wait reduction; ₹3,850 protected revenue",
        feedback_notes="Queue cleared in under 4 minutes. Shopper flow restored."
    )
    db.add(outcome4)

    # Historical Action 5: Expiry Markdown
    rec5 = Recommendation(
        id=str(uuid.uuid4()),
        store_id=store_id,
        problem="28 units Artisan Sourdough reaching 24h expiration",
        severity="high",
        evidence="ERP expiry tracker logged imminent write-down risk.",
        predicted_impact="₹6,150 Inventory Value at Expiry Risk",
        recommended_action="Apply 30% Quick-Sale sticker discount",
        category="inventory",
        confidence_score=0.98,
        status="resolved",
        created_at=datetime.now(timezone.utc) - timedelta(days=1)
    )
    db.add(rec5)

    act5 = ActionItem(
        id=str(uuid.uuid4()),
        store_id=store_id,
        recommendation_id=rec5.id,
        title="Apply 30% Quick-Sale Markdown on Bakery",
        description="Clear batch before expiration to prevent 100% write-off.",
        severity="high",
        status="completed",
        assigned_to="Elena Rostova",
        deadline="Completed",
        completed_at=datetime.now(timezone.utc) - timedelta(hours=18),
        resolved_by="Elena Rostova"
    )
    db.add(act5)

    outcome5 = ActionOutcome(
        id=str(uuid.uuid4()),
        action_item_id=act5.id,
        did_solve_problem=True,
        user_rating=5,
        baseline_metric_name="Unsold Expiring Units",
        baseline_value=28.0,
        post_action_value=2.0,
        estimated_roi_impact="92.8% batch clearance; ₹6,150 write-off prevented",
        feedback_notes="Sold 26 of 28 units by 7 PM. Recovered full wholesale cost basis."
    )
    db.add(outcome5)

    # 12. Store Zones
    zones = [
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Entrance & Turnstiles", zone_type="entrance", x=50, y=420, width=120, height=80, color="#10b981"),
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Dairy & Cold Storage", zone_type="cold_storage", x=50, y=50, width=320, height=140, color="#3b82f6"),
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Bakery & Fresh Bread", zone_type="department", x=420, y=50, width=280, height=140, color="#f59e0b"),
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Snacks & Beverages", zone_type="aisle", x=50, y=220, width=380, height=160, color="#8b5cf6"),
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Produce Central Island", zone_type="department", x=460, y=220, width=240, height=160, color="#ec4899"),
        StoreZone(id=str(uuid.uuid4()), store_id=store_id, name="Checkout Counters 1-4", zone_type="billing", x=480, y=420, width=260, height=80, color="#ef4444")
    ]
    for z in zones:
        db.add(z)

    # 13. Integrations Hub
    integrations = [
        Integration(
            id=str(uuid.uuid4()),
            store_id=store_id,
            integration_type="pos",
            provider_name="Square / Clover POS Realtime Bridge",
            config_json={"sync_interval_sec": 30, "api_version": "v2", "status": "active"},
            status="connected"
        ),
        Integration(
            id=str(uuid.uuid4()),
            store_id=store_id,
            integration_type="cctv",
            provider_name="Hikvision / RTSP Onvif Stream Ingest",
            config_json={"channels": 5, "codec": "H.264", "fps": 30},
            status="connected"
        ),
        Integration(
            id=str(uuid.uuid4()),
            store_id=store_id,
            integration_type="iot",
            provider_name="MQTT / Modbus Industrial Sensor Gateway",
            config_json={"broker": "mqtt://gateway.local:1883", "topics": ["sensors/temperature", "sensors/energy"]},
            status="connected"
        ),
        Integration(
            id=str(uuid.uuid4()),
            store_id=store_id,
            integration_type="erp",
            provider_name="SAP / Oracle NetSuite Connector",
            config_json={"endpoint": "https://erp.mock-connector.retailai.io", "mode": "sandbox"},
            status="connected"
        )
    ]
    for integ in integrations:
        db.add(integ)

    # 14. POS Connection & Demo Import Batch
    pos_conn = POSConnection(
        id=str(uuid.uuid4()),
        store_id=store_id,
        provider_type="generic_rest",
        connection_name="ABC Supermarket Main POS Terminal",
        status="connected",
        base_url="http://localhost:8000/api/v1/pos",
        auth_type="bearer_token",
        auth_header_name="Authorization",
        encrypted_secret="pos_live_demo_token_abc992",
        config_json={"terminal_lanes": 4, "auto_sync_sec": 60},
        is_active=True,
        is_demo=True,
        last_sync_at=datetime.now(timezone.utc) - timedelta(minutes=10)
    )
    db.add(pos_conn)

    pos_import = POSDataImport(
        id=str(uuid.uuid4()),
        store_id=store_id,
        import_type="demo_seed",
        filename="abc_supermarket_initial_baseline.csv",
        status="completed",
        dry_run=False,
        records_received=len(sales) if 'sales' in locals() else 50,
        records_valid=len(sales) if 'sales' in locals() else 50,
        records_rejected=0,
        duplicates_count=0,
        unknown_products_count=0,
        total_sales_amount=round(sum(s.total_amount for s in sales), 2) if 'sales' in locals() else 1850.0,
        total_units_count=120,
        date_range_start=datetime.now(timezone.utc) - timedelta(days=7),
        date_range_end=datetime.now(timezone.utc),
        summary_json={"source": "seed_simulator", "note": "Initial verified ABC Supermarket transaction baseline"},
        is_demo=True,
        completed_at=datetime.now(timezone.utc)
    )
    db.add(pos_import)

    await db.commit()
    print("Database successfully seeded with comprehensive multi-tenant data and POS connections.")
