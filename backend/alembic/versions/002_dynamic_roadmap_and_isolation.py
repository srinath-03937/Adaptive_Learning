"""Add user_id to courses and flexible scheduling columns to roadmaps and roadmap_tasks.

Revision ID: 002_dynamic_roadmap_and_isolation
Revises: 001_initial_schema
Create Date: 2026-12-23
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.database.types import GUID

revision: str = "002_dynamic_roadmap_and_isolation"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _cols(bind, table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(bind).get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    course_cols = _cols(bind, "courses")
    if "user_id" not in course_cols:
        with op.batch_alter_table("courses") as batch_op:
            batch_op.add_column(sa.Column("user_id", GUID(), nullable=True))
            batch_op.create_index("ix_courses_user_id", ["user_id"])
            if not is_sqlite:
                batch_op.create_foreign_key("fk_courses_user_id", "users", ["user_id"], ["id"], ondelete="CASCADE")

    roadmap_cols = _cols(bind, "roadmaps")
    with op.batch_alter_table("roadmaps") as batch_op:
        if "days_per_week" not in roadmap_cols:
            batch_op.add_column(sa.Column("days_per_week", sa.Integer(), server_default="5", nullable=False))
        if "learning_objective" not in roadmap_cols:
            batch_op.add_column(sa.Column("learning_objective", sa.String(length=120), nullable=True))
        if "goal_description" not in roadmap_cols:
            batch_op.add_column(sa.Column("goal_description", sa.Text(), nullable=True))
        batch_op.alter_column("target_completion_date", existing_type=sa.Date(), nullable=True)

    task_cols = _cols(bind, "roadmap_tasks")
    with op.batch_alter_table("roadmap_tasks") as batch_op:
        if "module_title" not in task_cols:
            batch_op.add_column(sa.Column("module_title", sa.String(length=200), nullable=True))
        if "subtopic_title" not in task_cols:
            batch_op.add_column(sa.Column("subtopic_title", sa.String(length=200), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("roadmap_tasks") as batch_op:
        batch_op.drop_column("subtopic_title")
        batch_op.drop_column("module_title")

    with op.batch_alter_table("roadmaps") as batch_op:
        batch_op.alter_column("target_completion_date", existing_type=sa.Date(), nullable=False)
        batch_op.drop_column("goal_description")
        batch_op.drop_column("learning_objective")
        batch_op.drop_column("days_per_week")

    with op.batch_alter_table("courses") as batch_op:
        batch_op.drop_index("ix_courses_user_id")
        batch_op.drop_column("user_id")
