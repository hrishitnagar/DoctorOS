import uuid
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import verify_password
from app.database.connection import get_db
from app.main import app
from app.models.user import User
from app.services import llm_extraction


def _valid_payload(suffix: str) -> dict:
    return {
        "name": f"Dr. Test {suffix}",
        "email": f"dr.test.{suffix}@example.com",
        "phone": "+91 9876543210",
        "medical_registration_number": f"MCI-TEST-{suffix}",
        "specialization": "Internal Medicine",
        "hospital_name": "DoctorOS Test Clinic",
        "password": "StrongPassword123!",
        "confirm_password": "StrongPassword123!",
    }


def _client_with_db(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_gemini_4_hydrogen_configured():
    assert settings.GEMINI_MODEL == "gemini-4-hydrogen"
    assert llm_extraction.MODEL_NAME == "gemini-4-hydrogen"


def test_register_doctor_pending_approval_and_login_flow(db):
    client = _client_with_db(db)
    suffix = uuid.uuid4().hex[:8]
    payload = _valid_payload(suffix)

    try:
        # 1. Valid registration creates pending-approval doctor
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["role"] == "doctor"
        assert data["is_active"] is False
        assert data["status"] == "pending_approval"
        assert data["email"] == payload["email"].lower()
        assert data["medical_registration_number"] == payload["medical_registration_number"]

        # Verify password is hashed in DB (never plaintext)
        user = db.query(User).filter(User.id == data["id"]).first()
        assert user is not None
        assert user.password_hash != payload["password"]
        assert verify_password(payload["password"], user.password_hash)

        # 2. Pending doctor cannot log in
        login_pending = client.post(
            "/auth/login",
            data={"username": payload["email"], "password": payload["password"]},
        )
        assert login_pending.status_code == 403

        # 3. Duplicate email rejected
        dup_email = _valid_payload(suffix + "b")
        dup_email["email"] = payload["email"]
        resp_dup_email = client.post("/auth/register", json=dup_email)
        assert resp_dup_email.status_code == 409

        # 4. Duplicate medical registration number rejected
        dup_reg = _valid_payload(suffix + "c")
        dup_reg["medical_registration_number"] = payload["medical_registration_number"]
        resp_dup_reg = client.post("/auth/register", json=dup_reg)
        assert resp_dup_reg.status_code == 409

        # 5. Activating doctor allows login and dashboard access
        user.is_active = True
        db.commit()

        login_ok = client.post(
            "/auth/login",
            data={"username": payload["email"], "password": payload["password"]},
        )
        assert login_ok.status_code == 200, login_ok.text
        token = login_ok.json()["access_token"]

        dash = client.get(
            "/doctor/dashboard",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert dash.status_code == 200
        assert dash.json()["doctor_id"] == user.id
        assert dash.json()["role"] == "doctor"
    finally:
        app.dependency_overrides.clear()


def test_register_doctor_validation_and_role_protection(db):
    client = _client_with_db(db)
    suffix = uuid.uuid4().hex[:8]

    try:
        # Invalid email
        bad_email = _valid_payload(suffix + "1")
        bad_email["email"] = "not-an-email"
        assert client.post("/auth/register", json=bad_email).status_code == 422

        # Mismatched passwords
        mismatch = _valid_payload(suffix + "2")
        mismatch["confirm_password"] = "DifferentPassword123!"
        assert client.post("/auth/register", json=mismatch).status_code == 422

        # Missing required fields
        assert client.post("/auth/register", json={"email": "a@b.com"}).status_code == 422

        # Attempt to escalate role to admin or force is_active=True
        escalate = _valid_payload(suffix + "3")
        escalate["role"] = "admin"
        escalate["is_active"] = True
        resp = client.post("/auth/register", json=escalate)
        assert resp.status_code == 201
        body = resp.json()
        assert body["role"] == "doctor"
        assert body["is_active"] is False
    finally:
        app.dependency_overrides.clear()
