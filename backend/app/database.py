from motor_telas.base import Base  # noqa: F401  (os modelos do app usam a mesma base)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine)


def get_session():
    with SessionLocal() as sessao:
        yield sessao
