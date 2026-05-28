# RGB efektleri ve animasyon döngüsü. (STUB — Faz 3'te doldurulacak.)
from __future__ import annotations

from abc import ABC, abstractmethod


class Effect(ABC):
    # Tüm RGB efektlerinin temel sınıfı. render frame başına renk listesi döndürür.

    @abstractmethod
    def render(self, frame_n: int) -> list[tuple[int, int, int]]:
        # frame_n: animasyon kare numarası -> LED başına (r, g, b)
        ...


class StaticEffect(Effect):
    # Sabit renk efekti
    def __init__(self, color: tuple[int, int, int], led_count: int) -> None:
        self.color = color
        self.led_count = led_count

    def render(self, frame_n: int) -> list[tuple[int, int, int]]:
        return [self.color] * self.led_count


class RGBEngine:
    # AnimationLoop thread'i ile efekti ~60fps hesaplar, HIDDriver'a gönderir.

    def apply_effect(self, device_id: str, effect: Effect) -> None:
        # TODO Faz 3: animasyon döngüsünü başlat ve cihaza yaz
        raise NotImplementedError

    def stop(self, device_id: str) -> None:
        # TODO Faz 3: efekt döngüsünü durdur
        raise NotImplementedError
