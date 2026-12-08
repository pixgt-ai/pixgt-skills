# PixGT / 流光AI — Practical E-Commerce Workflows

## 1. End-to-End New SKU Listing Pipeline (Suite → Video)

A typical agent workflow for launching a new product from a single raw product photo:

```bash
# 1. Check remaining enterprise points and target platform size presets
python3 scripts/pixgt.py balance --json
python3 scripts/pixgt.py options --platform amazon --json

# 2. Estimate cost for a 4-module Amazon suite (free)
python3 scripts/pixgt.py suite \
  -i ./raw/coffee_grinder.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Portable burr coffee grinder, 38mm stainless steel burr, USB-C rechargeable" \
  --platform amazon \
  --language en \
  --preset amz_main \
  --spec-size 7.5x7.5x19.5:cm \
  --scene-hint "Sunlit kitchen counter next to pour-over kettle and ceramic mug" \
  --estimate-only --json

# 3. Generate and download the suite
python3 scripts/pixgt.py suite \
  -i ./raw/coffee_grinder.jpg \
  -m main_image,selling_points,scene,spec \
  -d "Portable burr coffee grinder, 38mm stainless steel burr, USB-C rechargeable" \
  --platform amazon \
  --language en \
  --preset amz_main \
  --spec-size 7.5x7.5x19.5:cm \
  --scene-hint "Sunlit kitchen counter next to pour-over kettle and ceramic mug" \
  --ref SKU-GRINDER-01 \
  -o ./outputs/SKU-GRINDER-01 \
  --json

# 4. Turn the generated scene image into a 5-second vertical 1080p product video
#    (Other models: happywan 2-45s, seedance2.5-flash 480p/720p, hailuo3 768p/2k, seedance2.5)
python3 scripts/pixgt.py video \
  -p "Smooth camera push-in on the portable coffee grinder, warm morning light across brushed metal" \
  --model magi2 \
  --mode image_to_video \
  -i ./outputs/SKU-GRINDER-01/SKU-GRINDER-01_2_scene.png \
  --duration 5 \
  --aspect-ratio 9:16 \
  --resolution 1080p \
  --ref SKU-GRINDER-01-VID \
  -o ./outputs/SKU-GRINDER-01 \
  --json
```

## 2. Promotional Campaign Refresh (Festival Atmosphere)

Apply seasonal campaign styling while keeping `white_background` clean white:

```bash
# Preset campaign theme (check live IDs via `options`)
python3 scripts/pixgt.py suite \
  -i ./raw/serum.png \
  -m main_image,selling_points,white_background \
  -d "Hydrating glass dropper serum, 100ml, gold pump" \
  --platform taobao \
  --language zh \
  --preset tb_main \
  --festival double_11 \
  -o ./outputs/double11 \
  --region cn --json

# Custom brand campaign
python3 scripts/pixgt.py suite \
  -i ./raw/serum.png \
  -m main_image,scene \
  -d "Hydrating glass dropper serum, 100ml, gold pump" \
  --platform shopify \
  --language en \
  --tier 2k --aspect-ratio 1:1 \
  --festival custom \
  --festival-name "Brand Day" \
  --festival-prompt "Minimalist pearl-white podium with soft coral rim light highlighting glass texture" \
  --festival-palette coral_white \
  -o ./outputs/brand-day --json
```

## 3. Handling `partially_succeeded` Tasks Cleanly

When a multi-module `product_suite` exits with code `3` (`partially_succeeded`):

1. All succeeded modules have already been downloaded to `-o <dir>`.
2. Failed modules are automatically refunded by the server (`cost.points_refunded`).
3. Tell the user which modules failed. If they agree to pay for a retry, run `retry-failed` to regenerate **only** the retryable failed modules (never re-paying for succeeded modules). Its files use the same names as the original suite (e.g. a retried `scene` is still `<ref>_2_scene.png`):

```bash
python3 scripts/pixgt.py retry-failed task_01JDQ8Z3K7M2V9X4R6T1B5N8C0 \
  -o ./outputs/SKU-GRINDER-01 \
  --json
```

If a failed module reports `retryable: false` (for example `content_policy_violation`), adjust the product description or source image before submitting a fresh task.

## 4. Batch Processing CSV Format

`pixgt.py batch` accepts `.csv` or `.json`.

### CSV columns (defaults to `type=product_suite` when `type` column is omitted)

```csv
sku,images,modules,description,platform,language,preset,scene_hint,spec_size,festival,watermark
SKU-001,./images/cup.jpg,"main_image,selling_points,scene,spec","Insulated travel mug 450ml stainless steel",amazon,en,amz_main,"Modern office desk morning light",7.2x7.2x18:cm,,false
SKU-002,./images/lamp_a.jpg;./images/lamp_b.jpg,"main_image,white_background","Minimalist rechargeable LED desk lamp",shopify,en,,,,false
```

- Multiple images in one cell: separate with `;` or `|`. Relative file paths resolve against CWD first, then the CSV/JSON file's directory.
- Repeated local files across rows are automatically deduplicated via SHA-256 upload cache within a batch run.
- Always run `--estimate-only` first to verify total batch points against enterprise balance:
  ```bash
  python3 scripts/pixgt.py batch ./skus.csv --estimate-only --json
  ```
  Local images are uploaded during `--estimate-only` too (no points charged, but uploads count toward the 60 writes/min limit).
- Every row needs a unique `sku` (CSV) or `client_reference_id` (JSON); duplicates are rejected so resume can track each row.
- Keep `--concurrency` at or below your plan's `limits.concurrent_tasks` (shown by `account`). The CLI default of `3` is safe for every plan.

### JSON batch format (supports mixed `product_suite`, `image_generation`, `video_generation`)

```json
[
  {
    "type": "product_suite",
    "input": {
      "images": ["./images/cup.jpg"],
      "product_description": "Insulated travel mug 450ml",
      "platform": "amazon",
      "language": "en",
      "modules": ["main_image", "scene"],
      "size": { "preset_id": "amz_main" }
    },
    "client_reference_id": "SKU-001"
  },
  {
    "type": "image_generation",
    "input": {
      "prompt": "Studio packshot of ceramic pour-over coffee dripper, soft diffused shadows",
      "n": 2,
      "size": { "tier": "2k", "aspect_ratio": "1:1" }
    },
    "client_reference_id": "BANNER-001"
  }
]
```

String entries inside `input.images` (or `{"file": "..."}`) are automatically uploaded to `/assets` and replaced with `{"asset_id": "..."}` before submission.

## 5. Recovering Without Double Charging (exit code `4`)

Exit code `4` means the task may exist but the CLI does not know its final result. Never resubmit with a new key; recover instead:

| `error.code` | Recovery |
| :--- | :--- |
| `poll_timeout`, `download_failed`, `interrupted` | `python3 scripts/pixgt.py task <error.task_id> --wait -o <dir> --json` |
| `submission_uncertain` | Re-run the exact same command adding `--idempotency-key <error.idempotency_key>`: it returns the existing task if one was created, otherwise creates it once |
| Batch rows reported as `pending` | `python3 scripts/pixgt.py batch <file> --resume <report> -o <dir> --json` |

To continue a batch whose rows were `partially_succeeded`, add `--retry-partial` to `--resume` (it submits only the retryable failed modules of each such row and costs points).
