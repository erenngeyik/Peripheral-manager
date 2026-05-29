// Genel ayarlar — şimdilik otomatik profil değiştirme (AppWatcher) kuralları.
import { useEffect, useRef, useState } from 'react';

import { api, type AppRule, type AppWatcherStatus, type Profile } from '../api/client';

export default function Settings() {
  const [status, setStatus] = useState<AppWatcherStatus | null>(null);
  const [rules, setRules] = useState<AppRule[]>([]);
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [exeName, setExeName] = useState('');
  const [profileId, setProfileId] = useState<number | ''>('');
  const [error, setError] = useState<string | null>(null);

  const refreshRules = async () => {
    const res = await api.getAppRules();
    if (res.ok && res.data) setRules(res.data);
    else setError(res.error ?? `Kurallar okunamadı (HTTP ${res.status})`);
  };

  const refreshStatus = async () => {
    const res = await api.getAppWatcherStatus();
    if (res.ok && res.data) setStatus(res.data);
  };

  // Açılışta kurallar + profiller + durum
  useEffect(() => {
    refreshRules();
    refreshStatus();
    api.getProfiles().then((res) => {
      if (res.ok && res.data) setProfiles(res.data);
    });
  }, []);

  // Mevcut ön plan exe'sini canlı tut
  const statusRef = useRef(refreshStatus);
  statusRef.current = refreshStatus;
  useEffect(() => {
    const t = setInterval(() => statusRef.current(), 2000);
    return () => clearInterval(t);
  }, []);

  const profileName = (id: number) => profiles.find((p) => p.id === id)?.name ?? `#${id}`;

  const addRule = async () => {
    if (!exeName.trim() || profileId === '') return;
    const res = await api.createAppRule(exeName.trim(), Number(profileId));
    if (res.ok) {
      setExeName('');
      setProfileId('');
      await refreshRules();
    } else {
      setError(res.error ?? `Kural eklenemedi (HTTP ${res.status})`);
    }
  };

  const removeRule = async (id: number) => {
    const res = await api.deleteAppRule(id);
    if (res.ok) setRules((rs) => rs.filter((r) => r.id !== id));
    else setError(res.error ?? `Silinemedi (HTTP ${res.status})`);
  };

  const available = status?.available ?? true;

  return (
    <div className="max-w-3xl">
      <h2 className="text-2xl font-semibold mb-6">Ayarlar</h2>

      <section>
        <h3 className="text-lg font-medium mb-1">Otomatik Profil Değiştirme</h3>
        <p className="text-sm text-gray-500 mb-4">
          Bir uygulama ön plana geçtiğinde seçili profili otomatik etkinleştir.
        </p>

        {!available && (
          <div className="mb-4 rounded-md bg-amber-500/10 border border-amber-500/30 p-3 text-sm text-amber-300">
            psutil/pywin32 yüklü değil — otomatik profil değiştirme devre dışı.
          </div>
        )}

        {/* Mevcut ön plan uygulaması */}
        <div className="mb-5 flex items-center gap-3 text-sm">
          <span className="text-gray-400">Şu an ön planda:</span>
          <span className="font-mono text-accent">{status?.current_exe ?? '—'}</span>
          {status?.current_exe && (
            <button
              onClick={() => setExeName(status.current_exe!)}
              className="text-xs px-2 py-1 rounded bg-white/5 hover:bg-white/10 transition-colors"
            >
              Forma ekle
            </button>
          )}
        </div>

        {error && (
          <div className="mb-4 rounded-md bg-red-500/10 border border-red-500/30 p-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {/* Yeni kural ekle */}
        <div className="flex flex-wrap items-end gap-3 mb-6">
          <div>
            <label className="block text-xs text-gray-400 mb-1">Uygulama (exe)</label>
            <input
              value={exeName}
              onChange={(e) => setExeName(e.target.value)}
              placeholder="ör. chrome.exe"
              className="bg-surface border border-white/10 rounded-md px-3 py-2 text-sm w-48"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Profil</label>
            <select
              value={profileId}
              onChange={(e) => setProfileId(e.target.value ? Number(e.target.value) : '')}
              className="bg-surface border border-white/10 rounded-md px-3 py-2 text-sm w-48"
            >
              <option value="">Profil seç…</option>
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={addRule}
            disabled={!exeName.trim() || profileId === ''}
            className="px-4 py-2 rounded-md bg-accent/15 text-accent text-sm hover:bg-accent/25 disabled:opacity-40 transition-colors"
          >
            Kural Ekle
          </button>
        </div>

        {/* Kural listesi */}
        {rules.length === 0 ? (
          <p className="text-gray-500 text-sm">Henüz kural yok.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {rules.map((r) => (
              <li
                key={r.id}
                className="flex items-center justify-between bg-surface border border-white/5 rounded-lg px-4 py-3 text-sm"
              >
                <div className="flex items-center gap-2">
                  <span className="font-mono">{r.exe_name}</span>
                  <span className="text-gray-500">→</span>
                  <span className="text-accent">{profileName(r.profile_id)}</span>
                </div>
                <button
                  onClick={() => removeRule(r.id)}
                  className="text-xs px-3 py-1.5 rounded bg-red-500/10 text-red-300 hover:bg-red-500/20 transition-colors"
                >
                  Sil
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
