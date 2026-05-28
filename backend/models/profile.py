# Profile ORM modeli + key_assignments tablosu (Faz 2'de doldurulacak).
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.database import Base


class Profile(Base):
    # Bir cihaza ait ayar profili
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_id: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    assignments: Mapped[list["KeyAssignment"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class KeyAssignment(Base):
    # Profil içindeki tek bir tuş/düğme ataması
    __tablename__ = "key_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"))
    key_code: Mapped[str] = mapped_column(String(32))
    action_type: Mapped[str] = mapped_column(String(32))  # key | macro | media | script
    action_value: Mapped[str] = mapped_column(String(255))

    profile: Mapped["Profile"] = relationship(back_populates="assignments")
