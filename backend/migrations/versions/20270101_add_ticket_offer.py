"""add ticket offer"""

import sqlalchemy as sa
from alembic import op

revision = "a7248ff4ed20"
down_revision = "1c711510672f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "ticket_offer",
                sa.Enum(
                    "policy",
                    "leave",
                    "payroll",
                    "other",
                    name="ticket_offer",
                    native_enum=False,
                    create_constraint=True,
                    length=30,
                ),
                nullable=True,
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("chat_messages", schema=None) as batch_op:
        batch_op.drop_column("ticket_offer")
