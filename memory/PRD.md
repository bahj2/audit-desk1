# VoxiDub - PRD

## Problem Statement
Build a video/audio dubbing platform with AI transcription, translation, TTS voices, subtitle editing, AI vocal removal, standalone video/audio tools, and desktop .exe app. Khmer is a first-class language; editor UX follows Kapwing-style canvas editing.

## Architecture
- Frontend: React + Tailwind + wavesurfer.js (canvas timeline) | Backend: FastAPI | Database: MongoDB | Storage: Local
- Auth: Email/Password + Google OAuth
- Desktop: Electron + Python backend

## Completed Features
- [x] Video/audio upload and processing
- [x] Whisper transcription + Gemini 3.1 Pro translation
- [x] Edge TTS: Piseth (male) + Sreymom (female) — default auto-process
- [x] Meta MMS Khmer TTS: Normal speed (1.0)
- [x] 322 Edge TTS voices across 75 languages
- [x] Voice preview + search in all tools
- [x] SpeechBrain ECAPA-TDNN speaker diarization
- [x] Autocorrelation F0 pitch gender detection
- [x] Demucs AI vocal removal (chunked)
- [x] 9 Standalone Tools
- [x] Professional Tools page with drag & drop UI
- [x] VoxiDub.AI logo (round icon + name) in all navbars
- [x] No "free" text anywhere (paid product)
- [x] 10-minute video upload limit + 500MB size limit
- [x] Auto-delete projects after 6 hours
- [x] License key system API (generate/check/activate)
- [x] Desktop app structure (Electron + build scripts)
- [x] Mini-Kapwing Editor Phase 1 — WaveformTimeline, SegmentPropertiesPanel, live subtitle overlay, split-at-playhead
- [x] VAD Snap-to-Voice
- [x] Per-segment Speed slider + fit/density indicator
- [x] Drag-and-drop audio onto waveform segment
- [x] Smart per-segment cache invalidation
- [x] Canvas speed is authoritative (no more auto-compress)
- [x] AI character-name detection (script-based)
- [x] Script-based speaker splitting
- [x] Hybrid LLM Pipeline: Gemini 3.1 Pro (Translation) + Claude Sonnet 4.6 (Analysis)
- [x] KiriTTS Auto-Resume (JWT reconnect)
- [x] 404 Auto-Redirect + Self-Healing missing video files

### Session 2026-04-30:
- [x] **Enhanced Character Detection (Strategy B+C)** — Full-script analysis (no 200-line cap), multi-pass chunked analysis for long movies, conversation pair context, relationship detection, voice sample play button
- [x] **smart_fit_audio** — Auto speed-up clone voice audio to fit segment duration (max 1.8x) instead of hard-trimming
- [x] **Demucs Vocal Extraction Before Whisper** — Clean vocals extracted before transcription for 30-50% better accuracy
- [x] **Full Disk Cleanup on Delete**
- [x] **scikit-learn installed**

### Session 2026-02 (HuggingFace VoxCPM):
- [x] HuggingFace token integrated, fixed `.env` line break formatting bug
- [x] VoxCPM2 primary space `openbmb/VoxCPM-Demo` and alternate `Kremon96/VoxCPM2` integrated
- [x] Khmer-specific routing → hard-routed to `Kremon96/VoxCPM2` to preserve daily ZeroGPU quota
- [x] Replaced Edge TTS fallback with reference-audio fallback when VoxCPM fails
- [x] Async polling endpoints (`/regenerate-segment-async`, `/regenerate-job/{job_id}`) to bypass K8s 60s ingress timeout
- [x] Reference audio auto-extraction with FFmpeg afftdn denoising, band-pass filter, loudnorm
- [x] Actor cards display correct dynamic provider badges (Clone, Kiri Clone, Gemini, etc.) + "Refresh Clone" button
- [x] **2026-02 — 1-click Combine Clone + BG Music + Video** — New `combineCloneBgVideo()` orchestrator with persistent 3-step progress overlay (Mix → Render → Finalize), idempotent audio-mix detection, auto-scroll & auto-play dubbed video, 502/timeout-resilient polling

