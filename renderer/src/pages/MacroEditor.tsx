// Makro Editor — kayıt, olay zaman çizelgesi (gecikme düzenlenebilir), kaydet/oynat.
// Kayıt yalnızca uygulama penceresi odaktayken olay yakalar.
import { useEffect, useRef, useState } from 'react';

import type { MacroEvent } from '../api/client';
import { useMacroStore } from '../store/macroStore';

// Olay türlerinin okunabilir etiketleri
const eventLabel: Record<string, string> = {
  key_down: 'Tuş ↓',
  key_up: 'Tuş ↑',
  mouse_down: 'Fare ↓',
  mouse_up: 'Fare ↑',
};

export default function MacroEditor() {
  const {
    macros,
    status,
    recordedEvents,
    error,
    fetchStatus,
    fetchMacros,
    startRecording,
    stopRecording,
    setRecordedEvents,
    saveMacro,
    deleteMacro,
    play,
    stop,
  } = useMacroStore();

  const [name, setName] = useState('');
  const [loop, setLoop] = useState(false);

  // Açılışta makroları + durumu çek
  useEffect(() => {
    fetchMacros();
    fetchStatus();
  }, [fetchMacros, fetchStatus]);

  // Durum göstergesini canlı tut (kayıt/odak/oynatma)
  const recording = status?.recording ?? false;
  const statusRef = useRef(fetchStatus);
  statusRef.current = fetchStatus;
  useEffect(() => {
    const t = setInterval(() => statusRef.current(), 1500);
    return () => clearInterval(t);
  }, []);

  // Bir olayın gecikmesini düzenle
  const updateDelay = (index: number, value: number) => {
    const next = recordedEvents.map((ev, i) =>
      i === index ? { ...ev, delay_ms: Math.max(0, value) } : ev,
    );
    setRecordedEvents(next);
  };

  // Bir olayı sil
  const removeEvent = (index: number) => {
    setRecordedEvents(recordedEvents.filter((_, i) => i !== index));
  };

  const handleSave = async () => {
    if (!name.trim() || recordedEvents.length === 0) return;
    await saveMacro(name.trim(), loop);
    setName('');
    setLoop(false);
  };

  const available = status?.available ?? true;

  return (
    <div className="max-w-4xl">
      <h2 className="text-2xl font-semibold mb-6">Makro Düzenleyici</h2>

      {!available && (
        <div className="mb-4 rounded-md bg-amber-500/10 border border-amber-500/30 p-3 text-sm text-amber-300">
          pynput yüklü değil — makro kayıt/oynatma devre dışı. (`pip install pynput`)
        </div>
      )}

      {/* Durum şeridi */}
      <div className="flex flex-wrap gap-3 mb-6 text-xs">
        <StatusChip label="Kayıt" active={recording} activeText="Aktif" idleText="Kapalı" />
        <StatusChip
          label="Odak"
          active={status?.focused ?? false}
          activeText="Pencere odakta"
          idleText="Odak yok"
        />
        <StatusChip
          label="Oynatma"
          active={status?.playing ?? false}
          activeText="Çalıyor"
          idleText="Durdu"
        />
      </div>

      {/* Kayıt kontrolleri */}
      <div className="flex items-center gap-3 mb-2">
        {!recording ? (
          <button
            onClick={startRecording}
            disabled={!available}
            className="px-5 py-2 rounded-md bg-red-500/15 text-red-300 text-sm hover:bg-red-500/25 disabled:opacity-40 transition-colors"
          >
            ● Kayıt Başlat
          </button>
        ) : (
          <button
            onClick={stopRecording}
            className="px-5 py-2 rounded-md bg-white/10 text-sm hover:bg-white/20 transition-colors"
          >
            ■ Kaydı Durdur
          </button>
        )}
      </div>
      <p className="text-xs text-gray-500 mb-6">
        Kayıt yalnızca <strong>bu pencere odaktayken</strong> tuş/fare olaylarını yakalar.
      </p>

      {error && (
        <div className="mb-4 rounded-md bg-red-500/10 border border-red-500/30 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {/* Olay zaman çizelgesi (taslak) */}
      {recordedEvents.length > 0 && (
        <div className="mb-8">
          <h3 className="text-lg font-medium mb-3">Kaydedilen Olaylar ({recordedEvents.length})</h3>
          <div className="flex flex-col gap-1.5 mb-4">
            {recordedEvents.map((ev, i) => (
              <EventRow
                key={i}
                index={i}
                ev={ev}
                onDelay={(v) => updateDelay(i, v)}
                onRemove={() => removeEvent(i)}
              />
            ))}
          </div>

          {/* Kaydet */}
          <div className="flex items-center gap-3">
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Makro adı"
              className="bg-surface border border-white/10 rounded-md px-3 py-2 text-sm w-56"
            />
            <label className="flex items-center gap-2 text-sm text-gray-300">
              <input type="checkbox" checked={loop} onChange={(e) => setLoop(e.target.checked)} />
              Döngü
            </label>
            <button
              onClick={handleSave}
              disabled={!name.trim()}
              className="px-4 py-2 rounded-md bg-accent/15 text-accent text-sm hover:bg-accent/25 disabled:opacity-40 transition-colors"
            >
              Kaydet
            </button>
          </div>
        </div>
      )}

      {/* Kayıtlı makrolar */}
      <h3 className="text-lg font-medium mb-3">Kayıtlı Makrolar</h3>
      {macros.length === 0 ? (
        <p className="text-gray-500 text-sm">Henüz kayıtlı makro yok.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {macros.map((m) => (
            <li
              key={m.id}
              className="flex items-center justify-between bg-surface border border-white/5 rounded-lg px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <span className="font-medium">{m.name}</span>
                <span className="text-xs text-gray-500">{m.events.length} olay</span>
                {m.loop && (
                  <span className="text-[11px] px-2 py-0.5 rounded bg-white/5 text-gray-300">
                    döngü
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => play(m.id)}
                  disabled={!available}
                  className="text-xs px-3 py-1.5 rounded bg-white/5 hover:bg-white/10 disabled:opacity-40 transition-colors"
                >
                  ▶ Oynat
                </button>
                <button
                  onClick={stop}
                  className="text-xs px-3 py-1.5 rounded bg-white/5 hover:bg-white/10 transition-colors"
                >
                  ■ Durdur
                </button>
                <button
                  onClick={() => deleteMacro(m.id)}
                  className="text-xs px-3 py-1.5 rounded bg-red-500/10 text-red-300 hover:bg-red-500/20 transition-colors"
                >
                  Sil
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// Durum rozeti
function StatusChip({
  label,
  active,
  activeText,
  idleText,
}: {
  label: string;
  active: boolean;
  activeText: string;
  idleText: string;
}) {
  return (
    <span className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-surface border border-white/5">
      <span className={`w-2 h-2 rounded-full ${active ? 'bg-emerald-400' : 'bg-gray-600'}`} />
      <span className="text-gray-400">{label}:</span>
      <span className={active ? 'text-emerald-300' : 'text-gray-500'}>
        {active ? activeText : idleText}
      </span>
    </span>
  );
}

// Tek bir olay satırı (gecikme düzenlenebilir)
function EventRow({
  index,
  ev,
  onDelay,
  onRemove,
}: {
  index: number;
  ev: MacroEvent;
  onDelay: (value: number) => void;
  onRemove: () => void;
}) {
  return (
    <div className="flex items-center gap-3 bg-surface border border-white/5 rounded-md px-3 py-2 text-sm">
      <span className="text-gray-500 w-6 text-right">{index + 1}</span>
      <span className="w-16 text-gray-300">{eventLabel[ev.type] ?? ev.type}</span>
      <span className="font-mono text-accent flex-1 truncate">{ev.value}</span>
      <label className="flex items-center gap-1 text-xs text-gray-400">
        gecikme
        <input
          type="number"
          min={0}
          value={ev.delay_ms}
          onChange={(e) => onDelay(parseInt(e.target.value || '0', 10))}
          className="w-20 bg-base border border-white/10 rounded px-2 py-1 text-right"
        />
        ms
      </label>
      <button
        onClick={onRemove}
        className="text-xs px-2 py-1 rounded text-red-300 hover:bg-red-500/10 transition-colors"
        aria-label="Olayı sil"
      >
        ✕
      </button>
    </div>
  );
}
