# VoxiDub - PRD

## Problem Statement
Build a video/audio dubbing platform with AI transcription, translation, TTS voices, subtitle editing, AI vocal removal, standalone video/audio tools, and desktop .exe app. Khmer is a first-class language; editor UX follows Kapwing-style canvas editing.

## Architecture
- Frontend: React + Tailwind + wavesurfer.js (canvas timeline) | Backend: FastAPI | Database: MongoDB | Storage: Local
- Auth: Email/Password + Google OAuth
- Desktop: Electron + Python backend
- GPU Offload: Colab notebook exposing /separate (Demucs), /diarize (pyannote), /lipsync (Wav2Lip)

## Completed Features (carry-over)
- Video/audio upload, Whisper transcription + Gemini 3.1 Pro translation, Edge TTS (322 voices/75 langs)
- Meta MMS Khmer TTS, VoxCPM voice cloning (HF ZeroGPU), Demucs vocal removal
- pyannote 4.0 speaker diarization + SpeechBrain fallback, autocorrelation F0 gender detection
- Mini-Kapwing Editor (waveform, segments, drag/resize, split-at-playhead, face filmstrip)
- Hybrid LLM Pipeline (Gemini 3.1 Pro + Claude Sonnet 4.6), 1-click Combine (Clone+BG+Video)
- Lip-Sync (Wav2Lip on Colab GPU), Auto-process stops at Translate, Colab keep-alive loop
- Desktop app structure (Electron), License key API, 10-min/500MB upload limits, 6h auto-delete

### Session 2026-06-13 (Restore after fresh-container reset + Remove Wav2Lip):
- [x] **Recreated missing `backend/.env`** with user-provided keys (EMERGENT_LLM_KEY, ELEVENLABS, GOOGLE_CLOUD_API_KEY, CAMB, GOOGLE_TTS, GOOGLE_CLOUD_TTS, GEMINI_TTS, TELEGRAM_BOT_TOKEN, HF_TOKEN, COLAB_GPU_URL, GPU_HELPER_URL, COLAB_GPU_SECRET, USE_LOCAL_WHISPER/TRANSLATE, WHISPER_MODEL_SIZE=large-v3-turbo).
- [x] **Recreated `frontend/.env`** with new preview URL `https://check-this-25.preview.emergentagent.com`.
- [x] **Services back up** — `GET /api/` → `{"message":"VoxiDub API"}`; frontend landing page renders.
- [x] **HF token verified loaded**; SpeechBrain ECAPA loaded successfully.
- [x] **Removed Wav2Lip / Lip-Sync feature end-to-end** — final output is now "Combine Clone Voice + Background Music + Video" only.
    - Backend: removed `_call_colab_lipsync()` helper + `POST /api/projects/{id}/lipsync` endpoint + `lipsync_video_path` from delete-cleanup paths.
    - Frontend (`Editor.jsx`): removed `lipSync()` orchestrator (poller/toasts/error handling) + the pink "👄 Lip-Sync (mouth follows Khmer)" button under Combine. Combine remains the final action.
    - Colab notebook (`/app/colab/voxidub_gpu.ipynb`): removed Wav2Lip setup cell (clone Rudrabha/Wav2Lip, librosa patch, checkpoint downloads) + `/lipsync` FastAPI endpoint. Notebook header and `print('FastAPI app ready …')` updated. Endpoints now: `/health`, `/separate`, `/diarize`.
    - User needs to re-run the updated notebook to pick up the slimmer GPU helper.

