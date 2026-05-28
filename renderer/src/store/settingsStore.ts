// UI ayarları state'i (tema, başlangıçta açılma vb.). (STUB — Faz 5.)
import { create } from 'zustand';

interface SettingsState {
  theme: 'dark' | 'light';
  setTheme: (theme: 'dark' | 'light') => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  theme: 'dark',
  setTheme: (theme) => set({ theme }),
}));
