import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Organization(Base):
    __tablename__ = 'organizations'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, index=True, nullable=False)
    plan = Column(String(50), default='Professional')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    settings = Column(JSON, default=dict)

    stores = relationship('Store', back_populates='organization', cascade='all, delete-orphan')
    users = relationship('User', back_populates='organization', cascade='all, delete-orphan')
    suppliers = relationship('Supplier', back_populates='organization')

class Store(Base):
    __tablename__ = 'stores'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey('organizations.id'), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    address = Column(String(255), default='123 Market St, Downtown')
    store_type = Column(String(100), default='Supermarket')
    size_sqft = Column(Integer, default=12500)
    opening_time = Column(String(10), default='08:00')
    closing_time = Column(String(10), default='22:00')
    counter_count = Column(Integer, default=4)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization = relationship('Organization', back_populates='stores')
    users = relationship('User', back_populates='store')
    cameras = relationship('Camera', back_populates='store', cascade='all, delete-orphan')
    edge_devices = relationship('EdgeDevice', back_populates='store', cascade='all, delete-orphan')
    sensors = relationship('Sensor', back_populates='store', cascade='all, delete-orphan')
    categories = relationship('Category', back_populates='store', cascade='all, delete-orphan')
    products = relationship('Product', back_populates='store', cascade='all, delete-orphan')
    sales = relationship('Sale', back_populates='store', cascade='all, delete-orphan')
    alerts = relationship('Alert', back_populates='store', cascade='all, delete-orphan')
    recommendations = relationship('Recommendation', back_populates='store', cascade='all, delete-orphan')
    action_items = relationship('ActionItem', back_populates='store', cascade='all, delete-orphan')
    zones = relationship('StoreZone', back_populates='store', cascade='all, delete-orphan')
    layout_elements = relationship('StoreLayoutElement', back_populates='store', cascade='all, delete-orphan')
    reports = relationship('Report', back_populates='store', cascade='all, delete-orphan')
    integrations = relationship('Integration', back_populates='store', cascade='all, delete-orphan')
    pos_connections = relationship('POSConnection', back_populates='store', cascade='all, delete-orphan')
    pos_transactions = relationship('POSTransaction', back_populates='store', cascade='all, delete-orphan')

class User(Base):
    __tablename__ = 'users'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey('organizations.id'), index=True, nullable=False)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default='store_manager')
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization = relationship('Organization', back_populates='users')
    store = relationship('Store', back_populates='users')

class Camera(Base):
    __tablename__ = 'cameras'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    ip_url = Column(String(255), default='192.168.1.101')
    rtsp_stream = Column(String(255), default='rtsp://admin:pass@192.168.1.101/live')
    zone_assigned = Column(String(100), default='Entrance')
    resolution = Column(String(50), default='1080p')
    fps = Column(Integer, default=30)
    status = Column(String(50), default='active')
    last_ping = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_demo = Column(Boolean, default=True)

    store = relationship('Store', back_populates='cameras')

class EdgeDevice(Base):
    __tablename__ = 'edge_devices'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    device_type = Column(String(100), default='NVIDIA Jetson Orin Nano')
    ip_address = Column(String(100), default='192.168.1.50')
    status = Column(String(50), default='online')
    cpu_usage = Column(Float, default=32.5)
    memory_usage = Column(Float, default=45.2)
    ai_model_version = Column(String(100), default='retail-yolov8-v2.4')
    last_sync = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='edge_devices')

class Sensor(Base):
    __tablename__ = 'sensors'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    sensor_type = Column(String(50), default='temperature')
    location = Column(String(100), default='Dairy Chiller 1')
    current_value = Column(Float, default=3.2)
    unit = Column(String(20), default='°C')
    min_threshold = Column(Float, default=1.0)
    max_threshold = Column(Float, default=5.0)
    status = Column(String(50), default='normal')
    last_reading_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='sensors')

class Category(Base):
    __tablename__ = 'categories'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(255), default='')

    store = relationship('Store', back_populates='categories')
    products = relationship('Product', back_populates='category')

class Product(Base):
    __tablename__ = 'products'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    category_id = Column(String(36), ForeignKey('categories.id'), index=True, nullable=False)
    sku = Column(String(100), index=True, nullable=False)
    barcode = Column(String(100), default='')
    name = Column(String(255), nullable=False)
    cost_price = Column(Float, default=1.50)
    selling_price = Column(Float, default=2.99)
    min_stock_threshold = Column(Integer, default=20)
    max_stock_level = Column(Integer, default=150)
    lead_time_days = Column(Integer, default=2)
    location_zone = Column(String(100), default='Aisle 1 - Dairy')

    store = relationship('Store', back_populates='products')
    category = relationship('Category', back_populates='products')
    inventory_items = relationship('InventoryItem', back_populates='product', cascade='all, delete-orphan')

