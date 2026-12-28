# app/api/v1/endpoints/homework.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user, get_teacher
from app.models.all_models import Homework, User, Student
from app.schemas.schemas import (
    HomeworkCreate, HomeworkUpdate, HomeworkResponse, MessageResponse
)

router = APIRouter()

# ── POST /homework — teacher posts homework ───────────────────
@router.post("/", response_model=HomeworkResponse, status_code=201,
             summary="Post homework for a class (teacher)")
async def create_homework(
    body: HomeworkCreate,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    hw = Homework(**body.model_dump(), posted_by=current_user.id)
    db.add(hw)
    await db.commit()
    await db.refresh(hw)
    return hw

# ── GET /homework — list homework ─────────────────────────────
@router.get("/", response_model=List[HomeworkResponse], summary="List homework")
async def list_homework(
    class_id: Optional[str] = Query(None),
    subject_id: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(True),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Homework)
    # Student: get homework for their class
    if current_user.role == "student":
        student = await db.scalar(select(Student).where(Student.user_id == current_user.id))
        if student:
            query = query.where(Homework.class_id == student.class_id)
    elif class_id:
        query = query.where(Homework.class_id == class_id)

    if subject_id:
        query = query.where(Homework.subject_id == subject_id)
    if is_active is not None:
        query = query.where(Homework.is_active == is_active)

    query = query.order_by(Homework.created_at.desc()).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /homework/{homework_id} ───────────────────────────────
@router.get("/{homework_id}", response_model=HomeworkResponse, summary="Get homework by ID")
async def get_homework(
    homework_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Homework).where(Homework.id == homework_id))
    hw = result.scalar_one_or_none()
    if not hw:
        raise HTTPException(status_code=404, detail="Homework not found")
    return hw

# ── PUT /homework/{homework_id} ───────────────────────────────
@router.put("/{homework_id}", response_model=HomeworkResponse, summary="Update homework")
async def update_homework(
    homework_id: str,
    body: HomeworkUpdate,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Homework).where(Homework.id == homework_id))
    hw = result.scalar_one_or_none()
    if not hw:
        raise HTTPException(status_code=404, detail="Homework not found")
    # Only the teacher who posted it or admin can edit
    if current_user.role == "teacher" and hw.posted_by != current_user.id:
        raise HTTPException(status_code=403, detail="Can only edit your own homework")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(hw, field, value)
    await db.commit()
    await db.refresh(hw)
    return hw

# ── DELETE /homework/{homework_id} ────────────────────────────
@router.delete("/{homework_id}", response_model=MessageResponse, summary="Delete homework")
async def delete_homework(
    homework_id: str,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Homework).where(Homework.id == homework_id))
    hw = result.scalar_one_or_none()
    if not hw:
        raise HTTPException(status_code=404, detail="Homework not found")
    if current_user.role == "teacher" and hw.posted_by != current_user.id:
        raise HTTPException(status_code=403, detail="Can only delete your own homework")
    await db.delete(hw)
    await db.commit()
    return MessageResponse(message="Homework deleted")

# ── GET /homework/class/{class_id}/upcoming — upcoming due dates
@router.get("/class/{class_id}/upcoming", summary="Get upcoming homework due this week")
async def get_upcoming_homework(
    class_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date, timedelta
    today = str(date.today())
    week_end = str(date.today() + timedelta(days=7))
    result = await db.execute(
        select(Homework).where(
            and_(
                Homework.class_id == class_id,
                Homework.is_active == True,
                Homework.due_date >= today,
                Homework.due_date <= week_end,
            )
        ).order_by(Homework.due_date)
    )
    hws = result.scalars().all()
    return {
        "class_id": class_id,
        "from": today,
        "to": week_end,
        "count": len(hws),
        "homework": [
            {"id": h.id, "title": h.title, "due_date": h.due_date, "subject_id": h.subject_id}
            for h in hws
        ],
    }
