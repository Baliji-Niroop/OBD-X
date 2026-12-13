"""Local SQLite persistence using SQLAlchemy."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    TypeDecorator,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


class UTCDateTime(TypeDecorator):
    """Store UTC wall-clock time; always return timezone-aware UTC datetimes."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    pass


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    powertrain: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: datetime.now(timezone.utc))

    telemetry: Mapped[list["Telemetry"]] = relationship(back_populates="vehicle")
    alerts: Mapped[list["AlertRecord"]] = relationship(back_populates="vehicle")
    trips: Mapped[list["TripRecord"]] = relationship()


class Telemetry(Base):
    __tablename__ = "telemetry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[str] = mapped_column(ForeignKey("vehicles.id"), index=True)
    parameter_id: Mapped[str] = mapped_column(String, index=True)
    parameter_name: Mapped[str | None] = mapped_column(String, nullable=True)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    powertrain: Mapped[str] = mapped_column(String)
    source: Mapped[str] = mapped_column(String)
    adapter_id: Mapped[str | None] = mapped_column(String, nullable=True)
    validity: Mapped[str] = mapped_column(String)
    data_quality: Mapped[float] = mapped_column(Float)
    acquisition_status: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    diagnostic_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    trip_id: Mapped[str | None] = mapped_column(String, index=True, nullable=True)

    vehicle: Mapped[Vehicle] = relationship(back_populates="telemetry")


class AlertRecord(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[str] = mapped_column(ForeignKey("vehicles.id"), index=True)
    alert_id: Mapped[str] = mapped_column(String)
    parameter_id: Mapped[str] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    severity: Mapped[str] = mapped_column(String)
    measured_value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    threshold: Mapped[float] = mapped_column(Float)
    explanation: Mapped[str] = mapped_column(String)
    evidence: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    data_source: Mapped[str] = mapped_column(String, default="UNKNOWN")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)

    vehicle: Mapped[Vehicle] = relationship(back_populates="alerts")


class TripRecord(Base):
    __tablename__ = "trips"
    __table_args__ = (
        Index(
            "uq_trips_one_active_per_vehicle",
            "vehicle_id",
            unique=True,
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True)
    vehicle_id: Mapped[str] = mapped_column(ForeignKey("vehicles.id"), index=True)
    powertrain: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="ACTIVE")
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    source: Mapped[str | None] = mapped_column(String, nullable=True)
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)


def create_database(database_path: str | Path) -> tuple[Engine, sessionmaker[Session]]:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{path}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    _migrate_telemetry_columns(engine)
    _migrate_alert_columns(engine)
    _ensure_indexes(engine)
    return engine, sessionmaker(bind=engine, expire_on_commit=False)


def _ensure_indexes(engine: Engine) -> None:
    """create_all skips indexes on tables that already exist, so add them here."""
    for table in Base.metadata.sorted_tables:
        for index in table.indexes:
            index.create(bind=engine, checkfirst=True)


def _migrate_telemetry_columns(engine: Engine) -> None:
    """Add additive telemetry fields to pre-existing local SQLite databases."""
    existing = {column["name"] for column in inspect(engine).get_columns("telemetry")}
    telemetry_table = Telemetry.__table__
    additions = [
        column for column in telemetry_table.columns
        if column.name not in existing
    ]
    if not additions:
        return
    with engine.begin() as connection:
        for column in additions:
            column_type = column.type.compile(dialect=engine.dialect)
            connection.exec_driver_sql(
                f'ALTER TABLE telemetry ADD COLUMN "{column.name}" {column_type}'
            )


def _migrate_alert_columns(engine: Engine) -> None:
    """Add evidence fields to existing local alert tables without losing rows."""
    existing = {column["name"] for column in inspect(engine).get_columns("alerts")}
    additions = [
        column for column in AlertRecord.__table__.columns
        if column.name not in existing
    ]
    if not additions:
        return
    with engine.begin() as connection:
        for column in additions:
            column_type = column.type.compile(dialect=engine.dialect)
            default = ""
            if column.name == "data_source":
                default = " DEFAULT 'UNKNOWN'"
            elif column.name == "confidence":
                default = " DEFAULT 0"
            elif column.name == "acknowledged":
                default = " DEFAULT 0"
            elif column.name in {"evidence", "recommended_action"}:
                default = " DEFAULT ''"
            connection.exec_driver_sql(
                f'ALTER TABLE alerts ADD COLUMN "{column.name}" {column_type}{default}'
            )
