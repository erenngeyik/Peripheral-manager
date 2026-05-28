# Global kısayol tuşlarını dinler. (STUB — Faz 4/5'te doldurulacak.)
from __future__ import annotations

from typing import Callable


class HotkeyListener:
    # pynput global hotkey ile kayıtlı kısayolları yakalar.

    def __init__(self) -> None:
        # kombinasyon -> callback eşlemesi (ör. "<ctrl>+<alt>+1")
        self.bindings: dict[str, Callable[[], None]] = {}

    def register(self, combo: str, callback: Callable[[], None]) -> None:
        # TODO Faz 4: kısayol kaydet
        self.bindings[combo] = callback

    def start(self) -> None:
        # TODO Faz 4: dinleyiciyi başlat
        raise NotImplementedError
