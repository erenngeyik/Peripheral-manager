# Makro kayıt, oynatma ve planlama. (STUB — Faz 4'te doldurulacak.)
from __future__ import annotations


class MacroEngine:
    # pynput ile giriş olaylarını kaydeder ve ayrı thread'de oynatır.

    def start_recording(self) -> None:
        # TODO Faz 4: pynput dinleyicilerini başlat
        raise NotImplementedError

    def stop_recording(self) -> list[dict]:
        # TODO Faz 4: kaydı bitir, olay listesini döndür
        raise NotImplementedError

    def play_macro(self, macro_id: int, loop: bool = False) -> None:
        # TODO Faz 4: makroyu ayrı thread'de oynat
        raise NotImplementedError
