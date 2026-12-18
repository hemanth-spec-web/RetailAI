# RETAIL AI — FULL TECHNICAL IMPLEMENTATION & REALITY AUDIT REPORT

**Date of Audit:** September 13, 2026  
**Audited System:** Retail AI (FastAPI Backend + SQLite/PostgreSQL Async ORM + React/TypeScript Frontend)  
**Audit Scope:** Full codebase verification, execution path tracing, security evaluation, model/hardware abstraction reality check, and production readiness assessment.

---

## 1. Executive Summary

This technical audit provides an unvarnished, line-by-line engineering evaluation of the **Retail AI** physical retail SaaS platform. 

### Key Findings Summary:
1. **The Application Architecture & UI Workflow**: **GENUINE & FULLY FUNCTIONAL**. The React 18/TypeScript frontend and FastAPI backend communicate seamlessly across 20+ specialized modules (Dashboard KPIs, Action Center with closed-loop ROI logging, 2D Canvas Digital Twin, Inventory Velocity Radar, Sales Analytics, and Multi-Store Benchmarks).
2. **Database & ORM**: **PRODUCTION-STRUCTURED**. SQLAlchemy 2.0 async ORM features 20+ normalized relational tables, foreign keys, cascade rules, and compound query indexes. Dynamic SQL aggregations calculate sales, footfall, inventory stockout risk, and alert metrics.
3. **Computer Vision & Hardware Integration**: **SIMULATED (Edge Abstraction Layer)**. There is **no active YOLO/PyTorch inference model**, no RTSP video stream decoding, and no physical MQTT sensor broker. Detections, bounding boxes, heatmaps, and temperatures are generated using high-fidelity Python mathematical and stochastic simulation models.
4. **AI Business Assistant**: **DETERMINISTIC KEYWORD & RULE MATCHING**. The assistant is not powered by a live LLM (e.g. Gemini or GPT-4) and does not execute text-to-SQL. It uses deterministic keyword matching over predefined store context dictionaries.
5. **Multi-Tenant Security**: **PARTIAL / NOT ENFORCED ON ENDPOINTS**. While the database schema supports `org_id` and `store_id`, and JWT tokens contain tenant claims, standard business endpoints (`/dashboard/kpis`, `/action-center/items`, `/sales/summary`, `/inventory/items`) lack `Depends(get_current_user)` authentication gates and allow unrestricted access.

---

## 2. Environment & Configuration Audit

| Configuration Aspect | Status | Reality & Findings |
| :--- | :---: | :--- |
| **Required Environment Variables** | `SECRET_KEY`, `DATABASE_URL` | Defined in `backend/app/core/config.py` with fallback defaults (`sqlite+aiosqlite:///./data/retail_ai.db`). |
| **Optional Variables** | `DEMO_MODE`, `DEMO_STORE_NAME`, `CV_FRAME_RATE`, `SIMULATED_VIDEO_STREAM`, `BACKEND_CORS_ORIGINS` | Configured in `Settings` class using `pydantic-settings`. |
| **API Keys Actually Used** | **None** | No external APIs (e.g., Stripe, SendGrid, Twilio, OpenAI, Google Gemini) are invoked in the active runtime code. |
| **API Keys Planned / Unused** | `GEMINI_API_KEY`, `SQUARE_API_KEY`, `TOAST_API_KEY` | Mentioned in schema definitions and documentation, but no API client libraries are initialized. |
| **Hard-Coded Secrets** | **Present (Default Fallback)** | `config.py:11` contains fallback `SECRET_KEY = 'retail-ai-super-secret-key-change-in-production'`. |
| **`.env` in `.gitignore`** | **Protected** | `d:/Projects/apps/web/retail/.gitignore` explicitly ignores `.env`, `*.db`, and `data/*.db`. |
| **Hard-Coded Demo Credentials** | **Present in Seeder** | `simulator.py` seeds default test accounts: `admin@retailai.io`, `owner@abcretail.com`, `manager@abcretail.com`, and `staff@abcretail.com`. |
| **Dev vs Prod Config Separation** | **Missing** | Single configuration class; no environment-specific profiles (`.env.production`, `.env.staging`). |
| **CORS Safety** | **Insecure for Production** | `config.py:25` includes `'*'` in `BACKEND_CORS_ORIGINS`. |
| **`DEMO_MODE` Flag Effect** | **Static/Cosmetic** | Exposed via `GET /` and `Organization.settings`, but toggling it does not switch backend drivers to live hardware. |
| **`SIMULATED_VIDEO_STREAM` Flag** | **Informational** | Passed in CV response metadata (`is_simulated_stream: True`); does not switch to an OpenCV capture pipeline. |

