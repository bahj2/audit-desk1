# VoxiDub Colab GPU Helper

Offload the slow Demucs vocal-separation step to a free Colab T4 GPU.

## Setup (one time, ~5 minutes)

1. **Sign up for ngrok** (free, no credit card) → https://dashboard.ngrok.com/signup
   - Copy your auth token from https://dashboard.ngrok.com/get-started/your-authtoken

2. **Open the notebook in Colab**
   - Upload `voxidub_gpu.ipynb` to https://colab.research.google.com → File → Upload notebook
   - **Runtime → Change runtime type → GPU (T4)**
   - Paste your ngrok auth token into the first code cell
   - **Runtime → Run all** (Ctrl/Cmd + F9)
   - Wait ~90s for dependencies + model download

3. **Copy the printed URL**
   ```
   ======================================================================
   VoxiDub GPU helper URL:
     https://xxxxxx.ngrok-free.app
   ======================================================================
   ```

4. **Paste into VoxiDub backend `.env`**
   ```
   COLAB_GPU_URL=https://xxxxxx.ngrok-free.app
   COLAB_GPU_SECRET=voxidub-change-me-random-secret
   ```
   Then restart the backend:
   ```
   sudo supervisorctl restart backend
   ```

5. **Verify**
   ```
   curl https://<your-emergent-url>/api/colab-status
   ```
   Should return `{"connected": true, "device": "cuda", "gpu": "Tesla T4"}`.

That's it — every Combine after that uses Colab GPU for Demucs (~8× faster).

## Daily use

- **Open the Colab tab** before you start dubbing. Run all cells. Copy URL.
- **Update `COLAB_GPU_URL`** in `.env` only if ngrok gives you a new URL (free ngrok URLs change every session unless you upgrade).
- **Close the tab** when done. Backend automatically falls back to local CPU Demucs.

## Tips

- **Free Colab limits**: T4 GPU for ~12h/day, 90-min idle timeout. Keep the tab active during a Combine.
- **Static URL**: a paid ngrok plan ($8/mo) gives you a fixed URL so you don't have to update `.env` each time.
- **No data sent without VoxCPM/Whisper**: only the raw audio for bg-music extraction is sent to Colab. Your videos / projects stay on Emergent.
- **Stuck on Colab disconnect?** Backend auto-falls back to CPU Demucs — no data loss, just slower.
