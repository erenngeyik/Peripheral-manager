# Peripheral Manager — Mimari Dökümanı
> Razer Synapse benzeri, kişisel kullanım için çok cihazlı periferik yönetim uygulaması.

---

## Proje Özeti

**Uygulama Adı:** PeriphManager (veya istediğin ismi ver)  
**Platform:** Windows (ileride cross-platform olabilir)  
**Amaç:** USB/HID bağlı fareyi, klavyeyi ve kulaklığı tek bir arayüzden yönetmek — RGB efekt, makro, profil ve performans ayarları dahil.

---

## Teknoloji Stack'i

| Katman | Teknoloji | Neden |
|---|---|---|
| Desktop shell | **Electron** | Sen React biliyorsun, Electron ile doğal entegrasyon |
| UI | **React + Vite** | Hızlı dev loop, Tailwind CSS ile stil |
| Backend service | **Python (FastAPI)** | HID kütüphaneleri Python'da daha olgun |
| IPC | **HTTP (localhost)** | Electron ↔ Python arası basit REST API |
| Cihaz iletişimi | **hidapi + pywinusb** | Windows HID protokolü |
| Veritabanı | **SQLite (via SQLAlchemy)** | Profil ve makro saklama |
| Konfigürasyon | **JSON dosyaları** | Kullanıcı ayarları, cihaz şemaları |
| Sistem tray | **Electron Tray API** | Hızlı profil değiştirme |

---

## Klasör Yapısı

```
peripheral-manager/
├── electron/                  # Electron ana process
│   ├── main.js                # Pencere oluşturma, tray, Python process yönetimi
│   ├── preload.js             # Güvenli IPC köprüsü
│   └── ipc-handlers.js        # Renderer → Python yönlendirme
│
├── renderer/                  # React UI (Vite ile build edilir)
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx          # Ana sayfa, bağlı cihazlar
│   │   │   ├── ProfileEditor.jsx      # Profil oluşturma/düzenleme
│   │   │   ├── RGBStudio.jsx          # RGB efekt ve renk seçici
│   │   │   ├── MacroEditor.jsx        # Makro kayıt ve düzenleme
│   │   │   └── Settings.jsx           # Genel uygulama ayarları
│   │   ├── components/
│   │   │   ├── DeviceCard.jsx         # Cihaz kartı (resim + durum)
│   │   │   ├── KeyboardMap.jsx        # Tuş haritası SVG bileşeni
│   │   │   ├── ColorPicker.jsx        # HSV renk seçici
│   │   │   ├── EffectTimeline.jsx     # RGB animasyon zaman çizelgesi
│   │   │   └── SystemTray.jsx         # Tray menüsü içeriği
│   │   ├── store/
│   │   │   ├── deviceStore.js         # Bağlı cihazlar state'i
│   │   │   ├── profileStore.js        # Aktif profil state'i
│   │   │   └── settingsStore.js       # UI ayarları
│   │   └── api/
│   │       └── client.js              # Python backend'e HTTP istekleri
│   └── package.json
│
├── backend/                   # Python FastAPI servisi
│   ├── main.py                # FastAPI app, endpoint tanımları
│   ├── run.py                 # Servis başlatıcı (Electron tarafından spawn edilir)
│   │
│   ├── services/
│   │   ├── profile_manager.py         # Profil CRUD, aktif profil takibi
│   │   ├── macro_engine.py            # Makro kayıt, oynatma, planlama
│   │   ├── app_watcher.py             # Çalışan uygulamaları izle, profil değiştir
│   │   └── hotkey_listener.py         # Global kısayol tuşları
│   │
│   ├── engines/
│   │   ├── rgb_engine.py              # Renk efektleri, animasyon döngüsü
│   │   ├── input_remapper.py          # Tuş/düğme yeniden atama (pynput)
│   │   ├── performance_engine.py      # DPI, polling rate, EQ ayarları
│   │   └── script_runner.py           # Kullanıcı Python betiklerini çalıştır
│   │
│   ├── devices/
│   │   ├── device_registry.py         # Bağlı cihaz listesi, hot-plug algılama
│   │   ├── hid_driver.py              # hidapi sarmalayıcı, ham HID iletişimi
│   │   ├── usb_abstraction.py         # Cihaza özgü plugin yükleyici
│   │   └── plugins/                   # Her cihaz modeli için ayrı plugin
│   │       ├── base_device.py         # Temel sınıf (abstract)
│   │       ├── generic_mouse.py       # Genel fare desteği
│   │       ├── generic_keyboard.py    # Genel klavye desteği
│   │       └── generic_headset.py     # Genel kulaklık desteği
│   │
│   ├── models/
│   │   ├── database.py                # SQLAlchemy setup, Base, engine
│   │   ├── profile.py                 # Profile ORM modeli
│   │   ├── macro.py                   # Macro ORM modeli
│   │   └── device_config.py           # DeviceConfig ORM modeli
│   │
│   └── requirements.txt
│
├── data/
│   ├── profiles/                      # JSON profil dosyaları
│   ├── device_schemas/                # Cihaz düğme/LED haritaları (JSON)
│   └── peripheral_manager.db          # SQLite veritabanı
│
├── package.json               # Kök Electron bağımlılıkları
└── CLAUDE.md                  # Claude Code talimatları
```

