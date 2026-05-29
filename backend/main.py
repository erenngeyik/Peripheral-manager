# FastAPI uygulaması — tüm REST endpoint tanımları burada toplanır.
# UI yalnızca bu API üzerinden konuşur; HID erişimi devices/ katmanındadır.
import json
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from devices.device_registry import DeviceRegistry
from engines.input_remapper import InputRemapper
from engines.rgb_engine import RGBEngine
from input_state import focus_state
from models.database import SessionLocal, init_db
from models.device_config import AppRule
from models.macro import Macro
from services.app_watcher import AppWatcher
from services.macro_engine import MacroEngine
from services.profile_manager import ProfileManager

# Bağlı cihazları tutan tekil registry örneği
registry = DeviceRegistry()
# Profil CRUD servisi
profiles = ProfileManager()
# RGB efekt motoru (cihaz erişimi için registry'yi kullanır)
rgb = RGBEngine(registry)
# Makro kayıt/oynatma motoru
macros = MacroEngine()


def _play_macro_by_id(macro_id: int) -> None:
    # Remap tetiklemesi: makroyu DB'den yükleyip oynat
    with SessionLocal() as db:
        macro = db.get(Macro, macro_id)
        if macro is None:
            return
        events = json.loads(macro.events or "[]")
        loop = macro.loop
    macros.play_macro(events, loop=loop)


# Tuş yeniden atama (sistem geneli); tetiklenince makro oynatır
remapper = InputRemapper(_play_macro_by_id)


def _get_app_rules() -> dict[str, int]:
    # app_rules tablosunu {exe_name: profile_id} sözlüğüne çevir (AppWatcher için)
    with SessionLocal() as db:
        return {r.exe_name: r.profile_id for r in db.query(AppRule).all()}


def _activate_profile(profile_id: int) -> None:
    # AppWatcher eşleşmesinde profili aktifleştir
    profiles.activate_profile(profile_id)


# Ön plan uygulamasını izleyip otomatik profil değiştiren servis
app_watcher = AppWatcher(_get_app_rules, _activate_profile)

# Cihaz şema dosyalarının bulunduğu dizin (proje kökü/data/device_schemas)
_SCHEMA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "device_schemas"
)
# Şema id'si yalnızca harf/rakam/alt çizgi içerebilir (path traversal'ı engeller)
_SCHEMA_ID_RE = re.compile(r"^[A-Za-z0-9_]+$")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Açılışta veritabanı tablolarını oluştur (yoksa)
    init_db()
    # Cihaz taramasını başlat
    registry.start()
    # Ön plan uygulaması izleyicisini başlat (otomatik profil)
    app_watcher.start()
    yield
    # Kapanışta izleyici/remap/makro/RGB döngülerini ve hot-plug dinleyicisini durdur
    app_watcher.stop()
    remapper.stop()
    macros.stop_playback()
    if macros.status()["recording"]:
        macros.stop_recording()
    rgb.stop_all()
    registry.stop()


app = FastAPI(title="PeriphManager Backend", version="0.1.0", lifespan=lifespan)

# Renderer dev sunucusu (Vite) ve Electron'dan gelen istekler için CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # yalnızca localhost'ta dinlendiği için güvenli
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Yanıt modelleri -------------------------------------------------------

class StatusResponse(BaseModel):
    # Servis sağlık kontrolü yanıtı
    status: str
    version: str
    device_count: int


class ProfileCreate(BaseModel):
    # Yeni profil oluşturma isteği gövdesi
    name: str
    device_id: str


class ProfileOut(BaseModel):
    # Profil yanıt modeli
    id: int
    name: str
    device_id: str
    is_active: bool
    created_at: str | None = None


class RGBApply(BaseModel):
    # RGB efekti uygulama isteği gövdesi
    device_id: str
    effect: str
    params: dict = {}


class FocusUpdate(BaseModel):
    # Electron pencere odak bildirimi
    focused: bool


class MacroEvent(BaseModel):
    # Tek bir makro olayı
    type: str
    value: str
    delay_ms: int = 0


class MacroCreate(BaseModel):
    # Makro kaydetme isteği gövdesi
    name: str
    profile_id: int | None = None
    loop: bool = False
    events: list[MacroEvent] = []


class MacroOut(BaseModel):
    # Makro yanıt modeli
    id: int
    name: str
    profile_id: int | None = None
    loop: bool
    events: list[MacroEvent]


class RemapUpdate(BaseModel):
    # Tuş -> makro_id atama tablosu (sistem geneli remap)
    table: dict[str, int]


