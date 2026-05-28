# DeviceConfig ve AppRule ORM modelleri (Faz 2/5'te kullanılacak).
from __future__ import annotations

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.database import Base


class DeviceConfig(Base):
    # Bir cihazın kalıcı ayarları (DPI, polling rate vb.)
    __tablename__ = "device_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), unique=True)
    # settings: cihaza özgü serbest biçimli JSON
    settings: Mapped[str] = mapped_column(Text, default="{}")


class AppRule(Base):
    # "chrome.exe çalışınca Gaming Profile aktif et" kuralı (AppWatcher kullanır)
    __tablename__ = "app_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exe_name: Mapped[str] = mapped_column(String(120), unique=True)
    profile_id: Mapped[int] = mapped_column(Integer)