---

## Katman Detayları

### 1. UI Katmanı (React + Electron)

**Dashboard (`/`):**
- Bağlı tüm cihazları kart listesinde göster
- Her kartta: cihaz adı, model görseli, aktif profil adı, bağlantı durumu
- "Yeni profil oluştur" butonu

**Profile Editor (`/profiles/:id`):**
- Sol panel: klavye haritası SVG, her tuşa tıklanabilir
- Sağ panel: seçili tuşun atama seçenekleri (tuş, makro, medya, betik)
- Profil kaydet/kopyala/sil/dışa-aktar butonları

**RGB Studio (`/rgb`):**
- Efekt listesi: statik, nefes, dalga, renk döngüsü, reaktif
- Efekt başına renk ve hız parametreleri
- Canlı önizleme (cihaza gerçek zamanlı gönderim)

**Macro Editor (`/macros`):**
- "Kayıt Başlat" → klavye/fare girişlerini yakala
- Olay zaman çizelgesi (gecikme düzenlenebilir)
- Döngü ve tekrar ayarları

**System Tray:**
- Profil listesi (tıklanabilir geçiş)
- "Uygulamayı göster / gizle"
- "Çıkış"

---

### 2. IPC Köprüsü (Electron ↔ Python)

Electron'un `main.js` dosyası uygulama açılışında Python `run.py`'yi `child_process.spawn()` ile başlatır. Renderer process, `preload.js` üzerinden sadece `window.api.request(endpoint, body)` fonksiyonuna erişir. Bu fonksiyon `http://localhost:7842` adresindeki Python FastAPI servisine istek atar.

**Örnek endpoint'ler:**

```
GET  /devices              → Bağlı cihaz listesi
GET  /profiles             → Tüm profiller
POST /profiles             → Yeni profil oluştur
PUT  /profiles/:id/activate → Profili aktif et
POST /macros               → Makro kaydet
POST /rgb/apply            → RGB efekti cihaza gönder
GET  /status               → Servis sağlık kontrolü
```

---

### 3. Service Katmanı (Python)

**`ProfileManager`:**
- `create_profile(name, device_id)` → yeni boş profil
- `activate_profile(profile_id)` → aktif profili değiştir, cihaza uygula
- `export_profile(profile_id)` → JSON dosyası olarak dışa aktar
- `import_profile(json_path)` → JSON'dan içe aktar

**`MacroEngine`:**
- `start_recording()` → `pynput` ile giriş olaylarını kaydet
- `stop_recording()` → kaydı bitir, olayları döndür
- `play_macro(macro_id, loop=False)` → ayrı thread'de oynat

**`AppWatcher`:**
- Windows `psutil` ile ön plandaki uygulamayı izle
- Kural tablosuyla eşleştir: `{"chrome.exe": "Gaming Profile"}`
- Eşleşme bulunursa `ProfileManager.activate_profile()` çağır

---

### 4. Engine Katmanı (Python)

**`RGBEngine`:**
- Efekt listesi: `StaticEffect`, `BreathEffect`, `WaveEffect`, `ReactiveEffect`
- Her efekt `render(frame_n) → [(r,g,b), ...]` döndürür (LED başına renk)
- `AnimationLoop` thread'i ~60fps'de efekti hesaplar, `HIDDriver`'a gönderir

**`InputRemapper`:**
- `pynput` ile global klavye/fare dinleyici
- Remap tablosunu kontrol eder: `{"F13": "macro_id_42"}`
- Eşleşme → `MacroEngine.play_macro()` veya OS tuşu simüle et

**`PerformanceEngine`:**
- DPI ayarı: cihaza özgü HID komutu dizisi
- Polling rate: destekleyen cihazlar için frekans ayarı
- Kulaklık EQ: frekans bandı değerleri → HID komutuna çevir

