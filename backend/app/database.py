import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
except ImportError:
    pass

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./memorymesh.db")
_engine_args = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, **_engine_args)

@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

def upgrade_sqlite_telemetry_schema(target_engine=None):
    target_engine=target_engine or engine
    if target_engine.dialect.name != "sqlite": return
    with target_engine.begin() as connection:
        columns={row[1] for row in connection.exec_driver_sql("PRAGMA table_info(telemetry)")}
        if not columns: return
        if "total_tokens" not in columns:
            connection.exec_driver_sql("ALTER TABLE telemetry ADD COLUMN total_tokens INTEGER")
        if "error_category" not in columns:
            connection.exec_driver_sql("ALTER TABLE telemetry ADD COLUMN error_category VARCHAR")

class Base(DeclarativeBase):
    pass

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Source(Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, default="Unknown source")
    source_type: Mapped[str] = mapped_column(String, default="document")
    reliability: Mapped[float] = mapped_column(Float, default=0.7)
    synthetic: Mapped[bool] = mapped_column(Boolean, default=False)

class Memory(Base):
    __tablename__ = "memories"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    subject: Mapped[str] = mapped_column(String, index=True)
    predicate: Mapped[str] = mapped_column(String, index=True)
    value: Mapped[str] = mapped_column(String, index=True)
    original_text: Mapped[str] = mapped_column(Text, default="")
    context: Mapped[str] = mapped_column(String, default="General", index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    source_type: Mapped[str] = mapped_column(String, default="document")
    source_reliability: Mapped[float] = mapped_column(Float, default=0.7)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    valid_from: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    valid_until: Mapped[str | None] = mapped_column(String, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    status: Mapped[str] = mapped_column(String, default="active", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    explanation: Mapped[str] = mapped_column(Text, default="")
    event_type: Mapped[str] = mapped_column(String, default="assertion")
    supporting_sources: Mapped[list] = mapped_column(JSON, default=list)

class Decision(Base):
    __tablename__ = "decisions"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    memory_id: Mapped[str] = mapped_column(ForeignKey("memories.id"))
    action: Mapped[str] = mapped_column(String)
    considered_ids: Mapped[list] = mapped_column(JSON, default=list)
    rules: Mapped[list] = mapped_column(JSON, default=list)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    explanation: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

class Dependency(Base):
    __tablename__ = "dependencies"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    dependent_subject: Mapped[str] = mapped_column(String, index=True)
    required_subject: Mapped[str] = mapped_column(String, index=True)
    required_predicate: Mapped[str] = mapped_column(String)
    required_value: Mapped[str] = mapped_column(String)
    context: Mapped[str] = mapped_column(String, default="General")
    status: Mapped[str] = mapped_column(String, default="active")
    explanation: Mapped[str] = mapped_column(Text, default="")

class EntityAlias(Base):
    __tablename__ = "entity_aliases"
    alias_norm: Mapped[str] = mapped_column(String, primary_key=True)
    alias: Mapped[str] = mapped_column(String, nullable=False)
    canonical_subject: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    action: Mapped[str] = mapped_column(String)
    detail: Mapped[str] = mapped_column(Text)
    memory_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class Telemetry(Base):
    __tablename__ = "telemetry"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    provider: Mapped[str] = mapped_column(String)
    model: Mapped[str] = mapped_column(String)
    mode: Mapped[str] = mapped_column(String)
    duration_ms: Mapped[float] = mapped_column(Float)
    success: Mapped[bool] = mapped_column(Boolean)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_category: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
