from io import BytesIO
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.seeders import UserSeeder
from app.services.email_service import EmailService


def _register_and_login(
    client: TestClient,
    *,
    full_name: str,
    email: str,
    password: str = "StrongPass1",
    role: str = "student",
) -> dict:
    captured: dict[str, str] = {}
    original_send = EmailService.send_verification_email

    def fake_send_verification(self, *, to_email: str, full_name: str, verification_link: str) -> bool:
        captured["link"] = verification_link
        return True

    EmailService.send_verification_email = fake_send_verification  # type: ignore[assignment]
    try:
        reg_res = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": full_name,
                "email": email,
                "password": password,
                "role": role,
            },
        )
        assert reg_res.status_code == 201, reg_res.text
    finally:
        EmailService.send_verification_email = original_send  # type: ignore[assignment]

    token = parse_qs(urlparse(captured["link"]).query)["token"][0]
    verify_res = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify_res.status_code == 200, verify_res.text

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    assert settings.COOKIE_NAME in login_res.cookies
    return login_res.json()


def test_register_student_teacher_and_block_admin_signup(client: TestClient) -> None:
    res_student = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Student One",
            "email": "s1@example.com",
            "password": "Password1",
            "role": "student",
        },
    )
    assert res_student.status_code == 201
    assert res_student.json()["user"]["role"] == "student"

    res_teacher = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Teacher One",
            "email": "t1@example.com",
            "password": "Password1",
            "role": "teacher",
        },
    )
    assert res_teacher.status_code == 201
    assert res_teacher.json()["user"]["role"] == "teacher"

    # Duplicate email rejected
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Student Dup",
            "email": "s1@example.com",
            "password": "Password1",
            "role": "student",
        },
    )
    assert dup_res.status_code == 409

    # Public admin signup blocked
    admin_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Hack Admin",
            "email": "adminhack@example.com",
            "password": "Password1",
            "role": "admin",
        },
    )
    assert admin_res.status_code == 403


def test_cookie_login_me_and_logout(client: TestClient) -> None:
    # Unauthenticated /me blocked by AuthMiddleware
    unauth_res = client.get("/api/v1/auth/me")
    assert unauth_res.status_code == 401

    _register_and_login(
        client,
        full_name="Aarav Kapoor",
        email="aarav@example.com",
        role="student",
    )

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "aarav@example.com"
    assert me_res.json()["role"] == "student"

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

    # After logout, cookie is cleared and /me is 401 again
    after_logout = client.get("/api/v1/auth/me")
    assert after_logout.status_code == 401


def test_role_based_access_control(
    client: TestClient,
    db_session: Session,
) -> None:
    # Seed admin, teacher, student
    UserSeeder().run(db_session)

    # Admin cannot login from public student/teacher portal
    admin_portal_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@tutionworld.com", "password": "Password@123"},
    )
    assert admin_portal_res.status_code == 403

    # Student and teacher cannot login from admin portal
    assert (
        client.post(
            "/api/v1/auth/admin/login",
            json={"email": "student@tutionworld.com", "password": "Password@123"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/admin/login",
            json={"email": "teacher@tutionworld.com", "password": "Password@123"},
        ).status_code
        == 403
    )

    # Student cannot access admin route (blocked by admin cookie isolation / role check)
    client.post(
        "/api/v1/auth/login",
        json={"email": "student@tutionworld.com", "password": "Password@123"},
    )
    assert client.get("/api/v1/auth/admin-check").status_code in (401, 403)

    # Teacher cannot access admin route
    client.post(
        "/api/v1/auth/login",
        json={"email": "teacher@tutionworld.com", "password": "Password@123"},
    )
    assert client.get("/api/v1/auth/admin-check").status_code in (401, 403)

    # Admin logs in via dedicated admin endpoint and gets separate cookie
    admin_login_res = client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin@tutionworld.com", "password": "Password@123"},
    )
    assert admin_login_res.status_code == 200
    assert settings.ADMIN_COOKIE_NAME in admin_login_res.cookies

    admin_me_res = client.get("/api/v1/auth/admin/me")
    assert admin_me_res.status_code == 200
    assert admin_me_res.json()["role"] == "admin"

    admin_res = client.get("/api/v1/auth/admin-check")
    assert admin_res.status_code == 200
    assert admin_res.json()["message"] == "Admin access verified."

    # Admin logout clears admin cookie
    assert client.post("/api/v1/auth/admin/logout").status_code == 200
    assert client.get("/api/v1/auth/admin/me").status_code == 401


