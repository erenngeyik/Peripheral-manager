// RGB Studio — efekt seçimi, parametreler (renk/hız), cihaza uygula/durdur.
import { useEffect, useState } from 'react';

import ColorPicker from '../components/ColorPicker';
import LedPreview from '../components/LedPreview';
import { useDeviceStore } from '../store/deviceStore';
import { useRgbStore } from '../store/rgbStore';

// Cihazın LED sayısı 0 ise önizleme için varsayılan şerit uzunluğu
const PREVIEW_FALLBACK_LEDS = 16;

type RGB = [number, number, number];

export default function RGBStudio() {
  const { devices, fetchDevices } = useDeviceStore();
  const {
    effects,
    selectedEffect,
    params,
    deviceId,
    applying,
    error,
    fetchEffects,
    selectEffect,
    setParam,
    setDeviceId,
    apply,
    stop,
  } = useRgbStore();

  // Cihaz seçici için yerel state (store deviceId ile eşlenir)
  const [localDevice, setLocalDevice] = useState('');

  // Açılışta cihazları ve efektleri çek
  useEffect(() => {
    fetchDevices();
    fetchEffects();
  }, [fetchDevices, fetchEffects]);

  // İlk cihazı otomatik seç
  useEffect(() => {
    if (!localDevice && devices.length > 0) {
      setLocalDevice(devices[0].id);
      setDeviceId(devices[0].id);
    }
  }, [devices, localDevice, setDeviceId]);

  const current = effects.find((e) => e.name === selectedEffect);
  // Önizleme LED sayısı: cihaz bildiriyorsa onu, yoksa varsayılanı kullan
  const selectedDevice = devices.find((d) => d.id === localDevice);
  const previewLeds = selectedDevice?.led_count || PREVIEW_FALLBACK_LEDS;

  return (
    <div className="max-w-4xl">
      <h2 className="text-2xl font-semibold mb-6">RGB Studio</h2>

      {/* Cihaz seçici */}
      <div className="mb-6">
        <label className="block text-sm text-gray-400 mb-2">Cihaz</label>
        {devices.length === 0 ? (
          <p className="text-gray-500 text-sm">Bağlı cihaz yok.</p>
        ) : (
          <select
            value={localDevice}
            onChange={(e) => {
              setLocalDevice(e.target.value);
              setDeviceId(e.target.value);
            }}
            className="bg-surface border border-white/10 rounded-md px-3 py-2 text-sm w-full max-w-sm"
          >
            {devices.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.type})
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="flex flex-col lg:flex-row gap-8">
        {/* Sol: efekt listesi */}
        <div className="w-full lg:w-48 shrink-0">
          <h3 className="text-sm text-gray-400 mb-2">Efekt</h3>
          <div className="flex flex-col gap-1">
            {effects.map((e) => (
              <button
                key={e.name}
                onClick={() => selectEffect(e.name)}
                className={`text-left px-3 py-2 rounded-md text-sm transition-colors ${
                  selectedEffect === e.name
                    ? 'bg-accent/15 text-accent'
                    : 'text-gray-300 hover:bg-white/5'
                }`}
              >
                {effectLabel(e.name)}
              </button>
            ))}
          </div>
        </div>

        {/* Sağ: parametre formu */}
        <div className="flex-1">
          <h3 className="text-sm text-gray-400 mb-3">Parametreler</h3>
          {!current && <p className="text-gray-500 text-sm">Bir efekt seç.</p>}

          <div className="flex flex-col gap-5">
            {current?.params.map((p) => (
              <div key={p.name}>
                <label className="block text-xs text-gray-400 mb-2 capitalize">
                  {paramLabel(p.name)}
                </label>
                {p.type === 'color' ? (
                  <ColorPicker
                    value={(params[p.name] as RGB) ?? (p.default as RGB)}
                    onChange={(rgb) => setParam(p.name, rgb)}
                  />
                ) : (
                  <div className="flex items-center gap-3 max-w-sm">
                    <input
                      type="range"
                      min={p.min ?? 0}
                      max={p.max ?? 1}
                      step={0.01}
                      value={(params[p.name] as number) ?? (p.default as number)}
                      onChange={(e) => setParam(p.name, parseFloat(e.target.value))}
                      className="flex-1"
                    />
                    <span className="text-xs font-mono text-gray-400 w-10 text-right">
                      {Number((params[p.name] as number) ?? p.default).toFixed(2)}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Aksiyonlar */}
          <div className="flex gap-3 mt-8">
            <button
              onClick={apply}
              disabled={!deviceId || !selectedEffect || applying}
              className="px-5 py-2 rounded-md bg-accent/15 text-accent text-sm hover:bg-accent/25 disabled:opacity-40 transition-colors"
            >
              {applying ? 'Uygulanıyor…' : 'Uygula'}
            </button>
            <button
              onClick={stop}
              disabled={!deviceId}
              className="px-5 py-2 rounded-md bg-white/5 text-gray-300 text-sm hover:bg-white/10 disabled:opacity-40 transition-colors"
            >
              Durdur
            </button>
          </div>

          {error && (
            <div className="mt-4 rounded-md bg-red-500/10 border border-red-500/30 p-3 text-sm text-red-300">
              {error}
            </div>
          )}

          {/* Canlı önizleme */}
          {current && (
            <div className="mt-8">
              <h3 className="text-sm text-gray-400 mb-2">Canlı Önizleme</h3>
              <LedPreview effect={current.name} params={params} ledCount={previewLeds} />
              {!selectedDevice?.led_count && (
                <p className="mt-2 text-[11px] text-gray-600">
                  Cihaz LED sayısı bildirmiyor; {PREVIEW_FALLBACK_LEDS} LED'lik örnek şerit gösteriliyor.
                </p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Efekt ve parametre adlarının Türkçe etiketleri
function effectLabel(name: string): string {
  const map: Record<string, string> = {
    static: 'Statik',
    breath: 'Nefes',
    wave: 'Dalga',
    reactive: 'Reaktif',
  };
  return map[name] ?? name;
}

function paramLabel(name: string): string {
  const map: Record<string, string> = {
    color: 'Renk',
    speed: 'Hız',
    saturation: 'Doygunluk',
    fade: 'Sönme',
  };
  return map[name] ?? name;
}
