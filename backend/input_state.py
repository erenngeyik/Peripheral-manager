# Paylaşılan girdi odak durumu — pynput dinleyicilerinin yalnızca uygulama
# penceresi odaktayken olay işlemesini sağlar (sistem genelinde değil).
from __future__ import annotations

import threading


class FocusState:
    # Electron pencere odağını yansıtan thread-safe bayrak.

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Güvenli varsayılan: odakta değil (aksi bildirilene kadar olay kaydetme)
        self._focused = False

    def set_focused(self, focused: bool) -> None:
        # Electron focus/blur bildirimiyle güncellenir
        with self._lock:
            self._focused = focused

    @property
    def focused(self) -> bool:
        with self._lock:
            return self._focused


# Uygulama genelinde tek örnek
focus_state = FocusState()
