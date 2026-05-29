# SteelSeries kulaklık (VID 0x1038, PID 0x12E5) — şimdilik yalnızca temel bağlantı.
# RGB/EQ/sidetone gibi kontroller SteelSeries protokolü araştırılınca eklenecek.
from devices.plugins.base_device import BaseDevice


class SteelSeriesHeadset(BaseDevice):
    # SteelSeries kulaklık plugin'i (temel: listeleme + bilgi).
    vendor_id = 0x1038
    product_id = 0x12E5
    device_type = "headset"
    model_name = "SteelSeries Headset"
    # Arctis çok koleksiyon sunar; tek kart için vendor koleksiyonunu seç
    # (usage_page=0xff00, usage=0x0001). Kontrol protokolü ileride buradan gider.
    control_usage_page = 0xFF00
    control_usage = 0x0001

    def get_info(self) -> dict:
        info = super().get_info()
        info["name"] = self.hid_info.get("product_string") or self.model_name
        # SteelSeries protokolü (EQ, sidetone, RGB) henüz uygulanmadı
        info["has_eq"] = False
        info["controllable"] = False
        return info

    # NOT: SteelSeries, Razer'dan farklı bir HID protokolü kullanır.
    # set_rgb / set_dpi şimdilik desteklenmiyor (BaseDevice NotImplementedError verir).