class AppRuleCreate(BaseModel):
    # "exe çalışınca şu profili aktif et" kuralı
    exe_name: str
    profile_id: int


class AppRuleOut(BaseModel):
    # App kuralı yanıt modeli
    id: int
    exe_name: str
    profile_id: int


# --- Endpoint'ler ----------------------------------------------------------

@app.get("/status", response_model=StatusResponse)
def get_status() -> StatusResponse:
    # Electron, Python servisinin hazır olduğunu bu endpoint ile doğrular
    return StatusResponse(
        status="ok",
        version="0.1.0",
        device_count=len(registry.list_devices()),
    )


@app.get("/devices")
def get_devices() -> list[dict]:
    # Bağlı tüm HID cihazlarının özet bilgisini döndür
    return registry.list_devices()


@app.get("/devices/{device_id}/firmware")
def get_device_firmware(device_id: str) -> dict:
    # Cihazın firmware/donanım bilgisini döndür
    device = registry.get_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Cihaz bulunamadı")
    return device.get_firmware_info()


# --- Profil endpoint'leri (Faz 2) ------------------------------------------

@app.get("/profiles", response_model=list[ProfileOut])
def get_profiles(device_id: str | None = None) -> list[dict]:
    # Tüm profilleri, ya da ?device_id=... ile bir cihaza ait olanları döndür
    return profiles.list_profiles(device_id)


@app.get("/profiles/{profile_id}", response_model=ProfileOut)
def get_profile(profile_id: int) -> dict:
    # Tekil profil
    profile = profiles.get_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profil bulunamadı")
    return profile


@app.post("/profiles", response_model=ProfileOut, status_code=201)
def create_profile(payload: ProfileCreate) -> dict:
    # Yeni boş profil oluştur
    return profiles.create_profile(payload.name, payload.device_id)


@app.delete("/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: int) -> None:
    # Profili sil
    if not profiles.delete_profile(profile_id):
        raise HTTPException(status_code=404, detail="Profil bulunamadı")


@app.put("/profiles/{profile_id}/activate", response_model=ProfileOut)
def activate_profile(profile_id: int) -> dict:
    # Profili aktif et (aynı cihazın diğerleri pasifleşir)
    profile = profiles.activate_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profil bulunamadı")
    return profile


@app.get("/profiles/{profile_id}/export")
def export_profile(profile_id: int) -> dict:
    # Profili JSON sözlüğü olarak döndür (UI dosyaya indirir) + data/profiles'a yazar
    data = profiles.export_profile(profile_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Profil bulunamadı")
    return data


@app.post("/profiles/import", response_model=ProfileOut, status_code=201)
def import_profile(data: dict) -> dict:
    # JSON gövdesinden yeni profil içe aktar
    return profiles.import_profile(data)


# --- Cihaz şemaları (Faz 2) ------------------------------------------------

@app.get("/device-schemas/{schema_id}")
def get_device_schema(schema_id: str) -> dict:
    # data/device_schemas/{schema_id}.json içeriğini döndür (UI tuş haritası okur)
    if not _SCHEMA_ID_RE.match(schema_id):
        raise HTTPException(status_code=400, detail="Geçersiz şema kimliği")
    path = os.path.join(_SCHEMA_DIR, f"{schema_id}.json")
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Şema bulunamadı")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --- RGB endpoint'leri (Faz 3) ---------------------------------------------

@app.get("/rgb/effects")
def list_rgb_effects() -> list[dict]:
    # Kullanılabilir efektler + parametre şemaları
    return rgb.list_effects()


@app.post("/rgb/apply")
def apply_rgb(payload: RGBApply) -> dict:
    # Efekti cihaza uygula (animasyon döngüsünü başlat)
    try:
        rgb.apply_effect(payload.device_id, payload.effect, payload.params)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"applied": True}


@app.post("/rgb/stop")
def stop_rgb(device_id: str) -> dict:
    # Cihazın efekt döngüsünü durdur
    rgb.stop(device_id)
    return {"stopped": True}


# --- Girdi odağı + makro endpoint'leri (Faz 4) -----------------------------

@app.post("/input/focus")
def set_focus(payload: FocusUpdate) -> dict:
    # Electron pencere odağını bildirir; pynput dinleyici buna göre olay işler
    focus_state.set_focused(payload.focused)
    return {"focused": payload.focused}


@app.get("/macros/status")
def macro_status() -> dict:
    # Makro availability + kayıt/oynatma durumu
    return macros.status()


@app.post("/macros/record/start")
def macro_record_start() -> dict:
    # Kayıt başlat (yalnızca odaktaki olaylar kaydedilir)
    try:
        macros.start_recording()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"recording": True}


