// Ana panel — bağlı cihazları kart listesinde gösterir (Faz 1 işlevsel).
import { useEffect } from 'react';

import DeviceCard from '../components/DeviceCard';
import { useDeviceStore } from '../store/deviceStore';

export default function Dashboard() {
  const { devices, loading, error, fetchDevices } = useDeviceStore();

  // Açılışta cihazları çek
  useEffect(() => {
    fetchDevices();
  }, [fetchDevices]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-semibold">Cihazlar</h2>
        <button
          onClick={() => fetchDevices()}
          className="px-4 py-2 rounded-md bg-accent/15 text-accent text-sm hover:bg-accent/25 transition-colors"
        >
          Yenile
        </button>
      </div>

      {loading && <p className="text-gray-400">Cihazlar taranıyor…</p>}

      {error && (
        <div className="rounded-md bg-red-500/10 border border-red-500/30 p-4 text-sm text-red-300">
          Backend'e ulaşılamadı: {error}
        </div>
      )}

      {!loading && !error && devices.length === 0 && (
        <p className="text-gray-400">
          Bağlı cihaz bulunamadı. Bir fare, klavye veya kulaklık takılı mı?
        </p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {devices.map((device) => (
          <DeviceCard key={device.id} device={device} />
        ))}
      </div>
    </div>
  );
}
