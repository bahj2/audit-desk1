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
        # /separate, /diarize — minimal 200 so nothing crashes if called.
        self._ok_json({"ok": True, "turns": [], "seconds": 0})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Mock GPU /health server listening on 127.0.0.1:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
