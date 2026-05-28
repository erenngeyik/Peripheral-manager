# Profil CRUD ve aktif profil takibi. (STUB — Faz 2'de doldurulacak.)
from __future__ import annotations


class ProfileManager:
    # Profillerin oluşturulması, aktifleştirilmesi, içe/dışa aktarımı.

    def create_profile(self, name: str, device_id: str) -> dict:
        # TODO Faz 2: SQLite'a yeni boş profil ekle
        raise NotImplementedError

    def activate_profile(self, profile_id: int) -> None:
        # TODO Faz 2: aktif profili değiştir ve cihaza uygula
        raise NotImplementedError

    def export_profile(self, profile_id: int) -> str:
        # TODO Faz 5: profili data/profiles/ altına JSON olarak yaz
        raise NotImplementedError

    def import_profile(self, json_path: str) -> dict:
        # TODO Faz 5: JSON'dan profil içe aktar
        raise NotImplementedError
