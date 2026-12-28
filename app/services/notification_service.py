# app/services/notification_service.py
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.models.all_models import Student, User, Notification

async def send_push(fcm_token: str, title: str, body: str, data: dict = {}) -> bool:
    """Send Firebase Cloud Messaging push notification."""
    if not settings.FIREBASE_SERVER_KEY or not fcm_token:
        return False
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://fcm.googleapis.com/fcm/send",
                json={
                    "to": fcm_token,
                    "notification": {"title": title, "body": body, "sound": "default"},
                    "data": data,
                },
                headers={
                    "Authorization": f"key={settings.FIREBASE_SERVER_KEY}",
                    "Content-Type": "application/json",
                },
                timeout=10,
            )
            return resp.status_code == 200
    except Exception:
        return False

async def send_sms(phone: str, message: str) -> bool:
    """Send SMS via MSG91."""
    if not settings.MSG91_AUTH_KEY:
        return False
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.msg91.com/api/v5/sms",
                json={
                    "template_id": settings.MSG91_TEMPLATE_ID,
                    "mobile": f"91{phone}",
                    "authkey": settings.MSG91_AUTH_KEY,
                    "sender": settings.MSG91_SENDER_ID,
                    "message": message,
                },
                timeout=10,
            )
            return resp.status_code == 200
    except Exception:
        return False

async def send_push_to_users(db: AsyncSession, user_ids: list[str], title: str, body: str):
    """Send push notifications to a list of user IDs."""
    result = await db.execute(
        select(User.fcm_token).where(User.id.in_(user_ids), User.fcm_token != None)
    )
    tokens = [r[0] for r in result.all()]
    for token in tokens:
        await send_push(token, title, body)

async def send_attendance_notification(db: AsyncSession, absent_student_ids: list, att_date: str):
    """Notify parents of absent students."""
    for student_id in absent_student_ids:
        result = await db.execute(
            select(Student, User)
            .join(User, Student.parent_id == User.id)
            .where(Student.id == student_id)
        )
        row = result.one_or_none()
        if not row:
            continue
        student, parent = row
        msg_hi = f"{student.name} आज ({att_date}) अनुपस्थित रहे।"
        msg_en = f"{student.name} was marked absent on {att_date}."
        msg    = msg_hi if parent.language == "hi" else msg_en
        push_ok = False
        if parent.fcm_token:
            push_ok = await send_push(parent.fcm_token, "Attendance Alert", msg,
                                      {"type": "attendance", "student_id": student_id})
        sms_ok = False
        if not push_ok:
            sms_ok = await send_sms(parent.phone, msg)
        db.add(Notification(
            user_id=parent.id, school_id=student.school_id,
            type="attendance", title="Attendance Alert", body=msg, sms_sent=sms_ok,
        ))
    await db.commit()
