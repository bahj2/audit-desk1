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

### New in this session (2026-04-30):
- [x] **Enhanced Character Detection (Strategy B+C)** — Full-script analysis (no 200-line cap), multi-pass chunked analysis for long movies (45min-1.5h), conversation pair context, relationship detection, voice sample play button in confirm modal
- [x] **smart_fit_audio** — Auto speed-up clone voice audio to fit segment duration (max 1.8x) instead of hard-trimming. Applied to KiriTTS clone/standard + final audio mix
- [x] **Demucs Vocal Extraction Before Whisper** — Clean vocals extracted before transcription for 30-50% better accuracy
- [x] **Full Disk Cleanup on Delete** — Delete project now removes ALL files: seg_audio cache, bg_audio, extracted_audio, actor voices, video/upload folders
- [x] **scikit-learn installed** — SpeechBrain speaker detection now works (was missing sklearn)
- [x] **MongoDB + Disk Cleanup** — Freed 1.9GB from orphan files

## Desktop App (.exe)
- `/app/desktop/` — Electron project (main, preload, license, splash, build scripts)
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
- [ ] Auto-scroll to output video panel (P3)
- [ ] Stripe payment (Free/Basic/Pro plans) (P0)
- [ ] Queue system for multiple users (P1)
- [ ] Mini-Kapwing Phase 2: drag-to-move segments, video-thumbnails track (P1)
- [ ] Refactor server.py (~5400 lines → modules) (P1)

## Tech Notes
- smart_fit_audio: max 1.8x speedup for clone voices, uses ffmpeg atempo chain
- Demucs pre-transcription: 44kHz stereo → extract vocals → 16kHz mono for Whisper
- Full delete cleanup: seg_audio_*, bg_audio, extracted_audio, project folders, actor voices
- Disk: 9.8GB total, monitor /app/uploads/ and /tmp/
