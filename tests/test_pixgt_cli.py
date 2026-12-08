#!/usr/bin/env python3
"""Offline unit and end-to-end mock HTTP tests for skills/pixgt/scripts/pixgt.py."""

from __future__ import annotations

import hashlib
import hmac
import http.server
import io
import json
import os
import pathlib
import socketserver
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "pixgt" / "scripts"))

import pixgt  # noqa: E402

pixgt.DEFAULT_SLEEP_FN = lambda _seconds: None  # offline tests never really wait

# Minimal valid 1x1 PNG bytes
MINI_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


class _MockServerState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.requests: List[Dict[str, Any]] = []
        self.download_auth_headers: List[Optional[str]] = []
        self.asset_counter = 0
        self.task_counter = 0
        self.fail_next_create_503 = 0
        self.poll_counts: Dict[str, int] = {}
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.expired_once_urls: set = set()
        self.fail_sku_once: set = set()
        self.redirect_next_get = False
        # Scripted POST /tasks behaviours, consumed one per request:
        #   "409"             -> 409 idempotency_conflict "still being processed" (nothing created)
        #   "503"             -> 503 (nothing created)
        #   "create_then_503" -> task IS created, but the client sees 503 (gateway timeout after creation)
        self.create_script: List[str] = []
        self.idem_tasks: Dict[str, str] = {}
        self.slow_refs: set = set()
        self.partial_refs: set = set()


