"""VoxCPM2 TTS Server — Self-hosted on GPU
FastAPI server that exposes VoxCPM2 for TTS + voice cloning.
Deploy on Azure NC4as T4 v3 or any NVIDIA GPU machine.

Endpoints:
  POST /generate      — Generate speech (text + optional ref audio)
  POST /clone-preview — Clone voice preview (upload ref audio)
  GET  /health        — Health check
"""

import os, io, uuid, tempfile, logging
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
import soundfile as sf

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voxcpm-server")

app = FastAPI(title="VoxCPM2 TTS Server")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Load model once at startup
_model = None

def get_model():
    global _model
    if _model is None:
        from voxcpm import VoxCPM
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading VoxCPM2 on {device}...")
        _model = VoxCPM.from_pretrained("openbmb/VoxCPM2", device=device)
        logger.info("VoxCPM2 model loaded!")
    return _model


@app.on_event("startup")
async def startup():
    get_model()


@app.get("/health")
async def health():
    import torch
    return {
        "status": "ok",
        "model": "VoxCPM2",
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


@app.post("/generate")
async def generate_speech(
    text: str = Form(...),
    control_instruction: str = Form(""),
    cfg_value: float = Form(2.0),
    reference_audio: UploadFile = File(None),
):
    """Generate speech. Optionally clone from reference audio."""
    model = get_model()
    
    ref_path = None
    if reference_audio and reference_audio.filename:
        ref_path = os.path.join(tempfile.gettempdir(), f"ref_{uuid.uuid4().hex[:8]}.wav")
        data = await reference_audio.read()
        with open(ref_path, "wb") as f:
            f.write(data)
    
    try:
        kwargs = {"text": text, "cfg_value": cfg_value}
        if control_instruction:
            kwargs["instruction"] = control_instruction
        if ref_path:
            kwargs["reference_wav_path"] = ref_path
        
        wav = model.generate(**kwargs)
        
        # Save to buffer as WAV
        buf = io.BytesIO()
        sample_rate = getattr(model, 'sample_rate', None) or getattr(model.tts_model, 'sample_rate', 48000)
        sf.write(buf, wav, sample_rate, format='WAV')
        buf.seek(0)
        
        logger.info(f"Generated {len(wav)} samples for: {text[:50]}...")
        return Response(content=buf.read(), media_type="audio/wav")
    
    finally:
        if ref_path and os.path.exists(ref_path):
            os.unlink(ref_path)


@app.post("/clone-preview")
async def clone_preview(
    text: str = Form("សួស្តី! នេះជាសំឡេង clone សាកល្បង។"),
    control_instruction: str = Form(""),
    cfg_value: float = Form(2.0),
    reference_audio: UploadFile = File(...),
):
    """Preview voice cloning with uploaded reference audio."""
    return await generate_speech(
        text=text,
        control_instruction=control_instruction,
        cfg_value=cfg_value,
        reference_audio=reference_audio,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8090)
