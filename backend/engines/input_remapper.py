# Tuş yeniden atama — global klavye dinleyici (sistem geneli).
# NOT: Makro KAYDI odak-kapılıdır; remap ise kullanıcı tercihiyle sistem genelinde
# çalışır (oyun vb. ön planda değilken de tetiklensin diye).
# pynput opsiyoneldir: kurulu değilse remap devre dışı görünür.
from __future__ import annotations

import logging
from typing import Callable

logger = logging.getLogger(__name__)

try:
    from pynput import keyboard
    REMAP_AVAILABLE = True
except ImportError:  # pragma: no cover
    keyboard = None
    REMAP_AVAILABLE = False


def _normalize_key(key) -> str:
    # pynput tuşunu şema koduyla eşleşecek büyük harf koda çevir.
    # Karakter tuşları: "a" -> "A"; özel tuşlar: Key.esc -> "ESC", Key.space -> "SPACE"
    try:
        if key.char is not None:
            return key.char.upper()
    except AttributeError:
        pass
    name = str(key)  # ör. "Key.space"
    if name.startswith("Key."):
        return name.split(".", 1)[1].upper()
    return name.upper()


class InputRemapper:
    # Sistem geneli global dinleyici; remap tablosuna göre makro tetikler.

    def __init__(self, trigger: Callable[[int], None]) -> None:
        # trigger: makro_id alıp oynatan geri çağırım (main.py bağlar)
        self._trigger = trigger
        # normalize tuş kodu -> makro_id
        self._table: dict[str, int] = {}
        self._listener = None

    @property
    def available(self) -> bool:
        return REMAP_AVAILABLE

    def get_remap(self) -> dict[str, int]:
        # Mevcut atama tablosu
        return dict(self._table)

    def set_remap(self, table: dict[str, int]) -> None:
        # Tabloyu güncelle; dinleyiciyi gerektiğinde başlat/durdur.
        # Anahtarları normalize et (UI şema kodu büyük harf bekliyoruz)
        self._table = {str(k).upper(): int(v) for k, v in table.items()}
        if not REMAP_AVAILABLE:
            return
        if self._table and self._listener is None:
            self.start()
        elif not self._table and self._listener is not None:
            self.stop()

    def start(self) -> None:
        # Global klavye dinleyicisini başlat (odaktan bağımsız).
        if not REMAP_AVAILABLE or self._listener is not None:
            return
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.start()
        logger.info("InputRemapper başlatıldı (sistem geneli)")

    def stop(self) -> None:
        # Dinleyiciyi durdur.
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def _on_press(self, key) -> None:
        # Basılan tuş tabloda varsa ilgili makroyu tetikle.
        code = _normalize_key(key)
        macro_id = self._table.get(code)
        if macro_id is not None:
            try:
                self._trigger(macro_id)
            except Exception as exc:  # pragma: no cover
                logger.error("Remap tetikleme hatası (%s -> %s): %s", code, macro_id, exc)
