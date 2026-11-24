"""Moderación y seguridad del SuperAdmin (SA2, SA3, SA5).

- Columnas nuevas: mangala_profiles.kyc_review_note (motivo de la decisión KYC que ve el autor)
  y content_reports.resolution_note (motivo con el que se cerró un reporte).
- CHECK con los valores válidos de: estado de la cuenta, estado KYC, estado editorial de la obra,
  reportes de contenido (estado, tipo y motivo) y torneos (estado, liga y formato).
  Hasta ahora solo los validaba la API; con esto tampoco se pueden guardar desde otro lado.

Revision ID: 0003_moderacion_y_seguridad
Revises: 0002_motor_financiero
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401  (tipos AutoString que genera SQLModel)
from alembic import op

revision: str = "0003_moderacion_y_seguridad"
down_revision: Union[str, None] = "0002_motor_financiero"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (tabla, nombre, condición)
CHECKS = [
    ("users", "ck_users_status", "status IN ('ACTIVE', 'SUSPENDED', 'DELETED')"),
    ("mangala_profiles", "ck_mangala_profiles_kyc", "verification_status IN ('PENDING', 'VERIFIED', 'REJECTED')"),
    ("works", "ck_works_moderation_status",
     "moderation_status IN ('DRAFT', 'IN_REVIEW', 'PUBLISHED', 'REJECTED', 'SUSPENDED')"),
    ("content_reports", "ck_reports_status", "status IN ('OPEN', 'RESOLVED_HIDDEN', 'RESOLVED_KEPT')"),
    ("content_reports", "ck_reports_target_type", "target_type IN ('REVIEW', 'PAGE_COMMENT', 'WORK', 'CURATED_LIST')"),
    ("content_reports", "ck_reports_reason",
     "reason IN ('SPOILER_SIN_MARCAR', 'ACOSO', 'PLAGIO', 'CONTENIDO_PROHIBIDO', 'OTRO')"),
    ("tournament_editions", "ck_tournaments_status", "status IN ('SCHEDULED', 'ACTIVE', 'CLOSED', 'CANCELLED')"),
    ("tournament_editions", "ck_tournaments_league", "league IN ('NOVATOS', 'SERIALIZADOS', 'ABIERTA')"),
    ("tournament_editions", "ck_tournaments_format",
     "format IN ('ALL', 'MANGA_COMIC', 'WEBTOON_VERTICAL', 'NOVELA_LIGERA', 'ONE_SHOT')"),
]


def upgrade() -> None:
    op.add_column("mangala_profiles", sa.Column("kyc_review_note", sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    op.add_column("content_reports", sa.Column("resolution_note", sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    for table, name, condition in CHECKS:
        op.create_check_constraint(name, table, condition)


def downgrade() -> None:
    for table, name, _ in reversed(CHECKS):
        op.drop_constraint(name, table, type_="check")
    op.drop_column("content_reports", "resolution_note")
    op.drop_column("mangala_profiles", "kyc_review_note")
