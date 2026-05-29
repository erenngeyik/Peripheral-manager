// Makro state'i — zustand store. Backend MacroEngine ile konuşur.
// recordedEvents: kaydedildi ama henüz makroya dönüştürülmemiş taslak olaylar.
import { create } from 'zustand';

import { api, type Macro, type MacroEvent, type MacroStatus } from '../api/client';

interface MacroState {
  macros: Macro[];
  status: MacroStatus | null;
  recordedEvents: MacroEvent[];
  // Sistem geneli remap tablosu: şema tuş kodu -> makro_id
  remap: Record<string, number>;
  remapAvailable: boolean;
  loading: boolean;
  error: string | null;

  fetchStatus: () => Promise<void>;
  fetchMacros: () => Promise<void>;
  startRecording: () => Promise<void>;
  stopRecording: () => Promise<void>;
  // Taslak olayları düzenle (gecikme vb.)
  setRecordedEvents: (events: MacroEvent[]) => void;
  clearRecorded: () => void;
  saveMacro: (name: string, loop: boolean) => Promise<Macro | null>;
  deleteMacro: (id: number) => Promise<void>;
  play: (id: number) => Promise<void>;
  stop: () => Promise<void>;

  // Remap
  fetchRemap: () => Promise<void>;
  // Bir tuşa makro ata (macroId null ise atamayı kaldır)
  setMapping: (keyCode: string, macroId: number | null) => Promise<void>;
}

export const useMacroStore = create<MacroState>((set, get) => ({
  macros: [],
  status: null,
  recordedEvents: [],
  remap: {},
  remapAvailable: true,
  loading: false,
  error: null,

  fetchStatus: async () => {
    const res = await api.getMacroStatus();
    if (res.ok && res.data) set({ status: res.data });
    else set({ error: res.error ?? `Hata (HTTP ${res.status})` });
  },

  fetchMacros: async () => {
    set({ loading: true, error: null });
    const res = await api.getMacros();
    if (res.ok && res.data) set({ macros: res.data, loading: false });
    else set({ error: res.error ?? `Hata (HTTP ${res.status})`, loading: false });
  },

  startRecording: async () => {
    set({ error: null });
    const res = await api.startRecording();
    if (res.ok) {
      // recordedEvents'i temizle, durum bilgisini tazele
      set({ recordedEvents: [] });
      await get().fetchStatus();
    } else {
      set({ error: res.error ?? `Kayıt başlatılamadı (HTTP ${res.status})` });
    }
  },

  stopRecording: async () => {
    const res = await api.stopRecording();
    if (res.ok && res.data) {
      set({ recordedEvents: res.data.events });
      await get().fetchStatus();
    } else {
      set({ error: res.error ?? `Kayıt durdurulamadı (HTTP ${res.status})` });
    }
  },

  setRecordedEvents: (events) => set({ recordedEvents: events }),
  clearRecorded: () => set({ recordedEvents: [] }),

  saveMacro: async (name, loop) => {
    const events = get().recordedEvents;
    const res = await api.createMacro(name, events, loop);
    if (res.ok && res.data) {
      await get().fetchMacros();
      set({ recordedEvents: [] });
      return res.data;
    }
    set({ error: res.error ?? `Kaydedilemedi (HTTP ${res.status})` });
    return null;
  },

  deleteMacro: async (id) => {
    const res = await api.deleteMacro(id);
    if (res.ok) set((s) => ({ macros: s.macros.filter((m) => m.id !== id) }));
    else set({ error: res.error ?? `Silinemedi (HTTP ${res.status})` });
  },

  play: async (id) => {
    const res = await api.playMacro(id);
    if (res.ok) await get().fetchStatus();
    else set({ error: res.error ?? `Oynatılamadı (HTTP ${res.status})` });
  },

  stop: async () => {
    const res = await api.stopMacro();
    if (res.ok) await get().fetchStatus();
    else set({ error: res.error ?? `Durdurulamadı (HTTP ${res.status})` });
  },

  fetchRemap: async () => {
    const res = await api.getRemap();
    if (res.ok && res.data) set({ remap: res.data.table, remapAvailable: res.data.available });
    else set({ error: res.error ?? `Remap okunamadı (HTTP ${res.status})` });
  },

  setMapping: async (keyCode, macroId) => {
    // Mevcut tabloyu kopyala, atamayı ekle/kaldır, backend'e gönder
    const next = { ...get().remap };
    if (macroId === null) delete next[keyCode];
    else next[keyCode] = macroId;
    const res = await api.setRemap(next);
    if (res.ok && res.data) set({ remap: res.data.table });
    else set({ error: res.error ?? `Atama kaydedilemedi (HTTP ${res.status})` });
  },
}));
