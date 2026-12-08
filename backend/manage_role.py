"""Assign a role to an existing account from the backend service console."""

import argparse

from backend.database import SessionLocal
from backend.models.user import User


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user_id", help="ID of a verified account")
    parser.add_argument("role", choices=("citoyen", "juriste", "admin"))
    args = parser.parse_args()
    with SessionLocal.begin() as session:
        user = session.get(User, args.user_id)
        if user is None:
            parser.exit(1, "Compte introuvable. Aucun rôle modifié.\n")
        user.role = args.role
    print(f"Rôle enregistré : {args.role}")


if __name__ == "__main__":
    main()
