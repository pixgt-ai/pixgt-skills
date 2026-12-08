<p align="center">
  <a href="https://www.pixgt.com/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-en-dark.png">
      <img src="docs/assets/logo-en-light.png" width="380" alt="PixGT Skills — AI E-Commerce Visual Studio">
    </picture>
  </a>
</p>

<p align="center">
  <strong>Give any AI coding agent studio-grade e-commerce product photography, showcase videos, and batch SKU visual pipelines — powered by <a href="https://www.pixgt.com/">PixGT</a> &amp; <a href="https://www.pixgt.cn/">流光AI</a>.</strong>
</p>

<p align="center">
  <a href="https://www.pixgt.com/"><img src="docs/assets/hero-banner-en.webp" width="100%" alt="PixGT Skills — One-Click E-Commerce Product Suites, Commercial Photography, Apparel Lookbooks & AI Showcase Videos via Agent Skill and Zero-Dependency Python CLI"></a>
</p>

<p align="center">
  <a href="https://github.com/pixgt-ai/pixgt-skills"><img src="https://img.shields.io/github/stars/pixgt-ai/pixgt-skills?style=flat-square&logo=github&color=2563EB" alt="GitHub Stars"></a>
  <a href="https://github.com/pixgt-ai/pixgt-skills/actions"><img src="https://img.shields.io/github/actions/workflow/status/pixgt-ai/pixgt-skills/ci.yml?style=flat-square&label=CI&color=0EA5E9" alt="CI Status"></a>
  <img src="https://img.shields.io/badge/Python-3.8%2B%20Zero--Dep-1D4ED8?style=flat-square&logo=python&logoColor=white" alt="Python 3.8+ Zero Dependencies">
  <img src="https://img.shields.io/badge/Open%20API-v1-2563EB?style=flat-square" alt="Open API v1">
  <img src="https://img.shields.io/badge/Marketplaces-14-0284C7?style=flat-square" alt="14 Marketplaces">
  <img src="https://img.shields.io/badge/Languages-18-0EA5E9?style=flat-square" alt="18 Languages">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0F172A?style=flat-square" alt="MIT License"></a>
</p>

<p align="center">
  <a href="https://www.pixgt.com/"><img src="https://img.shields.io/badge/Try%20Free-pixgt.com-2563EB?style=for-the-badge" alt="PixGT Official Website — Free Daily Credits"></a>
  <a href="https://www.pixgt.com/pricing/"><img src="https://img.shields.io/badge/Pricing-Get%20API%20Key-0284C7?style=for-the-badge" alt="PixGT Pricing & Enterprise API Plans"></a>
  <a href="https://www.pixgt.cn/"><img src="https://img.shields.io/badge/China-流光AI%20pixgt.cn-1D4ED8?style=for-the-badge" alt="流光AI Mainland China Official Website"></a>
  <a href="https://docs.pixgt.com/"><img src="https://img.shields.io/badge/Docs-docs.pixgt.com-0F172A?style=for-the-badge" alt="PixGT Open API Documentation"></a>
</p>

<p align="center">
  <a href="#demos">Video Demos</a> ·
  <a href="#showcase">Showcase Gallery</a> ·
  <a href="#pricing">Free Credits &amp; Pricing</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#cli-reference">CLI &amp; Safety</a> ·
  <a href="#ecosystem">Full Ecosystem</a>
</p>

<div align="center">

**English** · [简体中文](README_CN.md)

</div>

