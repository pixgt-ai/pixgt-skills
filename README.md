# PixGT Skills (`pixgt-skills`)

[中文说明](README_CN.md) | [API Docs (Global)](https://docs.pixgt.com) | [API 文档（国内流光AI）](https://docs.pixgt.cn)

Official **Agent Skill** and **zero-dependency Python 3 CLI** for the [PixGT](https://docs.pixgt.com) / [流光AI](https://docs.pixgt.cn) Enterprise Open API v1.

Generate e-commerce product image suites (main hero, selling points, lifestyle scenes, detail close-ups, spec charts, white background, feature breakdowns, comparisons), free-form commercial images, and product showcase videos directly from AI coding agents (**Claude Code, OpenAI Codex, Cursor, OpenClaw, Antigravity**) or your terminal.

## Features

- **Standard Agent Skill (`skills/pixgt/SKILL.md`)**: Ready for one-command installation via `npx skills add`.
- **Zero third-party dependencies**: `skills/pixgt/scripts/pixgt.py` uses only the Python 3.8+ standard library (`pip install` not required).
- **Full Open API v1 coverage**: `suite`, `image`, `video`, `upload`, `estimate`, `task`, `tasks`, `retry-failed`, `batch`, `models`, `options`, `balance`, `account`, and offline `webhook-verify`.
- **Production-ready safety & reliability**:
  - Reads `PIXGT_API_KEY` strictly from environment variables (never CLI flags) and auto-redacts secrets from errors.
  - Automatic `Idempotency-Key` on task creation; timeouts, 5xx and "still being processed" responses are retried with the same key, so a task is never created twice.
  - Exit code `4` (with `task_id` / `idempotency_key` in the error) whenever a task may exist but its result is not known yet, so agents recover instead of resubmitting.
  - Free `--estimate-only` dry runs before spending enterprise points.
  - Automatic local image upload (`POST /assets`) with SHA-256 deduplication.
  - Automatic signed URL refresh on HTTP `403` expiry (~24h TTL).
  - `retry-failed` recovers only retryable failed modules on `partially_succeeded` suites.
  - Resumable CSV/JSON `batch` runner with bounded concurrency: task ids are saved as soon as tasks are created, and resume polls existing tasks instead of resubmitting them.

## Installation

### Option 1: Install as an Agent Skill (Recommended)

```bash
npx skills add pixgt-ai/pixgt-skills
```

### Option 2: Clone and Use the CLI Directly

```bash
git clone https://github.com/pixgt-ai/pixgt-skills.git
cd pixgt-skills
python3 skills/pixgt/scripts/pixgt.py --help
```

## Quick Start

### 1. Export Your Enterprise API Key

Issue an Enterprise API Key in the Enterprise Console → **Developer / API**. The CLI automatically detects the region from the key prefix — no extra region setting needed:

```bash
# Global edition (PixGT: auto-routes to https://api.pixgt.com/open/v1)
export PIXGT_API_KEY="pixgt_gl_..."

# Mainland China edition (流光AI: auto-routes to https://api.pixgt.cn/open/v1)
# export PIXGT_API_KEY="pixgt_cn_..."
```

> **Note**: `pixgt_gl_` (`api.pixgt.com`) and `pixgt_cn_` (`api.pixgt.cn`) are independent systems; keys do not cross regions.

### 2. Verify Connection, Balance & Live Models

```bash
python3 skills/pixgt/scripts/pixgt.py balance
python3 skills/pixgt/scripts/pixgt.py models
python3 skills/pixgt/scripts/pixgt.py options --platform amazon
```

### 3. Generate a 4-Image E-Commerce Product Suite

```bash
# Free cost estimate first (0 points charged)
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./product.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Active noise-cancelling wireless earbuds, 40h battery, USB-C fast charge" \
  --platform amazon \
  --language en \
  --preset amz_main \
  --spec-size 6.1x4.5x2.4:cm \
  --estimate-only

# Generate, poll until complete, and download outputs locally
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./product.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Active noise-cancelling wireless earbuds, 40h battery, USB-C fast charge" \
  --platform amazon \
  --language en \
  --preset amz_main \
  --spec-size 6.1x4.5x2.4:cm \
  --ref SKU-EARBUDS-01 \
  -o ./outputs/SKU-EARBUDS-01
```

### 4. Generate a Free-Form Commercial Image

```bash
python3 skills/pixgt/scripts/pixgt.py image \
  -p "Glass perfume bottle on white Carrara marble, warm morning sunlight, soft shadows" \
  -i ./perfume.jpg \
  -n 2 \
  --size 1200x1600 \
  -o ./outputs/perfume
```

### 5. Retry Only the Failed Modules

If a suite ends `partially_succeeded` (exit code `3`), succeeded images are already downloaded and failed modules are refunded. Retry only the failed modules (this costs points):

```bash
python3 skills/pixgt/scripts/pixgt.py retry-failed task_01JDQ8Z3K7M2V9X4R6T1B5N8C0 \
  -o ./outputs/SKU-EARBUDS-01
```

### 6. Generate a Product Showcase Video

```bash
python3 skills/pixgt/scripts/pixgt.py video \
  -p "Smooth orbital camera movement around wireless earbuds on minimalist wooden desk" \
  --model seedance2.0-fast \
  --mode image_to_video \
  -i ./outputs/SKU-EARBUDS-01/SKU-EARBUDS-01_0_main_image.png \
  --duration 5 \
  --aspect-ratio 9:16 \
  --resolution 720p \
  -o ./outputs/video
```

### 7. Batch Process SKUs from CSV / JSON

```bash
# Estimate total batch points first
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --estimate-only

# Execute with bounded concurrency; the report is updated as each task is created
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv \
  --concurrency 3 \
  -o ./outputs/batch \
  --report ./outputs/batch_report.json

# Continue after an interruption, timeout or failure (existing tasks are polled, not resubmitted)
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv \
  -o ./outputs/batch \
  --resume ./outputs/batch_report.json
```

Pass `--json` on any command for machine-readable JSON output on `stdout` (progress logs are written to `stderr`).

## Repository Structure

```text
pixgt-skills/
├── README.md
├── README_CN.md
├── LICENSE
├── SECURITY.md
├── skills/
│   └── pixgt/
│       ├── SKILL.md                     # Agent Skill instructions
│       ├── scripts/
│       │   └── pixgt.py                 # Zero-dependency Python 3 CLI
│       └── references/
│           ├── api-reference.md         # Protocol, enums, limits & error codes
│           └── workflows.md             # E-commerce & batch recipes
├── scripts/
│   └── security_check.py                # Pre-publish secret & hygiene scanner
└── tests/
    └── test_pixgt_cli.py                # Offline end-to-end mock test suite
```

## Development & Verification

```bash
python3 scripts/security_check.py
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
