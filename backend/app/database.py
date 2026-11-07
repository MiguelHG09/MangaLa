import os
from datetime import date
from sqlmodel import Session, SQLModel, create_engine, select

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mangala_user:mangala_secret_2026@localhost:5432/mangala_db",
)

engine = create_engine(DATABASE_URL, echo=False)


def get_session():
    with Session(engine) as session:
        yield session


def init_db_and_seed():
    from .auth import hash_password
    from .models import Chapter, MangalaProfile, User, Work

    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        existing_user = session.exec(select(User)).first()
        if existing_user:
            return

        # 1. Crear usuario semilla (Lector + Mangala @carlos_hn, sin OAuth2)
        demo_user = User(
            email="carlos.hn@mangala.lat",
            password_hash=hash_password("Nahual2026!"),
            birth_date=date(2002, 5, 14),
            is_over_16=True,
            country_code="HN",
            favorite_genres="Fantasía Mesoamericana,Acción,Seinen",
            token_balance=120,
            has_mangala_pass=False,
        )
        session.add(demo_user)
        session.commit()
        session.refresh(demo_user)

        # 2. Crear perfil Mangala (@carlos_hn)
        profile = MangalaProfile(
            user_id=demo_user.id,
            pen_name="@carlos_hn",
            display_name="Carlos Hernández",
            creator_role="INTEGRAL",
            country_code="HN",
            bio="Autor centroamericano de fantasía ancestral y mitología maya. Creador de El Último Nahual.",
            phone_sms_verified="+504 9988-7766",
            bank_name="Banco Atlántida (HN)",
            bank_account_ref="****-4821 (HNL / USD)",
            sworn_originality=True,
            available_balance_usd=642.50,
        )
        session.add(profile)
        session.commit()
        session.refresh(profile)

        # 3. Crear obra principal semilla: El Último Nahual
        nahual = Work(
            author_profile_id=profile.id,
            title="El Último Nahual",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            main_genre="Fantasía Mesoamericana / Acción",
            tags_csv="#MitologíaMaya,#Nahual,#Acción,#FantasíaOscura,#Honduras",
            synopsis="En las ruinas de Copán, un joven descubre que el último guardián nahual vive en su sombra. Despertarlo puede salvar su pueblo o liberar un poder ancestral.",
            league="SERIALIZADOS",
            verified_votes=418,
            verified_readers=512,
            is_tournament_winner=True,
            presale_reserved_copies=86,
            presale_goal_copies=100,
            presale_unit_price_usd=12.00,
            boost_48h_active=True,
        )
        session.add(nahual)
        session.commit()
        session.refresh(nahual)

        # 4. Capítulos 1 al 3 (Gratis) y Capítulo 4 (Desbloqueo con 15 Tokens)
        chapters = [
            Chapter(
                work_id=nahual.id,
                chapter_number=1,
                title="El Despertar en Copán",
                requires_tokens=False,
                token_cost=0,
                sha256_authorship_seal="9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a01",
            ),
            Chapter(
                work_id=nahual.id,
                chapter_number=2,
                title="Pacto de Obsidiana",
                requires_tokens=False,
                token_cost=0,
                sha256_authorship_seal="4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
            ),
            Chapter(
                work_id=nahual.id,
                chapter_number=3,
                title="Sombra del Jaguar",
                requires_tokens=False,
                token_cost=0,
                sha256_authorship_seal="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            ),
            Chapter(
                work_id=nahual.id,
                chapter_number=4,
                title="Eclipse sobre el Altar Q (Estreno Torneo)",
                requires_tokens=True,
                token_cost=15,
                sha256_authorship_seal="7d865e959b2466918c9863afca942d0fb89d7c9ac0c99bafc3749504ded97730",
            ),
        ]
        session.add_all(chapters)
        session.commit()