---

### 5. Device Katmanı (Python)

**`DeviceRegistry`:**
- `hidapi.enumerate()` ile mevcut HID cihazlarını listele
- USB plug/unplug olaylarını `threading` ile dinle
- Her cihaz için uygun plugin'i `usb_abstraction.py`'den yükle

**`BaseDevice` (soyut sınıf):**
```python
class BaseDevice:
    def get_info(self) -> dict      # model, bağlı LED sayısı, düğmeler
    def set_rgb(self, colors: list) # LED başına renk gönder
    def set_dpi(self, dpi: int)     # DPI ayarla (fare için)
    def send_command(self, cmd: bytes) # Ham HID komutu
```

**Plugin sistemi:** Her yeni cihaz modeli için `devices/plugins/` altına yeni bir dosya eklenir. `DeviceRegistry` VID/PID ile doğru plugin'i otomatik seçer.

---

### 6. Storage Katmanı

**SQLite tabloları:**
- `profiles` — id, name, device_id, created_at, is_active
- `key_assignments` — profile_id, key_code, action_type, action_value
- `macros` — id, name, profile_id, loop, events (JSON blob)
- `app_rules` — exe_name, profile_id

**JSON profil dosyaları** (`data/profiles/`): Her profil dışa aktarıldığında insan-okunabilir JSON olarak kaydedilir. İçe aktarma ve paylaşım için kullanılır.

**Cihaz şemaları** (`data/device_schemas/`): Her cihaz modeli için düğme/LED koordinat haritası. UI'daki `KeyboardMap.jsx` bu dosyayı okur ve SVG üzerinde konumlandırma yapar.

---

## Geliştirme Aşamaları

### Faz 1 — Temel altyapı
- [ ] Electron + React + Vite iskeletini oluştur
- [ ] Python FastAPI servisi, `run.py` başlatıcı
- [ ] Electron'un Python'u spawn etmesi, IPC bağlantısı
- [ ] `DeviceRegistry` ve `HIDDriver` ile cihaz listeleme
- [ ] Dashboard'da bağlı cihazları göster

### Faz 2 — Profil sistemi
- [ ] SQLite modelleri ve migration
- [ ] `ProfileManager` CRUD servisi
- [ ] Profile Editor UI (tuş haritası dahil)
- [ ] Profil aktifleştirme akışı (UI → Python → cihaz)

### Faz 3 — RGB
- [ ] `RGBEngine` ve temel efektler (statik, nefes)
- [ ] RGB Studio UI, canlı önizleme
- [ ] Dalga ve reaktif efektler

### Faz 4 — Makro & remap
- [ ] `MacroEngine` kayıt/oynatma
- [ ] Makro Editor UI
- [ ] `InputRemapper` tuş atama

### Faz 5 — Gelişmiş özellikler
- [ ] `AppWatcher` otomatik profil değiştirme
- [ ] Profil içe/dışa aktarma
- [ ] Firmware bilgisi
- [ ] Electron installer (electron-builder)

---

## Claude Code Talimatları (CLAUDE.md İçin)

```markdown
# PeriphManager — Claude Code Talimatları

## Proje Yapısı
- UI: `renderer/` klasöründe React + Vite
- Backend: `backend/` klasöründe Python FastAPI
- Electron: `electron/` klasöründe ana process

## Kodlama Kuralları
- Tüm Türkçe yorumlar # ile başlar
- Python: PEP8, type hints zorunlu
- React: functional component, hooks only, prop-types veya TypeScript
- Dosya başına kısa Türkçe açıklama satırı ekle

## Önemli Notlar
- Python servisi her zaman localhost:7842 üzerinde çalışır
- HID cihaz iletişimi yalnızca `backend/devices/` katmanında olur
- UI hiçbir zaman doğrudan HID'e erişmez, sadece REST API kullanır
- Yeni cihaz desteği için `backend/devices/plugins/` altına plugin ekle
- Windows'ta OneDrive klasöründeyse npm install öncesi sync'i durdur
```

---

## Başlangıç Kurulum Komutu (Claude Code'a Ver)

```
backend/requirements.txt dosyasını oluştur:
hidapi, fastapi, uvicorn, pynput, psutil, sqlalchemy, pywin32

Sonra electron/ ve renderer/ için package.json'ları oluştur,
ardından tam klasör yapısını ARCHITECTURE.md'ye göre iskelet dosyalarla kur.
Faz 1'den başla: cihaz listeleme akışı çalışana kadar ilerle.
```
