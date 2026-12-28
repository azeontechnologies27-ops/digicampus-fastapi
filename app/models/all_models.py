# app/models/all_models.py
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric,
    ForeignKey, Date, Time, Text, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

def new_uuid():
    return str(uuid.uuid4())

# ─────────────────────────────────────────────
# SCHOOL
# ─────────────────────────────────────────────
class School(Base):
    __tablename__ = "schools"

    id             = Column(String, primary_key=True, default=new_uuid)
    name           = Column(String(200), nullable=False)
    address        = Column(Text)
    city           = Column(String(100), nullable=False)
    state          = Column(String(100), default="Bihar")
    pincode        = Column(String(10))
    principal_name = Column(String(200))
    phone          = Column(String(15))
    email          = Column(String(200))
    is_active      = Column(Boolean, default=True, nullable=False)
    created_at     = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())
    updated_at     = Column(String, default=lambda: datetime.now(timezone.utc).isoformat(),
                            onupdate=lambda: datetime.now(timezone.utc).isoformat())

    users    = relationship("User",      back_populates="school", lazy="select")
    classes  = relationship("Class",     back_populates="school", lazy="select")
    students = relationship("Student",   back_populates="school", lazy="select")


# ─────────────────────────────────────────────
# USER
# ─────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(String, primary_key=True, default=new_uuid)
    school_id     = Column(String, ForeignKey("schools.id", ondelete="CASCADE"), nullable=True)
    name          = Column(String(200), nullable=False)
    phone         = Column(String(15), unique=True, nullable=False, index=True)
    email         = Column(String(200), nullable=True)
    password_hash = Column(String, nullable=False)
    role          = Column(String(20), nullable=False)
    # roles: super_admin | school_admin | teacher | parent | student
    language      = Column(String(5), default="hi")
    fcm_token     = Column(String, nullable=True)
    is_active     = Column(Boolean, default=True, nullable=False)
    last_login    = Column(String, nullable=True)
    created_at    = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())
    updated_at    = Column(String, default=lambda: datetime.now(timezone.utc).isoformat(),
                            onupdate=lambda: datetime.now(timezone.utc).isoformat())

    school = relationship("School", back_populates="users")


# ─────────────────────────────────────────────
# CLASS
# ─────────────────────────────────────────────
class Class(Base):
    __tablename__ = "classes"

    id               = Column(String, primary_key=True, default=new_uuid)
    school_id        = Column(String, ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True)
    grade            = Column(Integer, nullable=False)
    section          = Column(String(5), nullable=False)
    class_teacher_id = Column(String, ForeignKey("users.id"), nullable=True)
    academic_year    = Column(String(9), default="2024-25", nullable=False)
    created_at       = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())

    school   = relationship("School",  back_populates="classes")
    students = relationship("Student", back_populates="class_", lazy="select")
    subjects = relationship("Subject", back_populates="class_", lazy="select")


# ─────────────────────────────────────────────
# SUBJECT
# ─────────────────────────────────────────────
class Subject(Base):
    __tablename__ = "subjects"

    id         = Column(String, primary_key=True, default=new_uuid)
    class_id   = Column(String, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(String, ForeignKey("users.id"), nullable=True)
    name       = Column(String(100), nullable=False)
    name_hi    = Column(String(100), nullable=True)
    created_at = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())

    class_ = relationship("Class", back_populates="subjects")


# ─────────────────────────────────────────────
# STUDENT
# ─────────────────────────────────────────────
class Student(Base):
    __tablename__ = "students"

    id            = Column(String, primary_key=True, default=new_uuid)
    school_id     = Column(String, ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id      = Column(String, ForeignKey("classes.id"), nullable=False, index=True)
    user_id       = Column(String, ForeignKey("users.id"), nullable=True)
    parent_id     = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    name          = Column(String(200), nullable=False)
    roll_number   = Column(String(20), nullable=False)
    date_of_birth = Column(String, nullable=True)
    gender        = Column(String(10), nullable=True)
    address       = Column(Text, nullable=True)
    is_active     = Column(Boolean, default=True, nullable=False)
    created_at    = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())
    updated_at    = Column(String, default=lambda: datetime.now(timezone.utc).isoformat(),
                            onupdate=lambda: datetime.now(timezone.utc).isoformat())

    school      = relationship("School",     back_populates="students")
    class_      = relationship("Class",      back_populates="students")
    attendance  = relationship("Attendance", back_populates="student", lazy="select")
    fee_records = relationship("FeeRecord",  back_populates="student", lazy="select")


