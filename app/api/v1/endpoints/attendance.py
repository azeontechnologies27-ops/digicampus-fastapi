# app/api/v1/endpoints/attendance.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from typing import List, Optional
from datetime import date

from app.core.database import get_db
from app.core.security import get_current_user, get_teacher
from app.models.all_models import Attendance, Student, User
from app.schemas.schemas import (
    BulkAttendanceRequest, AttendanceUpdateRequest,
    AttendanceResponse, MessageResponse
)

router = APIRouter()

# ── POST /attendance — teacher bulk marks whole class ─────────
@router.post("/", status_code=201, summary="Mark attendance for entire class (teacher)")
async def mark_attendance(
    body: BulkAttendanceRequest,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    # Validate date not in future
    try:
        att_date = date.fromisoformat(body.date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    if att_date > date.today():
        raise HTTPException(status_code=400, detail="Cannot mark attendance for a future date")

    created_count = 0
    updated_count = 0

    for item in body.attendance:
        existing = await db.scalar(
            select(Attendance).where(
                and_(Attendance.student_id == item.student_id, Attendance.date == body.date)
            )
        )
        if existing:
            existing.status    = item.status
            existing.remarks   = item.remarks
            existing.marked_by = current_user.id
            updated_count += 1
        else:
            db.add(Attendance(
                student_id=item.student_id,
                class_id=body.class_id,
                marked_by=current_user.id,
                date=body.date,
                status=item.status,
                remarks=item.remarks,
            ))
            created_count += 1

    await db.commit()

    # Fire notifications for absent students (non-blocking)
    absent_ids = [a.student_id for a in body.attendance if a.status == "absent"]
    if absent_ids:
        from app.services.notification_service import send_attendance_notification
        try:
            await send_attendance_notification(db, absent_ids, body.date)
        except Exception:
            pass  # Never block attendance save because of notification failure

    return {
        "message": "Attendance saved",
        "date": body.date,
        "created": created_count,
        "updated": updated_count,
        "absent_notified": len(absent_ids),
    }

# ── GET /attendance — get attendance for a class + date ───────
@router.get("/", response_model=List[AttendanceResponse],
            summary="Get class attendance for a date")
async def get_class_attendance(
    class_id: str = Query(...),
    date: str = Query(..., description="YYYY-MM-DD"),
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Attendance)
        .where(and_(Attendance.class_id == class_id, Attendance.date == date))
        .order_by(Attendance.created_at)
    )
    return result.scalars().all()

# ── GET /attendance/student/{student_id} — student's attendance
@router.get("/student/{student_id}", summary="Get attendance summary for one student")
async def get_student_attendance(
    student_id: str,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2020),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Parents can only view their own child
    if current_user.role == "parent":
        student = await db.scalar(select(Student).where(Student.id == student_id))
        if not student or student.parent_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    query = select(Attendance).where(Attendance.student_id == student_id)
    if month and year:
        prefix = f"{year}-{month:02d}"
        query  = query.where(Attendance.date.like(f"{prefix}%"))
    query = query.order_by(Attendance.date.desc())
    result = await db.execute(query)
    records = result.scalars().all()

    total   = len(records)
    present = sum(1 for r in records if r.status in ("present", "late", "half_day"))
    absent  = sum(1 for r in records if r.status == "absent")
    late    = sum(1 for r in records if r.status == "late")
    pct     = round(present / total * 100, 1) if total else 0.0

    return {
        "student_id": student_id,
        "total_days": total,
        "present_days": present,
        "absent_days": absent,
        "late_days": late,
        "attendance_percentage": pct,
        "records": [
            {"id": r.id, "date": r.date, "status": r.status, "remarks": r.remarks}
            for r in records
        ],
    }

# ── GET /attendance/summary/{class_id} — class today summary ──
@router.get("/summary/{class_id}", summary="Get today's attendance summary for a class")
async def get_class_summary(
    class_id: str,
    date: Optional[str] = Query(None, description="YYYY-MM-DD, defaults to today"),
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    target_date = date or str(date.today())
    result = await db.execute(
        select(Attendance)
        .where(and_(Attendance.class_id == class_id, Attendance.date == target_date))
    )
    records = result.scalars().all()
    total_students = await db.scalar(
        select(func.count(Student.id))
        .where(Student.class_id == class_id, Student.is_active == True)
    )
    present = sum(1 for r in records if r.status in ("present", "late", "half_day"))
    absent  = sum(1 for r in records if r.status == "absent")
    return {
        "class_id": class_id,
        "date": target_date,
        "total_students": total_students or 0,
        "marked": len(records),
        "present": present,
        "absent": absent,
        "not_marked_yet": (total_students or 0) - len(records),
    }

# ── PATCH /attendance/{attendance_id} — update single record ──
@router.patch("/{attendance_id}", response_model=AttendanceResponse,
              summary="Update a single attendance record")
async def update_attendance(
    attendance_id: str,
    body: AttendanceUpdateRequest,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Attendance).where(Attendance.id == attendance_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    record.status  = body.status
    record.remarks = body.remarks
    await db.commit()
    await db.refresh(record)
    return record
