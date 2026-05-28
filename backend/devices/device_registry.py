# Bağlı cihazların merkezi kaydı — listeleme ve (Faz 1'de basit) hot-plug.
# hidapi.enumerate() sonuçlarını plugin'lere eşler.
from __future__ import annotations

import logging
import threading

from devices.hid_driver import HIDDriver
from devices.plugins.base_device import BaseDevice
from devices.usb_abstraction import load_plugin

logger = logging.getLogger(__name__)


class DeviceRegistry:
    # Tüm bağlı cihazları tutar; UI'a özet bilgi sağlar.

    def __init__(self) -> None:
        self.driver = HIDDriver()
        self._devices: dict[str, BaseDevice] = {}
        self._lock = threading.Lock()
        self._running = False

    def start(self) -> None:
        # Açılışta ilk taramayı yap. (Faz 1: periyodik hot-plug yok, manuel refresh.)
        self._running = True
        self.refresh()
        logger.info("DeviceRegistry başlatıldı — %d cihaz", len(self._devices))

    def stop(self) -> None:
        # Kapanışta temizlik
        self._running = False
        with self._lock:
            self._devices.clear()

    def refresh(self) -> None:
        # HID cihazlarını yeniden tara ve plugin'lere eşle.
        found: dict[str, BaseDevice] = {}
        for hid_info in self.driver.enumerate():
            plugin = load_plugin(hid_info)
            if plugin is None:
                continue
            plugin.driver = self.driver
            found[plugin.device_id] = plugin
        with self._lock:
            self._devices = found

    def list_devices(self) -> list[dict]:
        # UI için tüm cihazların özet bilgisini döndür.
        with self._lock:
            return [dev.get_info() for dev in self._devices.values()]

    def get_device(self, device_id: str) -> BaseDevice | None:
        # Kimliğe göre tekil cihaz örneği (engine/service katmanı kullanır).
        with self._lock:
            return self._devices.get(device_id)
