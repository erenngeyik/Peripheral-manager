# RGB efektleri ve animasyon döngüsü.
# Her efekt render(frame_n) ile LED başına renk döndürür; AnimationLoop ~60fps
# bunu hesaplayıp cihazın set_rgb'sine gönderir.
from __future__ import annotations

import logging
import math
import threading
import time
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

# Animasyon kare hızı
FPS = 60
FRAME_TIME = 1.0 / FPS

# Bir efektin döndürdüğü renk tipi
Color = tuple[int, int, int]


def _clamp(value: float) -> int:
    # 0-255 aralığına kırp ve tam sayıya çevir
    return max(0, min(255, int(round(value))))


class Effect(ABC):
    # Tüm RGB efektlerinin temel sınıfı. render frame başına renk listesi döndürür.

    def __init__(self, led_count: int) -> None:
        self.led_count = led_count

    @abstractmethod
    def render(self, frame_n: int) -> list[Color]:
        # frame_n: animasyon kare numarası -> LED başına (r, g, b)
        ...


class StaticEffect(Effect):
    # Sabit renk efekti
    def __init__(self, led_count: int, color: Color = (255, 255, 255)) -> None:
        super().__init__(led_count)
        self.color = color

    def render(self, frame_n: int) -> list[Color]:
        return [self.color] * self.led_count


class BreathEffect(Effect):
    # Nefes efekti — renk parlaklığı sinüs ile yükselip alçalır.
    def __init__(self, led_count: int, color: Color = (0, 200, 255), speed: float = 1.0) -> None:
        super().__init__(led_count)
        self.color = color
        self.speed = speed  # nefes hızı çarpanı

    def render(self, frame_n: int) -> list[Color]:
        # 0..1 arası parlaklık (sinüs); speed periyodu ayarlar
        t = frame_n / FPS
        brightness = (math.sin(2 * math.pi * 0.4 * self.speed * t) + 1) / 2
        r, g, b = self.color
        c = (_clamp(r * brightness), _clamp(g * brightness), _clamp(b * brightness))
        return [c] * self.led_count


class WaveEffect(Effect):
    # Dalga efekti — LED'ler boyunca kayan gökkuşağı/renk tonu dalgası.
    def __init__(self, led_count: int, speed: float = 1.0, saturation: float = 1.0) -> None:
        super().__init__(led_count)
        self.speed = speed
        self.saturation = saturation

    def render(self, frame_n: int) -> list[Color]:
        colors: list[Color] = []
        t = frame_n / FPS
        for i in range(self.led_count):
            # Her LED için ton (hue) kaydır; zamanla ilerlet
            hue = (i / max(1, self.led_count) + 0.15 * self.speed * t) % 1.0
            colors.append(_hsv_to_rgb(hue, self.saturation, 1.0))
        return colors


class ReactiveEffect(Effect):
    # Reaktif efekt iskeleti — tetiklenen LED parlar, zamanla söner.
    # Gerçek girdi tetikleme (tuş/fare) Faz 4'te InputRemapper ile bağlanacak.
    def __init__(self, led_count: int, color: Color = (255, 255, 255), fade: float = 1.5) -> None:
        super().__init__(led_count)
        self.color = color
        self.fade = fade  # sönme hızı
        # LED index -> tetiklendiği frame
        self._triggers: dict[int, int] = {}

    def trigger(self, led_index: int, frame_n: int) -> None:
        # Bir LED'i o karede tetikle (Faz 4 girdi olayından çağrılacak)
        self._triggers[led_index] = frame_n

    def render(self, frame_n: int) -> list[Color]:
        colors: list[Color] = [(0, 0, 0)] * self.led_count
        for i, start in list(self._triggers.items()):
            elapsed = (frame_n - start) / FPS
            level = max(0.0, 1.0 - elapsed * self.fade)
            if level <= 0:
                self._triggers.pop(i, None)
                continue
            if 0 <= i < self.led_count:
                r, g, b = self.color
                colors[i] = (_clamp(r * level), _clamp(g * level), _clamp(b * level))
        return colors


def _hsv_to_rgb(h: float, s: float, v: float) -> Color:
    # HSV (0..1) -> RGB (0..255). Dalga efekti için.
    i = int(h * 6)
    f = h * 6 - i
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    i %= 6
    r, g, b = [
        (v, t, p),
        (q, v, p),
        (p, v, t),
        (p, q, v),
        (t, p, v),
        (v, p, q),
    ][i]
    return (_clamp(r * 255), _clamp(g * 255), _clamp(b * 255))