def test_avatar_upload_and_delete(client: TestClient) -> None:
    _register_and_login(
        client,
        full_name="Avatar User",
        email="avatar@example.com",
        role="teacher",
    )

    # Reject non-image upload
    bad_res = client.post(
        "/api/v1/auth/me/avatar",
        files={"file": ("notes.txt", BytesIO(b"hello"), "text/plain")},
    )
    assert bad_res.status_code == 400

    # Accept valid PNG upload
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    upload_res = client.post(
        "/api/v1/auth/me/avatar",
        files={"file": ("avatar.png", BytesIO(png_bytes), "image/png")},
    )
    assert upload_res.status_code == 200
    avatar_url = upload_res.json()["avatar_url"]
    assert avatar_url.startswith("/uploads/avatars/")

    # Delete avatar
    del_res = client.delete("/api/v1/auth/me/avatar")
    assert del_res.status_code == 200
    assert del_res.json()["avatar_url"] is None


def test_change_password_flow(client: TestClient) -> None:
    _register_and_login(
        client,
        full_name="Change Pass User",
        email="changepw@example.com",
        password="OldPassword1",
    )

    # Wrong current password
    wrong_res = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "WrongPass1", "new_password": "NewPassword1"},
    )
    assert wrong_res.status_code == 400

    # Valid change
    ok_res = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "OldPassword1", "new_password": "NewPassword1"},
    )
    assert ok_res.status_code == 200

    client.post("/api/v1/auth/logout")

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "changepw@example.com", "password": "OldPassword1"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "changepw@example.com", "password": "NewPassword1"},
        ).status_code
        == 200
    )


def test_forgot_and_reset_password_flow(
    client: TestClient,
    monkeypatch,
) -> None:
    sent_emails: list[dict] = []

    def fake_send_reset(self, *, to_email: str, full_name: str, reset_link: str) -> None:
        sent_emails.append(
            {"to_email": to_email, "full_name": full_name, "reset_link": reset_link}
        )

    monkeypatch.setattr(EmailService, "send_password_reset_email", fake_send_reset)

    _register_and_login(
        client,
        full_name="Reset User",
        email="reset@example.com",
        password="InitialPass1",
    )
    client.post("/api/v1/auth/logout")

    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset@example.com"},
    )
    assert forgot_res.status_code == 200
    assert "reset_token" not in forgot_res.json()
    assert len(sent_emails) == 1
    assert sent_emails[0]["to_email"] == "reset@example.com"

    parsed = urlparse(sent_emails[0]["reset_link"])
    assert parsed.path == "/reset-password"
    reset_token = parse_qs(parsed.query)["token"][0]

    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "ResetPass2"},
    )
    assert reset_res.status_code == 200

    # Token is single-use
    reuse_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "ResetPass3"},
    )
    assert reuse_res.status_code == 400

    # Login with new password works
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "ResetPass2"},
    )
    assert login_res.status_code == 200


def test_user_seeder_is_idempotent(db_session: Session) -> None:
    seeder = UserSeeder()
    seeder.run(db_session)
    seeder.run(db_session)  # Running twice should not duplicate

    repo = UserRepository(db_session)
    users: list[User] = repo.get_all()
    expected_total = (
        len(UserSeeder.ADMIN_USERS)
        + len(UserSeeder.TUTOR_USERS)
        + len(UserSeeder.STUDENT_USERS)
    )
    assert len(users) == expected_total
    roles = {u.role for u in users}
    assert roles == {UserRole.ADMIN, UserRole.TEACHER, UserRole.STUDENT}


def test_student_and_tutor_can_update_own_profile(client: TestClient) -> None:
    _register_and_login(
        client,
        full_name="Profile Tutor",
        email="profiletutor@example.com",
        role="teacher",
    )

    get_res = client.get("/api/v1/auth/me/profile")
    assert get_res.status_code == 200
    assert get_res.json()["full_name"] == "Profile Tutor"

    patch_res = client.patch(
        "/api/v1/auth/me/profile",
        json={
            "full_name": "Prof. Updated",
            "headline_or_level": "IIT Delhi · 8 yrs exp",
            "target_level": "JEE / NEET Preparation",
            "school_or_qualification": "M.Sc. Physics, IIT Delhi",
            "experience_years": 8,
            "hourly_fee": 1000,
            "monthly_fee": 6500,
            "preferred_timing": "Evening (5 PM – 8 PM)",
            "dob": "1994-05-20",
            "gender": "Female",
            "subjects": ["Physics", "Calculus"],
            "city": "Pune",
            "mode": "Both",
            "bio": "Structured 1-on-1 mentorship.",
        },
    )
    assert patch_res.status_code == 200
    body = patch_res.json()
    assert body["full_name"] == "Prof. Updated"
    assert body["subjects"] == ["Physics", "Calculus"]
    assert body["city"] == "Pune"
    assert body["mode"] == "Both"
    assert body["dob"] == "1994-05-20"
    assert body["gender"] == "Female"
    assert body["target_level"] == "JEE / NEET Preparation"
    assert body["school_or_qualification"] == "M.Sc. Physics, IIT Delhi"
    assert body["experience_years"] == 8
    assert body["hourly_fee"] == 1000
    assert body["monthly_fee"] == 6500
    assert body["preferred_timing"] == "Evening (5 PM – 8 PM)"