class _ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def _make_handler(state: _MockServerState):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Request-Id", "req_test_001")
            if headers:
                for k, v in headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _record(self, method: str, body: bytes = b"") -> None:
            with state.lock:
                state.requests.append(
                    {
                        "method": method,
                        "path": self.path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "body": body,
                    }
                )

        def do_GET(self) -> None:  # noqa: N802
            # Signed media download routes (must NOT receive Authorization header)
            if self.path.startswith("/cdn/"):
                with state.lock:
                    state.download_auth_headers.append(self.headers.get("Authorization"))
                    if self.path in state.expired_once_urls:
                        state.expired_once_urls.remove(self.path)
                        self.send_response(403)
                        self.end_headers()
                        self.wfile.write(b"SignatureExpired")
                        return
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(MINI_PNG)))
                self.end_headers()
                self.wfile.write(MINI_PNG)
                return

            self._record("GET")

            if state.redirect_next_get:
                state.redirect_next_get = False
                self.send_response(302)
                self.send_header("Location", "https://evil.example.com/steal")
                self.end_headers()
                return

            if self.path == "/open/v1/account/balance":
                self._send_json(
                    200,
                    {
                        "object": "balance",
                        "points": {"total": 10000, "remaining": 8500, "used": 1500, "frozen": 0},
                        "api_key_budget": {"monthly_limit": 5000, "used_this_month": 200, "resets_at": "2026-12-01T00:00:00Z"},
                    },
                )
                return

            if self.path.startswith("/open/v1/models"):
                self._send_json(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": "auto",
                                "object": "model",
                                "type": "image",
                                "display_name": {"zh": "自动选择", "en": "Auto"},
                                "pricing": {"unit": "image", "points": {"auto": 10, "1k": 10, "2k": 15, "4k": 20}},
                            },
                            {
                                "id": "magi2",
                                "object": "model",
                                "type": "video",
                                "display_name": {"zh": "MAGI-2", "en": "MAGI-2"},
                                "capabilities": {"durations": {"min": 4, "max": 30}, "default_resolution": "1080p", "enhance": False},
                                "pricing": {"unit": "second", "points_per_second": {"1080p": 20}},
                            },
                            {
                                "id": "happywan",
                                "object": "model",
                                "type": "video",
                                "display_name": {"zh": "HappyWan", "en": "HappyWan"},
                                "capabilities": {"durations": {"min": 2, "max": 45}, "default_resolution": "720p", "enhance": True},
                                "pricing": {"unit": "second", "points_per_second": {"480p": 15, "720p": 25, "1080p": 40}},
                            },
                            {
                                "id": "seedance2.5-flash",
                                "object": "model",
                                "type": "video",
                                "display_name": {"zh": "即梦 Seedance 2.5 Flash", "en": "Seedance 2.5 Flash"},
                                "capabilities": {"durations": {"min": 4, "max": 30}, "default_resolution": "720p", "enhance": True},
                                "pricing": {"unit": "second", "points_per_second": {"480p": 20, "720p": 35}},
                            },
                            {
                                "id": "seedance2.0-fast",
                                "object": "model",
                                "type": "video",
                                "display_name": {"zh": "即梦 Seedance 2.0 Fast", "en": "Seedance 2.0 Fast"},
                                "pricing": {"unit": "second", "points_per_second": {"720p": 25}},
                            },
                        ],
                    },
                )
                return

            if self.path.startswith("/open/v1/tasks/"):
                task_id = self.path.split("/open/v1/tasks/", 1)[1].split("?", 1)[0]
                with state.lock:
                    task = state.tasks.get(task_id)
                    if not task:
                        self._send_json(404, {"error": {"type": "invalid_request_error", "code": "resource_not_found", "message": "not found"}})
                        return
                    count = state.poll_counts.get(task_id, 0) + 1
                    state.poll_counts[task_id] = count
                    # Transition from queued -> processing -> terminal
                    if task.get("_slow"):
                        resp = dict(task, status="processing", outputs=[])
                    elif count == 1 and task.get("_pending_polls", 0) > 0:
                        resp = dict(task, status="processing")
                    else:
                        resp = dict(task)
                        # On refresh after 403, replace expired URL with fresh URL
                        for out in resp.get("outputs") or []:
                            if isinstance(out.get("url"), str) and "/cdn/expired_" in out["url"] and count > 2:
                                out["url"] = out["url"].replace("/cdn/expired_", "/cdn/fresh_")
                    for k in [k for k in resp if k.startswith("_")]:
                        resp.pop(k)
                self._send_json(200, resp)
                return

            if self.path.startswith("/open/v1/tasks"):
                with state.lock:
                    items = [
                        {k: v for k, v in t.items() if not k.startswith("_")}
                        for t in state.tasks.values()
                    ]
                self._send_json(200, {"object": "list", "data": items, "has_more": False})
                return

            self._send_json(404, {"error": {"type": "invalid_request_error", "code": "resource_not_found", "message": "unknown path"}})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length > 0 else b""
            self._record("POST", body)

            if self.path == "/open/v1/assets":
                with state.lock:
                    state.asset_counter += 1
                    asset_id = f"asset_{state.asset_counter:026d}"
                self._send_json(
                    201,
                    {
                        "id": asset_id,
                        "object": "asset",
                        "mime_type": "image/png",
                        "width": 1,
                        "height": 1,
                        "bytes": len(MINI_PNG),
                        "expires_at": "2026-12-29T00:00:00Z",
                    },
                )
                return

            payload = json.loads(body.decode("utf-8")) if body else {}

            if self.path == "/open/v1/tasks/estimate":
                mods = payload.get("input", {}).get("modules") or [1]
                pts = 10 * len(mods)
                self._send_json(
                    200,
                    {
                        "object": "estimate",
                        "type": payload.get("type"),
                        "points": pts,
                        "balance": 8500,
                        "balance_after": 8500 - pts,
                        "affordable": True,
                        "breakdown": [{"item": str(m), "points": 10} for m in mods],
                    },
                )
                return

            if self.path == "/open/v1/tasks":
                with state.lock:
                    if state.fail_next_create_503 > 0:
                        state.fail_next_create_503 -= 1
                        self._send_json(503, {"error": {"type": "api_error", "code": "service_unavailable", "message": "try again"}})
                        return
                    behaviour = state.create_script.pop(0) if state.create_script else None
                    idem = self.headers.get("Idempotency-Key")
                    if behaviour == "409":
                        self._send_json(409, {"error": {"type": "invalid_request_error", "code": "idempotency_conflict", "message": "A request with this Idempotency-Key is still being processed"}})
                        return
                    if behaviour == "409_in_progress_code":
                        self._send_json(409, {"error": {"type": "invalid_request_error", "code": "idempotency_in_progress", "message": "busy"}})
                        return
                    if behaviour == "402":
                        self._send_json(402, {"error": {"type": "billing_error", "code": "insufficient_balance", "message": "not enough points"}})
                        return
                    if behaviour == "429":
                        self._send_json(429, {"error": {"type": "rate_limit_error", "code": "rate_limit_exceeded", "message": "slow down"}}, headers={"Retry-After": "1"})
                        return
                    if behaviour == "503":
                        self._send_json(503, {"error": {"type": "api_error", "code": "service_unavailable", "message": "try again"}})
                        return
                    if idem and idem in state.idem_tasks:
                        replay = dict(state.tasks[state.idem_tasks[idem]], status="queued", outputs=[])
                        for k in [k for k in replay if k.startswith("_")]:
                            replay.pop(k)
                        self._send_json(202, replay, headers={"Idempotent-Replayed": "true"})
                        return

                    ref = payload.get("client_reference_id")
                    state.task_counter += 1
                    task_id = f"task_{state.task_counter:026d}"
                    base_host = f"http://127.0.0.1:{self.server.server_address[1]}"

                    if ref and ref in state.partial_refs:
                        state.partial_refs.remove(ref)
                        mods = payload.get("input", {}).get("modules") or []
                        outs = [{"index": 0, "module": mods[0], "status": "succeeded", "url": f"{base_host}/cdn/{task_id}_0.png", "format": "png"}]
                        for i, m in enumerate(mods[1:], start=1):
                            outs.append({"index": i, "module": m, "status": "failed", "error": {"code": "generation_failed", "message": "err", "retryable": True}})
                        final_task = {
                            "id": task_id, "object": "task", "type": payload["type"], "status": "partially_succeeded",
                            "progress": {"total": len(mods), "succeeded": 1, "failed": len(mods) - 1, "pending": 0},
                            "input": payload["input"], "outputs": outs,
                            "cost": {"points_estimated": 10 * len(mods), "points_charged": 10 * len(mods), "points_refunded": 10 * (len(mods) - 1)},
                            "error": None, "watermark": False, "created_at": "2026-11-29T10:00:00Z", "completed_at": "2026-11-29T10:00:05Z",
                            "client_reference_id": ref, "metadata": {}, "_pending_polls": 0,
                        }
                    elif ref and ref in state.fail_sku_once:
                        state.fail_sku_once.remove(ref)
                        final_task = {
                            "id": task_id,
                            "object": "task",
                            "type": payload["type"],
                            "status": "failed",
                            "progress": {"total": 1, "succeeded": 0, "failed": 1, "pending": 0},
                            "input": payload["input"],
                            "outputs": [],
                            "cost": {"points_estimated": 10, "points_charged": 10, "points_refunded": 10},
                            "error": {"code": "generation_failed", "message": "temporary error", "retryable": True},
                            "watermark": bool(payload.get("watermark")),
                            "created_at": "2026-11-29T10:00:00Z",
                            "completed_at": "2026-11-29T10:00:05Z",
                            "client_reference_id": ref,
                            "metadata": payload.get("metadata") or {},
                            "_pending_polls": 0,
                        }
                    else:
                        mods = payload.get("input", {}).get("modules") or [None]
                        outputs = []
                        for idx, mod in enumerate(mods):
                            url_path = f"/cdn/expired_{task_id}_{idx}.png" if ref == "SKU-EXPIRE" else f"/cdn/{task_id}_{idx}.png"
                            if ref == "SKU-EXPIRE":
                                state.expired_once_urls.add(url_path)
                            entry: Dict[str, Any] = {
                                "index": idx,
                                "status": "succeeded",
                                "url": f"{base_host}{url_path}",
                                "format": "png",
                            }
                            if mod:
                                entry["module"] = mod
                            outputs.append(entry)
                        final_task = {
                            "id": task_id,
                            "object": "task",
                            "type": payload["type"],
                            "status": "succeeded",
                            "progress": {"total": len(outputs), "succeeded": len(outputs), "failed": 0, "pending": 0},
                            "input": payload["input"],
                            "outputs": outputs,
                            "cost": {"points_estimated": 10 * len(outputs), "points_charged": 10 * len(outputs), "points_refunded": 0},
                            "error": None,
                            "watermark": bool(payload.get("watermark")),
                            "created_at": "2026-11-29T10:00:00Z",
                            "completed_at": "2026-11-29T10:00:10Z",
                            "client_reference_id": ref,
                            "metadata": payload.get("metadata") or {},
                            "_pending_polls": 1,
                        }
                    if ref and ref in state.slow_refs:
                        final_task["_slow"] = True
                    state.tasks[task_id] = final_task
                    if idem:
                        state.idem_tasks[idem] = task_id
                    if behaviour == "create_then_503":
                        self._send_json(503, {"error": {"type": "api_error", "code": "service_unavailable", "message": "gateway timeout"}})
                        return

                created_resp = dict(final_task, status="queued", outputs=[])
                for k in [k for k in created_resp if k.startswith("_")]:
                    created_resp.pop(k)
                self._send_json(202, created_resp)
                return

            self._send_json(404, {"error": {"type": "invalid_request_error", "code": "resource_not_found", "message": "unknown"}})

    return Handler


