from pathlib import Path

import src.db.models  # noqa: F401 - ensure all models are registered
from src.db.base import Base
from src.db.config import DatabaseSettings

EXPECTED_TABLES = {
    "users",
    "email_verification_tokens",
    "user_sessions",
    "oidc_accounts",
    "services",
    "oauth_tokens",
    "areas",
    "hooks",
    "hook_events",
    "execution_logs",
}

EXPECTED_INDEXES = {
    "idx_areas_trigger",
    "idx_areas_reactions",
    "idx_hooks_poll",
    "idx_hooks_next_poll",
    "idx_hook_events_received_at",
    "idx_logs_area_ts",
    "idx_oauth_user_svc",
}


def test_all_tables_registered_in_metadata() -> None:
    """Verify all 9 MVP tables from doc/area-database.drawio are registered."""
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_expected_indexes_registered() -> None:
    """Verify all 5 performance indexes from doc/area-database.drawio exist."""
    registered_indexes = {
        idx.name
        for table in Base.metadata.tables.values()
        for idx in table.indexes
    }
    assert EXPECTED_INDEXES.issubset(registered_indexes)


def test_foreign_key_cascade_policies() -> None:
    """Verify GDPR/cascade foreign keys match the architecture specification."""
    tables = Base.metadata.tables

    for table_name in (
        "email_verification_tokens",
        "user_sessions",
        "oidc_accounts",
        "oauth_tokens",
        "areas",
    ):
        user_fks = [
            fk for fk in tables[table_name].foreign_keys if fk.column.table.name == "users"
        ]
        assert len(user_fks) == 1
        assert user_fks[0].ondelete == "CASCADE"

    hook_fk = [
        fk
        for fk in tables["execution_logs"].foreign_keys
        if fk.column.table.name == "hooks"
    ]
    assert len(hook_fk) == 1
    assert hook_fk[0].ondelete == "SET NULL"


def test_database_url_normalization() -> None:
    """Verify postgresql:// URLs normalize cleanly to asyncpg and psycopg."""
    settings = DatabaseSettings(database_url="postgresql://user:pass@postgres:5432/area")
    assert settings.async_database_url == "postgresql+asyncpg://user:pass@postgres:5432/area"
    assert settings.sync_database_url == "postgresql+psycopg://user:pass@postgres:5432/area"


def test_initial_migration_contains_views_and_tables() -> None:
    """Verify Alembic migrations define all MVP tables, indexes, and SQL views."""
    versions_dir = Path(__file__).resolve().parents[1] / "alembic" / "versions"
    combined_content = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(versions_dir.glob("*.py"))
    )
    for table in EXPECTED_TABLES:
        assert f'"{table}"' in combined_content
    for index in EXPECTED_INDEXES:
        assert f'"{index}"' in combined_content
    for view in ("v_user_active_areas", "v_hooks_due_for_poll", "v_area_execution_stats"):
        assert view in combined_content
