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
from engines.rgb_engine import RGBEngine
from models.database import init_db
from services.profile_manager import ProfileManager

# Bağlı cihazları tutan tekil registry örneği
registry = DeviceRegistry()
# Profil CRUD servisi
profiles = ProfileManager()
# RGB efekt motoru (cihaz erişimi için registry'yi kullanır)
rgb = RGBEngine(registry)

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
    yield
    # Kapanışta RGB döngülerini ve hot-plug dinleyicisini durdur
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
