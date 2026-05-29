# Tüm cihaz plugin'lerinin türediği soyut temel sınıf.
# Cihaza özgü HID komut dizilerini alt sınıflar uygular.
from __future__ import annotations

from abc import ABC
from typing import Optional


class BaseDevice(ABC):
    # Bir HID cihazını temsil eder. Plugin'ler bu sınıftan türetilir.

    # Alt sınıflar bu üç alanı geçersiz kılar (VID/PID eşleştirme için)
    vendor_id: int = 0x0000
    product_id: int = 0x0000
    device_type: str = "unknown"  # "mouse" | "keyboard" | "headset"

    def __init__(self, hid_info: dict, driver: Optional["object"] = None) -> None:
        # hid_info: hidapi.enumerate() sözlüğü
        # driver: ham HID I/O için HIDDriver örneği (lazy açılır)
        self.hid_info = hid_info
        self.driver = driver

    # --- Bilgi ---------------------------------------------------------

    def get_info(self) -> dict:
        # Cihazın UI'a gönderilecek özet bilgisi (model, LED sayısı, düğmeler)
        return {
            "id": self.device_id,
            "name": self.hid_info.get("product_string") or "Bilinmeyen Cihaz",
            "manufacturer": self.hid_info.get("manufacturer_string") or "",
            "type": self.device_type,
            "vendor_id": self.vendor_id or self.hid_info.get("vendor_id", 0),
            "product_id": self.product_id or self.hid_info.get("product_id", 0),
            "path": self.hid_info.get("path", b"").decode("utf-8", "ignore")
            if isinstance(self.hid_info.get("path"), bytes)
            else self.hid_info.get("path", ""),
            "led_count": 0,
            "buttons": [],
            "connected": True,
        }

    @property
    def device_id(self) -> str:
        # VID:PID:path tabanlı kararlı kimlik
        path = self.hid_info.get("path", b"")
        if isinstance(path, bytes):
            path = path.decode("utf-8", "ignore")
        vid = self.hid_info.get("vendor_id", self.vendor_id)
        pid = self.hid_info.get("product_id", self.product_id)
        return f"{vid:04x}:{pid:04x}:{abs(hash(path)) % 100000:05d}"

    # --- Kontrol (alt sınıflar destekledikçe geçersiz kılar) -----------

    def set_rgb(self, colors: list[tuple[int, int, int]]) -> None:
        # LED başına renk gönder. Varsayılan: desteklenmiyor.
        raise NotImplementedError("Bu cihaz RGB desteklemiyor")

    def set_dpi(self, dpi: int) -> None:
        # DPI ayarla (fare için). Varsayılan: desteklenmiyor.
        raise NotImplementedError("Bu cihaz DPI ayarı desteklemiyor")

    def send_command(self, cmd: bytes) -> None:
        # Ham HID komutu gönder
        if self.driver is None:
            raise RuntimeError("HID sürücüsü bağlı değil")
        self.driver.write(self.hid_info, cmd)

    # --- Firmware ------------------------------------------------------

    def get_firmware_info(self) -> dict:
        # Cihaz firmware/donanım bilgisi.
        # Gerçek firmware sürümü üreticiye özel bir HID komutu gerektirir; generic
        # plugin bunu bilemez. Bu yüzden USB tanımlayıcısındaki release_number'ı
        # (bcdDevice) donanım sürümü olarak döndürürüz. Cihaza özel plugin'ler bu
        # metodu gerçek firmware sorgusuyla geçersiz kılabilir.
        release = self.hid_info.get("release_number", 0)
        # bcdDevice biçimi: üst bayt . alt bayt (örn. 0x0210 -> "2.10")
        version = f"{(release >> 8) & 0xFF}.{release & 0xFF:02d}" if release else None
        return {
            "device_id": self.device_id,
            "hardware_version": version,  # USB release_number'dan türetildi
            "firmware_version": None,  # generic cihazda bilinmiyor
            "manufacturer": self.hid_info.get("manufacturer_string") or "",
            "product": self.hid_info.get("product_string") or "",
            "serial_number": self.hid_info.get("serial_number") or "",
            "queryable": False,  # gerçek firmware sorgusu desteklenmiyor (generic)
        }
