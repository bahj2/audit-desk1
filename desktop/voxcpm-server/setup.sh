#!/bin/bash
# VoxCPM2 GPU Server — One-Click Setup for Azure NC4as T4 v3
# Run: chmod +x setup.sh && ./setup.sh

set -e

echo "=== VoxCPM2 Server Setup ==="

# Install system deps
sudo apt-get update -qq
sudo apt-get install -y -qq python3-pip python3-venv ffmpeg git

# Install NVIDIA drivers (if not present)
if ! command -v nvidia-smi &> /dev/null; then
    echo "Installing NVIDIA drivers..."
    sudo apt-get install -y -qq nvidia-driver-535
    echo "⚠️ Reboot required after driver install: sudo reboot"
    echo "Then re-run this script."
    exit 1
fi

echo "GPU detected:"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

# Create venv
python3 -m venv /opt/voxcpm-server/venv
source /opt/voxcpm-server/venv/bin/activate

# Install PyTorch + VoxCPM
pip install --upgrade pip
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install voxcpm fastapi uvicorn python-multipart soundfile

# Download model (first run)
python3 -c "
from voxcpm import VoxCPM
print('Downloading VoxCPM2 model...')
model = VoxCPM.from_pretrained('openbmb/VoxCPM2', device='cuda')
print('Model downloaded and loaded!')
"

# Copy server file
cp voxcpm_server.py /opt/voxcpm-server/

# Create systemd service
sudo tee /etc/systemd/system/voxcpm.service > /dev/null << 'SERVICE'
[Unit]
Description=VoxCPM2 TTS Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/voxcpm-server
ExecStart=/opt/voxcpm-server/venv/bin/uvicorn voxcpm_server:app --host 0.0.0.0 --port 8090 --workers 1
Restart=always
RestartSec=5
Environment=CUDA_VISIBLE_DEVICES=0

[Install]
WantedBy=multi-user.target
SERVICE

sudo systemctl daemon-reload
sudo systemctl enable voxcpm
sudo systemctl start voxcpm

echo ""
echo "=== VoxCPM2 Server Ready! ==="
echo "URL: http://$(curl -s ifconfig.me):8090"
echo "Health: http://$(curl -s ifconfig.me):8090/health"
echo ""
echo "Add to VoxiDub .env:"
echo "VOXCPM_SERVER_URL=http://$(curl -s ifconfig.me):8090"
echo ""
echo "⚠️ Open port 8090 in Azure NSG (Network Security Group)"
