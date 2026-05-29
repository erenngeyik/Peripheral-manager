// HSV renk seçici — ton/doygunluk tekerleği + parlaklık kaydırıcısı.
// Değeri [r,g,b] (0-255) olarak alır ve onChange ile aynı biçimde döndürür.
import { useEffect, useRef, useState } from 'react';

const SIZE = 180; // tekerlek piksel boyutu
const RADIUS = SIZE / 2;

type RGB = [number, number, number];

// --- HSV <-> RGB dönüşümleri ----------------------------------------------

function rgbToHsv(r: number, g: number, b: number): [number, number, number] {
  r /= 255;
  g /= 255;
  b /= 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const d = max - min;
  let h = 0;
  if (d !== 0) {
    if (max === r) h = ((g - b) / d) % 6;
    else if (max === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h *= 60;
    if (h < 0) h += 360;
  }
  const s = max === 0 ? 0 : d / max;
  return [h, s, max];
}

function hsvToRgb(h: number, s: number, v: number): RGB {
  const c = v * s;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = v - c;
  let r = 0;
  let g = 0;
  let b = 0;
  if (h < 60) [r, g, b] = [c, x, 0];
  else if (h < 120) [r, g, b] = [x, c, 0];
  else if (h < 180) [r, g, b] = [0, c, x];
  else if (h < 240) [r, g, b] = [0, x, c];
  else if (h < 300) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  return [
    Math.round((r + m) * 255),
    Math.round((g + m) * 255),
    Math.round((b + m) * 255),
  ];
}

interface ColorPickerProps {
  value: RGB;
  onChange: (rgb: RGB) => void;
}

export default function ColorPicker({ value, onChange }: ColorPickerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // İç durum HSV olarak tutulur (rgb<->hsv gidip gelmesinden kaynaklı sapmayı önler)
  const [hsv, setHsv] = useState(() => rgbToHsv(...value));

  // Dışarıdan gelen değer (ör. efekt değişimi) iç durumdan farklıysa senkronize et
  useEffect(() => {
    const [r, g, b] = hsvToRgb(...hsv);
    if (r !== value[0] || g !== value[1] || b !== value[2]) {
      setHsv(rgbToHsv(...value));
    }
    // value değişiminde yeniden eşitle
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value[0], value[1], value[2]]);

  // Tekerleği bir kez çiz: açı -> ton, yarıçap -> doygunluk (tam parlaklıkta)
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const img = ctx.createImageData(SIZE, SIZE);
    for (let y = 0; y < SIZE; y++) {
      for (let x = 0; x < SIZE; x++) {
        const dx = x - RADIUS;
        const dy = y - RADIUS;
        const dist = Math.sqrt(dx * dx + dy * dy);
        const idx = (y * SIZE + x) * 4;
        if (dist > RADIUS) {
          img.data[idx + 3] = 0; // tekerlek dışı şeffaf
          continue;
        }
        let angle = (Math.atan2(dy, dx) * 180) / Math.PI;
        if (angle < 0) angle += 360;
        const sat = Math.min(1, dist / RADIUS);
        const [r, g, b] = hsvToRgb(angle, sat, 1);
        img.data[idx] = r;
        img.data[idx + 1] = g;
        img.data[idx + 2] = b;
        img.data[idx + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  }, []);

  const emit = (next: [number, number, number]) => {
    setHsv(next);
    onChange(hsvToRgb(...next));
  };

  // Tekerlek üzerinde tıklama/sürükleme -> ton + doygunluk
  const handlePointer = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (e.buttons === 0 && e.type === 'pointermove') return;
    const rect = e.currentTarget.getBoundingClientRect();
    const dx = e.clientX - rect.left - RADIUS;
    const dy = e.clientY - rect.top - RADIUS;
    const dist = Math.sqrt(dx * dx + dy * dy);
    let angle = (Math.atan2(dy, dx) * 180) / Math.PI;
    if (angle < 0) angle += 360;
    const sat = Math.min(1, dist / RADIUS);
    emit([angle, sat, hsv[2]]);
  };

  const [h, s, v] = hsv;
  // Seçim işaretçisinin tekerlek üzerindeki konumu
  const markerX = RADIUS + Math.cos((h * Math.PI) / 180) * s * RADIUS;
  const markerY = RADIUS + Math.sin((h * Math.PI) / 180) * s * RADIUS;
  const [pr, pg, pb] = hsvToRgb(h, s, v);

  return (
    <div className="flex flex-col gap-3 w-[180px]">
      <div className="relative" style={{ width: SIZE, height: SIZE }}>
        <canvas
          ref={canvasRef}
          width={SIZE}
          height={SIZE}
          className="rounded-full cursor-crosshair touch-none"
          onPointerDown={handlePointer}
          onPointerMove={handlePointer}
        />
        {/* Parlaklığı görsel olarak yansıtmak için siyah örtü */}
        <div
          className="absolute inset-0 rounded-full pointer-events-none bg-black"
          style={{ opacity: 1 - v }}
        />
        {/* Seçim işaretçisi */}
        <div
          className="absolute w-3 h-3 rounded-full border-2 border-white pointer-events-none -translate-x-1/2 -translate-y-1/2"
          style={{ left: markerX, top: markerY }}
        />
      </div>

      {/* Parlaklık (value) kaydırıcısı */}
      <input
        type="range"
        min={0}
        max={1}
        step={0.01}
        value={v}
        onChange={(e) => emit([h, s, parseFloat(e.target.value)])}
        className="w-full"
        aria-label="Parlaklık"
      />

      {/* Seçili renk önizleme + RGB değer */}
      <div className="flex items-center gap-2">
        <span
          className="w-6 h-6 rounded border border-white/20"
          style={{ backgroundColor: `rgb(${pr},${pg},${pb})` }}
        />
        <span className="text-xs font-mono text-gray-400">
          {pr}, {pg}, {pb}
        </span>
      </div>
    </div>
  );
}