### Session 2026-05-28 (Combine Flow Hang Fix):
- [x] **Root-caused "Step 1/3 Mixing cloned voices + background music" 5+ minute hang** — `synthesize_gemini_tts` used a non-existent model id (`gemini-3.1-flash-tts-preview`) which caused the SDK to retry up to 10× silently with no timeout
- [x] **Switched Gemini TTS model** → `gemini-2.5-flash-preview-tts` (verified 1.5–3s response)
- [x] **Async-native Gemini client** — replaced blocking `client.models.generate_content` with `client.aio.models.generate_content` + `asyncio.wait_for(timeout=90s)` so a stalled API call cannot freeze the FastAPI event loop
- [x] **"Say: " prefix for non-Latin TTS** — Khmer/Thai/Lao text was being misread as instruction prompts (400 INVALID_ARGUMENT). Now auto-prefixed unless caller already provided a `[tags]` or `Say:` prompt
- [x] **`/api/edge-voices` 500 cleared** — was transient (pre `edge_tts` install)
- [x] **End-to-end Combine verified** on `proj_89cf12cd19e5` — 10 segments, 3 VoxCPM actors → dubbed video rendered (8.3MB, 59.6s) in ~3.5min
- [x] **Removed Piseth/Sreymom (Edge TTS Khmer voices) from UI** — Tools page TTS dropdowns now show Meta AI MMS Khmer (Male/Female) by default + 320 voices for other languages; Editor gender-switch fallbacks now use `mms_khmer` / `mms_khmer_f` instead of `dara`/`sophea`. Voice cloning is VoxCPM-only.
- [x] **Auto-process now stops at Translate (skips audio generation)** — `/api/projects/{id}/auto-process` runs Detect → Translate → auto-assigns every detected actor to VoxCPM clone (with auto-extracted reference clip) and stops at `status=translated`. User clicks **Combine** when ready to render with VoxCPM. Button relabelled `Auto Process (Detect → Translate)`. Frontend polling now waits for `translated` instead of `audio_ready`.
- [x] **Colab GPU offload for Demucs** — created `/app/colab/voxidub_gpu.ipynb` (FastAPI + Demucs on Colab T4, exposed via ngrok). Backend `extract_background_audio()` tries `COLAB_GPU_URL/separate` first → falls back to local CPU on any error. New `/api/colab-status` endpoint shows connection state. Setup docs in `/app/colab/README.md`. Drop-in: setting `COLAB_GPU_URL` in `.env` makes Demucs ~8× faster (60s audio: 50s CPU → 6s GPU).

### Session 2026-05-31:
- [x] **VoxCPM cloning simplified to ONE backend** — `synthesize_voxcpm()` now uses ONLY `openbmb/VoxCPM-Demo` (HF ZeroGPU) for ALL languages incl. Khmer. Removed self-hosted server path (`VOXCPM_SERVER_URL`, was down) and `Kremon96/VoxCPM2` fallback. Verified end-to-end on a 10:45 / 6-speaker Khmer dub (54 batch TTS + many regens, 0 failures, 0 quota errors).
- [x] **Pre-transcription Demucs now offloads to Colab GPU** — `extract_vocals_for_transcription()` POSTs to `COLAB_GPU_URL/separate?stem=vocals&sr=16000` first, falls back to local CPU. Guarded by `X-Voxidub-Stem: vocals` response header so an OLD (un-redeployed) Colab can't feed background audio to Whisper. Cuts the ~10-min CPU vocal-extraction step to ~1 min. **REQUIRES re-running the updated `/app/colab/voxidub_gpu.ipynb` on Colab** (now supports `stem` + `sr` params, backward-compatible default = no_vocals/24000).
- [x] **pyannote.audio 4.0.4 speaker diarization (strong/accurate)** — new `detect_speakers()` wrapper uses `pyannote/speaker-diarization-community-1` (self-contained gated model, user Sambath1222 accepted) as PRIMARY, with automatic fallback to SpeechBrain ECAPA. New helpers: `get_pyannote_pipeline()`, `detect_speakers_pyannote()`, `assign_gender_by_pitch()` (shared F0 gender). Call site in transcribe flow switched from `detect_speakers_audio` → `detect_speakers`. Notes: (1) pyannote 4.x needs torchcodec which can't load in this CPU pod (missing `libnppicc.so.13`) → we BYPASS it by feeding pyannote an in-memory `{"waveform","sample_rate"}` dict via soundfile; (2) telemetry off via `PYANNOTE_METRICS_ENABLED=false`; (3) community-1 returns `DiarizeOutput` → use `.speaker_diarization`. Verified: 60s clip → 2 speakers, correct gender, ~67s on CPU (≈1× realtime; accurate but slower than SpeechBrain — can offload to Colab GPU later for speed).
- [x] **pyannote diarization Colab GPU offload** — `detect_speakers_pyannote()` now tries `COLAB_GPU_URL/diarize` first (turns JSON), then local CPU pyannote, then SpeechBrain. New helpers `_diarize_turns_colab()` / `_diarize_turns_local()`. Colab `voxidub_gpu.ipynb` updated: HF_TOKEN cell, `pyannote.audio>=4.0` install, GPU pipeline preload, `/diarize` endpoint. ✅ VERIFIED end-to-end: backend → Colab GPU diarization in ~2.8s wall / 2.3s GPU (was ~67s on CPU = ~23× faster). Note: uvicorn.run() in the Colab launch cell blocks the kernel, so the /diarize route must exist BEFORE that cell runs (added a consolidated restart cell). Old Colab → 404 → safe CPU fallback.


