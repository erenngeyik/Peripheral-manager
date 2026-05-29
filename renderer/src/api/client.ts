// Python backend'e HTTP istekleri — preload köprüsü (window.api) üzerinden.
// Tarayıcı/dev ortamında window.api yoksa doğrudan fetch'e düşer.
import type { ApiResponse } from '../vite-env';

const FALLBACK_BASE = 'http://127.0.0.1:7842';

async function request<T = unknown>(
  endpoint: string,
  options: { method?: 'GET' | 'POST' | 'PUT' | 'DELETE'; body?: unknown } = {},
): Promise<ApiResponse<T>> {
  // Electron içindeyken güvenli köprüyü kullan
  if (typeof window !== 'undefined' && window.api) {
    return window.api.request<T>(endpoint, options);
  }

  // Saf tarayıcı dev modu (Electron olmadan vite) için doğrudan fetch
  try {
    const init: RequestInit = {
      method: options.method ?? 'GET',
      headers: { 'Content-Type': 'application/json' },
    };
    if (options.body !== undefined) init.body = JSON.stringify(options.body);
    const res = await fetch(`${FALLBACK_BASE}${endpoint}`, init);
    const text = await res.text();
    const data = text ? (JSON.parse(text) as T) : undefined;
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    return { ok: false, status: 0, error: (err as Error).message };
  }
}

// --- Cihaz API'leri --------------------------------------------------------

export interface DeviceInfo {
  id: string;
  name: string;
  manufacturer: string;
  type: 'mouse' | 'keyboard' | 'headset' | 'unknown';
  vendor_id: number;
  product_id: number;
  path: string;
  led_count: number;
  buttons: string[];
  connected: boolean;
  schema_id?: string;
}

// --- Profil API'leri -------------------------------------------------------

export interface Profile {
  id: number;
  name: string;
  device_id: string;
  is_active: boolean;
  created_at: string | null;
}

// --- Cihaz şeması (tuş haritası) -------------------------------------------

export interface SchemaKey {
  code: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface DeviceSchema {
  schema_id: string;
  name: string;
  type: string;
  led_count: number;
  keys: SchemaKey[];
}

// --- RGB efektleri ---------------------------------------------------------

// Tek bir efekt parametresinin şeması (UI form üretimi için)
export interface EffectParam {
  name: string;
  type: 'color' | 'range';
  default: number | number[];
  min?: number;
  max?: number;
}

export interface RGBEffect {
  name: string;
  params: EffectParam[];
}

// --- Makrolar --------------------------------------------------------------

export interface MacroEvent {
  type: 'key_down' | 'key_up' | 'mouse_down' | 'mouse_up';
  value: string;
  delay_ms: number;
}

export interface Macro {
  id: number;
  name: string;
  profile_id: number | null;
  loop: boolean;
  events: MacroEvent[];
}

export interface MacroStatus {
  available: boolean;
  recording: boolean;
  playing: boolean;
  focused: boolean;
  event_count: number;
}

// --- Tuş yeniden atama -----------------------------------------------------

export interface RemapState {
  available: boolean;
  // şema tuş kodu -> makro_id
  table: Record<string, number>;
}

// --- Otomatik profil (AppWatcher) ------------------------------------------

export interface AppRule {
  id: number;
  exe_name: string;
  profile_id: number;
}

export interface AppWatcherStatus {
  available: boolean;
  running: boolean;
  current_exe: string | null;
}

// Cihaz firmware/donanım bilgisi
export interface FirmwareInfo {
  device_id: string;
  hardware_version: string | null;
  firmware_version: string | null;
  manufacturer: string;
  product: string;
  serial_number: string;
  queryable: boolean;
}

export const api = {
  getStatus: () => request<{ status: string; version: string; device_count: number }>('/status'),
  getDevices: () => request<DeviceInfo[]>('/devices'),
  getFirmware: (deviceId: string) =>
    request<FirmwareInfo>(`/devices/${encodeURIComponent(deviceId)}/firmware`),

  // Profiller — opsiyonel deviceId ile filtrele
  getProfiles: (deviceId?: string) =>
    request<Profile[]>(`/profiles${deviceId ? `?device_id=${encodeURIComponent(deviceId)}` : ''}`),
  getProfile: (id: number) => request<Profile>(`/profiles/${id}`),
  createProfile: (name: string, deviceId: string) =>
    request<Profile>('/profiles', { method: 'POST', body: { name, device_id: deviceId } }),
  deleteProfile: (id: number) => request<null>(`/profiles/${id}`, { method: 'DELETE' }),
  activateProfile: (id: number) => request<Profile>(`/profiles/${id}/activate`, { method: 'PUT' }),
  // İçe/dışa aktarma (JSON)
  exportProfile: (id: number) => request<Record<string, unknown>>(`/profiles/${id}/export`),
  importProfile: (data: Record<string, unknown>) =>
    request<Profile>('/profiles/import', { method: 'POST', body: data }),

  // Cihaz şeması (tuş haritası koordinatları)
  getDeviceSchema: (schemaId: string) => request<DeviceSchema>(`/device-schemas/${schemaId}`),

  // RGB efektleri
  getRgbEffects: () => request<RGBEffect[]>('/rgb/effects'),
  applyRgb: (deviceId: string, effect: string, params: Record<string, unknown>) =>
    request<{ applied: boolean }>('/rgb/apply', {
      method: 'POST',
      body: { device_id: deviceId, effect, params },
    }),
  stopRgb: (deviceId: string) =>
    request<{ stopped: boolean }>(`/rgb/stop?device_id=${encodeURIComponent(deviceId)}`, {
      method: 'POST',
    }),

  // Makrolar
  getMacroStatus: () => request<MacroStatus>('/macros/status'),
  startRecording: () => request<{ recording: boolean }>('/macros/record/start', { method: 'POST' }),
  stopRecording: () =>
    request<{ recording: boolean; events: MacroEvent[] }>('/macros/record/stop', {
      method: 'POST',
    }),
  getMacros: () => request<Macro[]>('/macros'),
  createMacro: (name: string, events: MacroEvent[], loop: boolean, profileId: number | null = null) =>
    request<Macro>('/macros', {
      method: 'POST',
      body: { name, events, loop, profile_id: profileId },
    }),
  deleteMacro: (id: number) => request<null>(`/macros/${id}`, { method: 'DELETE' }),
  playMacro: (id: number) => request<{ playing: boolean }>(`/macros/${id}/play`, { method: 'POST' }),
  stopMacro: () => request<{ playing: boolean }>('/macros/stop', { method: 'POST' }),

  // Tuş yeniden atama (sistem geneli)
  getRemap: () => request<RemapState>('/remap'),
  setRemap: (table: Record<string, number>) =>
    request<RemapState>('/remap', { method: 'PUT', body: { table } }),

  // Otomatik profil (AppWatcher)
  getAppWatcherStatus: () => request<AppWatcherStatus>('/app-watcher/status'),
  getAppRules: () => request<AppRule[]>('/app-rules'),
  createAppRule: (exeName: string, profileId: number) =>
    request<AppRule>('/app-rules', {
      method: 'POST',
      body: { exe_name: exeName, profile_id: profileId },
    }),
  deleteAppRule: (id: number) => request<null>(`/app-rules/${id}`, { method: 'DELETE' }),
};
