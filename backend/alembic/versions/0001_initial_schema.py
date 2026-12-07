"""Initial AREA PostgreSQL 17 schema (MVP-06).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-02 11:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create all AREA tables, indexes, and SQL views."""
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # 1. Auth & Identity
    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("role", sa.Text(), nullable=False, server_default=sa.text("'user'")),
        sa.Column("locale", sa.Text(), nullable=False, server_default=sa.text("'fr'")),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_users_role_check"),
        sa.CheckConstraint("locale IN ('fr', 'en')", name="ck_users_users_locale_check"),
    )

    op.create_table(
        "email_verification_tokens",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    op.create_table(
        "user_sessions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("refresh_token_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    op.create_table(
        "oidc_accounts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_user_id", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "provider IN ('google', 'github')", name="ck_oidc_accounts_oidc_accounts_provider_check"
        ),
        sa.UniqueConstraint("provider", "provider_user_id", name="uq_oidc_provider_sub"),
    )

    # 2. Services & OAuth2
    op.create_table(
        "services",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("auth_type", sa.Text(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "metadata",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "auth_type IN ('oauth2', 'api_key')", name="ck_services_services_auth_type_check"
        ),
    )

    op.create_table(
        "oauth_tokens",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "service_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("encrypted_access_token", sa.Text(), nullable=False),
        sa.Column("encrypted_refresh_token", sa.Text(), nullable=True),
        sa.Column("nonce_iv", sa.Text(), nullable=False),
        sa.Column("scopes", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("idx_oauth_user_svc", "oauth_tokens", ["user_id", "service_id"])

    # 3. Workflows & Hooks
    op.create_table(
        "areas",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("trigger", postgresql.JSONB(), nullable=False),
        sa.Column("condition", postgresql.JSONB(), nullable=True),
        sa.Column("reactions", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("idx_areas_trigger", "areas", ["trigger"], postgresql_using="gin")
    op.create_index("idx_areas_reactions", "areas", ["reactions"], postgresql_using="gin")

    op.create_table(
        "hooks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "area_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("areas.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "service_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("trigger_type", sa.Text(), nullable=False),
        sa.Column("poll_interval_sec", sa.Integer(), nullable=False, server_default=sa.text("60")),
        sa.Column("last_cursor", sa.Text(), nullable=True),
        sa.Column("last_event_hash", sa.Text(), nullable=True),
        sa.Column("webhook_secret_hash", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_polled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "trigger_type IN ('poll', 'webhook')", name="ck_hooks_hooks_trigger_type_check"
        ),
    )
    op.create_index("idx_hooks_poll", "hooks", ["enabled", "last_polled_at"])

    # 4. Execution Logs (MVP)
    op.create_table(
        "execution_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "area_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("areas.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "hook_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hooks.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("steps_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("trigger_payload", postgresql.JSONB(), nullable=True),
        sa.Column("step_results", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column(
            "executed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'run', 'ok', 'err')",
            name="ck_execution_logs_execution_logs_status_check",
        ),
    )
    op.create_index(
        "idx_logs_area_ts",
        "execution_logs",
        ["area_id", sa.text("executed_at DESC")],
    )

    # 5. SQL Views
    op.execute(
        """
        CREATE OR REPLACE VIEW v_user_active_areas AS
        SELECT
            a.id AS area_id,
            a.user_id,
            a.name,
            latest.status AS last_status,
            latest.executed_at AS last_executed_at
        FROM areas a
        LEFT JOIN LATERAL (
            SELECT el.status, el.executed_at
            FROM execution_logs el
            WHERE el.area_id = a.id
            ORDER BY el.executed_at DESC
            LIMIT 1
        ) latest ON true
        WHERE a.enabled = true;
        """
    )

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

    op.execute(
        """
        CREATE OR REPLACE VIEW v_area_execution_stats AS
        SELECT
            a.id AS area_id,
            COUNT(el.id)::bigint AS total_runs,
            COUNT(el.id) FILTER (WHERE el.status = 'ok')::bigint AS success_count,
            COUNT(el.id) FILTER (WHERE el.status = 'err')::bigint AS failed_count,
            AVG(el.duration_ms)::numeric AS avg_duration_ms
        FROM areas a
        LEFT JOIN execution_logs el ON el.area_id = a.id
        GROUP BY a.id;
        """
    )


def downgrade() -> None:
    """Drop SQL views, indexes, and tables in reverse dependency order."""
    op.execute("DROP VIEW IF EXISTS v_area_execution_stats")
    op.execute("DROP VIEW IF EXISTS v_hooks_due_for_poll")
    op.execute("DROP VIEW IF EXISTS v_user_active_areas")

    op.drop_index("idx_logs_area_ts", table_name="execution_logs")
    op.drop_table("execution_logs")
    op.drop_index("idx_hooks_poll", table_name="hooks")
    op.drop_table("hooks")
    op.drop_index("idx_areas_reactions", table_name="areas")
    op.drop_index("idx_areas_trigger", table_name="areas")
    op.drop_table("areas")
    op.drop_index("idx_oauth_user_svc", table_name="oauth_tokens")
    op.drop_table("oauth_tokens")
    op.drop_table("services")
    op.drop_table("oidc_accounts")
    op.drop_table("user_sessions")
    op.drop_table("email_verification_tokens")
    op.drop_table("users")