class InventoryItem(Base):
    __tablename__ = 'inventory_items'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    product_id = Column(String(36), ForeignKey('products.id'), index=True, nullable=False)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    batch_number = Column(String(100), default='BATCH-001')
    current_stock = Column(Integer, default=50)
    expiry_date = Column(DateTime, index=True, nullable=True)
    status = Column(String(50), default='optimal')
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    product = relationship('Product', back_populates='inventory_items')

class Supplier(Base):
    __tablename__ = 'suppliers'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey('organizations.id'), index=True, nullable=False)
    name = Column(String(255), nullable=False)
    contact_email = Column(String(255), default='')
    phone = Column(String(100), default='')
    reliability_score = Column(Float, default=94.5)
    avg_lead_time_days = Column(Float, default=2.1)
    quality_score = Column(Float, default=96.0)

    organization = relationship('Organization', back_populates='suppliers')

class PurchaseOrder(Base):
    __tablename__ = 'purchase_orders'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    supplier_id = Column(String(36), ForeignKey('suppliers.id'), index=True, nullable=False)
    order_number = Column(String(100), nullable=False)
    status = Column(String(50), default='pending')
    total_amount = Column(Float, default=0.0)
    order_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expected_delivery_date = Column(DateTime, nullable=True)
    actual_delivery_date = Column(DateTime, nullable=True)
    notes = Column(Text, default='')

class Sale(Base):
    __tablename__ = 'sales'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    receipt_number = Column(String(100), nullable=False)
    total_amount = Column(Float, nullable=False)
    total_cost = Column(Float, default=0.0)
    total_discount = Column(Float, default=0.0)
    payment_method = Column(String(50), default='credit_card')
    counter_number = Column(Integer, default=1)
    cashier_name = Column(String(100), default='Staff A')
    timestamp = Column(DateTime, index=True, default=lambda: datetime.now(timezone.utc))
    external_transaction_id = Column(String(100), index=True, nullable=True)
    is_demo = Column(Boolean, default=True)

    store = relationship('Store', back_populates='sales')
    items = relationship('SaleItem', back_populates='sale', cascade='all, delete-orphan')
    pos_transaction = relationship('POSTransaction', back_populates='sale', uselist=False)

class SaleItem(Base):
    __tablename__ = 'sale_items'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    sale_id = Column(String(36), ForeignKey('sales.id'), index=True, nullable=False)
    product_id = Column(String(36), ForeignKey('products.id'), index=True, nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, nullable=False)
    cost_price = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)

    sale = relationship('Sale', back_populates='items')

class CustomerEvent(Base):
    __tablename__ = 'customer_events'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    event_type = Column(String(50), default='entry')
    zone_name = Column(String(100), default='Entrance')
    dwell_duration_sec = Column(Integer, default=0)
    timestamp = Column(DateTime, index=True, default=lambda: datetime.now(timezone.utc))
    confidence = Column(Float, default=0.95)

class QueueEvent(Base):
    __tablename__ = 'queue_events'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    counter_number = Column(Integer, default=1)
    queue_length = Column(Integer, default=2)
    avg_wait_time_sec = Column(Integer, default=120)
    status = Column(String(50), default='normal')
    timestamp = Column(DateTime, index=True, default=lambda: datetime.now(timezone.utc))

class Alert(Base):
    __tablename__ = 'alerts'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(50), default='operations')
    severity = Column(String(50), default='medium')
    description = Column(Text, nullable=False)
    status = Column(String(50), index=True, default='active')
    source_id = Column(String(100), default='')
    created_at = Column(DateTime, index=True, default=lambda: datetime.now(timezone.utc))
    resolved_at = Column(DateTime, nullable=True)

    store = relationship('Store', back_populates='alerts')
    recommendation = relationship('Recommendation', back_populates='alert', uselist=False)

class Recommendation(Base):
    __tablename__ = 'recommendations'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    alert_id = Column(String(36), ForeignKey('alerts.id'), nullable=True)
    problem = Column(String(255), nullable=False)
    severity = Column(String(50), default='high')
    evidence = Column(Text, nullable=False)
    predicted_impact = Column(String(255), nullable=False)
    recommended_action = Column(Text, nullable=False)
    category = Column(String(50), default='operations')
    confidence_score = Column(Float, default=0.92)
    status = Column(String(50), index=True, default='pending')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='recommendations')
    alert = relationship('Alert', back_populates='recommendation')
    action_item = relationship('ActionItem', back_populates='recommendation', uselist=False)