---

## 3. Backend Reality Audit: Module-by-Module Classification

Every backend module and capability has been classified into one of the required categories:

| Feature / Module | Reality Classification | File & Function Evidence | Actual Implementation Reality |
| :--- | :---: | :--- | :--- |
| **Authentication** | **REAL** | `backend/app/api/v1/auth.py`<br>`login()`, `login_for_access_token()` | Authenticates users against hashed passwords in the database using Passlib/Bcrypt. |
| **JWT Generation & Verification** | **REAL** | `backend/app/core/security.py`<br>`create_access_token()`, `decode_access_token()` | Generates valid HS256 JWT tokens containing `sub`, `role`, `org_id`, and `store_id` claims with expiration. |
| **RBAC (Role-Based Access Control)** | **PARTIAL** | `backend/app/api/v1/auth.py`<br>`get_current_user()` | Role strings exist on `User` model (`super_admin`, `org_owner`, `store_manager`, `staff`), but route dependencies do not check role permissions on business endpoints. |
| **Multi-Tenancy** | **PARTIAL** | `backend/app/models/models.py`<br>`backend/app/api/v1/dashboard.py` | Schema includes `org_id` and `store_id` foreign keys, but queries accept unvalidated `store_id` query parameters without validating tenant authorization. |
| **Database ORM** | **REAL** | `backend/app/core/database.py`<br>`backend/app/models/models.py` | Async SQLAlchemy 2.0 with connection pooling, declarative models, foreign keys, and indexes. |
| **Action Center (Closed Loop)** | **REAL** | `backend/app/api/v1/action_center.py`<br>`list_action_items()`, `update_action_item()`, `record_action_outcome()` | Performs real async database reads and writes on `ActionItem` and `ActionOutcome` tables. |
| **Dashboard KPIs** | **REAL** | `backend/app/api/v1/dashboard.py`<br>`get_dashboard_kpis()` | Executes dynamic SQL aggregations (`func.sum(Sale.total_amount)`, `func.count(CustomerEvent.id)`, `func.count(Alert.id)`). |
| **Sales Analytics** | **PARTIAL** | `backend/app/api/v1/sales.py`<br>`get_sales_summary()`, `get_category_performance()` | Summary executes real SQL calculations; category performance and margin quadrants use hybrid database queries with hardcoded base dictionaries. |
| **Inventory & Expiry Alerts** | **REAL** | `backend/app/api/v1/inventory.py`<br>`get_inventory_items()`, `get_expiry_alerts()` | Performs real SQL joins on `Product`, `InventoryItem`, and `Category` with real timestamp filtering (`expiry_date <= now + 7 days`). |
| **WebSockets Telemetry** | **REAL / SIMULATED FEED** | `backend/app/api/v1/websocket.py`<br>`websocket_telemetry_endpoint()` | Real WebSocket connection broadcasting periodic JSON pulses, but payload values are generated from simulation functions. |
| **Background Jobs** | **PLACEHOLDER** | `backend/app/main.py`<br>`lifespan()` | Database seed runs on startup; no background worker queue (Celery/Redis/ARQ) for async scheduling. |
| **Error Handling & Validation** | **REAL** | `backend/app/schemas/schemas.py` | Pydantic v2 schemas strictly validate incoming and outgoing JSON payloads. |
| **AI Business Assistant** | **SIMULATED** | `backend/app/services/ai/assistant.py`<br>`answer_query()` | Deterministic keyword matching (`if/elif` branches) returning pre-authored response templates. |
| **Computer Vision Engine** | **SIMULATED** | `backend/app/services/ai/cv_engine.py`<br>`detect_persons()`, `generate_heatmap_grid()` | Synthetic bounding box generation and static 2D grid matrix generation. No PyTorch/OpenCV pipeline. |
| **Demand Forecasting** | **SIMULATED** | `backend/app/services/ai/forecasting.py`<br>`forecast_product_demand()` | Mathematical formula calculating average from a fixed array, applying a weekend multiplier (1.35x), and adding random jitter. |
| **Recommendations Engine** | **DETERMINISTIC RULES** | `backend/app/services/ai/recommendations.py`<br>`evaluate_store_rules()` | Evaluates threshold conditions (e.g. `queue >= 4`, `stockout < 4h`, `temp > 5.0 C`) to construct recommendation dictionaries. |
| **ROI Impact Engine** | **SIMULATED FORMULA** | `backend/app/services/roi/roi_engine.py`<br>`calculate_aggregate_roi()` | Applies fixed dollar constants ($220/queue resolution, $180/stockout, $650/equipment) to estimate protected revenue. |
| **IoT Sensor Monitoring** | **SIMULATED** | `backend/app/services/iot/sensor_service.py`<br>`get_realtime_readings()` | Generates random walk float values around preset baselines (e.g. 3.4 C +- 0.4 C). |
| **Executive Reporting** | **MOCKED** | `backend/app/services/reporting/report_generator.py` | Returns string-interpolated executive summary reports based on static template metrics. |
| **POS & ERP Integrations** | **MOCKED** | `backend/app/api/v1/integrations.py`<br>`list_integrations()` | Queries database table containing mock integration metadata for Square, Toast, Clover, and Shopify. No outbound network requests. |
| **CCTV / RTSP Stream** | **PLACEHOLDER** | `backend/app/models/models.py`<br>`Camera.rtsp_stream` | RTSP URLs stored in SQLite table as text strings; no video stream ingestion, RTSP client, or frame grabber exists. |

