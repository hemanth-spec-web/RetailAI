# Retail AI — Production Pilot Operational Runbook (V1)

This runbook provides the definitive 18-step operational sequence for deploying, configuring, validating, and maintaining the Retail AI platform during commercial store pilots.

---

## Required Operator Inputs (Pre-Deployment Checklist)

The deployment operator MUST supply the following values before executing the production runbook:

| Setting Name | Category | Description | Source / Operator Action |
| :--- | :--- | :--- | :--- |
| `SECRET_KEY` | Security | 32+ character cryptographic secret | Generate via `openssl rand -hex 32` |
| `RTSP_ENCRYPTION_KEY` | Security | 32-byte key for encrypting camera credentials | Generate via `openssl rand -hex 32` |
| `DATABASE_URL` | Database | PostgreSQL connection string | Provision PostgreSQL 16 instance |
| `BACKEND_CORS_ORIGINS` | Network | Allowed frontend domains (no wildcards) | e.g. `https://retail.yourdomain.com` |
| `GEMINI_API_KEY` | AI Provider | Google AI Studio / Vertex API Key | Google Cloud Console |
| `POS_API_URL` | POS Layer | REST Webhook/Polling endpoint | Store POS vendor |
| `POS_API_KEY` / `SECRET` | POS Layer | POS connector auth credentials | Store POS vendor |
| `CAMERA_RTSP_URL` | CV Layer | RTSP camera stream URL (with user/pass) | Store CCTV NVR / IP camera |

---

## 18-Step Production Deployment Sequence

### Step 1: Provision Production PostgreSQL Database
1. Provision a PostgreSQL 16 instance (managed RDS/Cloud SQL or Docker container).
2. Create dedicated database and user:
   ```sql
   CREATE USER retail_user WITH PASSWORD 'STRONG_OPERATOR_SUPPLIED_PASSWORD';
   CREATE DATABASE retail_ai_db OWNER retail_user;
   GRANT ALL PRIVILEGES ON DATABASE retail_ai_db TO retail_user;
   ```

### Step 2: Create Production Cryptographic Secrets
Generate nonces and encryption keys on a secure deployment host:
```bash
# Generate SECRET_KEY
openssl rand -hex 32

# Generate RTSP_ENCRYPTION_KEY
openssl rand -hex 32
```

### Step 3: Configure Production Environment (`.env`)
1. Create `.env` in the project root:
   ```ini
   ENVIRONMENT=production
   DEMO_MODE=false
   SECRET_KEY=<SUPPLIED_SECRET_KEY>
   RTSP_ENCRYPTION_KEY=<SUPPLIED_RTSP_ENCRYPTION_KEY>
   DATABASE_URL=postgresql+asyncpg://retail_user:<DB_PASSWORD>@db:5432/retail_ai_db
   BACKEND_CORS_ORIGINS=https://retail.store.com,http://localhost
   CV_ENABLED=true
   CV_DEVICE=cpu
   AI_PROVIDER=gemini
   AI_MODEL=gemini-1.5-flash
   GEMINI_API_KEY=<SUPPLIED_GEMINI_API_KEY>
   POS_PROVIDER=generic_rest
   POS_API_URL=<SUPPLIED_POS_API_URL>
   POS_API_KEY=<SUPPLIED_POS_API_KEY>
   DATA_RETENTION_DAYS_RAW_TELEMETRY=30
   PERSIST_RAW_VIDEO=false
   ```

### Step 4: Run Database Migrations
Apply Alembic migrations to construct all tables and indices:
```bash
# Direct Python / Virtualenv:
alembic upgrade head

# Or inside Docker Compose:
docker compose -f docker-compose.prod.yml run --rm backend alembic upgrade head
```

### Step 5: Start Backend Service
Launch the containerized stack:
```bash
docker compose -f docker-compose.prod.yml up -d --build
```

### Step 6: Verify Health Probes
Confirm liveness and readiness:
```bash
# Liveness (Should return HTTP 200)
curl -i http://localhost:8000/health/live

# Readiness (Evaluates DB connection, should return HTTP 200)
curl -i http://localhost:8000/health/ready
```

### Step 7: Configure & Test AI Provider
1. Verify `GEMINI_API_KEY` is loaded.
2. Confirm AI status via `GET /api/v1/system/health` reports `REAL AI`.
3. If unconfigured or offline, verify fallback deterministic synthesis remains operational.

