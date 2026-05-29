# Cihaza özgü plugin yükleyici — VID/PID'ye göre doğru plugin sınıfını seçer.
# Yeni cihaz desteği eklemek için plugins/ altına dosya ekleyip burada kaydet.
from __future__ import annotations

from devices.plugins.base_device import BaseDevice
from devices.plugins.blackwidow_v4_pro import BlackWidowV4Pro
from devices.plugins.generic_keyboard import GenericKeyboard
from devices.plugins.generic_mouse import GenericMouse
from devices.plugins.generic_headset import GenericHeadset
from devices.plugins.mamba_elite import MambaElite
from devices.plugins.steelseries_headset import SteelSeriesHeadset

# VID/PID -> özel plugin eşlemesi. Yeni cihaz için plugin yazıp buraya ekle.
SPECIFIC_PLUGINS: dict[tuple[int, int], type[BaseDevice]] = {
    (0x1532, 0x028D): BlackWidowV4Pro,   # Razer BlackWidow V4 Pro (klavye)
    (0x1532, 0x006C): MambaElite,        # Razer Mamba Elite (fare)
    (0x1038, 0x12E5): SteelSeriesHeadset,  # SteelSeries kulaklık
}

# HID usage page / usage değerlerinden cihaz türü tahmini
# (Windows'ta usage_page çoğu cihaz için doludur)
USAGE_PAGE_GENERIC_DESKTOP = 0x01
USAGE_MOUSE = 0x02
USAGE_KEYBOARD = 0x06
USAGE_PAGE_CONSUMER = 0x0C  # medya tuşları / kulaklık kontrolleri


def _guess_type(hid_info: dict) -> str:
    # usage_page/usage alanlarından cihaz türünü tahmin et
    usage_page = hid_info.get("usage_page", 0)
    usage = hid_info.get("usage", 0)
    if usage_page == USAGE_PAGE_GENERIC_DESKTOP:
        if usage == USAGE_MOUSE:
            return "mouse"
        if usage == USAGE_KEYBOARD:
            return "keyboard"
    if usage_page == USAGE_PAGE_CONSUMER:
        # Üretici dizesinde kulaklık ipucu varsa headset say
        product = (hid_info.get("product_string") or "").lower()
        if any(k in product for k in ("headset", "headphone", "kulak", "audio")):
            return "headset"
    return "unknown"


def load_plugin(hid_info: dict) -> BaseDevice | None:
    # Verilen HID cihazı için uygun plugin örneğini döndür.
    vid = hid_info.get("vendor_id", 0)
    pid = hid_info.get("product_id", 0)

    # 1) Modele özgü plugin var mı?
    specific = SPECIFIC_PLUGINS.get((vid, pid))
    if specific is not None:
        # Çok koleksiyonlu cihazlarda yalnızca KONTROL koleksiyonunu yükle
        # (usage_page/usage ile). Bu hem mükerrer kartları eler hem komutu
        # doğru koleksiyona gönderir. Plugin control_usage_page/usage tanımlamazsa
        # filtre uygulanmaz (tüm koleksiyonlar yüklenir).
        cup = getattr(specific, "control_usage_page", None)
        cu = getattr(specific, "control_usage", None)
        ci = getattr(specific, "control_interface", None)
        if cup is not None and cu is not None:
            if hid_info.get("usage_page") != cup or hid_info.get("usage") != cu:
                return None
            # Aynı usage birden çok arabirimde olabilir (ör. BlackWidow u=0x00);
            # control_interface tanımlıysa arabirim numarasıyla da eşleştir.
            if ci is not None and hid_info.get("interface_number") != ci:
                return None
        return specific(hid_info)

    # 2) Yoksa türe göre generic plugin seç
    device_type = _guess_type(hid_info)
    generic_map: dict[str, type[BaseDevice]] = {
        "mouse": GenericMouse,
        "keyboard": GenericKeyboard,
        "headset": GenericHeadset,
    }
    plugin_cls = generic_map.get(device_type)
    if plugin_cls is None:
        # Tanınmayan cihazları listede gösterme (klavye/fare/kulaklık dışı)
        return None
    return plugin_cls(hid_info)
