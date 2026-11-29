"""
Emergent managed object storage backend for VoxiDub (same interface as gcs_storage).

Durable cloud copy of every upload / dub / clip. Local disk stays the working cache
(ffmpeg/pydub need real files); this module copies files up and pulls them back.
No delete API and no signed URLs on this storage: delete() is a no-op (the DB is the
source of truth) and signed_url() returns "" so callers stream through the backend.
All functions are fail-safe: they log and return False instead of raising.
"""
import os
import time
import logging
import threading
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

_PREFIX = "voxidub"           # every object key lives under the app name
_storage_key = None
_lock = threading.Lock()
_last_init_fail = 0.0
_last_force_init = 0.0


def _storage_url() -> str:
    # `or`, not a default: the platform sets this to "" when it has no value.
    base = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
    return base.rstrip("/") + "/objstore/api/v1/storage"


def _emergent_key() -> str:
    return (os.environ.get("EMERGENT_LLM_KEY") or "").strip()


def init_storage(force: bool = False):
    """Mint (once) and cache the session storage key. Returns it, or None on failure."""
    global _storage_key, _last_init_fail
    with _lock:
        if _storage_key and not force:
            return _storage_key
        if not force and time.time() - _last_init_fail < 60:
            return None      # don't hammer /init after a failure
        try:
            resp = requests.post(f"{_storage_url()}/init", json={"emergent_key": _emergent_key()}, timeout=30)
            resp.raise_for_status()
            _storage_key = resp.json()["storage_key"]
            logger.info("Emergent object storage ready")
            return _storage_key
        except Exception as e:
            _last_init_fail = time.time()
            logger.error(f"Emergent storage init failed: {e}")
            return None


def enabled() -> bool:
    return bool(_emergent_key()) and init_storage() is not None


def _key(path) -> str:
    p = str(path).replace("\\", "/")
    if p.startswith("/app/uploads"):
        p = p[len("/app/uploads"):]
    p = p.lstrip("/")
    return p if p.startswith(_PREFIX + "/") else f"{_PREFIX}/_root/{p}"


def _request(method: str, path: str, **kw):
    """One storage call; on an unknown/expired storage key (404) re-mint once and retry."""
    global _last_force_init
    key = init_storage()
    if not key:
        return None
    url = f"{_storage_url()}/objects/{_key(path)}"
    headers = dict(kw.pop("headers", {}) or {})
    body = kw.pop("data", None)
    headers["X-Storage-Key"] = key
    resp = requests.request(method, url, headers=headers, data=body, **kw)
    if resp.status_code == 404 and time.time() - _last_force_init > 60:
        _last_force_init = time.time()
        new_key = init_storage(force=True)
        if new_key and new_key != key:
            resp.close()
            if hasattr(body, "seek"):
                body.seek(0)
            headers["X-Storage-Key"] = new_key
            resp = requests.request(method, url, headers=headers, data=body, **kw)
    return resp


def upload_bytes(data: bytes, path: str, content_type: str = None) -> bool:
    try:
        resp = _request("PUT", path, data=data, timeout=(30, 300),
                        headers={"Content-Type": content_type or _guess_type(path) or "application/octet-stream"})
        if resp is None:
            return False
        if resp.status_code >= 300:
            logger.error(f"Emergent storage upload failed for {path}: HTTP {resp.status_code} {resp.text[:150]}")
            return False
        return True
    except Exception as e:
        logger.error(f"Emergent storage upload failed for {path}: {e}")
        return False


def upload_file(local_path: str, path: str) -> bool:
    """Stream a local file up (never loads a 500 MB video into memory)."""
    try:
        with open(local_path, "rb") as fh:
            resp = _request("PUT", path, data=fh, timeout=(30, 900),
                            headers={"Content-Type": _guess_type(path) or "application/octet-stream"})
        if resp is None:
            return False
        if resp.status_code >= 300:
            logger.error(f"Emergent storage upload_file failed for {path}: HTTP {resp.status_code} {resp.text[:150]}")
            return False
        return True
    except Exception as e:
        logger.error(f"Emergent storage upload_file failed for {path}: {e}")
        return False


def download_to(path: str, local_path: str) -> bool:
    """Stream the object into local_path (via a temp file, so a cut download never
    leaves a half file that looks complete)."""
    tmp = f"{local_path}.part"
    try:
        resp = _request("GET", path, stream=True, timeout=(30, 300))
        if resp is None:
            return False
        if resp.status_code != 200:
            resp.close()
            logger.info(f"Emergent storage miss for {path}: HTTP {resp.status_code}")
            return False
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
        os.replace(tmp, local_path)
        return True
    except Exception as e:
        logger.warning(f"Emergent storage download failed for {path}: {e}")
        try:
            os.unlink(tmp)
        except Exception:
            pass
        return False


def exists(path: str) -> bool:
    """No HEAD on this API: open a streamed GET and close it after the status line."""
    try:
        resp = _request("GET", path, stream=True, timeout=(15, 30))
        if resp is None:
            return False
        ok = resp.status_code == 200
        resp.close()
        return ok
    except Exception:
        return False


def delete(path: str) -> bool:
    return False   # storage has no delete API — DB references are the source of truth


def signed_url(path: str, ttl: int = None) -> str:
    return ""      # no presigned URLs — files are streamed through the backend


def _guess_type(path: str) -> str:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return {
        "mp4": "video/mp4", "mov": "video/quicktime", "avi": "video/x-msvideo",
        "webm": "video/webm", "mkv": "video/x-matroska", "flv": "video/x-flv",
        "mp3": "audio/mpeg", "wav": "audio/wav", "m4a": "audio/mp4",
        "aac": "audio/aac", "ogg": "audio/ogg", "flac": "audio/flac",
        "srt": "text/plain", "json": "application/json",
    }.get(ext, "")
