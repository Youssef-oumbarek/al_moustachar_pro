"""Persistent citizen accounts."""

from sqlalchemy import Column, String

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(254), nullable=False, unique=True)
    password_hash = Column(String(256), nullable=False)
    phone = Column(String(40))
    preferred_language = Column(String(2))
    role = Column(String(16), nullable=False, default="citoyen", server_default="citoyen")
