# Razer BlackWidow V4 Pro (VID 0x1532, PID 0x028D) — RGB mekanik klavye.
# Matris: 8 satır x 23 sütun (OpenRazer). Standart matris protokolü (class 0x03).
from devices.plugins.razer_base import RazerDevice


class BlackWidowV4Pro(RazerDevice):
    # BlackWidow V4 Pro klavye plugin'i.
    vendor_id = 0x1532
    product_id = 0x028D
    device_type = "keyboard"
    model_name = "Razer BlackWidow V4 Pro"

    # OpenRazer hardware tanımı: MATRIX_DIMS = [8, 23]
    matrix_rows = 8
    matrix_cols = 23

    # Gerçek cihazla doğrulandı: kontrol koleksiyonu up=0x01/u=0x00/interface=3,
    # transaction_id=0x1F (firmware status=0x02), genişletilmiş matris (0x0f).
    transaction_id = 0x1F
    control_usage_page = 0x0001
    control_usage = 0x0000
    control_interface = 3
    matrix_mode = "extended"
    # Synapse kapalıyken klavye onboard moda düşüyor; renkten önce sürücü modu şart.
    needs_driver_mode = True

    def get_info(self) -> dict:
        info = super().get_info()
        # UI tuş haritası için genel klavye şemasıyla eşle (gerçek BWV4 şeması
        # eklenene kadar). data/device_schemas/ altına özel şema eklenebilir.
        info["schema_id"] = "generic_keyboard"
        return info

    def set_static(self, color: tuple[int, int, int]) -> None:
        # BlackWidow V4 Pro genişletilmiş statik: renk args[5,6,7], ds=0x08.
        # (Gerçek cihazla doğrulandı: sürücü modu + bu düzen doğru yeşil verdi.
        # Base'in uzun biçimi (args[6,7,8]) bu cihazda renkleri kaydırıp mor veriyordu.)
        self._ensure_driver_mode()
        r, g, b = color
        args = [0x00, 0x00, 0x01, 0x00, 0x00, r, g, b]  # [vs, led, 0x01, 0,0, R,G,B]
        report = self._build_report(0x0F, 0x02, args, data_size=0x08)
        self._send(report)

    def set_dpi(self, dpi: int) -> None:
        # Klavyede DPI yok
        raise NotImplementedError("Klavye DPI ayarı desteklemiyor")
