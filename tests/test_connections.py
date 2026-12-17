from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.seeders import UserSeeder
from tests.test_auth import _register_and_login


def test_student_tutor_connection_lifecycle(
    client: TestClient, db_session: Session
) -> None:
    UserSeeder().run(db_session)

    # Log in as seeded student
    s_login = client.post(
        "/api/v1/auth/login",
        json={"email": "student@tutionworld.com", "password": "Password@123"},
    )
    assert s_login.status_code == 200

    tutors_res = client.get("/api/v1/tutors?per_page=10")
    assert tutors_res.status_code == 200
    tutor = next(
        t for t in tutors_res.json()["items"] if t["full_name"] == "Ananya Deshmukh"
    )

    # Student creates connection request
    create_res = client.post(
        "/api/v1/connections",
        json={
            "tutor_id": tutor["id"],
            "billing_mode": "hourly",
            "preferred_slot": "Evening (5 PM – 8 PM)",
            "goal_note": "Need help with JEE Physics Mechanics.",
        },
    )
    assert create_res.status_code == 201, create_res.text
    conn = create_res.json()
    assert conn["status"] == "pending"
    assert conn["initiated_by"] == "student"

    # Duplicate request blocked with 409
    dup_res = client.post(
        "/api/v1/connections",
        json={"tutor_id": tutor["id"], "billing_mode": "hourly"},
    )
    assert dup_res.status_code == 409

    # Student lists own connections
    my_res = client.get("/api/v1/connections/my")
    assert my_res.status_code == 200
    assert len(my_res.json()) == 1

    # Student cannot accept their own request
    bad_accept = client.patch(
        f"/api/v1/connections/{conn['id']}/status",
        json={"status": "accepted"},
    )
    assert bad_accept.status_code == 403

    # Log in as seeded teacher and accept
    t_login = client.post(
        "/api/v1/auth/login",
        json={"email": "teacher@tutionworld.com", "password": "Password@123"},
    )
    assert t_login.status_code == 200
    accept_res = client.patch(
        f"/api/v1/connections/{conn['id']}/status",
        json={"status": "accepted"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"

    # Register a new student and test cancel flow
    _register_and_login(
        client,
        full_name="Cancel Student",
        email="cancel.student@example.com",
        role="student",
    )
    c2_res = client.post(
        "/api/v1/connections",
        json={"tutor_id": tutor["id"], "billing_mode": "monthly"},
    )
    assert c2_res.status_code == 201
    c2_id = c2_res.json()["id"]
    cancel_res = client.patch(
        f"/api/v1/connections/{c2_id}/status",
        json={"status": "cancelled"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"


def test_teacher_proposal_and_fee_settings_flow(
    client: TestClient, db_session: Session
) -> None:
    UserSeeder().run(db_session)

    # Teacher logs in and updates fee settings on dashboard
    t_login = client.post(
        "/api/v1/auth/login",
        json={"email": "teacher@tutionworld.com", "password": "Password@123"},
    )
    assert t_login.status_code == 200

    fee_res = client.patch(
        "/api/v1/auth/me/profile",
        json={"hourly_fee": 950, "monthly_fee": 6100},
    )
    assert fee_res.status_code == 200
    assert fee_res.json()["hourly_fee"] == 950
    assert fee_res.json()["monthly_fee"] == 6100

    # Teacher finds active students and sends proposal
    students_res = client.get("/api/v1/students?per_page=10")
    assert students_res.status_code == 200
    student = students_res.json()["items"][0]

    prop_res = client.post(
        "/api/v1/connections",
        json={
            "student_id": student["id"],
            "billing_mode": "monthly",
            "preferred_slot": "Evening (5 PM – 8 PM)",
            "goal_note": "Happy to mentor you for JEE Physics.",
        },
    )
    assert prop_res.status_code == 201, prop_res.text
    prop = prop_res.json()
    assert prop["initiated_by"] == "teacher"
    assert prop["status"] == "pending"

    # Teacher cannot accept their own proposal
    bad_accept = client.patch(
        f"/api/v1/connections/{prop['id']}/status",
        json={"status": "accepted"},
    )
    assert bad_accept.status_code == 403

    # Seeded student logs in and views/declines or accepts if addressed to them
    # Log in as the specific student who received the proposal
    from app.models.student_profile import StudentProfile

    st_profile = (
        db_session.query(StudentProfile)
        .filter(StudentProfile.id == student["id"])
        .first()
    )
    assert st_profile is not None
    s_login = client.post(
        "/api/v1/auth/login",
        json={"email": st_profile.user.email, "password": "Password@123"},
    )
    assert s_login.status_code == 200

    my_res = client.get("/api/v1/connections/my")
    assert my_res.status_code == 200
    assert any(c["id"] == prop["id"] for c in my_res.json())

    accept_res = client.patch(
        f"/api/v1/connections/{prop['id']}/status",
        json={"status": "accepted"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"
