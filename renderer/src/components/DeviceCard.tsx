// Cihaz kartı — tek bir bağlı cihazın özetini gösterir.
import { useState } from 'react';

import { api, type DeviceInfo, type FirmwareInfo } from '../api/client';

// Cihaz türüne göre basit simge (gerçek görseller Faz 5'te)
const typeIcon: Record<string, string> = {
  mouse: '🖱️',
  keyboard: '⌨️',
  headset: '🎧',
  unknown: '🔌',
};

const typeLabel: Record<string, string> = {
  mouse: 'Fare',
  keyboard: 'Klavye',
  headset: 'Kulaklık',
  unknown: 'Cihaz',
};

export default function DeviceCard({ device }: { device: DeviceInfo }) {
  // Firmware bilgisi talep üzerine çekilir
  const [firmware, setFirmware] = useState<FirmwareInfo | null>(null);
  const [loadingFw, setLoadingFw] = useState(false);

  const loadFirmware = async () => {
    setLoadingFw(true);
    const res = await api.getFirmware(device.id);
    if (res.ok && res.data) setFirmware(res.data);
    setLoadingFw(false);
  };

  return (
    <div className="bg-surface rounded-xl border border-white/5 p-5 flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <span className="text-3xl">{typeIcon[device.type] ?? typeIcon.unknown}</span>
        <div className="min-w-0">
          <p className="font-medium truncate">{device.name}</p>
          <p className="text-xs text-gray-400 truncate">
            {device.manufacturer || 'Bilinmeyen üretici'}
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs">
        <span className="px-2 py-1 rounded bg-white/5 text-gray-300">
          {typeLabel[device.type] ?? typeLabel.unknown}
        </span>
        <span className="flex items-center gap-1.5 text-gray-400">
          <span
            className={`inline-block w-2 h-2 rounded-full ${
              device.connected ? 'bg-emerald-400' : 'bg-gray-500'
            }`}
          />
          {device.connected ? 'Bağlı' : 'Bağlı değil'}
        </span>
      </div>

      <p className="text-[11px] text-gray-500 font-mono">
        {device.vendor_id.toString(16).padStart(4, '0')}:
        {device.product_id.toString(16).padStart(4, '0')}
      </p>

      {/* Firmware bilgisi */}
      <div className="border-t border-white/5 pt-3">
        {firmware ? (
          <div className="text-[11px] text-gray-400 space-y-0.5">
            <div>
              Donanım sürümü:{' '}
              <span className="text-gray-200">{firmware.hardware_version ?? 'bilinmiyor'}</span>
            </div>
            <div>
              Firmware:{' '}
              <span className="text-gray-200">
                {firmware.firmware_version ?? (firmware.queryable ? '—' : 'sorgulanamıyor')}
              </span>
            </div>
            {firmware.serial_number && <div>Seri: {firmware.serial_number}</div>}
          </div>
        ) : (
          <button
            onClick={loadFirmware}
            disabled={loadingFw}
            className="text-[11px] px-2 py-1 rounded bg-white/5 hover:bg-white/10 disabled:opacity-40 transition-colors"
          >
            {loadingFw ? 'Yükleniyor…' : 'Firmware bilgisi'}
          </button>
        )}
      </div>
    </div>
  );
}