> [!TIP]
> **Free Daily Credits on Web · Credit Top-Ups & Enterprise API on Our Official Website**
>
> Every registered account on **[PixGT Official Website (`www.pixgt.com`)](https://www.pixgt.com/)** / **[PixGT Web Studio](https://app.pixgt.com/)** receives **daily free credits (50 credits/day)** plus new-user bonus credits to try AI product suites, Apparel Set, and showcase videos right in the browser.
>
> Need to **purchase credit packs** or activate an **Enterprise plan to issue Open API v1 keys (`pixgt_gl_` / `pixgt_cn_`)** for this CLI & AI Agent skill? Visit **[PixGT Pricing & Plans (`www.pixgt.com/pricing`) →](https://www.pixgt.com/pricing/)** (Mainland China: **[流光AI Official Website (`www.pixgt.cn`) →](https://www.pixgt.cn/)**).

---

## Why PixGT Skills?

**PixGT Skills (`pixgt-skills`)** is the official **Agent Skill** and **zero-dependency Python 3 CLI** for the [PixGT](https://www.pixgt.com) / [流光AI](https://www.pixgt.cn) Enterprise Open API v1.

Turn raw product photos into marketplace-ready image suites, editorial commercial scenes, and vertical showcase videos — directly inside your AI coding agent or CI/batch pipeline:

- **One Photo → Full Listing Suite (`pixgt suite`)**: Generate up to **8 structured e-commerce modules** (`main_image`, `selling_points`, `scene`, `detail`, `spec`, `white_background`, `features`, `comparison`) across **14 marketplaces** and **18 languages** in a single concurrent task.
- **Commercial Photography & Reference Editing (`pixgt image`)**: Place products into custom editorial scenes, adjust lighting, or generate styled ad creatives from 0–10 reference images at exact pixel dimensions (`WxH`) or `1K / 2K / 4K`.
- **AI Product & Fashion Showcase Videos (`pixgt video`)**: Transform product or lookbook images into ready-to-post `9:16` / `16:9` / `1:1` showcase videos (`image_to_video`, `first_last_frame`, `reference`) powered by **MAGI-2** (native `1080p` + audio), **HappyWan** (up to `45s` + audio), **Seedance 2.5 / 2.5 Flash**, and **Hailuo 3** (`2K` + stereo audio) — ready for TikTok, Amazon Hero Video, Reels, and DTC storefronts.
- **Production-Grade Safety Built In**: Pure Python 3.8+ standard library (zero `pip install`), strict env-only `PIXGT_API_KEY`, free `--estimate-only` dry runs, SHA-256 upload deduplication, automatic `Idempotency-Key` anti-double-charge protection, partial-failure `retry-failed`, and resumable CSV/JSON `batch` processing.

<a id="agents"></a>

### Works Seamlessly With Your AI Agents

Install once via `npx skills add pixgt-ai/pixgt-skills` — your agent automatically discovers `skills/pixgt/SKILL.md`, checks live platform presets, estimates costs for free before spending credits, and downloads finished visuals locally:

<p align="center">
  <img src="https://img.shields.io/badge/Claude%20Code-Supported-1E293B?style=for-the-badge" alt="Claude Code">
  <img src="https://img.shields.io/badge/OpenAI%20Codex-Supported-1E293B?style=for-the-badge" alt="OpenAI Codex">
  <img src="https://img.shields.io/badge/Cursor-Supported-1E293B?style=for-the-badge" alt="Cursor">
  <img src="https://img.shields.io/badge/OpenClaw-Supported-1E293B?style=for-the-badge" alt="OpenClaw">
  <img src="https://img.shields.io/badge/Antigravity-Supported-1E293B?style=for-the-badge" alt="Antigravity">
  <img src="https://img.shields.io/badge/Terminal%20%2F%20CI-Zero--Dep%20CLI-2563EB?style=for-the-badge" alt="Terminal & CI">
</p>

---

<a id="demos"></a>

## Watch PixGT in Action

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://static.pixgt.cn/pixgt/media/apparel_suite_promo_wide_en_v2.mp4">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/demo-promo-en.webp">
    <img src="docs/assets/demo-promo-en.gif" width="100%" alt="PixGT Apparel Set 48-second Official Film Preview">
  </picture>
</a>
<br>
<strong>Official Demo Film · 1 Flat-Lay → Full Lookbook, 18-Lang Size Charts &amp; Video</strong><br>
See how PixGT turns a single flat-lay photo into same-model studio shots, street editorials, mirror selfies, colorways, 4-grid details, visual size charts, and motion clips.<br>
<a href="https://static.pixgt.cn/pixgt/media/apparel_suite_promo_wide_en_v2.mp4">▶ Watch 48s Full HD Film (Direct MP4 with sound) →</a>
</td>
<td width="50%" valign="top">
<a href="https://static.pixgt.cn/pixgt/media/pixgt_platform_demo_en_intl_20261205_v2.mp4">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/demo-video-reel.webp">
    <img src="docs/assets/demo-video-reel.gif" width="100%" alt="PixGT AI Generated Commercial Product and Fashion Videos">
  </picture>
</a>
<br>
<strong>Live AI Showcase Videos · Generated via <code>pixgt video</code> &amp; PixGT Studio</strong><br>
Real unretouched outputs across footwear, skincare, and fashion — smooth orbital camera moves, realistic lighting, and natural fabric motion ready for TikTok, Reels &amp; Amazon.<br>
<a href="https://static.pixgt.cn/pixgt/media/pixgt_platform_demo_en_intl_20261205_v2.mp4">▶ Watch 2:49 Platform Walkthrough (Direct MP4 with sound) →</a>
</td>
</tr>
</table>

---

<a id="showcase"></a>

## Showcase Gallery — Everything You Can Generate

### 1. One-Click E-Commerce Product Suites (`pixgt suite`) & Commercial Scenes (`pixgt image`)

Every visual below is generated directly from a single raw product photo — ready for **Amazon, Shopify, TikTok Shop, Temu, Shopee, Lazada, AliExpress, SHEIN, eBay, Etsy, Taobao, JD, Pinduoduo, and Douyin**.

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/solutions/ai-product-image/"><img src="docs/assets/showcase-suite-beauty-en.webp" width="100%" alt="PixGT Product Suite Skincare Example"></a><br>
<strong>Skincare &amp; Cosmetics · Full Listing Suite</strong><br>
1 white-background bottle → sunlit bathroom lifestyle, realistic model in-hand shot, macro pump detail, and editorial flat-lay in one concurrent task.<br>
<a href="https://www.pixgt.com/solutions/ai-product-image/">Explore AI Product Photography Suite →</a>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/platforms/amazon-product-image/"><img src="docs/assets/showcase-suite-3c-en.webp" width="100%" alt="PixGT Product Suite 3C Earbuds Example"></a><br>
<strong>Consumer Electronics (3C) · Multi-Angle Suite</strong><br>
1 earbuds photo → workspace lifestyle, natural on-model wear, craftsmanship close-up, and high-contrast creative hero — sized to marketplace presets automatically.<br>
<a href="https://www.pixgt.com/platforms/amazon-product-image/">Amazon &amp; Marketplace Listing Guide →</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/tools/shoe-on-feet/"><img src="docs/assets/showcase-suite-footwear-en.webp" width="100%" alt="PixGT Product Suite Footwear Example"></a><br>
<strong>Footwear &amp; Streetwear · Listing &amp; Ad Kit</strong><br>
1 shoe packshot → natural on-foot wear, urban street lifestyle, knit-mesh detail close-up, and campaign hero visual ready for paid social and detail pages.<br>
<a href="https://www.pixgt.com/tools/shoe-on-feet/">Try AI Shoes On-Feet Tool →</a>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/tools/product-scene/"><img src="docs/assets/showcase-commercial-en.webp" width="100%" alt="PixGT Free-Form Commercial Photography Example"></a><br>
<strong>Free-Form Commercial Editing (<code>pixgt image</code>)</strong><br>
Pass 1–10 reference images + natural language to place candles on sunlit marble or style handbags on street-editorial models at exact custom pixel dimensions (<code>WxH</code>).<br>
<a href="https://www.pixgt.com/tools/product-scene/">Try AI Product Scene Generator →</a>
</td>
</tr>
</table>

<details>
<summary><strong>See the exact Agent prompts &amp; CLI commands behind these examples</strong></summary>

**Just tell your AI agent (Claude Code / Codex / Cursor / Antigravity):**
> *"Use PixGT to estimate and generate a 4-image Amazon English listing suite (`main_image`, `selling_points`, `scene`, `spec`) for `./earbuds.jpg` (dimensions 6.1×4.5×2.4 cm), then animate the scene image into a 5-second 9:16 vertical TikTok video."*

**Or run the zero-dependency CLI directly:**
```bash
# 1. Free cost estimate (0 points charged)
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Active noise-cancelling wireless earbuds, 40h battery, USB-C fast charge" \
  --platform amazon --language en --preset amz_main \
  --spec-size 6.1x4.5x2.4:cm \
  --estimate-only

# 2. Generate, poll, and download all 4 listing images locally
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Active noise-cancelling wireless earbuds, 40h battery, USB-C fast charge" \
  --platform amazon --language en --preset amz_main \
  --spec-size 6.1x4.5x2.4:cm \
  --ref SKU-EARBUDS-01 -o ./outputs/SKU-EARBUDS-01

# 3. Turn the generated scene shot into a native 1080p vertical product video
#    (Also try: happywan 2-45s, seedance2.5-flash 480p/720p, hailuo3 768p/2k, seedance2.5)
python3 skills/pixgt/scripts/pixgt.py video \
  -p "Smooth orbital camera movement around wireless earbuds on minimalist oak desk, warm daylight" \
  --model magi2 --mode image_to_video \
  -i ./outputs/SKU-EARBUDS-01/SKU-EARBUDS-01_2_scene.png \
  --duration 5 --aspect-ratio 9:16 --resolution 1080p \
  -o ./outputs/SKU-EARBUDS-01
```
</details>

---

<a id="ecosystem"></a>

### 2. Full PixGT Visual Ecosystem — Apparel Set (`NEW`) & 20+ Online Tools

Beyond the Open API v1 CLI (`suite`, `image`, `video`, `batch`), the full [PixGT](https://www.pixgt.com) / [流光AI](https://www.pixgt.cn) visual engine gives commerce teams specialized fashion pipelines and instant upload-and-go tools:

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/solutions/ai-apparel-suite/">
  <img src="docs/assets/showcase-apparel-set-en.webp" width="100%" alt="PixGT Apparel Set Showcase">
</a>
<br>
<strong>NEW Flagship · Apparel Set (<code>服装套图</code>)</strong><br>
Upload <strong>1 flat-lay garment photo</strong> → lock one consistent AI model for studio hero shots, outdoor editorials, viral mirror selfies, multi-colorways, 4-grid fabric details, <strong>18-language visual size guides</strong>, and matching short videos.<br>
<em>Live now on <a href="https://app.pixgt.com/desktop/apparelSuite">app.pixgt.com</a> / <a href="https://app.pixgt.cn/desktop/apparelSuite">app.pixgt.cn</a> (Open API endpoint on roadmap).</em>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.com/tools/">
  <img src="docs/assets/showcase-tools-en.webp" width="100%" alt="PixGT 20+ E-Commerce AI Tools">
</a>
<br>
<strong>20+ Upload-and-Go E-Commerce AI Tools</strong><br>
Instant single-purpose tools with zero prompting: <strong>Virtual Try-On</strong>, <strong>Global Model Localization</strong>, <strong>Jewelry &amp; Accessory Try-On</strong>, <strong>Shoes On Feet</strong>, <strong>SKU Color Changer</strong>, <strong>Watermark &amp; Object Remover</strong>, <strong>18-Language Image Translator</strong>, <strong>4× Upscaler</strong>, and <strong>Main Image Compliance</strong>.<br>
<a href="https://www.pixgt.com/tools/">Explore all 20+ tools →</a>
</td>
</tr>
</table>

---

<a id="architecture"></a>

## How It Works

```mermaid
flowchart TD
    A["AI Agent / Terminal<br/>Claude Code · Codex · Cursor · Antigravity"] -->|"Natural prompt or CLI"| B["skills/pixgt/scripts/pixgt.py<br/>Zero-Dep Python 3.8+"]
    C["CSV / JSON SKU Catalog"] -->|"pixgt batch --concurrency 3"| B

    subgraph Safety["Built-In Production Guardrails"]
      direction LR
      D["1. Auto Region Route<br/>pixgt_gl_ → api.pixgt.com<br/>pixgt_cn_ → api.pixgt.cn"] --> E["2. SHA-256 Upload Dedup<br/>& Free --estimate-only"] --> F["3. Idempotency-Key Guard<br/>Never Double-Charges"]
    end

    B --> D
    F -->|"HTTPS Open API v1"| G["PixGT / 流光AI Engine<br/>suite · image · video"]
    G -->|"Auto-Refresh 24h Signed URLs"| H["Local Output Folder<br/>Listings · Videos · batch_report.json"]
    G -.->|"Optional Webhook"| I["Offline HMAC Verify<br/>pixgt webhook-verify"]
```

---

<a id="pricing"></a>

## Free Daily Credits, Pricing & Getting Your API Key

`pixgt-skills` is free and MIT-licensed open-source software; image and video generations run on the [PixGT](https://www.pixgt.com/) / [流光AI](https://www.pixgt.cn/) cloud engine using account credits.

| Access Tier | What You Get | Where to Start / Top Up |
| :--- | :--- | :--- |
| **Free Daily Quota (Web Studio)** | **50 free credits every day** on login + new-user bonus credits — test Product Suites, Apparel Set, AI Videos & 20+ tools directly in browser | [**Try Free at www.pixgt.com →**](https://www.pixgt.com/) · [Launch Web Studio](https://app.pixgt.com/) |
| **Credit Packs (Pay-As-You-Go)** | Flexible credit top-ups with transparent per-image / per-second pricing, 4K outputs, watermark-free downloads & 90-day credit freeze protection | [**View Pricing & Top Up →**](https://www.pixgt.com/pricing/) |
| **Enterprise Plan (Open API v1 + CLI)** | Unlocks **Enterprise API Keys (`pixgt_gl_` / `pixgt_cn_`)** for `pixgt-skills`, shared team balance, high concurrency & webhooks at the **exact same per-task point rates as Web Studio** | [**Upgrade & Get API Key →**](https://www.pixgt.com/pricing/) · [中国站流光AI开通 →](https://www.pixgt.cn/) |

> **Zero surprise spend**: Every CLI generation command (`suite`, `image`, `video`, `batch`) supports `--estimate-only` to check exact point costs for free before spending a single credit.

---

<a id="quick-start"></a>

## Quick Start

### 1. Install in One Command

#### Option A: Install as an AI Agent Skill (Recommended)

```bash
npx skills add pixgt-ai/pixgt-skills
```

#### Option B: Clone and Run the Zero-Dependency CLI Directly

```bash
git clone https://github.com/pixgt-ai/pixgt-skills.git
cd pixgt-skills
python3 skills/pixgt/scripts/pixgt.py --help
```

### 2. Export Your Enterprise API Key

Activate an Enterprise plan & top up credits at [**PixGT Pricing (`www.pixgt.com/pricing`)**](https://www.pixgt.com/pricing/) (or [**流光AI (`www.pixgt.cn`)**](https://www.pixgt.cn/) for Mainland China), then issue an Enterprise API Key in the Enterprise Console → **Developer / API**. The CLI automatically detects your region from the key prefix — no extra region flag or Base URL needed:

```bash
# Global edition (PixGT: auto-routes to https://api.pixgt.com/open/v1)
export PIXGT_API_KEY="pixgt_gl_..."

# Mainland China edition (流光AI: auto-routes to https://api.pixgt.cn/open/v1)
# export PIXGT_API_KEY="pixgt_cn_..."
```

> **Note**: `pixgt_gl_` (`api.pixgt.com`) and `pixgt_cn_` (`api.pixgt.cn`) are independent systems; keys, assets, and point balances do not cross regions.

### 3. Verify Account, Models & Platform Presets

```bash
python3 skills/pixgt/scripts/pixgt.py balance
python3 skills/pixgt/scripts/pixgt.py models
python3 skills/pixgt/scripts/pixgt.py options --platform amazon
```

### 4. Generate Your First Suite, Commercial Shot, Video, or Batch

```bash
# Free-form commercial image with custom dimensions
python3 skills/pixgt/scripts/pixgt.py image \
  -p "Glass perfume bottle on white Carrara marble, warm morning sunlight, soft shadows" \
  -i ./perfume.jpg -n 2 --size 1200x1600 -o ./outputs/perfume

# Recover only failed modules if a suite ends partially_succeeded (exit code 3)
python3 skills/pixgt/scripts/pixgt.py retry-failed task_01JDQ8Z3K7M2V9X4R6T1B5N8C0 \
  -o ./outputs/SKU-EARBUDS-01

# Batch process hundreds of SKUs from CSV/JSON with bounded concurrency & safe resume
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --estimate-only
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --concurrency 3 -o ./outputs/batch --report ./outputs/batch_report.json
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv -o ./outputs/batch --resume ./outputs/batch_report.json
```

Pass `--json` on any command for clean machine-readable JSON on `stdout` (progress logs go to `stderr`).

---

<a id="cli-reference"></a>

## CLI Command Reference & Production Safety

### Complete Open API v1 Subcommands

| Command | Purpose | Key Capabilities |
| :--- | :--- | :--- |
| `suite` | E-commerce product image suite | 8 modules (`main_image`, `selling_points`, `scene`, `detail`, `spec`, `white_background`, `features`, `comparison`), 14 platforms, 18 languages, festival themes |
| `image` | Free-form commercial image / edit | 0–10 reference images, 1–4 outputs, exact `WxH` or `1k / 2k / 4k` |
| `video` | AI product & fashion showcase video | `magi2` (1080p), `happywan` (2–45s), `seedance2.5-flash`, `seedance2.5`, `hailuo3` (2K), `seedance2.0-fast/mini`; `image_to_video` / `first_last_frame` / `reference` (0–9 images) |
| `batch` | Multi-SKU CSV / JSON runner | Bounded concurrency, SHA-256 upload dedup, incremental report, `--resume` & `--retry-partial` |
| `retry-failed` | Partial-failure module recovery | Re-runs **only** retryable failed modules on `partially_succeeded` suites (no re-paying for succeeded images) |
| `estimate` | Free pre-flight cost dry-run | Identical to adding `--estimate-only` on any generation command (0 points charged) |
| `upload` | Upload local image asset | PNG/JPEG/WebP ≤ 20 MB → `asset_id` (30-day retention) |
| `task` / `tasks` | Poll, inspect & download outputs | Auto-refreshes expired 24h signed URLs on HTTP `403`; filter history by `--ref` |
| `models` / `options` | Live capability discovery | Query active video models, platform size presets, and seasonal campaign themes |
| `balance` / `account` | Quota & concurrency inspection | Check shared enterprise balance, scopes, and `limits.concurrent_tasks` |
| `webhook-verify` | Offline webhook signature check | Verifies `PixGT-Signature` HMAC header locally via `PIXGT_WEBHOOK_SECRET` |

### Production Safety Guarantees

- **Strict Env-Only Secrets**: `PIXGT_API_KEY` is read exclusively from environment variables (never CLI flags) and automatically redacted from all error output.
- **Anti-Double-Charge Idempotency**: Every task creation sends an `Idempotency-Key`; network timeouts, `5xx`, and `409 idempotency_in_progress` responses automatically retry with the exact same key.
- **Deterministic Exit Codes**:
  - `0` Success · `1` Rejected / failed · `2` Local CLI validation error · `3` `partially_succeeded` (use `retry-failed`) · `4` Outcome uncertain (prints `task_id` / `idempotency_key` so agents recover instead of resubmitting) · `130` Interrupted before submission.

---

## Repository Structure

```text
pixgt-skills/
├── README.md                    # English overview & showcase
├── README_CN.md                 # 简体中文说明与效果展示
├── LICENSE                      # MIT License
├── SECURITY.md                  # Security policy & key hygiene
├── docs/
│   └── assets/                  # Logos, banners, showcase cards & GIFs
├── skills/
│   └── pixgt/
│       ├── SKILL.md             # Agent Skill spec (lean & fast)
│       ├── scripts/
│       │   └── pixgt.py         # Zero-dependency Python 3.8+ CLI
│       └── references/
│           ├── api-reference.md # Enums, size rules, limits & error codes
│           └── workflows.md     # Pipelines, batch schemas & recovery
├── scripts/
│   └── security_check.py        # Secret, endpoint & hygiene scanner
└── tests/
    └── test_pixgt_cli.py        # Offline end-to-end mock test suite
```

## Development & Verification

```bash
python3 scripts/security_check.py
python3 -m unittest discover -s tests -v
```

## Official Website, Pricing & Resources

| Resource | Global Edition (**PixGT**) | Mainland China (**流光AI**) |
| :--- | :--- | :--- |
| **Official Website (Free Daily Credits)** | [PixGT AI E-Commerce Visual Studio (`www.pixgt.com`)](https://www.pixgt.com/) | [流光AI 电商视觉官网 (`www.pixgt.cn`)](https://www.pixgt.cn/) |
| **Web App / Credit Top-Ups & Enterprise** | [PixGT Pricing & Plans (`www.pixgt.com/pricing`)](https://www.pixgt.com/pricing/) · [Web Studio](https://app.pixgt.com/) | [流光AI 网页工作台 (`app.pixgt.cn`)](https://app.pixgt.cn/) |
| **Open API v1 Documentation** | [PixGT Open API Docs (`docs.pixgt.com`)](https://docs.pixgt.com/) | [流光AI 开放平台文档 (`docs.pixgt.cn`)](https://docs.pixgt.cn/) |
| **Flagship Playbooks** | [AI Product Photography](https://www.pixgt.com/solutions/ai-product-image/) · [AI Apparel Set](https://www.pixgt.com/solutions/ai-apparel-suite/) · [AI Virtual Try-On](https://www.pixgt.com/solutions/ai-clothing-try-on/) | [AI 商品套图](https://www.pixgt.cn/solutions/ai-product-image/) · [AI 服装套图](https://www.pixgt.cn/solutions/ai-apparel-suite/) · [AI 服装试穿](https://www.pixgt.cn/solutions/ai-clothing-try-on/) |
| **20+ Online AI Tools & Platform Guides** | [All 20+ E-Commerce AI Tools](https://www.pixgt.com/tools/) · [Amazon Guide](https://www.pixgt.com/platforms/amazon-product-image/) · [TikTok Shop Guide](https://www.pixgt.com/platforms/tiktok-shop-product-image/) | [20+ 在线电商 AI 工具](https://www.pixgt.cn/tools/) · [亚马逊商品图指南](https://www.pixgt.cn/platforms/amazon-product-image/) |

- **Support & Enterprise Inquiries**: support@pixgt.com

---

<p align="center">
  Built by <a href="https://www.pixgt.com/"><strong>PixGT</strong></a> &amp; <a href="https://www.pixgt.cn/"><strong>流光AI</strong></a> ·
  <a href="https://www.pixgt.com/pricing/"><strong>Pricing &amp; Enterprise API</strong></a> ·
  <a href="https://www.pixgt.com/tools/"><strong>20+ AI Tools</strong></a> ·
  <a href="https://docs.pixgt.com/"><strong>API Docs</strong></a> ·
  <a href="https://github.com/pixgt-ai/pixgt-skills"><strong>Star on GitHub ★</strong></a>
</p>

## License

[MIT](LICENSE)
