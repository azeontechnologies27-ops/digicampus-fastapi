# app/api/v1/endpoints/students.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user, get_admin, get_teacher
from app.models.all_models import Student, User, Attendance, FeeRecord
from app.schemas.schemas import (
    StudentCreate, StudentUpdate, StudentResponse, MessageResponse
)

router = APIRouter()

# ── POST /students ────────────────────────────────────────────
@router.post("/", response_model=StudentResponse, status_code=201,
             summary="Create/enroll a new student")
async def create_student(
    body: StudentCreate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    # Check roll number uniqueness in that class
    existing = await db.scalar(
        select(Student).where(
            Student.class_id == body.class_id,
            Student.roll_number == body.roll_number,
            Student.is_active == True,
        )
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Roll number {body.roll_number} already exists in this class"
        )
    student = Student(**body.model_dump())
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student

# ── GET /students ─────────────────────────────────────────────
@router.get("/", response_model=List[StudentResponse], summary="List students")
async def list_students(
    school_id: Optional[str] = Query(None),
    class_id: Optional[str] = Query(None),
    parent_id: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(True),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Student)
    # Parent can only view their own children
    if current_user.role == "parent":
        query = query.where(Student.parent_id == current_user.id)
    else:
        if school_id:
            query = query.where(Student.school_id == school_id)
        if class_id:
            query = query.where(Student.class_id == class_id)
        if parent_id:
            query = query.where(Student.parent_id == parent_id)
    if is_active is not None:
        query = query.where(Student.is_active == is_active)
    query = query.order_by(Student.roll_number).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /students/{student_id} ────────────────────────────────
@router.get("/{student_id}", response_model=StudentResponse, summary="Get student by ID")
async def get_student(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    # Parent can only view their own child
    if current_user.role == "parent" and student.parent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return student

# ── PUT /students/{student_id} ────────────────────────────────
@router.put("/{student_id}", response_model=StudentResponse, summary="Update student")
async def update_student(
    student_id: str,
    body: StudentUpdate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(student, field, value)
    await db.commit()
    await db.refresh(student)
    return student

# ── DELETE /students/{student_id} — soft delete ──────────────
@router.delete("/{student_id}", response_model=MessageResponse, summary="Deactivate student")
async def delete_student(
    student_id: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    student.is_active = False
    await db.commit()
    return MessageResponse(message=f"Student '{student.name}' deactivated")

# ── GET /students/{student_id}/profile — full profile ─────────
@router.get("/{student_id}/profile", summary="Get complete student profile with stats")
async def get_student_profile(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if current_user.role == "parent" and student.parent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Attendance stats
    att_result = await db.execute(
        select(Attendance).where(Attendance.student_id == student_id)
    )
    att_records = att_result.scalars().all()
    total = len(att_records)
    present = sum(1 for a in att_records if a.status in ("present", "late", "half_day"))
    att_pct = round(present / total * 100, 1) if total else 0

    # Fee stats
    fee_result = await db.execute(
        select(FeeRecord).where(FeeRecord.student_id == student_id)
    )
    fee_records = fee_result.scalars().all()
    total_due  = sum(float(f.amount) for f in fee_records if f.status in ("pending", "overdue"))
    total_paid = sum(float(f.paid_amount or 0) for f in fee_records if f.status == "paid")

    return {
        "student": {
            "id": student.id, "name": student.name, "roll_number": student.roll_number,
            "class_id": student.class_id, "school_id": student.school_id,
            "gender": student.gender, "date_of_birth": student.date_of_birth,
        },
        "attendance": {
            "total_days": total, "present_days": present,
            "absent_days": total - present, "percentage": att_pct,
        },
        "fees": {
            "total_due": total_due, "total_paid": total_paid,
            "pending_records": sum(1 for f in fee_records if f.status == "pending"),
        },
    }
