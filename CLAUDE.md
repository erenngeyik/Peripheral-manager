# PeriphManager — Claude Code Talimatları

## Proje Yapısı
- UI: `renderer/` klasöründe React + Vite + TypeScript + Tailwind
- Backend: `backend/` klasöründe Python FastAPI (localhost:7842)
- Electron: `electron/` klasöründe ana process

## Kodlama Kuralları
- Tüm Türkçe yorumlar `#` (Python) veya `//` (TS) ile başlar
- Python: PEP8, type hints zorunlu
- React: functional component, hooks only, TypeScript
- Dosya başına kısa Türkçe açıklama satırı ekle

## Önemli Notlar
- Python servisi her zaman `localhost:7842` üzerinde çalışır
- HID cihaz iletişimi yalnızca `backend/devices/` katmanında olur
- UI hiçbir zaman doğrudan HID'e erişmez, sadece REST API kullanır
- Yeni cihaz desteği için `backend/devices/plugins/` altına plugin ekle
- Windows'ta OneDrive klasöründeyse `npm install` öncesi sync'i durdur
- Razer cihazlarını kontrol için **Razer Synapse/Chroma SDK servisleri kapalı** olmalı (aynı anda iki kontrolcü olamaz; servisler komutları ezer)
- Razer kontrol koleksiyonu cihaza göre değişir; plugin'de `control_usage_page/usage/interface` ile seçilir. Klavyeler için renkten önce sürücü modu (`needs_driver_mode`) gerekebilir

## Geliştirme Komutları
- Backend (tek başına): `python backend/run.py`
- Renderer dev sunucusu: `npm --prefix renderer run dev`
- Tüm uygulama (dev): `npm run dev`
- Bağımlılık kurulumu:
  - Kök Electron: `npm install`
  - Renderer: `npm --prefix renderer install`
  - Python: `python -m venv backend/.venv && backend\.venv\Scripts\pip install -r backend/requirements.txt`

## Faz Durumu
- [x] Faz 1 iskeleti (cihaz listeleme akışı)
- [x] Faz 2 — Profil sistemi (CRUD, aktifleştirme, tuş haritası)
- [x] Faz 3 — RGB (efektler, RGB Studio, HSV seçici, canlı önizleme)
- [x] Faz 4 — Makro & remap (odak-kapılı kayıt, oynatma, sistem geneli remap)
- [x] Faz 5 — Gelişmiş özellikler (AppWatcher, profil içe/dışa aktarma, firmware, electron-builder)
