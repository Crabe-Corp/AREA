from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    desc,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class ExecutionLog(Base):
    """Execution trace for an AREA workflow run (MVP-04 / SYS-OBS)."""

    __tablename__ = "execution_logs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'run', 'ok', 'err')",
            name="execution_logs_status_check",
        ),
        Index("idx_logs_area_ts", "area_id", desc("executed_at")),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    area_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("areas.id", ondelete="CASCADE"),
        nullable=False,
    )
    hook_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hooks.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    steps_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    trigger_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    step_results: Mapped[list[dict[str, Any]] | dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
