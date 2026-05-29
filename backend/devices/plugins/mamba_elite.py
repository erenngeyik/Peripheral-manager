# Razer Mamba Elite (VID 0x1532, PID 0x006C) — RGB kablolu fare.
# Matris: 1 satır x 20 sütun (yan LED şeritleri + logo + tekerlek). DPI max 16000.
from devices.plugins.razer_base import RazerDevice


class MambaElite(RazerDevice):
    # Mamba Elite fare plugin'i.
    vendor_id = 0x1532
    product_id = 0x006C
    device_type = "mouse"
    model_name = "Razer Mamba Elite"

    # OpenRazer hardware tanımı: MATRIX_DIMS = [1, 20], DPI_MAX = 16000
    matrix_rows = 1
    matrix_cols = 20
    dpi_max = 16000

    # Gerçek cihazla doğrulandı: kontrol koleksiyonu up=0x01/u=0x02,
    # transaction_id=0x3F. GENİŞLETİLMİŞ matris (0x0f) — standart (0x03) komut
    # işe yaramadı, genişletilmiş statik mavi yandı.
    transaction_id = 0x3F
    control_usage_page = 0x0001
    control_usage = 0x0002
    matrix_mode = "extended"

    def get_info(self) -> dict:
        info = super().get_info()
        info["buttons"] = ["left", "right", "middle", "forward", "back", "dpi_up", "dpi_down"]
        info["dpi_max"] = self.dpi_max
        return info