@app.post("/macros/record/stop")
def macro_record_stop() -> dict:
    # Kayıt durdur, yakalanan olayları döndür
    events = macros.stop_recording()
    return {"recording": False, "events": events}


@app.get("/macros", response_model=list[MacroOut])
def list_macros() -> list[dict]:
    # Kayıtlı makroları döndür
    with SessionLocal() as db:
        rows = db.query(Macro).order_by(Macro.id).all()
        return [_macro_to_dict(m) for m in rows]


@app.post("/macros", response_model=MacroOut, status_code=201)
def create_macro(payload: MacroCreate) -> dict:
    # Yeni makro kaydet (olaylar JSON blob olarak saklanır)
    with SessionLocal() as db:
        macro = Macro(
            name=payload.name,
            profile_id=payload.profile_id,
            loop=payload.loop,
            events=json.dumps([e.model_dump() for e in payload.events]),
        )
        db.add(macro)
        db.commit()
        db.refresh(macro)
        return _macro_to_dict(macro)


@app.delete("/macros/{macro_id}", status_code=204)
def delete_macro(macro_id: int) -> None:
    # Makroyu sil
    with SessionLocal() as db:
        macro = db.get(Macro, macro_id)
        if macro is None:
            raise HTTPException(status_code=404, detail="Makro bulunamadı")
        db.delete(macro)
        db.commit()


@app.post("/macros/{macro_id}/play")
def play_macro(macro_id: int) -> dict:
    # Kayıtlı makroyu oynat
    with SessionLocal() as db:
        macro = db.get(Macro, macro_id)
        if macro is None:
            raise HTTPException(status_code=404, detail="Makro bulunamadı")
        events = json.loads(macro.events or "[]")
        loop = macro.loop
    try:
        macros.play_macro(events, loop=loop)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"playing": True}


@app.post("/macros/stop")
def stop_macro() -> dict:
    # Oynatmayı durdur
    macros.stop_playback()
    return {"playing": False}


# --- Tuş yeniden atama (remap) endpoint'leri (Faz 4) -----------------------

@app.get("/remap")
def get_remap() -> dict:
    # Mevcut atama tablosu + availability
    return {"available": remapper.available, "table": remapper.get_remap()}


@app.put("/remap")
def set_remap(payload: RemapUpdate) -> dict:
    # Atama tablosunu güncelle (gerekirse global dinleyiciyi başlatır/durdurur)
    remapper.set_remap(payload.table)
    return {"available": remapper.available, "table": remapper.get_remap()}


# --- AppWatcher + uygulama kuralları (Faz 5) -------------------------------

@app.get("/app-watcher/status")
def app_watcher_status() -> dict:
    # Availability, çalışma durumu, mevcut ön plan exe
    return app_watcher.status()


@app.get("/app-rules", response_model=list[AppRuleOut])
def list_app_rules() -> list[dict]:
    # Tüm "exe -> profil" kurallarını döndür
    with SessionLocal() as db:
        return [
            {"id": r.id, "exe_name": r.exe_name, "profile_id": r.profile_id}
            for r in db.query(AppRule).order_by(AppRule.exe_name).all()
        ]


@app.post("/app-rules", response_model=AppRuleOut, status_code=201)
def create_app_rule(payload: AppRuleCreate) -> dict:
    # Yeni kural ekle (aynı exe varsa profili güncelle)
    with SessionLocal() as db:
        rule = db.query(AppRule).filter(AppRule.exe_name == payload.exe_name).first()
        if rule is None:
            rule = AppRule(exe_name=payload.exe_name, profile_id=payload.profile_id)
            db.add(rule)
        else:
            rule.profile_id = payload.profile_id
        db.commit()
        db.refresh(rule)
        return {"id": rule.id, "exe_name": rule.exe_name, "profile_id": rule.profile_id}


@app.delete("/app-rules/{rule_id}", status_code=204)
def delete_app_rule(rule_id: int) -> None:
    # Kuralı sil
    with SessionLocal() as db:
        rule = db.get(AppRule, rule_id)
        if rule is None:
            raise HTTPException(status_code=404, detail="Kural bulunamadı")
        db.delete(rule)
        db.commit()


def _macro_to_dict(macro: Macro) -> dict:
    # Macro ORM -> yanıt sözlüğü (events JSON'dan çözülür)
    return {
        "id": macro.id,
        "name": macro.name,
        "profile_id": macro.profile_id,
        "loop": macro.loop,
        "events": json.loads(macro.events or "[]"),
    }
