"""Motor financiero: reglas de pedidos y retiros + saldo inicial en el libro de ganancias.

- CHECK en commerce_orders (canal de venta, estado de escrow, total no negativo).
- CHECK en creator_payout_withdrawals (estado válido, monto mayor que cero).
- Datos: agrega 3 parámetros a SA4 (comisión de preventa, descuento del Pase, días de suscripción).
- Datos: los saldos de ejemplo de mangala_profiles.available_earnings_usd se crearon antes que
  creator_earnings. Se inserta una ganancia 'SALDO_INICIAL' por autor para que el saldo calculado
  desde los libros (ganancias - retiros) sea exactamente el que ya se mostraba. En una base nueva
  no hay autores todavía, así que no hace nada (la semilla hace lo mismo al final).

Revision ID: 0002_motor_financiero
Revises: 0001_esquema_v4
"""
from datetime import datetime, timedelta
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_motor_financiero"
down_revision: Union[str, None] = "0001_esquema_v4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_CONFIGS = [
    ("PLATFORM_PRESALE_FEE_PCT", 10, "PCT", "Comisión de plataforma sobre el neto de la preventa física (90 / 10)."),
    ("PASS_PRESALE_DISCOUNT_PCT", 10, "PCT", "Descuento en preventas físicas para lectores con Pase MangaLa."),
    ("SUBSCRIPTION_DAYS", 30, "DAYS", "Duración de cada periodo de suscripción (Pase MangaLa y Mangala Pro)."),
]


def upgrade() -> None:
    with op.batch_alter_table("commerce_orders") as batch:
        batch.create_check_constraint("ck_orders_sales_channel", "sales_channel IN ('WEB', 'APP_STORE', 'PLAY_STORE')")
        batch.create_check_constraint("ck_orders_escrow_status", "escrow_status IN ('HELD_ESCROW', 'COMPLETED', 'REFUNDED')")
        batch.create_check_constraint("ck_orders_total_positive", "total_usd >= 0")
    with op.batch_alter_table("creator_payout_withdrawals") as batch:
        batch.create_check_constraint(
            "ck_withdrawals_status", "status IN ('PENDING_REVIEW', 'APPROVED', 'PAID', 'REJECTED')"
        )
        batch.create_check_constraint("ck_withdrawals_amount_positive", "amount_usd > 0")

    bind = op.get_bind()
    now = datetime.utcnow()

    # Parámetros nuevos editables en SA4.
    for key, value, unit, description in NEW_CONFIGS:
        exists = bind.execute(sa.text("SELECT 1 FROM platform_pricing_configs WHERE config_key = :k"), {"k": key}).first()
        if not exists:
            bind.execute(
                sa.text("INSERT INTO platform_pricing_configs (config_key, numeric_value, unit, description, updated_at) "
                        "VALUES (:k, :v, :u, :d, :now)"),
                {"k": key, "v": value, "u": unit, "d": description, "now": now},
            )

    # Saldo inicial (solo inserta; creator_earnings es de solo inserción).
    profiles = bind.execute(sa.text("SELECT id, available_earnings_usd FROM mangala_profiles")).fetchall()
    for profile_id, cached in profiles:
        released = bind.execute(
            sa.text("SELECT COALESCE(SUM(net_usd), 0) FROM creator_earnings "
                    "WHERE mangala_profile_id = :p AND available_at <= :now"),
            {"p": profile_id, "now": now},
        ).scalar() or 0
        held = bind.execute(
            sa.text("SELECT COALESCE(SUM(amount_usd), 0) FROM creator_payout_withdrawals "
                    "WHERE mangala_profile_id = :p AND status IN ('PENDING_REVIEW', 'APPROVED', 'PAID')"),
            {"p": profile_id},
        ).scalar() or 0
        diff = round(float(cached or 0) - (float(released) - float(held)), 4)
        if diff > 0.004:
            bind.execute(
                sa.text("INSERT INTO creator_earnings (mangala_profile_id, source_type, gross_usd, store_fee_usd, "
                        "platform_fee_usd, split_pct, net_usd, available_at, created_at) "
                        "VALUES (:p, 'SALDO_INICIAL', :d, 0, 0, 100, :d, :at, :now)"),
                {"p": profile_id, "d": diff, "at": now - timedelta(days=60), "now": now},
            )


def downgrade() -> None:
    # Las filas SALDO_INICIAL se quedan: creator_earnings no permite borrar (trigger de solo inserción).
    with op.batch_alter_table("creator_payout_withdrawals") as batch:
        batch.drop_constraint("ck_withdrawals_amount_positive", type_="check")
        batch.drop_constraint("ck_withdrawals_status", type_="check")
    with op.batch_alter_table("commerce_orders") as batch:
        batch.drop_constraint("ck_orders_total_positive", type_="check")
        batch.drop_constraint("ck_orders_escrow_status", type_="check")
        batch.drop_constraint("ck_orders_sales_channel", type_="check")
