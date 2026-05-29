// Tuş haritası SVG bileşeni — şemayı backend'ten okur, tuşları konumlandırır.
// Bir tuşa tıklanınca onKeySelect(keyCode) tetiklenir.
import { useEffect, useState } from 'react';

import { api, type DeviceSchema } from '../api/client';

// Bir tuş biriminin piksel boyutu ve aralarındaki boşluk
const UNIT = 48;
const GAP = 4;

interface KeyboardMapProps {
  schemaId: string;
  selectedKey: string | null;
  onKeySelect: (keyCode: string) => void;
}

export default function KeyboardMap({ schemaId, selectedKey, onKeySelect }: KeyboardMapProps) {
  const [schema, setSchema] = useState<DeviceSchema | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Şema id değişince yeniden çek
  useEffect(() => {
    let cancelled = false;
    setSchema(null);
    setError(null);
    api.getDeviceSchema(schemaId).then((res) => {
      if (cancelled) return;
      if (res.ok && res.data) setSchema(res.data);
      else setError(res.error ?? `Şema yüklenemedi (HTTP ${res.status})`);
    });
    return () => {
      cancelled = true;
    };
  }, [schemaId]);

  if (error) {
    return <div className="text-sm text-red-300">{error}</div>;
  }
  if (!schema) {
    return <div className="text-sm text-gray-500">Tuş haritası yükleniyor…</div>;
  }
  if (schema.keys.length === 0) {
    return <div className="text-sm text-gray-500">Bu şemada tuş tanımı yok.</div>;
  }

  // viewBox'ı tuşların kapladığı alana göre hesapla
  const maxX = Math.max(...schema.keys.map((k) => k.x + k.w));
  const maxY = Math.max(...schema.keys.map((k) => k.y + k.h));
  const width = maxX * (UNIT + GAP);
  const height = maxY * (UNIT + GAP);

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="w-full max-w-2xl"
      role="group"
      aria-label="Tuş haritası"
    >
      {schema.keys.map((key) => {
        const isSelected = key.code === selectedKey;
        return (
          <g
            key={key.code}
            transform={`translate(${key.x * (UNIT + GAP)}, ${key.y * (UNIT + GAP)})`}
            onClick={() => onKeySelect(key.code)}
            className="cursor-pointer"
          >
            <rect
              width={key.w * UNIT + (key.w - 1) * GAP}
              height={key.h * UNIT + (key.h - 1) * GAP}
              rx={6}
              className={
                isSelected
                  ? 'fill-cyan-500/30 stroke-accent'
                  : 'fill-white/5 stroke-white/10 hover:fill-white/10'
              }
              strokeWidth={1.5}
            />
            <text
              x={(key.w * UNIT + (key.w - 1) * GAP) / 2}
              y={(key.h * UNIT + (key.h - 1) * GAP) / 2}
              textAnchor="middle"
              dominantBaseline="central"
              className={`text-[13px] select-none ${isSelected ? 'fill-accent' : 'fill-gray-300'}`}
            >
              {key.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
