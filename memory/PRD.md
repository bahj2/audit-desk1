# VoxiDub - PRD

## Problem Statement
Build a video/audio dubbing platform with AI transcription, translation, TTS voices, subtitle editing, AI vocal removal, standalone video/audio tools, and desktop .exe app. Khmer is a first-class language; editor UX follows Kapwing-style canvas editing.

## Architecture
- Frontend: React + Tailwind + wavesurfer.js (canvas timeline) | Backend: FastAPI | Database: MongoDB | Storage: Local
- Auth: Email/Password + Google OAuth
- Desktop: Electron + Python backend

## Completed Features
- [x] Video/audio upload and processing
- [x] Whisper transcription + GPT-5.2 translation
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
- [x] **Mini-Kapwing Editor Phase 1** — WaveformTimeline (wavesurfer.js), SegmentPropertiesPanel, live subtitle overlay, split-at-playhead (2026-04-21)
- [x] **VAD Snap-to-Voice** — ffmpeg silencedetect-based endpoint + "Snap to voice" button that adjusts segment boundaries to where original voice actually speaks (2026-04-22)
- [x] **Per-segment Speed slider + fit/density indicator** — chars/sec meter with Good/Tight/Overflow coloring; debounced PATCH persistence (2026-04-22)
- [x] **Drag-and-drop audio onto waveform segment** — live highlight + direct upload to that segment (2026-04-22)
- [x] **Fix dead `run_demucs_chunked` reference** in /api/tools/voice-replace (2026-04-22)
- [x] Audio-only projects can now use WaveformTimeline + Snap-to-Voice (previously gated to video only) (2026-04-22)
- [x] **Smart per-segment cache invalidation** — editing text/style/speed on ONE segment clears only that segment's `audio_path`; other segments keep their cache, so "Generate Audio" only re-synthesizes the edited one (saves Gemini/Kiri quota) (2026-04-23)
- [x] **Canvas speed is authoritative (no more auto-compress)** — replaced `fit_audio_to_duration`'s auto speed-up with trim-only; Kiri clone/standard voices now apply user's per-segment canvas speed via ffmpeg atempo; overflow audio is trimmed, not speed-changed (2026-04-23)
- [x] **Remove age-implying "Boy/Girl" labels → neutral "Male/Female"** — voice detection used to tag speakers as "Student (Girl)" / "Tutor (Boy)"; now "(Male)/(Female)" throughout backend + frontend. Migrated 3 existing projects in MongoDB (2026-04-23)
- [x] **🎭 AI character-name detection (script-based, no TMDB/face-recognition)** — Gemini reads the translated dialogue and infers each speaker's character name from address cues ("Tony, watch out!" → next speaker = Tony). New endpoints `/api/projects/{id}/detect-character-names` + `/apply-character-names`. Confirm modal in Editor lets users edit names + Khmer transliteration before applying. Works for any movie (Hollywood, Khmer, Chinese drama) without external database (2026-04-23)
- [x] **🔀 Script-based speaker splitting** — voice-diarization sometimes merges same-gender characters into one speaker (Emperor + Minister both male). New endpoints `/split-speakers-by-script` + `/apply-speaker-split` ask Gemini to detect distinct characters within each cluster using dialogue content (royal vs humble register, topic, address forms) and create separate actor entries. Tested end-to-end: SPEAKER_01 with mixed Emperor/Du Qingheng lines → split into 2 actors with correct per-segment reassignment (2026-04-23)

## Desktop App (.exe)
- `/app/desktop/` — Electron project (main, preload, license, splash, build scripts)
- License API: POST /api/license/check, /activate, /generate

## Upcoming Tasks
- [ ] Stripe payment (Free/Basic/Pro plans) (P0)
- [ ] Usage limits per plan (P0)
- [ ] Queue system for multiple users (P1)

## Future Tasks
- [ ] Mini-Kapwing Phase 2: drag-to-move segments, video-thumbnails track, Ctrl+F find/replace (P1)
- [ ] Install `transformers` + `sklearn` lazily on first use (P2, disk-space saver)
- [ ] Telegram bot integration (P1)
- [ ] Cloud APIs (Replicate) for heavy processing (P1)
- [ ] AI voice cloning — needs GPU (P2)
- [ ] Mobile-friendly layout (P2)
- [ ] Export different video quality (P2)
- [ ] Team workspace (P3)
- [ ] Refactor server.py (>3400 lines) into routes/services (P1)

## Tech Notes
- VAD endpoints: `POST /api/projects/{id}/detect-voice-boundaries`, `POST /api/projects/{id}/snap-to-voice`
- Per-segment speed stored as `segment.speed` (0.5–2.0, default 1.0); read by `/regenerate-segment/{idx}`
- `extract_background_audio()` is the authoritative demucs function — do not re-add `run_demucs_chunked`
- Disk usage at 6.9GB/9.8GB as of 2026-04-22 — keep an eye on /app

## Tests
- `backend/tests/test_vad_and_speed.py` — 9 unit tests (VAD helpers, trim_to_duration, apply_canvas_speed)
- `backend/tests/test_iteration15_vad_speed_dragdrop.py` — 9 integration tests
- All 18 pass as of 2026-04-23
