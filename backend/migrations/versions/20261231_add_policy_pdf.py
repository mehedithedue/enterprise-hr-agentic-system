"""add policy category and pdf"""

import sqlalchemy as sa
from alembic import op

revision = "7c2f0d9b41ae"
down_revision = "e1edd84252aa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    category = sa.Enum(
        "leave",
        "attendance",
        "benefits",
        "conduct",
        "onboarding",
        "other",
        name="category",
        native_enum=False,
        create_constraint=True,
        length=30,
    )
    # No defaults: until now nothing could add a policy, so the table is empty.
    with op.batch_alter_table("policies", schema=None) as batch_op:
        batch_op.add_column(sa.Column("category", category, nullable=False))
        batch_op.add_column(sa.Column("file_name", sa.String(length=200), nullable=False))
        batch_op.add_column(sa.Column("pdf", sa.LargeBinary(), nullable=False))


def downgrade() -> None:
    with op.batch_alter_table("policies", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_policies_category"), type_="check")
        batch_op.drop_column("pdf")
        batch_op.drop_column("file_name")
        batch_op.drop_column("category")