def run_cli(argv: List[str], env: Dict[str, str]) -> Tuple[int, str, str]:
    old_env = os.environ.copy()
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    try:
        os.environ.clear()
        os.environ.update(env)
        with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            code = pixgt.main(argv)
        return code, stdout_buf.getvalue(), stderr_buf.getvalue()
    finally:
        os.environ.clear()
        os.environ.update(old_env)


class SecurityAndValidationTests(unittest.TestCase):
    def test_missing_api_key_returns_usage_error_json(self) -> None:
        code, out, _ = run_cli(["balance", "--json"], {})
        self.assertEqual(code, pixgt.EXIT_USAGE)
        parsed = json.loads(out)
        self.assertEqual(parsed["error"]["code"], "missing_api_key")

    def test_newline_in_api_key_rejected(self) -> None:
        code, out, _ = run_cli(["balance", "--json"], {"PIXGT_API_KEY": "bad\r\nX-Injected: 1"})
        self.assertEqual(code, pixgt.EXIT_USAGE)
        self.assertEqual(json.loads(out)["error"]["code"], "invalid_api_key")

    def test_secret_redaction(self) -> None:
        fake_cn = "pixgt_" + "cn_" + "a1b2c3d4e5f6" + ("X" * 43)
        fake_gl_test = "pixgt_" + "gl_test_" + "112233445566" + ("Z" * 43)
        fake_wh = "whsec_" + ("Y" * 32)
        raw = f"Header Authorization: Bearer {fake_cn} test={fake_gl_test} and secret {fake_wh}"
        redacted = pixgt.redact_secrets(raw)
        self.assertNotIn("a1b2c3d4e5f6", redacted)
        self.assertNotIn("112233445566", redacted)
        self.assertNotIn("YYYYYY", redacted)
        self.assertIn("REDACTED", redacted)

    def test_key_prefix_auto_routing_and_guards(self) -> None:
        cn_key = "pixgt_" + "cn_" + "a1b2c3d4e5f6" + ("A" * 43)
        gl_key = "pixgt_" + "gl_" + "a1b2c3d4e5f6" + ("B" * 43)
        cn_test = "pixgt_" + "cn_test_" + "a1b2c3d4e5f6" + ("C" * 43)
        gl_test = "pixgt_" + "gl_test_" + "a1b2c3d4e5f6" + ("D" * 43)

        # Production keys auto-route without PIXGT_REGION
        self.assertEqual(pixgt.resolve_base_url(None, api_key=cn_key), ("cn", "https://api.pixgt.cn/open/v1"))
        self.assertEqual(pixgt.resolve_base_url(None, api_key=gl_key), ("global", "https://api.pixgt.com/open/v1"))

        # Explicit conflicting region is blocked before any network call
        with self.assertRaises(pixgt.PixGTError) as ctx_mismatch:
            pixgt.resolve_base_url("global", api_key=cn_key)
        self.assertEqual(ctx_mismatch.exception.code, "region_mismatch")

        # Preview/test keys never accidentally hit production; require PIXGT_BASE_URL
        with self.assertRaises(pixgt.PixGTError) as ctx_preview:
            pixgt.resolve_base_url(None, api_key=cn_test)
        self.assertEqual(ctx_preview.exception.code, "preview_base_url_required")

        self.assertEqual(
            pixgt.resolve_base_url(None, base_url_override="https://preview.example.com/open/v1", api_key=gl_test),
            ("global", "https://preview.example.com/open/v1"),
        )

        # Legacy pgk_ keys carry no region: never guess, require an explicit region
        legacy = "pgk_" + "live_" + "a1b2c3d4e5f6_" + ("E" * 43)
        with self.assertRaises(pixgt.PixGTError) as ctx_legacy:
            pixgt.resolve_base_url(None, api_key=legacy)
        self.assertEqual(ctx_legacy.exception.code, "region_required")
        self.assertEqual(pixgt.resolve_base_url("cn", api_key=legacy), ("cn", "https://api.pixgt.cn/open/v1"))

    def test_url_security_enforces_https_externally(self) -> None:
        self.assertEqual(
            pixgt.validate_url_security("https://api.pixgt.cn/open/v1"),
            "https://api.pixgt.cn/open/v1",
        )
        self.assertEqual(
            pixgt.validate_url_security("http://127.0.0.1:8080/open/v1"),
            "http://127.0.0.1:8080/open/v1",
        )
        with self.assertRaises(pixgt.PixGTError):
            pixgt.validate_url_security("http://api.pixgt.cn/open/v1")

    def test_path_traversal_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(pixgt.PixGTError):
                pixgt.safe_output_path(pathlib.Path(tmp), "../../escape.png")

    def test_size_mutual_exclusion_and_bounds(self) -> None:
        with self.assertRaises(pixgt.PixGTError):
            pixgt.parse_size_args(preset="tb_main", exact_size="800x800")
        with self.assertRaises(pixgt.PixGTError):
            pixgt.parse_size_args(exact_size="4000x500")  # > 3:1
        self.assertEqual(pixgt.parse_size_args(aspect_ratio="3:4"), {"tier": "auto", "aspect_ratio": "3:4"})
        self.assertEqual(pixgt.parse_size_args(exact_size="1200x1600"), {"width": 1200, "height": 1600})

    def test_video_validation_rules(self) -> None:
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="orbit", model="seedance2.0-fast", mode="image_to_video", images=[]
            )
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="morph",
                model="hailuo3",
                mode="first_last_frame",
                images=[{"url": "https://example.com/a.png"}],
            )
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="orbit",
                model="seedance2.0-fast",
                resolution="1080p",
                enhance=True,
            )
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="orbit",
                model="seedance2.0-fast",
                region="global",
                watermark=True,
            )
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="orbit",
                model="seedance2.0-fast",
                region="cn",
                resolution="720p",
                enhance=True,
                watermark=True,
            )
        # New video models (magi2 / happywan / seedance2.5-flash)
        magi_payload = pixgt.build_video_generation_payload(
            prompt="orbit",
            model="magi2",
            mode="image_to_video",
            images=[{"url": "https://example.com/a.png"}],
            duration=10,
            aspect_ratio="9:16",
            resolution="1080p",
        )
        self.assertEqual(magi_payload["input"]["model"], "magi2")
        self.assertEqual(magi_payload["input"]["resolution"], "1080p")
        self.assertEqual(magi_payload["input"]["duration"], 10)
        with self.assertRaises(pixgt.PixGTError):
            pixgt.build_video_generation_payload(
                prompt="orbit", model="magi2", resolution="1080p", enhance=True
            )
        hw_payload = pixgt.build_video_generation_payload(
            prompt="long narrative",
            model="happywan",
            duration=45,
            resolution="720p",
            enhance=True,
        )
        self.assertEqual(hw_payload["input"]["model"], "happywan")
        self.assertEqual(hw_payload["input"]["duration"], 45)
        self.assertTrue(hw_payload["input"]["enhance"])
        sf_payload = pixgt.build_video_generation_payload(
            prompt="morph",
            model="seedance2.5-flash",
            mode="first_last_frame",
            images=[{"url": "https://example.com/a.png"}, {"url": "https://example.com/b.png"}],
            duration=15,
            resolution="720p",
        )
        self.assertEqual(sf_payload["input"]["model"], "seedance2.5-flash")
        self.assertEqual(sf_payload["input"]["mode"], "first_last_frame")

    def test_format_models_includes_video_capabilities(self) -> None:
        text = pixgt.format_models(
            {
                "data": [
                    {
                        "id": "magi2",
                        "type": "video",
                        "display_name": {"zh": "MAGI-2", "en": "MAGI-2"},
                        "capabilities": {"durations": {"min": 4, "max": 30}, "default_resolution": "1080p", "enhance": False},
                        "pricing": {"unit": "second", "points_per_second": {"1080p": 20}},
                    },
                    {
                        "id": "happywan",
                        "type": "video",
                        "display_name": {"zh": "HappyWan", "en": "HappyWan"},
                        "capabilities": {"durations": {"min": 2, "max": 45}, "default_resolution": "720p", "enhance": True},
                        "pricing": {"unit": "second", "points_per_second": {"480p": 15, "720p": 25, "1080p": 40}},
                    },
                ]
            }
        )
        self.assertIn("magi2 [video] (MAGI-2) | 1080p:20pt/s | 4-30s, default=1080p, enhance=no", text)
        self.assertIn("happywan [video] (HappyWan) | 480p:15pt/s, 720p:25pt/s, 1080p:40pt/s | 2-45s, default=720p, enhance=yes", text)

    def test_webhook_signature_verification(self) -> None:
        secret = "test_webhook_secret_unit"
        body = b'{"id":"evt_1","type":"task.succeeded"}'
        ts = 1700000000
        sig = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
        header = f"t={ts},v1={sig}"

        ok, _ = pixgt.verify_webhook_signature(secret, body, header, now_sec=ts + 10, tolerance_sec=300)
        self.assertTrue(ok)

        bad_body, _ = pixgt.verify_webhook_signature(secret, body + b" ", header, now_sec=ts + 10, tolerance_sec=300)
        self.assertFalse(bad_body)

        expired, _ = pixgt.verify_webhook_signature(secret, body, header, now_sec=ts + 500, tolerance_sec=300)
        self.assertFalse(expired)


class EndToEndMockHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = _MockServerState()
        self.server = _ThreadedHTTPServer(("127.0.0.1", 0), _make_handler(self.state))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.port}/open/v1"
        self.env = {
            "PIXGT_API_KEY": "unit_test_dummy_key",
            "PIXGT_REGION": "cn",
            "PIXGT_BASE_URL": self.base_url,
        }

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_global_flags_work_before_and_after_subcommand(self) -> None:
        c1, out1, _ = run_cli(["--json", "--region", "cn", "balance"], self.env)
        c2, out2, _ = run_cli(["balance", "--region", "cn", "--json"], self.env)
        self.assertEqual(c1, 0)
        self.assertEqual(c2, 0)
        self.assertEqual(json.loads(out1)["points"]["remaining"], 8500)
        self.assertEqual(json.loads(out2)["points"]["remaining"], 8500)

    def test_cross_origin_redirect_blocked_on_authenticated_request(self) -> None:
        self.state.redirect_next_get = True
        code, out, _ = run_cli(["balance", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_ERROR)
        self.assertEqual(json.loads(out)["error"]["code"], "redirect_blocked")

    def test_suite_upload_retry_poll_download_and_no_auth_on_cdn(self) -> None:
        self.state.fail_next_create_503 = 1
        with tempfile.TemporaryDirectory() as tmp:
            img_path = pathlib.Path(tmp) / "product.png"
            img_path.write_bytes(MINI_PNG)
            out_dir = pathlib.Path(tmp) / "out"

            # Patch sleep to avoid waiting during test
            orig_sleep = time.sleep
            time.sleep = lambda _: None
            try:
                code, out, _ = run_cli(
                    [
                        "suite",
                        "-i",
                        str(img_path),
                        "-m",
                        "main_image,scene",
                        "-d",
                        "Ceramic travel mug",
                        "--platform",
                        "taobao",
                        "--language",
                        "zh",
                        "--preset",
                        "tb_main",
                        "--spec-size",
                        "8x8x20:cm",
                        "--ref",
                        "SKU-MUG-1",
                        "--poll-interval",
                        "2",
                        "-o",
                        str(out_dir),
                        "--json",
                    ],
                    self.env,
                )
            finally:
                time.sleep = orig_sleep

            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual(res["task"]["status"], "succeeded")
            self.assertEqual(len(res["downloads"]), 2)
            for dl in res["downloads"]:
                self.assertTrue(pathlib.Path(dl["path"]).is_file())

            # Verify transient 503 retry reused the exact same Idempotency-Key
            create_reqs = [r for r in self.state.requests if r["method"] == "POST" and r["path"] == "/open/v1/tasks"]
            self.assertEqual(len(create_reqs), 2)
            self.assertEqual(
                create_reqs[0]["headers"]["idempotency-key"],
                create_reqs[1]["headers"]["idempotency-key"],
            )

            # Verify Authorization header was NEVER sent to CDN media downloads
            self.assertEqual(len(self.state.download_auth_headers), 2)
            self.assertTrue(all(h is None for h in self.state.download_auth_headers))

    def test_signed_url_403_triggers_automatic_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img_path = pathlib.Path(tmp) / "p.png"
            img_path.write_bytes(MINI_PNG)
            out_dir = pathlib.Path(tmp) / "out"
            orig_sleep = time.sleep
            time.sleep = lambda _: None
            try:
                code, out, _ = run_cli(
                    [
                        "suite",
                        "-i",
                        str(img_path),
                        "-m",
                        "main_image",
                        "--ref",
                        "SKU-EXPIRE",
                        "-o",
                        str(out_dir),
                        "--json",
                    ],
                    self.env,
                )
            finally:
                time.sleep = orig_sleep

            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual(len(res["downloads"]), 1)
            self.assertTrue(pathlib.Path(res["downloads"][0]["path"]).is_file())

    def test_retry_failed_submits_only_retryable_failed_modules(self) -> None:
        task_id = "task_00000000000000000000000099"
        base_host = f"http://127.0.0.1:{self.port}"
        self.state.tasks[task_id] = {
            "id": task_id,
            "object": "task",
            "type": "product_suite",
            "status": "partially_succeeded",
            "progress": {"total": 3, "succeeded": 1, "failed": 2, "pending": 0},
            "input": {
                "images": [{"asset_id": "asset_00000000000000000000000001"}],
                "modules": ["main_image", "scene", "detail"],
                "platform": "taobao",
                "model": "auto",
            },
            "outputs": [
                {"index": 0, "module": "main_image", "status": "succeeded", "url": f"{base_host}/cdn/ok.png", "format": "png"},
                {"index": 1, "module": "scene", "status": "failed", "error": {"code": "generation_failed", "message": "err", "retryable": True}},
                {"index": 2, "module": "detail", "status": "failed", "error": {"code": "content_policy_violation", "message": "policy", "retryable": False}},
            ],
            "cost": {"points_estimated": 30, "points_charged": 30, "points_refunded": 20},
            "error": None,
            "watermark": False,
            "created_at": "2026-11-29T10:00:00Z",
            "completed_at": "2026-11-29T10:01:00Z",
            "client_reference_id": "SKU-PARTIAL",
            "metadata": {"batch": "b1"},
            "_pending_polls": 0,
        }

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp) / "recovered"
            orig_sleep = time.sleep
            time.sleep = lambda _: None
            try:
                code, out, _ = run_cli(["retry-failed", task_id, "-o", str(out_dir), "--json"], self.env)
            finally:
                time.sleep = orig_sleep

            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual(res["task"]["input"]["modules"], ["scene"])
            self.assertEqual(len(res["downloads"]), 1)

    def test_batch_csv_estimate_dedup_and_resume(self) -> None:
        self.state.fail_sku_once.add("SKU-B")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            img_path = tmp_path / "shared.png"
            img_path.write_bytes(MINI_PNG)
            csv_path = tmp_path / "skus.csv"
            csv_path.write_text(
                "sku,images,modules,description,platform,language\n"
                "SKU-A,shared.png,\"main_image,scene\",Mug A,amazon,en\n"
                "   ,   ,   ,   ,   ,   \n"
                "SKU-B,shared.png,main_image,Mug B,amazon,en\n",
                encoding="utf-8",
            )
            report_path = tmp_path / "report.json"
            out_dir = tmp_path / "batch_out"

            # 1. Estimate only: 0 tasks created, upload deduplicated to 1 call
            c_est, out_est, _ = run_cli(["batch", str(csv_path), "--estimate-only", "--json"], self.env)
            self.assertEqual(c_est, 0)
            est = json.loads(out_est)
            self.assertEqual(est["total_points"], 30)
            self.assertEqual(self.state.asset_counter, 1)
            self.assertEqual(self.state.task_counter, 0)

            orig_sleep = time.sleep
            time.sleep = lambda _: None
            try:
                # 2. First run: SKU-A succeeds, SKU-B fails
                c1, out1, _ = run_cli(
                    ["batch", str(csv_path), "--concurrency", "2", "-o", str(out_dir), "--report", str(report_path), "--json"],
                    self.env,
                )
                self.assertEqual(c1, pixgt.EXIT_ERROR)
                s1 = json.loads(out1)
                self.assertEqual(s1["succeeded"], 1)
                self.assertEqual(s1["failed"], 1)

                # 3. Resume run: SKU-A skipped, SKU-B succeeds with fresh Idempotency-Key
                c2, out2, _ = run_cli(
                    ["batch", str(csv_path), "--concurrency", "2", "-o", str(out_dir), "--resume", str(report_path), "--json"],
                    self.env,
                )
                self.assertEqual(c2, 0)
                s2 = json.loads(out2)
                self.assertEqual(s2["succeeded"], 2)
                self.assertEqual(s2["failed"], 0)
            finally:
                time.sleep = orig_sleep

            # Total tasks created across run 1 + resume = 3 (SKU-A once, SKU-B twice)
            self.assertEqual(self.state.task_counter, 3)

    def test_malformed_json_estimate_returns_clean_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = pathlib.Path(tmp) / "bad.json"
            bad.write_text("{not-json", encoding="utf-8")
            code, out, _ = run_cli(["estimate", "-f", str(bad), "--json"], self.env)
            self.assertEqual(code, pixgt.EXIT_USAGE)
            self.assertEqual(json.loads(out)["error"]["code"], "invalid_json")

    def test_webhook_verify_cli_command(self) -> None:
        secret = "unit_test_wh_secret"
        body = b'{"id":"evt_1","type":"task.succeeded"}'
        ts = int(time.time())
        sig = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            body_file = pathlib.Path(tmp) / "event.json"
            body_file.write_bytes(body)
            code, out, _ = run_cli(
                ["webhook-verify", "--signature", f"t={ts},v1={sig}", "--body-file", str(body_file), "--json"],
                {"PIXGT_WEBHOOK_SECRET": secret},
            )
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["valid"])

    def test_image_model_hidden_in_help_but_transparently_passed(self) -> None:
        parser = pixgt.build_parser()
        for cmd in ("suite", "image"):
            sub = parser._subparsers._group_actions[0].choices[cmd]  # type: ignore[union-attr]
            help_text = sub.format_help()
            self.assertNotIn("--model", help_text)

        # Default image request omits input.model
        c_def, _, _ = run_cli(["image", "-p", "studio mug", "--estimate-only", "--json"], self.env)
        self.assertEqual(c_def, 0)
        est_reqs = [r for r in self.state.requests if r["path"] == "/open/v1/tasks/estimate"]
        body_def = json.loads(est_reqs[-1]["body"].decode("utf-8"))
        self.assertNotIn("model", body_def["input"])

        # Explicit --model is transparently forwarded
        c_exp, _, _ = run_cli(
            ["image", "-p", "studio mug", "--model", "custom-override-model", "--estimate-only", "--json"],
            self.env,
        )
        self.assertEqual(c_exp, 0)
        est_reqs = [r for r in self.state.requests if r["path"] == "/open/v1/tasks/estimate"]
        body_exp = json.loads(est_reqs[-1]["body"].decode("utf-8"))
        self.assertEqual(body_exp["input"]["model"], "custom-override-model")



