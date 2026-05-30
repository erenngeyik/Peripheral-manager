# Razer HID protokol motoru (OpenRazer referans alınarak).
# Tüm Razer cihaz plugin'leri bu sınıftan türer; cihaza özgü değerleri
# (transaction_id, matris boyutu) alt sınıflar belirler.
#
# Protokol özeti (OpenRazer):
#   - 90 baytlık HID FEATURE report (report id 0x00)
#   - Rapor düzeni: [0]=status, [1]=transaction_id, [2..3]=remaining_packets,
#     [4]=protocol_type, [5]=data_size, [6]=command_class, [7]=command_id,
#     [8..87]=arguments(80), [88]=crc, [89]=reserved
#   - CRC = byte 2..87 (dahil) XOR
#   - SET_REPORT wValue=0x300 (feature, report id 0) — hidapi send_feature_report ile
#
# NOT: transaction_id cihazdan cihaza değişir; doğru değer gerçek cihazla
# doğrulanmalıdır (yaygın değerler: 0xFF, 0x3F, 0x1F). Ayrıca Razer cihazları
# birden çok HID arabirimi sunar; feature report yalnızca DOĞRU kontrol
# arabiriminde çalışır (genelde interface_number == 0).
from __future__ import annotations

import logging
import time

from devices.plugins.base_device import BaseDevice

logger = logging.getLogger(__name__)

RAZER_REPORT_LEN = 90  # bayt (report id hariç)

# Matris efekt kimlikleri (command_class 0x03, command_id 0x0A)
EFFECT_OFF = 0x00
EFFECT_WAVE = 0x01
EFFECT_REACTIVE = 0x02
EFFECT_BREATHING = 0x03
EFFECT_SPECTRUM = 0x04
EFFECT_CUSTOM = 0x05
EFFECT_STATIC = 0x06

# DPI komutu depolama bayrağı
NOSTORE = 0x00  # anlık (kalıcı değil)
VARSTORE = 0x01  # kalıcı


def _crc(report: bytearray) -> int:
    # CRC = byte 2..87 (dahil) XOR
    crc = 0
    for i in range(2, 88):
        crc ^= report[i]
    return crc


