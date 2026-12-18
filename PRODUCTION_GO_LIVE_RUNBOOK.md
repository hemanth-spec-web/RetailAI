# Retail AI — Production Go-Live Runbook (V1)

This runbook provides the definitive 15-step sequence for deploying and operationalizing Retail AI in a physical store pilot.

---

## Roles & Responsibilities Matrix

- **Deployment Operator**: Manages server infrastructure, Docker, secrets, PostgreSQL database, and system probes.
- **Store Administrator**: Manages organization accounts, store profiles, and staff role assignments.
- **Store Manager**: Configures store operating details, reviews monitored zones, and monitors daily pilot operations.
- **CCTV Installer**: Mounts and aligns physical IP cameras on the store network, providing stream connection details.
- **POS Administrator**: Configures the POS API webhook integration or sets up the daily POS transaction CSV export.

---

## 15-Step Production Deployment Sequence

### Step 1: Generate Production Secrets
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Execute the cryptographic secret generator:
  ```bash
  python scripts/generate_production_secrets.py
  ```
- **RESULT**: Generates a 64-hex `SECRET_KEY` and Fernet `RTSP_ENCRYPTION_KEY`.

---

### Step 2: Create & Configure PostgreSQL Database
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Provision a PostgreSQL 16 instance and create dedicated database credentials:
  ```sql
  CREATE USER retail_user WITH PASSWORD '<STRONG_POSTGRES_PASSWORD>';
  CREATE DATABASE retail_ai_db OWNER retail_user;
  GRANT ALL PRIVILEGES ON DATABASE retail_ai_db TO retail_user;
  ```

---

### Step 3: Configure Production Environment Variables
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Populate the production `.env` file with generated secrets, database URL, and explicit CORS origins:
  ```ini
  ENVIRONMENT=production
  DEMO_MODE=false
  SECRET_KEY=<GENERATED_SECRET_KEY>
  RTSP_ENCRYPTION_KEY=<GENERATED_RTSP_ENCRYPTION_KEY>
  DATABASE_URL=postgresql+asyncpg://retail_user:<PASSWORD>@<DB_HOST>:5432/retail_ai_db
  BACKEND_CORS_ORIGINS=https://retail.yourdomain.com
  PERSIST_RAW_VIDEO=false
  ```

---

### Step 4: Configure Gemini AI Provider (If Live AI Desired)
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Add `GEMINI_API_KEY` to `.env` if conversational AI is enabled:
  ```ini
  AI_PROVIDER=gemini
  AI_MODEL=gemini-1.5-flash
  GEMINI_API_KEY=<OPERATOR_SUPPLIED_GEMINI_KEY>
  ```
  *(If omitted, system safely executes deterministic grounded synthesis without failure).*

---

### Step 5: Deploy Docker Multi-Container Stack
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Launch the containerized application via Docker Compose:
  ```bash
  docker compose -f docker-compose.prod.yml up -d --build
  ```

---

### Step 6: Verify System Health & Readiness Probes
- **WHO DOES IT**: **Deployment Operator**
- **ACTION**: Confirm container liveness and database connection readiness:
  ```bash
  # Liveness Probe (HTTP 200)
  curl -i http://localhost:8000/health/live

  # Readiness Probe (Evaluates PostgreSQL SELECT 1, returns HTTP 200)
  curl -i http://localhost:8000/health/ready
  ```

---

### Step 7: Create Organization Owner Account
- **WHO DOES IT**: **Deployment Operator / Store Administrator**
- **ACTION**: Initialize the initial administrative organization owner account through the secure administrative setup path.

---

### Step 8: Create Store Manager Account
- **WHO DOES IT**: **Store Administrator**
- **ACTION**: Log in to `/admin/setup` &rarr; **People & Access Management** &rarr; click **Add Team Member**, select **Store Manager**, and assign store scope.

---

### Step 9: Add Store Profile
- **WHO DOES IT**: **Store Administrator / Store Manager**
- **ACTION**: In **Store Setup (Wizard)** Step 1, enter Store Name (e.g. *ABC Supermarket Downtown*), address, store type, and number of billing counters.

---

### Step 10: Connect POS Sales Ingestion
- **WHO DOES IT**: **POS Administrator / Store Manager**
- **ACTION**: 
  - If using REST: Configure `POS_API_URL` and credentials in environment.
  - If using CSV: In Store Setup Step 3, drag and drop the store daily transaction CSV and confirm validation checks.

---

### Step 11: Connect Store CCTV Cameras
- **WHO DOES IT**: **CCTV Installer / Store Manager**
- **ACTION**: 
  - CCTV Installer verifies camera network reachability on dedicated store subnet.
  - Store Manager opens Store Setup Step 2, chooses **Network Camera**, and inputs the camera connection address (e.g. `192.168.1.101/live`), username, and password.

---

### Step 12: Run Camera 5-Stage Diagnostics
- **WHO DOES IT**: **Store Manager**
- **ACTION**: Click **Test Camera Connection**. The system verifies:
  1. Connection Handshake
  2. Video Frame Stream
  3. YOLOv8n Initialization
  4. Person Detection
  5. Multi-Object Tracking

---

### Step 13: Configure Entrance Tripwires & Queue Zones
- **WHO DOES IT**: **Store Manager**
- **ACTION**: In Store Setup Step 5, review entrance footfall line and checkout queue waiting polygon coordinates.

---

### Step 14: Inspect Pilot Control Center
- **WHO DOES IT**: **Store Administrator / Store Manager**
- **ACTION**: Open **Pilot Control Center** to confirm:
  - System Readiness: All active components report `HEALTHY`.
  - Camera Fleet: Onboarded cameras report `ONLINE`.
  - POS Health: Status is `HEALTHY` (`REAL POS DATA`).
  - Pilot Timeline: Ready for baseline capture.

---

### Step 15: Start the Real Store Pilot
- **WHO DOES IT**: **Store Manager & Store Administrator**
- **ACTION**: Click **Start Store Pilot**. Begin the undisturbed 24–48 hour baseline observation window to establish baseline queue wait times and footfall velocities.
