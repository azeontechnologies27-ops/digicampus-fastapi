# app/api/v1/endpoints/notifications.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user, get_admin, get_teacher
from app.models.all_models import Notification, User, Student, Class
from app.schemas.schemas import NotificationSend, NotificationResponse, MessageResponse

router = APIRouter()

# ── POST /notifications/send — send to users ─────────────────
@router.post("/send", status_code=201, summary="Send notification to users")
async def send_notification(
    body: NotificationSend,
    current_user: User = Depends(get_teacher),
    db: AsyncSession = Depends(get_db),
):
    target_user_ids = []

    if body.user_ids:
        target_user_ids = body.user_ids

    elif body.class_id:
        # Send to all parents of students in the class
        result = await db.execute(
            select(Student.parent_id)
            .where(and_(Student.class_id == body.class_id, Student.is_active == True))
        )
        parent_ids = [r[0] for r in result.all() if r[0]]
        target_user_ids = parent_ids

    elif body.school_id:
        # Send to all users in the school
        result = await db.execute(
            select(User.id).where(
                and_(User.school_id == body.school_id, User.is_active == True)
            )
        )
        target_user_ids = [r[0] for r in result.all()]

    if not target_user_ids:
        raise HTTPException(status_code=400, detail="No target users found")

    # Create notification records for each user
    notifications_created = 0
    for user_id in target_user_ids:
        db.add(Notification(
            user_id=user_id,
            school_id=body.school_id or current_user.school_id,
            type=body.type,
            title=body.title,
            body=body.body,
        ))
        notifications_created += 1

    await db.commit()

    # Try push notifications (non-blocking)
    try:
        from app.services.notification_service import send_push_to_users
        await send_push_to_users(db, target_user_ids, body.title, body.body)
    except Exception:
        pass

    return {
        "message": f"Notification sent to {notifications_created} users",
        "count": notifications_created,
    }

# ── GET /notifications — get my notifications ─────────────────
@router.get("/", response_model=List[NotificationResponse],
            summary="Get notifications for current user")
async def get_my_notifications(
    is_read: Optional[bool] = Query(None),
    type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Notification).where(Notification.user_id == current_user.id)
    if is_read is not None:
        query = query.where(Notification.is_read == is_read)
    if type:
        query = query.where(Notification.type == type)
    query = query.order_by(Notification.created_at.desc()).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

# ── GET /notifications/unread-count — badge count ─────────────
@router.get("/unread-count", summary="Get count of unread notifications")
async def get_unread_count(current_user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    from sqlalchemy import func
    count = await db.scalar(
        select(func.count(Notification.id))
        .where(and_(Notification.user_id == current_user.id, Notification.is_read == False))
    )
    return {"unread_count": count or 0, "user_id": current_user.id}

# ── GET /notifications/{notification_id} — get one ────────────
@router.get("/{notification_id}", response_model=NotificationResponse,
            summary="Get notification by ID")
async def get_notification(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notif.user_id != current_user.id and current_user.role not in ("super_admin", "school_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    return notif

# ── PATCH /notifications/{notification_id}/read — mark read ───
@router.patch("/{notification_id}/read", response_model=MessageResponse,
              summary="Mark notification as read")
async def mark_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    await db.commit()
    return MessageResponse(message="Marked as read")

# ── PATCH /notifications/mark-all-read — mark all read ────────
@router.patch("/mark-all-read", response_model=MessageResponse,
              summary="Mark all notifications as read")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Notification)
        .where(and_(Notification.user_id == current_user.id, Notification.is_read == False))
        .values(is_read=True)
    )
    await db.commit()
    return MessageResponse(message="All notifications marked as read")

# ── DELETE /notifications/{notification_id} ───────────────────
@router.delete("/{notification_id}", response_model=MessageResponse,
               summary="Delete a notification")
async def delete_notification(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notif.user_id != current_user.id and current_user.role not in ("super_admin", "school_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    await db.delete(notif)
    await db.commit()
    return MessageResponse(message="Notification deleted")
