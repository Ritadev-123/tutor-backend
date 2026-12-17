from sqlalchemy import String, case, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.tutor_profile import TutorProfile, VerificationStatus
from app.models.user import User, UserRole
from app.repositories.base import BaseRepository


class TutorRepository(BaseRepository[TutorProfile]):
    """Repository for TutorProfile queries with joined User data."""

    def __init__(self, db: Session) -> None:
        super().__init__(TutorProfile, db)

    def get_by_id_with_user(self, profile_id: int) -> TutorProfile | None:
        stmt = (
            select(TutorProfile)
            .options(joinedload(TutorProfile.user))
            .where(TutorProfile.id == profile_id)
        )
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> TutorProfile | None:
        stmt = select(TutorProfile).where(TutorProfile.user_id == user_id)
        return self.db.scalar(stmt)

    def list_with_user(
        self,
        *,
        status_filter: VerificationStatus | None = None,
        search: str | None = None,
    ) -> list[TutorProfile]:
        stmt = (
            select(TutorProfile)
            .join(TutorProfile.user)
            .options(joinedload(TutorProfile.user))
            .order_by(TutorProfile.id.desc())
        )
        if status_filter is not None:
            stmt = stmt.where(TutorProfile.verification_status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                    TutorProfile.city.ilike(term),
                    TutorProfile.qualification.ilike(term),
                )
            )
        return list(self.db.scalars(stmt).all())

    def _verified_base_stmt(self):
        return (
            select(TutorProfile)
            .join(TutorProfile.user)
            .options(joinedload(TutorProfile.user))
            .where(
                User.role == UserRole.TEACHER,
                User.is_active.is_(True),
                TutorProfile.verification_status == VerificationStatus.VERIFIED,
            )
        )

    def get_verified_by_id(self, profile_id: int) -> TutorProfile | None:
        stmt = self._verified_base_stmt().where(TutorProfile.id == profile_id)
        return self.db.scalar(stmt)

    def list_verified_tutors(
        self,
        *,
        search: str | None = None,
        subjects: list[str] | None = None,
        min_experience: int | None = None,
        teaching_mode: str | None = None,
        level: str | None = None,
        billing_mode: str = "hourly",
        max_budget: int | None = None,
        sort_by: str = "best_match",
        page: int = 1,
        per_page: int = 10,
        student_subjects: list[str] | None = None,
        student_city: str | None = None,
        student_mode: str | None = None,
    ) -> tuple[list[TutorProfile], int]:
        stmt = self._verified_base_stmt()

        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    TutorProfile.headline.ilike(term),
                    TutorProfile.qualification.ilike(term),
                    TutorProfile.city.ilike(term),
                    TutorProfile.target_level.ilike(term),
                    TutorProfile.bio.ilike(term),
                    cast(TutorProfile.subjects, String).ilike(term),
                )
            )

        clean_subjects = [s.strip() for s in (subjects or []) if s.strip()]
        if clean_subjects:
            stmt = stmt.where(
                or_(
                    *[
                        cast(TutorProfile.subjects, String).ilike(f"%{sub}%")
                        for sub in clean_subjects
                    ]
                )
            )

        if min_experience is not None and min_experience > 0:
            stmt = stmt.where(TutorProfile.experience_years >= min_experience)

        if teaching_mode and teaching_mode.strip() and teaching_mode.lower() != "all":
            mode_val = teaching_mode.strip()
            if mode_val.lower() in {"online", "offline"}:
                stmt = stmt.where(
                    or_(
                        TutorProfile.teaching_mode.ilike(mode_val),
                        TutorProfile.teaching_mode.ilike("Both"),
                    )
                )
            else:
                stmt = stmt.where(TutorProfile.teaching_mode.ilike(mode_val))

        if level and level.strip() and level.lower() != "all levels":
            stmt = stmt.where(TutorProfile.target_level.ilike(f"%{level.strip()}%"))

        if max_budget is not None and max_budget > 0:
            if billing_mode == "monthly":
                stmt = stmt.where(TutorProfile.monthly_fee <= max_budget)
            else:
                stmt = stmt.where(TutorProfile.hourly_fee <= max_budget)

        total = self.db.scalar(
            select(func.count()).select_from(stmt.order_by(None).subquery())
        ) or 0

        fee_col = (
            TutorProfile.monthly_fee
            if billing_mode == "monthly"
            else TutorProfile.hourly_fee
        )
        if sort_by == "fee_low":
            stmt = stmt.order_by(fee_col.asc(), TutorProfile.id.asc())
        elif sort_by == "fee_high":
            stmt = stmt.order_by(fee_col.desc(), TutorProfile.id.asc())
        elif sort_by == "experience_high":
            stmt = stmt.order_by(
                TutorProfile.experience_years.desc(), TutorProfile.id.asc()
            )
        elif sort_by == "newest":
            stmt = stmt.order_by(
                TutorProfile.created_at.desc(), TutorProfile.id.desc()
            )
        else:
            score_terms = []
            if student_city and student_city.strip():
                score_terms.append(
                    case(
                        (TutorProfile.city.ilike(student_city.strip()), 3),
                        else_=0,
                    )
                )
            if student_mode and student_mode.strip():
                score_terms.append(
                    case(
                        (
                            or_(
                                TutorProfile.teaching_mode.ilike(student_mode.strip()),
                                TutorProfile.teaching_mode.ilike("Both"),
                            ),
                            2,
                        ),
                        else_=0,
                    )
                )
            for sub in student_subjects or []:
                if sub.strip():
                    score_terms.append(
                        case(
                            (
                                cast(TutorProfile.subjects, String).ilike(
                                    f"%{sub.strip()}%"
                                ),
                                4,
                            ),
                            else_=0,
                        )
                    )
            if score_terms:
                match_score = sum(score_terms)
                stmt = stmt.order_by(
                    match_score.desc(),
                    TutorProfile.experience_years.desc(),
                    TutorProfile.id.asc(),
                )
            else:
                stmt = stmt.order_by(
                    TutorProfile.experience_years.desc(), TutorProfile.id.asc()
                )

        offset = max(0, (page - 1) * per_page)
        items = list(self.db.scalars(stmt.offset(offset).limit(per_page)).all())
        return items, int(total)

    @staticmethod
    def _build_budget_choices(fees: list[int], suffix: str) -> list[dict]:
        choices: list[dict] = [{"value": 0, "label": "Any budget"}]
        unique_fees = sorted({f for f in fees if f > 0})
        if not unique_fees:
            return choices
        # Pick up to 4 representative thresholds from actual tutor fees
        if len(unique_fees) <= 4:
            selected = unique_fees
        else:
            step = (len(unique_fees) - 1) / 3
            selected = sorted({unique_fees[round(i * step)] for i in range(4)})
        for amount in selected:
            choices.append({"value": amount, "label": f"Up to ₹{amount:,}/{suffix}"})
        return choices

    def get_verified_filter_options(self) -> dict:
        rows = self.db.scalars(self._verified_base_stmt()).all()
        subjects_set: set[str] = set()
        levels_set: set[str] = set()
        modes_set: set[str] = set()
        cities_set: set[str] = set()
        hourly_fees: list[int] = []
        monthly_fees: list[int] = []
        max_exp = 0

        for row in rows:
            for sub in row.subjects or []:
                clean_sub = sub.strip()
                if clean_sub:
                    subjects_set.add(clean_sub)
            if row.target_level:
                for lvl in row.target_level.split(","):
                    clean_lvl = lvl.strip()
                    if clean_lvl:
                        levels_set.add(clean_lvl)
            if row.teaching_mode and row.teaching_mode.strip():
                modes_set.add(row.teaching_mode.strip())
            if row.city and row.city.strip():
                cities_set.add(row.city.strip())
            if row.hourly_fee and row.hourly_fee > 0:
                hourly_fees.append(row.hourly_fee)
            if row.monthly_fee and row.monthly_fee > 0:
                monthly_fees.append(row.monthly_fee)
            if row.experience_years and row.experience_years > max_exp:
                max_exp = row.experience_years

        experience_options = [{"value": 0, "label": "Any experience"}]
        for threshold in (1, 3, 5, 7, 10):
            if max_exp >= threshold:
                experience_options.append(
                    {"value": threshold, "label": f"{threshold}+ years"}
                )

        return {
            "subjects": sorted(subjects_set, key=str.lower),
            "levels": sorted(levels_set, key=str.lower),
            "teaching_modes": sorted(modes_set, key=str.lower),
            "cities": sorted(cities_set, key=str.lower),
            "fee_types": [
                {"value": "hourly", "label": "Hourly Fee"},
                {"value": "monthly", "label": "Monthly Plan"},
            ],
            "hourly_budgets": self._build_budget_choices(hourly_fees, "hr"),
            "monthly_budgets": self._build_budget_choices(monthly_fees, "mo"),
            "experience_options": experience_options,
            "sort_options": [
                {"value": "best_match", "label": "Best Match"},
                {"value": "fee_low", "label": "Lowest Fee"},
                {"value": "fee_high", "label": "Highest Fee"},
                {"value": "experience_high", "label": "Most Experienced"},
                {"value": "newest", "label": "Newest Tutors"},
            ],
        }
