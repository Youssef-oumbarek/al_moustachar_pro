"""JWT Authentication and authorization module for AL-MOUSTACHAR."""

import base64
import datetime
import hashlib
import hmac
import json
import time
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from backend.config import settings

security = HTTPBearer(auto_error=False)


class TokenData(BaseModel):
    user_id: str
    email: str
    role: str = "citoyen"  # canonical: "citoyen", "juriste", "admin" (aliases: user, avocat)


# Canonical role aliases used across the API and the UI.
# "avocat" is the business label; "juriste" remains the internal canonical value
# for backward compatibility with existing tokens and tests.
ROLE_ALIASES = {
    "user": "citoyen",
    "citizen": "citoyen",
    "client": "citoyen",
    "avocat": "juriste",
    "lawyer": "juriste",
    "jurist": "juriste",
    "administrator": "admin",
}


def normalize_role(role: Optional[str]) -> str:
    """Return the canonical role value, accepting UI- and API-level aliases."""
    raw = (role or "").strip().lower()
    normalized = ROLE_ALIASES.get(raw, raw)
    return normalized if normalized in ("citoyen", "juriste", "admin") else "citoyen"


def has_legal_privileges(role: Optional[str]) -> bool:
    """True for lawyers/avocats and administrators."""
    return normalize_role(role) in ("juriste", "admin")


def is_admin_role(role: Optional[str]) -> bool:
    """True only for administrators."""
    return normalize_role(role) == "admin"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (4 - (len(data) % 4)) if len(data) % 4 else ""
    return base64.urlsafe_b64decode((data + padding).encode("utf-8"))


def _hs256_encode(payload: dict, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    hdr_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8"))
    signing_input = f"{hdr_b64}.{payload_b64}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return f"{hdr_b64}.{payload_b64}.{sig_b64}"


def _hs256_decode(token: str, secret: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid JWT token format")
    hdr_b64, payload_b64, sig_b64 = parts
    signing_input = f"{hdr_b64}.{payload_b64}".encode("utf-8")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Signature verification failed")
    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = payload.get("exp")
    if exp and isinstance(exp, (int, float)) and time.time() > exp:
        raise ValueError("Token expired")
    return payload


def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.datetime.now(datetime.timezone.utc) + expires_delta
    else:
        expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire.timestamp()})

    try:
        import jwt
        return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    except ImportError:
        return _hs256_encode(to_encode, settings.JWT_SECRET)


def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> TokenData:
    """Validate bearer token and return user identity."""
    if not credentials:
        # Allow anonymous citizen mode for public legal queries
        return TokenData(user_id="anonymous", email="citoyen@almoustachar.ma", role="citoyen")

    token = credentials.credentials
    try:
        try:
            import jwt
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        except ImportError:
            payload = _hs256_decode(token, settings.JWT_SECRET)

        user_id: str = payload.get("sub") or payload.get("user_id") or "anonymous"
        email: str = payload.get("email") or "citoyen@almoustachar.ma"
        role: str = normalize_role(payload.get("role", "citoyen"))
        return TokenData(user_id=user_id, email=email, role=role)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Jeton d'authentification invalide ou expiré.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def is_authenticated_user(current_user: TokenData) -> bool:
    """True when a real bearer token produced a non-anonymous identity."""
    return bool(current_user.user_id) and current_user.user_id != "anonymous"


def require_authenticated_user(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """Reject anonymous access to personal dossiers and agreements."""
    if not is_authenticated_user(current_user):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Connexion requise pour accéder à vos dossiers personnels.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


def require_jurist_role(current_user: TokenData = Depends(get_current_user)) -> TokenData:
    """Enforce lawyer/avocat or admin privilege for HITL review portal."""
    if not has_legal_privileges(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux avocats et administrateurs.",
        )
    return current_user
