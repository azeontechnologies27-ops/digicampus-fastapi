# DigiCampus FastAPI Backend

## Quick Start (5 steps)

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 3. Install packages
pip install -r requirements.txt

# 4. Create database (PostgreSQL must be running)
# Change password in .env file first, then:
python seed.py

# 5. Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000/docs** — full Swagger UI with all endpoints.

---

## Test credentials (created by seed.py)

| Role         | Phone      | Password   |
|--------------|------------|------------|
| Super Admin  | 9800000000 | super123   |
| School Admin | 9800000001 | admin123   |
| Teacher      | 9800000002 | teach123   |
| Parent       | 9800000003 | parent123  |

---

## Postman

1. Open Postman
2. Import → `DigiCampus.postman_collection.json`
3. Run "Login as School Admin" first — token auto-saves
4. All other requests use `{{token}}` automatically

---

## All endpoints

| Method | Endpoint                              | Role needed    |
|--------|---------------------------------------|----------------|
| POST   | /api/v1/auth/login                    | Public         |
| POST   | /api/v1/auth/refresh                  | Public         |
| GET    | /api/v1/auth/me                       | Any            |
| POST   | /api/v1/auth/change-password          | Any            |
| POST   | /api/v1/auth/logout                   | Any            |
| GET    | /api/v1/schools                       | Any            |
| POST   | /api/v1/schools                       | super_admin    |
| GET    | /api/v1/schools/{id}                  | Any            |
| PUT    | /api/v1/schools/{id}                  | admin          |
| DELETE | /api/v1/schools/{id}                  | super_admin    |
| GET    | /api/v1/schools/{id}/stats            | Any            |
| GET    | /api/v1/users                         | admin          |
| POST   | /api/v1/users                         | admin          |
| GET    | /api/v1/users/{id}                    | Any (own)      |
| PUT    | /api/v1/users/{id}                    | Any (own)      |
| DELETE | /api/v1/users/{id}                    | admin          |
| POST   | /api/v1/users/{id}/reset-password     | admin          |
| PATCH  | /api/v1/users/{id}/fcm-token          | Own            |
| GET    | /api/v1/classes                       | Any            |
| POST   | /api/v1/classes                       | admin          |
| GET    | /api/v1/classes/{id}                  | Any            |
| PUT    | /api/v1/classes/{id}                  | admin          |
| DELETE | /api/v1/classes/{id}                  | admin          |
| GET    | /api/v1/classes/{id}/students         | teacher        |
| GET    | /api/v1/classes/{id}/subjects         | Any            |
| POST   | /api/v1/classes/subjects/             | admin          |
| PUT    | /api/v1/classes/subjects/{id}         | admin          |
| DELETE | /api/v1/classes/subjects/{id}         | admin          |
| GET    | /api/v1/students                      | Any            |
| POST   | /api/v1/students                      | admin          |
| GET    | /api/v1/students/{id}                 | Any (own/child)|
| PUT    | /api/v1/students/{id}                 | admin          |
| DELETE | /api/v1/students/{id}                 | admin          |
| GET    | /api/v1/students/{id}/profile         | Any (own/child)|
| POST   | /api/v1/attendance                    | teacher        |
| GET    | /api/v1/attendance                    | teacher        |
| GET    | /api/v1/attendance/student/{id}       | Any            |
| GET    | /api/v1/attendance/summary/{class_id} | teacher        |
| PATCH  | /api/v1/attendance/{id}               | teacher        |
| GET    | /api/v1/homework                      | Any            |
| POST   | /api/v1/homework                      | teacher        |
| GET    | /api/v1/homework/{id}                 | Any            |
| PUT    | /api/v1/homework/{id}                 | teacher(own)   |
| DELETE | /api/v1/homework/{id}                 | teacher(own)   |
| GET    | /api/v1/homework/class/{id}/upcoming  | Any            |
| GET    | /api/v1/fees                          | Any            |
| POST   | /api/v1/fees                          | admin          |
| POST   | /api/v1/fees/bulk                     | admin          |
| GET    | /api/v1/fees/student/{id}             | Any            |
| GET    | /api/v1/fees/overdue                  | admin          |
| GET    | /api/v1/fees/{id}                     | Any            |
| PATCH  | /api/v1/fees/{id}/pay                 | admin          |
| PUT    | /api/v1/fees/{id}                     | admin          |
| DELETE | /api/v1/fees/{id}                     | admin          |
| GET    | /api/v1/notifications                 | Any            |
| POST   | /api/v1/notifications/send            | teacher        |
| GET    | /api/v1/notifications/unread-count    | Any            |
| GET    | /api/v1/notifications/{id}            | Own            |
| PATCH  | /api/v1/notifications/{id}/read       | Own            |
| PATCH  | /api/v1/notifications/mark-all-read   | Any            |
| DELETE | /api/v1/notifications/{id}            | Own            |
