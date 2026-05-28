# Çalışan uygulamayı izleyip kurala göre profil değiştirir. (STUB — Faz 5.)
from __future__ import annotations


class AppWatcher:
    # psutil ile ön plandaki uygulamayı izler, app_rules tablosuyla eşler.

    def __init__(self) -> None:
        # exe_name -> profile_id kural tablosu
        self.rules: dict[str, int] = {}

    def start(self) -> None:
        # TODO Faz 5: arka plan izleme thread'ini başlat
        raise NotImplementedError

    def stop(self) -> None:
        # TODO Faz 5: izlemeyi durdur
        raise NotImplementedError
