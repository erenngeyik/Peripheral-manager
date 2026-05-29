---
name: next-real-device-mouse-plugin
description: Gerçek cihaz plugin'leri durumu — Razer/SteelSeries eklendi, gerçek cihazla doğrulama bekliyor
metadata:
  type: project
---

2026-05-29 itibarıyla PeriphManager'ın 5 fazı tamamlandı. Ardından **3 gerçek cihaz plugin'i** eklendi (`backend/devices/plugins/`):

- **BlackWidow V4 Pro** (1532:028D) — klavye, matris 8×23, `transaction_id=0x1F`
- **Mamba Elite** (1532:006C) — fare, matris 1×20, DPI max 16000, `transaction_id=0x3F`
- **SteelSeries kulaklık** (1038:12E5) — yalnızca temel bağlantı (kontrol yok)

Ortak protokol motoru `razer_base.py` (OpenRazer referansı): 90 baytlık HID feature report, CRC = byte 2–87 XOR, statik/custom frame/DPI/firmware komutları. `hid_driver.py`'ye `send_feature_report`/`get_feature_report` eklendi. `usb_abstraction.py` SPECIFIC_PLUGINS'e kaydedildi + kontrol arabirimi (interface 0) filtresi.

**Gerçek cihaz testi (2026-05-29) bulguları:**
- **Mamba Elite DOĞRULANDI:** firmware 1.01 + seri numarası geldi → CRC, feature report mekanizması ve `transaction_id=0x3F` DOĞRU.
- **Razer kontrol koleksiyonu = usage_page 0x0001, usage 0x0002.** Razer cihazları aynı USB arabiriminde çok koleksiyon sunar; `load_plugin` artık `interface_number` yerine bu usage_page/usage ile filtreler (`control_usage_page`/`control_usage` sınıf alanları). Bu hem mükerrer kartları eledi hem BlackWidow'u doğru arabirime yönlendirdi. SteelSeries için vendor koleksiyonu 0xff00/0x0001 seçildi. Gerçek enumerate ile doğrulandı: her cihaz tam 1 kart.

**Gerçek cihaz teşhisiyle KESİNLEŞEN değerler (statik kırmızı ikisinde de yandı):**

| Cihaz | Kontrol koleksiyonu | transaction_id | Matris |
|---|---|---|---|
| Mamba Elite | up=0x01, u=0x02 | 0x3F | **genişletilmiş (0x0f)** |
| BlackWidow V4 Pro | up=0x01, u=0x00, interface=3 | 0x1F | genişletilmiş (0x0f) |
| SteelSeries Arctis Nova Pro | up=0xff00, u=0x01 | — | (sadece listeleme) |

Her iki Razer cihazı da GENİŞLETİLMİŞ matris (0x0f) kullanıyor; standart (0x03) Mamba'da işe yaramadı. led_id=0x00. AMA statik renk arg DÜZENİ cihaza göre farklı (gerçek cihazla renk testiyle doğrulandı):
- **Mamba Elite:** `[0,0,1,0,0,1, R,G,B]` ds=0x09 (renk args[6,7,8]) — base RazerDevice.set_static.
- **BlackWidow V4 Pro:** `[0,0,1, R,G,B]` ds=0x06 (renk args[3,4,5]) — plugin'de set_static override. (Base'in uzun biçimi BlackWidow'da rengi kaydırıp mor veriyordu.)

App pipeline (UI→IPC→HTTP→RGBEngine→plugin→cihaz) ÇALIŞIYOR. RGBEngine static/breath (tek renk) -> set_static -> her iki cihazda DOĞRU RENK (gerçek kod yoluyla doğrulandı: BlackWidow yeşil, Mamba mavi). Kare başına aç-kapat (60fps) sorun değil.

**BlackWidow için kritik iki ek (gerçek cihazla bulundu):**
1. **Sürücü modu şart:** Synapse kapalıyken klavye onboard moda düşüp matris komutlarını yok sayıyor. Renkten önce `0x00/0x04 [0x03,0x00]` (device mode = driver) gönderilmeli. `needs_driver_mode=True` + `_ensure_driver_mode()` (efekt başına bir kez). Mamba'da gerekmiyor.
2. **Statik format B:** `[0,0,0x01,0,0, R,G,B]` ds=0x08 (renk args[5,6,7]). Base'in ds=9 (args[6,7,8]) biçimi BlackWidow'da renkleri kaydırıp mor veriyordu. Mamba ds=9 ile doğru.

**ÇOK ÖNEMLİ operasyonel kısıt:** Razer Synapse/Chroma SDK + Elevation servisleri çalışırken cihazları sürekli sürüp komutlarımızı eziyor. Bizim yazılımla kontrol için bu servisler KAPALI olmalı (OpenRazer da Synapse'siz çalışır). Çakışma kodla çözülemez.

Çok renkli (wave) custom frame hâlâ deneysel/test edilmedi. Mamba firmware sorgusu farklı komut ister. SteelSeries kontrolü yok.

- **Önemli:** Kontrol koleksiyonu cihaza göre değişir; `load_plugin` artık usage_page+usage+(opsiyonel)interface_number ile eşleştirir (`control_usage_page`/`control_usage`/`control_interface` sınıf alanları). `matrix_mode` "standard"/"extended" ile statik renk komutu seçilir.
- **Statik renk her ikisinde DOĞRULANDI** (kırmızı yandı). BlackWidow firmware sorgusu da çalıştı (1.00).

**Hâlâ doğrulanmayan / eksik:**
- **Çok renkli custom frame** (wave gibi per-LED efektler): standart mod muhtemelen çalışır; genişletilmiş (BlackWidow) arg düzeni DENEYSEL, gerçek cihazla doğrulanmadı. Tek renkli efektler (static/breath) set_static ile güvenle çalışır.
- **Mamba firmware** hiçbir koleksiyonda status=0x02 dönmedi (farklı komut/protokol) — ikincil.
- **DPI** (Mamba) gönderiliyor ama görsel/test yapılmadı.
- **SteelSeries** protokolü (EQ/RGB/sidetone) araştırılmadı.
- Razer Synapse/Chroma servisleri arka planda çalışırken çakışma olmadı (klavye yandı), ama uzun süreli kontrolde Synapse ezerse kapatmak gerekebilir.

Çalışma kuralları: HID erişimi yalnızca `backend/devices/` katmanında.