---

## 4. Computer Vision Audit (11 Specific Answers & Trace)

### Specific Question Audit:
1. **Does it load an actual computer vision model?**  
   **NO.** No model file (`.pt`, `.onnx`, `.engine`, `.tflite`) is loaded into memory.
2. **Which model?**  
   **None.** The string `retail-yolov8x-person-tracker-v2.4` in `cv_engine.py:12` is an arbitrary metadata label.
3. **Does it process actual image/video frames?**  
   **NO.** There are no calls to OpenCV (`cv2.VideoCapture`), PyAV, or FFmpeg to decode image arrays or video buffers.
4. **Does it support RTSP?**  
   **NO.** RTSP stream URIs (`rtsp://...`) are stored only as string attributes in the `cameras` database table.
5. **Does it perform actual person detection?**  
   **NO.** Person count is generated via `random.randint(-4, 6)` around a base occupancy of 42.
6. **Does it perform actual tracking?**  
   **NO.** Track IDs are created synthetically via `1000 + i`.
7. **Does it calculate entry/exit counts?**  
   **NO.** Values are derived from seeded `CustomerEvent` database rows or static integers.
8. **Does it calculate queue length from actual frames?**  
   **NO.** Queue lengths are generated via `random.randint(4, 7)` or retrieved from seeded `QueueEvent` records.
9. **Does it generate actual heatmaps?**  
   **SIMULATED.** `generate_heatmap_grid()` sets numerical density values across hardcoded cell ranges in a 24x16 2D array.
10. **Are bounding boxes generated from real detections or simulated?**  
    **SIMULATED.** Bounding boxes are generated by calling `random.uniform(50, 700)` for x, y, w, h coordinates.
11. **Is the current dashboard receiving actual CV inference or simulator output?**  
    **SIMULATOR OUTPUT.** All frontend components consume synthetic numbers and simulator events.

### Complete Data Flow Trace (Vision Telemetry):
- `backend/app/services/ai/cv_engine.py` (`ComputerVisionEngine.detect_persons`) generates random bounding boxes and synthetic occupancy.
- `backend/app/api/v1/websocket.py` (`websocket_telemetry_endpoint`) broadcasts JSON payload every 2.5s over `/ws/telemetry`.
- Client `frontend/src/components/StoreTwinCanvas.tsx` and `QueueIntelligenceView.tsx` receive WebSocket events and render particles on HTML5 Canvas.

---

## 5. AI Business Assistant Audit

### Deep-Dive Analysis:
* **Uses an actual LLM?** **NO.**
* **Uses an API key?** **NO.**
* **Uses a local model?** **NO.**
* **Uses deterministic rules?** **YES.** Uses `if/elif` substring checks on `question.lower()`.
* **Queries the real database?** **NO.** The route receives a hardcoded context dictionary from `ai_chat.py`.
* **Generates SQL/database queries?** **NO.**
* **Grounds responses in retrieved database facts?** **NO.** Relies on static values (`sales: 5420.50`, `visitors: 412`, `avg_bill: 28.53`).
* **Can hallucinate unsupported statistics?** **NO.** It returns deterministic pre-written response strings.

