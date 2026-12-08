#!/usr/bin/env python3
"""PixGT / 流光AI Open API v1 zero-dependency CLI.

Pure Python 3.8+ standard library implementation.
API key is read exclusively from the PIXGT_API_KEY environment variable.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import hmac
import http.client
import json
import os
import random
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

__version__ = "1.0.0"

REGION_BASE_URLS: Dict[str, str] = {
    "cn": "https://api.pixgt.cn/open/v1",
    "global": "https://api.pixgt.com/open/v1",
}

PRODUCT_SUITE_MODULES: Tuple[str, ...] = (
    "main_image",
    "selling_points",
    "scene",
    "detail",
    "spec",
    "white_background",
    "features",
    "comparison",
)

PLATFORMS: Tuple[str, ...] = (
    "amazon",
    "taobao",
    "pinduoduo",
    "douyin",
    "jd",
    "temu",
    "shopee",
    "tiktok_shop",
    "shein",
    "aliexpress",
    "shopify",
    "ebay",
    "etsy",
    "lazada",
)

LANGUAGES: Tuple[str, ...] = (
    "en",
    "zh",
    "ja",
    "ru",
    "it",
    "fr",
    "es",
    "de",
    "ko",
    "th",
    "pt",
    "ms",
    "nl",
    "pl",
    "sv",
    "tr",
    "vi",
    "id",
)

VIDEO_MODES: Tuple[str, ...] = ("reference", "image_to_video", "first_last_frame")
VIDEO_ASPECT_RATIOS: Tuple[str, ...] = ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
VIDEO_RESOLUTIONS: Tuple[str, ...] = ("480p", "720p", "768p", "1080p", "2k")
IMAGE_TIERS: Tuple[str, ...] = ("auto", "1k", "2k", "4k")
COMPARISON_MODES: Tuple[str, ...] = ("ordinary", "before_after", "pain_point")
TERMINAL_STATUSES = frozenset({"succeeded", "partially_succeeded", "failed"})

ASSET_MAX_BYTES = 20 * 1024 * 1024
ALLOWED_ASSET_MIMES = frozenset({"image/png", "image/jpeg", "image/webp"})
ASSET_ID_RE = re.compile(r"^asset_[0-9A-HJKMNP-TV-Z]{26}$")
TASK_ID_RE = re.compile(r"^task_[0-9A-HJKMNP-TV-Z]{26}$")
RATIO_RE = re.compile(r"^(\d{1,2}):(\d{1,2})$")
EXACT_SIZE_RE = re.compile(r"^(\d{2,4})[xX](\d{2,4})$")
SPEC_SIZE_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)[xX](\d+(?:\.\d+)?)[xX](\d+(?:\.\d+)?)(?::(cm|mm|in))?\s*$"
)

KEY_PREFIX_RE = re.compile(r"^pixgt_(cn|gl)_(test_)?")

SECRET_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"pixgt_(cn|gl)_(?:test_)?[0-9a-fA-F]{12}[A-Za-z0-9_-]+"), "pixgt_***REDACTED***"),
    (re.compile(r"pgk_(live|test)_[0-9a-fA-F]{12}_[A-Za-z0-9_-]+"), "pgk_***REDACTED***"),
    (re.compile(r"whsec_[A-Za-z0-9_-]+"), "whsec_***REDACTED***"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1***REDACTED***"),
)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_PARTIAL = 3
# The task may exist (or was created) but its final outcome is not known locally:
# poll timeout, download failure, interrupted wait, or an uncertain submission.
# NEVER resubmit with a new Idempotency-Key in this case — follow the hint instead.
EXIT_PENDING = 4
EXIT_INTERRUPTED = 130

# Server returns 409 idempotency_in_progress when an earlier request with the same key is still
# running (legacy servers used idempotency_conflict with a "still being processed" message).
IDEMPOTENCY_IN_PROGRESS_RE = re.compile(r"still|in progress|处理中", re.IGNORECASE)
IDEMPOTENCY_IN_PROGRESS_POLL_SEC = 5.0
IDEMPOTENCY_IN_PROGRESS_MAX_POLLS = 36  # ~3 minutes


def redact_secrets(text: str) -> str:
    """Scrub API keys, webhook secrets, and Bearer tokens from output."""
    out = str(text)
    for pattern, replacement in SECRET_PATTERNS:
        out = pattern.sub(replacement, out)
    return out


def log_err(message: str) -> None:
    """Write human-readable progress messages to stderr so stdout stays clean."""
    sys.stderr.write(redact_secrets(message) + "\n")
    sys.stderr.flush()


class PixGTError(Exception):
    """Structured error raised by the CLI or returned by the API."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        code: Optional[str] = None,
        error_type: Optional[str] = None,
        param: Optional[str] = None,
        request_id: Optional[str] = None,
        retry_after: Optional[int] = None,
        hint: Optional[str] = None,
        exit_code: int = EXIT_ERROR,
        task_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> None:
        super().__init__(redact_secrets(message))
        self.message = redact_secrets(message)
        self.status_code = status_code
        self.code = code
        self.error_type = error_type
        self.param = param
        self.request_id = request_id
        self.retry_after = retry_after
        self.hint = redact_secrets(hint) if hint else None
        self.exit_code = exit_code
        self.task_id = task_id
        self.idempotency_key = idempotency_key

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"message": self.message}
        if self.status_code is not None:
            payload["status_code"] = self.status_code
        if self.code:
            payload["code"] = self.code
        if self.error_type:
            payload["type"] = self.error_type
        if self.param:
            payload["param"] = self.param
        if self.request_id:
            payload["request_id"] = self.request_id
        if self.retry_after is not None:
            payload["retry_after"] = self.retry_after
        if self.hint:
            payload["hint"] = self.hint
        if self.task_id:
            payload["task_id"] = self.task_id
        if self.idempotency_key:
            payload["idempotency_key"] = self.idempotency_key
        return {"error": payload}


def _after_creation_error(exc: PixGTError, task_id: str, *, out_dir: Optional[str] = None) -> PixGTError:
    """Re-label an error raised after a task already exists so callers never resubmit it."""
    exc.task_id = exc.task_id or task_id
    exc.exit_code = EXIT_PENDING
    out_flag = f" -o {out_dir}" if out_dir else ""
    exc.hint = (
        f"Task {task_id} was already created (points may be charged). Do NOT resubmit. "
        f"Resume with: pixgt.py task {task_id} --wait{out_flag}"
    )
    return exc


def _is_loopback_host(hostname: Optional[str]) -> bool:
    return hostname in {"127.0.0.1", "localhost", "::1"}


def validate_url_security(url: str, *, label: str = "URL") -> str:
    """Enforce HTTPS for all external URLs; permit HTTP only for local loopback tests."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme == "https" and parsed.hostname:
        return url
    if parsed.scheme == "http" and _is_loopback_host(parsed.hostname):
        return url
    raise PixGTError(
        f"{label} must use https:// (got: {parsed.scheme or 'invalid'}).",
        code="insecure_url",
        exit_code=EXIT_USAGE,
    )


def detect_key_meta(api_key: Optional[str]) -> Optional[Dict[str, str]]:
    """Detect region ('cn' | 'global') and env ('live' | 'test') from pixgt_<cn|gl>_[test_] prefix."""
    if not api_key:
        return None
    m = KEY_PREFIX_RE.match(api_key.strip())
    if not m:
        return None
    return {
        "region": "global" if m.group(1) == "gl" else "cn",
        "env": "test" if m.group(2) else "live",
    }


def resolve_base_url(
    region: Optional[str],
    base_url_override: Optional[str] = None,
    *,
    api_key: Optional[str] = None,
) -> Tuple[str, str]:
    """Resolve region ('cn' | 'global') and validated base URL, auto-routing from key prefix."""
    key_meta = detect_key_meta(api_key)
    explicit_region = (region or os.environ.get("PIXGT_REGION") or "").strip().lower()
    if explicit_region and explicit_region not in REGION_BASE_URLS:
        raise PixGTError(
            f"Unsupported region '{explicit_region}'. Choose 'cn' or 'global'.",
            code="invalid_region",
            exit_code=EXIT_USAGE,
        )

    if key_meta and explicit_region and explicit_region != key_meta["region"]:
        raise PixGTError(
            f"API key belongs to region '{key_meta['region']}', which conflicts with requested region '{explicit_region}'.",
            code="region_mismatch",
            hint=f"Remove --region / PIXGT_REGION to auto-route, or switch to '--region {key_meta['region']}'.",
            exit_code=EXIT_USAGE,
        )

    if not key_meta and api_key and api_key.strip().startswith("pgk_") and not explicit_region:
        # Legacy keys carry no region; guessing would send a CN key to the global API (or vice versa).
        raise PixGTError(
            "This API key uses the legacy 'pgk_' format, which does not encode its region.",
            code="region_required",
            hint="Set PIXGT_REGION=cn (流光AI, api.pixgt.cn) or PIXGT_REGION=global (PixGT, api.pixgt.com), "
            "or issue a new key (pixgt_cn_ / pixgt_gl_) in Enterprise Console -> Developer / API.",
            exit_code=EXIT_USAGE,
        )
    resolved_region = (key_meta["region"] if key_meta else None) or explicit_region or "global"
    override = (base_url_override or os.environ.get("PIXGT_BASE_URL") or "").strip()
    if override:
        base = validate_url_security(override.rstrip("/"), label="PIXGT_BASE_URL")
        return resolved_region, base

    if key_meta and key_meta["env"] == "test":
        raise PixGTError(
            "Preview/test API key detected (contains '_test_'), which cannot be sent to production endpoints.",
            code="preview_base_url_required",
            hint="Set PIXGT_BASE_URL to your preview API base URL (https://...) before running with a preview key.",
            exit_code=EXIT_USAGE,
        )
    return resolved_region, REGION_BASE_URLS[resolved_region]


def get_api_key_from_env() -> str:
    """Read API key strictly from environment variable PIXGT_API_KEY."""
    key = os.environ.get("PIXGT_API_KEY", "").strip()
    if not key:
        raise PixGTError(
            "PIXGT_API_KEY environment variable is not set.",
            code="missing_api_key",
            hint=(
                "Export your Enterprise API Key first (region is auto-detected from the key prefix):\n"
                "  export PIXGT_API_KEY='pixgt_cn_...'   # Mainland China (auto-routes to api.pixgt.cn)\n"
                "  export PIXGT_API_KEY='pixgt_gl_...'   # Global (auto-routes to api.pixgt.com)"
            ),
            exit_code=EXIT_USAGE,
        )
    if "\r" in key or "\n" in key:
        raise PixGTError(
            "PIXGT_API_KEY contains invalid newline characters.",
            code="invalid_api_key",
            exit_code=EXIT_USAGE,
        )
    return key


class _NoCrossOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent authenticated API requests from forwarding Authorization headers across origins."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        old_p = urllib.parse.urlparse(req.full_url)
        new_p = urllib.parse.urlparse(urllib.parse.urljoin(req.full_url, newurl))
        if (old_p.scheme, old_p.netloc) != (new_p.scheme, new_p.netloc):
            raise PixGTError(
                "Blocked cross-origin redirect on authenticated API request.",
                code="redirect_blocked",
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block downgrades from HTTPS to plaintext HTTP when downloading outputs."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        validate_url_security(resolved, label="Download redirect URL")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def detect_image_mime(file_path: Path) -> str:
    """Detect image MIME type strictly from file header magic bytes (no extension fallback)."""
    try:
        with file_path.open("rb") as fh:
            head = fh.read(16)
    except OSError as exc:
        raise PixGTError(f"Cannot read image file '{file_path}': {exc}", exit_code=EXIT_USAGE)

    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"

    # Deliberately no extension fallback: a file whose header is not a real image is
    # never uploaded, so a renamed non-image file cannot leave this machine.
    raise PixGTError(
        f"Unsupported image format for '{file_path}' (file header is not PNG/JPEG/WebP). Supported: PNG, JPEG, WebP.",
        code="unsupported_media_type",
        exit_code=EXIT_USAGE,
    )


def build_multipart_body(file_path: Path, mime_type: str, purpose: str = "input") -> Tuple[bytes, str]:
    """Encode multipart/form-data payload using stdlib only."""
    boundary = f"----PixGTFormBoundary{uuid.uuid4().hex}"
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file_path.name) or "upload.png"
    raw_bytes = file_path.read_bytes()
    parts = [
        f"--{boundary}\r\n".encode("ascii"),
        b'Content-Disposition: form-data; name="purpose"\r\n\r\n',
        purpose.encode("utf-8") + b"\r\n",
        f"--{boundary}\r\n".encode("ascii"),
        (
            f'Content-Disposition: form-data; name="file"; filename="{safe_name}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8"),
        raw_bytes,
        b"\r\n",
        f"--{boundary}--\r\n".encode("ascii"),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def sanitize_filename_part(value: str, fallback: str = "item") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or "")).strip("._-")
    return cleaned[:64] if cleaned else fallback


def infer_extension(output: Dict[str, Any], content_type: Optional[str] = None, task_type: str = "") -> str:
    fmt = str(output.get("format") or "").strip().lower().lstrip(".")
    if fmt in {"png", "jpg", "jpeg", "webp", "mp4", "mov", "webm"}:
        return "jpg" if fmt == "jpeg" else fmt

    if content_type:
        ct = content_type.split(";", 1)[0].strip().lower()
        mapping = {
            "image/png": "png",
            "image/jpeg": "jpg",
            "image/webp": "webp",
            "video/mp4": "mp4",
            "video/quicktime": "mov",
            "video/webm": "webm",
        }
        if ct in mapping:
            return mapping[ct]

    url = str(output.get("url") or "")
    path_suffix = Path(urllib.parse.urlparse(url).path).suffix.lower().lstrip(".")
    if path_suffix in {"png", "jpg", "jpeg", "webp", "mp4", "mov", "webm"}:
        return "jpg" if path_suffix == "jpeg" else path_suffix

    return "mp4" if task_type == "video_generation" else "png"


def output_file_stem(base_prefix: str, task_id: str, item: Dict[str, Any], fallback_index: int) -> str:
    """Stable, collision-resistant local file name (without extension) for one output.

    - product_suite: ``<prefix>_<canonical module position>_<module>`` — the position comes from the
      fixed module order, so a ``retry-failed`` task writes ``SKU_2_scene.png`` exactly like the
      original suite would have, instead of restarting at 0.
    - other tasks: ``<prefix>_<last 8 chars of task id>_<index>`` so several tasks sharing one
      ``--ref`` and output directory do not overwrite each other. Re-downloading the same task
      (e.g. after a 403 URL refresh) still overwrites its own files.
    """
    idx = item.get("index", fallback_index)
    module = item.get("module")
    if module:
        pos = PRODUCT_SUITE_MODULES.index(module) if module in PRODUCT_SUITE_MODULES else idx
        return f"{base_prefix}_{pos}_{sanitize_filename_part(module)}"
    tid = sanitize_filename_part(task_id, fallback="task")
    if base_prefix == tid:
        return f"{base_prefix}_{idx}"
    return f"{base_prefix}_{tid[-8:]}_{idx}"


def safe_output_path(out_dir: Path, filename: str) -> Path:
    """Resolve output path and block path traversal outside out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    root = out_dir.resolve()
    target = (root / filename).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise PixGTError(f"Refusing to write outside output directory: {filename}", code="unsafe_path")
    return target


