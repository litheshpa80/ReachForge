import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    # SQLAlchemy's psycopg 3 driver is explicit so production uses the
    # packaged PostgreSQL driver instead of relying on optional defaults.
    database_url = make_url(DATABASE_URL)
    if database_url.drivername in {"postgres", "postgresql"}:
        database_url = database_url.set(drivername="postgresql+psycopg")

    # Supabase requires encrypted database connections.
    if database_url.get_backend_name() == "postgresql" and "sslmode" not in database_url.query:
        database_url = database_url.update_query_dict({"sslmode": "require"})

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
        pool_size=3,
        max_overflow=2,
    )
else:
    # Keep SQLite as the zero-configuration local development/test database.
    DB_PATH = Path(__file__).resolve().parents[1] / "reachforge.db"
    engine = create_engine(
        f"sqlite:///{DB_PATH}",
        connect_args={"check_same_thread": False},
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
