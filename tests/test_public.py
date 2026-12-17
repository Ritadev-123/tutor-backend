from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.seeders import UserSeeder


def test_public_highlights_accessible_without_auth(
    client: TestClient, db_session: Session
) -> None:
    UserSeeder().run(db_session)

    res = client.get("/api/v1/public/highlights?limit=6")
    assert res.status_code == 200, res.text
    data = res.json()
    assert len(data["mentors"]) == 6
    assert len(data["students"]) == 6
    assert all(m["verification_status"] == "verified" for m in data["mentors"])
    assert all(s["status"] == "active" for s in data["students"])
