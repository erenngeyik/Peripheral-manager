// Aktif profil state'i. (STUB — Faz 2'de doldurulacak.)
import { create } from 'zustand';

interface ProfileState {
  activeProfileId: number | null;
  setActiveProfile: (id: number | null) => void;
}

export const useProfileStore = create<ProfileState>((set) => ({
  activeProfileId: null,
  setActiveProfile: (id) => set({ activeProfileId: id }),
}));
