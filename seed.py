"""
seed.py — Run this once to create test data in your database.
Usage: python seed.py
"""
import asyncio
from sqlalchemy import select

from app.core.database import AsyncSessionLocal, engine, Base
from app.models.all_models import School, User, Class, Subject, Student
from app.core.security import hash_password
from app.models import all_models  # noqa

SCHOOL_ID   = "school-001"
ADMIN_ID    = "user-admin-001"
TEACHER_ID  = "user-teacher-001"
PARENT_ID   = "user-parent-001"
CLASS_ID    = "class-8a-001"
SUBJECT_ID  = "subject-math-001"
STUDENT_ID  = "student-001"


async def ensure_seed_user(db, *, id, school_id, name, phone, password, role, language):
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if user:
        user.id = id
        user.school_id = school_id
        user.name = name
        user.password_hash = hash_password(password)
        user.role = role
        user.language = language
        user.is_active = True
        return

    db.add(User(
        id=id,
        school_id=school_id,
        name=name,
        phone=phone,
        password_hash=hash_password(password),
        role=role,
        language=language,
    ))


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # School
        school = School(
            id=SCHOOL_ID, name="Saraswati Vidya Mandir",
            city="Patna", state="Bihar",
            principal_name="Ramesh Kumar Singh",
            phone="9876543210",
            email="saraswati@school.in",
        )
        db.add(school)

        # Users
        await ensure_seed_user(
            db, id=ADMIN_ID, school_id=SCHOOL_ID, name="School Admin",
            phone="9800000001", password="admin123",
            role="school_admin", language="hi",
        )
        await ensure_seed_user(
            db, id=TEACHER_ID, school_id=SCHOOL_ID, name="Anjali Singh",
            phone="9800000002", password="teach123",
            role="teacher", language="hi",
        )
        await ensure_seed_user(
            db, id=PARENT_ID, school_id=SCHOOL_ID, name="Suresh Prasad",
            phone="9800000003", password="parent123",
            role="parent", language="hi",
        )
        # Super admin (no school)
        await ensure_seed_user(
            db, id="user-super-001", school_id=None, name="Super Admin",
            phone="9800000000", password="super123",
            role="super_admin", language="en",
        )

        # Class
        db.add(Class(
            id=CLASS_ID, school_id=SCHOOL_ID, grade=8, section="A",
            class_teacher_id=TEACHER_ID, academic_year="2024-25",
        ))

        # Subject
        db.add(Subject(
            id=SUBJECT_ID, class_id=CLASS_ID, teacher_id=TEACHER_ID,
            name="Mathematics", name_hi="गणित",
        ))
        db.add(Subject(
            class_id=CLASS_ID, teacher_id=TEACHER_ID,
            name="Science", name_hi="विज्ञान",
        ))
        db.add(Subject(
            class_id=CLASS_ID, teacher_id=TEACHER_ID,
            name="Hindi", name_hi="हिन्दी",
        ))

        # Students
        db.add(Student(
            id=STUDENT_ID, school_id=SCHOOL_ID, class_id=CLASS_ID,
            parent_id=PARENT_ID, name="Rahul Prasad",
            roll_number="001", gender="Male",
        ))
        for i in range(2, 11):
            db.add(Student(
                school_id=SCHOOL_ID, class_id=CLASS_ID,
                parent_id=PARENT_ID,
                name=f"Student {i:02d}",
                roll_number=f"{i:03d}", gender="Male" if i % 2 == 0 else "Female",
            ))

        await db.commit()
        print("Seed data created successfully!")
        print("\nTest credentials:")
        print("   Super Admin : phone=9800000000  password=super123")
        print("   School Admin: phone=9800000001  password=admin123")
        print("   Teacher     : phone=9800000002  password=teach123")
        print("   Parent      : phone=9800000003  password=parent123")
        print(f"\nSchool ID : {SCHOOL_ID}")
        print(f"Class ID  : {CLASS_ID}")
        print(f"Student ID: {STUDENT_ID}")

if __name__ == "__main__":
    asyncio.run(seed())
