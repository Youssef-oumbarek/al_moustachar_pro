"""Database configuration for AL-MOUSTACHAR (SQLAlchemy + SQLite local)."""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./almoustachar.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_sqlite_migrations() -> None:
    """Apply lightweight, idempotent migrations for the local SQLite database.

    ``Base.metadata.create_all`` creates new tables but never adds columns to an
    existing table. This function keeps older ``almoustachar.db`` files usable by
    adding the ownership columns and backfilling them from the legacy ``user_id``.
    """
    if not DATABASE_URL.startswith("sqlite"):
        return

    tables = ("efilings", "mediations")
    with engine.begin() as connection:
        user_columns = {
            row[1] for row in connection.exec_driver_sql("PRAGMA table_info(users)")
        }
        if user_columns and "role" not in user_columns:
            connection.exec_driver_sql(
                "ALTER TABLE users ADD COLUMN role VARCHAR(16) NOT NULL DEFAULT 'citoyen'"
            )
        for table in tables:
            columns = {
                row[1]
                for row in connection.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
            }
            if not columns:
                continue

            if "owner_user_id" not in columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table} ADD COLUMN owner_user_id VARCHAR"
                )
            if "assigned_lawyer_id" not in columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table} ADD COLUMN assigned_lawyer_id VARCHAR"
                )

            # Existing records keep their original owner through the legacy column.
            connection.exec_driver_sql(
                f"UPDATE {table} SET owner_user_id = user_id "
                "WHERE owner_user_id IS NULL AND user_id IS NOT NULL"
            )
            connection.exec_driver_sql(
                f"CREATE INDEX IF NOT EXISTS ix_{table}_owner_user_id "
                f"ON {table} (owner_user_id)"
            )
            connection.exec_driver_sql(
                f"CREATE INDEX IF NOT EXISTS ix_{table}_assigned_lawyer_id "
                f"ON {table} (assigned_lawyer_id)"
            )
