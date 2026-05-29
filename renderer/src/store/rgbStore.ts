// RGB efekt state'i — zustand store. Backend RGBEngine ile konuşur.
import { create } from 'zustand';

import { api, type EffectParam, type RGBEffect } from '../api/client';

// Bir efektin parametre varsayılanlarını {ad: değer} sözlüğüne çevir
function defaultParams(effect: RGBEffect): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const p of effect.params) {
    out[p.name] = p.default;
  }
  return out;
}

interface RGBState {
  effects: RGBEffect[];
  // Seçili efekt adı ve o efektin güncel parametre değerleri
  selectedEffect: string | null;
  params: Record<string, unknown>;
  // Efektin uygulandığı cihaz (önizleme/gönderim için)
  deviceId: string | null;
  applying: boolean;
  loading: boolean;
  error: string | null;

  fetchEffects: () => Promise<void>;
  selectEffect: (name: string) => void;
  setParam: (name: string, value: unknown) => void;
  setDeviceId: (id: string | null) => void;
  apply: () => Promise<void>;
  stop: () => Promise<void>;
}

export const useRgbStore = create<RGBState>((set, get) => ({
  effects: [],
  selectedEffect: null,
  params: {},
  deviceId: null,
  applying: false,
  loading: false,
  error: null,

  fetchEffects: async () => {
    set({ loading: true, error: null });
    const res = await api.getRgbEffects();
    if (res.ok && res.data) {
      const effects = res.data;
      // İlk efekti otomatik seç (henüz seçim yoksa)
      const current = get().selectedEffect;
      const first = effects[0];
      set({
        effects,
        loading: false,
        ...(current === null && first
          ? { selectedEffect: first.name, params: defaultParams(first) }
          : {}),
      });
    } else {
      set({ error: res.error ?? `Hata (HTTP ${res.status})`, loading: false });
    }
  },

  selectEffect: (name) => {
    // Efekt değişince o efektin varsayılan parametrelerine dön
    const effect = get().effects.find((e) => e.name === name);
    set({ selectedEffect: name, params: effect ? defaultParams(effect) : {} });
  },

  setParam: (name, value) => {
    set((s) => ({ params: { ...s.params, [name]: value } }));
  },

  setDeviceId: (id) => set({ deviceId: id }),

  apply: async () => {
    const { deviceId, selectedEffect, params } = get();
    if (!deviceId || !selectedEffect) return;
    set({ applying: true, error: null });
    const res = await api.applyRgb(deviceId, selectedEffect, params);
    if (res.ok) {
      set({ applying: false });
    } else {
      set({ applying: false, error: res.error ?? `Hata (HTTP ${res.status})` });
    }
  },

  stop: async () => {
    const { deviceId } = get();
    if (!deviceId) return;
    const res = await api.stopRgb(deviceId);
    if (!res.ok) set({ error: res.error ?? `Hata (HTTP ${res.status})` });
  },
}));

// EffectParam tipini RGB Studio bileşeninin de kullanabilmesi için yeniden dışa aktar
export type { EffectParam, RGBEffect };