class _MockServerCase(unittest.TestCase):
    """Mock Open API server + temp dir shared by the recovery test classes."""

    def setUp(self) -> None:
        self.state = _MockServerState()
        self.server = _ThreadedHTTPServer(("127.0.0.1", 0), _make_handler(self.state))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.env = {
            "PIXGT_API_KEY": "unit_test_dummy_key",
            "PIXGT_REGION": "cn",
            "PIXGT_BASE_URL": f"http://127.0.0.1:{self.port}/open/v1",
        }
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = pathlib.Path(self.tmp.name)
        self.img = self.tmp_path / "p.png"
        self.img.write_bytes(MINI_PNG)
        self._orig_sleep = time.sleep
        time.sleep = lambda _: None

    def tearDown(self) -> None:
        time.sleep = self._orig_sleep
        self.tmp.cleanup()
        self.server.shutdown()
        self.server.server_close()

    def _creates(self) -> List[Dict[str, Any]]:
        return [r for r in self.state.requests if r["method"] == "POST" and r["path"] == "/open/v1/tasks"]

    def _write_csv(self, rows: str) -> pathlib.Path:
        csv_path = self.tmp_path / "skus.csv"
        csv_path.write_text("sku,images,modules\n" + rows, encoding="utf-8")
        return csv_path


