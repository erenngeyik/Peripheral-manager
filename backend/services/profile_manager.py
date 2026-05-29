# Profil CRUD ve aktif profil takibi. SQLite (SQLAlchemy) üzerinde çalışır.
from __future__ import annotations

import json
import os
import re
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from models.database import SessionLocal
from models.profile import KeyAssignment, Profile

# Dışa aktarılan profillerin yazılacağı dizin (proje kökü/data/profiles)
_PROFILES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data",
    "profiles",
)
# Dosya adı için güvenli olmayan karakterleri temizle
_UNSAFE_FILENAME = re.compile(r"[^A-Za-z0-9_-]+")

# Dışa aktarım biçimi sürümü (ileride uyumluluk için)
EXPORT_VERSION = 1


def _to_dict(profile: Profile) -> dict:
    # ORM nesnesini UI'a gönderilecek sade sözlüğe çevir
    return {
        "id": profile.id,
        "name": profile.name,
        "device_id": profile.device_id,
        "is_active": profile.is_active,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }


class ProfileManager:
    # Profillerin oluşturulması, listelenmesi, aktifleştirilmesi, silinmesi.

    def _session(self) -> Session:
        # Her işlem için kısa ömürlü session
        return SessionLocal()

    def list_profiles(self, device_id: str | None = None) -> list[dict]:
        # Tüm profilleri (veya bir cihaza ait olanları) döndür
        with self._session() as db:
            stmt = select(Profile)
            if device_id is not None:
                stmt = stmt.where(Profile.device_id == device_id)
            profiles = db.scalars(stmt.order_by(Profile.created_at)).all()
            return [_to_dict(p) for p in profiles]

    def get_profile(self, profile_id: int) -> dict | None:
        # Tekil profili döndür (yoksa None)
        with self._session() as db:
            profile = db.get(Profile, profile_id)
            return _to_dict(profile) if profile else None

    def create_profile(self, name: str, device_id: str) -> dict:
        # Yeni boş profil oluştur
        with self._session() as db:
            profile = Profile(name=name, device_id=device_id, created_at=datetime.utcnow())
            db.add(profile)
            db.commit()
            db.refresh(profile)
            return _to_dict(profile)

    def delete_profile(self, profile_id: int) -> bool:
        # Profili sil. Silindiyse True, bulunamadıysa False döner.
        with self._session() as db:
            profile = db.get(Profile, profile_id)
            if profile is None:
                return False
            db.delete(profile)
            db.commit()
            return True

    def activate_profile(self, profile_id: int) -> dict | None:
        # Profili aktif et: aynı cihazın diğer profillerini pasifleştir.
        # NOT: Cihaza gerçek uygulama (RGB/atama gönderimi) Faz 3'te eklenecek.
        with self._session() as db:
            profile = db.get(Profile, profile_id)
            if profile is None:
                return None
            # Aynı cihazdaki tüm profilleri pasifle, sonra bunu aktif et
            db.execute(
                update(Profile)
                .where(Profile.device_id == profile.device_id)
                .values(is_active=False)
            )
            profile.is_active = True
            db.commit()
            db.refresh(profile)
            return _to_dict(profile)

    def export_profile(self, profile_id: int) -> dict | None:
        # Profili (+ tuş atamalarını) insan-okunabilir JSON sözlüğü olarak döndür
        # ve data/profiles/{ad}.json dosyasına yaz. Bulunamazsa None.
        with self._session() as db:
            profile = db.get(Profile, profile_id)
            if profile is None:
                return None
            data = {
                "version": EXPORT_VERSION,
                "name": profile.name,
                "device_id": profile.device_id,
                "assignments": [
                    {
                        "key_code": a.key_code,
                        "action_type": a.action_type,
                        "action_value": a.action_value,
                    }
                    for a in profile.assignments
                ],
            }

        # Dosyaya yaz (dışa aktarım/paylaşım için)
        os.makedirs(_PROFILES_DIR, exist_ok=True)
        safe = _UNSAFE_FILENAME.sub("_", profile.name) or "profile"
        path = os.path.join(_PROFILES_DIR, f"{safe}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data

    def import_profile(self, data: dict) -> dict:
        # JSON sözlüğünden yeni profil (+ atamalar) oluştur.
        name = str(data.get("name") or "İçe Aktarılan Profil")
        device_id = str(data.get("device_id") or "")
        assignments = data.get("assignments") or []

        with self._session() as db:
            profile = Profile(name=name, device_id=device_id, created_at=datetime.utcnow())
            db.add(profile)
            db.flush()  # id almak için
            for a in assignments:
                db.add(
                    KeyAssignment(
                        profile_id=profile.id,
                        key_code=str(a.get("key_code", "")),
                        action_type=str(a.get("action_type", "")),
                        action_value=str(a.get("action_value", "")),
                    )
                )
            db.commit()
            db.refresh(profile)
            return _to_dict(profile)