### Session 2026-06-01 (Restore + Colab keep-alive):
- [x] **Restored project after fresh-container reset** — recreated missing `backend/.env` (all keys) + `frontend/.env`, verified ML stack, services back up.
- [x] **Re-processed stuck project `proj_829ccf99d2f2`** end-to-end (Chinese→Khmer, 15 segs, 2 VoxCPM clones, bg-music mix) → final dubbed MP4 rendered (status `completed`).
- [x] **Colab GPU keep-alive** — new `colab_keepalive_loop()` pings `COLAB_GPU_URL/health` every 60s (env `COLAB_KEEPALIVE_SECONDS`) so the free Colab kernel never goes idle. Removes the ~100s cold-start: verified warm `/separate` dropped from **104s → 3.6s** (GPU itself is only 0.8s). State exposed via `/api/colab-status` → `keepalive`.
- Note: Colab `/separate?stem=vocals` still falls back to CPU because the *running* Colab is an older notebook (no `X-Voxidub-Stem` header) — user should re-run the updated `/app/colab/voxidub_gpu.ipynb`.
- [x] **Lip-sync (Wav2Lip on Colab GPU)** — regenerated `/app/colab/voxidub_gpu.ipynb` to add Wav2Lip setup + `/lipsync` endpoint (alongside `/separate`+`/diarize`, one GPU/one tunnel). Backend `POST /api/projects/{id}/lipsync` sends original video + dubbed audio → Colab Wav2Lip → saves `lipsync_video_path` (separate `lipsync_status` field, doesn't touch main `status`). Frontend Editor: pink "👄 Lip-Sync" button after Combine (shows when `dubbed_video_path` exists) + `lipSync()` poller. Verified: 400 validation + graceful `lipsync_status=error` on failure. **Requires user to re-run the updated notebook** (running Colab is still the old one).

## Desktop App (.exe) — root cause: `merge_whisper_segments` glued adjacent Whisper lines speaker-BLIND (gap<0.5 & len<40), so quick 2-person exchanges collapsed into one segment → one actor. New flow: diarize FIRST (`get_diarization_turns`), assign each raw line its dominant speaker, then merge ONLY same-speaker neighbours (`merge_whisper_segments_speaker_aware` / `build_segments_speaker_aware`). Falls back to old speaker-blind path + SpeechBrain if diarization unavailable. Unit-verified: a 2-speaker exchange now yields 2 segments/2 voices instead of 1. Applies to NEW transcriptions; existing projects must be re-transcribed. (Edge case: a single Whisper line containing 2 speakers needs word-level timestamps to split — manual split-at-playhead in Editor handles those.)
- [x] **Mini-Kapwing Phase 2 (canvas: faces + drag-to-move)** — Backend `GET /api/projects/{id}/filmstrip?count=N` → ffmpeg sprite of N evenly-spaced frames (tile=Nx1, 64px tall), cached on disk, auth via `?auth=`. WaveformTimeline: video **face filmstrip** track above the waveform, scroll-synced (`ws.on('scroll')` + `fillParent:false`), red playhead marker; segment regions now `drag:true` (drag body to move, edges to resize); `region.on('update')` live-scrubs the `<video>` via `onSeek` so the user lines the voice up with the mouth. Editor passes `filmstripUrl`. Verified: filmstrip 200 (2880×64 JPEG), FE compiles/lints clean.

## Desktop App (.exe)
- `/app/desktop/` — Electron project
- License API: POST /api/license/check, /activate, /generate

## Upcoming Tasks
- [ ] KiriTTS Content Flagged Limits (Smart Fallback) (P0)
- [ ] Gemini Quota Exhaustion (429) fallback UX (P2)
- [ ] Perplexity AI evaluation (P2)
- [ ] KiriTTS Voice Engineering (Emotion/Tone) (P1)
- [ ] Expand Original Video Preview UI (P2)
- [ ] Khmer UI Labels for Canvas/Actors (P2)

## Future Tasks
- [ ] Auto-speed segment detection based on text length and duration (P1)
- [ ] Hybrid Vision + Voice Pipeline (Gemini Vision) (P2)
- [ ] Fish Audio / self-hosted XTTS-v2 (P2)
- [ ] Stripe payment (Free/Basic/Pro plans) (P0)
- [ ] Queue system for multiple users (P1)
- [ ] Mini-Kapwing Phase 2: drag-to-move segments, video-thumbnails track (P1)
- [ ] Refactor server.py (~6200 lines → modules) (P1)

## Tech Notes
- smart_fit_audio: max 1.8x speedup for clone voices, uses ffmpeg atempo chain
- Demucs pre-transcription: 44kHz stereo → extract vocals → 16kHz mono for Whisper
- Khmer text MUST hard-route to `Kremon96/VoxCPM2` (don't waste primary HF ZeroGPU quota)
- All HF inference >60s MUST use async polling endpoints (K8s ingress drops at 60s)
- Combine flow polls `audio_mix_dirty=false && dubbed_audio_path` as completion signal
