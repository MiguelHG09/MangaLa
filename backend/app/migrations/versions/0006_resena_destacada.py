"""Reseña destacada por el autor (HU-24).

- tournament_votes_and_reviews.featured_by_author_at: el autor (o su dupla) destaca una reseña desde W3;
  la ficha M4 y la comunidad M7 la muestran primero. NULL = no destacada.

Revision ID: 0006_resena_destacada
Revises: 0005_motivo_cuarentena
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_resena_destacada"
down_revision: Union[str, None] = "0005_motivo_cuarentena"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tournament_votes_and_reviews",
                  sa.Column("featured_by_author_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("tournament_votes_and_reviews", "featured_by_author_at")
