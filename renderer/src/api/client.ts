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

export const api = {
  getStatus: () => request<{ status: string; version: string; device_count: number }>('/status'),
  getDevices: () => request<DeviceInfo[]>('/devices'),
};