### Example Query Execution Trace:
1. **User action:** Types `Which products may stock out?` in `frontend/src/pages/AIAssistantView.tsx`.
2. **Frontend request:** `api.queryAIAssistant('Which products may stock out?')` issues `POST http://localhost:8000/api/v1/ai-assistant/query` with body `{'question': 'Which products may stock out?'}`.
3. **Backend endpoint:** `backend/app/api/v1/ai_chat.py:query_ai_assistant()` constructs a static `store_context` dictionary.
4. **Service processing:** `backend/app/services/ai/assistant.py:AIAssistantService.answer_query()` evaluates `if 'stock' in q_lower`.
5. **Response construction:** Returns the string: *Based on current velocity (14 units/hour) and current shelf stock (24 units), Fresh Whole Milk 1L has a 94% probability of stocking out within 3.2 hours...*
6. **Frontend rendering:** Chat bubble is rendered in `AIAssistantView.tsx` with action suggestion buttons.

---

## 6. Demand Forecasting Audit

### Technical Implementation:
* **Real historical sales?** **NO.** Uses a fixed array `history = [42, 45, 48, 52, 68, 74, 55]`.
* **Statistical or Machine Learning model?** **NO.** (No ARIMA, Prophet, Holt-Winters, XGBoost, or PyTorch).
* **Implementation Formula:**
  - `baseline_avg = sum(history) / max(1, len(history))`
  - `projected = int(baseline_avg * (1.35 if weekend else 0.95) + random.randint(-5, 8))`
  - `hours_remaining = current_stock / hourly_sales_velocity`

---

## 7. POS, ERP, CCTV & IoT Integration Audit

| Integration Category | Status | Evaluation & Reality |
| :--- | :---: | :--- |
| **POS (Square, Toast, Clover, Shopify)** | **MOCKED** | Tables store mock provider names and JSON configuration metadata. No POS OAuth authentication, webhook ingestion, or sync jobs exist. |
| **CCTV / RTSP Stream** | **PLACEHOLDER** | Camera database rows store IP and RTSP URLs. No RTSP client library (PyAV, GStreamer, OpenCV) is installed. |
| **MQTT Gateway** | **PLACEHOLDER** | No MQTT client (e.g. `paho-mqtt`) exists in `requirements.txt` or code. |
| **IoT Sensors (Chillers, Energy, CO2)** | **SIMULATED** | `sensor_service.py` returns stochastic floating-point numbers mimicking temperature and energy sensors. |
| **SAP / ERP Systems** | **PLACEHOLDER** | No SAP RFC, OData, or enterprise ERP connectors implemented. |
| **External Alert Dispatchers** | **PLACEHOLDER** | No SMS (Twilio), Email (SendGrid), or PagerDuty integrations exist for active alerts. |
| **File / Document Ingestion** | **PLACEHOLDER** | No CSV/Excel planogram import or invoice document ingestion endpoints exist. |

---

## 8. Database Architecture & Multi-Tenant Isolation Audit

### Schema & Entity Verification:
* **Engines Supported:** SQLite async (`sqlite+aiosqlite`) default; PostgreSQL async (`postgresql+asyncpg`) fully compatible via `DATABASE_URL`.
* **Foreign Keys & Constraints:** Correctly declared across all 20+ tables (`organizations`, `stores`, `users`, `cameras`, `edge_devices`, `sensors`, `categories`, `products`, `inventory_items`, `suppliers`, `purchase_orders`, `sales`, `sale_items`, `customer_events`, `queue_events`, `alerts`, `recommendations`, `action_items`, `action_outcomes`, `store_zones`, `store_layout_elements`, `reports`, `integrations`).
* **Database Indexes:** Compound and single-column indexes are present on `org_id`, `store_id`, `created_at`, `status`, `sku`, `expiry_date`, and `timestamp`.
* **Migrations:** **PLACEHOLDER**. No Alembic configuration (`alembic.ini`) or version history. Schemas are created at startup via `Base.metadata.create_all`.
* **Soft Deletion:** **NONE**. Records are hard-deleted.
* **Audit Logging:** **PLACEHOLDER**. No middleware or database interceptor records user mutation actions to an audit table.

