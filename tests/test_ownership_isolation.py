"""Ownership isolation and role-scope tests for E-Filing and Médiation.

These tests run against an isolated temporary SQLite database so they never
pollute the local ``almoustachar.db`` used by the demo.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base, get_db
from backend.main import app

# Ensure both model modules are registered on Base.metadata.
from backend.models import efiling as _efiling_models  # noqa: F401
from backend.models import mediation as _mediation_models  # noqa: F401


CITIZEN_A = ("citoyen@almoustachar.ma", "Password123!")
CITIZEN_B = ("citoyen2@almoustachar.ma", "Citoyen2026!")
LAWYER_A = ("avocat@almoustachar.ma", "Avocat2026!")
LAWYER_B = ("juriste@almoustachar.ma", "Juriste2026!")
ADMIN = ("admin@almoustachar.ma", "Admin2026!")


@pytest.fixture()
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'ownership.db'}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app, raise_server_exceptions=True)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _login(client: TestClient, account):
    email, password = account
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _efiling_payload(subject: str):
    return {
        "court_type": "commerce",
        "city": "Casablanca",
        "case_category": "commercial",
        "plaintiff_name": "Partie Demandeur",
        "defendant_name": "Partie Défendeur",
        "claim_subject": subject,
        "language": "fr",
    }


def _mediation_payload(subject: str):
    return {
        "mediator_name": "Me Médiateur Test",
        "party_one_name": "Partie Alpha",
        "party_two_name": "Partie Beta",
        "dispute_subject": subject,
        "mutual_concessions": "Accord amiable de test.",
        "language": "fr",
    }


def _references(client: TestClient, path: str, headers) -> set[str]:
    res = client.get(path, headers=headers)
    assert res.status_code == 200, res.text
    return {row["reference"] for row in res.json()}


def test_personal_endpoints_require_authentication(client):
    assert client.get("/api/v1/efiling").status_code == 401
    assert client.get("/api/v1/mediation").status_code == 401
    assert client.post("/api/v1/efiling", json=_efiling_payload("Test")).status_code == 401
    assert client.post("/api/v1/mediation", json=_mediation_payload("Test")).status_code == 401


def test_efiling_citizen_isolation_and_admin_global_access(client):
    citizen_a = _login(client, CITIZEN_A)
    citizen_b = _login(client, CITIZEN_B)
    admin = _login(client, ADMIN)

    ref_a = client.post(
        "/api/v1/efiling", headers=citizen_a, json=_efiling_payload("Dossier A")
    ).json()["reference"]
    ref_b = client.post(
        "/api/v1/efiling", headers=citizen_b, json=_efiling_payload("Dossier B")
    ).json()["reference"]

    assert _references(client, "/api/v1/efiling", citizen_a) == {ref_a}
    assert _references(client, "/api/v1/efiling", citizen_b) == {ref_b}

    # Direct reference access must not leak the other citizen's dossier.
    assert client.get(f"/api/v1/efiling/{ref_a}", headers=citizen_a).status_code == 200
    assert client.get(f"/api/v1/efiling/{ref_b}", headers=citizen_a).status_code == 404
    assert client.get(f"/api/v1/efiling/{ref_a}", headers=citizen_b).status_code == 404

    # A citizen cannot mutate an official status.
    patch = client.patch(
        f"/api/v1/efiling/{ref_a}/status",
        headers=citizen_b,
        json={"status": "registered"},
    )
    assert patch.status_code == 403

    # Admin keeps global visibility.
    assert _references(client, "/api/v1/efiling", admin) == {ref_a, ref_b}
    assert client.get(f"/api/v1/efiling/{ref_a}", headers=admin).status_code == 200
    assert client.get(f"/api/v1/efiling/{ref_b}", headers=admin).status_code == 200


def test_mediation_citizen_isolation_lawyer_scope_and_admin_assignment(client):
    citizen_a = _login(client, CITIZEN_A)
    citizen_b = _login(client, CITIZEN_B)
    lawyer_a = _login(client, LAWYER_A)
    lawyer_b = _login(client, LAWYER_B)
    admin = _login(client, ADMIN)

    ref_a = client.post(
        "/api/v1/mediation", headers=citizen_a, json=_mediation_payload("Accord A")
    ).json()["reference"]
    ref_b = client.post(
        "/api/v1/mediation", headers=citizen_b, json=_mediation_payload("Accord B")
    ).json()["reference"]

    assert _references(client, "/api/v1/mediation", citizen_a) == {ref_a}
    assert _references(client, "/api/v1/mediation", citizen_b) == {ref_b}
    assert client.get(f"/api/v1/mediation/{ref_b}", headers=citizen_a).status_code == 404

    # Unassigned agreements form the shared lawyer treatment pool.
    assert _references(client, "/api/v1/mediation", lawyer_a) == {ref_a, ref_b}
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=lawyer_a).status_code == 200

    # A lawyer updating an unassigned agreement claims it and writes a trace.
    updated = client.patch(
        f"/api/v1/mediation/{ref_a}/status",
        headers=lawyer_a,
        json={"status": "Homologué"},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["assigned_lawyer_id"] == "usr_avocat_01"
    assert len(body["traces"]) == 2

    # The other lawyer loses access to the now-assigned agreement.
    assert ref_a not in _references(client, "/api/v1/mediation", lawyer_b)
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=lawyer_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/mediation/{ref_a}/status",
            headers=lawyer_b,
            json={"status": "Rejeté"},
        ).status_code
        == 404
    )

    # Admin can reassign the agreement to the second lawyer.
    reassigned = client.patch(
        f"/api/v1/mediation/{ref_a}/assign",
        headers=admin,
        json={"assigned_lawyer_id": "usr_juriste_oumbarek"},
    )
    assert reassigned.status_code == 200
    assert reassigned.json()["assigned_lawyer_id"] == "usr_juriste_oumbarek"

    assert ref_a in _references(client, "/api/v1/mediation", lawyer_b)
    assert ref_a not in _references(client, "/api/v1/mediation", lawyer_a)
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=lawyer_a).status_code == 404
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=lawyer_b).status_code == 200

    # Ownership remains visible to the original citizen and hidden from the other.
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=citizen_a).status_code == 200
    assert client.get(f"/api/v1/mediation/{ref_a}", headers=citizen_b).status_code == 404

    # Admin keeps global access and can audit traces.
    assert _references(client, "/api/v1/mediation", admin) == {ref_a, ref_b}
    admin_detail = client.get(f"/api/v1/mediation/{ref_a}", headers=admin).json()
    assert len(admin_detail["traces"]) >= 3


def test_efiling_assignment_restricts_other_lawyers(client):
    admin = _login(client, ADMIN)
    lawyer_a = _login(client, LAWYER_A)
    lawyer_b = _login(client, LAWYER_B)

    created = client.post(
        "/api/v1/efiling",
        headers=admin,
        json={**_efiling_payload("Dossier assigné"), "assigned_lawyer_id": "usr_avocat_01"},
    )
    assert created.status_code == 201
    ref = created.json()["reference"]

    assert ref in _references(client, "/api/v1/efiling", lawyer_a)
    assert ref not in _references(client, "/api/v1/efiling", lawyer_b)
    assert client.get(f"/api/v1/efiling/{ref}", headers=lawyer_b).status_code == 404

    # A lawyer cannot perform the admin-only assignment action.
    forbidden = client.patch(
        f"/api/v1/efiling/{ref}/assign",
        headers=lawyer_a,
        json={"assigned_lawyer_id": "usr_juriste_oumbarek"},
    )
    assert forbidden.status_code == 403

    # Admin reassigns it; the perimeter follows immediately.
    reassigned = client.patch(
        f"/api/v1/efiling/{ref}/assign",
        headers=admin,
        json={"assigned_lawyer_id": "usr_juriste_oumbarek"},
    )
    assert reassigned.status_code == 200
    assert ref not in _references(client, "/api/v1/efiling", lawyer_a)
    assert ref in _references(client, "/api/v1/efiling", lawyer_b)
    assert client.get(f"/api/v1/efiling/{ref}", headers=lawyer_b).status_code == 200


def test_admin_lawyer_directory_is_privileged(client):
    admin = _login(client, ADMIN)
    citizen = _login(client, CITIZEN_A)
    lawyer = _login(client, LAWYER_A)

    assert client.get("/api/v1/auth/lawyers", headers=citizen).status_code == 403
    assert client.get("/api/v1/auth/lawyers", headers=lawyer).status_code == 403
    assert client.get("/api/v1/auth/lawyers").status_code == 403

    res = client.get("/api/v1/auth/lawyers", headers=admin)
    assert res.status_code == 200
    ids = {row["user_id"] for row in res.json()}
    assert {"usr_avocat_01", "usr_juriste_oumbarek"}.issubset(ids)
    assert all(row["role"] == "juriste" for row in res.json())
