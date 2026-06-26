"""
Google Cloud Storage backend (S3-compatible / HMAC keys) for VoxiDub.

Why HMAC + boto3 instead of the google-cloud-storage SDK + JSON key?
  The user's GCP org enforces `iam.disableServiceAccountKeyCreation`, which blocks
  service-account JSON keys. GCS exposes an S3-compatible "interoperability" API
  that authenticates with HMAC access-key/secret pairs, which ARE allowed. boto3
  (already a dependency) talks to it via endpoint_url=https://storage.googleapis.com.

IMPORTANT: newer botocore (>=1.36) adds AWS integrity checksums by default
  (x-amz-checksum-*), which GCS's S3 API rejects with SignatureDoesNotMatch.
  We disable them with request/response checksum = "when_required".

All functions are best-effort / fail-safe: if GCS is not configured they no-op so
the app keeps working on local disk exactly as before.
"""
import os
import logging

logger = logging.getLogger(__name__)

_BUCKET = os.environ.get("GCS_BUCKET", "").strip()
_ACCESS = os.environ.get("GCS_ACCESS_KEY", "").strip()
_SECRET = os.environ.get("GCS_SECRET_KEY", "").strip()
_ENDPOINT = os.environ.get("GCS_ENDPOINT", "https://storage.googleapis.com").strip()
_ENABLED_FLAG = os.environ.get("GCS_ENABLED", "").strip().lower() in ("1", "true", "yes", "on")

# Default signed-URL lifetime (seconds). Browser preview/seek happens within this.
SIGNED_URL_TTL = int(os.environ.get("GCS_SIGNED_URL_TTL", "3600"))

_client = None
_init_error = None


def _build_client():
    global _client, _init_error
    if _client is not None or _init_error is not None:
        return _client
    try:
        import boto3
        from botocore.client import Config
        _client = boto3.client(
            "s3",
            region_name="auto",
            endpoint_url=_ENDPOINT,
            aws_access_key_id=_ACCESS,
            aws_secret_access_key=_SECRET,
            config=Config(
                signature_version="s3v4",
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                retries={"max_attempts": 3, "mode": "standard"},
            ),
        )
        logger.info(f"GCS storage enabled — bucket '{_BUCKET}' via {_ENDPOINT}")
    except Exception as e:
        _init_error = e
        logger.error(f"GCS client init failed: {e}")
        _client = None
    return _client


def gcs_enabled() -> bool:
    """True only when fully configured AND the client built successfully."""
    if not (_ENABLED_FLAG and _BUCKET and _ACCESS and _SECRET):
        return False
    return _build_client() is not None


def _key(path) -> str:
    """Normalize a stored path into a bucket object key (always relative)."""
    p = str(path).replace("\\", "/")
    base = "/app/uploads"
    if p.startswith(base):
        p = p[len(base):]
    return p.lstrip("/")


def upload_file(local_path: str, path: str) -> bool:
    """Upload a local file to the bucket at key=path. Returns True on success."""
    if not gcs_enabled():
        return False
    try:
        ctype = _guess_type(path)
        extra = {"ContentType": ctype} if ctype else {}
        _client.upload_file(str(local_path), _BUCKET, _key(path), ExtraArgs=extra or None)
        return True
    except Exception as e:
        logger.error(f"GCS upload_file failed for {path}: {e}")
        return False


def upload_bytes(data: bytes, path: str, content_type: str = None) -> bool:
    """Upload raw bytes to the bucket at key=path. Returns True on success."""
    if not gcs_enabled():
        return False
    try:
        kwargs = {"Bucket": _BUCKET, "Key": _key(path), "Body": data}
        ct = content_type or _guess_type(path)
        if ct:
            kwargs["ContentType"] = ct
        _client.put_object(**kwargs)
        return True
    except Exception as e:
        logger.error(f"GCS upload_bytes failed for {path}: {e}")
        return False


def download_to(path: str, local_path: str) -> bool:
    """Download object key=path into local_path. Returns True on success."""
    if not gcs_enabled():
        return False
    try:
        from pathlib import Path
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        _client.download_file(_BUCKET, _key(path), str(local_path))
        return True
    except Exception as e:
        # Not-found is an expected, quiet case.
        logger.info(f"GCS download_to miss for {path}: {e}")
        return False


def exists(path: str) -> bool:
    if not gcs_enabled():
        return False
    try:
        _client.head_object(Bucket=_BUCKET, Key=_key(path))
        return True
    except Exception:
        return False


def delete(path: str) -> bool:
    if not gcs_enabled():
        return False
    try:
        _client.delete_object(Bucket=_BUCKET, Key=_key(path))
        return True
    except Exception as e:
        logger.error(f"GCS delete failed for {path}: {e}")
        return False


def signed_url(path: str, ttl: int = None) -> str:
    """V4-style presigned GET URL. Supports HTTP Range so <video> can seek."""
    if not gcs_enabled():
        return ""
    try:
        return _client.generate_presigned_url(
            "get_object",
            Params={"Bucket": _BUCKET, "Key": _key(path)},
            ExpiresIn=ttl or SIGNED_URL_TTL,
        )
    except Exception as e:
        logger.error(f"GCS signed_url failed for {path}: {e}")
        return ""


def _guess_type(path: str) -> str:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return {
        "mp4": "video/mp4", "mov": "video/quicktime", "avi": "video/x-msvideo",
        "webm": "video/webm", "mkv": "video/x-matroska", "flv": "video/x-flv",
        "mp3": "audio/mpeg", "wav": "audio/wav", "m4a": "audio/mp4",
        "aac": "audio/aac", "ogg": "audio/ogg", "flac": "audio/flac",
    }.get(ext, "")
