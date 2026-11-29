"""
Tiny mock Colab-GPU helper for GPU-Gate testing. Serves GET /health -> 200 JSON
so the backend's _ping_colab() treats it as a LIVE GPU. Also answers POST
/separate and /diarize with 200 so any accidental offload doesn't 500.

Run in background before testing the 'liveGPU' user:
  python /app/scripts/mock_gpu_server.py &
Listens on 127.0.0.1:8799 (matches seed_gpu_gate_test.py).
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 8799


class Handler(BaseHTTPRequestHandler):
    def _ok_json(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/health"):
            self._ok_json({"ok": True, "device": "cuda", "gpu": "Mock Tesla T4"})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        # Consume the request body (multipart uploads) so the client doesn't choke.
        raw = b""
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                raw = self.rfile.read(length)
        except Exception:
            pass
        if self.path.startswith("/voxpocket"):
            # Record what the backend sent (form field names + whether a reference clip came)
            # so tests can check the Colab-first VoxPocket path, then return a valid WAV.
            try:
                import re
                names = sorted(set(re.findall(rb'name="([^"]+)"', raw)))
                with open("/tmp/mock_last_voxpocket.json", "w") as fh:
                    json.dump({"fields": [n.decode() for n in names],
                               "has_reference": b'name="reference"' in raw,
                               "secret": self.headers.get("X-Voxidub-Secret") or ""}, fh)
            except Exception:
                pass
            import struct
            import math
            sr = 44100
            # Clip length: 1 s, or the seconds written in /tmp/mock_vp_seconds (lets
            # tests make a "too long" Khmer line to exercise fit-to-next-line).
            secs = 1.0
            try:
                with open("/tmp/mock_vp_seconds") as fh:
                    secs = max(0.2, min(30.0, float(fh.read().strip())))
            except Exception:
                pass
            n = int(sr * secs)
            # soft 220 Hz tone (not silence, so loudness normalisation behaves like speech)
            data = b"".join(struct.pack("<h", int(3000 * math.sin(2 * math.pi * 220 * k / sr))) for k in range(n))
            hdr = (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
                   struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) +
                   b"data" + struct.pack("<I", len(data)))
            body = hdr + data
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Voxidub-Seconds", "0.1")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/voxcpm"):
            # Return a valid ~1s silent 16-bit mono WAV (RIFF) like the real VoxCPM2 endpoint.
            import struct
            sr, n = 16000, 16000
            data = b"\x00\x00" * n
            hdr = (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
                   struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) +
                   b"data" + struct.pack("<I", len(data)))
            body = hdr + data
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Voxidub-Seconds", "0.1")
            self.send_header("X-Voxidub-Device", "cuda")
            self.end_headers()
            self.wfile.write(body)
            return
        # /separate, /diarize — minimal 200 so nothing crashes if called.
        self._ok_json({"ok": True, "turns": [], "seconds": 0, "engine": "mock", "mode": "exclusive"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Mock GPU /health server listening on 127.0.0.1:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
