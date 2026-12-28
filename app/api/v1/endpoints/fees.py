# app/api/v1/endpoints/fees.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from datetime import date

from app.core.database import get_db
from app.core.security import get_current_user, get_admin
from app.models.all_models import FeeRecord, Student, User
from app.schemas.schemas import (
    FeeCreate, FeeMarkPaid, FeeUpdate, FeeResponse, MessageResponse
)

router = APIRouter()

# ── POST /fees — admin creates fee record ─────────────────────
@router.post("/", response_model=FeeResponse, status_code=201,
             summary="Create a fee record for a student (admin)")
async def create_fee(
    body: FeeCreate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    student = await db.scalar(select(Student).where(Student.id == body.student_id))
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    fee = FeeRecord(
        student_id=body.student_id,
        school_id=student.school_id,
        fee_type=body.fee_type,
        amount=body.amount,
        due_date=body.due_date,
        status="pending",
        term=body.term,
        remarks=body.remarks,
        created_by=current_user.id,
    )
    db.add(fee)
    await db.commit()
    await db.refresh(fee)
    return fee

# ── POST /fees/bulk — create fees for entire class at once ────
@router.post("/bulk", status_code=201, summary="Create fee records for all students in a class")
async def create_bulk_fees(
    class_id: str,
    fee_type: str,
    amount: float,
    due_date: str,
    term: Optional[str] = None,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    students = (await db.execute(
        select(Student).where(Student.class_id == class_id, Student.is_active == True)
    )).scalars().all()
    if not students:
        raise HTTPException(status_code=404, detail="No active students in this class")

    created = 0
    for student in students:
        db.add(FeeRecord(
            student_id=student.id,
            school_id=student.school_id,
            fee_type=fee_type,
            amount=amount,
            due_date=due_date,
            status="pending",
            term=term,
            created_by=current_user.id,
        ))
        created += 1
    await db.commit()
    return {"message": f"Created {created} fee records", "class_id": class_id, "amount": amount}

# ── GET /fees — list fees ─────────────────────────────────────
@router.get("/", response_model=List[FeeResponse], summary="List fee records")
async def list_fees(
    school_id: Optional[str] = Query(None),
    student_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    fee_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(FeeRecord)
    if current_user.role == "parent":
        # Parent sees only their children's fees
        students = (await db.execute(
            select(Student.id).where(Student.parent_id == current_user.id)
        )).scalars().all()
        query = query.where(FeeRecord.student_id.in_(students))
    else:
        if school_id:
            query = query.where(FeeRecord.school_id == school_id)
        if student_id:
            query = query.where(FeeRecord.student_id == student_id)
    if status:
        query = query.where(FeeRecord.status == status)
    if fee_type:
        query = query.where(FeeRecord.fee_type == fee_type)
    query = query.order_by(FeeRecord.due_date.desc()).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /fees/student/{student_id} — student fee summary ──────
@router.get("/student/{student_id}", summary="Get fee summary for one student")
async def get_student_fees(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "parent":
        student = await db.scalar(select(Student).where(Student.id == student_id))
        if not student or student.parent_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

    result = await db.execute(
        select(FeeRecord).where(FeeRecord.student_id == student_id)
        .order_by(FeeRecord.due_date.desc())
    )
    fees = result.scalars().all()
    total_due  = sum(float(f.amount) for f in fees if f.status in ("pending", "overdue"))
    total_paid = sum(float(f.paid_amount or 0) for f in fees if f.status == "paid")
    overdue    = [f for f in fees if f.status == "pending" and f.due_date < str(date.today())]

    return {
        "student_id": student_id,
        "total_due": total_due,
        "total_paid": total_paid,
        "overdue_count": len(overdue),
        "records": [
            {
                "id": f.id, "fee_type": f.fee_type, "amount": float(f.amount),
                "due_date": f.due_date, "paid_date": f.paid_date,
                "status": f.status, "term": f.term
            }
            for f in fees
        ],
    }

# ── GET /fees/overdue — all overdue fees for a school ─────────
@router.get("/overdue", summary="Get all overdue fees for the school")
async def get_overdue_fees(
    school_id: Optional[str] = Query(None),
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    target_school = school_id or current_user.school_id
    today = str(date.today())
    result = await db.execute(
        select(FeeRecord, Student)
        .join(Student, FeeRecord.student_id == Student.id)
        .where(and_(
            FeeRecord.school_id == target_school,
            FeeRecord.status == "pending",
            FeeRecord.due_date < today,
        ))
        .order_by(FeeRecord.due_date)
    )
    rows = result.all()
    return {
        "count": len(rows),
        "total_overdue_amount": sum(float(f.amount) for f, _ in rows),
        "records": [
            {
                "fee_id": f.id, "student_name": s.name,
                "roll_number": s.roll_number, "amount": float(f.amount),
                "due_date": f.due_date, "term": f.term,
                "days_overdue": (date.today() - date.fromisoformat(f.due_date)).days,
            }
            for f, s in rows
        ],
    }

# ── GET /fees/{fee_id} ────────────────────────────────────────
@router.get("/{fee_id}", response_model=FeeResponse, summary="Get fee record by ID")
async def get_fee(
    fee_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FeeRecord).where(FeeRecord.id == fee_id))
    fee = result.scalar_one_or_none()
    if not fee:
        raise HTTPException(status_code=404, detail="Fee record not found")
    return fee

# ── PATCH /fees/{fee_id}/pay — mark fee as paid ───────────────
@router.patch("/{fee_id}/pay", response_model=FeeResponse,
              summary="Mark a fee as paid")
async def mark_fee_paid(
    fee_id: str,
    body: FeeMarkPaid,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FeeRecord).where(FeeRecord.id == fee_id))
    fee = result.scalar_one_or_none()
    if not fee:
        raise HTTPException(status_code=404, detail="Fee record not found")
    if fee.status == "paid":
        raise HTTPException(status_code=400, detail="Fee already marked as paid")
    fee.status      = "paid"
    fee.paid_amount = body.paid_amount
    fee.paid_date   = body.paid_date or str(date.today())
    await db.commit()
    await db.refresh(fee)
    return fee

# ── PUT /fees/{fee_id} — update fee record ────────────────────
@router.put("/{fee_id}", response_model=FeeResponse, summary="Update fee record")
async def update_fee(
    fee_id: str,
    body: FeeUpdate,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FeeRecord).where(FeeRecord.id == fee_id))
    fee = result.scalar_one_or_none()
    if not fee:
        raise HTTPException(status_code=404, detail="Fee record not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(fee, field, value)
    await db.commit()
    await db.refresh(fee)
    return fee

# ── DELETE /fees/{fee_id} — delete fee record ─────────────────
@router.delete("/{fee_id}", response_model=MessageResponse, summary="Delete fee record")
async def delete_fee(
    fee_id: str,
    current_user: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FeeRecord).where(FeeRecord.id == fee_id))
    fee = result.scalar_one_or_none()
    if not fee:
        raise HTTPException(status_code=404, detail="Fee record not found")
    await db.delete(fee)
    await db.commit()
    return MessageResponse(message="Fee record deleted")
