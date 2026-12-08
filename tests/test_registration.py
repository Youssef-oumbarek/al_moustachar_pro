import asyncio
import os
import secrets
import subprocess
import sys

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.config import settings
from backend.database import Base, get_db
from backend.main import app
from backend.models.user import User
from backend.routes.auth import DEMO_USERS


def test_import_does_not_create_sqlite_database(tmp_path):
    db = tmp_path / "import-only.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}"}
    subprocess.run([sys.executable, "-c", "import backend.main"], env=env, check=True, timeout=45)
    assert not db.exists()


def test_registration_and_citizen_isolation(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'registration.db'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(settings, "JWT_SECRET", secrets.token_hex(32))

    def test_db():
        with sessions() as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, test_db)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1/",
        ) as client:
            password = secrets.token_urlsafe(18)
            payload = dict(full_name="سلمى أمين", email=" A@Test.local ",
                           password=password, preferred_language="ar", role="admin")
            created = await client.post("auth/register", json=payload)
            assert created.status_code == 201
            profile = created.json()
            assert profile["role"] == "citoyen"
            assert profile["email"] == "a@test.local"
            assert profile["full_name"] == payload["full_name"]
            assert profile["id"] == profile["user_id"]
            assert password not in created.text
            with sessions() as session:
                stored = session.get(User, profile["id"])
                assert stored.password_hash.startswith("scrypt$")
                assert password not in stored.password_hash
                assert stored.preferred_language == "ar"
            a = {"Authorization": "Bearer " + profile["access_token"]}
            assert (await client.get("auth/me", headers=a)).json()["full_name"] == payload["full_name"]
            login = await client.post("auth/login", json={"email": "A@TEST.LOCAL", "password": password})
            assert login.status_code == 200
            assert login.json()["id"] == profile["id"]
            assert (await client.get("auth/lawyers", headers=a)).status_code == 403
            assert (await client.post("auth/register", json={**payload, "email": "a@test.local"})).status_code == 409
            invalid = await client.post("auth/register", json={**payload, "password": "short"})
            assert invalid.status_code == 422
            assert all("input" not in error for error in invalid.json()["detail"])
            assert (await client.post("auth/register", json={**payload, "email": "bad@address"})).status_code == 422
            for email, demo in DEMO_USERS.items():
                assert (await client.post("auth/register", json={**payload, "email": email})).status_code == 409
                demo_login = await client.post("auth/login", json={"email": email, "password": demo["password"]})
                assert demo_login.status_code == 200
                assert demo_login.json()["user_id"] == demo["user_id"]

            other = await client.post("auth/register", json={**payload, "email": "b@test.local", "role": "avocat"})
            assert other.status_code == 201
            assert other.json()["role"] == "citoyen"
            b = {"Authorization": "Bearer " + other.json()["access_token"]}
            records = {
                "efiling": dict(court_type="commerce", city="Rabat", case_category="commercial",
                               plaintiff_name="Partie A", defendant_name="Partie B", claim_subject="Test"),
                "mediation": dict(mediator_name="Médiateur", party_one_name="Partie A", party_two_name="Partie B",
                                 dispute_subject="Litige fictif", mutual_concessions="Accord fictif"),
            }
            for route, data in records.items():
                record = await client.post(route, headers=a, json=data)
                assert record.status_code == 201
                path = f"{route}/{record.json()['reference']}"
                assert (await client.get(path, headers=a)).json()["traces"]
                empty = await client.get(route, headers=b)
                assert empty.status_code == 200 and empty.json() == []
                assert (await client.get(path, headers=b)).status_code == 404
                denied = await client.patch(f"{path}/status", headers=b, json={"status": "closed"})
                assert denied.status_code == 403

    try:
        asyncio.run(exercise())
    finally:
        engine.dispose()
