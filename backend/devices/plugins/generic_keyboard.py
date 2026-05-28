# Genel klavye desteği — VID/PID eşleşmeyen tüm klavyeler için yedek plugin.
from devices.plugins.base_device import BaseDevice


class GenericKeyboard(BaseDevice):
    # Üretici/model bilgisi olmayan genel klavye.
    device_type = "keyboard"

    def get_info(self) -> dict:
        info = super().get_info()
        # device_schemas/generic_keyboard.json ile eşlenir (UI tuş haritası)
        info["schema_id"] = "generic_keyboard"
        return info
