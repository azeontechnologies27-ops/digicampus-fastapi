# app/api/v1/endpoints/users.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.core.database import get_db
from app.core.security import (
    get_current_user, get_admin, hash_password
)
from app.models.all_models import User
from app.schemas.schemas import (
    UserCreate, UserUpdate, UserResponse, MessageResponse
)

router = APIRouter()

# ── POST /users — create user ─────────────────────────────────
@router.post("/", response_model=UserResponse, status_code=201, summary="Create a new user")
async def create_user(
    body: UserCreate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    # Check phone uniqueness
    existing = await db.scalar(select(User).where(User.phone == body.phone))
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")

    user = User(
        school_id=body.school_id,
        name=body.name,
        phone=body.phone,
        email=body.email,
        password_hash=hash_password(body.password),
        role=body.role,
        language=body.language,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

# ── GET /users — list users ───────────────────────────────────
@router.get("/", response_model=List[UserResponse], summary="List users")
async def list_users(
    school_id: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(User)
    # Restrict school_admins to their own school
    if current_user.role == "school_admin" and current_user.school_id:
        query = query.where(User.school_id == current_user.school_id)
    elif school_id:
        query = query.where(User.school_id == school_id)
    if role:
        query = query.where(User.role == role)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /users/{user_id} — get one user ──────────────────────
@router.get("/{user_id}", response_model=UserResponse, summary="Get user by ID")
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Users can only view themselves unless admin
    if current_user.role not in ("super_admin", "school_admin") and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# ── PUT /users/{user_id} — update user ───────────────────────
@router.put("/{user_id}", response_model=UserResponse, summary="Update user")
async def update_user(
    user_id: str,
    body: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in ("super_admin", "school_admin") and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user

# ── DELETE /users/{user_id} — deactivate user ────────────────
@router.delete("/{user_id}", response_model=MessageResponse, summary="Deactivate user")
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")
    user.is_active = False
    await db.commit()
    return MessageResponse(message=f"User '{user.name}' deactivated")

# ── POST /users/{user_id}/reset-password — admin resets pw ───
@router.post("/{user_id}/reset-password", response_model=MessageResponse,
             summary="Admin resets a user password")
async def reset_password(
    user_id: str,
    new_password: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        user.password_hash = hash_password(new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await db.commit()
    return MessageResponse(message="Password reset successfully")

# ── PATCH /users/{user_id}/fcm-token — update device token ───
@router.patch("/{user_id}/fcm-token", response_model=MessageResponse,
              summary="Update FCM push notification token")
async def update_fcm_token(
    user_id: str,
    fcm_token: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Can only update own FCM token")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.fcm_token = fcm_token
    await db.commit()
    return MessageResponse(message="FCM token updated")
