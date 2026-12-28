# app/api/v1/endpoints/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.security import (
    verify_password, hash_password,
    create_access_token, create_refresh_token,
    decode_token, get_current_user
)
from app.models.all_models import User
from app.schemas.schemas import (
    LoginRequest, TokenResponse, RefreshRequest,
    ChangePasswordRequest, MessageResponse, UserResponse
)

router = APIRouter()

# ── POST /auth/login ──────────────────────────────────────────
@router.post("/login", response_model=TokenResponse, summary="Login with phone and password")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User).where(User.phone == body.phone, User.is_active == True)
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid phone number or password"
        )

    # Update FCM token and last login
    updates = {"last_login": datetime.now(timezone.utc).isoformat()}
    if body.fcm_token:
        updates["fcm_token"] = body.fcm_token
    await db.execute(update(User).where(User.id == user.id).values(**updates))
    await db.commit()

    return TokenResponse(
        access_token=create_access_token({"sub": user.id, "role": user.role}),
        refresh_token=create_refresh_token(user.id),
        user_id=user.id,
        name=user.name,
        role=user.role,
        school_id=user.school_id,
        language=user.language,
    )

# ── POST /auth/refresh ────────────────────────────────────────
@router.post("/refresh", response_model=TokenResponse, summary="Refresh access token")
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Not a refresh token")

    result = await db.execute(
        select(User).where(User.id == payload["sub"], User.is_active == True)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return TokenResponse(
        access_token=create_access_token({"sub": user.id, "role": user.role}),
        refresh_token=create_refresh_token(user.id),
        user_id=user.id,
        name=user.name,
        role=user.role,
        school_id=user.school_id,
        language=user.language,
    )

# ── GET /auth/me ──────────────────────────────────────────────
@router.get("/me", response_model=UserResponse, summary="Get current logged in user")
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# ── POST /auth/change-password ────────────────────────────────
@router.post("/change-password", response_model=MessageResponse, summary="Change password")
async def change_password(
    body: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(body.old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    await db.execute(
        update(User).where(User.id == current_user.id)
        .values(password_hash=hash_password(body.new_password))
    )
    await db.commit()
    return MessageResponse(message="Password changed successfully")

# ── POST /auth/logout ─────────────────────────────────────────
@router.post("/logout", response_model=MessageResponse, summary="Logout and clear FCM token")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(User).where(User.id == current_user.id).values(fcm_token=None)
    )
    await db.commit()
    return MessageResponse(message="Logged out successfully")
