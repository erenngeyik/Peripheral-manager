# Genel fare desteği — VID/PID eşleşmeyen tüm fareler için yedek plugin.
from devices.plugins.base_device import BaseDevice


class GenericMouse(BaseDevice):
    # Üretici/model bilgisi olmayan genel fare. Sadece listeleme + temel bilgi.
    device_type = "mouse"

    def get_info(self) -> dict:
        info = super().get_info()
        info["buttons"] = ["left", "right", "middle"]
        return info
