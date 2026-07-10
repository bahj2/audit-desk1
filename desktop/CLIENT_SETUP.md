# VoxiDub.AI — Client Setup Guide (.exe)

*Give this page to your clients together with the installer.*

## What the client needs (one-time, ~10 min)

| # | What | Cost |
|---|---|---|
| 1 | VoxiDub.AI-Setup.exe (you give them) | your license price |
| 2 | Their own **Google Gemini API key** | Free tier available; paid = pay-as-you-go to Google |
| 3 | Their own **Google account** for Colab GPU | Free (Colab free tier) |
| 4 | Their own free **ngrok account** (for the Colab URL) | Free |

## Client installation steps

### 1. Install the app
Double-click `VoxiDub.AI-Setup.exe` → installs to Program Files → desktop shortcut.

### 2. Activate license
Open the app → enter the license key you sold them.

### 3. Enter their Gemini API key (pays Google, not you)
- The app opens the **"Your API Keys"** screen automatically on first run
  (or click **API Keys** in the top bar).
- Client goes to **https://aistudio.google.com/apikey** → "Create API key" → copy.
- Paste into the app → **Save & Restart Engine**.
- This key powers all AI translation/analysis. Free tier works (Gemini Flash);
  a paid key unlocks Gemini Pro quality.

### 4. Connect their Colab GPU (free, pays nobody)
- The app shows the **"Connect your GPU"** screen.
- Click **Download Colab notebook** → open in **their** Google Colab.
- Follow the in-app help: paste their free ngrok token + static domain in cell 1.
- **Runtime → Run all** → copy the printed URL + secret into the app → **Test connection** → Save.
- This runs vocal removal, speaker detection and VoxCPM2 voice cloning on
  their own free GPU.

### 5. Done — upload a video and dub!

## What runs where (client machine view)

| Step | Runs on | Client cost |
|---|---|---|
| Transcription (Whisper) | Client's PC (CPU) | free |
| Translation (Gemini) | Google API — client's key | free tier / pay-as-you-go |
| Character/role analysis | Google API — client's key (Claude requests auto-reroute to Gemini) | same key |
| Vocal removal (Demucs) | Client's Colab GPU | free |
| Speaker detection (pyannote) | Client's Colab GPU | free |
| Voice cloning (VoxCPM2) | Client's Colab GPU | free |
| Edge TTS (322 voices) | Microsoft free endpoint | free |

## For YOU (the seller) — building the installer

On your Windows PC:
```powershell
cd desktop
build-win.bat
```
The build now **compiles the backend to .pyc bytecode and deletes the .py
source** — clients cannot read your Python code in the install folder.
Important: bundle the same Python minor version (e.g. 3.11) you build with,
because .pyc bytecode is version-locked.

Your API keys are NEVER shipped — `.env` is excluded from the build and each
client enters their own keys in the app.
