# PixGT / 流光AI 官方 Agent Skills (`pixgt-skills`)

[English README](README.md) | [国内 API 文档（流光AI）](https://docs.pixgt.cn) | [国际 API 文档（PixGT）](https://docs.pixgt.com)

[流光AI](https://docs.pixgt.cn) / [PixGT](https://docs.pixgt.com) 企业开放平台 Open API v1 官方 **Agent Skill** 与 **零依赖 Python 3 CLI**。

安装后，可直接在 **Claude Code、OpenAI Codex、Cursor、OpenClaw、Antigravity** 等 AI Agent 或本地终端中，一键生成电商商品套图（主图、卖点图、场景图、细节图、规格参数图、白底图、功能图、对比图）、自由商拍生图、商品展示视频以及 CSV/JSON 多 SKU 批量出图。

## 核心特性

- **标准 Agent Skill（`skills/pixgt/SKILL.md`）**：支持 `npx skills add` 一键安装到主流 AI 编程与自动化 Agent。
- **零第三方依赖**：`skills/pixgt/scripts/pixgt.py` 仅使用 Python 3.8+ 标准库，无需 `pip install`。
- **完整覆盖 Open API v1**：支持 `suite`（商品套图）、`image`（自由生图）、`video`（生视频）、`upload`（素材上传）、`estimate`（价格预估）、`task` / `tasks`（进度查询与下载）、`retry-failed`（部分失败模块精准补跑）、`batch`（CSV/JSON 批量任务）、`models`、`options`、`balance`、`account` 及离线 `webhook-verify` 验签。
- **生产级安全与容错**：
  - API Key **仅从环境变量 `PIXGT_API_KEY` 读取**（不提供明文命令行参数），错误输出自动脱敏。
  - 创建任务自动携带 `Idempotency-Key`；超时、5xx 和「仍在处理中」都用同一个键重试，同一任务不会被创建两次。
  - 任务可能已创建但结果未知时返回退出码 `4`，错误里带 `task_id` / `idempotency_key`，Agent 按提示续查而不是重新提交。
  - 所有生成命令支持 `--estimate-only` 免费预估点数，先确认成本再扣费。
  - 本地图片自动上传换取 `asset_id`，批处理同图自动 SHA-256 去重。
  - 结果链接过期返回 `403` 时自动重新拉取最新 24 小时签名地址。
  - 套图遇到 `partially_succeeded` 时，可用 `retry-failed` 仅补跑可重试的失败模块。
  - CSV/JSON 批量任务受控并发；任务一创建就写入报告，续跑时已存在的任务只查询下载、不重新提交。

## 安装方式

### 方式一：安装为 AI Agent Skill（推荐）

```bash
npx skills add pixgt-ai/pixgt-skills
```

### 方式二：克隆仓库直接使用 CLI

```bash
git clone https://github.com/pixgt-ai/pixgt-skills.git
cd pixgt-skills
python3 skills/pixgt/scripts/pixgt.py --help
```

## 快速开始

### 1. 配置企业 API Key

在企业管理面板 →「**开发者 / API**」签发企业 API Key，写入环境变量即可。CLI 会根据 Key 前缀自动路由国内或海外区域，**无需再单独配置区域或 Base URL**：

```bash
# 国内版（流光AI：自动路由至 https://api.pixgt.cn/open/v1）
export PIXGT_API_KEY="pixgt_cn_..."

# 国际版（PixGT：自动路由至 https://api.pixgt.com/open/v1）
# export PIXGT_API_KEY="pixgt_gl_..."
```

> **提示**：国内版（`pixgt_cn_`）与国际版（`pixgt_gl_`）为独立系统，Key 与算力余额不互通。

### 2. 检查余额、可用模型与平台尺寸预设

```bash
python3 skills/pixgt/scripts/pixgt.py balance
python3 skills/pixgt/scripts/pixgt.py models
python3 skills/pixgt/scripts/pixgt.py options --platform taobao
```

### 3. 一键生成淘宝 4 件套商品图

```bash
# 第一步：免费预估点数（不创建任务、不扣点）
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "主动降噪真无线蓝牙耳机，40小时续航，Type-C 快充，IPX5 防水" \
  --platform taobao \
  --language zh \
  --preset tb_main \
  --spec-size 6.1x4.5x2.4:cm \
  --scene-hint "极简原木办公桌面，笔记本与咖啡杯旁，柔和自然窗光" \
  --estimate-only

# 第二步：自动上传原图 → 提交任务 → 轮询进度 → 下载成品到本地
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "主动降噪真无线蓝牙耳机，40小时续航，Type-C 快充，IPX5 防水" \
  --platform taobao \
  --language zh \
  --preset tb_main \
  --spec-size 6.1x4.5x2.4:cm \
  --scene-hint "极简原木办公桌面，笔记本与咖啡杯旁，柔和自然窗光" \
  --ref SKU-EARBUDS-01 \
  -o ./outputs/SKU-EARBUDS-01
```

### 4. 部分失败仅补跑失败模块

如果套图任务返回状态 `partially_succeeded`（退出码 `3`），成功的图片已自动下载、失败模块已自动退点；只需补跑失败模块：

```bash
python3 skills/pixgt/scripts/pixgt.py retry-failed task_01JDQ8Z3K7M2V9X4R6T1B5N8C0 \
  -o ./outputs/SKU-EARBUDS-01
```

### 5. 自由生图 / 参考图编辑

```bash
python3 skills/pixgt/scripts/pixgt.py image \
  -p "把这瓶玻璃香水放在白色卡拉拉大理石台面上，清晨暖光，柔和投影" \
  -i ./perfume.jpg \
  -n 2 \
  --size 1200x1600 \
  -o ./outputs/perfume
```

### 6. 商品图转 5 秒展示视频

```bash
python3 skills/pixgt/scripts/pixgt.py video \
  -p "镜头缓慢环绕桌面上的白色无线耳机，柔和自然光扫过外壳，画面平稳" \
  --model seedance2.0-fast \
  --mode image_to_video \
  -i ./outputs/SKU-EARBUDS-01/SKU-EARBUDS-01_0_main_image.png \
  --duration 5 \
  --aspect-ratio 9:16 \
  --resolution 720p \
  -o ./outputs/video
```

### 7. CSV / JSON 批量跑多 SKU

```bash
# 先免费汇总整批所需点数
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --estimate-only

# 受控并发批量执行，每个任务创建后立即写入报告
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv \
  --concurrency 3 \
  -o ./outputs/batch \
  --report ./outputs/batch_report.json

# 中断、超时或失败后续跑（已创建的任务只查询下载，不会重新提交）
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv \
  -o ./outputs/batch \
  --resume ./outputs/batch_report.json
```

所有子命令均可追加 `--json`，在 `stdout` 输出干净的 JSON（进度日志输出在 `stderr`），方便 AI Agent 或脚本解析。

## 本地自检与测试

```bash
python3 scripts/security_check.py
python3 -m unittest discover -s tests -v
```

## 开源协议

[MIT](LICENSE)