### Multi-Tenant Isolation Test:
* **Test Case:** *Can User A from Organization A access Organization B's store data?*
* **Test Result:** **YES (Isolation Failure).**
* **Technical Reason:** Endpoints such as `GET /api/v1/dashboard/kpis?store_id=<target_id>`, `GET /api/v1/action-center/items`, `GET /api/v1/sales/summary`, and `GET /api/v1/inventory/items` do not require an `Authorization` header. Any unauthenticated caller who knows or guesses a `store_id` UUID can retrieve full store sales, inventory, and action items.

---

## 9. Security Audit

| Security Domain | Vulnerability Level | Detailed Findings & Risk |
| :--- | :---: | :--- |
| **Hard-Coded Credentials** | **HIGH** | Default passwords seeded in `simulator.py` (`Admin@1234`, `Manager@1234`). |
| **Default Secret Key** | **HIGH** | `SECRET_KEY = 'retail-ai-super-secret-key-change-in-production'` in `config.py`. |
| **Unauthenticated Endpoints** | **CRITICAL** | Core operational and financial endpoints lack JWT authentication checks. |
| **IDOR (Insecure Direct Object References)** | **HIGH** | `store_id` and `action_item_id` parameters are accepted without verifying user ownership. |
| **SQL Injection** | **LOW / SAFE** | All database interactions use SQLAlchemy ORM parameterized queries (`select()`, `where()`). |
| **CORS Misconfiguration** | **MEDIUM** | `BACKEND_CORS_ORIGINS` contains `'*'`, allowing cross-origin requests from any website. |
| **Rate Limiting** | **MISSING** | No rate-limiting middleware (e.g. `slowapi`) to protect against brute-force or DoS attacks. |
| **Security Headers** | **MISSING** | No HSTS, X-Content-Type-Options, X-Frame-Options, or Content-Security-Policy headers configured. |
| **Password Storage** | **SECURE** | Uses Passlib with standard Bcrypt password hashing. |
| **API Docs Exposure** | **LOW (Dev Mode)** | `/docs` (Swagger UI) and `/redoc` are publicly accessible without authentication. |

---

## 10. Frontend Connection Reality Audit

| Frontend View | Route / Tab | Backend API Endpoint | Database Source | Data Reality |
| :--- | :--- | :--- | :--- | :--- |
| **Dashboard** | `dashboard` | `GET /api/v1/dashboard/kpis`<br>`GET /api/v1/dashboard/hourly-traffic`<br>`GET /api/v1/dashboard/top-insights` | `sales`, `customer_events`, `alerts`, `queue_events` | **REAL SQL AGGREGATION** (Traffic curves are simulated). |
| **Action Center** | `action-center` | `GET /api/v1/action-center/items`<br>`PATCH /api/v1/action-center/items/{id}`<br>`POST /api/v1/action-center/outcomes` | `action_items`, `recommendations`, `action_outcomes` | **GENUINE CRUD & CLOSED-LOOP DB PERSISTENCE**. |
| **Digital Twin** | `digital-twin` | `GET /api/v1/stores/{id}/layout`<br>`POST /api/v1/stores/what-if-simulation` | `store_zones`, `cameras` | **REAL LAYOUT DB QUERY + REAL CANVAS RENDERER** (Agents simulated). |
| **Customer Intel** | `customers` | `GET /api/v1/analytics/visitors/summary`<br>`GET /api/v1/analytics/zones/traffic`<br>`GET /api/v1/analytics/customer-journeys` | In-memory service response | **MOCKED DATASET**. |
| **Queue Intel** | `queues` | `GET /api/v1/analytics/queues/status` | In-memory service response | **MOCKED DATASET**. |
| **Sales & Profit** | `sales` | `GET /api/v1/sales/summary`<br>`GET /api/v1/sales/category-performance`<br>`GET /api/v1/sales/margin-quadrants` | `sales`, `categories`, `products` | **REAL SQL SUMMARY + HYBRID QUADRANTS**. |
| **Inventory Radar** | `inventory` | `GET /api/v1/inventory/items`<br>`GET /api/v1/inventory/expiry-alerts` | `products`, `inventory_items`, `categories` | **REAL SQL QUERIES & LIVE EXPIRY FILTERING**. |
| **Demand Forecast** | `forecast` | `GET /api/v1/forecasting/demand-curve` | `forecasting_service` | **SIMULATED MATHEMATICAL MODEL**. |
| **AI Assistant** | `ai-assistant` | `POST /api/v1/ai-assistant/query` | `assistant_service` | **DETERMINISTIC KEYWORD MATCHING**. |
| **IoT & Equipment** | `iot` | `GET /api/v1/iot/readings`<br>`GET /api/v1/iot/equipment-health` | `sensor_service` | **SIMULATED RANDOM WALK TELEMETRY**. |
| **Loss & Safety** | `safety` | `GET /api/v1/safety/events` | In-memory service response | **MOCKED DATASET**. |
| **Multi-Store** | `multi-store` | `GET /api/v1/organizations/chain-comparison` | `stores`, `sales`, `alerts` | **REAL MULTI-STORE SQL AGGREGATIONS**. |
| **Reports & ROI** | `reports` | `GET /api/v1/reports/daily-summary`<br>`GET /api/v1/health/roi-summary` | `report_service`, `roi_engine` | **TEMPLATE GENERATION + SIMULATED ROI FORMULA**. |
| **System Health** | `health` | `GET /api/v1/health/system-status` | Live `SELECT 1` ping + `cameras`, `edge_devices` | **REAL DB PING & REGISTERED DEVICES**. |
| **Integrations** | `integrations` | `GET /api/v1/integrations` | `integrations` table | **REAL DB QUERY (Mock provider records)**. |

