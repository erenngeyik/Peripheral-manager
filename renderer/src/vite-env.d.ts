// Vite ortam tipleri + preload üzerinden açılan window.api köprüsü tipi.
/// <reference types="vite/client" />

export interface ApiResponse<T = unknown> {
  ok: boolean;
  status: number;
  data?: T;
  error?: string;
}

interface ApiRequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  body?: unknown;
}

declare global {
  interface Window {
    api: {
      request: <T = unknown>(endpoint: string, options?: ApiRequestOptions) => Promise<ApiResponse<T>>;
    };
  }
}