class RazerDevice(BaseDevice):
    # Razer cihazları için ortak taban. Alt sınıflar şu alanları geçersiz kılar:
    transaction_id: int = 0xFF  # cihaza göre değişebilir (gerçek cihazla doğrula)
    matrix_rows: int = 1
    matrix_cols: int = 0
    model_name: str = "Razer Device"
    # Feature report'un çalıştığı KONTROL koleksiyonu. Razer cihazları aynı USB
    # arabiriminde birden çok HID koleksiyonu sunar; load_plugin yalnızca bu
    # koleksiyonu yükler. Değerler cihaza göre değişir (gerçek cihazla doğrulandı):
    #   Mamba Elite       -> up=0x01, u=0x02 (interface farketmez)
    #   BlackWidow V4 Pro -> up=0x01, u=0x00, interface=3
    control_usage_page: int = 0x0001
    control_usage: int = 0x0002
    # Aynı usage birden çok arabirimdeyse ayırt etmek için (None = farketmez)
    control_interface: int | None = None
    # Matris komut biçimi: "standard" (0x03) eski cihazlar, "extended" (0x0f) yeniler
    matrix_mode: str = "standard"
    # Renk komutundan önce sürücü moduna alınsın mı (Synapse kapalıyken gerekli).
    # Klavye gibi cihazlar onboard moddayken matris komutlarını yok sayar.
    needs_driver_mode: bool = False
    # Sürücü modu gönderildi mi (efekt başına bir kez)
    _driver_mode_set: bool = False

    # --- Bilgi ---------------------------------------------------------

    def get_info(self) -> dict:
        info = super().get_info()
        info["name"] = self.hid_info.get("product_string") or self.model_name
        info["led_count"] = self.matrix_rows * self.matrix_cols
        return info

    @property
    def led_count(self) -> int:
        return self.matrix_rows * self.matrix_cols

    # --- Düşük seviye rapor --------------------------------------------

    def _build_report(
        self, command_class: int, command_id: int, args: list[int], data_size: int | None = None
    ) -> bytearray:
        # Verilen komut için 90 baytlık raporu oluştur (CRC dahil).
        report = bytearray(RAZER_REPORT_LEN)
        report[0] = 0x00  # status
        report[1] = self.transaction_id
        # report[2..3] remaining_packets = 0
        report[4] = 0x00  # protocol_type
        report[5] = data_size if data_size is not None else len(args)
        report[6] = command_class
        report[7] = command_id
        for i, b in enumerate(args):
            report[8 + i] = b & 0xFF
        report[88] = _crc(report)
        return report

    def _send(self, report: bytearray) -> None:
        # Feature report gönder (report id 0x00 önde).
        if self.driver is None:
            raise RuntimeError("HID sürücüsü bağlı değil")
        self.driver.send_feature_report(self.hid_info, bytes([0x00]) + bytes(report))

    def _query(self, report: bytearray) -> bytes:
        # Komutu gönder ve yanıt feature report'unu oku; arguments (80 bayt) döndür.
        self._send(report)
        time.sleep(0.01)  # cihazın yanıtı hazırlaması için kısa bekleme
        resp = self.driver.get_feature_report(self.hid_info, 0x00, RAZER_REPORT_LEN + 1)
        if not resp or len(resp) < RAZER_REPORT_LEN + 1:
            return b""
        # resp[0] = report id; gerçek rapor resp[1:], arguments 8..87
        return resp[1 + 8 : 1 + 88]

    # --- Yüksek seviye kontrol -----------------------------------------

    def set_driver_mode(self) -> None:
        # Cihazı sürücü/yazılım moduna al (device mode = 0x03).
        report = self._build_report(0x00, 0x04, [0x03, 0x00], data_size=0x02)
        self._send(report)

    def _ensure_driver_mode(self) -> None:
        # Gerekiyorsa sürücü modunu bir kez gönder (efekt başında).
        if self.needs_driver_mode and not self._driver_mode_set:
            try:
                self.set_driver_mode()
            except Exception as exc:  # pragma: no cover
                logger.info("Sürücü modu ayarlanamadı: %s", exc)
                return
            self._driver_mode_set = True

    def set_static(self, color: tuple[int, int, int]) -> None:
        # Tüm cihazı tek renge boya (en güvenilir yol; her iki modda doğrulandı).
        self._ensure_driver_mode()
        r, g, b = color
        if self.matrix_mode == "extended":
            # Genişletilmiş matris statik (class 0x0f, id 0x02).
            # args = [varstore, led_id, effect=0x01(static), 0x00, 0x00, 0x01, r,g,b]
            args = [0x00, 0x00, 0x01, 0x00, 0x00, 0x01, r, g, b]
            report = self._build_report(0x0F, 0x02, args, data_size=0x09)
        else:
            # Standart matris statik (class 0x03, id 0x0A)
            args = [EFFECT_STATIC, r, g, b]
            report = self._build_report(0x03, 0x0A, args, data_size=0x04)
        self._send(report)

    def set_custom_frame_row(self, row: int, colors: list[tuple[int, int, int]]) -> None:
        # Bir satırdaki LED'leri tek tek boya (custom frame).
        # NOT: Genişletilmiş mod için arg düzeni DENEYSEL (gerçek cihazla
        # doğrulanmadı); tek renkli efektler set_static ile güvenle çalışır.
        if not colors:
            return
        stop_col = len(colors) - 1
        if self.matrix_mode == "extended":
            # class 0x0f, id 0x03: [0xFF, row, start_col, stop_col, RGB...]
            args = [0xFF, row, 0x00, stop_col]
            for (r, g, b) in colors:
                args.extend([r, g, b])
            data_size = 5 + len(colors) * 3
            report = self._build_report(0x0F, 0x03, args, data_size=data_size)
        else:
            # class 0x03, id 0x0B: [row, start_col, stop_col, RGB...]
            args = [row, 0x00, stop_col]
            for (r, g, b) in colors:
                args.extend([r, g, b])
            data_size = 4 + len(colors) * 3
            report = self._build_report(0x03, 0x0B, args, data_size=data_size)
        self._send(report)

    def apply_custom_effect(self) -> None:
        # Yüklenen custom frame'i etkinleştir.
        if self.matrix_mode == "extended":
            # Genişletilmiş custom efekt (DENEYSEL)
            report = self._build_report(0x0F, 0x02, [0x00, 0x00, 0x08], data_size=0x03)
        else:
            report = self._build_report(0x03, 0x0A, [EFFECT_CUSTOM], data_size=0x01)
        self._send(report)

    def set_rgb(self, colors: list[tuple[int, int, int]]) -> None:
        # RGBEngine LED başına renk gönderir. Tek/aynı renkse statik (güvenilir),
        # değilse satır satır custom frame + custom efekt.
        if not colors:
            return
        self._ensure_driver_mode()
        unique = set(colors)
        if len(unique) == 1:
            self.set_static(colors[0])
            return
        # Matris satırlarına böl ve her satırı gönder
        cols = max(1, self.matrix_cols)
        for row in range(self.matrix_rows):
            row_colors = colors[row * cols : (row + 1) * cols]
            if row_colors:
                self.set_custom_frame_row(row, row_colors)
        self.apply_custom_effect()

    def set_dpi(self, dpi: int) -> None:
        # DPI ayarla (yalnızca fareler destekler; klavyede geçersiz kılınmaz).
        dpi = max(100, min(self.dpi_max, dpi))
        args = [
            NOSTORE,
            (dpi >> 8) & 0xFF,
            dpi & 0xFF,  # X
            (dpi >> 8) & 0xFF,
            dpi & 0xFF,  # Y
            0x00,
            0x00,
        ]
        report = self._build_report(0x04, 0x05, args, data_size=0x07)
        self._send(report)

    # Fareler bu üst sınırı geçersiz kılar
    dpi_max: int = 16000

    # --- Firmware ------------------------------------------------------

    def get_firmware_info(self) -> dict:
        # Razer firmware sürümü (class 0x00, id 0x81) ve seri no (id 0x82) sorgula.
        info = super().get_firmware_info()
        info["queryable"] = True
        try:
            args = self._query(self._build_report(0x00, 0x81, [0x00, 0x00], data_size=0x02))
            if len(args) >= 2 and (args[0] or args[1]):
                info["firmware_version"] = f"{args[0]}.{args[1]:02d}"
        except Exception as exc:  # pragma: no cover
            logger.info("Razer firmware sorgusu başarısız: %s", exc)
        try:
            serial = self._query(self._build_report(0x00, 0x82, [0x00] * 22, data_size=0x16))
            text = serial.split(b"\x00", 1)[0].decode("ascii", "ignore").strip()
            if text:
                info["serial_number"] = text
        except Exception:  # pragma: no cover
            pass
        return info
