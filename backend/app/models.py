from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class SolarWind(Base):
    """One-minute solar wind sample at L1 from SWPC's active real-time spacecraft."""

    __tablename__ = "solar_wind"

    time: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    source: Mapped[str | None] = mapped_column(String(16))  # spacecraft, e.g. SOLAR1, ACE
    speed: Mapped[float | None] = mapped_column(Float)  # km/s
    density: Mapped[float | None] = mapped_column(Float)  # p/cm^3
    temperature: Mapped[float | None] = mapped_column(Float)  # K
    bx: Mapped[float | None] = mapped_column(Float)  # nT, GSM
    by: Mapped[float | None] = mapped_column(Float)  # nT, GSM
    bz: Mapped[float | None] = mapped_column(Float)  # nT, GSM
    bt: Mapped[float | None] = mapped_column(Float)  # nT


class KpIndex(Base):
    """Planetary Kp, 3-hour cadence. kind is observed, estimated or predicted."""

    __tablename__ = "kp_index"

    time: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    kp: Mapped[float] = mapped_column(Float)
    kind: Mapped[str] = mapped_column(String(16))
    noaa_scale: Mapped[str | None] = mapped_column(String(8))


class OvationSnapshot(Base):
    """OVATION Prime aurora probability grid, southern hemisphere only.

    points is a list of [longitude, latitude, probability %] with probability > 0.
    """

    __tablename__ = "ovation_snapshot"

    observation_time: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    forecast_time: Mapped[datetime] = mapped_column(DateTime)
    points: Mapped[list] = mapped_column(JSON)


class Subscription(Base):
    """A Telegram chat that wants an alert when a place's score reaches a threshold."""

    __tablename__ = "subscription"
    __table_args__ = (UniqueConstraint("chat_id", "location_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, index=True)
    location_slug: Mapped[str] = mapped_column(String(64))
    threshold: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    last_alert_at: Mapped[datetime | None] = mapped_column(DateTime)


class KeyValue(Base):
    """Small bits of worker state, such as the Telegram update offset."""

    __tablename__ = "key_value"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))
