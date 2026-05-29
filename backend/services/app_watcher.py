# Çalışan ön plan uygulamasını izleyip kurala göre profil değiştirir.
# Windows: win32gui ile aktif pencere -> PID -> psutil ile exe adı.
# pywin32/psutil opsiyoneldir: yoksa izleme devre dışı görünür.
from __future__ import annotations

import logging
import threading
import time
from typing import Callable

logger = logging.getLogger(__name__)

# Opsiyonel bağımlılıklar — kurulu değilse uygulama yine çalışır
try:
    import psutil
    import win32gui
    import win32process

    WATCHER_AVAILABLE = True
except ImportError:  # pragma: no cover
    psutil = None
    win32gui = None
    win32process = None
    WATCHER_AVAILABLE = False
    logger.warning("psutil/pywin32 bulunamadı — otomatik profil değiştirme devre dışı")

# Ön plan kontrol aralığı (saniye)
POLL_INTERVAL = 1.5


class AppWatcher:
    # psutil + win32gui ile ön plandaki uygulamayı izler, app_rules ile eşler.

    def __init__(self, get_rules: Callable[[], dict[str, int]], activate: Callable[[int], None]) -> None:
        # get_rules: {exe_name: profile_id} sözlüğü döndüren geri çağırım
        # activate: profile_id alıp aktifleştiren geri çağırım
        self._get_rules = get_rules
        self._activate = activate
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        # Aynı profile tekrar tekrar geçmeyi önlemek için son uygulanan exe
        self._last_exe: str | None = None
        self._current_exe: str | None = None

    @property
    def available(self) -> bool:
        return WATCHER_AVAILABLE

    def status(self) -> dict:
        # UI için: availability, çalışma durumu, mevcut ön plan exe
        return {
            "available": WATCHER_AVAILABLE,
            "running": self._thread is not None and self._thread.is_alive(),
            "current_exe": self._current_exe,
        }

    def current_exe(self) -> str | None:
        # Ön plandaki pencerenin exe adını döndür (anlık).
        if not WATCHER_AVAILABLE:
            return None
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return None
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if not pid:
                return None
            return psutil.Process(pid).name()
        except Exception:  # pragma: no cover
            return None

    def start(self) -> None:
        # İzleme thread'ini başlat.
        if not WATCHER_AVAILABLE or (self._thread and self._thread.is_alive()):
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        logger.info("AppWatcher başlatıldı")

    def stop(self) -> None:
        # İzlemeyi durdur.
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None

    def _watch_loop(self) -> None:
        while not self._stop.is_set():
            exe = self.current_exe()
            self._current_exe = exe
            if exe and exe != self._last_exe:
                # Ön plan uygulaması değişti — kural var mı?
                rules = self._get_rules()
                profile_id = rules.get(exe)
                if profile_id is not None:
                    try:
                        self._activate(profile_id)
                        logger.info("AppWatcher: %s -> profil %s", exe, profile_id)
                    except Exception as exc:  # pragma: no cover
                        logger.error("AppWatcher profil aktifleştirme hatası: %s", exc)
                self._last_exe = exe
            self._stop.wait(POLL_INTERVAL)
