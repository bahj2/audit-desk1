"""
Durable cloud copy for VoxiDub media. Uses Google Cloud Storage when GCS_* is fully
configured, otherwise Emergent managed object storage. Same fail-safe interface as
gcs_storage: functions return False/"" instead of raising.
"""
import time

import gcs_storage
import emergent_storage

_exists_cache = {}   # path -> (bool, checked_at)


def _backend():
    if gcs_storage.gcs_enabled():
        return gcs_storage
    if emergent_storage.enabled():
        return emergent_storage
    return None


def enabled() -> bool:
    return _backend() is not None


def backend_name() -> str:
    b = _backend()
    return "gcs" if b is gcs_storage else ("emergent" if b is emergent_storage else "local")


def upload_bytes(data: bytes, path: str, content_type: str = None) -> bool:
    b = _backend()
    ok = bool(b) and b.upload_bytes(data, path, content_type)
    if ok:
        _exists_cache[path] = (True, time.time())
    return ok


def upload_file(local_path: str, path: str) -> bool:
    b = _backend()
    ok = bool(b) and b.upload_file(local_path, path)
    if ok:
        _exists_cache[path] = (True, time.time())
    return ok


def download_to(path: str, local_path: str) -> bool:
    b = _backend()
    return bool(b) and b.download_to(path, local_path)


def exists(path: str) -> bool:
    """Cached: hits stay valid 10 min, misses 1 min (project pages poll often)."""
    hit = _exists_cache.get(path)
    if hit and time.time() - hit[1] < (600 if hit[0] else 60):
        return hit[0]
    b = _backend()
    ok = bool(b) and b.exists(path)
    _exists_cache[path] = (ok, time.time())
    return ok


def delete(path: str) -> bool:
    _exists_cache.pop(path, None)
    b = _backend()
    return bool(b) and b.delete(path)


def signed_url(path: str, ttl: int = None) -> str:
    b = _backend()
    return b.signed_url(path, ttl) if b else ""
