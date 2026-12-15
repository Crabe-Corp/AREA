"""Named multi-credentials support on oauth_tokens (n8n-style Credentials Vault).

Revision ID: 0003_named_credentials
Revises: 0002_hooks_mvp11
Create Date: 2026-12-14 16:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_named_credentials"
down_revision: str | Sequence[str] | None = "0002_hooks_mvp11"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add label and non-sensitive display metadata to oauth_tokens for multi-credential profiles."""
    op.add_column(
        "oauth_tokens",
        sa.Column("label", sa.Text(), nullable=False, server_default=sa.text("'Default'")),
    )
    op.add_column(
        "oauth_tokens",
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )


def downgrade() -> None:
    """Remove label and metadata columns from oauth_tokens."""
    op.drop_column("oauth_tokens", "metadata")
    op.drop_column("oauth_tokens", "label")
