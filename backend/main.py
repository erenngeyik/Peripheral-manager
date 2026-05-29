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
from models.database import init_db
from services.profile_manager import ProfileManager

# Bağlı cihazları tutan tekil registry örneği
registry = DeviceRegistry()
# Profil CRUD servisi
profiles = ProfileManager()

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
    # Kapanışta hot-plug dinleyicisini durdur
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


# --- Faz 3+ için yer tutucu endpoint'ler -----------------------------------

@app.post("/rgb/apply")
def apply_rgb() -> dict:
    # TODO Faz 3: RGBEngine ile efekti cihaza gönder
    return {"applied": False, "detail": "RGB henüz uygulanmadı (Faz 3)"}
