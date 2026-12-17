from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import PasswordManager
from app.models.tutor_profile import TutorProfile, VerificationStatus
from app.models.user import User, UserRole
from tests.test_auth import _register_and_login


def _seed_tutor(
    db: Session,
    *,
    full_name: str,
    email: str,
    subjects: list[str],
    experience_years: int,
    hourly_fee: int,
    monthly_fee: int,
    teaching_mode: str = "Online",
    city: str = "Pune",
    target_level: str = "JEE / NEET",
    status: VerificationStatus = VerificationStatus.VERIFIED,
    is_active: bool = True,
) -> TutorProfile:
    user = User(
        full_name=full_name,
        email=email,
        password_hash=PasswordManager.hash_password("StrongPass1"),
        role=UserRole.TEACHER,
        is_active=is_active,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    profile = TutorProfile(
        user_id=user.id,
        headline=f"{full_name} Mentor",
        qualification="M.Tech",
        target_level=target_level,
        experience_years=experience_years,
        subjects=subjects,
        teaching_mode=teaching_mode,
        city=city,
        hourly_fee=hourly_fee,
        monthly_fee=monthly_fee,
        verification_status=status,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def test_student_tutor_listing_filters_and_pagination(
    client: TestClient, db_session: Session
) -> None:
    _register_and_login(
        client,
        full_name="Listing Student",
        email="listing.student@example.com",
        role="student",
    )

    # Create 12 verified active tutors + 1 pending + 1 inactive
    for idx in range(1, 13):
        _seed_tutor(
            db_session,
            full_name=f"Verified Tutor {idx:02d}",
            email=f"verified.tutor.{idx}@example.com",
            subjects=["Physics"] if idx <= 6 else ["Mathematics"],
            experience_years=idx,
            hourly_fee=500 + idx * 50,
            monthly_fee=4000 + idx * 300,
            teaching_mode="Online" if idx % 2 == 0 else "Both",
            city="Delhi" if idx <= 6 else "Mumbai",
            target_level="JEE / NEET" if idx <= 8 else "Class 11–12",
            status=VerificationStatus.VERIFIED,
            is_active=True,
        )

    pending_profile = _seed_tutor(
        db_session,
        full_name="Pending Tutor",
        email="pending.tutor@example.com",
        subjects=["HiddenSubject"],
        experience_years=10,
        hourly_fee=400,
        monthly_fee=3000,
        status=VerificationStatus.PENDING,
    )
    _seed_tutor(
        db_session,
        full_name="Inactive Tutor",
        email="inactive.tutor@example.com",
        subjects=["InactiveSubject"],
        experience_years=10,
        hourly_fee=400,
        monthly_fee=3000,
        status=VerificationStatus.VERIFIED,
        is_active=False,
    )

    # Dynamic filters should only include verified & active tutors
    filters_res = client.get("/api/v1/tutors/filters")
    assert filters_res.status_code == 200
    filters_data = filters_res.json()
    assert "Physics" in filters_data["subjects"]
    assert "Mathematics" in filters_data["subjects"]
    assert "HiddenSubject" not in filters_data["subjects"]
    assert "InactiveSubject" not in filters_data["subjects"]
    assert len(filters_data["fee_types"]) == 2
    assert len(filters_data["hourly_budgets"]) >= 2
    assert len(filters_data["monthly_budgets"]) >= 2
    assert len(filters_data["experience_options"]) >= 2
    assert any(opt["value"] == "newest" for opt in filters_data["sort_options"])

    # Page 1 should return 10 tutors, total=12, total_pages=2
    page1_res = client.get("/api/v1/tutors?page=1&per_page=10")
    assert page1_res.status_code == 200
    page1 = page1_res.json()
    assert page1["total"] == 12
    assert page1["page"] == 1
    assert page1["per_page"] == 10
    assert page1["total_pages"] == 2
    assert len(page1["items"]) == 10

    # Page 2 should return remaining 2 tutors
    page2_res = client.get("/api/v1/tutors?page=2&per_page=10")
    assert page2_res.status_code == 200
    page2 = page2_res.json()
    assert len(page2["items"]) == 2

    # Filter by subject + min_experience + max_budget
    filtered_res = client.get(
        "/api/v1/tutors?subjects=Physics&min_experience=4&billing_mode=hourly&max_budget=800"
    )
    assert filtered_res.status_code == 200
    filtered = filtered_res.json()
    # Tutors 4,5,6 have Physics, exp 4..6, hourly_fee 700, 750, 800
    assert filtered["total"] == 3
    assert all("Physics" in item["subjects"] for item in filtered["items"])

    # Filter by monthly budget
    monthly_res = client.get(
        "/api/v1/tutors?billing_mode=monthly&max_budget=4600&sort_by=fee_low"
    )
    assert monthly_res.status_code == 200
    monthly = monthly_res.json()
    assert monthly["total"] == 2  # idx 1 (4300), idx 2 (4600)
    assert monthly["items"][0]["monthly_fee"] <= monthly["items"][1]["monthly_fee"]

    # Detail endpoint returns 404 for pending tutor, 200 for verified tutor
    assert client.get(f"/api/v1/tutors/{pending_profile.id}").status_code == 404
    newest_res = client.get("/api/v1/tutors?sort_by=newest&per_page=10")
    assert newest_res.status_code == 200
    assert newest_res.json()["items"][0]["full_name"] == "Verified Tutor 12"

    verified_id = page1["items"][0]["id"]
    detail_res = client.get(f"/api/v1/tutors/{verified_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == verified_id