### Step 8: Configure POS Ingestion & Run Dry-Run
1. Authenticate POS connection or upload store transaction CSV via `POST /api/v1/pos/upload-csv`.
2. Inspect data quality and sample counts:
   ```bash
   curl -H "Authorization: Bearer <TOKEN>" http://localhost:8000/api/v1/pos/quality-report?store_id=<STORE_ID>
   ```
3. Confirm status registers as `REAL POS DATA` with zero duplicate or rejected rows.

### Step 9: Onboard Store CCTV / RTSP Cameras
1. Register physical cameras via `POST /api/v1/cameras/`:
   - Specify name, store ID, source type (`rtsp`), and credentials.
   - Credentials will be automatically encrypted with `RTSP_ENCRYPTION_KEY`.
2. Configure queue polygons and entry/exit tripwire lines per camera view.

### Step 10: Run Camera Diagnostics & Stream Validation
1. Trigger camera diagnostic check:
   ```bash
   curl -X POST -H "Authorization: Bearer <TOKEN>" http://localhost:8000/api/v1/cameras/<CAMERA_ID>/test
   ```
2. Verify:
   - Stream connection established (`RTSP handshake OK`).
   - Frame decode successful (1080p / 720p).
   - Frame rate achieves \(\ge 10\) FPS.

### Step 11: Verify Live Computer Vision Telemetry
1. Confirm real YOLOv8n inference and ByteTrack are tracking shoppers.
2. Connect to WebSocket stream `ws://localhost:8000/ws/telemetry?token=<TOKEN>`.
3. Verify live payload contains `is_real_cv: true`, occupancy, entries, exits, and queue counts.

### Step 12: Verify POS & CV Correlation
Verify that queue spikes are correlated with transaction slowdowns or register throughput via:
```bash
curl -H "Authorization: Bearer <TOKEN>" "http://localhost:8000/api/v1/analytics/correlation?store_id=<STORE_ID>"
```

### Step 13: Verify Pilot Control Center
1. Navigate to `/pilot-control` in the frontend dashboard.
2. Confirm:
   - System Readiness: All active components report `HEALTHY`.
   - Camera Fleet: Onboarded cameras report `ONLINE`.
   - POS: Reports `HEALTHY` (`REAL POS DATA`).
   - Pilot Readiness Score reflects verifiable operational points.

### Step 14: Capture Store Baseline Observation Window
1. Allow the system to collect undisturbed operational telemetry for 24–48 hours.
2. Verify baseline metric sufficiency:
   - Minimum 30 queue depth observations.
   - Minimum 50 POS transactions.
   - Baseline average queue wait time established.

### Step 15: Deploy First Operational Intervention
1. Identify detected Revenue Opportunity in Pilot Control Center (e.g. "Checkout Bottleneck: Queue > 5, Wait > 4m").
2. Assign and execute Store Manager action (e.g. "Open Auxiliary Register 3").
3. Record action timestamp in Action Center.

### Step 16: Evaluate Intervention Outcome & ROI
1. Allow 2–4 hours post-intervention observation.
2. Request Pilot Validation evaluation:
   ```bash
   curl -H "Authorization: Bearer <TOKEN>" "http://localhost:8000/api/v1/pilot/validation-report?store_id=<STORE_ID>"
   ```
3. Verify:
   - Wait time reduction measured (\(\%\) reduction).
   - Estimated protected revenue calculated.
   - Attribution confidence score documented with confidence bounds.

### Step 17: Ongoing Monitoring & Log Auditing
1. Monitor Docker resource utilization:
   ```bash
   docker stats retail_ai_backend retail_ai_db
   ```
2. Check backend error logs:
   ```bash
   docker compose -f docker-compose.prod.yml logs -f --tail=100 backend
   ```
3. Run automated deployment gate script regularly:
   ```bash
   python scripts/validate_pilot_deployment.py
   ```

### Step 18: Rollback & Emergency Recovery Procedure
If critical failures occur during the pilot:
1. **Rollback Container Versions**:
   ```bash
   docker compose -f docker-compose.prod.yml down
   git checkout <PREVIOUS_STABLE_RELEASE_TAG>
   docker compose -f docker-compose.prod.yml up -d --build
   ```
2. **Rollback Database Migrations**:
   ```bash
   docker compose -f docker-compose.prod.yml exec backend alembic downgrade -1
   ```
3. **Emergency Camera Stop**:
   If CV workers encounter camera stream stalls, stop workers via API:
   ```bash
   curl -X POST -H "Authorization: Bearer <TOKEN>" http://localhost:8000/api/v1/cameras/stop-all
   ```
4. **Data Isolation Check**:
   Confirm customer privacy integrity is intact (no video persisted, no biometric data recorded).
