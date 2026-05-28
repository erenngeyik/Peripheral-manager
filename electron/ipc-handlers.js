// Renderer → Python yönlendirme. window.api.request çağrılarını HTTP'ye çevirir.
const { ipcMain } = require('electron');

function registerIpcHandlers(backendUrl) {
  // Tek bir genel handler tüm REST isteklerini Python servisine iletir
  ipcMain.handle('api-request', async (_event, { endpoint, method = 'GET', body }) => {
    const url = `${backendUrl}${endpoint}`;
    const init = {
      method,
      headers: { 'Content-Type': 'application/json' },
    };
    if (body !== undefined) init.body = JSON.stringify(body);

    try {
      const res = await fetch(url, init);
      const text = await res.text();
      const data = text ? JSON.parse(text) : null;
      return { ok: res.ok, status: res.status, data };
    } catch (err) {
      // Backend henüz hazır değilse veya bağlantı koparsa
      return { ok: false, status: 0, error: err.message };
    }
  });
}

module.exports = { registerIpcHandlers };
