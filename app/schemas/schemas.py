# app/schemas/schemas.py
from pydantic import BaseModel, EmailStr, field_validator, model_validator
from typing import Optional, List, Any
from datetime import datetime

from app.core.security import validate_password

# ─────────────────────────────────────────────
# COMMON
# ─────────────────────────────────────────────
class MessageResponse(BaseModel):
    message: str

class PaginatedResponse(BaseModel):
    total: int
    page: int
    limit: int
    data: List[Any]

# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────
class LoginRequest(BaseModel):
    phone: str
    password: str
    fcm_token: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        v = v.strip()
        if not v.isdigit() or len(v) != 10:
            raise ValueError("Phone must be 10 digits")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, v):
        return validate_password(v)

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    role: str
    school_id: Optional[str]
    language: str

class RefreshRequest(BaseModel):
    refresh_token: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v):
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return validate_password(v)

    @field_validator("old_password")
    @classmethod
    def validate_old_password(cls, v):
        return validate_password(v)

# ─────────────────────────────────────────────
# SCHOOL
# ─────────────────────────────────────────────
class SchoolCreate(BaseModel):
    name: str
    city: str
    address: Optional[str] = None
    state: str = "Bihar"
    pincode: Optional[str] = None
    principal_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class SchoolUpdate(BaseModel):
    name: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    principal_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    is_active: Optional[bool] = None

class SchoolResponse(BaseModel):
    id: str
    name: str
    city: str
    state: str
    address: Optional[str]
    pincode: Optional[str]
    principal_name: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# USER
# ─────────────────────────────────────────────
class UserCreate(BaseModel):
    school_id: Optional[str] = None
    name: str
    phone: str
    email: Optional[str] = None
    password: str
    role: str
    language: str = "hi"

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        v = v.strip()
        if not v.isdigit() or len(v) != 10:
            raise ValueError("Phone must be 10 digits")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        allowed = ["super_admin", "school_admin", "teacher", "parent", "student"]
        if v not in allowed:
            raise ValueError(f"Role must be one of: {', '.join(allowed)}")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, v):
        return validate_password(v)

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    language: Optional[str] = None
    is_active: Optional[bool] = None
    school_id: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    school_id: Optional[str]
    name: str
    phone: str
    email: Optional[str]
    role: str
    language: str
    is_active: bool
    last_login: Optional[str]
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# CLASS
# ─────────────────────────────────────────────
class ClassCreate(BaseModel):
    school_id: str
    grade: int
    section: str
    class_teacher_id: Optional[str] = None
    academic_year: str = "2024-25"

    @field_validator("grade")
    @classmethod
    def validate_grade(cls, v):
        if not 1 <= v <= 12:
            raise ValueError("Grade must be between 1 and 12")
        return v

class ClassUpdate(BaseModel):
    grade: Optional[int] = None
    section: Optional[str] = None
    class_teacher_id: Optional[str] = None
    academic_year: Optional[str] = None

class ClassResponse(BaseModel):
    id: str
    school_id: str
    grade: int
    section: str
    class_teacher_id: Optional[str]
    academic_year: str
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# SUBJECT
# ─────────────────────────────────────────────
class SubjectCreate(BaseModel):
    class_id: str
    name: str
    name_hi: Optional[str] = None
    teacher_id: Optional[str] = None

class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    name_hi: Optional[str] = None
    teacher_id: Optional[str] = None

class SubjectResponse(BaseModel):
    id: str
    class_id: str
    teacher_id: Optional[str]
    name: str
    name_hi: Optional[str]
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# STUDENT
# ─────────────────────────────────────────────
class StudentCreate(BaseModel):
    school_id: str
    class_id: str
    name: str
    roll_number: str
    parent_id: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None

class StudentUpdate(BaseModel):
    class_id: Optional[str] = None
    name: Optional[str] = None
    roll_number: Optional[str] = None
    parent_id: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    is_active: Optional[bool] = None

