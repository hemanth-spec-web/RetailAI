# Retail AI — Real Store Credential Checklist

This checklist organizes all required pre-flight configuration items by responsible role.

> [!IMPORTANT]
> Never write actual secret passwords or keys into this document or commit credentials to Git. Use this checklist solely to verify that necessary credentials and permissions have been obtained.

---

## 1. DEPLOYMENT OPERATOR NEEDS

- [ ] **Production Domain**: Fully Qualified Domain Name (FQDN) mapped to the server host (e.g. `retail.yourdomain.com`).
- [ ] **PostgreSQL Connection**: Host, port (5432), database name (`retail_ai_db`), username (`retail_user`), and dedicated strong password.
- [ ] **SECRET_KEY**: 64-character cryptographic hex key generated via `python scripts/generate_production_secrets.py`.
- [ ] **RTSP_ENCRYPTION_KEY**: Fernet 32-byte base64 encryption key for encrypting camera passwords at rest.
- [ ] **Gemini API Key**: Valid API key from Google AI Studio / Google Cloud Vertex AI (if live conversational AI is required).

---

## 2. STORE / POS ADMIN NEEDS

- [ ] **POS Vendor**: Identification of store point-of-sale software / provider (e.g. NCR, Toast, Square, Oracle MICROS, or Custom CSV export).
- [ ] **POS API Access OR CSV Export**: Either active REST webhook endpoint URL + API Key, or scheduled automated daily transaction CSV export path.
- [ ] **Store Identifier**: Physical store UUID / location code used by the POS system for transaction mapping.

---

## 3. CCTV INSTALLER NEEDS

- [ ] **Camera Coverage**: Overhead IP cameras positioned with clear line-of-sight covering:
  - Entrance / Exit portals (footfall counting)
  - Billing checkout registers 1–4 (queue depth detection)
- [ ] **Camera Access Credentials**: Dedicated read-only RTSP streaming username and password configured on the NVR / IP cameras.
- [ ] **Camera Connection Information**: Local IP addresses, ports (554), and stream paths (e.g. `192.168.1.101/h264Preview_01_main`).
- [ ] **Network Reachability**: Network routing confirmation that the Retail AI server host can ping and establish TCP socket connections to all camera IP addresses on port 554.

---

## 4. STORE MANAGER NEEDS

- [ ] **Store Name**: Official store branch name (e.g. *ABC Supermarket — Downtown Flagship*).
- [ ] **Store Details**: Street address, total floor area (sq. ft.), operating hours, and count of staffed billing registers.
- [ ] **Camera Area Confirmation**: Confirmation of which camera maps to which physical store section (Entrance, Checkout, Aisles).
- [ ] **Entrance / Queue Layout**: Physical verification of customer walking paths and queue barrier line positions.
- [ ] **Pilot Confirmation**: Sign-off to commence the 24–48 hour baseline observation window before deploying operational interventions.
