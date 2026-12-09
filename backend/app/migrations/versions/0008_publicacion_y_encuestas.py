"""Publicación de capítulos, mini-encuestas y páginas en 3 tamaños (HU-03.2 / HU-03.3 de la matriz MoSCoW).

- chapter_pages.image_variants: la misma página en 360, 720 y 1080 px de ancho (las páginas viejas quedan con {}
  y la App usa la imagen original).
- chapter_polls / chapter_poll_votes: mini-encuesta de opción múltiple al final del capítulo, un voto por lector.
- Los borradores usan chapters.moderation_status = 'DRAFT' y los capítulos programados un published_at en el
  futuro: no hacen falta columnas nuevas para eso.

Revision ID: 0008_publicacion_y_encuestas
Revises: 0007_plumas
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401
from alembic import op

revision: str = "0008_publicacion_y_encuestas"
down_revision: Union[str, None] = "0007_plumas"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("chapter_pages", sa.Column("image_variants", sa.JSON(), server_default="{}", nullable=False))
    op.create_table(
        "chapter_polls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("question", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("options", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_chapter_polls_chapter_id"), "chapter_polls", ["chapter_id"], unique=True)
    op.create_table(
        "chapter_poll_votes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("poll_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("option_index", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["poll_id"], ["chapter_polls.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("poll_id", "user_id", name="uq_chapter_poll_votes_user"),
    )
    op.create_index(op.f("ix_chapter_poll_votes_poll_id"), "chapter_poll_votes", ["poll_id"], unique=False)
    op.create_index(op.f("ix_chapter_poll_votes_user_id"), "chapter_poll_votes", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_chapter_poll_votes_user_id"), table_name="chapter_poll_votes")
    op.drop_index(op.f("ix_chapter_poll_votes_poll_id"), table_name="chapter_poll_votes")
    op.drop_table("chapter_poll_votes")
    op.drop_index(op.f("ix_chapter_polls_chapter_id"), table_name="chapter_polls")
    op.drop_table("chapter_polls")
    op.drop_column("chapter_pages", "image_variants")