# Test seam: when set, clients created without an explicit ``sleep_fn`` use it for every
# backoff / poll wait instead of ``stop_event.wait`` (the offline test suite sets it to a no-op).
DEFAULT_SLEEP_FN: Optional[Callable[[float], None]] = None


class PixGTClient:
    """Zero-dependency HTTP client for PixGT / 流光AI Open API v1."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        *,
        region: str = "global",
        lang: str = "en",
        http_timeout: float = 60.0,
        max_retries: int = 3,
        sleep_fn: Optional[Callable[[float], None]] = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = validate_url_security(base_url.rstrip("/"), label="API base URL")
        self.region = region
        self.lang = lang
        self.http_timeout = http_timeout
        self.max_retries = max_retries
        self._sleep_fn = sleep_fn if sleep_fn is not None else DEFAULT_SLEEP_FN
        # Most recent create_task attempt in this process: {"idempotency_key": ..., "task_id": ...}.
        # Lets main() tell the user how to recover if Ctrl-C lands mid-submission or mid-wait.
        self.last_submission: Optional[Dict[str, Optional[str]]] = None
        self._ssl_ctx = ssl.create_default_context()
        self._api_opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=self._ssl_ctx),
            _NoCrossOriginRedirectHandler(),
        )
        self._download_opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=self._ssl_ctx),
            _HttpsOnlyRedirectHandler(),
        )
        self._upload_cache: Dict[str, str] = {}
        self._cache_lock = threading.Lock()
        # Set on Ctrl-C during batch runs so polling/retrying workers stop promptly (their state is already recorded).
        self.stop_event = threading.Event()

    def _wait_or_stop(self, seconds: float) -> bool:
        """Sleep up to ``seconds``, waking immediately if stop_event is set. Returns True if stopped."""
        if self.stop_event.is_set():
            return True
        if self._sleep_fn is not None:
            self._sleep_fn(seconds)
            return self.stop_event.is_set()
        return self.stop_event.wait(seconds)

    def _parse_api_error(self, status_code: int, raw_body: bytes, headers: Any) -> PixGTError:
        retry_after: Optional[int] = None
        if headers is not None:
            ra = headers.get("Retry-After")
            if ra and str(ra).strip().isdigit():
                retry_after = int(str(ra).strip())
        request_id = headers.get("X-Request-Id") if headers is not None else None

        err_obj: Dict[str, Any] = {}
        try:
            decoded = json.loads(raw_body.decode("utf-8", errors="replace"))
            if isinstance(decoded, dict) and isinstance(decoded.get("error"), dict):
                err_obj = decoded["error"]
        except ValueError:
            pass

        code = err_obj.get("code")
        error_type = err_obj.get("type")
        param = err_obj.get("param")
        request_id = err_obj.get("request_id") or request_id
        message = err_obj.get("message") or raw_body.decode("utf-8", errors="replace").strip() or f"HTTP {status_code}"

        hint: Optional[str] = None
        if code == "api_access_disabled":
            hint = (
                f"Open API is not enabled for this account on '{self.region}' ({self.base_url}). "
                "Contact PixGT / 流光AI enterprise support."
            )
        elif status_code == 401:
            if detect_key_meta(self.api_key):
                hint = (
                    f"The key was sent to its own region '{self.region}' ({self.base_url}) and rejected. "
                    "Check in Enterprise Console -> Developer / API whether it was paused, deleted or expired, "
                    "and that PIXGT_API_KEY was copied completely."
                )
            else:
                other = "global" if self.region == "cn" else "cn"
                hint = (
                    f"Current region is '{self.region}' ({self.base_url}). CN (api.pixgt.cn) and Global "
                    f"(api.pixgt.com) keys are separate; check the key, or try '--region {other}'."
                )
        elif code == "insufficient_balance":
            hint = "Enterprise point balance is insufficient. Run 'balance' or top up in the Enterprise Console."
        elif code == "key_budget_exceeded":
            hint = "This API key has reached its monthly point budget. Adjust the budget in Enterprise Console -> Developer / API."
        elif code == "concurrency_limit_exceeded":
            hint = "Enterprise concurrent task limit reached. Wait for in-flight tasks to finish or lower --concurrency."

        return PixGTError(
            message,
            status_code=status_code,
            code=code,
            error_type=error_type,
            param=param,
            request_id=request_id,
            retry_after=retry_after,
            hint=hint,
        )

    def request_json(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        raw_body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
        retryable: bool = True,
    ) -> Tuple[Any, Dict[str, str]]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        if params:
            clean_params = {k: str(v) for k, v in params.items() if v is not None and v != ""}
            if clean_params:
                url = f"{url}?{urllib.parse.urlencode(clean_params)}"

        body_bytes = raw_body
        headers: Dict[str, str] = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Accept-Language": self.lang,
            "User-Agent": f"pixgt-cli/{__version__}",
        }
        if json_body is not None:
            body_bytes = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        elif content_type:
            headers["Content-Type"] = content_type
        if extra_headers:
            headers.update(extra_headers)

        attempts = (self.max_retries + 1) if retryable else 1
        last_err: Optional[PixGTError] = None

        for attempt in range(attempts):
            req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method.upper())
            try:
                with self._api_opener.open(req, timeout=self.http_timeout) as resp:
                    resp_body = resp.read()
                    resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                    if not resp_body:
                        return {}, resp_headers
                    try:
                        return json.loads(resp_body.decode("utf-8")), resp_headers
                    except ValueError as exc:
                        raise PixGTError(f"Invalid JSON response from server: {exc}", status_code=resp.status)
            except urllib.error.HTTPError as exc:
                err_body = exc.read()
                err = self._parse_api_error(exc.code, err_body, exc.headers)
                last_err = err
                should_retry = retryable and attempt < attempts - 1 and (
                    exc.code in {429, 500, 502, 503, 504}
                )
                if not should_retry:
                    raise err
                wait_sec = self._backoff_seconds(attempt, err.retry_after)
                log_err(f"[retry {attempt + 1}/{attempts - 1}] HTTP {exc.code} ({err.code or 'error'}), waiting {wait_sec:.1f}s...")
                if self._wait_or_stop(wait_sec):
                    raise last_err
            except (urllib.error.URLError, TimeoutError, http.client.HTTPException, OSError) as exc:
                err = PixGTError(f"Network error calling {method.upper()} {path}: {exc}", code="network_error")
                last_err = err
                if not retryable or attempt >= attempts - 1:
                    raise err
                wait_sec = self._backoff_seconds(attempt, None)
                log_err(f"[retry {attempt + 1}/{attempts - 1}] Network error, waiting {wait_sec:.1f}s...")
                if self._wait_or_stop(wait_sec):
                    raise last_err

        assert last_err is not None
        raise last_err

    @staticmethod
    def _backoff_seconds(attempt: int, retry_after: Optional[int]) -> float:
        if retry_after is not None and retry_after > 0:
            return float(min(retry_after, 60))
        base = min(2.0 * (2 ** attempt), 30.0)
        return base + random.uniform(0.0, 0.5)

    # ── High-level Open API v1 methods ──

    def get_account(self) -> Dict[str, Any]:
        data, _ = self.request_json("GET", "/account")
        return data

    def get_balance(self) -> Dict[str, Any]:
        data, _ = self.request_json("GET", "/account/balance")
        return data

    def list_models(self, model_type: Optional[str] = None) -> Dict[str, Any]:
        data, _ = self.request_json("GET", "/models", params={"type": model_type} if model_type else None)
        return data

    def get_product_suite_options(self) -> Dict[str, Any]:
        data, _ = self.request_json("GET", "/options/product-suite")
        return data

    def upload_asset(self, file_path: Path, *, use_cache: bool = True) -> Dict[str, Any]:
        resolved = file_path.expanduser().resolve()
        if not resolved.is_file():
            raise PixGTError(f"Image file not found: {file_path}", code="file_not_found", exit_code=EXIT_USAGE)
        size_bytes = resolved.stat().st_size
        if size_bytes <= 0:
            raise PixGTError(f"Image file is empty: {file_path}", code="empty_file", exit_code=EXIT_USAGE)
        if size_bytes > ASSET_MAX_BYTES:
            raise PixGTError(
                f"Image file '{file_path}' is {size_bytes} bytes (max {ASSET_MAX_BYTES} bytes / 20 MB).",
                code="file_too_large",
                exit_code=EXIT_USAGE,
            )

        mime_type = detect_image_mime(resolved)
        cache_key: Optional[str] = None
        if use_cache:
            digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
            cache_key = f"{self.base_url}:{digest}"
            with self._cache_lock:
                cached_id = self._upload_cache.get(cache_key)
            if cached_id:
                return {"id": cached_id, "object": "asset", "cached": True, "source_file": str(resolved)}

        body, content_type = build_multipart_body(resolved, mime_type, purpose="input")
        log_err(f"Uploading {resolved.name} ({size_bytes / 1024:.1f} KB, {mime_type})...")
        data, _ = self.request_json(
            "POST",
            "/assets",
            raw_body=body,
            content_type=content_type,
            retryable=True,
        )
        if use_cache and cache_key and isinstance(data, dict) and data.get("id"):
            with self._cache_lock:
                self._upload_cache[cache_key] = str(data["id"])
        return data

    def resolve_image_inputs(
        self,
        raw_images: Sequence[str],
        *,
        base_dir: Optional[Path] = None,
    ) -> List[Dict[str, str]]:
        """Convert each CLI image arg (local path | asset_id | https URL) into API ImageInput."""
        resolved: List[Dict[str, str]] = []
        for raw in raw_images:
            val = raw.strip()
            if not val:
                continue
            if ASSET_ID_RE.match(val):
                resolved.append({"asset_id": val})
            elif val.startswith("https://"):
                resolved.append({"url": val})
            elif val.startswith("http://"):
                raise PixGTError(
                    f"Image URL must use https:// (got '{val}'). Upload local files instead.",
                    code="invalid_image_url",
                    exit_code=EXIT_USAGE,
                )
            else:
                candidate = Path(val)
                if not candidate.is_file() and base_dir is not None:
                    alt = base_dir / val
                    if alt.is_file():
                        candidate = alt
                asset = self.upload_asset(candidate)
                resolved.append({"asset_id": str(asset["id"])})
        return resolved

    def estimate_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        data, _ = self.request_json("POST", "/tasks/estimate", json_body=payload, retryable=True)
        return data

    def create_task(
        self,
        payload: Dict[str, Any],
        *,
        idempotency_key: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], bool]:
        """Create a task, retrying with the SAME Idempotency-Key so a task is never created twice.

        - 429 / 5xx / network errors: retried with backoff (same key).
        - 409 idempotency_conflict "still being processed" (an earlier attempt with this key is
          still running server-side, typically after a client-side timeout): wait and retry with the
          same key until the server replays the created task.
        - If the outcome is still unknown when retries run out, raise ``submission_uncertain``
          (exit code 4) carrying the key, so the caller can recover without double charging.
        """
        idem = (idempotency_key or f"cli-{uuid.uuid4().hex}").strip()
        if not idem or len(idem) > 64 or "\r" in idem or "\n" in idem:
            raise PixGTError(
                f"Idempotency-Key must be 1..64 single-line characters (got length {len(idem)}).",
                code="invalid_parameter",
                exit_code=EXIT_USAGE,
            )

        self.last_submission = {"idempotency_key": idem, "task_id": None}
        transient_retries = 0
        in_progress_polls = 0
        maybe_reached_server = False
        while True:
            try:
                data, resp_headers = self.request_json(
                    "POST",
                    "/tasks",
                    json_body=payload,
                    extra_headers={"Idempotency-Key": idem},
                    retryable=False,
                )
                replayed = str(resp_headers.get("idempotent-replayed", "")).lower() == "true"
                if isinstance(data, dict) and data.get("id"):
                    self.last_submission = {"idempotency_key": idem, "task_id": str(data["id"])}
                return data, replayed
            except PixGTError as exc:
                status = exc.status_code
                reached = exc.code == "network_error" or status in {500, 502, 503, 504}
                transient = reached or status == 429
                in_progress = status == 409 and (
                    exc.code == "idempotency_in_progress"
                    or (
                        exc.code == "idempotency_conflict"
                        and (maybe_reached_server or bool(IDEMPOTENCY_IN_PROGRESS_RE.search(exc.message)))
                    )
                )
                if reached:
                    maybe_reached_server = True

                def _uncertain_error(reason: str) -> PixGTError:
                    return PixGTError(
                        f"Task submission outcome is unknown ({reason}). The task may or may not have been created.",
                        code="submission_uncertain",
                        status_code=status,
                        request_id=exc.request_id,
                        hint=(
                            "Do NOT resubmit with a new key. Re-run the SAME command adding "
                            f"'--idempotency-key {idem}' — it returns the existing task if one was created, "
                            "otherwise creates it exactly once. Or look it up with 'tasks --ref <your ref>'."
                        ),
                        exit_code=EXIT_PENDING,
                        idempotency_key=idem,
                    )

                if transient and transient_retries < self.max_retries:
                    wait_sec = self._backoff_seconds(transient_retries, exc.retry_after)
                    transient_retries += 1
                    log_err(
                        f"[retry {transient_retries}/{self.max_retries}] create task: "
                        f"{status or exc.code} — retrying with the same Idempotency-Key in {wait_sec:.1f}s..."
                    )
                    if self._wait_or_stop(wait_sec):
                        if maybe_reached_server:
                            raise _uncertain_error("interrupted during retry") from exc
                        # Nothing reached the server (only 429s so far): the task definitely does not exist.
                        raise PixGTError("Interrupted before the task was submitted; no task was created.", code="interrupted", exit_code=EXIT_INTERRUPTED) from exc
                    continue
                if in_progress and in_progress_polls < IDEMPOTENCY_IN_PROGRESS_MAX_POLLS:
                    in_progress_polls += 1
                    if in_progress_polls == 1:
                        log_err("An earlier request with this Idempotency-Key is still being processed; waiting for it...")
                    if self._wait_or_stop(IDEMPOTENCY_IN_PROGRESS_POLL_SEC):
                        raise _uncertain_error("interrupted while waiting for in-progress request") from exc
                    continue
                if (transient and maybe_reached_server) or in_progress:
                    raise _uncertain_error(f"{exc.code or status}: {exc.message}") from exc
                raise

    def get_task(self, task_id: str) -> Dict[str, Any]:
        data, _ = self.request_json("GET", f"/tasks/{urllib.parse.quote(task_id, safe='')}", retryable=True)
        return data

    def list_tasks(
        self,
        *,
        task_type: Optional[str] = None,
        status: Optional[str] = None,
        client_reference_id: Optional[str] = None,
        created_after: Optional[str] = None,
        created_before: Optional[str] = None,
        limit: Optional[int] = None,
        starting_after: Optional[str] = None,
    ) -> Dict[str, Any]:
        params = {
            "type": task_type,
            "status": status,
            "client_reference_id": client_reference_id,
            "created_after": created_after,
            "created_before": created_before,
            "limit": limit,
            "starting_after": starting_after,
        }
        data, _ = self.request_json("GET", "/tasks", params=params, retryable=True)
        return data

    def wait_for_task(
        self,
        task_id: str,
        *,
        poll_interval: float = 5.0,
        timeout: float = 600.0,
    ) -> Dict[str, Any]:
        interval = max(float(poll_interval), 2.0)
        deadline = time.monotonic() + float(timeout)
        started = time.monotonic()
        last_status = ""
        last_logged = -1e9

        while True:
            if self.stop_event.is_set():
                raise PixGTError(
                    f"Interrupted while waiting for task {task_id}.",
                    code="interrupted",
                    exit_code=EXIT_PENDING,
                    task_id=task_id,
                )
            task = self.get_task(task_id)
            status = str(task.get("status") or "")
            progress = task.get("progress") or {}
            now = time.monotonic()
            elapsed = int(now - started)
            summary = f"{status} ({progress.get('succeeded', 0)}/{progress.get('total', '?')} ok, {progress.get('failed', 0)} failed)"
            if summary != last_status or now - last_logged >= 30:
                log_err(f"[{elapsed:>3d}s] {task_id}: {summary}")
                last_status = summary
                last_logged = now

            if status in TERMINAL_STATUSES:
                return task
            if time.monotonic() >= deadline:
                raise PixGTError(
                    f"Timed out after {int(timeout)}s waiting for task {task_id} (last status: {status}). "
                    "The task is still running server-side.",
                    code="poll_timeout",
                    exit_code=EXIT_PENDING,
                    task_id=task_id,
                    hint=f"Do NOT resubmit. Check later with: pixgt.py task {task_id} --wait -o <dir>",
                )
            remaining = deadline - time.monotonic()
            self._wait_or_stop(min(interval, max(0.1, remaining)))

    def _download_raw(self, url: str) -> Tuple[bytes, Optional[str]]:
        """Download signed output URL WITHOUT sending Authorization header."""
        validated = validate_url_security(url, label="Output URL")
        req = urllib.request.Request(
            validated,
            headers={"User-Agent": f"pixgt-cli/{__version__}"},
            method="GET",
        )
        with self._download_opener.open(req, timeout=max(self.http_timeout, 120.0)) as resp:
            return resp.read(), resp.headers.get("Content-Type")

    def download_task_outputs(
        self,
        task: Dict[str, Any],
        out_dir: Path,
        *,
        prefix: Optional[str] = None,
        save_cover: bool = False,
    ) -> List[Dict[str, Any]]:
        """Download all succeeded outputs (auto-refreshing signed URLs once on HTTP 403)."""
        task_id = str(task.get("id") or "task")
        task_type = str(task.get("type") or "")
        base_prefix = sanitize_filename_part(prefix or task.get("client_reference_id") or task_id, fallback=task_id)
        outputs = list(task.get("outputs") or [])
        saved: List[Dict[str, Any]] = []
        refreshed = False

        idx_pos = 0
        while idx_pos < len(outputs):
            item = outputs[idx_pos]
            if item.get("status") != "succeeded" or not item.get("url"):
                idx_pos += 1
                continue

            url = str(item["url"])
            try:
                content, content_type = self._download_raw(url)
            except urllib.error.HTTPError as exc:
                if exc.code == 403 and not refreshed and TASK_ID_RE.match(task_id):
                    log_err(f"Signed URL expired (403) for {task_id}; refreshing task URLs...")
                    fresh_task = self.get_task(task_id)
                    outputs = list(fresh_task.get("outputs") or [])
                    refreshed = True
                    continue
                raise PixGTError(
                    f"Failed to download output #{item.get('index', idx_pos)} of task {task_id} (HTTP {exc.code}).",
                    status_code=exc.code,
                    code="download_failed",
                    exit_code=EXIT_PENDING,
                    task_id=task_id,
                )
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                raise PixGTError(
                    f"Network error downloading output #{item.get('index', idx_pos)} of task {task_id}: {exc}",
                    code="download_failed",
                    exit_code=EXIT_PENDING,
                    task_id=task_id,
                )

            ext = infer_extension(item, content_type, task_type=task_type)
            stem = output_file_stem(base_prefix, task_id, item, idx_pos)
            filename = f"{stem}.{ext}"
            target = safe_output_path(out_dir, filename)
            tmp_target = safe_output_path(out_dir, f".{filename}.{uuid.uuid4().hex[:8]}.part")
            try:
                tmp_target.write_bytes(content)
                os.replace(tmp_target, target)
            finally:
                if tmp_target.exists():
                    tmp_target.unlink()

            record: Dict[str, Any] = {
                "index": item.get("index", idx_pos),
                "module": item.get("module"),
                "path": str(target),
                "bytes": len(content),
            }
            if save_cover and item.get("cover_url"):
                try:
                    cover_bytes, cover_ct = self._download_raw(str(item["cover_url"]))
                    cover_ext = infer_extension({"url": item["cover_url"]}, cover_ct, task_type="image_generation")
                    cover_name = f"{stem}_cover.{cover_ext}"
                    cover_target = safe_output_path(out_dir, cover_name)
                    cover_target.write_bytes(cover_bytes)
                    record["cover_path"] = str(cover_target)
                except Exception as exc:  # pragma: no cover - best-effort cover download
                    log_err(f"Warning: failed to download video cover: {exc}")

            saved.append(record)
            log_err(f"Saved {target} ({len(content) / 1024:.1f} KB)")
            idx_pos += 1

        return saved


# ── Payload builders & validators ──


def parse_size_args(
    *,
    preset: Optional[str] = None,
    exact_size: Optional[str] = None,
    tier: Optional[str] = None,
    aspect_ratio: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Build mutually exclusive Open API v1 `size` object."""
    has_preset = bool(preset)
    has_exact = bool(exact_size)
    has_tier = bool(tier or aspect_ratio)
    forms = sum([has_preset, has_exact, has_tier])
    if forms == 0:
        return None
    if forms > 1:
        raise PixGTError(
            "Specify only ONE size form: --preset OR --size WxH OR (--tier / --aspect-ratio).",
            code="invalid_parameter",
            param="input.size",
            exit_code=EXIT_USAGE,
        )
    if has_preset:
        return {"preset_id": str(preset).strip()}
    if has_exact:
        m = EXACT_SIZE_RE.match(str(exact_size).strip())
        if not m:
            raise PixGTError(
                f"Invalid --size '{exact_size}'. Expected WxH (e.g. 1200x1600).",
                code="invalid_parameter",
                param="input.size",
                exit_code=EXIT_USAGE,
            )
        w, h = int(m.group(1)), int(m.group(2))
        if not (64 <= w <= 4096 and 64 <= h <= 4096):
            raise PixGTError(
                "Width and height must be between 64 and 4096 pixels.",
                code="invalid_parameter",
                param="input.size",
                exit_code=EXIT_USAGE,
            )
        if max(w, h) / min(w, h) > 3:
            raise PixGTError(
                "Aspect ratio of width:height must not exceed 3:1.",
                code="invalid_parameter",
                param="input.size",
                exit_code=EXIT_USAGE,
            )
        return {"width": w, "height": h}

    size_obj: Dict[str, Any] = {"tier": (tier or "auto").strip().lower()}
    if size_obj["tier"] not in IMAGE_TIERS:
        raise PixGTError(
            f"Invalid --tier '{size_obj['tier']}'. Allowed: {', '.join(IMAGE_TIERS)}.",
            code="invalid_parameter",
            param="input.size.tier",
            exit_code=EXIT_USAGE,
        )
    if aspect_ratio:
        m = RATIO_RE.match(aspect_ratio.strip())
        if not m or int(m.group(1)) < 1 or int(m.group(2)) < 1:
            raise PixGTError(
                f"Invalid --aspect-ratio '{aspect_ratio}'. Expected W:H (e.g. 3:4).",
                code="invalid_parameter",
                param="input.size.aspect_ratio",
                exit_code=EXIT_USAGE,
            )
        rw, rh = int(m.group(1)), int(m.group(2))
        if max(rw, rh) / min(rw, rh) > 3:
            raise PixGTError(
                "Aspect ratio must not exceed 3:1.",
                code="invalid_parameter",
                param="input.size.aspect_ratio",
                exit_code=EXIT_USAGE,
            )
        size_obj["aspect_ratio"] = f"{rw}:{rh}"
    return size_obj


