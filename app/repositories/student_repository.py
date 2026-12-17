import re
from collections import Counter

from sqlalchemy import Integer, String, case, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.student_profile import StudentProfile, StudentStatus
from app.models.user import User, UserRole
from app.repositories.base import BaseRepository


class StudentRepository(BaseRepository[StudentProfile]):
    """Repository for StudentProfile queries with joined User data."""

    def __init__(self, db: Session) -> None:
        super().__init__(StudentProfile, db)

    def get_by_id_with_user(self, profile_id: int) -> StudentProfile | None:
        stmt = (
            select(StudentProfile)
            .options(joinedload(StudentProfile.user))
            .where(StudentProfile.id == profile_id)
        )
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> StudentProfile | None:
        stmt = select(StudentProfile).where(StudentProfile.user_id == user_id)
        return self.db.scalar(stmt)

    def list_with_user(
        self,
        *,
        status_filter: StudentStatus | None = None,
        search: str | None = None,
    ) -> list[StudentProfile]:
        stmt = (
            select(StudentProfile)
            .join(StudentProfile.user)
            .options(joinedload(StudentProfile.user))
            .order_by(StudentProfile.id.desc())
        )
        if status_filter is not None:
            stmt = stmt.where(StudentProfile.status == status_filter)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    User.email.ilike(term),
                    StudentProfile.city.ilike(term),
                    StudentProfile.target_level.ilike(term),
                )
            )
        return list(self.db.scalars(stmt).all())

    def _active_base_stmt(self):
        return (
            select(StudentProfile)
            .join(StudentProfile.user)
            .options(joinedload(StudentProfile.user))
            .where(
                User.role == UserRole.STUDENT,
                User.is_active.is_(True),
                StudentProfile.status == StudentStatus.ACTIVE,
            )
        )

    @staticmethod
    def _parse_budget(raw: str | None) -> int:
        if not raw:
            return 0
        digits = re.sub(r"[^\d]", "", raw)
        return int(digits) if digits else 0

    def _budget_sql_expr(self):
        base = func.coalesce(StudentProfile.monthly_budget, "")
        dialect_name = self.db.get_bind().dialect.name
        if dialect_name == "postgresql":
            cleaned = func.regexp_replace(base, r"[^0-9]", "", "g")
        else:
            cleaned = base
            for ch in ("₹", ",", "/mo", "/hr", " "):
                cleaned = func.replace(cleaned, ch, "")
        return func.coalesce(cast(func.nullif(cleaned, ""), Integer), 0)

    def get_active_by_id(self, profile_id: int) -> StudentProfile | None:
        stmt = self._active_base_stmt().where(StudentProfile.id == profile_id)
        return self.db.scalar(stmt)

    def list_active_students(
        self,
        *,
        search: str | None = None,
        subjects: list[str] | None = None,
        level: str | None = None,
        learning_mode: str | None = None,
        min_budget: int | None = None,
        sort_by: str = "best_match",
        page: int = 1,
        per_page: int = 10,
        tutor_subjects: list[str] | None = None,
        tutor_city: str | None = None,
        tutor_mode: str | None = None,
    ) -> tuple[list[StudentProfile], int]:
        stmt = self._active_base_stmt()

        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.full_name.ilike(term),
                    StudentProfile.school_or_college.ilike(term),
                    StudentProfile.city.ilike(term),
                    StudentProfile.target_level.ilike(term),
                    StudentProfile.bio.ilike(term),
                    cast(StudentProfile.subjects_needed, String).ilike(term),
                )
            )

        clean_subjects = [s.strip() for s in (subjects or []) if s.strip()]
        if clean_subjects:
            stmt = stmt.where(
                or_(
                    *[
                        cast(StudentProfile.subjects_needed, String).ilike(f"%{sub}%")
                        for sub in clean_subjects
                    ]
                )
            )

        if level and level.strip() and level.lower() != "all levels":
            stmt = stmt.where(StudentProfile.target_level.ilike(f"%{level.strip()}%"))

        if learning_mode and learning_mode.strip() and learning_mode.lower() != "all":
            mode_val = learning_mode.strip()
            if mode_val.lower() in {"online", "offline"}:
                stmt = stmt.where(
                    or_(
                        StudentProfile.learning_mode.ilike(mode_val),
                        StudentProfile.learning_mode.ilike("Both"),
                    )
                )
            else:
                stmt = stmt.where(StudentProfile.learning_mode.ilike(mode_val))

        budget_expr = self._budget_sql_expr()
        if min_budget is not None and min_budget > 0:
            stmt = stmt.where(budget_expr >= min_budget)

        total = (
            self.db.scalar(
                select(func.count()).select_from(stmt.order_by(None).subquery())
            )
            or 0
        )

        if sort_by == "budget_high":
            stmt = stmt.order_by(budget_expr.desc(), StudentProfile.id.asc())
        elif sort_by == "budget_low":
            stmt = stmt.order_by(budget_expr.asc(), StudentProfile.id.asc())
        elif sort_by == "newest":
            stmt = stmt.order_by(
                StudentProfile.created_at.desc(), StudentProfile.id.desc()
            )
        else:
            score_terms = []
            if tutor_city and tutor_city.strip():
                score_terms.append(
                    case(
                        (StudentProfile.city.ilike(tutor_city.strip()), 3),
                        else_=0,
                    )
                )
            if tutor_mode and tutor_mode.strip():
                score_terms.append(
                    case(
                        (
                            or_(
                                StudentProfile.learning_mode.ilike(tutor_mode.strip()),
                                StudentProfile.learning_mode.ilike("Both"),
                            ),
                            2,
                        ),
                        else_=0,
                    )
                )
            for sub in tutor_subjects or []:
                if sub.strip():
                    score_terms.append(
                        case(
                            (
                                cast(StudentProfile.subjects_needed, String).ilike(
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
                    budget_expr.desc(),
                    StudentProfile.id.asc(),
                )
            else:
                stmt = stmt.order_by(
                    StudentProfile.created_at.desc(), StudentProfile.id.asc()
                )

        offset = max(0, (page - 1) * per_page)
        items = list(self.db.scalars(stmt.offset(offset).limit(per_page)).all())
        return items, int(total)

    def get_active_filter_options(self) -> dict:
        rows = self.db.scalars(self._active_base_stmt()).all()
        subject_counts: Counter[str] = Counter()
        levels_set: set[str] = set()
        modes_set: set[str] = set()
        cities_set: set[str] = set()
        budgets: list[int] = []

        for row in rows:
            for sub in row.subjects_needed or []:
                clean_sub = sub.strip()
                if clean_sub:
                    subject_counts[clean_sub] += 1
            if row.target_level and row.target_level.strip():
                levels_set.add(row.target_level.strip())
            if row.learning_mode and row.learning_mode.strip():
                modes_set.add(row.learning_mode.strip())
            if row.city and row.city.strip():
                cities_set.add(row.city.strip())
            parsed_budget = self._parse_budget(row.monthly_budget)
            if parsed_budget > 0:
                budgets.append(parsed_budget)

        budget_options: list[dict] = [{"value": 0, "label": "Any budget"}]
        unique_budgets = sorted({b for b in budgets if b > 0})
        if unique_budgets:
            if len(unique_budgets) <= 4:
                selected = unique_budgets
            else:
                step = (len(unique_budgets) - 1) / 3
                selected = sorted({unique_budgets[round(i * step)] for i in range(4)})
            for amount in selected:
                budget_options.append(
                    {"value": amount, "label": f"₹{amount:,}+/mo"}
                )

        chips: list[dict] = [
            {
                "id": "all",
                "label": f"All Open Leads ({len(rows)})",
                "count": len(rows),
                "kind": "all",
                "value": "",
            }
        ]
        for sub, cnt in subject_counts.most_common(3):
            chips.append(
                {
                    "id": f"sub:{sub}",
                    "label": f"{sub} ({cnt})",
                    "count": cnt,
                    "kind": "subject",
                    "value": sub,
                }
            )

        return {
            "subjects": sorted(subject_counts.keys(), key=str.lower),
            "levels": sorted(levels_set, key=str.lower),
            "learning_modes": sorted(modes_set, key=str.lower),
            "cities": sorted(cities_set, key=str.lower),
            "budget_options": budget_options,
            "sort_options": [
                {"value": "best_match", "label": "Best Match"},
                {"value": "budget_high", "label": "Highest Budget"},
                {"value": "budget_low", "label": "Lowest Budget"},
                {"value": "newest", "label": "Newest Leads"},
            ],
            "chips": chips,
        }