# ─────────────────────────────────────────────
# ATTENDANCE
# ─────────────────────────────────────────────
class Attendance(Base):
    __tablename__ = "attendance"

    id         = Column(String, primary_key=True, default=new_uuid)
    student_id = Column(String, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id   = Column(String, ForeignKey("classes.id"), nullable=False, index=True)
    marked_by  = Column(String, ForeignKey("users.id"), nullable=False)
    date       = Column(String, nullable=False, index=True)
    # status: present | absent | late | holiday | half_day
    status     = Column(String(20), default="present", nullable=False)
    remarks    = Column(String(300), nullable=True)
    created_at = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())

    student = relationship("Student", back_populates="attendance")


# ─────────────────────────────────────────────
# HOMEWORK
# ─────────────────────────────────────────────
class Homework(Base):
    __tablename__ = "homework"

    id             = Column(String, primary_key=True, default=new_uuid)
    class_id       = Column(String, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id     = Column(String, ForeignKey("subjects.id"), nullable=True)
    posted_by      = Column(String, ForeignKey("users.id"), nullable=False)
    title          = Column(String(300), nullable=False)
    description    = Column(Text, nullable=True)
    due_date       = Column(String, nullable=True)
    attachment_url = Column(String, nullable=True)
    is_active      = Column(Boolean, default=True, nullable=False)
    created_at     = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())


# ─────────────────────────────────────────────
# FEE RECORD
# ─────────────────────────────────────────────
class FeeRecord(Base):
    __tablename__ = "fee_records"

    id          = Column(String, primary_key=True, default=new_uuid)
    student_id  = Column(String, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    school_id   = Column(String, ForeignKey("schools.id"), nullable=False, index=True)
    # fee_type: tuition | exam | transport | library | other
    fee_type    = Column(String(20), default="tuition", nullable=False)
    amount      = Column(Numeric(10, 2), nullable=False)
    due_date    = Column(String, nullable=False)
    paid_date   = Column(String, nullable=True)
    paid_amount = Column(Numeric(10, 2), nullable=True)
    # status: pending | paid | overdue | waived
    status      = Column(String(20), default="pending", nullable=False)
    term        = Column(String(50), nullable=True)
    remarks     = Column(String(300), nullable=True)
    created_by  = Column(String, ForeignKey("users.id"), nullable=True)
    created_at  = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())
    updated_at  = Column(String, default=lambda: datetime.now(timezone.utc).isoformat(),
                          onupdate=lambda: datetime.now(timezone.utc).isoformat())

    student = relationship("Student", back_populates="fee_records")


# ─────────────────────────────────────────────
# NOTIFICATION
# ─────────────────────────────────────────────
class Notification(Base):
    __tablename__ = "notifications"

    id          = Column(String, primary_key=True, default=new_uuid)
    user_id     = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    school_id   = Column(String, ForeignKey("schools.id"), nullable=True)
    # type: attendance | fee | homework | announcement | exam
    type        = Column(String(30), nullable=False)
    title       = Column(String(200), nullable=False)
    body        = Column(Text, nullable=False)
    data        = Column(JSONB, nullable=True)
    is_read     = Column(Boolean, default=False, nullable=False)
    push_status = Column(String(20), default="sent")
    sms_sent    = Column(Boolean, default=False)
    created_at  = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())


# ─────────────────────────────────────────────
# EXAM
# ─────────────────────────────────────────────
class Exam(Base):
    __tablename__ = "exams"

    id         = Column(String, primary_key=True, default=new_uuid)
    class_id   = Column(String, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=True)
    name       = Column(String(200), nullable=False)
    exam_date  = Column(String, nullable=False)
    start_time = Column(String, nullable=True)
    end_time   = Column(String, nullable=True)
    max_marks  = Column(Integer, nullable=True)
    created_at = Column(String, default=lambda: datetime.now(timezone.utc).isoformat())
