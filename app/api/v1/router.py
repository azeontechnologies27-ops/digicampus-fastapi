# app/api/v1/router.py
from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, schools, users, classes,
    students, attendance, homework, fees, notifications
)

api_router = APIRouter()

api_router.include_router(auth.router,          prefix="/auth",          tags=["Auth"])
api_router.include_router(schools.router,        prefix="/schools",       tags=["Schools"])
api_router.include_router(users.router,          prefix="/users",         tags=["Users"])
api_router.include_router(classes.router,        prefix="/classes",       tags=["Classes & Subjects"])
api_router.include_router(students.router,       prefix="/students",      tags=["Students"])
api_router.include_router(attendance.router,     prefix="/attendance",    tags=["Attendance"])
api_router.include_router(homework.router,       prefix="/homework",      tags=["Homework"])
api_router.include_router(fees.router,           prefix="/fees",          tags=["Fees"])
api_router.include_router(notifications.router,  prefix="/notifications", tags=["Notifications"])
