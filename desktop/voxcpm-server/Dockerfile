FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y python3 python3-pip ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY voxcpm_server.py .

RUN pip3 install torch torchaudio --index-url https://download.pytorch.org/whl/cu121 && \
    pip3 install voxcpm fastapi uvicorn python-multipart soundfile

# Pre-download model
RUN python3 -c "from voxcpm import VoxCPM; VoxCPM.from_pretrained('openbmb/VoxCPM2', device='cpu')"

EXPOSE 8090
CMD ["uvicorn", "voxcpm_server:app", "--host", "0.0.0.0", "--port", "8090"]
