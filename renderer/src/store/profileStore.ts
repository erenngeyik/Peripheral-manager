// Profil state'i — zustand store. Backend ProfileManager ile konuşur.
import { create } from 'zustand';

import { api, type Profile } from '../api/client';

interface ProfileState {
  profiles: Profile[];
  activeProfileId: number | null;
  loading: boolean;
  error: string | null;

  // Profilleri çek (opsiyonel cihaz filtresiyle)
  fetchProfiles: (deviceId?: string) => Promise<void>;
  // Yeni profil oluştur, listeyi tazele
  createProfile: (name: string, deviceId: string) => Promise<Profile | null>;
  // Profil sil
  deleteProfile: (id: number) => Promise<void>;
  // Profili aktif et
  activateProfile: (id: number) => Promise<void>;
}

export const useProfileStore = create<ProfileState>((set, get) => ({
  profiles: [],
  activeProfileId: null,
  loading: false,
  error: null,

  fetchProfiles: async (deviceId) => {
    set({ loading: true, error: null });
    const res = await api.getProfiles(deviceId);
    if (res.ok && res.data) {
      const active = res.data.find((p) => p.is_active) ?? null;
      set({ profiles: res.data, activeProfileId: active ? active.id : null, loading: false });
    } else {
      set({ error: res.error ?? `Hata (HTTP ${res.status})`, loading: false });
    }
  },

  createProfile: async (name, deviceId) => {
    const res = await api.createProfile(name, deviceId);
    if (res.ok && res.data) {
      // Yeni profili mevcut filtreye göre tazele
      await get().fetchProfiles(deviceId);
      return res.data;
    }
    set({ error: res.error ?? `Hata (HTTP ${res.status})` });
    return null;
  },

  deleteProfile: async (id) => {
    const res = await api.deleteProfile(id);
    if (res.ok) {
      set((s) => ({
        profiles: s.profiles.filter((p) => p.id !== id),
        activeProfileId: s.activeProfileId === id ? null : s.activeProfileId,
      }));
    } else {
      set({ error: res.error ?? `Hata (HTTP ${res.status})` });
    }
  },

  activateProfile: async (id) => {
    const res = await api.activateProfile(id);
    if (res.ok && res.data) {
      // Aktif bayrağını yerelde de güncelle (aynı cihazın diğerleri pasifleşir)
      const activated = res.data;
      set((s) => ({
        activeProfileId: activated.id,
        profiles: s.profiles.map((p) =>
          p.device_id === activated.device_id ? { ...p, is_active: p.id === activated.id } : p,
        ),
      }));
    } else {
      set({ error: res.error ?? `Hata (HTTP ${res.status})` });
    }
  },
}));
