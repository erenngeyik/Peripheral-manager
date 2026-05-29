// Profil oluşturma/düzenleme — cihaz seçimi + profil CRUD + aktifleştirme.
import { useEffect, useRef, useState } from 'react';

import { api } from '../api/client';
import KeyboardMap from '../components/KeyboardMap';
import { useDeviceStore } from '../store/deviceStore';
import { useMacroStore } from '../store/macroStore';
import { useProfileStore } from '../store/profileStore';

export default function ProfileEditor() {
  const { devices, fetchDevices } = useDeviceStore();
  const { profiles, loading, error, fetchProfiles, createProfile, deleteProfile, activateProfile } =
    useProfileStore();
  const { macros, remap, fetchMacros, fetchRemap, setMapping } = useMacroStore();

  // Hangi cihaz için profil yönetiyoruz
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>('');
  // Yeni profil adı girişi
  const [newName, setNewName] = useState('');
  // Düzenlenen profil ve tuş haritasında seçili tuş
  const [editingProfileId, setEditingProfileId] = useState<number | null>(null);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  // Seçili cihazın şema id'si (yalnızca klavye gibi şemalı cihazlarda var)
  const selectedDevice = devices.find((d) => d.id === selectedDeviceId);
  const schemaId = selectedDevice?.schema_id ?? null;

  // Açılışta cihazları + makro/remap verisini çek
  useEffect(() => {
    fetchDevices();
    fetchMacros();
    fetchRemap();
  }, [fetchDevices, fetchMacros, fetchRemap]);

  // Cihaz listesi gelince ilkini otomatik seç
  useEffect(() => {
    if (!selectedDeviceId && devices.length > 0) {
      setSelectedDeviceId(devices[0].id);
    }
  }, [devices, selectedDeviceId]);

  // Seçili cihaz değişince o cihazın profillerini çek + düzenleme durumunu sıfırla
  useEffect(() => {
    if (selectedDeviceId) {
      fetchProfiles(selectedDeviceId);
      setEditingProfileId(null);
      setSelectedKey(null);
    }
  }, [selectedDeviceId, fetchProfiles]);

  const handleCreate = async () => {
    const name = newName.trim();
    if (!name || !selectedDeviceId) return;
    await createProfile(name, selectedDeviceId);
    setNewName('');
  };

  // Profili JSON olarak indir
  const handleExport = async (id: number, name: string) => {
    const res = await api.exportProfile(id);
    if (!res.ok || !res.data) return;
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${name || 'profil'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Gizli dosya girişini tetikle
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Seçilen JSON dosyasını içe aktar
  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ''; // aynı dosya tekrar seçilebilsin
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      const res = await api.importProfile(data);
      if (res.ok) await fetchProfiles(selectedDeviceId || undefined);
    } catch {
      // Geçersiz JSON — sessizce yok say (basit; istenirse hata gösterilir)
    }
  };

  const editingProfile = profiles.find((p) => p.id === editingProfileId) ?? null;

  return (
    <div className="max-w-4xl">
      <h2 className="text-2xl font-semibold mb-6">Profil Düzenleyici</h2>

      {/* Cihaz seçici */}
      <div className="mb-6">
        <label className="block text-sm text-gray-400 mb-2">Cihaz</label>
        {devices.length === 0 ? (
          <p className="text-gray-500 text-sm">
            Bağlı cihaz yok. Panel'den cihazların görünüp görünmediğini kontrol et.
          </p>
        ) : (
          <select
            value={selectedDeviceId}
            onChange={(e) => setSelectedDeviceId(e.target.value)}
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

      {/* Yeni profil oluştur */}
      {selectedDeviceId && (
        <div className="mb-6 flex gap-2 max-w-sm">
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
            placeholder="Yeni profil adı"
            className="flex-1 bg-surface border border-white/10 rounded-md px-3 py-2 text-sm"
          />
          <button
            onClick={handleCreate}
            disabled={!newName.trim()}
            className="px-4 py-2 rounded-md bg-accent/15 text-accent text-sm hover:bg-accent/25 disabled:opacity-40 transition-colors"
          >
            Oluştur
          </button>
        </div>
      )}

      {/* İçe aktar (JSON dosyası) */}
      <div className="mb-6">
        <input
          ref={fileInputRef}
          type="file"
          accept="application/json,.json"
          onChange={handleImportFile}
          className="hidden"
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          className="text-sm px-4 py-2 rounded-md bg-white/5 hover:bg-white/10 transition-colors"
        >
          Profili İçe Aktar (JSON)
        </button>
      </div>

      {error && (
        <div className="mb-4 rounded-md bg-red-500/10 border border-red-500/30 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {loading && <p className="text-gray-400 text-sm">Profiller yükleniyor…</p>}

      {/* Profil listesi */}
      {!loading && selectedDeviceId && profiles.length === 0 && (
        <p className="text-gray-500 text-sm">Bu cihaz için henüz profil yok.</p>
      )}

      <ul className="flex flex-col gap-2">
        {profiles.map((p) => (
          <li
            key={p.id}
            className="flex items-center justify-between bg-surface border border-white/5 rounded-lg px-4 py-3"
          >
            <div className="flex items-center gap-3">
              <span className="font-medium">{p.name}</span>
              {p.is_active && (
                <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">
                  Aktif
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => {
                  setEditingProfileId(p.id);
                  setSelectedKey(null);
                }}
                className={`text-xs px-3 py-1.5 rounded transition-colors ${
                  editingProfileId === p.id
                    ? 'bg-accent/15 text-accent'
                    : 'bg-white/5 hover:bg-white/10'
                }`}
              >
                Düzenle
              </button>
              <button
                onClick={() => activateProfile(p.id)}
                disabled={p.is_active}
                className="text-xs px-3 py-1.5 rounded bg-white/5 hover:bg-white/10 disabled:opacity-40 transition-colors"
              >
                Aktif et
              </button>
              <button
                onClick={() => handleExport(p.id, p.name)}
                className="text-xs px-3 py-1.5 rounded bg-white/5 hover:bg-white/10 transition-colors"
              >
                Dışa aktar
              </button>
              <button
                onClick={() => {
                  if (editingProfileId === p.id) setEditingProfileId(null);
                  deleteProfile(p.id);
                }}
                className="text-xs px-3 py-1.5 rounded bg-red-500/10 text-red-300 hover:bg-red-500/20 transition-colors"
              >
                Sil
              </button>
            </div>
          </li>
        ))}
      </ul>

      {/* Tuş haritası + atama paneli (yalnızca bir profil düzenlenirken) */}
      {editingProfile && (
        <div className="mt-8 border-t border-white/5 pt-6">
          <h3 className="text-lg font-medium mb-4">
            Tuş Haritası — <span className="text-accent">{editingProfile.name}</span>
          </h3>

          {schemaId ? (
            <div className="flex flex-col lg:flex-row gap-6">
              {/* Sol: tıklanabilir tuş haritası */}
              <div className="flex-1">
                <KeyboardMap
                  schemaId={schemaId}
                  selectedKey={selectedKey}
                  onKeySelect={setSelectedKey}
                />
              </div>

              {/* Sağ: seçili tuşun atama paneli — makro ata (sistem geneli remap) */}
              <div className="w-full lg:w-72 shrink-0">
                <div className="bg-surface border border-white/5 rounded-lg p-4">
                  {selectedKey ? (
                    <>
                      <p className="text-sm text-gray-400 mb-1">Seçili tuş</p>
                      <p className="text-xl font-mono mb-4">{selectedKey}</p>

                      <label className="block text-xs text-gray-400 mb-2">Makro ata</label>
                      <select
                        value={remap[selectedKey] ?? ''}
                        onChange={(e) =>
                          setMapping(selectedKey, e.target.value ? Number(e.target.value) : null)
                        }
                        className="w-full bg-base border border-white/10 rounded-md px-3 py-2 text-sm"
                      >
                        <option value="">— Atama yok —</option>
                        {macros.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.name}
                          </option>
                        ))}
                      </select>

                      {macros.length === 0 && (
                        <p className="mt-2 text-[11px] text-gray-500">
                          Önce Makrolar sekmesinden bir makro kaydet.
                        </p>
                      )}

                      <p className="mt-3 text-[11px] text-gray-600">
                        Atama sistem genelinde çalışır: tuşa basıldığında makro tetiklenir.
                        Diğer atama türleri (medya, betik) Faz 5'te.
                      </p>
                    </>
                  ) : (
                    <p className="text-sm text-gray-500">Atamasını düzenlemek için bir tuş seç.</p>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-gray-500">
              Bu cihaz türü için tuş haritası şeması yok (yalnızca klavyelerde mevcut).
            </p>
          )}
        </div>
      )}
    </div>
  );
}
