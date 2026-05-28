// Güvenli IPC köprüsü — renderer yalnızca window.api.request'e erişir.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  // endpoint: "/devices", method: "GET" | "POST" ..., body: nesne
  request: (endpoint, options = {}) =>
    ipcRenderer.invoke('api-request', { endpoint, ...options }),
});
