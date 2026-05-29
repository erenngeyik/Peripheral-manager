// Efekt matematiğinin client-side replikası — yalnızca canlı önizleme için.
// Cihaza gerçek gönderim backend/engines/rgb_engine.py'de kalır; burası kozmetiktir.
// Math, Python tarafıyla aynı tutulmalıdır (FPS, formüller).

export type RGB = [number, number, number];

const FPS = 60;

function clamp(v: number): number {
  return Math.max(0, Math.min(255, Math.round(v)));
}

// HSV (hue 0..1) -> RGB — Python _hsv_to_rgb ile aynı.
function hsv01ToRgb(h: number, s: number, v: number): RGB {
  const i = Math.floor(h * 6);
  const f = h * 6 - i;
  const p = v * (1 - s);
  const q = v * (1 - f * s);
  const t = v * (1 - (1 - f) * s);
  const seq: [number, number, number][] = [
    [v, t, p],
    [q, v, p],
    [p, v, t],
    [p, q, v],
    [t, p, v],
    [v, p, q],
  ];
  const [r, g, b] = seq[((i % 6) + 6) % 6];
  return [clamp(r * 255), clamp(g * 255), clamp(b * 255)];
}

function getColor(params: Record<string, unknown>, fallback: RGB): RGB {
  const c = params.color;
  if (Array.isArray(c) && c.length === 3) return [c[0], c[1], c[2]] as RGB;
  return fallback;
}

function getNum(params: Record<string, unknown>, name: string, fallback: number): number {
  const n = params[name];
  return typeof n === 'number' ? n : fallback;
}

// Bir efektin verilen kare için LED renklerini üretir.
export function renderEffect(
  name: string,
  params: Record<string, unknown>,
  frame: number,
  ledCount: number,
): RGB[] {
  const t = frame / FPS;

  switch (name) {
    case 'static': {
      const c = getColor(params, [255, 255, 255]);
      return Array(ledCount).fill(c);
    }
    case 'breath': {
      const [r, g, b] = getColor(params, [0, 200, 255]);
      const speed = getNum(params, 'speed', 1.0);
      const brightness = (Math.sin(2 * Math.PI * 0.4 * speed * t) + 1) / 2;
      const c: RGB = [clamp(r * brightness), clamp(g * brightness), clamp(b * brightness)];
      return Array(ledCount).fill(c);
    }
    case 'wave': {
      const speed = getNum(params, 'speed', 1.0);
      const sat = getNum(params, 'saturation', 1.0);
      const out: RGB[] = [];
      for (let i = 0; i < ledCount; i++) {
        const hue = ((i / Math.max(1, ledCount) + 0.15 * speed * t) % 1 + 1) % 1;
        out.push(hsv01ToRgb(hue, sat, 1));
      }
      return out;
    }
    case 'reactive': {
      // Önizleme: gerçek girdi yok; hareket eden bir "komet" ile reaktif hissi verilir.
      const [r, g, b] = getColor(params, [255, 255, 255]);
      const fade = getNum(params, 'fade', 1.5);
      const pos = Math.floor(frame / 10) % Math.max(1, ledCount);
      const out: RGB[] = [];
      for (let i = 0; i < ledCount; i++) {
        const level = Math.max(0, 1 - Math.abs(i - pos) * fade * 0.5);
        out.push([clamp(r * level), clamp(g * level), clamp(b * level)]);
      }
      return out;
    }
    default:
      return Array(ledCount).fill([0, 0, 0] as RGB);
  }
}
