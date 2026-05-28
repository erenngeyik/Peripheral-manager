# SQLAlchemy kurulumu — engine, Base ve session fabrikası.
# Veritabanı: data/peripheral_manager.db (proje köküne göre).
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# backend/models/database.py -> proje kökü iki üst dizin
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DB_PATH = os.path.join(_BASE_DIR, "data", "peripheral_manager.db")

DATABASE_URL = f"sqlite:///{_DB_PATH}"

# check_same_thread=False: FastAPI + engine thread'leri için
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    # Tüm ORM modellerinin türediği temel sınıf
    pass


def init_db() -> None:
    # Tabloları oluştur (yoksa). Faz 2'de migration aracına geçilebilir.
    # Modellerin Base'e kayıtlı olması için import edilmeleri gerekir.
    from models import profile, macro, device_config  # noqa: F401

    os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_session():
    # FastAPI bağımlılığı olarak kullanılabilir bir session üretici
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
