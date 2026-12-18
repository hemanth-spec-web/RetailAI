# Retail AI — Production Go-Live Operator Checklist

This checklist must be reviewed and signed off by the Deployment Operator and Store Technical Lead prior to transitioning from installation to live pilot data collection.

---

## Pre-Flight Infrastructure & Network Readiness

- [ ] **Production Server**: Physical host or edge server provisioned (Ubuntu 22.04 / Debian 12 / Windows Server 2022) with minimum 8 CPU cores, 16 GB RAM, and 100 GB NVMe SSD storage.
- [ ] **DNS**: Internal or external DNS record mapped to server IP (e.g. `retail.store.internal` or `retail.yourdomain.com`).
- [ ] **HTTPS**: Valid TLS/SSL certificate installed in NGINX reverse proxy; plain HTTP redirected to port 443.
- [ ] **PostgreSQL**: PostgreSQL 16 provisioned with dedicated user, database, and connection pooling; `DATABASE_URL` configured (`postgresql+asyncpg://...`).

---

## Security & Secrets Configuration

- [ ] **SECRET_KEY**: 32+ character cryptographically random secret generated via `openssl rand -hex 32` and injected into production `.env`.
- [ ] **Camera Encryption Key**: 32-byte `RTSP_ENCRYPTION_KEY` configured for encrypting RTSP passwords at rest in the database.
- [ ] **CORS**: `BACKEND_CORS_ORIGINS` explicitly restricted to frontend domain(s) with wildcard `*` strictly removed.

---

## External Services & Hardware Integration

- [ ] **Gemini API**: Valid `GEMINI_API_KEY` configured in `.env` with model set to `gemini-1.5-flash`; AI Assistant verified in Pilot Control Center.
- [ ] **POS Credentials**: POS REST webhook credentials or scheduled daily CSV import path verified; `POS_PROVIDER` configured.
- [ ] **RTSP Camera**: Physical CCTV cameras reachable on dedicated camera VLAN/subnet at 1080p/720p @ 15–25 FPS.
- [ ] **Camera Placement**: Cameras positioned with unobstructed line-of-sight over checkout lanes and entrance doors.
- [ ] **Queue Polygon**: Store-specific checkout queue boundary polygon coordinates mapped via Camera Onboarding UI.
- [ ] **Entry/Exit Tripwire**: Directional footfall tripwire line configured across store entrance portals.

---

## Privacy, Compliance & Resilience

- [ ] **Privacy Configuration**: `PERSIST_RAW_VIDEO=false` verified; biometric facial recognition disabled; customer anonymity preserved.
- [ ] **Backup Strategy**: Daily automated PostgreSQL `pg_dump` scheduled with off-site retention.
- [ ] **Monitoring**: Container CPU/RAM monitoring and disk utilization alerts active.
- [ ] **Health Probes**: Container `/health/live` and `/health/ready` endpoints returning HTTP 200.
- [ ] **Pilot Baseline Start**: System set to record undisturbed 24–48 hour baseline observation window before initiating store manager interventions.

---

## Sign-Off

- **Deployment Operator**: _______________________
- **Store Operations Manager**: _______________________
- **Date**: _______________________