class NoDoubleChargeTests(_MockServerCase):
    """Regression tests for the double-charge and recovery fixes."""

    def test_timeout_after_creation_then_409_in_progress_recovers_same_task(self) -> None:
        # 1st attempt is created server-side but the client sees 503; 2nd sees "still processing"; 3rd replays.
        self.state.create_script = ["create_then_503", "409"]
        code, out, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--json"], self.env)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state.task_counter, 1)
        creates = self._creates()
        self.assertEqual(len(creates), 3)
        self.assertEqual(len({c["headers"]["idempotency-key"] for c in creates}), 1)
        self.assertEqual(json.loads(out)["status"], "succeeded")

    def test_first_409_with_other_body_is_not_waited_on(self) -> None:
        self.state.create_script = []
        # 409 whose message is NOT "still processing" on the very first attempt => plain error, no waiting.
        orig = pixgt.IDEMPOTENCY_IN_PROGRESS_RE
        pixgt.IDEMPOTENCY_IN_PROGRESS_RE = __import__("re").compile("never-matches")
        try:
            self.state.create_script = ["409"]
            code, out, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--json"], self.env)
        finally:
            pixgt.IDEMPOTENCY_IN_PROGRESS_RE = orig
        self.assertEqual(code, pixgt.EXIT_ERROR)
        self.assertEqual(json.loads(out)["error"]["code"], "idempotency_conflict")
        self.assertEqual(len(self._creates()), 1)

    def test_unknown_outcome_returns_exit_4_with_key_and_rerun_with_key_recovers(self) -> None:
        self.state.create_script = ["create_then_503", "503", "503", "503"]
        code, out, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PENDING)
        err = json.loads(out)["error"]
        self.assertEqual(err["code"], "submission_uncertain")
        key = err["idempotency_key"]
        self.assertIn(key, err["hint"])
        # Following the hint returns the already-created task instead of creating a second one.
        code2, out2, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--idempotency-key", key, "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        self.assertEqual(self.state.task_counter, 1)

    def test_poll_timeout_is_exit_4_with_task_id(self) -> None:
        self.state.slow_refs.add("SKU-SLOW")
        code, out, _ = run_cli(
            ["suite", "-i", str(self.img), "-m", "main_image", "--ref", "SKU-SLOW", "--timeout", "0", "--json"], self.env
        )
        self.assertEqual(code, pixgt.EXIT_PENDING)
        err = json.loads(out)["error"]
        self.assertEqual(err["code"], "poll_timeout")
        self.assertTrue(err["task_id"].startswith("task_"))
        self.assertIn("Do NOT resubmit", err["hint"])

    def test_non_image_file_with_png_extension_is_never_uploaded(self) -> None:
        fake = self.tmp_path / "secret.png"
        fake.write_text("-----not an image-----", encoding="utf-8")
        code, out, _ = run_cli(["suite", "-i", str(fake), "-m", "main_image", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_USAGE)
        self.assertEqual(json.loads(out)["error"]["code"], "unsupported_media_type")
        self.assertFalse([r for r in self.state.requests if r["path"] == "/open/v1/assets"])

    def test_retry_failed_file_name_keeps_canonical_module_position(self) -> None:
        self.state.partial_refs.add("SKU-P")
        out_dir = self.tmp_path / "o"
        code, out, _ = run_cli(
            ["suite", "-i", str(self.img), "-m", "main_image,scene", "--ref", "SKU-P", "-o", str(out_dir), "--json"], self.env
        )
        self.assertEqual(code, pixgt.EXIT_PARTIAL)
        task_id = json.loads(out)["task"]["id"]
        code2, out2, _ = run_cli(["retry-failed", task_id, "-o", str(out_dir), "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        names = sorted(p.name for p in out_dir.iterdir())
        self.assertEqual(names, ["SKU-P_0_main_image.png", "SKU-P_2_scene.png"])

    def test_image_outputs_with_same_ref_do_not_overwrite(self) -> None:
        out_dir = self.tmp_path / "img"
        for _ in range(2):
            code, out, _ = run_cli(["image", "-p", "mug", "--ref", "BANNER", "-o", str(out_dir), "--json"], self.env)
            self.assertEqual(code, 0, out)
        self.assertEqual(len(list(out_dir.iterdir())), 2)

    def test_batch_duplicate_keys_rejected(self) -> None:
        csv_path = self._write_csv("A,p.png,main_image\nA,p.png,scene\n")
        code, out, _ = run_cli(["batch", str(csv_path), "--estimate-only", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_USAGE)
        self.assertEqual(json.loads(out)["error"]["code"], "duplicate_batch_key")

    def test_batch_resume_tracks_existing_task_instead_of_resubmitting(self) -> None:
        self.state.slow_refs.add("SKU-SLOW")
        csv_path = self._write_csv("SKU-SLOW,p.png,main_image\nSKU-FAST,p.png,main_image\n")
        out_dir = self.tmp_path / "out"
        code, out, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--timeout", "0", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PENDING, out)
        summary = json.loads(out)
        # --timeout 0: both rows stop waiting while still processing; both task ids must be recorded.
        self.assertEqual(summary["pending"], 2)
        report = pathlib.Path(summary["report"])
        self.assertEqual(report, out_dir / "batch_report.json")  # default report path
        rows = {r["key"]: r for r in json.loads(report.read_text())["results"]}
        self.assertTrue(all(r["task_id"].startswith("task_") for r in rows.values()))
        self.assertTrue(all("payload" not in r for r in rows.values()))
        self.assertEqual(self.state.task_counter, 2)

        # Task finishes server-side; resume must poll it, not create a third task.
        with self.state.lock:
            self.state.tasks[rows["SKU-SLOW"]["task_id"]].pop("_slow")
        code2, out2, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        self.assertEqual(json.loads(out2)["succeeded"], 2)
        self.assertEqual(self.state.task_counter, 2)

    def test_batch_resume_replays_uncertain_submission_with_original_key(self) -> None:
        csv_path = self._write_csv("SKU-U,p.png,main_image\n")
        report = self.tmp_path / "r.json"
        self.state.create_script = ["create_then_503", "503", "503", "503"]
        code, out, _ = run_cli(["batch", str(csv_path), "--report", str(report), "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PENDING, out)
        first_key = self._creates()[0]["headers"]["idempotency-key"]
        code2, out2, _ = run_cli(["batch", str(csv_path), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        self.assertEqual(self.state.task_counter, 1)
        self.assertEqual(self._creates()[-1]["headers"]["idempotency-key"], first_key)

    def test_batch_resume_partial_requires_flag_and_retries_only_failed_modules(self) -> None:
        self.state.partial_refs.add("SKU-P")
        csv_path = self._write_csv('SKU-P,p.png,"main_image,scene,detail"\n')
        report = self.tmp_path / "r.json"
        code, _, _ = run_cli(["batch", str(csv_path), "--report", str(report), "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PARTIAL)
        # Plain resume: skipped, nothing new paid for.
        code2, _, _ = run_cli(["batch", str(csv_path), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code2, pixgt.EXIT_PARTIAL)
        self.assertEqual(self.state.task_counter, 1)
        # Opt-in: only the failed modules are resubmitted.
        code3, out3, _ = run_cli(["batch", str(csv_path), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code3, 0, out3)
        self.assertEqual(self.state.task_counter, 2)
        last_body = json.loads(self._creates()[-1]["body"].decode("utf-8"))
        self.assertEqual(last_body["input"]["modules"], ["scene", "detail"])
        row = json.loads(out3)["results"][0]
        self.assertTrue(row["retry_of"].startswith("task_"))

    def test_409_idempotency_in_progress_code_waits_without_message_match(self) -> None:
        # Opaque message ("busy") does NOT match the legacy text regex, yet code=idempotency_in_progress
        # must still wait and recover without creating a second task.
        self.state.create_script = ["409_in_progress_code"]
        code, out, _ = run_cli(["image", "-p", "mug", "--json"], self.env)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state.task_counter, 1)
        creates = self._creates()
        self.assertEqual(len(creates), 2)
        self.assertEqual(creates[0]["headers"]["idempotency-key"], creates[1]["headers"]["idempotency-key"])

    def test_batch_resume_skips_reuploading_images_for_completed_or_tracked_rows(self) -> None:
        self.state.slow_refs.add("SKU-SLOW")
        csv_path = self._write_csv("SKU-SLOW,p.png,main_image\nSKU-FAST,p.png,main_image\n")
        out_dir = self.tmp_path / "out_no_reupload"
        code, out, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--timeout", "0", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PENDING, out)
        uploads_before_resume = self.state.asset_counter
        self.assertEqual(uploads_before_resume, 1)
        report = pathlib.Path(json.loads(out)["report"])
        rows = {r["key"]: r for r in json.loads(report.read_text())["results"]}
        with self.state.lock:
            self.state.tasks[rows["SKU-SLOW"]["task_id"]].pop("_slow")

        # Resume tracks both existing tasks and must make ZERO new POST /assets uploads.
        code2, out2, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        self.assertEqual(self.state.asset_counter, uploads_before_resume)

    def test_batch_resume_preserves_retry_of_and_downloads_on_uncertain_partial_retry(self) -> None:
        self.state.partial_refs.add("SKU-P2")
        csv_path = self._write_csv('SKU-P2,p.png,"main_image,scene"\n')
        out_dir = self.tmp_path / "out_p2"
        report = self.tmp_path / "r_p2.json"

        # 1) Initial partial run downloads main_image
        code, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--report", str(report), "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PARTIAL)
        orig_task_id = json.loads(report.read_text())["results"][0]["task_id"]

        # 2) --retry-partial hits submission_uncertain after server actually created retry task
        self.state.create_script = ["create_then_503", "503", "503", "503"]
        code2, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code2, pixgt.EXIT_PENDING)

        # 3) Plain --resume replays the uncertain retry task and preserves BOTH retry_of and original main_image download!
        code3, out3, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code3, 0, out3)
        self.assertEqual(self.state.task_counter, 2)
        row = json.loads(out3)["results"][0]
        self.assertEqual(row["retry_of"], orig_task_id)
        dl_names = sorted(pathlib.Path(d["path"]).name for d in row["downloads"])
        self.assertEqual(dl_names, ["SKU-P2_0_main_image.png", "SKU-P2_2_scene.png"])

    def test_create_task_409_wait_exits_promptly_on_stop_event(self) -> None:
        self.state.create_script = ["409_in_progress_code"] * 5
        sleeps: List[float] = []

        def fake_sleep(sec: float) -> None:
            sleeps.append(sec)
            client.stop_event.set()

        client = pixgt.PixGTClient("unit_test_dummy_key", self.env["PIXGT_BASE_URL"], region="cn", sleep_fn=fake_sleep)
        with self.assertRaises(pixgt.PixGTError) as ctx:
            client.create_task({"type": "image_generation", "input": {"prompt": "mug"}}, idempotency_key="idem-stop-1")
        self.assertEqual(ctx.exception.code, "submission_uncertain")
        self.assertEqual(ctx.exception.exit_code, pixgt.EXIT_PENDING)
        self.assertEqual(ctx.exception.idempotency_key, "idem-stop-1")
        self.assertEqual(len(sleeps), 1)


class InterruptAndOrphanTests(_MockServerCase):
    """Ctrl-C recovery hints and resume-report rows removed from the batch file."""

    def _raise_kbi(self, _seconds: float) -> None:
        raise KeyboardInterrupt

    def test_ctrl_c_while_waiting_reports_task_id_exit_4(self) -> None:
        self.state.slow_refs.add("SKU-SLOW")
        orig = pixgt.DEFAULT_SLEEP_FN
        pixgt.DEFAULT_SLEEP_FN = self._raise_kbi
        try:
            code, out, err = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--ref", "SKU-SLOW", "--json"], self.env)
        finally:
            pixgt.DEFAULT_SLEEP_FN = orig
        self.assertEqual(code, pixgt.EXIT_PENDING)
        e = json.loads(out)["error"]
        self.assertEqual(e["code"], "interrupted")
        self.assertTrue(e["task_id"].startswith("task_"))
        self.assertIn("task " + e["task_id"], e["hint"])
        self.assertEqual(self.state.task_counter, 1)

    def test_ctrl_c_during_submission_retry_reports_idempotency_key(self) -> None:
        self.state.create_script = ["create_then_503"]
        orig = pixgt.DEFAULT_SLEEP_FN
        pixgt.DEFAULT_SLEEP_FN = self._raise_kbi
        try:
            code, out, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--json"], self.env)
        finally:
            pixgt.DEFAULT_SLEEP_FN = orig
        self.assertEqual(code, pixgt.EXIT_PENDING)
        e = json.loads(out)["error"]
        self.assertEqual(e["code"], "submission_uncertain")
        key = e["idempotency_key"]
        self.assertEqual(self._creates()[0]["headers"]["idempotency-key"], key)
        code2, _, _ = run_cli(["suite", "-i", str(self.img), "-m", "main_image", "--idempotency-key", key, "--json"], self.env)
        self.assertEqual(code2, 0)
        self.assertEqual(self.state.task_counter, 1)

    def test_stop_before_any_request_reached_server_is_not_pending(self) -> None:
        self.state.create_script = ["429"]
        client = pixgt.PixGTClient("unit_test_dummy_key", self.env["PIXGT_BASE_URL"], region="cn",
                                   sleep_fn=lambda _s: client.stop_event.set())
        with self.assertRaises(pixgt.PixGTError) as ctx:
            client.create_task({"type": "image_generation", "input": {"prompt": "mug"}})
        self.assertEqual(ctx.exception.code, "interrupted")
        self.assertEqual(ctx.exception.exit_code, pixgt.EXIT_INTERRUPTED)
        self.assertEqual(self.state.task_counter, 0)

    def test_resume_keeps_rows_removed_from_batch_file_and_tracks_them_when_back(self) -> None:
        self.state.slow_refs.add("SKU-SLOW")
        full = self._write_csv("SKU-SLOW,p.png,main_image\nSKU-B,p.png,main_image\n")
        report = self.tmp_path / "r.json"
        code, _, _ = run_cli(["batch", str(full), "--report", str(report), "--timeout", "0", "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PENDING)
        slow_task = {r["key"]: r for r in json.loads(report.read_text())["results"]}["SKU-SLOW"]["task_id"]

        # Remove SKU-SLOW from the file: its task id must survive in the report, outside the counts.
        only_b = self._write_csv("SKU-B,p.png,main_image\n")
        code2, out2, _ = run_cli(["batch", str(only_b), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code2, 0, out2)
        rep = json.loads(report.read_text())
        self.assertEqual([r["key"] for r in rep["results"]], ["SKU-B"])
        self.assertEqual(rep["orphaned_results"][0]["task_id"], slow_task)

        # Put it back: resume tracks the original task instead of creating a new one.
        with self.state.lock:
            self.state.tasks[slow_task].pop("_slow")
        before = self.state.task_counter
        full = self._write_csv("SKU-SLOW,p.png,main_image\nSKU-B,p.png,main_image\n")
        code3, out3, _ = run_cli(["batch", str(full), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code3, 0, out3)
        self.assertEqual(self.state.task_counter, before)
        self.assertNotIn("orphaned_results", json.loads(report.read_text()))

    def test_retry_partial_pre_creation_error_never_resubmits_full_row(self) -> None:
        self.state.partial_refs.add("SKU-P402")
        csv_path = self._write_csv('SKU-P402,p.png,"main_image,scene,detail"\n')
        out_dir = self.tmp_path / "out_p402"
        report = self.tmp_path / "r_p402.json"

        # 1) Initial run succeeds on main_image, fails on scene & detail -> partially_succeeded.
        code, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--report", str(report), "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PARTIAL)
        orig_task_id = json.loads(report.read_text())["results"][0]["task_id"]
        uploads_after_run1 = self.state.asset_counter
        self.assertEqual(self.state.task_counter, 1)

        # 2) --retry-partial fails BEFORE creating a retry task (402 insufficient_balance):
        #    task_id is absent, status is "error", retry_of still points to orig_task_id.
        self.state.create_script = ["402"]
        code2, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code2, pixgt.EXIT_ERROR)
        self.assertEqual(self.state.task_counter, 1)
        row2 = json.loads(report.read_text())["results"][0]
        self.assertIsNone(row2.get("task_id"))
        self.assertEqual(row2["retry_of"], orig_task_id)
        self.assertEqual(row2["status"], "error")

        # 3) Plain --resume (without --retry-partial) MUST skip: zero new tasks, zero re-uploads!
        code3, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code3, pixgt.EXIT_ERROR)
        self.assertEqual(self.state.task_counter, 1)
        self.assertEqual(self.state.asset_counter, uploads_after_run1)

        # 4) --resume --retry-partial retries ONLY [scene, detail] and keeps original main_image download.
        code4, out4, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code4, 0, out4)
        self.assertEqual(self.state.task_counter, 2)
        self.assertEqual(self.state.asset_counter, uploads_after_run1)
        last_body = json.loads(self._creates()[-1]["body"].decode("utf-8"))
        self.assertEqual(last_body["input"]["modules"], ["scene", "detail"])
        row4 = json.loads(out4)["results"][0]
        self.assertEqual(row4["retry_of"], orig_task_id)
        dl_names = sorted(pathlib.Path(d["path"]).name for d in row4["downloads"])
        self.assertEqual(dl_names, ["SKU-P402_0_main_image.png", "SKU-P402_2_scene.png", "SKU-P402_3_detail.png"])

    def test_retry_partial_429_exhausted_never_resubmits_full_row(self) -> None:
        self.state.partial_refs.add("SKU-P429")
        csv_path = self._write_csv('SKU-P429,p.png,"main_image,scene"\n')
        out_dir = self.tmp_path / "out_p429"
        report = self.tmp_path / "r_p429.json"

        code, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--report", str(report), "--json"], self.env)
        self.assertEqual(code, pixgt.EXIT_PARTIAL)
        orig_task_id = json.loads(report.read_text())["results"][0]["task_id"]

        # Exhaust all 429 retries during --retry-partial (no retry task created).
        self.state.create_script = ["429", "429", "429", "429"]
        code2, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code2, pixgt.EXIT_ERROR)
        self.assertEqual(self.state.task_counter, 1)

        # Plain --resume must NOT rebuild and submit the whole row.
        code3, _, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--json"], self.env)
        self.assertEqual(code3, pixgt.EXIT_ERROR)
        self.assertEqual(self.state.task_counter, 1)

        # --resume --retry-partial submits ONLY the failed [scene] module.
        code4, out4, _ = run_cli(["batch", str(csv_path), "-o", str(out_dir), "--resume", str(report), "--retry-partial", "--json"], self.env)
        self.assertEqual(code4, 0, out4)
        self.assertEqual(self.state.task_counter, 2)
        last_body = json.loads(self._creates()[-1]["body"].decode("utf-8"))
        self.assertEqual(last_body["input"]["modules"], ["scene"])
        self.assertEqual(json.loads(out4)["results"][0]["retry_of"], orig_task_id)


if __name__ == "__main__":
    unittest.main()
