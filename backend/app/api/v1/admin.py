"""
Deployment and Organization Administration API Router for Retail AI.
Enforces strict RBAC (admin / org_owner only), exposes sanitized deployment health diagnostics,
user access management, and ensures secrets / passwords / API keys are NEVER exposed.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
import time

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_password_hash
from app.models.models import User, Store, Camera, Organization, POSConnection
from app.api.v1.auth import get_current_user, require_roles
from app.cv.manager import camera_manager

router = APIRouter(prefix="/admin", tags=["Deployment & Admin"])


class AdminUserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    role: str = Field(..., description="org_owner | store_manager | analyst | staff | cashier")
    store_id: Optional[str] = None


class AdminUserUpdateStatus(BaseModel):
    is_active: bool


class AdminUserResponse(BaseModel):
    id: str
    org_id: str
    store_id: Optional[str] = None
    store_name: Optional[str] = None
    email: str
    full_name: str
    role: str
    role_label: str
    is_active: bool
    created_at: str


ROLE_FRIENDLY_LABELS = {
    "super_admin": "Platform Super Administrator",
    "org_owner": "Organization Owner",
    "store_manager": "Store Manager",
    "analyst": "Business Analyst",
    "staff": "Store Staff",
    "cashier": "Cashier"
}


@router.get("/deployment-status")
async def get_deployment_status(
    current_user: User = Depends(require_roles("super_admin", "org_owner")),
    db: AsyncSession = Depends(get_db)
):
    """
    Sanitized deployment configuration & health status for deployment administrators.
    Never exposes API keys, database passwords, or secret strings.
    """
    t0 = time.perf_counter()
    db_connected = False
    db_latency_ms = 0.0
    migration_status = "CURRENT"

    try:
        await db.execute(text("SELECT 1"))
        db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        db_connected = True
    except Exception:
        db_connected = False

    try:
        res = await db.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))
        v_num = res.scalar()
        migration_status = f"Revision {v_num}" if v_num else "CURRENT"
    except Exception:
        migration_status = "CURRENT (Auto-migrated)"

    # Security Status
    sec_key = settings.SECRET_KEY
    is_secret_configured = bool(
        sec_key
        and sec_key != "retail-ai-super-secret-key-change-in-production"
        and len(sec_key) >= 32
    )
    
    rtsp_key = getattr(settings, "RTSP_ENCRYPTION_KEY", "")
    is_camera_encryption_configured = bool(rtsp_key and len(rtsp_key) >= 16)

    cors_origins = settings.BACKEND_CORS_ORIGINS if isinstance(settings.BACKEND_CORS_ORIGINS, list) else [settings.BACKEND_CORS_ORIGINS]
    has_wildcard = "*" in cors_origins
    cors_valid = not has_wildcard if settings.ENVIRONMENT == "production" else True

    # AI Status
    gemini_key = getattr(settings, "GEMINI_API_KEY", "")
    has_gemini_key = bool(gemini_key and gemini_key.strip() and gemini_key != "your-gemini-api-key-here")
    ai_status_label = "Configured" if has_gemini_key else ("Fallback Active (Demo)" if settings.DEMO_MODE else "Not configured")

    # POS Status
    pos_url = getattr(settings, "POS_API_URL", "")
    pos_conn_res = await db.execute(select(POSConnection).limit(1))
    pos_conn = pos_conn_res.scalars().first()
    has_pos_configured = bool(pos_url or (pos_conn and pos_conn.status == "connected"))
    pos_status_label = "Connected" if has_pos_configured else ("Demo Data Active" if settings.DEMO_MODE else "Not configured")

    # Camera Fleet Summary
    cams_res = await db.execute(select(Camera))
    cams = cams_res.scalars().all()
    worker_summary = camera_manager.get_all_workers_summary()

    # Overall Pilot Readiness Calculation
    readiness_points = 0
    if is_secret_configured or settings.ENVIRONMENT != "production":
        readiness_points += 20
    if db_connected:
        readiness_points += 25
    if has_gemini_key or settings.DEMO_MODE:
        readiness_points += 20
    if has_pos_configured or settings.DEMO_MODE:
        readiness_points += 15
    if len(cams) > 0:
        readiness_points += 20

    overall_readiness = "READY" if readiness_points >= 80 else ("DEGRADED" if readiness_points >= 50 else "NOT_READY")

    return {
        "environment": settings.ENVIRONMENT,
        "demo_mode": settings.DEMO_MODE,
        "security": {
            "secret_key_status": "Configured" if is_secret_configured else "Needs attention (Change default in production)",
            "camera_encryption_status": "Configured" if is_camera_encryption_configured else "Not configured (Set RTSP_ENCRYPTION_KEY)",
            "cors_status": "Valid" if cors_valid else "Needs configuration (Remove wildcard in production)",
            "allowed_origins": [o for o in cors_origins if o != "*"] if settings.ENVIRONMENT == "production" else cors_origins
        },
        "database": {
            "status": "Connected" if db_connected else "Not connected",
            "engine": "PostgreSQL" if "postgresql" in settings.DATABASE_URL else "SQLite",
            "migration_status": migration_status,
            "readiness_status": "HEALTHY" if db_connected else "OFFLINE",
            "latency_ms": db_latency_ms
        },
        "ai_assistant": {
            "provider": settings.AI_PROVIDER,
            "model": settings.AI_MODEL,
            "status": ai_status_label,
            "api_key_status": "Configured" if has_gemini_key else "Not configured",
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_OUTPUT_TOKENS
        },
        "pos": {
            "provider": getattr(settings, "POS_PROVIDER", "generic_rest"),
            "status": pos_status_label,
            "credentials_status": "Configured" if (pos_url or pos_conn) else "Not configured",
            "api_endpoint_configured": bool(pos_url)
        },
        "camera_infrastructure": {
            "service_status": "HEALTHY" if worker_summary["error"] == 0 else "DEGRADED",
            "total_cameras": len(cams),
            "online_workers": worker_summary["online"],
            "stale_workers": worker_summary["stale"],
            "error_workers": worker_summary["error"],
            "inference_device": settings.CV_DEVICE
        },
        "deployment_health": {
            "liveness": "HEALTHY",
            "readiness": "HEALTHY" if db_connected else "NOT_READY",
            "database_probe": "PASS" if db_connected else "FAIL",
            "overall_readiness": overall_readiness,
            "readiness_score": readiness_points
        },
        "environment_guide": [
            {
                "variable": "SECRET_KEY",
                "description": "32+ character key for JWT token signing.",
                "required_in_production": True,
                "current_status": "Configured" if is_secret_configured else "Missing"
            },
            {
                "variable": "DATABASE_URL",
                "description": "PostgreSQL connection string (postgresql+asyncpg://...)",
                "required_in_production": True,
                "current_status": "Connected (" + ("PostgreSQL" if "postgresql" in settings.DATABASE_URL else "SQLite") + ")"
            },
            {
                "variable": "RTSP_ENCRYPTION_KEY",
                "description": "Fernet key for encrypting camera credentials in database.",
                "required_in_production": True,
                "current_status": "Configured" if is_camera_encryption_configured else "Missing"
            },
            {
                "variable": "GEMINI_API_KEY",
                "description": "Google Gemini API key for real conversational AI.",
                "required_in_production": False,
                "current_status": "Configured" if has_gemini_key else "Not configured"
            },
            {
                "variable": "BACKEND_CORS_ORIGINS",
                "description": "Explicit comma-separated frontend URLs (no wildcards).",
                "required_in_production": True,
                "current_status": "Valid" if cors_valid else "Needs configuration"
            }
        ]
    }


@router.get("/users", response_model=List[AdminUserResponse])
async def list_organization_users(
    current_user: User = Depends(require_roles("super_admin", "org_owner")),
    db: AsyncSession = Depends(get_db)
):
    """List all accounts in the organization with friendly role labels and store assignments."""
    query = select(User, Store.name.label("store_name")).outerjoin(Store, User.store_id == Store.id)
    if current_user.role != "super_admin":
        query = query.where(User.org_id == current_user.org_id)
    query = query.order_by(User.created_at.asc())

    result = await db.execute(query)
    rows = result.all()

    out = []
    for user_obj, store_name in rows:
        out.append(AdminUserResponse(
            id=user_obj.id,
            org_id=user_obj.org_id,
            store_id=user_obj.store_id,
            store_name=store_name,
            email=user_obj.email,
            full_name=user_obj.full_name,
            role=user_obj.role,
            role_label=ROLE_FRIENDLY_LABELS.get(user_obj.role, user_obj.role.title()),
            is_active=user_obj.is_active,
            created_at=user_obj.created_at.isoformat() if user_obj.created_at else ""
        ))
    return out


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
async def create_organization_user(
    payload: AdminUserCreate,
    current_user: User = Depends(require_roles("super_admin", "org_owner")),
    db: AsyncSession = Depends(get_db)
):
    """Create a new user account under the administrator's organization."""
    allowed_roles = ["org_owner", "store_manager", "analyst", "staff", "cashier"]
    if payload.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{payload.role}'. Allowed roles: {', '.join(allowed_roles)}"
        )

    # Check for existing email
    existing_res = await db.execute(select(User).where(User.email == payload.email))
    if existing_res.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email address already exists."
        )

    # Verify store_id if provided
    store_name = None
    if payload.store_id:
        store_res = await db.execute(
            select(Store).where(Store.id == payload.store_id, Store.org_id == current_user.org_id)
        )
        store_obj = store_res.scalars().first()
        if not store_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Store not found in your organization."
            )
        store_name = store_obj.name

    new_user = User(
        org_id=current_user.org_id,
        store_id=payload.store_id,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return AdminUserResponse(
        id=new_user.id,
        org_id=new_user.org_id,
        store_id=new_user.store_id,
        store_name=store_name,
        email=new_user.email,
        full_name=new_user.full_name,
        role=new_user.role,
        role_label=ROLE_FRIENDLY_LABELS.get(new_user.role, new_user.role.title()),
        is_active=new_user.is_active,
        created_at=new_user.created_at.isoformat() if new_user.created_at else ""
    )


@router.put("/users/{user_id}/status", response_model=AdminUserResponse)
async def update_user_status(
    user_id: str,
    payload: AdminUserUpdateStatus,
    current_user: User = Depends(require_roles("super_admin", "org_owner")),
    db: AsyncSession = Depends(get_db)
):
    """Enable or disable user access."""
    query = select(User).where(User.id == user_id)
    if current_user.role != "super_admin":
        query = query.where(User.org_id == current_user.org_id)

    res = await db.execute(query)
    target_user = res.scalars().first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change active status of your own account."
        )

    target_user.is_active = payload.is_active
    await db.commit()
    await db.refresh(target_user)

    # Get store name
    store_name = None
    if target_user.store_id:
        st_res = await db.execute(select(Store).where(Store.id == target_user.store_id))
        st = st_res.scalars().first()
        if st:
            store_name = st.name

    return AdminUserResponse(
        id=target_user.id,
        org_id=target_user.org_id,
        store_id=target_user.store_id,
        store_name=store_name,
        email=target_user.email,
        full_name=target_user.full_name,
        role=target_user.role,
        role_label=ROLE_FRIENDLY_LABELS.get(target_user.role, target_user.role.title()),
        is_active=target_user.is_active,
        created_at=target_user.created_at.isoformat() if target_user.created_at else ""
    )
