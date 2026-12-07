from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Text, text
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
        Index("idx_hooks_poll", "enabled", "last_polled_at"),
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
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    last_polled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    area: Mapped["Area"] = relationship(back_populates="hooks")
