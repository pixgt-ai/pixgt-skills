# PixGT / 流光AI Open API v1 — Quick Reference

This reference summarizes the stable public protocol used by `scripts/pixgt.py`.
For live region-specific models, prices, and size presets, always run:

```bash
python3 scripts/pixgt.py models --json
python3 scripts/pixgt.py options --json
```

## Regions & Endpoints

| Region | Key Prefix (Auto-Routed) | Production Base URL | Documentation |
| :--- | :--- | :--- | :--- |
| `global` (International / PixGT) | `pixgt_gl_` | `https://api.pixgt.com/open/v1` | `https://docs.pixgt.com` |
| `cn` (Mainland China / 流光AI) | `pixgt_cn_` | `https://api.pixgt.cn/open/v1` | `https://docs.pixgt.cn` |

- `cn` and `global` are independent systems; API keys, assets, tasks, and point balances are isolated per region.
- The CLI automatically selects the matching endpoint from the key prefix (`pixgt_cn_` → `cn`, `pixgt_gl_` → `global`) without requiring `PIXGT_REGION`.
- Authentication: `Authorization: Bearer <PIXGT_API_KEY>`.
- Scopes: `tasks:write`, `tasks:read`, `assets:write`, `account:read`.

## Rate Limits & Quotas

| Dimension | Limit |
| :--- | :--- |
| Write requests (`POST /tasks`, `/tasks/estimate`, `/assets`) | 60 req/min per API key |
| Read requests (`GET /tasks`, `/models`, `/options/*`, `/account*`) | 600 req/min per API key |
| Enterprise concurrent in-flight tasks | Depends on the enterprise plan (check `account` → `limits.concurrent_tasks`) |
| Asset upload | PNG / JPEG / WebP, ≤ 20 MB, retained for 30 days |
| Result signed URLs (`outputs[].url`) | ~24 hours TTL; re-query `GET /tasks/{task_id}` for fresh URLs |

## Product Suite (`product_suite`) Enums

### Modules (`-m` / `input.modules`)

| Module ID | Meaning (EN) | Meaning (ZH) | Optional `module_options` |
| :--- | :--- | :--- | :--- |
| `main_image` | Main hero image | 主图 | — |
| `selling_points` | Key selling points infographic | 卖点图 | — |
| `scene` | Lifestyle usage scene | 场景图 | `--scene-hint` (≤60 chars) |
| `detail` | Craftsmanship / material close-up | 细节图 | — |
| `spec` | Dimension / specification diagram | 规格参数图 | `--spec-size LxWxH:cm\|mm\|in` |
| `white_background` | Pure white background listing shot | 白底图 | Exempt from festival atmosphere |
| `features` | Functional breakdown graphic | 功能图 | — |
| `comparison` | Comparison / before-after graphic | 对比图 | `--comparison-mode ordinary\|before_after\|pain_point` |

### Supported Platforms (`--platform`)

`amazon`, `taobao`, `pinduoduo`, `douyin`, `jd`, `temu`, `shopee`, `tiktok_shop`, `shein`, `aliexpress`, `shopify`, `ebay`, `etsy`, `lazada`

### Supported In-Image Text Languages (`--language`, ISO 639-1)

`en`, `zh`, `ja`, `ru`, `it`, `fr`, `es`, `de`, `ko`, `th`, `pt`, `ms`, `nl`, `pl`, `sv`, `tr`, `vi`, `id`

### Image Size Specification (`input.size`)

Choose **exactly one** form (mixing forms returns `400 invalid_parameter`):

1. **Platform preset**: `--preset <preset_id>` → `{"preset_id": "tb_main"}` (inspect valid IDs with `options --platform <id>`).
2. **Exact pixels**: `--size <WxH>` → `{"width": 1200, "height": 1600}` (each edge `64..4096`, aspect ratio ≤ `3:1`).
3. **Resolution tier (+ optional ratio)**: `--tier auto|1k|2k|4k` and optional `--aspect-ratio 3:4` → `{"tier": "2k", "aspect_ratio": "3:4"}`.

> Exact pixel dimensions and platform presets are priced by pixel tier (capped downward only; e.g. `800x800` is billed at `1k`, `2000x2000` at `2k`). Always verify exact costs with `--estimate-only` or `models`.

## Image & Video Models

