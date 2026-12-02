"""Motivo de la cuarentena de un voto (HU-23 → HU-36).

- tournament_votes_and_reviews.quarantine_reason: por qué la detección antifraude dejó el voto en
  cuarentena (ráfaga desde una misma IP, cuenta nueva sin teléfono verificado). Lo ve el SuperAdmin en SA3.

Revision ID: 0005_motivo_cuarentena
Revises: 0004_contrasenas
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401  (tipos AutoString que genera SQLModel)
from alembic import op

revision: str = "0005_motivo_cuarentena"
down_revision: Union[str, None] = "0004_contrasenas"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tournament_votes_and_reviews",
                  sa.Column("quarantine_reason", sqlmodel.sql.sqltypes.AutoString(), nullable=True))


def downgrade() -> None:
    op.drop_column("tournament_votes_and_reviews", "quarantine_reason")
