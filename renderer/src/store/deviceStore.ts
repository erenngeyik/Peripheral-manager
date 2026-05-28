// Bağlı cihazlar state'i — zustand store. Backend'ten cihaz listesini çeker.
import { create } from 'zustand';

import { api, type DeviceInfo } from '../api/client';

interface DeviceState {
  devices: DeviceInfo[];
  loading: boolean;
  error: string | null;
  fetchDevices: () => Promise<void>;
}

export const useDeviceStore = create<DeviceState>((set) => ({
  devices: [],
  loading: false,
  error: null,
  fetchDevices: async () => {
    set({ loading: true, error: null });
    const res = await api.getDevices();
    if (res.ok && res.data) {
      set({ devices: res.data, loading: false });
    } else {
      set({ error: res.error ?? `Hata (HTTP ${res.status})`, loading: false });
    }
  },
}));
