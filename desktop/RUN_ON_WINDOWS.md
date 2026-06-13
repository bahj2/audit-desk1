# VoxiDub.AI — Run on Your Windows PC (.exe build)

## What you get
- **100% local processing** — your videos never leave your PC
- **No paid TTS subscriptions** — ElevenLabs, CAMB, Kiri are REMOVED
- **Free providers only**: VoxCPM (HF), Edge TTS, Meta MMS Khmer, local Whisper
- **Optional**: Emergent LLM key for Gemini translation + Claude analysis

## 1. Install on Windows (one-time, ~15 min)

| What | Where | Notes |
|---|---|---|
| Node.js 18+ | https://nodejs.org | Add to PATH |
| Python 3.10+ | https://python.org | ✅ Check "Add to PATH" during install |
| MongoDB Community | https://mongodb.com/try/download/community | Start the service after install |
| Yarn | `npm install -g yarn` | |
| FFmpeg | https://ffmpeg.org/download.html | Add `ffmpeg/bin` to PATH |
| Git | https://git-scm.com | |

Verify in PowerShell:
```powershell
node --version  # v18+
python --version  # 3.10+
yarn --version
ffmpeg -version
mongo --version  # or `mongosh --version`
```

## 2. Get the code

```powershell
git clone https://github.com/sanvansambath222/DubbingOpensoure.git
cd DubbingOpensoure
```

## 3. Configure secrets

Create `backend\.env` with **only these keys** (no ElevenLabs/CAMB/Kiri):

```
MONGO_URL=mongodb://localhost:27017
DB_NAME=voxidub
CORS_ORIGINS=*
EMERGENT_LLM_KEY=sk-emergent-XXXXXXXXXXXX
HF_TOKEN=hf_XXXXXXXXXXXX
GEMINI_TTS_API_KEY=
GOOGLE_CLOUD_TTS_API_KEY=
COLAB_GPU_URL=
COLAB_GPU_SECRET=
USE_LOCAL_WHISPER=true
USE_LOCAL_TRANSLATE=true
WHISPER_MODEL_SIZE=large-v3-turbo
PYANNOTE_METRICS_ENABLED=false
```

And `frontend\.env`:
```
REACT_APP_BACKEND_URL=http://localhost:8001
WDS_SOCKET_PORT=3000
ENABLE_HEALTH_CHECK=false
```

## 4. Install Python deps

```powershell
cd backend
pip install -r requirements.txt
cd ..
```

## 5. Quick run (development mode, no .exe yet)

Open **3 terminals**:

```powershell
# Terminal 1 — MongoDB (skip if running as a Windows service)
mongod --dbpath C:\data\db

# Terminal 2 — Backend
cd backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# Terminal 3 — Frontend
cd frontend
yarn install
yarn start
```

Open http://localhost:3000 → log in → upload a video.

## 6. Build the .exe (distributable)

```powershell
cd desktop
build-win.bat
```

The build script:
1. Installs desktop dependencies (Electron)
2. Builds the React frontend → `desktop\build\`
3. Copies the FastAPI backend → `desktop\backend\`
4. Packages everything into `desktop\dist\VoxiDub.AI-Setup-1.0.0.exe`

→ Double-click the installer → installs to `C:\Program Files\VoxiDub.AI\` → desktop shortcut created.

## 7. Free vs Paid breakdown

| Component | Cost | Notes |
|---|---|---|
| VoxiDub (app code) | 🟢 FREE | open source |
| MongoDB local | 🟢 FREE | Community Edition |
| Whisper transcription | 🟢 FREE | Local, runs on CPU or GPU |
| Edge TTS (322 voices, 75 langs) | 🟢 FREE | Built into Windows |
| Meta MMS Khmer TTS | 🟢 FREE | Runs locally |
| VoxCPM voice cloning | 🟢 FREE (HF ZeroGPU, daily quota) | Bigger quota = HF Pro $9/mo |
| Demucs vocal removal | 🟢 FREE | Local CPU or free Colab GPU |
| pyannote speaker diarization | 🟢 FREE | Local CPU or free Colab GPU |
| Gemini translation | 🟡 Free via Emergent LLM key | Or direct Google API |
| Claude analysis | 🟡 Free via Emergent LLM key | Used for character detection |
| Gemini TTS | 🟡 Free via Emergent LLM key | Optional — Edge TTS works too |
| **ElevenLabs** | ❌ **REMOVED** | Not used |
| **CAMB** | ❌ **REMOVED** | Not used |
| **Kiri TTS** | ❌ **REMOVED** | Not used |

**Daily heavy use estimate**: $0 within free tiers; ~$19/mo if you upgrade HF Pro + Colab Pro for guaranteed GPU.

## Troubleshooting

| Problem | Fix |
|---|---|
| `MongoDB connection refused` | Start MongoDB: `net start MongoDB` or run `mongod` |
| `ffmpeg not found` | Add `C:\ffmpeg\bin` to PATH, restart terminal |
| `VoxCPM quota exhausted` | Wait ~24h or get HF Pro |
| Whisper slow | Install CUDA + PyTorch GPU build for 10× speedup |
| `.exe build fails on PyInstaller` | Run `pip install pyinstaller` first |
| Port 8001 in use | Change in `backend\.env` + `frontend\.env` |
