// Canlı önizleme — efektin LED renklerini ~60fps animasyonla gösterir.
// Renkler client-side replikadan üretilir (lib/rgbEffects), cihaza gönderilmez.
import { useEffect, useRef, useState } from 'react';

import { renderEffect, type RGB } from '../lib/rgbEffects';

interface LedPreviewProps {
  effect: string;
  params: Record<string, unknown>;
  ledCount: number;
}

export default function LedPreview({ effect, params, ledCount }: LedPreviewProps) {
  const [colors, setColors] = useState<RGB[]>([]);
  // Animasyon değerlerini ref'te tut — rAF döngüsü güncel değerleri okusun
  const frameRef = useRef(0);
  const effectRef = useRef(effect);
  const paramsRef = useRef(params);
  effectRef.current = effect;
  paramsRef.current = params;

  useEffect(() => {
    let raf = 0;
    let last = performance.now();
    const FRAME_MS = 1000 / 60;

    const tick = (now: number) => {
      // ~60fps: yeterli süre geçtiyse bir kare ilerlet
      if (now - last >= FRAME_MS) {
        last = now;
        frameRef.current += 1;
        setColors(renderEffect(effectRef.current, paramsRef.current, frameRef.current, ledCount));
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ledCount]);

  return (
    <div className="flex flex-wrap gap-1.5 p-3 bg-black/40 rounded-lg border border-white/5">
      {colors.map((c, i) => (
        <span
          key={i}
          className="w-5 h-5 rounded-full"
          style={{
            backgroundColor: `rgb(${c[0]},${c[1]},${c[2]})`,
            boxShadow: `0 0 6px rgb(${c[0]},${c[1]},${c[2]})`,
          }}
        />
      ))}
    </div>
  );
}
