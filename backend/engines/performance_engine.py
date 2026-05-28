# DPI, polling rate ve EQ ayarları. (STUB — Faz 5'te doldurulacak.)
from __future__ import annotations


class PerformanceEngine:
    # Cihaza özgü HID komutlarıyla performans parametrelerini ayarlar.

    def set_dpi(self, device_id: str, dpi: int) -> None:
        # TODO Faz 5: cihaz plugin'i üzerinden DPI komutu gönder
        raise NotImplementedError

    def set_polling_rate(self, device_id: str, hz: int) -> None:
        # TODO Faz 5: polling rate komutu gönder
        raise NotImplementedError

    def set_eq(self, device_id: str, bands: list[int]) -> None:
        # TODO Faz 5: kulaklık EQ bantlarını HID komutuna çevir
        raise NotImplementedError
