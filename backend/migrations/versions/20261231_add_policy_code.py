"""add policy code"""

import re

import sqlalchemy as sa
from alembic import op

revision = "d92b6c0f7e14"
down_revision = "c41d7e9a05b3"
branch_labels = None
depends_on = None

PRINTED = re.compile(
    r"^Policy ID:\s*([A-Z]{2,}(?:-[A-Z]{2,})+-\d+)\s*$", re.IGNORECASE | re.MULTILINE
)


def upgrade() -> None:
    with op.batch_alter_table("policies", schema=None) as batch_op:
        batch_op.add_column(sa.Column("code", sa.String(length=50), nullable=True))
    # Policies without sections get theirs when `make db` splits them again.
    connection = op.get_bind()
    first = connection.execute(
        sa.text("SELECT policy_id, text FROM policy_sections WHERE position = 1")
    )
    for policy_id, text in first.all():
        if found := PRINTED.search(text):
            connection.execute(
                sa.text("UPDATE policies SET code = :code WHERE id = :id"),
                {"code": found[1].upper(), "id": policy_id},
            )


def downgrade() -> None:
    with op.batch_alter_table("policies", schema=None) as batch_op:
        batch_op.drop_column("code")
