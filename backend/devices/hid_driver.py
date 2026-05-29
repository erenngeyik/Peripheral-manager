# hidapi sarmalayıcı — ham HID okuma/yazma işlemleri burada izole edilir.
# Bu katman dışında hiçbir yerde doğrudan hidapi çağrısı yapılmaz.
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# hidapi opsiyonel: kurulu değilse uygulama yine de açılır (cihazsız mod)
try:
    import hid  # hidapi paketinin Python binding'i
    HID_AVAILABLE = True
except ImportError:  # pragma: no cover
    hid = None
    HID_AVAILABLE = False
    logger.warning("hidapi bulunamadı — cihaz iletişimi devre dışı (sadece UI)")


class HIDDriver:
    # Ham HID cihaz I/O sağlar. enumerate ile listeler, write ile komut gönderir.

    def enumerate(self) -> list[dict]:
        # Sistemdeki tüm HID cihazlarını listele. hidapi yoksa boş liste döner.
        if not HID_AVAILABLE:
            return []
        try:
            return hid.enumerate()
        except Exception as exc:  # pragma: no cover
            logger.error("HID enumerate hatası: %s", exc)
            return []

    def write(self, hid_info: dict, data: bytes) -> int:
        # Belirli bir cihaza ham bayt dizisi yaz. Açıp yazıp kapatır.
        if not HID_AVAILABLE:
            raise RuntimeError("hidapi yüklü değil")
        device = hid.device()
        try:
            device.open_path(hid_info["path"])
            return device.write(data)
        finally:
            device.close()

    def read(self, hid_info: dict, length: int = 64, timeout_ms: int = 100) -> bytes:
        # Belirli bir cihazdan veri oku.
        if not HID_AVAILABLE:
            raise RuntimeError("hidapi yüklü değil")
        device = hid.device()
        try:
            device.open_path(hid_info["path"])
            device.set_nonblocking(1)
            return bytes(device.read(length, timeout_ms))
        finally:
            device.close()

    # --- Feature report (Razer vb. cihazlar bunu kullanır) -------------

    def send_feature_report(self, hid_info: dict, data: bytes) -> int:
        # Feature report gönder. data[0] = report id (Razer için 0x00).
        if not HID_AVAILABLE:
            raise RuntimeError("hidapi yüklü değil")
        device = hid.device()
        try:
            device.open_path(hid_info["path"])
            return device.send_feature_report(data)
        finally:
            device.close()

    def get_feature_report(self, hid_info: dict, report_id: int, length: int) -> bytes:
        # Feature report oku (length = report id dahil bayt sayısı).
        if not HID_AVAILABLE:
            raise RuntimeError("hidapi yüklü değil")
        device = hid.device()
        try:
            device.open_path(hid_info["path"])
            return bytes(device.get_feature_report(report_id, length))
        finally:
            device.close()
