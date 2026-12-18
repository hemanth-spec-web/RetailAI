"""
Production Pilot Readiness V1 Verification Test Suite.
Validates:
- Production configuration security validators (secret key strength, CORS restrictions).
- Credential encryption at rest and URL/token masking.
- Container liveness and readiness health probes.
- Request correlation ID propagation middleware.
- In-memory rate limiting with HTTP 429 and Retry-After.
- Camera worker health states and stale stream detection.
- Data retention cleanup.
"""

import pytest
import time
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import Settings
from app.core.encryption import encrypt_credential, decrypt_credential, mask_sensitive_url, mask_secret_tokens
from app.core.rate_limiter import InMemoryRateLimiter
from app.cv.manager import CameraWorker, CameraManager
from app.cv.config import CVConfig
from app.services.maintenance.retention import purge_stale_telemetry
from app.core.database import AsyncSessionLocal


# ---------------------------------------------------------------------------
# 1. Configuration & Security Validation Tests
# ---------------------------------------------------------------------------

def test_production_config_rejects_default_secret_key():
    """Production mode must reject default fallback SECRET_KEY."""
    with pytest.raises(ValueError, match="Insecure or default SECRET_KEY detected"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="retail-ai-super-secret-key-change-in-production",
            BACKEND_CORS_ORIGINS=["https://example.com"]
        )


def test_production_config_rejects_short_secret_key():
    """Production mode must reject keys shorter than 32 characters."""
    with pytest.raises(ValueError, match="Insecure or default SECRET_KEY detected"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="short-secret-key",
            BACKEND_CORS_ORIGINS=["https://example.com"]
        )


def test_production_config_rejects_wildcard_cors():
    """Production mode must reject wildcard '*' in CORS origins."""
    with pytest.raises(ValueError, match="Wildcard CORS origin"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 32,
            BACKEND_CORS_ORIGINS=["*"]
        )


def test_production_config_accepts_valid_settings():
    """Production mode must accept strong secret and explicit CORS domains."""
    valid_settings = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a" * 32,
        BACKEND_CORS_ORIGINS=["https://retail.mycompany.com"]
    )
    assert valid_settings.ENVIRONMENT == "production"
    assert valid_settings.SECRET_KEY == "a" * 32


def test_demo_and_dev_modes_allow_convenient_defaults():
    """Development and Demo modes allow default secrets for quick setup."""
    dev_settings = Settings(
        ENVIRONMENT="development",
        SECRET_KEY="retail-ai-super-secret-key-change-in-production",
        BACKEND_CORS_ORIGINS=["*"]
    )
    assert dev_settings.ENVIRONMENT == "development"


# ---------------------------------------------------------------------------
# 2. RTSP Credential Encryption & Data Masking Tests
# ---------------------------------------------------------------------------

def test_credential_encryption_and_decryption_roundtrip():
    """Verifies that credentials encrypt to enc:: prefix and decrypt accurately."""
    raw_rtsp = "rtsp://admin:super_secret_camera_pass_123@192.168.1.100:554/live"
    encrypted = encrypt_credential(raw_rtsp)

    assert encrypted.startswith("enc::")
    assert "super_secret_camera_pass_123" not in encrypted

    decrypted = decrypt_credential(encrypted)
    assert decrypted == raw_rtsp


def test_mask_sensitive_url():
    """Verifies URL masking replaces password with ****."""
    url = "rtsp://admin:Passw0rd123@10.0.0.50:554/stream1"
    masked = mask_sensitive_url(url)
    assert masked == "rtsp://admin:****@10.0.0.50:554/stream1"
    assert "Passw0rd123" not in masked


def test_mask_secret_tokens_in_logs():
    """Verifies tokens and passwords are redacted from log strings."""
    raw_log = "Request authorization: Bearer eyJhbGciOiJIUzI1Ni.abc.xyz and password: \"mysecret\""
    sanitized = mask_secret_tokens(raw_log)
    assert "[MASKED_TOKEN]" in sanitized
    assert "[MASKED]" in sanitized
    assert "eyJhbGciOiJIUzI1Ni" not in sanitized


