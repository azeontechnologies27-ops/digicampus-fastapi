# app/api/v1/endpoints/schools.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user, get_admin, get_super_admin
from app.models.all_models import School, User, Class, Student
from app.schemas.schemas import (
    SchoolCreate, SchoolUpdate, SchoolResponse, MessageResponse
)

router = APIRouter()

# ── POST /schools — create school ────────────────────────────
@router.post("/", response_model=SchoolResponse, status_code=201,
             summary="Create a new school (super_admin only)")
async def create_school(
    body: SchoolCreate,
    current_user: User = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db),
):
    school = School(**body.model_dump())
    db.add(school)
    await db.commit()
    await db.refresh(school)
    return school

# ── GET /schools — list all schools ──────────────────────────
@router.get("/", response_model=List[SchoolResponse], summary="List all schools")
async def list_schools(
    is_active: Optional[bool] = Query(None),
    city: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(School)
    if is_active is not None:
        query = query.where(School.is_active == is_active)
    if city:
        query = query.where(School.city.ilike(f"%{city}%"))
    # Non-super-admins can only see their own school
    if current_user.role not in ("super_admin",) and current_user.school_id:
        query = query.where(School.id == current_user.school_id)
    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /schools/{school_id} — get one school ─────────────────
@router.get("/{school_id}", response_model=SchoolResponse, summary="Get school by ID")
async def get_school(
    school_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(status_code=404, detail="School not found")
    return school

# ── PUT /schools/{school_id} — update school ──────────────────
@router.put("/{school_id}", response_model=SchoolResponse, summary="Update school details")
async def update_school(
    school_id: str,
    body: SchoolUpdate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(status_code=404, detail="School not found")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(school, field, value)
    await db.commit()
    await db.refresh(school)
    return school

# ── DELETE /schools/{school_id} — soft delete ────────────────
@router.delete("/{school_id}", response_model=MessageResponse, summary="Deactivate school")
async def delete_school(
    school_id: str,
    current_user: User = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(status_code=404, detail="School not found")
    school.is_active = False
    await db.commit()
    return MessageResponse(message=f"School '{school.name}' deactivated")

# ── GET /schools/{school_id}/stats — school dashboard stats ──
@router.get("/{school_id}/stats", summary="Get school statistics")
async def get_school_stats(
    school_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    total_students = await db.scalar(
        select(func.count(Student.id)).where(Student.school_id == school_id, Student.is_active == True)
    )
    total_classes = await db.scalar(
        select(func.count(Class.id)).where(Class.school_id == school_id)
    )
    total_teachers = await db.scalar(
        select(func.count(User.id)).where(
            User.school_id == school_id, User.role == "teacher", User.is_active == True
        )
    )
    total_parents = await db.scalar(
        select(func.count(User.id)).where(
            User.school_id == school_id, User.role == "parent", User.is_active == True
        )
    )
    return {
        "school_id": school_id,
        "total_students": total_students or 0,
        "total_classes": total_classes or 0,
        "total_teachers": total_teachers or 0,
        "total_parents": total_parents or 0,
    }
