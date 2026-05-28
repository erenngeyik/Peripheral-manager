# Genel kulaklık desteği — VID/PID eşleşmeyen tüm kulaklıklar için yedek plugin.
from devices.plugins.base_device import BaseDevice


class GenericHeadset(BaseDevice):
    # Üretici/model bilgisi olmayan genel kulaklık.
    device_type = "headset"

    def get_info(self) -> dict:
        info = super().get_info()
        info["has_eq"] = False  # TODO Faz 5: EQ desteği
        return info
