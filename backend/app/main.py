from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base, AsyncSessionLocal
from app.core.logging import setup_logging
from app.core.middleware import CorrelationIdMiddleware
from app.services.demo.simulator import seed_demo_database

# Initialize Safe Structured Logging
setup_logging()

# Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.action_center import router as action_center_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.sales import router as sales_router
from app.api.v1.forecasting import router as forecasting_router
from app.api.v1.staff import router as staff_router
from app.api.v1.iot import router as iot_router
from app.api.v1.loss_safety import router as safety_router
from app.api.v1.ai_chat import router as ai_chat_router
from app.api.v1.stores import router as stores_router
from app.api.v1.organizations import router as orgs_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.system_health import router as health_router
from app.api.v1.reports import router as reports_router
from app.api.v1.cameras import router as cameras_router
from app.api.v1.intelligence import router as intelligence_router
from app.api.v1.pos import router as pos_router
from app.api.v1.pilot import router as pilot_router
from app.api.v1.admin import router as admin_router
from app.api.v1.websocket import router as ws_router
from app.cv.manager import camera_manager

def _run_migrations(connection):
    # Safe SQLite column migrations for Sales table
    for col_def in [
        "ALTER TABLE sales ADD COLUMN external_transaction_id VARCHAR(100)",
        "ALTER TABLE sales ADD COLUMN is_demo BOOLEAN DEFAULT 1"
    ]:
        try:
            connection.exec_driver_sql(col_def)
        except Exception:
            pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB schemas
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_run_migrations)
    
    # Auto-seed realistic demo scenario for ABC Supermarket if DEMO_MODE is active
    if settings.DEMO_MODE:
        async with AsyncSessionLocal() as session:
            await seed_demo_database(session)
        
    yield
    # Cleanup camera workers and CV hardware on shutdown
    camera_manager.stop_all()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Retail AI — AI Operating System for Physical Retail. Observe -> Understand -> Predict -> Recommend -> Act -> Measure -> Improve.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Correlation ID Middleware (First in chain)
app.add_middleware(CorrelationIdMiddleware)

# CORS
cors_origins = settings.BACKEND_CORS_ORIGINS if isinstance(settings.BACKEND_CORS_ORIGINS, list) else [settings.BACKEND_CORS_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root Probes and System Health Routers
app.include_router(health_router)

# Include API v1 Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(dashboard_router, prefix=settings.API_V1_STR)
app.include_router(action_center_router, prefix=settings.API_V1_STR)
app.include_router(analytics_router, prefix=settings.API_V1_STR)
app.include_router(inventory_router, prefix=settings.API_V1_STR)
app.include_router(sales_router, prefix=settings.API_V1_STR)
app.include_router(forecasting_router, prefix=settings.API_V1_STR)
app.include_router(staff_router, prefix=settings.API_V1_STR)
app.include_router(iot_router, prefix=settings.API_V1_STR)
app.include_router(safety_router, prefix=settings.API_V1_STR)
app.include_router(ai_chat_router, prefix=settings.API_V1_STR)
app.include_router(stores_router, prefix=settings.API_V1_STR)
app.include_router(orgs_router, prefix=settings.API_V1_STR)
app.include_router(integrations_router, prefix=settings.API_V1_STR)
app.include_router(reports_router, prefix=settings.API_V1_STR)
app.include_router(cameras_router, prefix=settings.API_V1_STR)
app.include_router(intelligence_router, prefix=settings.API_V1_STR)
app.include_router(pos_router, prefix=settings.API_V1_STR)
app.include_router(pilot_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(ws_router)

@app.get("/")
async def root():
    return {
        "platform": "Retail AI - AI Operating System for Physical Retail",
        "status": "operational",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
        "demo_mode": settings.DEMO_MODE,
        "docs_url": "/docs"
    }