def parse_spec_size(raw: str) -> Dict[str, Any]:
    """Parse --spec-size 'LxWxH[:unit]' into module_options.spec.product_size."""
    m = SPEC_SIZE_RE.match(raw)
    if not m:
        raise PixGTError(
            f"Invalid --spec-size '{raw}'. Expected LxWxH[:cm|mm|in], e.g. '8x8x22:cm' or '6.1x4.5x2.4'.",
            code="invalid_parameter",
            param="input.module_options.spec.product_size",
            exit_code=EXIT_USAGE,
        )
    length, width, height = float(m.group(1)), float(m.group(2)), float(m.group(3))
    if length <= 0 or width <= 0 or height <= 0:
        raise PixGTError(
            "Product dimensions must be positive numbers.",
            code="invalid_parameter",
            param="input.module_options.spec.product_size",
            exit_code=EXIT_USAGE,
        )
    return {
        "length": int(length) if length.is_integer() else length,
        "width": int(width) if width.is_integer() else width,
        "height": int(height) if height.is_integer() else height,
        "unit": m.group(4) or "cm",
    }


def parse_modules(raw_list: Sequence[str]) -> List[str]:
    """Parse repeatable / comma-separated module names."""
    modules: List[str] = []
    seen = set()
    for item in raw_list:
        for token in re.split(r"[,;\s]+", item.strip()):
            tok = token.strip()
            if not tok:
                continue
            if tok == "all":
                for mod in PRODUCT_SUITE_MODULES:
                    if mod not in seen:
                        modules.append(mod)
                        seen.add(mod)
                continue
            if tok not in PRODUCT_SUITE_MODULES:
                raise PixGTError(
                    f"Unknown module '{tok}'. Allowed: {', '.join(PRODUCT_SUITE_MODULES)} (or 'all').",
                    code="invalid_parameter",
                    param="input.modules",
                    exit_code=EXIT_USAGE,
                )
            if tok not in seen:
                modules.append(tok)
                seen.add(tok)
    if not modules:
        raise PixGTError(
            "At least one module is required (--modules main_image,selling_points,...).",
            code="invalid_parameter",
            param="input.modules",
            exit_code=EXIT_USAGE,
        )
    return modules


