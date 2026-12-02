"""
Rota las contraseñas de las cuentas semilla usando las variables del .env.

Úsalo una vez en el Raspberry Pi después de definir SEED_ADMIN_PASSWORD y SEED_DEMO_PASSWORD
(las contraseñas antiguas estuvieron publicadas en el repositorio):

    docker compose exec backend python -m app.rotar_contrasenas
"""
import os
import sys

from sqlmodel import Session, select

from .auth import hash_password
from .database import engine
from .models import User

# Cuentas de prueba (semilla) y de la historia del pitch (app/demo_pitch.py).
CUENTAS_DEMO = ["prueba", "carlos_hn", "elena_gt", "sofia_sv", "marco_lector", "joven_lector", "laura", "rebeca", "diego"]


def main() -> None:
    clave_admin = os.getenv("SEED_ADMIN_PASSWORD", "")
    clave_demo = os.getenv("SEED_DEMO_PASSWORD", "")
    if len(clave_admin) < 10 or len(clave_demo) < 10:
        sys.exit("Define SEED_ADMIN_PASSWORD y SEED_DEMO_PASSWORD (mínimo 10 caracteres) en .env y reinicia el contenedor.")

    with Session(engine) as session:
        objetivo = {"admin": clave_admin, **{nombre: clave_demo for nombre in CUENTAS_DEMO}}
        for nombre, clave in objetivo.items():
            usuario = session.exec(select(User).where(User.username == nombre)).first()
            if not usuario:
                print(f"- @{nombre}: no existe, se omite")
                continue
            usuario.password_hash = hash_password(clave)
            session.add(usuario)
            print(f"- @{nombre}: contraseña actualizada")
        session.commit()
    print("Listo. Comparte las contraseñas nuevas con tu equipo por un canal privado, nunca en el repositorio.")


if __name__ == "__main__":
    main()
