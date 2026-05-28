# Tuş/düğme yeniden atama. (STUB — Faz 4'te doldurulacak.)
from __future__ import annotations


class InputRemapper:
    # pynput ile global dinleyici; remap tablosuna göre tuşları yeniden eşler.

    def __init__(self) -> None:
        # kaynak tuş -> hedef (macro_id veya OS tuşu)
        self.remap_table: dict[str, str] = {}

    def start(self) -> None:
        # TODO Faz 4: global klavye/fare dinleyicisini başlat
        raise NotImplementedError

    def stop(self) -> None:
        # TODO Faz 4: dinleyiciyi durdur
        raise NotImplementedError
