# Profil CRUD ve aktif profil takibi. SQLite (SQLAlchemy) üzerinde çalışır.
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from models.database import SessionLocal
from models.profile import Profile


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

    def export_profile(self, profile_id: int) -> str:
        # TODO Faz 5: profili data/profiles/ altına JSON olarak yaz
        raise NotImplementedError

    def import_profile(self, json_path: str) -> dict:
        # TODO Faz 5: JSON'dan profil içe aktar
        raise NotImplementedError
