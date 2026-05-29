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

export const api = {
  getStatus: () => request<{ status: string; version: string; device_count: number }>('/status'),
  getDevices: () => request<DeviceInfo[]>('/devices'),

  // Profiller — opsiyonel deviceId ile filtrele
  getProfiles: (deviceId?: string) =>
    request<Profile[]>(`/profiles${deviceId ? `?device_id=${encodeURIComponent(deviceId)}` : ''}`),
  getProfile: (id: number) => request<Profile>(`/profiles/${id}`),
  createProfile: (name: string, deviceId: string) =>
    request<Profile>('/profiles', { method: 'POST', body: { name, device_id: deviceId } }),
  deleteProfile: (id: number) => request<null>(`/profiles/${id}`, { method: 'DELETE' }),
  activateProfile: (id: number) => request<Profile>(`/profiles/${id}/activate`, { method: 'PUT' }),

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
};
