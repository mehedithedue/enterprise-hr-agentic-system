"""add section page"""

import sqlalchemy as sa
from alembic import op

revision = "c41d7e9a05b3"
down_revision = "b83e5f1c2d60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Until now there was one row for each page. `make db` splits the saved PDFs again, by section.
    op.execute("DELETE FROM policy_sections")
    with op.batch_alter_table("policy_sections", schema=None) as batch_op:
        batch_op.add_column(sa.Column("page", sa.Integer(), nullable=False))


def downgrade() -> None:
    with op.batch_alter_table("policy_sections", schema=None) as batch_op:
        batch_op.drop_column("page")
