"""La moneda se llama Plumas (antes Tokens): actualiza los textos guardados que ve la gente.

- token_packages.name ("Paquete Popular — 200 Tokens (+20 Bono)" → "… 200 Plumas …")
- platform_pricing_configs.description (SA4)
- commerce_order_items.description (recibos de M10)
Los nombres de tablas, columnas y códigos (TOKENS, token_balance…) no cambian. token_ledger, creator_earnings y
security_audit_logs son de solo inserción: sus textos viejos se quedan y la App los muestra ya como Plumas.

Revision ID: 0007_plumas
Revises: 0006_resena_destacada
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0007_plumas"
down_revision: Union[str, None] = "0006_resena_destacada"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNAS = (("token_packages", "name"), ("platform_pricing_configs", "description"),
            ("commerce_order_items", "description"))


def _cambiar(antes: str, despues: str) -> None:
    for tabla, columna in COLUMNAS:
        op.execute(f"UPDATE {tabla} SET {columna} = replace({columna}, '{antes}', '{despues}') "
                   f"WHERE {columna} LIKE '%{antes}%'")


def upgrade() -> None:
    _cambiar("Tokens", "Plumas")
    _cambiar("1 Token ", "1 Pluma ")


def downgrade() -> None:
    _cambiar("Plumas", "Tokens")
    _cambiar("1 Pluma ", "1 Token ")
