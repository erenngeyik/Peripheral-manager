# Makro kayıt, oynatma ve planlama.
# Kayıt yalnızca uygulama penceresi odaktayken olay yakalar (focus_state).
# pynput opsiyoneldir: kurulu değilse makro özelliği devre dışı görünür.
from __future__ import annotations

import logging
import threading
import time

from input_state import focus_state

logger = logging.getLogger(__name__)

# pynput opsiyonel — kurulu değilse uygulama yine çalışır
try:
    from pynput import keyboard, mouse
    MACRO_AVAILABLE = True
except ImportError:  # pragma: no cover
    keyboard = None
    mouse = None
    MACRO_AVAILABLE = False
    logger.warning("pynput bulunamadı — makro kayıt/oynatma devre dışı")


class MacroEngine:
    # pynput ile giriş olaylarını kaydeder ve ayrı thread'de oynatır.

    def __init__(self) -> None:
        self._recording = False
        self._events: list[dict] = []
        self._last_time: float | None = None
        self._kb_listener = None
        self._mouse_listener = None
        self._lock = threading.Lock()

        # Oynatma durumu
        self._play_thread: threading.Thread | None = None
        self._play_stop = threading.Event()

    # --- Durum -----------------------------------------------------------

    def status(self) -> dict:
        # UI için: availability, kayıt ve oynatma durumu
        with self._lock:
            return {
                "available": MACRO_AVAILABLE,
                "recording": self._recording,
                "playing": self._play_thread is not None and self._play_thread.is_alive(),
                "focused": focus_state.focused,
                "event_count": len(self._events),
            }

    # --- Kayıt -----------------------------------------------------------

    def start_recording(self) -> None:
        # Klavye + fare dinleyicilerini başlat. Olaylar yalnızca odakken kaydedilir.
        if not MACRO_AVAILABLE:
            raise RuntimeError("pynput yüklü değil")
        with self._lock:
            if self._recording:
                return
            self._recording = True
            self._events = []
            self._last_time = None

        self._kb_listener = keyboard.Listener(
            on_press=lambda key: self._record("key_down", self._key_name(key)),
            on_release=lambda key: self._record("key_up", self._key_name(key)),
        )
        self._mouse_listener = mouse.Listener(
            on_click=lambda x, y, button, pressed: self._record(
                "mouse_down" if pressed else "mouse_up", str(button)
            ),
        )
        self._kb_listener.start()
        self._mouse_listener.start()

    def stop_recording(self) -> list[dict]:
        # Dinleyicileri durdur, kaydedilen olay listesini döndür.
        with self._lock:
            self._recording = False
        if self._kb_listener:
            self._kb_listener.stop()
            self._kb_listener = None
        if self._mouse_listener:
            self._mouse_listener.stop()
            self._mouse_listener = None
        with self._lock:
            return list(self._events)

    def _record(self, event_type: str, value: str) -> None:
        # Tek bir olayı kaydet — yalnızca odaktayken (sistem geneli değil).
        if not focus_state.focused:
            return
        with self._lock:
            if not self._recording:
                return
            now = time.perf_counter()
            delay_ms = 0 if self._last_time is None else int((now - self._last_time) * 1000)
            self._last_time = now
            self._events.append({"type": event_type, "value": value, "delay_ms": delay_ms})

    @staticmethod
    def _key_name(key) -> str:
        # pynput tuşunu okunabilir bir ada çevir
        try:
            return key.char if key.char is not None else str(key)
        except AttributeError:
            return str(key)

    # --- Oynatma ---------------------------------------------------------

    def play_macro(self, events: list[dict], loop: bool = False) -> None:
        # Olayları ayrı thread'de gecikmeleriyle oynat.
        if not MACRO_AVAILABLE:
            raise RuntimeError("pynput yüklü değil")
        self.stop_playback()
        self._play_stop.clear()
        self._play_thread = threading.Thread(
            target=self._play_loop, args=(events, loop), daemon=True
        )
        self._play_thread.start()

    def _play_loop(self, events: list[dict], loop: bool) -> None:
        kb = keyboard.Controller()
        ms = mouse.Controller()
        while not self._play_stop.is_set():
            for ev in events:
                if self._play_stop.is_set():
                    break
                # Olaylar arası gecikmeyi uygula
                time.sleep(ev.get("delay_ms", 0) / 1000.0)
                self._emit(ev, kb, ms)
            if not loop:
                break

    def _emit(self, ev: dict, kb, ms) -> None:
        # Tek bir olayı OS'a gönder (basit klavye/fare simülasyonu).
        etype = ev.get("type")
        value = ev.get("value", "")
        try:
            if etype in ("key_down", "key_up"):
                key = self._parse_key(value)
                if etype == "key_down":
                    kb.press(key)
                else:
                    kb.release(key)
            elif etype in ("mouse_down", "mouse_up"):
                button = self._parse_button(value)
                if etype == "mouse_down":
                    ms.press(button)
                else:
                    ms.release(button)
        except Exception as exc:  # pragma: no cover
            logger.error("Olay oynatma hatası (%s): %s", ev, exc)

    @staticmethod
    def _parse_key(value: str):
        # "a" gibi tek karakter veya "Key.enter" gibi özel tuş
        if value.startswith("Key."):
            return getattr(keyboard.Key, value.split(".", 1)[1], value)
        return value

    @staticmethod
    def _parse_button(value: str):
        # "Button.left" -> mouse.Button.left
        if value.startswith("Button."):
            return getattr(mouse.Button, value.split(".", 1)[1], mouse.Button.left)
        return mouse.Button.left

    def stop_playback(self) -> None:
        # Oynatmayı durdur
        self._play_stop.set()
        if self._play_thread and self._play_thread.is_alive():
            self._play_thread.join(timeout=1.0)
        self._play_thread = None