- **Image tasks (`suite` / `image`)**: Do not pass a model parameter; the platform automatically selects the optimal model and bills by resolution tier (`1k` / `2k` / `4k`). Check live tier rates via `models --type image` or `--estimate-only`.
- **Video tasks (`video`)**: `--model` is required. Run `python3 scripts/pixgt.py models --type video` to inspect live durations, resolutions, and per-second point pricing.

### Active Video Models (Reference)

| `model` ID | Display Name | Resolutions & Rate (pts/sec) | Duration | `--enhance` (+2 pt/s) | Best For |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `magi2` | MAGI-2 | **`1080p`: 20** (fixed) | `4–30s` | No | **Recommended default**: native 1080p 25fps + synced audio, best 1080p value, supports human models |
| `happywan` | HappyWan | `480p`: 15 · **`720p`: 25** · `1080p`: 40 | `2–45s` | Yes (480p/720p) | Ultra-long clips up to 45s + synced audio, strong product/subject consistency, supports human models |
| `hailuo3` | Hailuo 3 | **`768p`: 20** · `2k`: 30 | `4–15s` | Yes (768p) | Native 2K output + built-in stereo audio |
| `seedance2.5-flash` | Seedance 2.5 Flash | `480p`: 20 · **`720p`: 35** | `4–30s` | Yes (480p/720p) | Fast 2.5 generation with synced audio (no 1080p; replaces retired `seedance2.0`) |
| `seedance2.5` | Seedance 2.5 | `480p`: 25 · **`720p`: 50** · `1080p`: 110 | `4–30s` | Yes (480p/720p) | Flagship 2.5 quality up to 1080p and 30s long-form clips |
| `seedance2.0-fast` | Seedance 2.0 Fast | `480p`: 12 · **`720p`: 25** · `1080p`: 55 | `4–15s` | Yes (480p/720p) | Balanced speed & quality for short product clips |
| `seedance2.0-mini` | Seedance 2.0 Mini | `480p`: 10 · **`720p`: 20** · `1080p`: 35 | `4–15s` | Yes (480p/720p) | Low-cost option for high-volume creative testing |

- Bold resolutions mark each model's default. All models above support `reference` (0–9 images), `image_to_video` (1 image), and `first_last_frame` (2 images), with aspect ratios `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `21:9`.
- **Legacy compatibility**: Retired `seedance2.0` is hidden from `models --type video`; existing callers passing `seedance2.0` are transparently upgraded to `seedance2.5-flash` (`1080p` falls back to `720p`).

## Watermark Behavior (`--watermark` / `watermark`)

- Top-level boolean, default `false` (no visible watermark). Free whether `true` or `false`.
- **Mainland China (`cn`) compliance**: Per GB 45438-2025, generated images in `cn` always retain AIGC implicit metadata (XMP) in the file regardless of `watermark` (`false` or `true`), with no visual impact.
- **Videos**: `watermark: true` burns the visible watermark into the video before terminal completion (adds ~30–60s). Not available in `global`, and cannot be combined with `--enhance`.

## Error Codes & Recommended Handling

| HTTP | `error.code` | Retryable? | Action |
| :---: | :--- | :---: | :--- |
| `400` | `invalid_parameter` / `invalid_image_url` / `unsupported_task_type` / `model_unavailable` | No | Fix the field named in `error.param`; inspect `models` / `options` |
| `400` | `content_policy_violation` | No | Revise prompt or source image before retrying |
| `401` | `missing_api_key` / `invalid_api_key` / `api_key_expired` / `api_key_disabled` | No | Check `PIXGT_API_KEY`, key status, and `--region` (`cn` vs `global`) |
| `402` | `insufficient_balance` / `key_budget_exceeded` | No | Top up enterprise points or raise key monthly budget |
| `403` | `insufficient_scope` / `enterprise_expired` / `api_access_disabled` | No | Check key scopes, enterprise subscription, and region availability |
| `409` | `idempotency_in_progress` | Yes | Earlier request with the same key is still being processed; the CLI waits and retries with the same key automatically |
| `409` | `idempotency_conflict` | No | Same `Idempotency-Key` was already used with a different request body; use a new key only if you intentionally changed the request |
| `413` | `file_too_large` | No | Compress or resize local image below 20 MB |
| `429` | `rate_limit_exceeded` / `concurrency_limit_exceeded` | Yes | Wait `Retry-After` seconds; lower `--concurrency` in batch mode |
| `500`/`503` | `internal_error` / `service_unavailable` | Yes | Retry safely with the same `Idempotency-Key` |