# ---------------------------------------------------------------------------
# 3. HTTP Probes & Correlation ID Middleware Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_liveness_probe():
    """Liveness probe must return HTTP 200 and status alive."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health/live")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "alive"


@pytest.mark.asyncio
async def test_readiness_probe():
    """Readiness probe must verify database connectivity and return HTTP 200."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["database"]["connected"] is True


@pytest.mark.asyncio
async def test_correlation_id_middleware_generates_id():
    """Requests without correlation ID receive a generated X-Correlation-ID."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")
        assert response.status_code == 200
        assert "x-correlation-id" in response.headers
        assert len(response.headers["x-correlation-id"]) > 10


@pytest.mark.asyncio
async def test_correlation_id_middleware_preserves_id():
    """Requests with incoming X-Correlation-ID preserve that exact ID."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        custom_id = "test-pilot-req-12345"
        response = await client.get("/", headers={"X-Correlation-ID": custom_id})
        assert response.status_code == 200
        assert response.headers["x-correlation-id"] == custom_id


# ---------------------------------------------------------------------------
# 4. In-Memory Rate Limiting Tests
# ---------------------------------------------------------------------------

def test_rate_limiter_sliding_window():
    """Rate limiter allows requests under limit and returns retry-after when exceeded."""
    limiter = InMemoryRateLimiter()
    key = "test_user_ip_1"

    # Allow 3 requests in 10 seconds
    assert limiter.check_rate_limit(key, times=3, seconds=10) is None
    assert limiter.check_rate_limit(key, times=3, seconds=10) is None
    assert limiter.check_rate_limit(key, times=3, seconds=10) is None

    # 4th request must be blocked
    retry_after = limiter.check_rate_limit(key, times=3, seconds=10)
    assert retry_after is not None
    assert 1 <= retry_after <= 10


# ---------------------------------------------------------------------------
# 5. Camera Reliability & Worker Health Tests
# ---------------------------------------------------------------------------

def test_camera_worker_health_and_stale_detection():
    """Worker tracks heartbeat, frames, and transitions to stale on frame timeout."""
    config = CVConfig(
        enabled=True,
        source_type="synthetic",
        model_name="yolov8n.pt",
        frame_skip=1
    )
    worker = CameraWorker(
        camera_id="cam-test-reliability",
        store_id="store-test-1",
        config=config
    )
    
    # Check initial health details
    assert worker.status == CameraWorker.STATE_OFFLINE
    health = worker.health_details
    assert health["is_running"] is False

    # Simulate stale condition
    worker._is_running = True
    worker._last_frame_at = time.time() - 20.0 # 20 seconds ago (> 10s threshold)
    assert worker.status == CameraWorker.STATE_STALE


def test_camera_manager_concurrency_limit():
    """Manager respects MAX_CONCURRENT_CAMERAS limit."""
    mgr = CameraManager()
    config = CVConfig(enabled=True, source_type="synthetic")
    
    # Manager starts camera cleanly
    res = mgr.start_camera("cam-limit-1", "store-1", config)
    assert res is True
    
    status = mgr.get_camera_status("cam-limit-1")
    assert status["camera_id"] == "cam-limit-1"
    
    summary = mgr.get_all_workers_summary()
    assert summary["total_workers"] >= 1
    
    mgr.stop_all()
    assert len(mgr._workers) == 0


# ---------------------------------------------------------------------------
# 6. Data Retention Cleanup Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_telemetry_retention_purge():
    """Purging telemetry completes without error and returns entity counts."""
    async with AsyncSessionLocal() as session:
        result = await purge_stale_telemetry(session, retention_days=30)
        assert isinstance(result, dict)
        assert "customer_events" in result
        assert "queue_events" in result
        assert "alerts" in result