class ActionItem(Base):
    __tablename__ = 'action_items'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    recommendation_id = Column(String(36), ForeignKey('recommendations.id'), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default='')
    severity = Column(String(50), default='high')
    status = Column(String(50), index=True, default='open')
    assigned_to = Column(String(100), default='Shift Manager')
    deadline = Column(String(100), default='15 minutes')
    completed_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)

    store = relationship('Store', back_populates='action_items')
    recommendation = relationship('Recommendation', back_populates='action_item')
    outcome = relationship('ActionOutcome', back_populates='action_item', uselist=False, cascade='all, delete-orphan')

class ActionOutcome(Base):
    __tablename__ = 'action_outcomes'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    action_item_id = Column(String(36), ForeignKey('action_items.id'), index=True, nullable=False)
    did_solve_problem = Column(Boolean, nullable=False)
    user_rating = Column(Integer, default=5)
    baseline_metric_name = Column(String(100), default='Queue Wait Time')
    baseline_value = Column(Float, default=9.0)
    post_action_value = Column(Float, default=4.5)
    estimated_roi_impact = Column(String(255), default='44% wait time reduction; $180 protected revenue')
    feedback_notes = Column(Text, default='')
    recorded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    action_item = relationship('ActionItem', back_populates='outcome')

class StoreZone(Base):
    __tablename__ = 'store_zones'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    zone_type = Column(String(50), default='aisle')
    x = Column(Float, default=0.0)
    y = Column(Float, default=0.0)
    width = Column(Float, default=100.0)
    height = Column(Float, default=100.0)
    color = Column(String(50), default='#3b82f6')

    store = relationship('Store', back_populates='zones')

class StoreLayoutElement(Base):
    __tablename__ = 'store_layout_elements'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    element_type = Column(String(50), default='shelf')
    label = Column(String(100), nullable=False)
    x = Column(Float, default=0.0)
    y = Column(Float, default=0.0)
    width = Column(Float, default=50.0)
    height = Column(Float, default=50.0)
    rotation = Column(Float, default=0.0)
    metadata_json = Column(JSON, default=dict)

    store = relationship('Store', back_populates='layout_elements')

class Report(Base):
    __tablename__ = 'reports'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    report_type = Column(String(50), default='daily')
    title = Column(String(255), nullable=False)
    summary = Column(Text, default='')
    data_json = Column(JSON, default=dict)
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='reports')

class Integration(Base):
    __tablename__ = 'integrations'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    integration_type = Column(String(50), default='pos')
    provider_name = Column(String(100), default='Square POS / Generic POS API')
    config_json = Column(JSON, default=dict)
    status = Column(String(50), default='connected')
    last_sync_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='integrations')

class Conversation(Base):
    __tablename__ = 'conversations'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey('organizations.id'), index=True, nullable=False)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    user_id = Column(String(36), ForeignKey('users.id'), index=True, nullable=False)
    title = Column(String(255), default='New Store Analysis')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    messages = relationship('ConversationMessage', back_populates='conversation', cascade='all, delete-orphan')

class ConversationMessage(Base):
    __tablename__ = 'conversation_messages'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey('conversations.id'), index=True, nullable=False)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    evidence_json = Column(JSON, default=list)
    recommendations_json = Column(JSON, default=list)
    tools_used = Column(JSON, default=list)
    provider_used = Column(String(100), default='gemini-1.5-flash')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    conversation = relationship('Conversation', back_populates='messages')


class POSConnection(Base):
    __tablename__ = 'pos_connections'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    provider_type = Column(String(50), default='generic_rest')  # 'generic_rest', 'csv_import', 'square', 'toast'
    connection_name = Column(String(100), default='Primary Store POS')
    status = Column(String(50), default='connected')  # 'connected', 'disconnected', 'error', 'syncing'
    base_url = Column(String(255), default='')
    auth_type = Column(String(50), default='bearer_token')  # 'bearer_token', 'api_key', 'basic'
    auth_header_name = Column(String(100), default='Authorization')
    encrypted_secret = Column(String(255), default='')  # Masked/tokenized, never exposed raw
    config_json = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    is_demo = Column(Boolean, default=True)
    last_sync_at = Column(DateTime, nullable=True)
    last_error = Column(Text, default='')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    store = relationship('Store', back_populates='pos_connections')
    transactions = relationship('POSTransaction', back_populates='connection', cascade='all, delete-orphan')


