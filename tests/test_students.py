from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import PasswordManager
from app.models.student_profile import StudentProfile, StudentStatus
from app.models.user import User, UserRole
from tests.test_auth import _register_and_login


def _seed_student(
    db: Session,
    *,
    full_name: str,
    email: str,
    subjects_needed: list[str],
    monthly_budget: str,
    learning_mode: str = "Online",
    city: str = "Pune",
    target_level: str = "JEE Advanced 2026",
    status: StudentStatus = StudentStatus.ACTIVE,
    is_active: bool = True,
) -> StudentProfile:
    user = User(
        full_name=full_name,
        email=email,
        password_hash=PasswordManager.hash_password("StrongPass1"),
        role=UserRole.STUDENT,
        is_active=is_active,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    profile = StudentProfile(
        user_id=user.id,
        target_level=target_level,
        school_or_college="Test High School",
        subjects_needed=subjects_needed,
        learning_mode=learning_mode,
        city=city,
        monthly_budget=monthly_budget,
        status=status,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def test_tutor_student_listing_filters_and_pagination(
    client: TestClient, db_session: Session
) -> None:
    _register_and_login(
        client,
        full_name="Listing Teacher",
        email="listing.teacher@example.com",
        role="teacher",
    )

    for idx in range(1, 13):
        _seed_student(
            db_session,
            full_name=f"Active Student {idx:02d}",
            email=f"active.student.{idx}@example.com",
            subjects_needed=["Physics"] if idx <= 6 else ["Mathematics"],
            monthly_budget=f"₹{3000 + idx * 500}/mo",
            learning_mode="Online" if idx % 2 == 0 else "Both",
            city="Delhi" if idx <= 6 else "Mumbai",
            target_level="JEE Advanced 2026" if idx <= 8 else "Class 12 CBSE",
            status=StudentStatus.ACTIVE,
            is_active=True,
        )

    suspended_profile = _seed_student(
        db_session,
        full_name="Suspended Student",
        email="suspended.student@example.com",
        subjects_needed=["HiddenStudentSubject"],
        monthly_budget="₹9000/mo",
        status=StudentStatus.SUSPENDED,
    )
    _seed_student(
        db_session,
        full_name="Inactive Student",
        email="inactive.student@example.com",
        subjects_needed=["InactiveStudentSubject"],
        monthly_budget="₹9000/mo",
        status=StudentStatus.ACTIVE,
        is_active=False,
    )

    # Dynamic filters should only include active students
    filters_res = client.get("/api/v1/students/filters")
    assert filters_res.status_code == 200
    filters_data = filters_res.json()
    assert "Physics" in filters_data["subjects"]
    assert "Mathematics" in filters_data["subjects"]
    assert "HiddenStudentSubject" not in filters_data["subjects"]
    assert "InactiveStudentSubject" not in filters_data["subjects"]
    assert filters_data["chips"][0]["count"] == 12
    assert len(filters_data["budget_options"]) >= 2
    assert any(opt["value"] == "newest" for opt in filters_data["sort_options"])

    # Page 1 should return 10 students, total=12, total_pages=2
    page1_res = client.get("/api/v1/students?page=1&per_page=10")
    assert page1_res.status_code == 200
    page1 = page1_res.json()
    assert page1["total"] == 12
    assert page1["page"] == 1
    assert page1["per_page"] == 10
    assert page1["total_pages"] == 2
    assert len(page1["items"]) == 10

    # Page 2 should return remaining 2 students
    page2_res = client.get("/api/v1/students?page=2&per_page=10")
    assert page2_res.status_code == 200
    assert len(page2_res.json()["items"]) == 2

    # Filter by subject + min_budget
    filtered_res = client.get(
        "/api/v1/students?subjects=Physics&min_budget=5500&sort_by=budget_high"
    )
    assert filtered_res.status_code == 200
    filtered = filtered_res.json()
    # idx 5 (5500) and idx 6 (6000)
    assert filtered["total"] == 2
    assert filtered["items"][0]["full_name"] == "Active Student 06"

    # Sort by newest
    newest_res = client.get("/api/v1/students?sort_by=newest&per_page=10")
    assert newest_res.status_code == 200
    assert newest_res.json()["items"][0]["full_name"] == "Active Student 12"

    # Detail endpoint returns 404 for suspended student, 200 for active student
    assert client.get(f"/api/v1/students/{suspended_profile.id}").status_code == 404
    active_id = page1["items"][0]["id"]
    detail_res = client.get(f"/api/v1/students/{active_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == active_id
