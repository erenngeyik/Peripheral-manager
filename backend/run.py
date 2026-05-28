# Servis başlatıcı — Electron tarafından child_process.spawn ile çağrılır.
# FastAPI uygulamasını uvicorn ile localhost:7842 üzerinde ayağa kaldırır.
import sys
import os

import uvicorn

# Backend kök dizinini import yoluna ekle (Electron farklı cwd ile spawn edebilir)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Sabit port — mimari gereği her zaman 7842
HOST = "127.0.0.1"
PORT = 7842


def main() -> None:
    # reload kapalı: production/spawn senaryosunda gereksiz
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
