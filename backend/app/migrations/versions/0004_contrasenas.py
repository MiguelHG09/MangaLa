"""Contraseñas (HU-03): cambiar, recuperar y restablecer.

- users.password_changed_at: momento del último cambio de contraseña. Los JWT emitidos antes dejan
  de valer (se cierran las sesiones abiertas en otros dispositivos).
- users.must_change_password: el SuperAdmin puso una contraseña temporal (SA5); la cuenta solo puede
  ver su perfil y cambiarla hasta que lo haga.

Revision ID: 0004_contrasenas
Revises: 0003_moderacion_y_seguridad
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_contrasenas"
down_revision: Union[str, None] = "0003_moderacion_y_seguridad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_changed_at", sa.DateTime(), nullable=True))
    # false por defecto también en la base: las cuentas que ya existen y cualquier INSERT manual
    # (Adminer, pruebas con SQL) quedan sin contraseña temporal.
    op.add_column("users", sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("users", "must_change_password")
    op.drop_column("users", "password_changed_at")