# Efekt adı -> sınıf eşlemesi (UI'a sunulan liste)
EFFECTS: dict[str, type[Effect]] = {
    "static": StaticEffect,
    "breath": BreathEffect,
    "wave": WaveEffect,
    "reactive": ReactiveEffect,
}

# UI'da gösterilecek parametre şeması (efekt başına)
EFFECT_PARAMS: dict[str, list[dict]] = {
    "static": [{"name": "color", "type": "color", "default": [255, 255, 255]}],
    "breath": [
        {"name": "color", "type": "color", "default": [0, 200, 255]},
        {"name": "speed", "type": "range", "min": 0.2, "max": 3.0, "default": 1.0},
    ],
    "wave": [
        {"name": "speed", "type": "range", "min": 0.2, "max": 3.0, "default": 1.0},
        {"name": "saturation", "type": "range", "min": 0.0, "max": 1.0, "default": 1.0},
    ],
    "reactive": [
        {"name": "color", "type": "color", "default": [255, 255, 255]},
        {"name": "fade", "type": "range", "min": 0.5, "max": 4.0, "default": 1.5},
    ],
}


class AnimationLoop(threading.Thread):
    # Tek bir cihaz için efekti ~60fps hesaplayıp cihaza gönderen thread.

    def __init__(self, device, effect: Effect) -> None:
        super().__init__(daemon=True)
        self.device = device
        self.effect = effect
        self._stop = threading.Event()
        # set_rgb desteklenmiyorsa sürekli loglamamak için tek seferlik bayrak
        self._warned_unsupported = False

    def run(self) -> None:
        frame_n = 0
        while not self._stop.is_set():
            start = time.perf_counter()
            colors = self.effect.render(frame_n)
            try:
                self.device.set_rgb(colors)
            except NotImplementedError:
                if not self._warned_unsupported:
                    logger.info("Cihaz RGB desteklemiyor — efekt yalnızca önizlemede")
                    self._warned_unsupported = True
            except Exception as exc:  # pragma: no cover
                logger.error("set_rgb hatası: %s", exc)
            frame_n += 1
            # Kare süresini koru
            elapsed = time.perf_counter() - start
            time.sleep(max(0.0, FRAME_TIME - elapsed))

    def stop(self) -> None:
        self._stop.set()


class RGBEngine:
    # Cihaz başına aktif animasyon döngüsünü yönetir.

    def __init__(self, registry) -> None:
        # registry: DeviceRegistry — cihaz örneğine erişmek için
        self.registry = registry
        self._loops: dict[str, AnimationLoop] = {}
        self._lock = threading.Lock()

    @staticmethod
    def list_effects() -> list[dict]:
        # UI için efekt adları + parametre şeması
        return [{"name": name, "params": EFFECT_PARAMS.get(name, [])} for name in EFFECTS]

    def apply_effect(self, device_id: str, effect_name: str, params: dict) -> None:
        # Cihaza efekt uygula. Önceki döngüyü durdurup yenisini başlatır.
        device = self.registry.get_device(device_id)
        if device is None:
            raise ValueError("Cihaz bulunamadı")
        effect_cls = EFFECTS.get(effect_name)
        if effect_cls is None:
            raise ValueError("Bilinmeyen efekt")

        # Klavye gibi bazı Razer cihazlar RGB komutlarını ancak driver mode'da kabul eder.
        # Her yeni efekt uygulamasında modu yeniden dene; önceki deneme başarısız olmuş
        # ya da cihaz tekrar onboard moda dönmüş olabilir.
        if getattr(device, "needs_driver_mode", False):
            setattr(device, "_driver_mode_set", False)

        # LED sayısı cihaz bilgisinden; en az 1
        led_count = max(1, int(device.get_info().get("led_count", 0)) or 1)

        # Renk parametresini tuple'a çevir (varsa)
        kwargs = dict(params)
        if "color" in kwargs and isinstance(kwargs["color"], (list, tuple)):
            kwargs["color"] = tuple(int(c) for c in kwargs["color"])

        effect = effect_cls(led_count=led_count, **kwargs)

        self.stop(device_id)
        loop = AnimationLoop(device, effect)
        with self._lock:
            self._loops[device_id] = loop
        loop.start()

    def stop(self, device_id: str) -> None:
        # Cihazın efekt döngüsünü durdur.
        with self._lock:
            loop = self._loops.pop(device_id, None)
        if loop is not None:
            loop.stop()

    def stop_all(self) -> None:
        # Tüm döngüleri durdur (kapanışta).
        with self._lock:
            loops = list(self._loops.values())
            self._loops.clear()
        for loop in loops:
            loop.stop()
