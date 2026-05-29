"""
─── Database Engine & Session ───────────────────────────────────────────────
SQLAlchemy setup (SQLite / PostgreSQL ready)
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings


# ── DATABASE URL ─────────────────────────────────────────────────────────────
DATABASE_URL = settings.DATABASE_URL


# ── Engine configuration ─────────────────────────────────────────────────────
connect_args = {}

# SQLite special case
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,  # prints SQL queries in terminal (debug mode)
    pool_pre_ping=True,   # avoids stale DB connections
)


# ── Session factory ──────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ── Base class for all models ────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ── Dependency: DB session per request ──────────────────────────────────────
def get_db():
    """
    FastAPI dependency that gives a DB session per request
    and closes it automatically after request ends.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True
)

