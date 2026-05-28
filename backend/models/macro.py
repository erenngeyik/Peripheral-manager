# Macro ORM modeli — olaylar JSON blob olarak saklanır (Faz 4'te kullanılacak).
from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.database import Base


class Macro(Base):
    # Kaydedilmiş bir makro
    __tablename__ = "macros"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    loop: Mapped[bool] = mapped_column(Boolean, default=False)
    # events: [{"type": "key_down", "key": "a", "delay_ms": 120}, ...]
    events: Mapped[str] = mapped_column(Text, default="[]")