---

## 11. Test Coverage & Gap Audit

### Automated Test Execution Results:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-9.1.1
rootdir: D:\Projects\apps\web\retail\backend

tests/test_retail_ai.py::test_root PASSED                                [ 14%]
tests/test_retail_ai.py::test_auth_login_manager PASSED                  [ 28%]
tests/test_retail_ai.py::test_dashboard_kpis PASSED                      [ 42%]
tests/test_retail_ai.py::test_action_center_workflow PASSED              [ 57%]
tests/test_retail_ai.py::test_inventory_and_forecast PASSED              [ 71%]
tests/test_retail_ai.py::test_ai_business_assistant PASSED               [ 85%]
tests/test_retail_ai.py::test_store_layout_and_simulation PASSED         [100%]

============================== 7 passed in 5.13s ==============================
```

### Missing Critical Test Suites:
* **Authorization & Tenant Isolation Tests:** Zero tests verifying that unauthenticated requests or cross-tenant requests are rejected with HTTP 401/403.
* **Token Expiry & Malformed JWT Tests:** Zero tests verifying invalid signature or expired token handling.
* **Database Rollback & Concurrency Tests:** Zero tests verifying transaction rollback under database write failures.
* **WebSocket Error & Reconnect Tests:** Zero tests for broken client connection handling.
* **Input Boundary & Malformed JSON Tests:** Zero tests with invalid data types or extreme values.

---

## 12. Production Readiness Assessment

| Deployment Tier | Readiness Rating | Assessment Rationale |
| :--- | :---: | :--- |
| **A. Local Demo** | **READY (9.5 / 10)** | Starts immediately with zero external dependencies; clean SQLite async storage, seed data, and responsive frontend UI. |
| **B. College / Hackathon Demo** | **READY (9.5 / 10)** | Implements the end-to-end retail vision (*Observe -> Act -> Measure*), complete closed-loop action feedback, and interactive 2D Digital Twin. |
| **C. Controlled Pilot Store** | **NOT READY (3.5 / 10)** | Lacks physical hardware drivers (no RTSP frame grabber, no MQTT broker client, no physical POS webhook listener). |
| **D. Public SaaS** | **NOT READY (2.0 / 10)** | Lacks endpoint authentication enforcement, tenant query filtering, Alembic migrations, rate limiting, and subscription billing. |
| **E. Enterprise Deployment** | **NOT READY (1.5 / 10)** | Missing background task workers (Celery/Kafka), SSO/SAML auth, SOC2 audit logging, TLS/mTLS, and clustering. |

---

## 13. Prioritized Issue Registry

### Critical Issues (Must Address Before Production Deployment)

#### [CRIT-01] Missing Authentication & Tenant Isolation on API Endpoints
* **Current State:** Business endpoints (`/dashboard/kpis`, `/action-center/items`, `/sales/summary`, `/inventory/items`) do not include `current_user: User = Depends(get_current_user)`.
* **Evidence:** `backend/app/api/v1/dashboard.py:13`, `backend/app/api/v1/action_center.py:13`.
* **Risk:** Unauthenticated public access and potential cross-tenant data leakage.
* **Required Change:** Inject `get_current_user` dependency into all router endpoints and filter all queries by `current_user.org_id` and authorized `store_id`.
* **Priority:** **CRITICAL**

#### [CRIT-02] Hardcoded Default Secret Key & Wildcard CORS
* **Current State:** `config.py` provides a fallback `SECRET_KEY` string and includes `'*'` in `BACKEND_CORS_ORIGINS`.
* **Evidence:** `backend/app/core/config.py:11, 25`.
* **Risk:** Insecure JWT signatures in production if `.env` is omitted; open cross-site request vulnerability.
* **Required Change:** Enforce mandatory non-default `SECRET_KEY` in production and restrict CORS origins to explicit domains.
* **Priority:** **CRITICAL**

---

### High Priority Issues

#### [HIGH-01] Computer Vision Engine is Pure Simulation
* **Current State:** `cv_engine.py` generates random bounding box coordinates without running an inference model or connecting to RTSP streams.
* **Evidence:** `backend/app/services/ai/cv_engine.py:15-45`.
* **Risk:** System cannot process real video streams from store cameras.
* **Required Change:** Create an ingestion pipeline (e.g. Ultralytics YOLOv8 inference worker or edge camera webhook gateway) to ingest real bounding box coordinates.
* **Priority:** **HIGH**

#### [HIGH-02] AI Assistant Uses Keyword Matching Rather than LLM Engine
* **Current State:** `assistant.py` relies on `if/elif` string checks over static context.
* **Evidence:** `backend/app/services/ai/assistant.py:13-63`.
* **Risk:** Inability to handle natural, unstructured user questions or query dynamic database state.
* **Required Change:** Integrate an LLM provider (e.g., Google Gemini API via official SDK) with a database retrieval tool (RAG) to generate grounded answers.
* **Priority:** **HIGH**

#### [HIGH-03] Missing Database Migration Framework (Alembic)
* **Current State:** Tables are created at startup via `Base.metadata.create_all`.
* **Evidence:** `backend/app/main.py:31`.
* **Risk:** Schema modifications in production will drop or corrupt existing data without versioned migrations.
* **Required Change:** Initialize Alembic (`alembic init`) and generate baseline migration scripts.
* **Priority:** **HIGH**

---

### Medium Priority Issues

#### [MED-01] Frontend Lacks Authentication State & Login Flow
* **Current State:** `frontend/src/App.tsx` directly renders dashboard without prompting for login or saving JWT tokens.
* **Evidence:** `frontend/src/App.tsx:28-135`, `frontend/src/services/api.ts:1-150`.
* **Risk:** Frontend is open to any browser visitor; token authentication is bypassed.
* **Required Change:** Implement Login/Signup view, store JWT in memory/secure storage, and attach `Authorization: Bearer <token>` in `api.ts`.
* **Priority:** **MEDIUM**

#### [MED-02] Static Fallback Arrays in Sales & Analytics Sub-Endpoints
* **Current State:** `sales.py:get_category_performance()` and `analytics.py` endpoints return static Python dictionaries.
* **Evidence:** `backend/app/api/v1/sales.py:45-51`, `backend/app/api/v1/analytics.py:20-78`.
* **Risk:** Charts do not dynamically reflect new sales or custom store categories.
* **Required Change:** Replace remaining static dictionaries with SQL aggregations joined on `SaleItem`, `Category`, and `CustomerEvent`.
* **Priority:** **MEDIUM**

---

### Low Priority Issues

#### [LOW-01] Hardcoded API Base URL in Frontend
* **Current State:** `API_BASE_URL = 'http://localhost:8000/api/v1'` is hardcoded in `api.ts`.
* **Evidence:** `frontend/src/services/api.ts:1`.
* **Risk:** Requires code modification to deploy frontend to staging or production URLs.
* **Required Change:** Use `import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'`.
* **Priority:** **LOW**

#### [LOW-02] Absence of Structured Audit Logging
* **Current State:** User status updates and outcome feedback are committed without generating immutable `audit_logs` entries.
* **Evidence:** `backend/app/api/v1/action_center.py:58-98`.
* **Risk:** Lacks traceability for compliance and regulatory requirements.
* **Required Change:** Add an `AuditLog` table and record all user-driven mutations.
* **Priority:** **LOW**

---
*Report certified by automated architectural inspection.*
