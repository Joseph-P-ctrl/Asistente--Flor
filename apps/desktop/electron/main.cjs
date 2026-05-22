const { app, BrowserWindow, Menu, Tray, nativeImage, session } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const path = require("path");

const isDev = !app.isPackaged;
const backendHealthUrl = "http://127.0.0.1:8000/api/v1/health";
const backendCwd = path.resolve(__dirname, "../../backend");

let mainWindow = null;
let tray = null;
let isQuitting = false;
let backendProcess = null;
let backendStartedByApp = false;

function createTrayIcon() {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
      <rect x="10" y="12" width="44" height="30" rx="14" fill="#123f5f"/>
      <circle cx="24" cy="27" r="5" fill="#7af0ff"/>
      <circle cx="40" cy="27" r="5" fill="#7af0ff"/>
      <ellipse cx="32" cy="47" rx="12" ry="8" fill="#d8dde2"/>
    </svg>
  `;
  const data = `data:image/svg+xml;base64,${Buffer.from(svg).toString("base64")}`;
  return nativeImage.createFromDataURL(data);
}

function pingBackend(timeoutMs = 900) {
  return new Promise((resolve) => {
    const req = http.get(backendHealthUrl, (res) => {
      resolve(res.statusCode === 200);
      res.resume();
    });
    req.on("error", () => resolve(false));
    req.setTimeout(timeoutMs, () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function ensureBackendRunning() {
  const healthy = await pingBackend();
  if (healthy) {
    return;
  }
  if (!fs.existsSync(backendCwd)) {
    return;
  }

  const pythonCmd = process.platform === "win32" ? "python" : "python3";
  try {
    backendProcess = spawn(
      pythonCmd,
      ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
      {
        cwd: backendCwd,
        windowsHide: true,
        stdio: "ignore",
      }
    );
    backendStartedByApp = true;
    backendProcess.on("exit", () => {
      backendProcess = null;
    });
  } catch {
    backendProcess = null;
  }
}

function createWindow() {
  if (mainWindow) {
    mainWindow.show();
    mainWindow.focus();
    return;
  }

  mainWindow = new BrowserWindow({
    width: 460,
    height: 760,
    minWidth: 420,
    minHeight: 620,
    maxWidth: 560,
    alwaysOnTop: true,
    autoHideMenuBar: true,
    title: "Flor de Maria AI - Flotante",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs")
    }
  });

  mainWindow.setAlwaysOnTop(true, "floating");
  mainWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

  mainWindow.on("close", (event) => {
    if (isQuitting) {
      return;
    }
    event.preventDefault();
    mainWindow.hide();
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  if (isDev) {
    mainWindow.loadURL("http://localhost:5173");
  } else {
    mainWindow.loadFile(path.join(__dirname, "../dist/index.html"));
  }
}

function createTray() {
  if (tray) {
    return;
  }
  tray = new Tray(createTrayIcon());
  tray.setToolTip("Flor de Maria AI");

  const menu = Menu.buildFromTemplate([
    {
      label: "Mostrar asistente",
      click: () => createWindow(),
    },
    {
      type: "separator",
    },
    {
      label: "Salir",
      click: () => {
        isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(menu);
  tray.on("double-click", () => {
    if (!mainWindow) {
      createWindow();
      return;
    }
    if (mainWindow.isVisible()) {
      mainWindow.hide();
    } else {
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

const hasSingleInstanceLock = app.requestSingleInstanceLock();
if (!hasSingleInstanceLock) {
  app.quit();
}

app.on("second-instance", () => {
  createWindow();
});

app.whenReady().then(async () => {
  session.defaultSession.setPermissionRequestHandler((_webContents, permission, callback) => {
    if (permission === "media" || permission === "audioCapture") {
      callback(true);
      return;
    }
    callback(false);
  });

  await ensureBackendRunning();
  createWindow();
  createTray();

  app.on("activate", () => {
    createWindow();
  });
});

app.on("before-quit", () => {
  isQuitting = true;
});

app.on("window-all-closed", () => {
  // Keep app resident in system tray.
});

app.on("will-quit", () => {
  if (backendStartedByApp && backendProcess && !backendProcess.killed) {
    backendProcess.kill();
  }
});
