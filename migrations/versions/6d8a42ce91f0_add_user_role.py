"""add user role

Revision ID: 6d8a42ce91f0
Revises: 0c4ecf4c02b1
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa


revision = "6d8a42ce91f0"
down_revision = "0c4ecf4c02b1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
    )


def downgrade():
    op.drop_column("users", "role")
