# app/api/v1/endpoints/classes.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user, get_admin, get_teacher
from app.models.all_models import Class, Subject, Student, User
from app.schemas.schemas import (
    ClassCreate, ClassUpdate, ClassResponse,
    SubjectCreate, SubjectUpdate, SubjectResponse,
    MessageResponse
)

router = APIRouter()

# ════════════════════════════════════════════
# CLASSES
# ════════════════════════════════════════════

# ── POST /classes ─────────────────────────────────────────────
@router.post("/", response_model=ClassResponse, status_code=201, summary="Create a class")
async def create_class(
    body: ClassCreate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    # Check for duplicate grade+section in same school+year
    existing = await db.scalar(
        select(Class).where(
            Class.school_id == body.school_id,
            Class.grade == body.grade,
            Class.section == body.section,
            Class.academic_year == body.academic_year,
        )
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Class {body.grade}-{body.section} already exists for {body.academic_year}"
        )
    new_class = Class(**body.model_dump())
    db.add(new_class)
    await db.commit()
    await db.refresh(new_class)
    return new_class

# ── GET /classes ──────────────────────────────────────────────
@router.get("/", response_model=List[ClassResponse], summary="List classes")
async def list_classes(
    school_id: Optional[str] = Query(None),
    grade: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Class)
    if current_user.role == "school_admin" and current_user.school_id:
        query = query.where(Class.school_id == current_user.school_id)
    elif school_id:
        query = query.where(Class.school_id == school_id)
    if grade:
        query = query.where(Class.grade == grade)
    if academic_year:
        query = query.where(Class.academic_year == academic_year)
    query = query.order_by(Class.grade, Class.section).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /classes/{class_id} ───────────────────────────────────
@router.get("/{class_id}", response_model=ClassResponse, summary="Get class by ID")
async def get_class(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Class).where(Class.id == class_id))
    cls = result.scalar_one_or_none()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    return cls

# ── PUT /classes/{class_id} ───────────────────────────────────
@router.put("/{class_id}", response_model=ClassResponse, summary="Update class")
async def update_class(
    class_id: str,
    body: ClassUpdate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Class).where(Class.id == class_id))
    cls = result.scalar_one_or_none()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(cls, field, value)
    await db.commit()
    await db.refresh(cls)
    return cls

# ── DELETE /classes/{class_id} ────────────────────────────────
@router.delete("/{class_id}", response_model=MessageResponse, summary="Delete class")
async def delete_class(
    class_id: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Class).where(Class.id == class_id))
    cls = result.scalar_one_or_none()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    # Check no students
    student_count = await db.scalar(
        select(Student).where(Student.class_id == class_id, Student.is_active == True)
    )
    if student_count:
        raise HTTPException(status_code=400, detail="Cannot delete class with active students")
    await db.delete(cls)
    await db.commit()
    return MessageResponse(message="Class deleted")

# ── GET /classes/{class_id}/students ─────────────────────────
@router.get("/{class_id}/students", summary="Get all students in a class")
async def get_class_students(
    class_id: str,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Student).where(Student.class_id == class_id, Student.is_active == True)
        .order_by(Student.roll_number)
    )
    students = result.scalars().all()
    return [
        {
            "id": s.id, "name": s.name, "roll_number": s.roll_number,
            "parent_id": s.parent_id, "gender": s.gender
        }
        for s in students
    ]

# ════════════════════════════════════════════
# SUBJECTS (nested under classes logically)
# ════════════════════════════════════════════

# ── POST /classes/subjects ────────────────────────────────────
@router.post("/subjects/", response_model=SubjectResponse, status_code=201,
             summary="Create a subject")
async def create_subject(
    body: SubjectCreate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    subject = Subject(**body.model_dump())
    db.add(subject)
    await db.commit()
    await db.refresh(subject)
    return subject

# ── GET /classes/{class_id}/subjects ─────────────────────────
@router.get("/{class_id}/subjects", response_model=List[SubjectResponse],
            summary="List subjects for a class")
async def list_subjects(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Subject).where(Subject.class_id == class_id).order_by(Subject.name)
    )
    return result.scalars().all()

# ── PUT /classes/subjects/{subject_id} ───────────────────────
@router.put("/subjects/{subject_id}", response_model=SubjectResponse,
            summary="Update a subject")
async def update_subject(
    subject_id: str,
    body: SubjectUpdate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(subject, field, value)
    await db.commit()
    await db.refresh(subject)
    return subject

# ── DELETE /classes/subjects/{subject_id} ────────────────────
@router.delete("/subjects/{subject_id}", response_model=MessageResponse,
               summary="Delete a subject")
async def delete_subject(
    subject_id: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    await db.delete(subject)
    await db.commit()
    return MessageResponse(message="Subject deleted")