def test_full_4_step_registration_saves_profiles(
    client: TestClient,
    db_session: Session,
) -> None:
    tutor_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dynamic Tutor",
            "email": "dyntutor@example.com",
            "password": "Password1",
            "role": "teacher",
            "mobile": "+91 98111 22334",
            "dob": "1995-06-15",
            "gender": "Female",
            "city": "Bengaluru",
            "target_level": "JEE / NEET Preparation",
            "school_or_qualification": "M.Sc. Physics, IIT Bombay",
            "experience_years": 5,
            "subjects": ["Physics", "Mathematics"],
            "mode": "Both",
            "hourly_fee": 900,
            "monthly_fee": 5800,
            "preferred_timing": "Evening (5 PM – 8 PM)",
        },
    )
    assert tutor_res.status_code == 201, tutor_res.text

    user = UserRepository(db_session).get_by_email("dyntutor@example.com")
    assert user is not None
    assert str(user.dob) == "1995-06-15"
    assert user.gender == "Female"
    assert user.tutor_profile is not None
    assert user.tutor_profile.city == "Bengaluru"
    assert user.tutor_profile.hourly_fee == 900
    assert user.tutor_profile.subjects == ["Physics", "Mathematics"]

    student_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dynamic Student",
            "email": "dynstudent@example.com",
            "password": "Password1",
            "role": "student",
            "mobile": "+91 98222 33445",
            "dob": "2008-03-10",
            "gender": "Male",
            "city": "Pune",
            "target_level": "Class 12 (CBSE / ISC / State)",
            "school_or_qualification": "Delhi Public School",
            "subjects": ["Physics", "Organic Chemistry"],
            "mode": "Online",
            "monthly_budget": "₹4,000 – ₹6,000 / mo",
            "preferred_timing": "Morning (7 AM – 10 AM)",
        },
    )
    assert student_res.status_code == 201, student_res.text

    s_user = UserRepository(db_session).get_by_email("dynstudent@example.com")
    assert s_user is not None
    assert s_user.student_profile is not None
    assert s_user.student_profile.city == "Pune"
    assert s_user.student_profile.subjects_needed == ["Physics", "Organic Chemistry"]
    assert s_user.student_profile.monthly_budget == "₹4,000 – ₹6,000 / mo"


def test_email_verification_and_resend_flow(client: TestClient, monkeypatch) -> None:
    sent_links: list[str] = []

    def fake_send_verification(self, *, to_email: str, full_name: str, verification_link: str) -> bool:
        sent_links.append(verification_link)
        return True

    monkeypatch.setattr(EmailService, "send_verification_email", fake_send_verification)

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Verify Student",
            "email": "verify.me@example.com",
            "password": "StrongPass1",
            "role": "student",
        },
    )
    assert reg_res.status_code == 201, reg_res.text
    assert reg_res.json()["user"]["is_verified"] is False
    assert len(sent_links) == 1

    # Unverified user cannot log in
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"email": "verify.me@example.com", "password": "StrongPass1"},
    )
    assert blocked_login.status_code == 403
    assert "verify" in blocked_login.json()["detail"].lower()
    assert settings.COOKIE_NAME not in blocked_login.cookies

    # Resend verification invalidates old token and sends a new one
    resend_res = client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "verify.me@example.com"},
    )
    assert resend_res.status_code == 200
    assert len(sent_links) == 2

    old_token = parse_qs(urlparse(sent_links[0]).query)["token"][0]
    new_token = parse_qs(urlparse(sent_links[1]).query)["token"][0]
    assert old_token != new_token

    # Old token should be rejected
    old_verify = client.post("/api/v1/auth/verify-email", json={"token": old_token})
    assert old_verify.status_code == 400

    # New token verifies the user
    ok_verify = client.post("/api/v1/auth/verify-email", json={"token": new_token})
    assert ok_verify.status_code == 200

    # Token is single-use
    reused_verify = client.post("/api/v1/auth/verify-email", json={"token": new_token})
    assert reused_verify.status_code == 400

    # Verified user can now log in
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "verify.me@example.com", "password": "StrongPass1"},
    )
    assert ok_login.status_code == 200
    assert settings.COOKIE_NAME in ok_login.cookies
    assert ok_login.json()["user"]["is_verified"] is True
