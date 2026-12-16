from sqlalchemy.orm import Session

from app.core.security import PasswordManager
from app.models.student_profile import StudentStatus
from app.models.tutor_profile import VerificationStatus
from app.models.user import UserRole
from app.repositories.student_repository import StudentRepository
from app.repositories.tutor_repository import TutorRepository
from app.repositories.user_repository import UserRepository
from app.seeders.base import BaseSeeder


class UserSeeder(BaseSeeder):
    """Seeds Admin, Tutors (with TutorProfile), and Students (with StudentProfile)."""

    ADMIN_USERS = [
        {
            "full_name": "TutionWorld Admin",
            "email": "admin@tutionworld.com",
            "mobile": "+91 90000 00001",
            "password": "Password@123",
        }
    ]

    TUTOR_USERS = [
        {
            "full_name": "Ananya Deshmukh",
            "email": "teacher@tutionworld.com",
            "mobile": "+91 98204 51230",
            "password": "Password@123",
            "headline": "M.Sc. Physics, IIT Bombay · Ex-FIITJEE Senior Faculty",
            "qualification": "M.Sc. Physics, IIT Bombay",
            "experience_years": 7,
            "subjects": ["JEE Physics", "Mechanics", "Electromagnetism"],
            "teaching_mode": "Both",
            "city": "New Delhi",
            "hourly_fee": 850,
            "monthly_fee": 5400,
            "plan_name": "Yearly",
            "verification_status": VerificationStatus.VERIFIED,
        },
    ]

    STUDENT_USERS = [
        {
            "full_name": "Aarav Kapoor",
            "email": "student@tutionworld.com",
            "mobile": "+91 98765 43210",
            "password": "Password@123",
            "target_level": "JEE Advanced 2026",
            "school_or_college": "Delhi Public School",
            "subjects_needed": ["Physics", "Mathematics"],
            "learning_mode": "Online",
            "city": "Pune",
            "monthly_budget": "₹5,500/mo",
            "plan_name": "Pro Student",
            "status": StudentStatus.ACTIVE,
        },
    ]

    def run(self, db: Session) -> None:
        user_repo = UserRepository(db)
        tutor_repo = TutorRepository(db)
        student_repo = StudentRepository(db)

        for item in self.ADMIN_USERS:
            if not user_repo.get_by_email(item["email"]):
                user_repo.create(
                    {
                        "full_name": item["full_name"],
                        "email": item["email"],
                        "mobile": item["mobile"],
                        "password_hash": PasswordManager.hash_password(item["password"]),
                        "role": UserRole.ADMIN,
                        "is_active": True,
                        "is_verified": True,
                    }
                )

        for item in self.TUTOR_USERS:
            user = user_repo.get_by_email(item["email"])
            if not user:
                user = user_repo.create(
                    {
                        "full_name": item["full_name"],
                        "email": item["email"],
                        "mobile": item["mobile"],
                        "password_hash": PasswordManager.hash_password(item["password"]),
                        "role": UserRole.TEACHER,
                        "is_active": item["verification_status"] != VerificationStatus.SUSPENDED,
                        "is_verified": item["verification_status"] == VerificationStatus.VERIFIED,
                    }
                )
            if not tutor_repo.get_by_user_id(user.id):
                tutor_repo.create(
                    {
                        "user_id": user.id,
                        "headline": item["headline"],
                        "qualification": item["qualification"],
                        "experience_years": item["experience_years"],
                        "subjects": item["subjects"],
                        "teaching_mode": item["teaching_mode"],
                        "city": item["city"],
                        "hourly_fee": item["hourly_fee"],
                        "monthly_fee": item["monthly_fee"],
                        "plan_name": item["plan_name"],
                        "verification_status": item["verification_status"],
                    }
                )

        for item in self.STUDENT_USERS:
            user = user_repo.get_by_email(item["email"])
            if not user:
                user = user_repo.create(
                    {
                        "full_name": item["full_name"],
                        "email": item["email"],
                        "mobile": item["mobile"],
                        "password_hash": PasswordManager.hash_password(item["password"]),
                        "role": UserRole.STUDENT,
                        "is_active": item["status"] != StudentStatus.SUSPENDED,
                        "is_verified": True,
                    }
                )
            if not student_repo.get_by_user_id(user.id):
                student_repo.create(
                    {
                        "user_id": user.id,
                        "target_level": item["target_level"],
                        "school_or_college": item["school_or_college"],
                        "subjects_needed": item["subjects_needed"],
                        "learning_mode": item["learning_mode"],
                        "city": item["city"],
                        "monthly_budget": item["monthly_budget"],
                        "plan_name": item["plan_name"],
                        "status": item["status"],
                    }
                )