class POSTransaction(Base):
    __tablename__ = 'pos_transactions'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    pos_connection_id = Column(String(36), ForeignKey('pos_connections.id'), index=True, nullable=True)
    sale_id = Column(String(36), ForeignKey('sales.id'), index=True, nullable=True)
    external_transaction_id = Column(String(100), index=True, nullable=False)
    receipt_number = Column(String(100), nullable=False)
    transaction_time = Column(DateTime, index=True, nullable=False)
    cashier_id = Column(String(100), default='')
    cashier_name = Column(String(100), default='Staff A')
    counter_number = Column(Integer, default=1)
    payment_method = Column(String(50), default='credit_card')
    gross_amount = Column(Float, default=0.0)
    discount_amount = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    net_amount = Column(Float, default=0.0)
    cost_amount = Column(Float, default=0.0)
    status = Column(String(50), default='completed')  # 'completed', 'refunded', 'voided'
    source = Column(String(50), default='csv_import')  # 'csv_import', 'generic_rest', 'demo_seed'
    is_demo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('idx_pos_tx_store_ext_id', 'store_id', 'external_transaction_id', unique=True),
    )

    store = relationship('Store', back_populates='pos_transactions')
    connection = relationship('POSConnection', back_populates='transactions')
    sale = relationship('Sale', back_populates='pos_transaction')
    items = relationship('POSTransactionItem', back_populates='transaction', cascade='all, delete-orphan')


class POSTransactionItem(Base):
    __tablename__ = 'pos_transaction_items'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    pos_transaction_id = Column(String(36), ForeignKey('pos_transactions.id'), index=True, nullable=False)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    product_id = Column(String(36), ForeignKey('products.id'), index=True, nullable=True)
    sku_raw = Column(String(100), index=True, nullable=False)
    product_name_raw = Column(String(255), nullable=False)
    category_raw = Column(String(100), default='')
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0.0)
    cost_price = Column(Float, default=0.0)
    discount_amount = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    total_price = Column(Float, default=0.0)
    is_mapped = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    transaction = relationship('POSTransaction', back_populates='items')
    product = relationship('Product')


class POSProductMapping(Base):
    __tablename__ = 'pos_product_mappings'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    external_sku = Column(String(100), index=True, nullable=False)
    external_name = Column(String(255), default='')
    product_id = Column(String(36), ForeignKey('products.id'), index=True, nullable=False)
    auto_created = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('idx_pos_mapping_store_sku', 'store_id', 'external_sku', unique=True),
    )


class POSDataImport(Base):
    __tablename__ = 'pos_data_imports'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    import_type = Column(String(50), default='csv')  # 'csv', 'generic_rest', 'demo_seed'
    filename = Column(String(255), default='')
    status = Column(String(50), default='completed')  # 'validating', 'completed', 'failed', 'partial'
    dry_run = Column(Boolean, default=False)
    records_received = Column(Integer, default=0)
    records_valid = Column(Integer, default=0)
    records_rejected = Column(Integer, default=0)
    duplicates_count = Column(Integer, default=0)
    unknown_products_count = Column(Integer, default=0)
    total_sales_amount = Column(Float, default=0.0)
    total_units_count = Column(Integer, default=0)
    date_range_start = Column(DateTime, nullable=True)
    date_range_end = Column(DateTime, nullable=True)
    summary_json = Column(JSON, default=dict)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    issues = relationship('POSDataQualityIssue', back_populates='import_batch', cascade='all, delete-orphan')


class POSDataQualityIssue(Base):
    __tablename__ = 'pos_data_quality_issues'
    id = Column(String(36), primary_key=True, default=generate_uuid)
    import_id = Column(String(36), ForeignKey('pos_data_imports.id'), index=True, nullable=True)
    store_id = Column(String(36), ForeignKey('stores.id'), index=True, nullable=False)
    row_number = Column(Integer, nullable=True)
    transaction_id_raw = Column(String(100), default='')
    sku_raw = Column(String(100), default='')
    issue_type = Column(String(100), nullable=False)  # 'unknown_sku', 'duplicate_transaction', 'invalid_numeric', 'invalid_timestamp', 'missing_required_field'
    severity = Column(String(50), default='warning')  # 'critical', 'warning', 'info'
    description = Column(Text, nullable=False)
    raw_data_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    import_batch = relationship('POSDataImport', back_populates='issues')



