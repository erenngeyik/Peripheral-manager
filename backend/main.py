# FastAPI uygulaması — tüm REST endpoint tanımları burada toplanır.
# UI yalnızca bu API üzerinden konuşur; HID erişimi devices/ katmanındadır.
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from devices.device_registry import DeviceRegistry

# Bağlı cihazları tutan tekil registry örneği
registry = DeviceRegistry()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uygulama açılışında cihaz taramasını başlat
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


# --- Faz 2+ için yer tutucu endpoint'ler -----------------------------------
# Aşağıdakiler iskelet amaçlıdır; ilgili fazda doldurulacaktır.

@app.get("/profiles")
def get_profiles() -> list[dict]:
    # TODO Faz 2: ProfileManager üzerinden profilleri döndür
    return []


@app.post("/rgb/apply")
def apply_rgb() -> dict:
    # TODO Faz 3: RGBEngine ile efekti cihaza gönder
    return {"applied": False, "detail": "RGB henüz uygulanmadı (Faz 3)"}
