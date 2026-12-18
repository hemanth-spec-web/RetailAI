from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import settings
from app.core.security import verify_password, create_access_token, decode_access_token, get_password_hash
from app.core.rate_limiter import RateLimit
from app.models.models import User, Organization
from app.schemas.schemas import UserLogin, UserCreate, Token, UserResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

router = APIRouter(prefix="/auth", tags=["Authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)) -> User:
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    return user

def require_roles(*allowed_roles: str):
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles and current_user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted for role '{current_user.role}'"
            )
        return current_user
    return role_checker

async def validate_store_access(store_id: str | None, current_user: User, db: AsyncSession) -> str:
    from app.models.models import Store
    if store_id:
        result = await db.execute(select(Store).where(Store.id == store_id))
        store = result.scalars().first()
        if not store:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
        if current_user.role != "super_admin" and store.org_id != current_user.org_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied: Store belongs to another organization")
        if current_user.role in ["store_manager", "staff"] and current_user.store_id and current_user.store_id != store_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied: User restricted to assigned store")
        return store.id
    
    # Auto-resolve store if not specified in request
    if current_user.store_id:
        return current_user.store_id
    
    # Fallback to first store in user's organization
    query = select(Store)
    if current_user.role != "super_admin":
        query = query.where(Store.org_id == current_user.org_id)
    res = await db.execute(query.limit(1))
    first_store = res.scalars().first()
    if not first_store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active store found for organization")
    return first_store.id


@router.post(
    "/login",
    response_model=Token,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_LOGIN_PER_MIN, seconds=60, scope="auth_login"))]
)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalars().first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    
    token = create_access_token(
        subject=user.id,
        role=user.role,
        org_id=user.org_id,
        store_id=user.store_id
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "org_id": user.org_id,
        "store_id": user.store_id,
        "user_id": user.id,
        "full_name": user.full_name
    }


@router.post(
    "/token",
    response_model=Token,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_LOGIN_PER_MIN, seconds=60, scope="auth_token"))]
)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalars().first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    
    token = create_access_token(
        subject=user.id,
        role=user.role,
        org_id=user.org_id,
        store_id=user.store_id
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "org_id": user.org_id,
        "store_id": user.store_id,
        "user_id": user.id,
        "full_name": user.full_name
    }


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
