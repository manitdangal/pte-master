// PTE Master desktop app: starts the local scoring server + local AI, then opens the practice window.
const { app, BrowserWindow, session, dialog, shell } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const http = require("http");
const fs = require("fs");

const ROOT = path.resolve(__dirname, "..");
const PORT = 8765;
const URL = `http://127.0.0.1:${PORT}/`;
let server = null, win = null, splash = null;

function ping(url, timeout = 1500) {
  return new Promise(res => {
    const req = http.get(url, r => { r.resume(); res(r.statusCode < 500); });
    req.on("error", () => res(false)); req.setTimeout(timeout, () => { req.destroy(); res(false); });
  });
}
async function waitFor(url, ms) { const end = Date.now() + ms; while (Date.now() < end) { if (await ping(url)) return true; await new Promise(r => setTimeout(r, 500)); } return false; }

function findPython() {
  const cands = [process.env.PTE_PYTHON, path.join(ROOT, "python", "python.exe"), "C:\\Python314\\python.exe", path.join(process.env.LOCALAPPDATA || "", "Programs\\Python\\Python314\\python.exe"), "python"];
  return cands.find(c => c && (c === "python" || fs.existsSync(c)));
}

async function startOllama() {
  if (await ping("http://127.0.0.1:11434/api/version")) return;
  const exe = path.join(process.env.LOCALAPPDATA || "", "Programs\\Ollama\\ollama.exe");
  if (fs.existsSync(exe)) {
    const p = spawn(exe, ["serve"], { detached: true, stdio: "ignore", windowsHide: true });
    p.unref();
  }
}

async function startServer() {
  if (await ping(URL + "api/status")) return true; // already running
  const log = fs.openSync(path.join(ROOT, "data", "server.log"), "a");
  server = spawn(findPython(), [path.join(ROOT, "backend", "server.py")], { cwd: ROOT, stdio: ["ignore", log, log], windowsHide: true });
  server.on("exit", code => { server = null; });
  return waitFor(URL + "api/status", 60000);
}

async function createWindows() {
  fs.mkdirSync(path.join(ROOT, "data"), { recursive: true });
  splash = new BrowserWindow({ width: 420, height: 220, frame: false, resizable: false, alwaysOnTop: true, backgroundColor: "#13233d" });
  splash.loadURL("data:text/html," + encodeURIComponent(`<body style="margin:0;font-family:Segoe UI;background:#13233d;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh">
    <h2 style="margin:0 0 8px">PTE Master</h2><div style="color:#9fb3d1">Starting the speech checker and AI examiner…</div></body>`));

  // microphone permission for our local page
  session.defaultSession.setPermissionRequestHandler((wc, perm, cb) => cb(["media", "audioCapture", "microphone"].includes(perm)));
  session.defaultSession.setPermissionCheckHandler((wc, perm) => ["media", "audioCapture", "microphone"].includes(perm));

  startOllama();
  const ok = await startServer();
  win = new BrowserWindow({ width: 1360, height: 900, minWidth: 1000, minHeight: 700, show: false, title: "PTE Master", autoHideMenuBar: true,
    icon: path.join(__dirname, "icon.png"), webPreferences: { contextIsolation: true } });
  win.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  if (!ok) {
    const setup = path.join(ROOT, "installer", "setup_models.ps1");
    const r = await dialog.showMessageBox({ type: "error", title: "PTE Master", buttons: ["Run setup now", "Close"], defaultId: 0,
      message: "The speech checker did not start.",
      detail: "Setup may not have finished downloading the models. Click 'Run setup now' to download what is missing (needs internet). Details are in data\\server.log." });
    if (r.response === 0 && fs.existsSync(setup)) {
      spawn("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", setup], { detached: true, stdio: "ignore" }).unref();
    }
    if (splash) { splash.close(); splash = null; }
    app.quit(); return;
  }
  await win.loadURL(URL);
  win.once("ready-to-show", () => {});
  win.maximize(); win.show(); if (splash) { splash.close(); splash = null; }
}

app.whenReady().then(createWindows);
app.on("window-all-closed", () => { if (server) { try { server.kill(); } catch (e) { } } app.quit(); });
app.on("before-quit", () => { if (server) { try { server.kill(); } catch (e) { } } });
