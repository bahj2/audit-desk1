# 🚀 One-Click .EXE Installer — Build & Ship

## What you ship (1 file → 1 click → installed)

```
desktop\dist\VoxiDub.AI-Setup-1.0.0.exe    (~1.5 GB)
                ↓
   User double-clicks this ONE file
                ↓
   NSIS one-click installer (no prompts, no choices)
                ↓
   Installs to %LocalAppData%\Programs\VoxiDub.AI
                ↓
   Desktop shortcut + Start Menu entry created
                ↓
   Launches automatically
                ↓
   ✅ App opens — works offline, NOTHING else required
```

**End-user needs**: Windows 10/11 64-bit. That's it.

**NOT needed on the user's PC**:
- ❌ Python (bundled inside .exe)
- ❌ MongoDB (bundled inside .exe — runs on per-user data dir, no admin needed)
- ❌ FFmpeg (bundled inside .exe)
- ❌ Node.js
- ❌ Yarn / npm
- ❌ Git
- ❌ Visual C++ redist (statically linked)

---

## Build on your dev PC (one-time, ~20-30 min)

### Prerequisites on YOUR dev machine (NOT the user's):
- Windows 10/11 64-bit
- Node 18+ (`https://nodejs.org`)
- Yarn (`npm install -g yarn`)
- PowerShell 5.1+ (built into Windows)
- ~10 GB free disk space (for the runtimes cache)
- Internet (downloads Python + Mongo + FFmpeg portable binaries)

### Run the builder:

```powershell
cd C:\path\to\VoxiDub\desktop
powershell -ExecutionPolicy Bypass -File build-oneclick.ps1
```

### What it does (6 phases, progress shown live):

| Phase | What happens | Time |
|---|---|---|
| **1/6** | Downloads Python 3.11 embeddable + installs `requirements.txt` into it | ~10 min |
| **2/6** | Downloads MongoDB 7.0 portable Windows build | ~2 min |
| **3/6** | Downloads FFmpeg release-essentials | ~1 min |
| **4/6** | Builds React frontend (`yarn build`) into `desktop\build\` | ~2 min |
| **5/6** | Copies backend (strips `venv` / `__pycache__` / `.env`) into `desktop\backend\` | ~10 s |
| **6/6** | Electron Builder packages everything → `desktop\dist\VoxiDub.AI-Setup-1.0.0.exe` | ~3 min |

Downloaded runtimes are cached in `desktop\runtimes_cache\` — subsequent builds skip the download phase (~3 min total).

### Result

```
desktop\
├── dist\
│   └── VoxiDub.AI-Setup-1.0.0.exe   ← SHIP THIS ONE FILE
├── python\        (~250 MB — bundled Python + all deps)
├── mongodb\       (~250 MB — bundled MongoDB)
├── ffmpeg\        (~120 MB — bundled FFmpeg binaries)
├── backend\       (your FastAPI code, no .env)
└── build\         (compiled React frontend)
```

---

## How the .exe boots on the user's PC

1. User double-clicks `VoxiDub.AI-Setup-1.0.0.exe`.
2. NSIS extracts to `%LocalAppData%\Programs\VoxiDub.AI` (no UAC prompt, per-user install).
3. Desktop shortcut + Start Menu entry created.
4. App launches → Electron starts.
5. `main.js` boots in this order:
   - **MongoDB** (`mongodb\bin\mongod.exe --dbpath %APPDATA%\VoxiDub.AI\mongo-data --port 27017`)
   - **FastAPI backend** (`python\python.exe -m uvicorn server:app --port 8001`)
   - **Splash screen** while backend warms up
   - **Main window** loads the React UI from `build\index.html`
6. On close, Electron kills both mongod + uvicorn children cleanly.

---

## Adding the EMERGENT LLM key + HF token (one of two ways)

### Option A — bake it into the .exe (default for distribution)
Edit `desktop\backend\.env` BEFORE building. The build script strips `.env` from the output, so create a small `default.env`:

```powershell
# In desktop\build-oneclick.ps1, between phase 5 and 6, add:
@"
EMERGENT_LLM_KEY=sk-emergent-...
HF_TOKEN=hf_...
"@ | Out-File -Encoding utf8 "$backendOut\.env"
```

### Option B — user enters their own keys via Settings (recommended for paid users)
The Electron `Settings` modal already calls `ipcMain.handle("save-settings", …)` which writes to `electron-store`. Keys are stored per-user in `%APPDATA%\VoxiDub.AI\config.json` and injected into the backend's environment at startup (see `main.js` `startBackend()`).

---

## Sign the .exe (optional but recommended for distribution)

Windows SmartScreen will warn users about unsigned .exe files. To get rid of that:

1. Buy an OV or EV code signing certificate (~$200/yr, Sectigo / DigiCert)
2. Add to `package.json` → `build.win`:
   ```json
   "certificateFile": "path\\to\\cert.pfx",
   "certificatePassword": "..."
   ```
3. Rebuild. EV certs skip SmartScreen warning entirely.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Cannot find module 'electron-store'` | `cd desktop && yarn install` |
| Frontend build error: REACT_APP_BACKEND_URL undefined | The PS script sets it; on bash use `REACT_APP_BACKEND_URL=http://localhost:8001 yarn build` |
| MongoDB won't start (`Address in use`) | Already-running system MongoDB grabbed port 27017. Either stop it or change the port in `main.js` `startMongo()` |
| Backend logs `ModuleNotFoundError: No module named X` | Your `requirements.txt` is missing X. Add it, rerun phase 1 of the build |
| .exe too big (>2 GB) | Check `desktop\python\Lib\site-packages` for unused giants (e.g. `torch` CPU build is ~700 MB — fine, but `nvidia-cuda-*` packages can be 1 GB+ each; pin CPU-only versions in `requirements.txt`) |
