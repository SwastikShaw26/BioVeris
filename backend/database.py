"""Database persistence layer for BioVeris — SQLite + SQLAlchemy MVP.

Keeps the schema extensible for future PostgreSQL migration.
Local database file is excluded from Git (see .gitignore).
"""

import json
from datetime import datetime
import os
import time
from pathlib import Path

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Text,
    Boolean,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "simulation_history.sqlite"

# Engine: echo=True for SQL debugging (set via ENV_SQL_ECHO=1)
_engine = None
_SessionLocal = None


def _get_engine():
    global _engine
    if _engine is None:
        echo = os.getenv("ENV_SQL_ECHO", "0").lower() in {"1", "true", "yes"}
        url = f"sqlite:///{DB_PATH}"
        _engine = create_engine(url, echo=echo)
        from backend.database import Base  # noqa: F401
        Base.metadata.create_all(_engine)
    return _engine


def _get_new_session() -> Session:
    """Return a new ORM session."""
    engine = _get_engine()
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return session_factory()


Base = declarative_base()


# ---------------------------------------------------------------------------
# ORM models
# ---------------------------------------------------------------------------

class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True, nullable=False)  # e.g. "mm_ktn_k1=0.5"
    model_id = Column(String, nullable=False)
    model_version = Column(String, nullable=False, default="1.0.0")
    parameters = Column(Text, nullable=False, default="{}")  # JSON string
    status = Column(String, default="completed")  # "running" | "completed" | "failed"
    outputs = Column(Text, nullable=True)  # JSON concentration/time series
    execution_time_seconds = Column(Float, nullable=True)
    created_at = Column(String, nullable=True)  # stored as ISO string for SQLite compat
    completed_at = Column(String, nullable=True)


# ---------------------------------------------------------------------------
# CRUD helpers
# ---------------------------------------------------------------------------

def save_run(run_id: str, model_id: str, parameters: dict, outputs: dict,
             execution_time: float | None = None) -> SimulationRun:
    """Persist a simulation run and return the ORM object."""
    session: Session = _get_new_session()
    run = SimulationRun(
        run_id=run_id,
        model_id=model_id,
        parameters=json.dumps(parameters),
        outputs=json.dumps(outputs) if outputs else None,
        execution_time_seconds=execution_time,
        status="completed",
        created_at=datetime.utcnow().isoformat() if datetime.utcnow() else None,
        completed_at=datetime.utcnow().isoformat() if datetime.utcnow() else None,
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    session.close()
    return run


def get_run(run_id: str) -> SimulationRun | None:
    """Retrieve a simulation run by ID; returns None if not found."""
    session: Session = _get_new_session()
    result = session.query(SimulationRun).filter(SimulationRun.run_id == run_id).first()
    session.close()
    return result


def list_runs(model_id: str | None = None, limit: int = 50) -> list[SimulationRun]:
    """List simulation runs, optionally filtered by model_id."""
    session: Session = _get_new_session()
    query = session.query(SimulationRun)
    if model_id:
        query = query.filter(SimulationRun.model_id == model_id)
    results = query.order_by(SimulationRun.created_at.desc()).limit(limit).all()
    session.close()
    return results


def delete_old_runs(keep: int = 100) -> int:
    """Delete oldest runs, keeping *keep* most recent. Returns number deleted."""
    session: Session = _get_new_session()
    total = session.query(SimulationRun).count()
    if total <= keep:
        session.close()
        return 0
    to_delete = session.query(SimulationRun).order_by(SimulationRun.created_at.asc()).limit(total - keep).all()
    for r in to_delete:
        session.delete(r)
    session.commit()
    session.close()
    return len(to_delete)


# ---------------------------------------------------------------------------
# Engine/session initialisation (called once at import)
# ---------------------------------------------------------------------------

def init_db():
    """Create all tables (idempotent). Should be called once at startup."""
    engine = _get_engine()
    Base.metadata.create_all(bind=engine)
    _get_new_session()