class StudentResponse(BaseModel):
    id: str
    school_id: str
    class_id: str
    parent_id: Optional[str]
    name: str
    roll_number: str
    date_of_birth: Optional[str]
    gender: Optional[str]
    address: Optional[str]
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# ATTENDANCE
# ─────────────────────────────────────────────
class AttendanceItem(BaseModel):
    student_id: str
    status: str = "present"
    remarks: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        allowed = ["present", "absent", "late", "holiday", "half_day"]
        if v not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v

class BulkAttendanceRequest(BaseModel):
    class_id: str
    date: str           # YYYY-MM-DD
    attendance: List[AttendanceItem]

class AttendanceUpdateRequest(BaseModel):
    status: str
    remarks: Optional[str] = None

class AttendanceResponse(BaseModel):
    id: str
    student_id: str
    class_id: str
    marked_by: str
    date: str
    status: str
    remarks: Optional[str]
    created_at: str

    model_config = {"from_attributes": True}

class StudentAttendanceSummary(BaseModel):
    student_id: str
    student_name: str
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    attendance_percentage: float
    records: List[dict]

# ─────────────────────────────────────────────
# HOMEWORK
# ─────────────────────────────────────────────
class HomeworkCreate(BaseModel):
    class_id: str
    subject_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    due_date: Optional[str] = None
    attachment_url: Optional[str] = None

class HomeworkUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    attachment_url: Optional[str] = None
    is_active: Optional[bool] = None

class HomeworkResponse(BaseModel):
    id: str
    class_id: str
    subject_id: Optional[str]
    posted_by: str
    title: str
    description: Optional[str]
    due_date: Optional[str]
    attachment_url: Optional[str]
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# FEE
# ─────────────────────────────────────────────
class FeeCreate(BaseModel):
    student_id: str
    fee_type: str = "tuition"
    amount: float
    due_date: str
    term: Optional[str] = None
    remarks: Optional[str] = None

    @field_validator("fee_type")
    @classmethod
    def validate_fee_type(cls, v):
        allowed = ["tuition", "exam", "transport", "library", "other"]
        if v not in allowed:
            raise ValueError(f"fee_type must be one of: {', '.join(allowed)}")
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

class FeeMarkPaid(BaseModel):
    paid_amount: float
    paid_date: Optional[str] = None

class FeeUpdate(BaseModel):
    fee_type: Optional[str] = None
    amount: Optional[float] = None
    due_date: Optional[str] = None
    status: Optional[str] = None
    term: Optional[str] = None
    remarks: Optional[str] = None

class FeeResponse(BaseModel):
    id: str
    student_id: str
    school_id: str
    fee_type: str
    amount: float
    due_date: str
    paid_date: Optional[str]
    paid_amount: Optional[float]
    status: str
    term: Optional[str]
    remarks: Optional[str]
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# NOTIFICATION
# ─────────────────────────────────────────────
class NotificationSend(BaseModel):
    school_id: Optional[str] = None
    class_id: Optional[str] = None
    user_ids: Optional[List[str]] = None   # specific users
    type: str = "announcement"
    title: str
    body: str

class NotificationResponse(BaseModel):
    id: str
    user_id: str
    school_id: Optional[str]
    type: str
    title: str
    body: str
    is_read: bool
    sms_sent: bool
    created_at: str

    model_config = {"from_attributes": True}

# ─────────────────────────────────────────────
# EXAM
# ─────────────────────────────────────────────
class ExamCreate(BaseModel):
    class_id: str
    subject_id: Optional[str] = None
    name: str
    exam_date: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    max_marks: Optional[int] = None

class ExamResponse(BaseModel):
    id: str
    class_id: str
    subject_id: Optional[str]
    name: str
    exam_date: str
    start_time: Optional[str]
    end_time: Optional[str]
    max_marks: Optional[int]
    created_at: str

    model_config = {"from_attributes": True}
