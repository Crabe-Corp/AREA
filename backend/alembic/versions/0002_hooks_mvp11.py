"""Autonomous Hooks System schema evolution (MVP-11).

Revision ID: 0002_hooks_mvp11
Revises: 0001_initial_schema
Create Date: 2026-12-08 11:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_hooks_mvp11"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add durable hook_events deduplication table, encrypted webhook secrets, and poll backoff state."""
    # 1. Allow internal auth-less services (e.g. 'schedule') in services table
    op.drop_constraint("ck_services_services_auth_type_check", "services", type_="check")
    op.create_check_constraint(
        "ck_services_services_auth_type_check",
        "services",
        "auth_type IN ('oauth2', 'api_key', 'none')",
    )

    # 2. Extend hooks with AES-256-GCM encrypted webhook secret & poll backoff state
    op.add_column("hooks", sa.Column("webhook_secret_encrypted", sa.Text(), nullable=True))
    op.add_column("hooks", sa.Column("webhook_secret_nonce", sa.Text(), nullable=True))
    op.add_column("hooks", sa.Column("next_poll_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "hooks",
        sa.Column(
            "consecutive_errors",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column("hooks", sa.Column("last_error_code", sa.Text(), nullable=True))
    op.create_unique_constraint("uq_hooks_area_id", "hooks", ["area_id"])
    op.create_index("idx_hooks_next_poll", "hooks", ["enabled", "trigger_type", "next_poll_at"])

    # 3. Durable PostgreSQL deduplication table for poll, webhook, and schedule events
    op.create_table(
        "hook_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "hook_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hooks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_hash", sa.Text(), nullable=False),
        sa.Column("event_id", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column(
            "execution_log_id",
            sa.BigInteger(),
            sa.ForeignKey("execution_logs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "source IN ('poll', 'webhook', 'schedule')",
            name="ck_hook_events_hook_events_source_check",
        ),
        sa.UniqueConstraint("hook_id", "event_hash", name="uq_hook_events_hook_hash"),
    )
    op.create_index("idx_hook_events_received_at", "hook_events", ["received_at"])

    # 4. Refresh v_hooks_due_for_poll view to honor next_poll_at backoff
    op.execute(
        """
        CREATE OR REPLACE VIEW v_hooks_due_for_poll AS
        SELECT
            h.id AS hook_id,
            h.area_id,
            s.name AS service_name,
            h.last_cursor,
            (now() - COALESCE(h.last_polled_at, h.created_at)) AS due_since
        FROM hooks h
        JOIN services s ON s.id = h.service_id
        JOIN areas a ON a.id = h.area_id
        WHERE h.enabled = true
          AND a.enabled = true
          AND s.is_enabled = true
          AND h.trigger_type = 'poll'
          AND (
              (h.next_poll_at IS NOT NULL AND h.next_poll_at <= now())
              OR (
                  h.next_poll_at IS NULL
                  AND (
                      h.last_polled_at IS NULL
                      OR h.last_polled_at + make_interval(secs => h.poll_interval_sec) <= now()
                  )
              )
          );
        """
    )


def downgrade() -> None:
    """Revert MVP-11 hook_events table, hook columns, and service check constraint."""
    op.execute(
        """
        CREATE OR REPLACE VIEW v_hooks_due_for_poll AS
        SELECT
            h.id AS hook_id,
            h.area_id,
            s.name AS service_name,
            h.last_cursor,
            (now() - COALESCE(h.last_polled_at, h.created_at)) AS due_since
        FROM hooks h
        JOIN services s ON s.id = h.service_id
        JOIN areas a ON a.id = h.area_id
        WHERE h.enabled = true
          AND a.enabled = true
          AND s.is_enabled = true
          AND h.trigger_type = 'poll'
          AND (
              h.last_polled_at IS NULL
              OR h.last_polled_at + make_interval(secs => h.poll_interval_sec) <= now()
          );
        """
    )

    op.drop_index("idx_hook_events_received_at", table_name="hook_events")
    op.drop_table("hook_events")

    op.drop_index("idx_hooks_next_poll", table_name="hooks")
    op.drop_constraint("uq_hooks_area_id", "hooks", type_="unique")
    op.drop_column("hooks", "last_error_code")
    op.drop_column("hooks", "consecutive_errors")
    op.drop_column("hooks", "next_poll_at")
    op.drop_column("hooks", "webhook_secret_nonce")
    op.drop_column("hooks", "webhook_secret_encrypted")

    op.drop_constraint("ck_services_services_auth_type_check", "services", type_="check")
    op.create_check_constraint(
        "ck_services_services_auth_type_check",
        "services",
        "auth_type IN ('oauth2', 'api_key')",
    )
