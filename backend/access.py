"""Ownership and role-scope helpers for dossiers and mediation agreements.

The rules are intentionally centralized so the list endpoints and the
detail/mutation endpoints can never drift apart:

* ``admin``    -> global access.
* ``juriste``  -> assigned to them, or still unassigned (shared treatment pool).
* ``citoyen``  -> only records they own.
"""

from typing import Any

from sqlalchemy import and_, or_

from backend.auth import TokenData, has_legal_privileges, is_admin_role


def owner_clause(model: Any, user: TokenData) -> Any:
    """SQL clause matching the legacy and canonical owner columns."""
    return or_(
        model.owner_user_id == user.user_id,
        and_(model.owner_user_id.is_(None), model.user_id == user.user_id),
    )


def lawyer_scope_clause(model: Any, user: TokenData) -> Any:
    """Lawyers see their assigned records plus the unassigned treatment pool."""
    return or_(
        model.assigned_lawyer_id == user.user_id,
        model.assigned_lawyer_id.is_(None),
    )


def scope_query(query: Any, model: Any, user: TokenData) -> Any:
    """Apply the role-specific visibility filter to a SQLAlchemy query."""
    if is_admin_role(user.role):
        return query
    if has_legal_privileges(user.role):
        return query.filter(lawyer_scope_clause(model, user))
    return query.filter(owner_clause(model, user))


def can_access_record(record: Any, user: TokenData) -> bool:
    """Check record-level access with the same rules as ``scope_query``."""
    if is_admin_role(user.role):
        return True
    if has_legal_privileges(user.role):
        assigned = getattr(record, "assigned_lawyer_id", None)
        return assigned == user.user_id or assigned is None
    owner = getattr(record, "owner_user_id", None)
    legacy_owner = getattr(record, "user_id", None)
    return owner == user.user_id or (owner is None and legacy_owner == user.user_id)


def is_assigned_to_lawyer(record: Any, user: TokenData) -> bool:
    """True when the record is explicitly assigned to this lawyer."""
    return (
        has_legal_privileges(user.role)
        and not is_admin_role(user.role)
        and getattr(record, "assigned_lawyer_id", None) == user.user_id
    )
