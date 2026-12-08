"""Authentication endpoints for user, lawyer and admin login."""

import hashlib
import hmac
import re
import secrets
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.config import settings
from backend.models.user import User

from backend.auth import (
    TokenData,
    create_access_token,
    get_current_user,
    is_admin_role,
    normalize_role,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    id: str
    email: str
    role: str
    full_name: str | None = None


class MeResponse(BaseModel):
    user_id: str
    email: str
    role: str
    full_name: str | None = None


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    full_name: str = Field(min_length=1, max_length=150)
    email: str = Field(max_length=254)
    password: SecretStr = Field(min_length=8, max_length=256)
    phone: str | None = Field(default=None, max_length=40)
    preferred_language: Literal["fr", "ar"] | None = None

    @field_validator("full_name", "email", mode="before")
    @classmethod
    def strip_fields(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.lower()
        local, _, domain = email.rpartition("@")
        labels = domain.split(".")
        if (
            len(local) > 64
            or not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+", local)
            or local.startswith(".") or local.endswith(".") or ".." in local
            or len(labels) < 2
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
        ):
            raise ValueError("Adresse e-mail invalide.")
        return email


class LawyerOption(BaseModel):
    user_id: str
    email: str
    role: str


# Preset demo accounts matching PFF demo requirements.
# Passwords stay backend-side only; the frontend quick-login buttons call /auth/login.
DEMO_USERS = {
    "citoyen@almoustachar.ma": {
        "password": "Password123!",
        "role": "citoyen",
        "user_id": "usr_citoyen_01",
    },
    "citoyen2@almoustachar.ma": {
        "password": "Citoyen2026!",
        "role": "citoyen",
        "user_id": "usr_citoyen_02",
    },
    "avocat@almoustachar.ma": {
        "password": "Avocat2026!",
        "role": "avocat",
        "user_id": "usr_avocat_01",
    },
    "juriste@almoustachar.ma": {
        "password": "Juriste2026!",
        "role": "juriste",
        "user_id": "usr_juriste_oumbarek",
    },
    "admin@almoustachar.ma": {
        "password": "Admin2026!",
        "role": "admin",
        "user_id": "usr_admin_01",
    },
}


def _password_digest(password: str, salt: bytes) -> str:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=2**15, r=8, p=3,
        maxmem=64 * 1024 * 1024, dklen=32,
    ).hex()


def _issue_session(user_id: str, email: str, role: str, full_name: str | None = None):
    return TokenResponse(
        access_token=create_access_token({"sub": user_id, "email": email, "role": role}),
        user_id=user_id, id=user_id, email=email, role=role, full_name=full_name,
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    conflict = HTTPException(status_code=409, detail="Cette adresse e-mail est déjà utilisée.")
    if payload.email in DEMO_USERS or db.query(User.id).filter_by(email=payload.email).first():
        raise conflict
    salt = secrets.token_bytes(16)
    digest = _password_digest(payload.password.get_secret_value(), salt)
    user = User(
        id=str(uuid.uuid4()), full_name=payload.full_name, email=payload.email,
        password_hash=f"scrypt${salt.hex()}${digest}", phone=payload.phone,
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.query(User.id).filter_by(email=payload.email).first():
            raise conflict from None
        raise
    return _issue_session(user.id, user.email, "citoyen", user.full_name)


@router.post("/login", response_model=TokenResponse)
def login(creds: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a citizen, lawyer/avocat or admin and issue a signed JWT."""
    email = creds.email.strip().lower()
    demo = None if settings.PRODUCTION else DEMO_USERS.get(email)
    if demo and hmac.compare_digest(demo["password"].encode(), creds.password.encode()):
        return _issue_session(demo["user_id"], email, normalize_role(demo["role"]))
    user = db.query(User).filter_by(email=email).first() if not demo else None
    if user and len(creds.password) <= 256:
        _, salt, digest = user.password_hash.split("$")
        if hmac.compare_digest(digest, _password_digest(creds.password, bytes.fromhex(salt))):
            return _issue_session(user.id, user.email, normalize_role(user.role), user.full_name)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiants incorrects (email ou mot de passe invalide).",
    )



@router.get("/me", response_model=MeResponse)
def me(current_user: TokenData = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the authenticated identity and canonical role for session restore."""
    user = None
    if current_user.user_id != "anonymous" and current_user.email not in DEMO_USERS:
        user = db.get(User, current_user.user_id)
    return MeResponse(
        user_id=current_user.user_id,
        email=current_user.email,
        role=normalize_role(current_user.role),
        full_name=user.full_name if user else None,
    )


@router.get("/lawyers", response_model=list[LawyerOption])
def list_lawyers(
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List assignable lawyers for the administrator supervision panel."""
    if not is_admin_role(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux administrateurs.",
        )
    lawyers = [
        LawyerOption(user_id=user.id, email=user.email, role="juriste")
        for user in db.query(User).filter_by(role="juriste").order_by(User.email)
    ]
    if settings.PRODUCTION:
        return lawyers
    return lawyers + [
        LawyerOption(
            user_id=user["user_id"],
            email=email,
            role=normalize_role(user["role"]),
        )
        for email, user in DEMO_USERS.items()
        if normalize_role(user["role"]) == "juriste"
    ]
