"""add message sources"""

import sqlalchemy as sa
from alembic import op

revision = "1c711510672f"
down_revision = "b969319a64c6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "message_sources",
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("marker", sa.Integer(), nullable=False),
        sa.Column("policy_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=20), nullable=True),
        sa.Column("heading", sa.String(length=300), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["message_id"], ["chat_messages.id"], name=op.f("fk_message_sources_message_id")
        ),
        sa.ForeignKeyConstraint(
            ["policy_id"], ["policies.id"], name=op.f("fk_message_sources_policy_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_message_sources")),
    )
    with op.batch_alter_table("message_sources", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_message_sources_message_id"), ["message_id"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("message_sources", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_message_sources_message_id"))

    op.drop_table("message_sources")
