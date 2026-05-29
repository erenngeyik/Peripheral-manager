// Electron ana process — pencere oluşturma, Python servisini spawn etme, tray.
const { app, BrowserWindow, Tray, Menu, nativeImage } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');

const { registerIpcHandlers } = require('./ipc-handlers');

// Python servisi sabit port — mimari gereği 7842
const BACKEND_PORT = 7842;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;
const isDev = !app.isPackaged;

let mainWindow = null;
let tray = null;
let pyProcess = null;

// --- Python backend yönetimi ----------------------------------------------

function resolvePythonCommand() {
  // Dev'de venv yorumlayıcısını tercih et, yoksa sistem python'u
  const venvWin = path.join(__dirname, '..', 'backend', '.venv', 'Scripts', 'python.exe');
  const fs = require('fs');
  if (fs.existsSync(venvWin)) return venvWin;
  return process.platform === 'win32' ? 'python' : 'python3';
}

function startBackend() {
  // backend/run.py'yi ayrı süreç olarak başlat
  const backendDir = isDev
    ? path.join(__dirname, '..', 'backend')
    : path.join(process.resourcesPath, 'backend');

  const pythonCmd = resolvePythonCommand();
  pyProcess = spawn(pythonCmd, ['run.py'], {
    cwd: backendDir,
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  pyProcess.stdout.on('data', (d) => console.log(`[backend] ${d.toString().trim()}`));
  pyProcess.stderr.on('data', (d) => console.error(`[backend] ${d.toString().trim()}`));
  pyProcess.on('exit', (code) => console.log(`[backend] çıkış kodu ${code}`));
}

function waitForBackend(retries = 40) {
  // /status 200 dönene kadar bekle (spawn → uvicorn açılışı)
  return new Promise((resolve, reject) => {
    const attempt = (left) => {
      http
        .get(`${BACKEND_URL}/status`, (res) => {
          if (res.statusCode === 200) resolve();
          else retry(left);
        })
        .on('error', () => retry(left));
    };
    const retry = (left) => {
      if (left <= 0) return reject(new Error('Backend zaman aşımı'));
      setTimeout(() => attempt(left - 1), 250);
    };
    attempt(retries);
  });
}

// --- Pencere ve tray -------------------------------------------------------

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    backgroundColor: '#0f1115',
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  if (isDev) {
    // Vite dev sunucusu
    mainWindow.loadURL('http://localhost:5173');
  } else {
    mainWindow.loadFile(path.join(__dirname, '..', 'renderer', 'dist', 'index.html'));
  }

  mainWindow.once('ready-to-show', () => mainWindow.show());

  // Pencere odağını backend'e bildir — pynput dinleyici yalnızca odakken çalışır
  mainWindow.on('focus', () => reportFocus(true));
  mainWindow.on('blur', () => reportFocus(false));
  // Gizlenince de odak kaybı say (güvenli taraf)
  mainWindow.on('hide', () => reportFocus(false));

  // Pencere kapatılınca tray'e gizle (uygulama arka planda kalır)
  mainWindow.on('close', (e) => {
    if (!app.isQuitting) {
      e.preventDefault();
      mainWindow.hide();
    }
  });
}

function reportFocus(focused) {
  // Backend'e odak durumunu POST et (ulaşılamazsa sessizce geç)
  const body = JSON.stringify({ focused });
  fetch(`${BACKEND_URL}/input/focus`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body,
  }).catch(() => {});
}

function createTray() {
  // Boş ikon — gerçek ikon Faz 5 installer aşamasında eklenecek
  const icon = nativeImage.createEmpty();
  tray = new Tray(icon);
  tray.setToolTip('PeriphManager');
  const menu = Menu.buildFromTemplate([
    { label: 'Göster / Gizle', click: () => (mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show()) },
    { type: 'separator' },
    { label: 'Çıkış', click: () => { app.isQuitting = true; app.quit(); } },
  ]);
  tray.setContextMenu(menu);
  tray.on('click', () => mainWindow.show());
}

// --- Uygulama yaşam döngüsü ------------------------------------------------

app.whenReady().then(async () => {
  registerIpcHandlers(BACKEND_URL);
  startBackend();
  createWindow();
  createTray();
  try {
    await waitForBackend();
    console.log('[main] backend hazır');
  } catch (err) {
    console.error('[main] backend başlatılamadı:', err.message);
  }
});

app.on('window-all-closed', () => {
  // Tray'de kaldığı için macOS dışında da kapanmasın; çıkış tray'den
});

app.on('before-quit', () => {
  app.isQuitting = true;
  if (pyProcess) pyProcess.kill();
});
