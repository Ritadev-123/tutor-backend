from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.seeders import UserSeeder


def _login_as_admin(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin@tutionworld.com", "password": "Password@123"},
    )
    assert res.status_code == 200, res.text


def test_admin_routes_require_admin_cookie(
    client: TestClient,
    db_session: Session,
) -> None:
    UserSeeder().run(db_session)

    # Unauthenticated blocked
    assert client.get("/api/v1/admin/tutors").status_code == 401
    assert client.get("/api/v1/admin/students").status_code == 401

    # Student cookie cannot access admin CRUD
    client.post(
        "/api/v1/auth/login",
        json={"email": "student@tutionworld.com", "password": "Password@123"},
    )
    assert client.get("/api/v1/admin/tutors").status_code == 401
    assert client.get("/api/v1/admin/students").status_code == 401


def test_admin_tutors_crud(client: TestClient, db_session: Session) -> None:
    UserSeeder().run(db_session)
    _login_as_admin(client)

    # List seeded tutors
    list_res = client.get("/api/v1/admin/tutors")
    assert list_res.status_code == 200
    assert len(list_res.json()) == len(UserSeeder.TUTOR_USERS)

    # Create tutor
    create_res = client.post(
        "/api/v1/admin/tutors",
        json={
            "name": "Prof. Kabir Rao",
            "email": "kabir.rao@tutionworld.com",
            "subjects": ["Mathematics", "Calculus"],
            "mode": "Online",
            "city": "Hyderabad",
            "hourly_fee": 900,
            "monthly_fee": 5500,
            "plan": "Monthly",
            "status": "pending",
        },
    )
    assert create_res.status_code == 201, create_res.text
    created = create_res.json()
    tutor_id = created["id"]
    assert created["status"] == "pending"

    # Update / Verify tutor
    patch_res = client.patch(
        f"/api/v1/admin/tutors/{tutor_id}",
        json={"status": "verified", "city": "Pune"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "verified"
    assert patch_res.json()["city"] == "Pune"

    # Search & status filter
    filtered = client.get("/api/v1/admin/tutors?status=verified&search=Kabir")
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    # Delete tutor
    del_res = client.delete(f"/api/v1/admin/tutors/{tutor_id}")
    assert del_res.status_code == 200
    assert len(client.get("/api/v1/admin/tutors").json()) == len(UserSeeder.TUTOR_USERS)


def test_admin_students_crud(client: TestClient, db_session: Session) -> None:
    UserSeeder().run(db_session)
    _login_as_admin(client)

    # List seeded students
    list_res = client.get("/api/v1/admin/students")
    assert list_res.status_code == 200
    assert len(list_res.json()) == len(UserSeeder.STUDENT_USERS)

    # Create student
    create_res = client.post(
        "/api/v1/admin/students",
        json={
            "name": "Neha Joshi",
            "email": "neha.joshi@tutionworld.com",
            "target_level": "Class 12 CBSE",
            "subjects_needed": ["Physics", "Chemistry"],
            "mode": "Online",
            "city": "Pune",
            "plan": "Pro Student",
            "status": "active",
        },
    )
    assert create_res.status_code == 201, create_res.text
    student_id = create_res.json()["id"]

    # Suspend student
    patch_res = client.patch(
        f"/api/v1/admin/students/{student_id}",
        json={"status": "suspended"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "suspended"

    # Filter by status
    suspended = client.get("/api/v1/admin/students?status=suspended&search=Neha")
    assert suspended.status_code == 200
    assert len(suspended.json()) == 1

    # Delete student
    del_res = client.delete(f"/api/v1/admin/students/{student_id}")
    assert del_res.status_code == 200
    assert len(client.get("/api/v1/admin/students").json()) == len(UserSeeder.STUDENT_USERS)