### Session 2026-06-21 (Restore after fresh-container reset — "check this project"):
- [x] Diagnosed: backend STOPPED + frontend FATAL caused by MISSING `.env` files (lost on container reset; both gitignored). Stale frontend log showed an `onAfterSetupMiddleware` webpack error but that was from a previous state — installed webpack-dev-server is 4.15.2 (compatible).
- [x] Recreated `backend/.env` with MONGO_URL=mongodb://localhost:27017, DB_NAME=test_database, EMERGENT_LLM_KEY (fetched via Emergent universal key → translation pipeline works).
- [x] Recreated `frontend/.env` with REACT_APP_BACKEND_URL=https://check-this-25.preview.emergentagent.com.
- [x] Services back up — `GET /api/` → {"message":"VoxiDub API"}; SpeechBrain ECAPA loaded; frontend compiles + landing page renders (HTTP 200).
- [ ] AWAITING USER: secret keys lost on reset and NOT restored yet — GEMINI_TTS_API_KEY, GOOGLE_CLOUD_TTS_API_KEY, HF_TOKEN, VOXCPM_SERVER_URL, COLAB_GPU_URL/COLAB_GPU_SECRET. Auth (email/pwd + Emergent Google OAuth) works without keys.

### Session 2026-06-21 (Colab notebook ngrok fix):
- [x] Verified Cell 5 (/separate FastAPI logic) is CORRECT — reproduced its exact code path locally on demucs 4.0.1 / torch 2.11 / numpy 2.4, ran clean (no bug). pyannote 4.0 `token=` param in Cell 4 also confirmed correct.
- [x] Root-caused GPU helper "DOWN (404)": Cell 6 used `ngrok.connect(8000,'http')` (RANDOM url) while backend .env points to fixed `denial-freckled-punk.ngrok-free.dev`.
- [x] Patched `colab/voxidub_gpu.ipynb`: added `NGROK_DOMAIN` config var (Cell 1) + Cell 6 now binds `ngrok.connect(8000, domain=NGROK_DOMAIN)` with safe fallback to random URL. User must re-run notebook (Runtime > Run all) to bring GPU helper up at the static domain.
- [x] BULLETPROOFED Cell 5: removed `from scipy.signal import resample` (the exact line in user's traceback) and replaced resample with torch `F.interpolate` — so Cell 5 imports/runs even if numpy/scipy is still mismatched. Verified end-to-end locally (demucs.apply does NOT pull scipy; torch resample 48k->44.1k OK; /separate output correct). Notebook saved + valid (nbformat 4, 7 cells) for user download.

## Upcoming Tasks
- [x] GPU offload RESTORED & VERIFIED — user re-ran patched notebook; helper live at static domain https://denial-freckled-punk.ngrok-free.dev on Tesla T4 (cuda:true). Backend keep-alive flipped DOWN(404) -> WARM. /health auth (X-Voxidub-Secret) works. Demucs vocal-removal + pyannote diarize now run on GPU instead of CPU.
- [ ] User to re-launch Colab notebook to restore GPU offload (Demucs/pyannote/Wav2Lip) — without it, those steps fall back to CPU.
- [ ] KiriTTS Content Flagged Limits (Smart Fallback) (P0)
- [ ] Gemini Quota Exhaustion (429) fallback UX (P2)
- [ ] KiriTTS Voice Engineering (Emotion/Tone) (P1)
- [ ] Expand Original Video Preview UI (P2)
- [ ] Khmer UI Labels for Canvas/Actors (P2)
- [ ] Perplexity AI evaluation (P2)

## Future Tasks
- [x] Auto-Sync Timing ("fit dub to original") DONE — opt-in. Backend POST /api/projects/{id}/auto-sync-timing measures each translated line's natural length via free Edge TTS, computes per-segment speed to fit its slot (gap to next line), snaps to 0.1 steps, clamps [min..max] (1.0..1.8 default), writes seg["speed"], sets audio_mix_dirty. Non-destructive (fills the existing editable speed dropdown). Frontend: sky-blue button above Generate Audio + fixed speed-dropdown display bug (fmtSpeed + 0.1-step options). Backend tested 6/6 by testing agent; frontend self-verified via screenshot (long Khmer line -> 1.8x). Test fixtures: scripts/seed_autosync_test.py (session test_session_autosync_001, project proj-autosync-001).
- [ ] Auto-speed segment detection based on text length and duration (P1)
- [ ] Hybrid Vision + Voice Pipeline (Gemini Vision) (P2)
