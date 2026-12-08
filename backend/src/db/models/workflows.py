from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base


class Area(Base):
    """User-defined AREA workflow (1 Trigger + optional Condition + ordered REActions)."""

    __tablename__ = "areas"
    __table_args__ = (
        Index("idx_areas_trigger", "trigger", postgresql_using="gin"),
        Index("idx_areas_reactions", "reactions", postgresql_using="gin"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    trigger: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    condition: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    reactions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    hooks: Mapped[list["Hook"]] = relationship(
        back_populates="area", cascade="all, delete-orphan"
    )


class Hook(Base):
    """Autonomous trigger hook (polling or webhook) with deduplication state (MVP-11)."""

    __tablename__ = "hooks"
    __table_args__ = (
        CheckConstraint("trigger_type IN ('poll', 'webhook')", name="hooks_trigger_type_check"),
        UniqueConstraint("area_id", name="uq_hooks_area_id"),
        Index("idx_hooks_poll", "enabled", "last_polled_at"),
        Index("idx_hooks_next_poll", "enabled", "trigger_type", "next_poll_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    area_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("areas.id", ondelete="CASCADE"),
        nullable=False,
    )
    service_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
    )
    trigger_type: Mapped[str] = mapped_column(Text, nullable=False)
    poll_interval_sec: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("60")
    )
    last_cursor: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_event_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret_nonce: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    last_polled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_poll_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    consecutive_errors: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    last_error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    area: Mapped["Area"] = relationship(back_populates="hooks")
    events: Mapped[list["HookEvent"]] = relationship(
        back_populates="hook", cascade="all, delete-orphan"
    )


class HookEvent(Base):
    """Durable deduplication record for every event processed by a hook (MVP-11)."""

    __tablename__ = "hook_events"
    __table_args__ = (
        CheckConstraint(
            "source IN ('poll', 'webhook', 'schedule')",
            name="hook_events_source_check",
        ),
        UniqueConstraint("hook_id", "event_hash", name="uq_hook_events_hook_hash"),
        Index("idx_hook_events_received_at", "received_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    hook_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hooks.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_hash: Mapped[str] = mapped_column(Text, nullable=False)
    event_id: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    execution_log_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("execution_logs.id", ondelete="SET NULL"),
        nullable=True,
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    hook: Mapped["Hook"] = relationship(back_populates="events")