def parse_metadata(items: Optional[Sequence[str]]) -> Optional[Dict[str, str]]:
    if not items:
        return None
    meta: Dict[str, str] = {}
    for entry in items:
        if "=" not in entry:
            raise PixGTError(
                f"Invalid --meta '{entry}'. Expected key=value.",
                code="invalid_parameter",
                param="metadata",
                exit_code=EXIT_USAGE,
            )
        k, v = entry.split("=", 1)
        k = k.strip()
        if not k or len(k) > 40:
            raise PixGTError("Metadata key must be 1..40 characters.", code="invalid_parameter", param="metadata", exit_code=EXIT_USAGE)
        if len(v) > 256:
            raise PixGTError("Metadata value must be at most 256 characters.", code="invalid_parameter", param="metadata", exit_code=EXIT_USAGE)
        meta[k] = v
    if len(meta) > 16:
        raise PixGTError("Metadata allows at most 16 keys.", code="invalid_parameter", param="metadata", exit_code=EXIT_USAGE)
    return meta


def attach_common_task_fields(
    payload: Dict[str, Any],
    *,
    watermark: bool = False,
    webhook_url: Optional[str] = None,
    client_reference_id: Optional[str] = None,
    metadata: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    if watermark:
        payload["watermark"] = True
    if webhook_url:
        if not webhook_url.startswith("https://") or len(webhook_url) > 512:
            raise PixGTError(
                "webhook_url must be an https:// URL of at most 512 characters.",
                code="invalid_parameter",
                param="webhook_url",
                exit_code=EXIT_USAGE,
            )
        payload["webhook_url"] = webhook_url
    if client_reference_id:
        ref = client_reference_id.strip()
        if len(ref) > 64:
            raise PixGTError(
                "client_reference_id must be at most 64 characters.",
                code="invalid_parameter",
                param="client_reference_id",
                exit_code=EXIT_USAGE,
            )
        payload["client_reference_id"] = ref
    if metadata:
        payload["metadata"] = metadata
    return payload


def build_product_suite_payload(
    *,
    images: List[Dict[str, str]],
    modules: List[str],
    description: Optional[str] = None,
    platform: Optional[str] = None,
    language: Optional[str] = None,
    size: Optional[Dict[str, Any]] = None,
    model: Optional[str] = None,
    scene_hint: Optional[str] = None,
    spec_size: Optional[Dict[str, Any]] = None,
    comparison_mode: Optional[str] = None,
    festival_theme: Optional[str] = None,
    festival_name: Optional[str] = None,
    festival_prompt: Optional[str] = None,
    festival_palette: Optional[str] = None,
    watermark: bool = False,
    webhook_url: Optional[str] = None,
    client_reference_id: Optional[str] = None,
    metadata: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    if not (1 <= len(images) <= 6):
        raise PixGTError(
            f"product_suite requires 1..6 images (got {len(images)}).",
            code="invalid_parameter",
            param="input.images",
            exit_code=EXIT_USAGE,
        )
    if platform and platform not in PLATFORMS:
        raise PixGTError(
            f"Unsupported platform '{platform}'. Allowed: {', '.join(PLATFORMS)}.",
            code="invalid_parameter",
            param="input.platform",
            exit_code=EXIT_USAGE,
        )
    if language and language not in LANGUAGES:
        raise PixGTError(
            f"Unsupported language '{language}'. Allowed: {', '.join(LANGUAGES)}.",
            code="invalid_parameter",
            param="input.language",
            exit_code=EXIT_USAGE,
        )

    inp: Dict[str, Any] = {"images": images, "modules": modules}
    if description:
        inp["product_description"] = description.strip()
    if platform:
        inp["platform"] = platform
    if language:
        inp["language"] = language
    if size:
        inp["size"] = size
    if model:
        inp["model"] = model.strip()

    module_options: Dict[str, Any] = {}
    if spec_size:
        module_options["spec"] = {"product_size": spec_size}
    if scene_hint:
        if len(scene_hint.strip()) > 60:
            raise PixGTError(
                "--scene-hint must be at most 60 characters.",
                code="invalid_parameter",
                param="input.module_options.scene.hint",
                exit_code=EXIT_USAGE,
            )
        module_options["scene"] = {"hint": scene_hint.strip()}
    if comparison_mode:
        if comparison_mode not in COMPARISON_MODES:
            raise PixGTError(
                f"Invalid --comparison-mode '{comparison_mode}'. Allowed: {', '.join(COMPARISON_MODES)}.",
                code="invalid_parameter",
                param="input.module_options.comparison.mode",
                exit_code=EXIT_USAGE,
            )
        module_options["comparison"] = {"mode": comparison_mode}
    if module_options:
        inp["module_options"] = module_options

    if festival_theme and festival_theme != "none":
        fest: Dict[str, Any] = {"theme": festival_theme}
        if festival_theme == "custom":
            custom: Dict[str, str] = {}
            if festival_name:
                custom["name"] = festival_name.strip()
            if festival_prompt:
                custom["prompt"] = festival_prompt.strip()
            if festival_palette:
                custom["palette_id"] = festival_palette.strip()
            if not custom:
                raise PixGTError(
                    "--festival custom requires at least one of --festival-name, --festival-prompt, --festival-palette.",
                    code="invalid_parameter",
                    param="input.festival.custom",
                    exit_code=EXIT_USAGE,
                )
            fest["custom"] = custom
        elif any([festival_name, festival_prompt, festival_palette]):
            raise PixGTError(
                "--festival-name/--festival-prompt/--festival-palette can only be used with --festival custom.",
                code="invalid_parameter",
                param="input.festival.custom",
                exit_code=EXIT_USAGE,
            )
        inp["festival"] = fest

    return attach_common_task_fields(
        {"type": "product_suite", "input": inp},
        watermark=watermark,
        webhook_url=webhook_url,
        client_reference_id=client_reference_id,
        metadata=metadata,
    )


def build_image_generation_payload(
    *,
    prompt: str,
    images: Optional[List[Dict[str, str]]] = None,
    count: int = 1,
    size: Optional[Dict[str, Any]] = None,
    model: Optional[str] = None,
    watermark: bool = False,
    webhook_url: Optional[str] = None,
    client_reference_id: Optional[str] = None,
    metadata: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    clean_prompt = prompt.strip()
    if not clean_prompt or len(clean_prompt) > 4000:
        raise PixGTError(
            "prompt must be 1..4000 characters.",
            code="invalid_parameter",
            param="input.prompt",
            exit_code=EXIT_USAGE,
        )
    if images and len(images) > 10:
        raise PixGTError(
            f"image_generation accepts at most 10 reference images (got {len(images)}).",
            code="invalid_parameter",
            param="input.images",
            exit_code=EXIT_USAGE,
        )
    if not (1 <= count <= 4):
        raise PixGTError(
            f"--count must be between 1 and 4 (got {count}).",
            code="invalid_parameter",
            param="input.n",
            exit_code=EXIT_USAGE,
        )
    inp: Dict[str, Any] = {"prompt": clean_prompt, "n": count}
    if images:
        inp["images"] = images
    if size:
        inp["size"] = size
    if model:
        inp["model"] = model.strip()
    return attach_common_task_fields(
        {"type": "image_generation", "input": inp},
        watermark=watermark,
        webhook_url=webhook_url,
        client_reference_id=client_reference_id,
        metadata=metadata,
    )


def build_video_generation_payload(
    *,
    prompt: str,
    model: str,
    mode: str = "reference",
    images: Optional[List[Dict[str, str]]] = None,
    duration: Optional[int] = None,
    aspect_ratio: Optional[str] = None,
    resolution: Optional[str] = None,
    enhance: bool = False,
    region: str = "global",
    watermark: bool = False,
    webhook_url: Optional[str] = None,
    client_reference_id: Optional[str] = None,
    metadata: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    clean_prompt = prompt.strip()
    if not clean_prompt or len(clean_prompt) > 4000:
        raise PixGTError("prompt must be 1..4000 characters.", code="invalid_parameter", param="input.prompt", exit_code=EXIT_USAGE)
    if not model or not model.strip():
        raise PixGTError(
            "--model is required for video generation. Run 'pixgt.py models --type video' to inspect available models.",
            code="invalid_parameter",
            param="input.model",
            exit_code=EXIT_USAGE,
        )
    if mode not in VIDEO_MODES:
        raise PixGTError(
            f"Invalid --mode '{mode}'. Allowed: {', '.join(VIDEO_MODES)}.",
            code="invalid_parameter",
            param="input.mode",
            exit_code=EXIT_USAGE,
        )
    imgs = images or []
    if mode == "image_to_video" and len(imgs) != 1:
        raise PixGTError(
            f"image_to_video mode requires exactly 1 image (got {len(imgs)}).",
            code="invalid_parameter",
            param="input.images",
            exit_code=EXIT_USAGE,
        )
    if mode == "first_last_frame" and len(imgs) != 2:
        raise PixGTError(
            f"first_last_frame mode requires exactly 2 images (first frame, last frame; got {len(imgs)}).",
            code="invalid_parameter",
            param="input.images",
            exit_code=EXIT_USAGE,
        )
    if mode == "reference" and len(imgs) > 9:
        raise PixGTError(
            f"reference mode accepts at most 9 images (got {len(imgs)}).",
            code="invalid_parameter",
            param="input.images",
            exit_code=EXIT_USAGE,
        )
    if aspect_ratio and aspect_ratio not in VIDEO_ASPECT_RATIOS:
        raise PixGTError(
            f"Invalid --aspect-ratio '{aspect_ratio}'. Allowed: {', '.join(VIDEO_ASPECT_RATIOS)}.",
            code="invalid_parameter",
            param="input.aspect_ratio",
            exit_code=EXIT_USAGE,
        )
    res_lower = resolution.strip().lower() if resolution else None
    if res_lower and res_lower not in VIDEO_RESOLUTIONS:
        raise PixGTError(
            f"Invalid --resolution '{resolution}'. Allowed: {', '.join(VIDEO_RESOLUTIONS)}.",
            code="invalid_parameter",
            param="input.resolution",
            exit_code=EXIT_USAGE,
        )
    if enhance and res_lower in {"1080p", "2k"}:
        raise PixGTError(
            "--enhance is not available for 1080p or 2k resolutions.",
            code="invalid_parameter",
            param="input.enhance",
            exit_code=EXIT_USAGE,
        )
    if watermark and enhance:
        raise PixGTError(
            "--watermark cannot be combined with --enhance for video generation.",
            code="invalid_parameter",
            param="watermark",
            exit_code=EXIT_USAGE,
        )
    if watermark and region == "global":
        raise PixGTError(
            "Video watermark is not supported on the global region (api.pixgt.com).",
            code="invalid_parameter",
            param="watermark",
            exit_code=EXIT_USAGE,
        )

    inp: Dict[str, Any] = {
        "prompt": clean_prompt,
        "model": model.strip(),
        "mode": mode,
    }
    if imgs:
        inp["images"] = imgs
    if duration is not None:
        inp["duration"] = int(duration)
    if aspect_ratio:
        inp["aspect_ratio"] = aspect_ratio
    if res_lower:
        inp["resolution"] = res_lower
    if enhance:
        inp["enhance"] = True

    return attach_common_task_fields(
        {"type": "video_generation", "input": inp},
        watermark=watermark,
        webhook_url=webhook_url,
        client_reference_id=client_reference_id,
        metadata=metadata,
    )


def verify_webhook_signature(
    secret: str,
    raw_body: bytes,
    signature_header: str,
    *,
    now_sec: Optional[int] = None,
    tolerance_sec: int = 300,
) -> Tuple[bool, str]:
    """Verify PixGT-Signature header ('t=<unix>,v1=<hex>') in constant time."""
    parts: Dict[str, str] = {}
    for seg in str(signature_header or "").split(","):
        if "=" in seg:
            k, v = seg.strip().split("=", 1)
            parts[k.strip()] = v.strip()

    ts_raw = parts.get("t", "")
    v1 = parts.get("v1", "")
    if not ts_raw.isdigit() or not v1:
        return False, "Malformed PixGT-Signature header (expected 't=<unix>,v1=<hex>')."

    ts = int(ts_raw)
    current = int(time.time()) if now_sec is None else int(now_sec)
    if tolerance_sec > 0 and abs(current - ts) > tolerance_sec:
        return False, f"Timestamp outside tolerance ({abs(current - ts)}s > {tolerance_sec}s)."

    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    if hmac.compare_digest(expected, v1.lower()):
        return True, "Signature verified."
    return False, "Signature mismatch."


# ── Output formatters ──


def print_result(data: Any, *, as_json: bool, formatter: Optional[Callable[[Any], str]] = None) -> None:
    if as_json or formatter is None:
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(formatter(data).rstrip() + "\n")
    sys.stdout.flush()


def format_account(data: Dict[str, Any]) -> str:
    ent = data.get("enterprise") or {}
    key = data.get("api_key") or {}
    limits = data.get("limits") or {}
    rpm = limits.get("requests_per_minute") or {}
    lines = [
        f"Edition:       {data.get('edition', '-')}",
        f"Owner type:    {data.get('owner_type', '-')}",
    ]
    if ent:
        lines.append(
            f"Enterprise:    {ent.get('name', '-')} (id={ent.get('id', '-')}, plan={ent.get('plan', '-')}, status={ent.get('status', '-')}, read_only={ent.get('read_only', False)})"
        )
    if key:
        lines.append(
            f"API Key:       {key.get('name', '-')} (prefix={key.get('prefix', '-')}, scopes={','.join(key.get('scopes') or [])}, budget={key.get('monthly_budget')})"
        )
    if limits:
        lines.append(
            f"Limits:        concurrent={limits.get('concurrent_tasks', '-')}, write={rpm.get('write', '-')}/min, read={rpm.get('read', '-')}/min"
        )
    return "\n".join(lines)


def format_balance(data: Dict[str, Any]) -> str:
    pts = data.get("points") or {}
    budget = data.get("api_key_budget")
    lines = [
        f"Points remaining: {pts.get('remaining', 0)}",
        f"Points used:      {pts.get('used', 0)}",
        f"Points total:     {pts.get('total', 0)}",
    ]
    if pts.get("frozen"):
        lines.append(f"Points frozen:    {pts['frozen']}")
    if isinstance(budget, dict):
        lines.append(
            f"Key budget:       {budget.get('used_this_month', 0)} / {budget.get('monthly_limit', '-')} (resets {budget.get('resets_at', '-')})"
        )
    return "\n".join(lines)


def format_models(data: Dict[str, Any]) -> str:
    rows = data.get("data") or []
    if not rows:
        return "No models available."
    lines: List[str] = []
    for m in rows:
        dn = m.get("display_name") or {}
        label = dn.get("en") or dn.get("zh") or m.get("id")
        pricing = m.get("pricing") or {}
        if pricing.get("unit") == "image":
            pts = pricing.get("points") or {}
            price_str = ", ".join(f"{k}:{v}pt" for k, v in pts.items())
        elif pricing.get("unit") == "second":
            pps = pricing.get("points_per_second") or {}
            price_str = ", ".join(f"{k}:{v}pt/s" for k, v in pps.items())
        else:
            price_str = "-"
        extra = ""
        if m.get("type") == "video":
            caps = m.get("capabilities") or {}
            parts: List[str] = []
            durs = caps.get("durations")
            if isinstance(durs, dict) and durs.get("min") is not None and durs.get("max") is not None:
                parts.append(f"{durs['min']}-{durs['max']}s")
            elif isinstance(durs, list) and durs:
                parts.append("/".join(str(x) for x in durs) + "s")
            if caps.get("default_resolution"):
                parts.append(f"default={caps['default_resolution']}")
            if "enhance" in caps:
                parts.append(f"enhance={'yes' if caps['enhance'] else 'no'}")
            if parts:
                extra = " | " + ", ".join(parts)
        lines.append(f"- {m.get('id')} [{m.get('type')}] ({label}) | {price_str}{extra}")
    return "\n".join(lines)


def format_options(data: Dict[str, Any], platform_filter: Optional[str] = None) -> str:
    lines: List[str] = []
    mods = [f"{m['id']}" for m in (data.get("modules") or [])]
    plats = [f"{p['id']}" for p in (data.get("platforms") or [])]
    langs = [f"{l['id']}" for l in (data.get("languages") or [])]
    fests = [f"{f['id']}" for f in (data.get("festival_themes") or [])]
    lines.append(f"Modules ({len(mods)}):   {', '.join(mods)}")
    lines.append(f"Platforms ({len(plats)}): {', '.join(plats)}")
    lines.append(f"Languages ({len(langs)}): {', '.join(langs)}")
    if fests:
        lines.append(f"Festivals ({len(fests)}): {', '.join(fests)}")
    presets = data.get("size_presets") or {}
    if platform_filter:
        p_list = presets.get(platform_filter) or []
        lines.append(f"\nSize presets for '{platform_filter}' ({len(p_list)}):")
        for p in p_list:
            lbl = (p.get("label") or {}).get("en") or (p.get("label") or {}).get("zh") or ""
            lines.append(f"  - {p.get('id')}: {p.get('width')}x{p.get('height')} ({p.get('aspect_ratio')}) {lbl}")
    else:
        lines.append(f"Size presets available for platforms: {', '.join(presets.keys())} (use --platform <id> to list)")
    return "\n".join(lines)


def format_estimate(data: Dict[str, Any]) -> str:
    lines = [
        f"Type:          {data.get('type', '-')}",
        f"Estimated pts: {data.get('points', 0)}",
        f"Balance:       {data.get('balance', '-')} -> {data.get('balance_after', '-')}",
        f"Affordable:    {data.get('affordable')}",
    ]
    for item in data.get("breakdown") or []:
        lines.append(f"  - {item.get('item')}: {item.get('points')} pts")
    return "\n".join(lines)


def format_task(wrapper: Dict[str, Any]) -> str:
    task = wrapper.get("task", wrapper)
    cost = task.get("cost") or {}
    prog = task.get("progress") or {}
    lines = [
        f"Task ID:   {task.get('id', '-')}",
        f"Type:      {task.get('type', '-')}",
        f"Status:    {task.get('status', '-')}",
        f"Progress:  {prog.get('succeeded', 0)}/{prog.get('total', '?')} succeeded, {prog.get('failed', 0)} failed, {prog.get('pending', 0)} pending",
        f"Cost:      charged={cost.get('points_charged', 0)}, refunded={cost.get('points_refunded', 0)}, net={(cost.get('points_charged', 0) or 0) - (cost.get('points_refunded', 0) or 0)} pts",
        f"Watermark: {task.get('watermark', False)}",
    ]
    if task.get("client_reference_id"):
        lines.append(f"Ref:       {task['client_reference_id']}")
    if task.get("error"):
        err = task["error"]
        lines.append(f"Error:     [{err.get('code')}] {err.get('message')} (retryable={err.get('retryable')})")
    outputs = task.get("outputs") or []
    if outputs:
        lines.append("Outputs:")
        for o in outputs:
            tag = o.get("module") or f"#{o.get('index', 0)}"
            if o.get("status") == "succeeded":
                dim = f" {o['width']}x{o['height']}" if o.get("width") and o.get("height") else ""
                mod_tag = f" model={o['model']}" if o.get("model") else ""
                lines.append(f"  - [{tag}] succeeded{dim}{mod_tag}")
                if o.get("url"):
                    lines.append(f"    url: {o['url']}")
            elif o.get("status") == "failed":
                oerr = o.get("error") or {}
                lines.append(f"  - [{tag}] failed: [{oerr.get('code')}] {oerr.get('message')} (retryable={oerr.get('retryable')})")
            else:
                lines.append(f"  - [{tag}] {o.get('status')}")
    downloads = wrapper.get("downloads") or []
    if downloads:
        lines.append("Downloaded files:")
        for d in downloads:
            lines.append(f"  - {d['path']} ({d['bytes']} bytes)")
    return "\n".join(lines)


def format_tasks_list(data: Dict[str, Any]) -> str:
    items = data.get("data") or []
    if not items:
        return "No tasks found."
    lines = [
        f"- {t.get('id')} | {t.get('type')} | {t.get('status')} | ref={t.get('client_reference_id') or '-'} | created={t.get('created_at')}"
        for t in items
    ]
    if data.get("has_more"):
        lines.append(f"(more available; pass --starting-after {items[-1].get('id')})")
    return "\n".join(lines)


# ── Command execution helpers ──


def _finalize_task_execution(
    client: PixGTClient,
    payload: Dict[str, Any],
    args: argparse.Namespace,
    *,
    default_timeout: float = 600.0,
) -> int:
    if getattr(args, "estimate_only", False):
        est = client.estimate_task(payload)
        print_result(est, as_json=args.json, formatter=format_estimate)
        return EXIT_OK

    task, replayed = client.create_task(payload, idempotency_key=getattr(args, "idempotency_key", None))
    if replayed:
        log_err(f"Idempotent replay: returning existing task {task.get('id')}")
    else:
        log_err(f"Created task {task.get('id')} (status={task.get('status')})")

    task_id = str(task.get("id") or "")
    downloads: List[Dict[str, Any]] = []
    try:
        if not getattr(args, "no_wait", False):
            timeout = args.timeout if getattr(args, "timeout", None) is not None else default_timeout
            task = client.wait_for_task(
                task_id,
                poll_interval=getattr(args, "poll_interval", 5.0),
                timeout=timeout,
            )

        if getattr(args, "out_dir", None) and task.get("status") in {"succeeded", "partially_succeeded"}:
            downloads = client.download_task_outputs(
                task,
                Path(args.out_dir),
                prefix=getattr(args, "ref", None),
                save_cover=bool(getattr(args, "save_cover", False)),
            )
    except PixGTError as exc:
        # The task exists from here on: never report it like a plain failure the caller might resubmit.
        raise _after_creation_error(exc, task_id, out_dir=getattr(args, "out_dir", None))

    result_obj = {"task": task, "downloads": downloads} if downloads else task
    print_result(result_obj, as_json=args.json, formatter=format_task)

    status = task.get("status")
    if status == "failed":
        return EXIT_ERROR
    if status == "partially_succeeded":
        return EXIT_PARTIAL
    return EXIT_OK


def _parse_bool_cell(val: Any) -> bool:
    return str(val or "").strip().lower() in {"1", "true", "yes", "y"}


def format_batch_estimate(summary: Dict[str, Any]) -> str:
    lines = [
        f"Batch items:   {summary.get('count', 0)}",
        f"Total points:  {summary.get('total_points', 0)}",
        f"Balance:       {summary.get('balance', '-')}",
        f"Affordable:    {summary.get('affordable')}",
    ]
    for item in summary.get("items") or []:
        lines.append(f"  - {item.get('key')} [{item.get('type')}]: {item.get('points')} pts")
    return "\n".join(lines)


def format_batch_summary(summary: Dict[str, Any]) -> str:
    lines = [
        f"Batch total:     {summary.get('total', 0)}",
        f"Succeeded:       {summary.get('succeeded', 0)}",
        f"Partial:         {summary.get('partially_succeeded', 0)}",
        f"Failed/Error:    {summary.get('failed', 0)}",
        f"Pending/Unknown: {summary.get('pending', 0)}  (resume with --resume; never resubmit these)",
        f"Net points used: {summary.get('net_points', 0)}",
    ]
    for r in summary.get("results") or []:
        tag = r.get("task_id") or "-"
        dl_count = len(r.get("downloads") or [])
        extra = f", {dl_count} file(s)" if dl_count else ""
        err = f" ({(r.get('error') or {}).get('code') or (r.get('error') or {}).get('message')})" if r.get("error") else ""
        lines.append(f"  - {r.get('key')}: {r.get('status')} [{tag}]{extra}{err}")
    return "\n".join(lines)


def _load_batch_specs(
    input_path: Path,
    client: PixGTClient,
    region: str,
    *,
    skip_build_keys: Optional[Sequence[str]] = None,
) -> List[Tuple[str, Optional[Dict[str, Any]]]]:
    """Load batch specs from JSON or CSV, returning list of (item_key, task_payload).

    Rows whose key is in ``skip_build_keys`` (e.g. already succeeded, tracked by task_id, or
    replayed from a recorded payload on ``--resume``) still participate in duplicate-key
    validation, but skip image uploads and payload reconstruction.
    """
    if not input_path.is_file():
        raise PixGTError(f"Batch input file not found: {input_path}", exit_code=EXIT_USAGE)

    skip_set = frozenset(skip_build_keys or ())
    suffix = input_path.suffix.lower()
    base_dir = input_path.parent
    specs: List[Tuple[str, Optional[Dict[str, Any]]]] = []

    if suffix == ".json":
        try:
            raw = json.loads(input_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PixGTError(f"Failed to parse JSON batch file '{input_path}': {exc}", code="invalid_json", exit_code=EXIT_USAGE)
        rows = raw.get("tasks") if isinstance(raw, dict) else raw
        if not isinstance(rows, list) or not rows:
            raise PixGTError("JSON batch file must be a non-empty array or {'tasks': [...]}", exit_code=EXIT_USAGE)
        for idx, item in enumerate(rows):
            if not isinstance(item, dict):
                raise PixGTError(f"Batch item #{idx} must be an object.", exit_code=EXIT_USAGE)
            key = str(item.get("client_reference_id") or f"row-{idx + 1}")
            if key in skip_set:
                specs.append((key, None))
                continue
            payload = json.loads(json.dumps(item))  # deep copy
            inp = payload.get("input")
            if isinstance(inp, dict) and isinstance(inp.get("images"), list):
                resolved_imgs: List[Dict[str, str]] = []
                for img in inp["images"]:
                    if isinstance(img, str):
                        resolved_imgs.extend(client.resolve_image_inputs([img], base_dir=base_dir))
                    elif isinstance(img, dict) and "file" in img:
                        resolved_imgs.extend(client.resolve_image_inputs([str(img["file"])], base_dir=base_dir))
                    elif isinstance(img, dict):
                        resolved_imgs.append(img)
                    else:
                        raise PixGTError(f"Invalid image entry in batch item #{idx}.", exit_code=EXIT_USAGE)
                inp["images"] = resolved_imgs
            specs.append((key, payload))
        return specs

    if suffix == ".csv":
        with input_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader):
                if not any(str(v or "").strip() for v in row.values()):
                    continue
                task_type = (row.get("type") or "product_suite").strip()
                sku = (row.get("sku") or row.get("client_reference_id") or f"row-{idx + 1}").strip()
                if sku in skip_set:
                    specs.append((sku, None))
                    continue
                raw_imgs = [x.strip() for x in re.split(r"[;|]+", row.get("images") or "") if x.strip()]
                resolved_imgs = client.resolve_image_inputs(raw_imgs, base_dir=base_dir) if raw_imgs else []
                size_obj = parse_size_args(
                    preset=(row.get("preset") or "").strip() or None,
                    exact_size=(row.get("size") or "").strip() or None,
                    tier=(row.get("tier") or "").strip() or None,
                    aspect_ratio=(row.get("aspect_ratio") or "").strip() or None,
                )
                watermark = _parse_bool_cell(row.get("watermark"))
                webhook_url = (row.get("webhook_url") or "").strip() or None

                if task_type == "product_suite":
                    mods = parse_modules([row.get("modules") or "main_image"])
                    spec_sz = parse_spec_size(row["spec_size"]) if (row.get("spec_size") or "").strip() else None
                    payload = build_product_suite_payload(
                        images=resolved_imgs,
                        modules=mods,
                        description=(row.get("description") or row.get("product_description") or "").strip() or None,
                        platform=(row.get("platform") or "").strip() or None,
                        language=(row.get("language") or "").strip() or None,
                        size=size_obj,
                        model=(row.get("model") or "").strip() or None,
                        scene_hint=(row.get("scene_hint") or "").strip() or None,
                        spec_size=spec_sz,
                        comparison_mode=(row.get("comparison_mode") or "").strip() or None,
                        festival_theme=(row.get("festival") or "").strip() or None,
                        watermark=watermark,
                        webhook_url=webhook_url,
                        client_reference_id=sku,
                    )
                elif task_type == "image_generation":
                    payload = build_image_generation_payload(
                        prompt=row.get("prompt") or "",
                        images=resolved_imgs or None,
                        count=int((row.get("n") or "1").strip()),
                        size=size_obj,
                        model=(row.get("model") or "").strip() or None,
                        watermark=watermark,
                        webhook_url=webhook_url,
                        client_reference_id=sku,
                    )
                elif task_type == "video_generation":
                    payload = build_video_generation_payload(
                        prompt=row.get("prompt") or "",
                        model=(row.get("model") or "").strip(),
                        mode=(row.get("mode") or "reference").strip(),
                        images=resolved_imgs or None,
                        duration=int(row["duration"]) if (row.get("duration") or "").strip() else None,
                        aspect_ratio=(row.get("aspect_ratio") or "").strip() or None,
                        resolution=(row.get("resolution") or "").strip() or None,
                        enhance=_parse_bool_cell(row.get("enhance")),
                        region=region,
                        watermark=watermark,
                        webhook_url=webhook_url,
                        client_reference_id=sku,
                    )
                else:
                    raise PixGTError(f"Unsupported task type '{task_type}' in CSV row #{idx + 1}.", exit_code=EXIT_USAGE)
                specs.append((sku, payload))
        if not specs:
            raise PixGTError("CSV batch file has no data rows.", exit_code=EXIT_USAGE)
        return specs

    raise PixGTError(f"Unsupported batch file extension '{suffix}'. Use .json or .csv.", exit_code=EXIT_USAGE)


def build_retry_payload(task: Dict[str, Any], *, webhook_url: Optional[str] = None) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Build a product_suite payload containing only the retryable failed modules of ``task``.

    Returns ``(None, [])`` when nothing is retryable.
    """
    if task.get("type") != "product_suite":
        raise PixGTError(
            f"retry-failed only supports 'product_suite' tasks (got '{task.get('type')}').",
            code="unsupported_task_type",
            exit_code=EXIT_USAGE,
        )
    failed_modules = [
        str(o["module"])
        for o in (task.get("outputs") or [])
        if o.get("status") == "failed"
        and o.get("module")
        and (o.get("error") or {}).get("retryable", False)
    ]
    if not failed_modules:
        return None, []

    orig_input = dict(task.get("input") or {})
    orig_input["modules"] = failed_modules
    payload: Dict[str, Any] = {"type": "product_suite", "input": orig_input}
    if task.get("watermark"):
        payload["watermark"] = True
    if task.get("client_reference_id"):
        payload["client_reference_id"] = task["client_reference_id"]
    if isinstance(task.get("metadata"), dict) and task["metadata"]:
        payload["metadata"] = task["metadata"]
    if webhook_url:
        payload["webhook_url"] = webhook_url
    return payload, failed_modules


def _default_batch_report_path(input_path: Path, out_dir: Optional[str]) -> Path:
    if out_dir:
        return Path(out_dir) / "batch_report.json"
    return input_path.with_name(f"{input_path.stem}.batch_report.json")


# Batch record statuses:
#   submitting  — payload + Idempotency-Key recorded, create request in flight
#   submitted / queued / processing — task exists, not finished
#   succeeded / partially_succeeded / failed — terminal task status
#   error       — local/API error; "task_id" present means the task exists (pending),
#                 error.code == submission_uncertain means it may exist (pending)
BATCH_PENDING_STATUSES = frozenset({"submitting", "submitted", "queued", "processing"})


def _batch_record_is_pending(rec: Dict[str, Any]) -> bool:
    status = rec.get("status")
    if status in BATCH_PENDING_STATUSES:
        return True
    if status == "error":
        return bool(rec.get("task_id")) or (rec.get("error") or {}).get("code") == "submission_uncertain"
    return False


def _batch_partial_source_task_id(prior: Dict[str, Any]) -> Optional[str]:
    """Return the task_id whose failed modules should be retried on --retry-partial, or None.

    Protects rows that already have succeeded modules from ever being rebuilt and submitted in full:
      - partially_succeeded (task_id is the partial task)
      - failed after a prior --retry-partial (task_id is the failed retry task covering only the failed subset)
      - error before a retry task was created (e.g. 402/429/interrupted on --retry-partial: task_id is absent,
        but retry_of still points to the partial task whose failed modules remain to be retried)
    """
    status = prior.get("status")
    task_id = prior.get("task_id")
    retry_of = prior.get("retry_of")
    if task_id and (status == "partially_succeeded" or (status == "failed" and retry_of)):
        return str(task_id)
    if not task_id and status == "error" and not _batch_record_is_pending(prior) and retry_of:
        return str(retry_of)
    return None


def _batch_row_skips_fresh_build(prior: Dict[str, Any]) -> bool:
    """Return True if resuming this row will never submit a freshly built payload from CSV/JSON."""
    status = prior.get("status")
    task_id = prior.get("task_id")
    if status == "succeeded":
        return True
    if task_id and _batch_record_is_pending(prior):
        return True
    if not task_id and _batch_record_is_pending(prior) and prior.get("idempotency_key") and isinstance(prior.get("payload"), dict):
        return True
    if _batch_partial_source_task_id(prior):
        return True
    return False


def cmd_batch(client: PixGTClient, args: argparse.Namespace, region: str) -> int:
    input_path = Path(args.file)

    prior_results: Dict[str, Dict[str, Any]] = {}
    if args.resume and not args.estimate_only:
        resume_path = Path(args.resume)
        if not resume_path.is_file():
            raise PixGTError(f"Resume report not found: {resume_path}", code="file_not_found", exit_code=EXIT_USAGE)
        try:
            prev = json.loads(resume_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise PixGTError(f"Failed to parse resume report '{resume_path}': {exc}", code="invalid_json", exit_code=EXIT_USAGE)
        # orphaned_results first, so a row that is back in the batch file is tracked again (results win on clash).
        for r in list(prev.get("orphaned_results") or []) + list(prev.get("results") or []):
            if isinstance(r, dict) and r.get("key"):
                prior_results[str(r["key"])] = r

    skip_build_keys = [k for k, r in prior_results.items() if _batch_row_skips_fresh_build(r)]
    specs = _load_batch_specs(input_path, client, region, skip_build_keys=skip_build_keys)

    seen_keys: Dict[str, int] = {}
    for idx, (key, _payload) in enumerate(specs):
        if key in seen_keys:
            raise PixGTError(
                f"Duplicate batch key '{key}' (items #{seen_keys[key] + 1} and #{idx + 1}). "
                "Each row needs a unique sku / client_reference_id so resume can track it.",
                code="duplicate_batch_key",
                exit_code=EXIT_USAGE,
            )
        seen_keys[key] = idx

    if args.estimate_only:
        total_points = 0
        items_est: List[Dict[str, Any]] = []
        last_balance: Optional[int] = None
        for key, payload in specs:
            assert payload is not None
            est = client.estimate_task(payload)
            pts = int(est.get("points") or 0)
            total_points += pts
            last_balance = est.get("balance")
            items_est.append({"key": key, "type": payload.get("type"), "points": pts})
        summary = {
            "count": len(specs),
            "total_points": total_points,
            "balance": last_balance,
            "affordable": (last_balance is not None and last_balance >= total_points),
            "items": items_est,
        }
        print_result(summary, as_json=args.json, formatter=format_batch_estimate)
        return EXIT_OK

    concurrency = max(1, min(int(args.concurrency), 30))
    if args.report:
        report_path = Path(args.report)
    elif args.resume:
        report_path = Path(args.resume)
    else:
        report_path = _default_batch_report_path(input_path, args.out_dir)
        log_err(f"Writing batch report to {report_path} (use --resume {report_path} to continue later)")

    report_lock = threading.Lock()
    results_by_idx: Dict[int, Dict[str, Any]] = {}

    # Rows present in the resume report but no longer in the batch file: keep them (with their task ids)
    # under "orphaned_results" so a later resume can still find them, but leave them out of the counts.
    spec_keys = {k for k, _ in specs}
    orphaned = [r for k, r in prior_results.items() if k not in spec_keys]
    if orphaned:
        log_err(
            f"Note: {len(orphaned)} row(s) in the resume report are not in {input_path.name} "
            "(kept under 'orphaned_results', not resumed): " + ", ".join(str(r.get("key")) for r in orphaned[:10])
        )

    def persist_report() -> None:
        ordered = [results_by_idx[i] for i in sorted(results_by_idx.keys())]
        report_obj = _summarize_batch(ordered)
        if orphaned:
            report_obj["orphaned_results"] = orphaned
        report_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = report_path.with_suffix(report_path.suffix + ".part")
        tmp.write_text(json.dumps(report_obj, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, report_path)

    def record(idx: int, rec: Dict[str, Any]) -> Dict[str, Any]:
        """Persist a row's state immediately, so a crash never loses a created task id."""
        with report_lock:
            results_by_idx[idx] = rec
            persist_report()
        return rec

    # Prior rows are recorded up front, so rows not reached this run keep their state in the report.
    for idx, (key, _payload) in enumerate(specs):
        if key in prior_results:
            results_by_idx[idx] = dict(prior_results[key], index=idx)

    def track(idx: int, key: str, task: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
        """Wait for / download an existing task. Errors keep task_id so the row stays resumable."""
        task_id = str(task.get("id"))
        rec = dict(base, task_id=task_id, status=task.get("status") or "submitted", cost=task.get("cost"))
        rec.pop("error", None)
        rec.pop("payload", None)  # task exists: the payload is no longer needed for safe recovery
        record(idx, rec)
        try:
            if not args.no_wait and task.get("status") not in TERMINAL_STATUSES:
                default_to = 900.0 if task.get("type") == "video_generation" else 600.0
                task = client.wait_for_task(
                    task_id,
                    poll_interval=args.poll_interval,
                    timeout=args.timeout if args.timeout is not None else default_to,
                )
            downloads: List[Dict[str, Any]] = list(base.get("downloads") or []) if base.get("retry_of") else []
            if args.out_dir and task.get("status") in {"succeeded", "partially_succeeded"}:
                sku_dir = safe_output_path(Path(args.out_dir), sanitize_filename_part(key, fallback=f"row_{idx + 1}"))
                fresh = client.download_task_outputs(task, sku_dir, prefix=key)
                paths = {d["path"] for d in fresh}
                downloads = [d for d in downloads if d.get("path") not in paths] + fresh
            rec = dict(rec, status=task.get("status"), cost=task.get("cost"), downloads=downloads)
            if task.get("error"):
                rec["error"] = task["error"]
            return record(idx, rec)
        except PixGTError as exc:
            return record(idx, dict(rec, status="error", error=_after_creation_error(exc, task_id).to_dict()["error"]))

    def submit(idx: int, key: str, payload: Dict[str, Any], idem: str, base: Dict[str, Any]) -> Dict[str, Any]:
        rec = dict(base, index=idx, key=key, status="submitting", idempotency_key=idem, payload=payload)
        rec.pop("error", None)
        rec.pop("task_id", None)
        record(idx, rec)
        try:
            task, replayed = client.create_task(payload, idempotency_key=idem)
        except PixGTError as exc:
            err = exc.to_dict()["error"]
            if exc.code != "submission_uncertain":
                rec.pop("payload", None)  # definitely not created: rebuild from the batch file next time
            return record(idx, dict(rec, status="error", error=err))
        if replayed:
            log_err(f"[{key}] Idempotent replay: recovered existing task {task.get('id')}")
        return track(idx, key, task, rec)

    def run_one(idx: int, key: str, payload: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if client.stop_event.is_set():
            return None
        prior = prior_results.get(key)
        base: Dict[str, Any] = {"index": idx, "key": key}
        if prior:
            status = prior.get("status")
            task_id = prior.get("task_id")
            if status == "succeeded":
                log_err(f"[skip] {key}: already succeeded")
                return None
            if task_id and _batch_record_is_pending(prior):
                log_err(f"[resume] {key}: tracking existing task {task_id} (not resubmitting)")
                try:
                    task = client.get_task(str(task_id))
                except PixGTError as exc:
                    return record(idx, dict(prior, index=idx, status="error", error=_after_creation_error(exc, str(task_id)).to_dict()["error"]))
                return track(idx, key, task, dict(prior, index=idx))
            if not task_id and _batch_record_is_pending(prior) and prior.get("idempotency_key") and isinstance(prior.get("payload"), dict):
                # Outcome unknown last time: replay the exact recorded request with the same key,
                # preserving retry_of and prior downloads if this was a --retry-partial attempt.
                log_err(f"[resume] {key}: re-sending recorded request with its original Idempotency-Key")
                replay_base = dict(base)
                if prior.get("retry_of"):
                    replay_base["retry_of"] = prior["retry_of"]
                if prior.get("downloads"):
                    replay_base["downloads"] = list(prior["downloads"])
                return submit(idx, key, prior["payload"], str(prior["idempotency_key"]), replay_base)
            # partially_succeeded, a retry task that failed again, or a --retry-partial attempt rejected before
            # creating a task (e.g. 402/429/interrupted): retry only the failed modules, never the whole row
            # (succeeded modules were already paid for).
            partial_source_id = _batch_partial_source_task_id(prior)
            if partial_source_id:
                if not args.retry_partial:
                    log_err(f"[skip] {key}: {status} (task {partial_source_id}); pass --retry-partial to retry only its failed modules")
                    return None
                try:
                    task = client.get_task(partial_source_id)
                    retry_payload, mods = build_retry_payload(task)
                except PixGTError as exc:
                    log_err(f"[skip] {key}: cannot build retry for {partial_source_id}: {exc.message}")
                    return None
                if not retry_payload:
                    log_err(f"[skip] {key}: no retryable failed modules on {partial_source_id}")
                    return None
                log_err(f"[retry] {key}: retrying {', '.join(mods)} from {partial_source_id}")
                base = dict(base, retry_of=partial_source_id, downloads=prior.get("downloads") or [])
                return submit(idx, key, retry_payload, f"retry-{uuid.uuid4().hex}", base)
        assert payload is not None
        return submit(idx, key, payload, f"batch-{uuid.uuid4().hex}", base)

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=concurrency)
    try:
        futures = [pool.submit(run_one, idx, key, payload) for idx, (key, payload) in enumerate(specs)]
        for fut in concurrent.futures.as_completed(futures):
            fut.result()
    except KeyboardInterrupt:
        client.stop_event.set()
        log_err("Interrupted: letting in-flight submissions record their task ids, then stopping...")
        pool.shutdown(wait=True)
        with report_lock:
            persist_report()
        log_err(f"Report saved. Continue with: --resume {report_path}")
        raise
    finally:
        pool.shutdown(wait=True)

    with report_lock:
        persist_report()
        ordered = [results_by_idx[i] for i in sorted(results_by_idx.keys())]
    summary = _summarize_batch(ordered)
    summary["report"] = str(report_path)
    printable = dict(summary, results=[{k: v for k, v in r.items() if k != "payload"} for r in ordered])
    print_result(printable, as_json=args.json, formatter=format_batch_summary)
    if summary["pending"] > 0:
        return EXIT_PENDING
    if summary["failed"] > 0:
        return EXIT_ERROR
    if summary["partially_succeeded"] > 0:
        return EXIT_PARTIAL
    return EXIT_OK


def _summarize_batch(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    succeeded = sum(1 for r in results if r.get("status") == "succeeded")
    partial = sum(1 for r in results if r.get("status") == "partially_succeeded")
    pending = sum(1 for r in results if _batch_record_is_pending(r))
    failed = sum(1 for r in results if r.get("status") in {"failed", "error"} and not _batch_record_is_pending(r))
    net_points = sum(
        ((r.get("cost") or {}).get("points_charged", 0) or 0)
        - ((r.get("cost") or {}).get("points_refunded", 0) or 0)
        for r in results
    )
    return {
        "total": len(results),
        "succeeded": succeeded,
        "partially_succeeded": partial,
        "failed": failed,
        "pending": pending,
        "net_points": net_points,
        "results": results,
    }


def cmd_retry_failed(client: PixGTClient, args: argparse.Namespace) -> int:
    task = client.get_task(args.task_id)
    payload, failed_modules = build_retry_payload(task, webhook_url=args.webhook_url)
    if not payload:
        msg = "No retryable failed modules found on this task."
        print_result({"task_id": task.get("id"), "status": task.get("status"), "retried": False, "message": msg}, as_json=args.json)
        return EXIT_OK

    log_err(f"Retrying {len(failed_modules)} failed module(s) from {task.get('id')}: {', '.join(failed_modules)}")
    return _finalize_task_execution(client, payload, args, default_timeout=600.0)


# ── CLI Argument Parser ──


def _add_global_flags(parser: argparse.ArgumentParser, *, is_subparser: bool) -> None:
    default_unset = argparse.SUPPRESS if is_subparser else None
    parser.add_argument(
        "--region",
        choices=["cn", "global"],
        default=default_unset,
        help="API region: 'cn' (api.pixgt.cn) or 'global' (api.pixgt.com). Overrides PIXGT_REGION.",
    )
    parser.add_argument(
        "--lang",
        choices=["zh", "en"],
        default=argparse.SUPPRESS if is_subparser else os.environ.get("PIXGT_LANG", "en"),
        help="API error message language ('zh' or 'en').",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS if is_subparser else False,
        help="Output raw structured JSON on stdout (recommended for AI agents and scripts).",
    )
    parser.add_argument(
        "--http-timeout",
        type=float,
        default=argparse.SUPPRESS if is_subparser else 60.0,
        help="Per-request HTTP timeout in seconds (default: 60).",
    )


def _add_common_generation_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--watermark", action="store_true", help="Add visible platform watermark (free; default false).")
    parser.add_argument("--webhook-url", help="HTTPS webhook callback URL (<=512 chars).")
    parser.add_argument("--ref", dest="ref", help="Your business reference ID, e.g. SKU-10086 (<=64 chars).")
    parser.add_argument("--meta", action="append", default=[], help="Metadata key=value (repeatable, max 16).")
    parser.add_argument("--idempotency-key", help="Custom Idempotency-Key (<=64 chars; auto-generated if omitted).")
    parser.add_argument("--estimate-only", "--dry-run", dest="estimate_only", action="store_true", help="Call POST /tasks/estimate without creating a task or charging points.")
    parser.add_argument("--no-wait", action="store_true", help="Return immediately after task creation (202) without polling.")
    parser.add_argument("--poll-interval", type=float, default=5.0, help="Polling interval in seconds (default: 5).")
    parser.add_argument("--timeout", type=float, default=None, help="Max seconds to wait for task completion.")
    parser.add_argument("-o", "--out-dir", help="Directory to automatically download finished outputs.")


def _add_size_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", help="Platform size preset_id (see 'options --platform <id>').")
    parser.add_argument("--size", help="Exact output dimensions WxH, e.g. 1200x1600 (64..4096, ratio <= 3:1).")
    parser.add_argument("--tier", choices=list(IMAGE_TIERS), help="Resolution tier: auto, 1k, 2k, or 4k.")
    parser.add_argument("--aspect-ratio", help="Aspect ratio W:H (e.g. 1:1, 3:4, 16:9) used with --tier.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pixgt.py",
        description="PixGT / 流光AI Open API v1 zero-dependency CLI (reads PIXGT_API_KEY from env).",
    )
    parser.add_argument("--version", action="version", version=f"pixgt-cli {__version__}")
    _add_global_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=True)

    # account
    p_acc = sub.add_parser("account", help="Show enterprise account, limits, and current API key info.")
    _add_global_flags(p_acc, is_subparser=True)

    # balance
    p_bal = sub.add_parser("balance", help="Show shared enterprise point balance and key monthly budget.")
    _add_global_flags(p_bal, is_subparser=True)

    # models
    p_mod = sub.add_parser("models", help="List live models, capabilities, and point pricing for the current region.")
    p_mod.add_argument("--type", dest="model_type", choices=["image", "video"], help="Filter by 'image' or 'video'.")
    _add_global_flags(p_mod, is_subparser=True)

    # options
    p_opt = sub.add_parser("options", help="List product_suite modules, platforms, languages, festivals, and size presets.")
    p_opt.add_argument("--platform", help="Show size presets for a specific platform (e.g. taobao, amazon).")
    _add_global_flags(p_opt, is_subparser=True)

    # upload
    p_up = sub.add_parser("upload", help="Upload one or more local images (PNG/JPEG/WebP <=20MB) and return asset_id.")
    p_up.add_argument("files", nargs="+", help="Local image file path(s).")
    _add_global_flags(p_up, is_subparser=True)

    # estimate (raw JSON payload)
    p_est = sub.add_parser("estimate", help="Estimate points for a raw JSON task payload file (use '-' for stdin).")
    p_est.add_argument("--file", "-f", required=True, help="Path to JSON task request body, or '-' for stdin.")
    _add_global_flags(p_est, is_subparser=True)

    # suite
    p_suite = sub.add_parser("suite", help="Generate e-commerce product suite (product_suite).")
    p_suite.add_argument("-i", "--image", action="append", required=True, help="Product image: local path, asset_id, or https URL (repeatable, 1..6).")
    p_suite.add_argument("-m", "--modules", action="append", required=True, help="Comma-separated modules (e.g. main_image,selling_points,scene,spec) or 'all'.")
    p_suite.add_argument("-d", "--description", help="Product description (<=2000 chars).")
    p_suite.add_argument("--platform", choices=list(PLATFORMS), help="Target e-commerce platform.")
    p_suite.add_argument("--language", choices=list(LANGUAGES), help="In-image text language (ISO 639-1).")
    p_suite.add_argument("--model", default=None, help=argparse.SUPPRESS)
    _add_size_flags(p_suite)
    p_suite.add_argument("--scene-hint", help="Optional scene guidance for 'scene' module (<=60 chars).")
    p_suite.add_argument("--spec-size", help="Real product dimensions for 'spec' module: LxWxH[:cm|mm|in], e.g. 8x8x22:cm.")
    p_suite.add_argument("--comparison-mode", choices=list(COMPARISON_MODES), help="Comparison style for 'comparison' module.")
    p_suite.add_argument("--festival", help="Festival theme ID (see 'options') or 'custom'.")
    p_suite.add_argument("--festival-name", help="Custom festival name (<=24 chars, only with --festival custom).")
    p_suite.add_argument("--festival-prompt", help="Custom festival prompt (<=200 chars, only with --festival custom).")
    p_suite.add_argument("--festival-palette", help="Custom festival palette_id (only with --festival custom).")
    _add_common_generation_flags(p_suite)
    _add_global_flags(p_suite, is_subparser=True)

    # image
    p_img = sub.add_parser("image", help="Free-form image generation / editing (image_generation).")
    p_img.add_argument("-p", "--prompt", required=True, help="Image generation prompt (1..4000 chars).")
    p_img.add_argument("-i", "--image", action="append", default=[], help="Optional reference image: local path, asset_id, or https URL (0..10).")
    p_img.add_argument("-n", "--count", type=int, default=1, help="Number of images to generate (1..4, default: 1).")
    p_img.add_argument("--model", default=None, help=argparse.SUPPRESS)
    _add_size_flags(p_img)
    _add_common_generation_flags(p_img)
    _add_global_flags(p_img, is_subparser=True)

    # video
    p_vid = sub.add_parser("video", help="Product / creative video generation (video_generation).")
    p_vid.add_argument("-p", "--prompt", required=True, help="Video motion/scene prompt (1..4000 chars).")
    p_vid.add_argument("--model", required=True, help="Video model ID, e.g. magi2, happywan, seedance2.5-flash, or hailuo3 (run 'models --type video').")
    p_vid.add_argument("--mode", choices=list(VIDEO_MODES), default="reference", help="Video mode: reference (0..9 imgs), image_to_video (1 img), first_last_frame (2 imgs).")
    p_vid.add_argument("-i", "--image", action="append", default=[], help="Input frame/reference image(s): local path, asset_id, or https URL.")
    p_vid.add_argument("--duration", type=int, help="Video duration in seconds (see model capabilities).")
    p_vid.add_argument("--aspect-ratio", choices=list(VIDEO_ASPECT_RATIOS), help="Video aspect ratio.")
    p_vid.add_argument("--resolution", choices=list(VIDEO_RESOLUTIONS), help="Video resolution (depends on model).")
    p_vid.add_argument("--enhance", action="store_true", help="Enable super-resolution enhancement (+pts/sec; incompatible with 1080p/2k or --watermark).")
    p_vid.add_argument("--save-cover", action="store_true", help="Also download first-frame cover_url when -o is provided.")
    _add_common_generation_flags(p_vid)
    _add_global_flags(p_vid, is_subparser=True)

    # task
    p_task = sub.add_parser("task", help="Query a task by ID, optionally waiting and downloading outputs (auto-refreshes expired 403 URLs).")
    p_task.add_argument("task_id", help="Task ID (task_...).")
    p_task.add_argument("--wait", action="store_true", help="Poll until the task reaches a terminal status.")
    p_task.add_argument("--poll-interval", type=float, default=5.0, help="Polling interval in seconds (default: 5).")
    p_task.add_argument("--timeout", type=float, default=600.0, help="Max wait seconds when --wait is set.")
    p_task.add_argument("-o", "--out-dir", help="Download succeeded outputs to this directory.")
    p_task.add_argument("--save-cover", action="store_true", help="Also download video cover_url when -o is provided.")
    _add_global_flags(p_task, is_subparser=True)

    # tasks
    p_tasks = sub.add_parser("tasks", help="List Open API tasks in reverse chronological order.")
    p_tasks.add_argument("--type", dest="task_type", choices=["product_suite", "image_generation", "video_generation"])
    p_tasks.add_argument("--status", choices=["queued", "processing", "succeeded", "partially_succeeded", "failed"])
    p_tasks.add_argument("--ref", dest="client_reference_id", help="Filter by client_reference_id.")
    p_tasks.add_argument("--created-after", help="ISO-8601 timestamp lower bound.")
    p_tasks.add_argument("--created-before", help="ISO-8601 timestamp upper bound.")
    p_tasks.add_argument("--limit", type=int, default=20, help="Page size 1..100 (default: 20).")
    p_tasks.add_argument("--starting-after", help="Cursor task_id from the end of the previous page.")
    _add_global_flags(p_tasks, is_subparser=True)

    # retry-failed
    p_retry = sub.add_parser("retry-failed", help="Resubmit only retryable failed modules of a partially_succeeded product_suite task.")
    p_retry.add_argument("task_id", help="Original product_suite task ID (task_...).")
    p_retry.add_argument("--webhook-url", help="Optional HTTPS webhook callback URL for the retry task.")
    p_retry.add_argument("--idempotency-key", help="Custom Idempotency-Key for the retry task.")
    p_retry.add_argument("--estimate-only", "--dry-run", dest="estimate_only", action="store_true", help="Estimate retry cost without creating a task.")
    p_retry.add_argument("--no-wait", action="store_true", help="Do not wait for retry task completion.")
    p_retry.add_argument("--poll-interval", type=float, default=5.0, help="Polling interval in seconds (default: 5).")
    p_retry.add_argument("--timeout", type=float, default=600.0, help="Max wait seconds.")
    p_retry.add_argument("-o", "--out-dir", help="Download recovered outputs to this directory.")
    _add_global_flags(p_retry, is_subparser=True)

    # batch
    p_batch = sub.add_parser("batch", help="Run multiple tasks from a CSV or JSON file with bounded concurrency and resume support.")
    p_batch.add_argument("file", help="Path to .csv or .json batch specification.")
    p_batch.add_argument("--concurrency", type=int, default=3, help="Max concurrent in-flight tasks (1..30, default: 3).")
    p_batch.add_argument("--estimate-only", "--dry-run", dest="estimate_only", action="store_true", help="Estimate total points across the entire batch without spending.")
    p_batch.add_argument("--no-wait", action="store_true", help="Submit all tasks without polling.")
    p_batch.add_argument("--poll-interval", type=float, default=5.0, help="Polling interval in seconds (default: 5).")
    p_batch.add_argument("--timeout", type=float, default=None, help="Max wait seconds per task.")
    p_batch.add_argument("-o", "--out-dir", help="Download outputs into per-item subdirectories under this folder.")
    p_batch.add_argument("--report", help="Incremental JSON report path (default: <out-dir>/batch_report.json, or <input>.batch_report.json).")
    p_batch.add_argument("--resume", help="Resume from a prior JSON report: skips succeeded rows, re-tracks rows whose task already exists (never resubmits them), and re-sends uncertain submissions with their original Idempotency-Key.")
    p_batch.add_argument("--retry-partial", action="store_true", help="With --resume: for partially_succeeded rows, submit only their retryable failed modules (costs points). Without it those rows are skipped.")
    _add_global_flags(p_batch, is_subparser=True)

    # webhook-verify (offline utility)
    p_wh = sub.add_parser("webhook-verify", help="Verify a PixGT-Signature webhook header offline (reads PIXGT_WEBHOOK_SECRET from env).")
    p_wh.add_argument("--signature", required=True, help="Exact PixGT-Signature header value ('t=...,v1=...').")
    p_wh.add_argument("--body-file", required=True, help="Raw HTTP request body file, or '-' for stdin.")
    p_wh.add_argument("--tolerance", type=int, default=300, help="Timestamp tolerance in seconds (default: 300; 0 disables time check).")
    _add_global_flags(p_wh, is_subparser=True)

    return parser


def _report_interrupt(client: Optional["PixGTClient"], args: argparse.Namespace) -> int:
    """Ctrl-C handler: if a task was (or may have been) submitted, say how to recover without paying twice."""
    sub = client.last_submission if client is not None else None
    if not sub or args.command in {"batch"}:
        # batch persists every row's state itself and prints its own resume hint.
        log_err("Interrupted.")
        return EXIT_INTERRUPTED
    task_id = sub.get("task_id")
    idem = sub.get("idempotency_key")
    if task_id:
        out_dir = getattr(args, "out_dir", None)
        out_flag = f" -o {out_dir}" if out_dir else " -o <dir>"
        err = PixGTError(
            f"Interrupted while waiting for task {task_id}; the task may still be running server-side.",
            code="interrupted",
            exit_code=EXIT_PENDING,
            task_id=task_id,
            hint=f"Do NOT resubmit. Resume with: pixgt.py task {task_id} --wait{out_flag}",
        )
    else:
        err = PixGTError(
            "Interrupted during task submission; the task may or may not have been created.",
            code="submission_uncertain",
            exit_code=EXIT_PENDING,
            idempotency_key=idem,
            hint=(
                f"Do NOT resubmit with a new key. Re-run the SAME command adding '--idempotency-key {idem}' — "
                "it returns the existing task if one was created, otherwise creates it exactly once."
            ),
        )
    if getattr(args, "json", False):
        sys.stdout.write(json.dumps(err.to_dict(), ensure_ascii=False, indent=2) + "\n")
        sys.stdout.flush()
    log_err(f"Interrupted: {err.message}")
    if err.task_id:
        log_err(f"Task ID: {err.task_id}")
    if err.idempotency_key:
        log_err(f"Idempotency-Key: {err.idempotency_key}")
    log_err(f"Hint: {err.hint}")
    return err.exit_code


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client: Optional[PixGTClient] = None

    try:
        # Offline subcommand: does not require PIXGT_API_KEY
        if args.command == "webhook-verify":
            secret = os.environ.get("PIXGT_WEBHOOK_SECRET", "").strip()
            if not secret:
                raise PixGTError(
                    "PIXGT_WEBHOOK_SECRET environment variable is not set.",
                    code="missing_webhook_secret",
                    exit_code=EXIT_USAGE,
                )
            if args.body_file == "-":
                raw = sys.stdin.buffer.read()
            else:
                raw = Path(args.body_file).read_bytes()
            ok, detail = verify_webhook_signature(secret, raw, args.signature, tolerance_sec=args.tolerance)
            print_result({"valid": ok, "message": detail}, as_json=args.json, formatter=lambda d: f"{'OK' if d['valid'] else 'INVALID'}: {d['message']}")
            return EXIT_OK if ok else EXIT_ERROR

        api_key = get_api_key_from_env()
        region, base_url = resolve_base_url(args.region, api_key=api_key)
        client = PixGTClient(
            api_key,
            base_url,
            region=region,
            lang=args.lang,
            http_timeout=args.http_timeout,
        )

        if args.command == "account":
            print_result(client.get_account(), as_json=args.json, formatter=format_account)
            return EXIT_OK

        if args.command == "balance":
            print_result(client.get_balance(), as_json=args.json, formatter=format_balance)
            return EXIT_OK

        if args.command == "models":
            print_result(client.list_models(args.model_type), as_json=args.json, formatter=format_models)
            return EXIT_OK

        if args.command == "options":
            data = client.get_product_suite_options()
            print_result(data, as_json=args.json, formatter=lambda d: format_options(d, args.platform))
            return EXIT_OK

        if args.command == "upload":
            uploaded = [client.upload_asset(Path(f), use_cache=False) for f in args.files]
            result: Any = uploaded[0] if len(uploaded) == 1 else {"assets": uploaded}
            print_result(
                result,
                as_json=args.json,
                formatter=lambda d: "\n".join(
                    f"{a.get('id')} ({a.get('width', '?')}x{a.get('height', '?')}, {a.get('bytes', '?')} bytes, expires {a.get('expires_at', '-')})"
                    for a in (d["assets"] if isinstance(d, dict) and "assets" in d else [d])
                ),
            )
            return EXIT_OK

        if args.command == "estimate":
            try:
                raw_text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
                payload = json.loads(raw_text)
            except (OSError, ValueError) as exc:
                raise PixGTError(f"Failed to read/parse JSON payload '{args.file}': {exc}", code="invalid_json", exit_code=EXIT_USAGE)
            est = client.estimate_task(payload)
            print_result(est, as_json=args.json, formatter=format_estimate)
            return EXIT_OK

        if args.command == "suite":
            imgs = client.resolve_image_inputs(args.image)
            mods = parse_modules(args.modules)
            size_obj = parse_size_args(
                preset=args.preset,
                exact_size=args.size,
                tier=args.tier,
                aspect_ratio=args.aspect_ratio,
            )
            spec_sz = parse_spec_size(args.spec_size) if args.spec_size else None
            meta = parse_metadata(args.meta)
            payload = build_product_suite_payload(
                images=imgs,
                modules=mods,
                description=args.description,
                platform=args.platform,
                language=args.language,
                size=size_obj,
                model=args.model,
                scene_hint=args.scene_hint,
                spec_size=spec_sz,
                comparison_mode=args.comparison_mode,
                festival_theme=args.festival,
                festival_name=args.festival_name,
                festival_prompt=args.festival_prompt,
                festival_palette=args.festival_palette,
                watermark=args.watermark,
                webhook_url=args.webhook_url,
                client_reference_id=args.ref,
                metadata=meta,
            )
            return _finalize_task_execution(client, payload, args, default_timeout=600.0)

        if args.command == "image":
            imgs = client.resolve_image_inputs(args.image) if args.image else None
            size_obj = parse_size_args(
                preset=args.preset,
                exact_size=args.size,
                tier=args.tier,
                aspect_ratio=args.aspect_ratio,
            )
            meta = parse_metadata(args.meta)
            payload = build_image_generation_payload(
                prompt=args.prompt,
                images=imgs,
                count=args.count,
                size=size_obj,
                model=args.model,
                watermark=args.watermark,
                webhook_url=args.webhook_url,
                client_reference_id=args.ref,
                metadata=meta,
            )
            return _finalize_task_execution(client, payload, args, default_timeout=600.0)

        if args.command == "video":
            imgs = client.resolve_image_inputs(args.image) if args.image else None
            meta = parse_metadata(args.meta)
            payload = build_video_generation_payload(
                prompt=args.prompt,
                model=args.model,
                mode=args.mode,
                images=imgs,
                duration=args.duration,
                aspect_ratio=args.aspect_ratio,
                resolution=args.resolution,
                enhance=args.enhance,
                region=region,
                watermark=args.watermark,
                webhook_url=args.webhook_url,
                client_reference_id=args.ref,
                metadata=meta,
            )
            return _finalize_task_execution(client, payload, args, default_timeout=900.0)

        if args.command == "task":
            task = (
                client.wait_for_task(args.task_id, poll_interval=args.poll_interval, timeout=args.timeout)
                if args.wait
                else client.get_task(args.task_id)
            )
            downloads: List[Dict[str, Any]] = []
            if args.out_dir and task.get("status") in {"succeeded", "partially_succeeded"}:
                try:
                    downloads = client.download_task_outputs(
                        task,
                        Path(args.out_dir),
                        save_cover=bool(args.save_cover),
                    )
                except PixGTError as exc:
                    raise _after_creation_error(exc, args.task_id, out_dir=args.out_dir)
            res = {"task": task, "downloads": downloads} if downloads else task
            print_result(res, as_json=args.json, formatter=format_task)
            if task.get("status") == "failed":
                return EXIT_ERROR
            if task.get("status") == "partially_succeeded":
                return EXIT_PARTIAL
            return EXIT_OK

        if args.command == "tasks":
            if args.limit is not None and not (1 <= args.limit <= 100):
                raise PixGTError("--limit must be between 1 and 100.", code="invalid_parameter", exit_code=EXIT_USAGE)
            data = client.list_tasks(
                task_type=args.task_type,
                status=args.status,
                client_reference_id=args.client_reference_id,
                created_after=args.created_after,
                created_before=args.created_before,
                limit=args.limit,
                starting_after=args.starting_after,
            )
            print_result(data, as_json=args.json, formatter=format_tasks_list)
            return EXIT_OK

        if args.command == "retry-failed":
            return cmd_retry_failed(client, args)

        if args.command == "batch":
            return cmd_batch(client, args, region)

        raise PixGTError(f"Unknown command: {args.command}", exit_code=EXIT_USAGE)

    except PixGTError as exc:
        if getattr(args, "json", False):
            sys.stdout.write(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2) + "\n")
            sys.stdout.flush()
        else:
            code_tag = f"[{exc.code}] " if exc.code else ""
            param_tag = f" (param: {exc.param})" if exc.param else ""
            req_tag = f" [request_id: {exc.request_id}]" if exc.request_id else ""
            log_err(f"Error: {code_tag}{exc.message}{param_tag}{req_tag}")
            if exc.task_id:
                log_err(f"Task ID: {exc.task_id}")
            if exc.idempotency_key:
                log_err(f"Idempotency-Key: {exc.idempotency_key}")
            if exc.hint:
                log_err(f"Hint: {exc.hint}")
        return exc.exit_code
    except KeyboardInterrupt:
        return _report_interrupt(client, args)


if __name__ == "__main__":
    sys.exit(main())
