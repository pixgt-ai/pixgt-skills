<p align="center">
  <a href="https://www.pixgt.cn/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-zh-dark.png">
      <img src="docs/assets/logo-zh-light.png" width="380" alt="流光AI · PixGT Skills 电商视觉开放技能库">
    </picture>
  </a>
</p>

<p align="center">
  <strong>让任意 AI 编程 Agent 一键直出商业级电商商品套图、带货短视频与多 SKU 批量视觉流水线 — 由 <a href="https://www.pixgt.cn/">流光AI</a> &amp; <a href="https://www.pixgt.com/">PixGT</a> 驱动。</strong>
</p>

<p align="center">
  <a href="https://www.pixgt.cn/"><img src="docs/assets/hero-banner-zh.webp" width="100%" alt="流光AI PixGT Skills — AI Agent 一键直出全套电商商拍图、服装套图与带货视频"></a>
</p>

<p align="center">
  <a href="https://github.com/pixgt-ai/pixgt-skills"><img src="https://img.shields.io/github/stars/pixgt-ai/pixgt-skills?style=flat-square&logo=github&color=2563EB" alt="GitHub Stars"></a>
  <a href="https://github.com/pixgt-ai/pixgt-skills/actions"><img src="https://img.shields.io/github/actions/workflow/status/pixgt-ai/pixgt-skills/ci.yml?style=flat-square&label=CI&color=0EA5E9" alt="CI Status"></a>
  <img src="https://img.shields.io/badge/Python-3.8%2B%20零依赖-1D4ED8?style=flat-square&logo=python&logoColor=white" alt="Python 3.8+ 零依赖">
  <img src="https://img.shields.io/badge/Open%20API-v1-2563EB?style=flat-square" alt="Open API v1">
  <img src="https://img.shields.io/badge/内置平台-14%20大电商平台-0284C7?style=flat-square" alt="14 大电商平台">
  <img src="https://img.shields.io/badge/图片语言-18%20国语言-0EA5E9?style=flat-square" alt="18 国语言">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0F172A?style=flat-square" alt="MIT 协议"></a>
</p>

<p align="center">
  <a href="https://www.pixgt.cn/"><img src="https://img.shields.io/badge/免费试用-流光AI%20pixgt.cn-2563EB?style=for-the-badge" alt="流光AI 官网免费试用与每日免费额度"></a>
  <a href="https://app.pixgt.cn/"><img src="https://img.shields.io/badge/充值与API-工作台开通-0284C7?style=for-the-badge" alt="流光AI 充值算力与开通企业 API"></a>
  <a href="https://www.pixgt.com/pricing/"><img src="https://img.shields.io/badge/国际定价-pixgt.com-1D4ED8?style=for-the-badge" alt="PixGT 国际官网定价页"></a>
  <a href="https://docs.pixgt.cn/"><img src="https://img.shields.io/badge/API文档-docs.pixgt.cn-0F172A?style=for-the-badge" alt="流光AI Open API 文档"></a>
</p>

<p align="center">
  <a href="#demos">视频演示</a> ·
  <a href="#showcase">全功能效果展廊</a> ·
  <a href="#pricing">免费额度与购买</a> ·
  <a href="#quick-start">快速开始</a> ·
  <a href="#architecture">工作原理</a> ·
  <a href="#cli-reference">命令与安全</a> ·
  <a href="#ecosystem">完整产品生态</a>
</p>

<div align="center">

[English](README.md) · **简体中文**

</div>

> [!TIP]
> **每日免费试用额度 · 算力充值与开通 API 请前往官网**
>
> 登录 **[流光AI 官网（`www.pixgt.cn`）](https://www.pixgt.cn/)** / **[流光AI 网页工作台（`app.pixgt.cn`）](https://app.pixgt.cn/)** 每天均可领取 **50 点每日免费额度**（新用户另享新人体验算力），可直接在线体验商品套图、服装套图与 AI 短视频。
>
> 如需**购买/充值算力包**，或开通**企业版获取 Open API Key（`pixgt_cn_` / `pixgt_gl_`）** 用于本仓库 CLI 与 AI Agent 自动化生产，请前往 **[流光AI 官网与工作台开通 →](https://www.pixgt.cn/)**（出海 / 国际版用户请访问 **[PixGT 国际官网与公开定价页 →](https://www.pixgt.com/pricing/)**）。

---

## 为什么选择 PixGT / 流光AI Skills？

**PixGT Skills (`pixgt-skills`)** 是 [流光AI](https://www.pixgt.cn) / [PixGT](https://www.pixgt.com) 企业开放平台 Open API v1 官方 **Agent Skill** 与 **零依赖 Python 3 CLI**。

把一张基础商品图交给你的 AI Agent 或本地脚本，几分钟内即可自动完成商拍套图、商业场景替换、带货短视频与整批 SKU 视觉生产：

- **一键商品套图（`pixgt suite`）**：1～6 张商品原图并发产出 **8 大电商模块**（主图、卖点图、场景图、细节图、规格参数图、白底图、功能图、对比图），内置 **14 个海内外平台尺寸预设**、**18 国图片文案语言**与大促节日氛围主题。
- **自由商拍生图与参考图编辑（`pixgt image`）**：支持 0～10 张参考图控品，自由生成大理石台面、外拍街景、品牌活动海报等商业大片，支持自定义像素尺寸（`WxH`）或 `1K / 2K / 4K`。
- **AI 商品与服装展示短视频（`pixgt video`）**：商品图或首尾帧一键生成 `9:16` / `16:9` / `1:1` 带货短视频（`image_to_video`、`first_last_frame`、`reference`），内置 **MAGI-2**（原生 `1080P` 有声）、**HappyWan**（最长 `45 秒` 音画同步）、**即梦 Seedance 2.5 / 2.5 Flash** 与 **海螺 3.0**（`2K` 立体声），直发抖音、小红书、TikTok Shop 与亚马逊主图视频。
- **生产级安全与防重复扣费**：纯 Python 3.8+ 标准库（免 `pip install`）、API Key 仅走环境变量自动脱敏、所有生成支持 `--estimate-only` 免费预估点数、本地同图 SHA-256 自动去重、全链路 `Idempotency-Key` 幂等防重、部分失败 `retry-failed` 精准补跑、CSV/JSON 批量断点续跑。

<a id="agents"></a>

### 开箱适配主流 AI Agent 与终端工作流

只需运行一次 `npx skills add pixgt-ai/pixgt-skills`，Agent 即可自动读取 `skills/pixgt/SKILL.md`，动态查询实时模型与平台尺寸，先免费报价确认再自动出图下载：

<p align="center">
  <img src="https://img.shields.io/badge/Claude%20Code-已适配-1E293B?style=for-the-badge" alt="Claude Code">
  <img src="https://img.shields.io/badge/OpenAI%20Codex-已适配-1E293B?style=for-the-badge" alt="OpenAI Codex">
  <img src="https://img.shields.io/badge/Cursor-已适配-1E293B?style=for-the-badge" alt="Cursor">
  <img src="https://img.shields.io/badge/OpenClaw-已适配-1E293B?style=for-the-badge" alt="OpenClaw">
  <img src="https://img.shields.io/badge/Antigravity-已适配-1E293B?style=for-the-badge" alt="Antigravity">
  <img src="https://img.shields.io/badge/终端%20%2F%20CI-零依赖%20CLI-2563EB?style=for-the-badge" alt="终端与 CI">
</p>

---

<a id="demos"></a>

## 官方演示大片与实时视频效果

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://static.pixgt.cn/pixgt/media/apparel_suite_promo_wide_zh_v2.mp4">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/demo-promo-zh.webp">
    <img src="docs/assets/demo-promo-zh.gif" width="100%" alt="流光AI 服装套图 42 秒官方宣传大片预览">
  </picture>
</a>
<br>
<strong>官方宣传大片 · 1 张衣服平铺图 → 整套商拍 + 18 国尺码卡 + 短视频</strong><br>
全片均为流光AI真实生成素材：同一位模特棚拍全身、咖啡馆外拍、ins 镜前自拍、同款多色、四宫格细节与真实感带货短视频。<br>
<a href="https://static.pixgt.cn/pixgt/media/apparel_suite_promo_wide_zh_v2.mp4">▶ 观看 42 秒完整高清大片（MP4 有声直链）→</a>
</td>
<td width="50%" valign="top">
<a href="https://static.pixgt.cn/pixgt/media/pixgt_platform_demo_zh_20261205.mp4">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/demo-video-reel.webp">
    <img src="docs/assets/demo-video-reel.gif" width="100%" alt="流光AI 商品短视频与服装走秀视频真实生成效果">
  </picture>
</a>
<br>
<strong>AI 带货短视频实拍直出 · <code>pixgt video</code> &amp; 网页工作台</strong><br>
鞋靴、护肤美妆、服装走秀三组真实生成短视频同框预览——自然运镜、材质光影与垂坠感媲美实拍，直接上架抖音、小红书与 TikTok。<br>
<a href="https://static.pixgt.cn/pixgt/media/pixgt_platform_demo_zh_20261205.mp4">▶ 观看 2:49 全平台功能演示（MP4 有声直链）→</a>
</td>
</tr>
</table>

---

<a id="showcase"></a>

## 全功能视觉效果展廊

### 1. 一键商品套图（`pixgt suite`）与自由商拍生图（`pixgt image`）

以下全部案例均由**单张白底商品图**一键直出，原生适配 **淘宝/天猫、京东、拼多多、抖音小店、亚马逊、Shopify、TikTok Shop、Temu、Shopee、Lazada、速卖通、SHEIN、eBay、Etsy** 14 大海内外电商平台。

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/solutions/ai-product-image/"><img src="docs/assets/showcase-suite-beauty-zh.webp" width="100%" alt="流光AI 商品套图 美妆护肤案例"></a><br>
<strong>美妆护肤 · 一键出整套详情素材</strong><br>
1 张白底瓶装图 → 晨光浴室场景图、真人自然手持图、泵头质感特写、精致平铺图，一次并发到位。<br>
<a href="https://www.pixgt.cn/solutions/ai-product-image/">查看 AI 商品套图解决方案 →</a>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/platforms/amazon-product-image/"><img src="docs/assets/showcase-suite-3c-zh.webp" width="100%" alt="流光AI 商品套图 3C 数码耳机案例"></a><br>
<strong>3C 数码 · 全视角主图与卖点套图</strong><br>
1 张无线耳机图 → 办公桌面场景、真人佩戴特写、做工材质细节、光影创意主图，自动匹配平台尺寸与 18 国语言。<br>
<a href="https://www.pixgt.cn/platforms/amazon-product-image/">查看多平台商品图规范指南 →</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/tools/shoe-on-feet/"><img src="docs/assets/showcase-suite-footwear-zh.webp" width="100%" alt="流光AI 商品套图 鞋服运动案例"></a><br>
<strong>鞋靴运动 · 上脚实拍与营销大片</strong><br>
1 张白底跑鞋图 → 真人上脚图、街头漫步场景、网面纹理细节、高点击创意主图，快速覆盖新品测款。<br>
<a href="https://www.pixgt.cn/tools/shoe-on-feet/">在线体验 AI 鞋子上脚图工具 →</a>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/tools/product-scene/"><img src="docs/assets/showcase-commercial-zh.webp" width="100%" alt="流光AI 自由商拍生图与参考图编辑案例"></a><br>
<strong>自由商拍生图与参考图编辑（<code>pixgt image</code>）</strong><br>
传入 1～10 张参考图与自然语言描述，精准保留商品本体，自由生成大理石清晨暖光、街头模特大片与精准像素海报（<code>WxH</code>）。<br>
<a href="https://www.pixgt.cn/tools/product-scene/">在线体验 AI 商品换场景工具 →</a>
</td>
</tr>
</table>

<details>
<summary><strong>点击展开：查看对应的 AI Agent 自然语言指令与 CLI 命令</strong></summary>

**直接对你的 AI Agent（Claude Code / Codex / Cursor / Antigravity）说：**
> *「帮我用流光AI把 `./earbuds.jpg` 先免费预估一下点数，然后生成一套淘宝中文 4 件套商品图（主图、卖点图、场景图、规格图，尺寸 6.1×4.5×2.4 cm），生成完再把场景图转成一条 5 秒 9:16 竖屏带货短视频。」*

**或直接在终端运行零依赖 CLI：**
```bash
# 第一步：免费预估点数（0 扣点）
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "主动降噪真无线蓝牙耳机，40小时续航，Type-C 快充，IPX5 防水" \
  --platform taobao --language zh --preset tb_main \
  --spec-size 6.1x4.5x2.4:cm \
  --scene-hint "极简原木办公桌面，笔记本与咖啡杯旁，柔和自然窗光" \
  --estimate-only

# 第二步：自动上传原图 → 并发生成 → 轮询下载到本地
python3 skills/pixgt/scripts/pixgt.py suite \
  -i ./earbuds.jpg \
  -m main_image,selling_points,scene,spec \
  -d "主动降噪真无线蓝牙耳机，40小时续航，Type-C 快充，IPX5 防水" \
  --platform taobao --language zh --preset tb_main \
  --spec-size 6.1x4.5x2.4:cm \
  --scene-hint "极简原木办公桌面，笔记本与咖啡杯旁，柔和自然窗光" \
  --ref SKU-EARBUDS-01 -o ./outputs/SKU-EARBUDS-01

# 第三步：把场景图直接生成 5 秒原生 1080P 竖屏带货短视频
# （也可选 happywan 2-45秒、seedance2.5-flash 480p/720p、hailuo3 768p/2k、seedance2.5）
python3 skills/pixgt/scripts/pixgt.py video \
  -p "镜头缓慢环绕桌面上的白色无线耳机，柔和自然光扫过外壳，画面平稳" \
  --model magi2 --mode image_to_video \
  -i ./outputs/SKU-EARBUDS-01/SKU-EARBUDS-01_2_scene.png \
  --duration 5 --aspect-ratio 9:16 --resolution 1080p \
  -o ./outputs/SKU-EARBUDS-01
```
</details>

---

<a id="ecosystem"></a>

### 2. 流光AI 完整视觉生态 — 服装套图（`上新`）与 20+ 上传即用工具

除 Open API v1 与 CLI 能力外，[流光AI 网页端](https://app.pixgt.cn) 与 [官网工具箱](https://www.pixgt.cn/tools/) 还提供面向服装与全品类卖家的完整视觉工作台：

<table width="100%">
<tr>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/solutions/ai-apparel-suite/">
  <img src="docs/assets/showcase-apparel-set-zh.webp" width="100%" alt="流光AI 服装套图实拍效果">
</a>
<br>
<strong>上新旗舰 · 服装套图（<code>Apparel Set</code>）</strong><br>
上传 <strong>1 张衣服平铺图</strong> → 锁定同一位 AI 模特，一次生成棚拍全身主图、咖啡馆外拍、ins 镜前自拍、同款多色变体、四宫格面料细节、<strong>18 国语言带图尺码规格卡</strong>，并同步直出带货短视频。<br>
<em>网页端已上线：<a href="https://app.pixgt.cn/desktop/apparelSuite">app.pixgt.cn</a> / <a href="https://app.pixgt.com/desktop/apparelSuite">app.pixgt.com</a>（Open API 接口规划中）。</em>
</td>
<td width="50%" valign="top">
<a href="https://www.pixgt.cn/tools/">
  <img src="docs/assets/showcase-tools-zh.webp" width="100%" alt="流光AI 20+ 电商视觉在线工具矩阵">
</a>
<br>
<strong>20+ 上传即用电商 AI 视觉工具</strong><br>
无需写提示词，传图即出结果：<strong>AI 服装试穿</strong>、<strong>全球模特本地化</strong>、<strong>珠宝配饰试戴</strong>、<strong>鞋子上脚图</strong>、<strong>SKU 一键换色</strong>、<strong>无痕去水印 / 物体消除</strong>、<strong>18 国图片翻译</strong>、<strong>高清 4 倍放大</strong>与<strong>主图合规白底</strong>。<br>
<a href="https://www.pixgt.cn/tools/">立即体验全部 20+ 在线工具 →</a>
</td>
</tr>
</table>

---

<a id="architecture"></a>

## 工作原理与安全防重架构

```mermaid
flowchart TD
    A["AI Agent / 本地终端<br/>Claude Code · Codex · Cursor · Antigravity"] -->|"自然语言或命令行"| B["skills/pixgt/scripts/pixgt.py<br/>零依赖 Python 3.8+"]
    C["CSV / JSON 多 SKU 清单"] -->|"pixgt batch --concurrency 3"| B

    subgraph Safety["内置生产级安全与容错"]
      direction LR
      D["1. Key 前缀自动分流<br/>pixgt_cn_ → api.pixgt.cn<br/>pixgt_gl_ → api.pixgt.com"] --> E["2. SHA-256 上传去重<br/>& 免费 --estimate-only 报价"] --> F["3. Idempotency-Key 幂等锁<br/>网络抖动绝不重复扣费"]
    end

    B --> D
    F -->|"HTTPS Open API v1"| G["流光AI / PixGT 引擎<br/>suite · image · video"]
    G -->|"403 链接过期自动续签"| H["本地成品目录<br/>商拍套图 · 视频 · batch_report.json"]
    G -.->|"可选 Webhook 推送"| I["离线验签<br/>pixgt webhook-verify"]
```

---

<a id="pricing"></a>

## 免费额度、算力充值与 API 开通方式

`pixgt-skills` 开源代码本身遵循 MIT 协议免费使用；实际云端生图与视频渲染基于 [流光AI](https://www.pixgt.cn/) / [PixGT](https://www.pixgt.com/) 算力点数计费：

| 使用方式 | 包含权益 | 官网直达入口 |
| :--- | :--- | :--- |
| **每日免费试用（网页端）** | 每天登录即赠 **50 点每日免费算力** + 新人体验点数，可直接在浏览器试用商品套图、服装套图、短视频与 20+ 视觉工具 | [**前往流光AI 官网免费试用 →**](https://www.pixgt.cn/) · [打开网页工作台](https://app.pixgt.cn/) |
| **按需充值算力包** | 灵活动态充值，单张/每秒价格透明、高清 4K 与无水印交付，满足日常测款与上新需求 | [**前往工作台充值购买 →**](https://app.pixgt.cn/) · [国际版公开定价 →](https://www.pixgt.com/pricing/) |
| **企业版（开通 Open API v1 + CLI）** | 解锁 **企业 API Key（`pixgt_cn_` / `pixgt_gl_`）** 用于 `pixgt-skills` 自动化调用、团队共享算力池、更高并发与 Webhook，**与站内同价计费** | [**开通企业版获取 API Key →**](https://www.pixgt.cn/) · [PixGT 国际版定价 →](https://www.pixgt.com/pricing/) |

> **零盲扣保障**：CLI 内所有生成命令（`suite`、`image`、`video`、`batch`）均支持 `--estimate-only` 免费预估精准扣点，确认后再正式扣费生产。

---

<a id="quick-start"></a>

## 快速开始

### 1. 一键安装

#### 方式一：安装为 AI Agent Skill（推荐）

```bash
npx skills add pixgt-ai/pixgt-skills
```

#### 方式二：克隆仓库直接使用零依赖 CLI

```bash
git clone https://github.com/pixgt-ai/pixgt-skills.git
cd pixgt-skills
python3 skills/pixgt/scripts/pixgt.py --help
```

### 2. 配置企业 API Key

前往 [**流光AI 官网（`www.pixgt.cn`）**](https://www.pixgt.cn/) / [**网页工作台（`app.pixgt.cn`）**](https://app.pixgt.cn/)（出海版访问 [**PixGT 定价页（`www.pixgt.com/pricing`）**](https://www.pixgt.com/pricing/)）开通企业版并充值算力，在企业管理面板 →「**开发者 / API**」签发企业 API Key 并写入环境变量。CLI 会根据 Key 前缀自动路由国内或海外集群，**无需单独设置区域或 Base URL**：

```bash
# 国内版（流光AI：自动路由至 https://api.pixgt.cn/open/v1）
export PIXGT_API_KEY="pixgt_cn_..."

# 国际版（PixGT：自动路由至 https://api.pixgt.com/open/v1）
# export PIXGT_API_KEY="pixgt_gl_..."
```

> **提示**：国内版（`pixgt_cn_`）与国际版（`pixgt_gl_`）为独立系统，Key、素材与算力点数互不通用。

### 3. 检查余额、可用模型与平台尺寸预设

```bash
python3 skills/pixgt/scripts/pixgt.py balance
python3 skills/pixgt/scripts/pixgt.py models
python3 skills/pixgt/scripts/pixgt.py options --platform taobao
```

### 4. 常用命令速查（自由生图 / 失败补跑 / CSV 批量续跑）

```bash
# 自由商拍生图 / 参考图编辑
python3 skills/pixgt/scripts/pixgt.py image \
  -p "把这瓶玻璃香水放在白色卡拉拉大理石台面上，清晨暖光，柔和投影" \
  -i ./perfume.jpg -n 2 --size 1200x1600 -o ./outputs/perfume

# 部分失败精准补跑（仅重跑可重试的失败模块，不重复扣费）
python3 skills/pixgt/scripts/pixgt.py retry-failed task_01JDQ8Z3K7M2V9X4R6T1B5N8C0 \
  -o ./outputs/SKU-EARBUDS-01

# CSV / JSON 批量多 SKU 生产（先免费估价 → 受控并发 → 断点安全续跑）
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --estimate-only
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv --concurrency 3 -o ./outputs/batch --report ./outputs/batch_report.json
python3 skills/pixgt/scripts/pixgt.py batch ./skus.csv -o ./outputs/batch --resume ./outputs/batch_report.json
```

所有子命令均可追加 `--json`，在 `stdout` 输出干净的 JSON（进度日志输出至 `stderr`），方便 Agent 或 CI 流水线解析。

---

<a id="cli-reference"></a>

## 全量 CLI 命令与安全机制

### Open API v1 完整子命令一览

| 子命令 | 用途 | 核心能力 |
| :--- | :--- | :--- |
| `suite` | 一键电商商品套图 | 8 大模块（主图/卖点/场景/细节/规格/白底/功能/对比）、14 平台、18 语言、大促氛围 |
| `image` | 自由商拍生图 / 编辑 | 0～10 张参考图、单次 1～4 张、精准 `WxH` 像素或 `1k / 2k / 4k` |
| `video` | AI 商品与服装视频 | 支持 `magi2`（1080P）、`happywan`（2–45 秒）、`seedance2.5-flash`、`seedance2.5`、`hailuo3`（2K）、`seedance2.0-fast/mini`；`image_to_video` / `first_last_frame` / `reference`（0～9 图） |
| `batch` | 多 SKU 批量生产 | 受控并发、同图 SHA-256 去重、增量报告、`--resume` 断点续跑与 `--retry-partial` |
| `retry-failed` | 部分失败模块补跑 | 对 `partially_succeeded` 套图**仅重跑失败模块**，不重复为已成功模块扣点 |
| `estimate` | 免费价格预估 | 等同于任意生成命令加 `--estimate-only`（0 扣点） |
| `upload` | 本地图片上传 | PNG/JPEG/WebP ≤ 20 MB → `asset_id`（保留 30 天） |
| `task` / `tasks` | 查询状态与下载成品 | 签名链接过期返回 `403` 自动续签；支持按 `--ref` 检索历史任务 |
| `models` / `options` | 动态能力发现 | 实时查询视频模型规格、各电商平台尺寸预设与节日主题 |
| `balance` / `account` | 余额与并发配额查询 | 查看企业共享余额、Key 权限范围与最大并发任务数 |
| `webhook-verify` | 离线 Webhook 验签 | 通过 `PIXGT_WEBHOOK_SECRET` 本地校验 `PixGT-Signature` |

### 生产级安全契约

- **密钥零落地**：API Key 严格仅从 `PIXGT_API_KEY` 读取（不提供命令行明文参数），错误日志自动脱敏。
- **幂等防重扣**：创建任务自动附带 `Idempotency-Key`；网络超时、5xx 及「处理中」响应复用同一个键重试，绝不重复建单。
- **明确退出码**：`0` 成功 · `1` 请求被拒/失败 · `2` 参数或本地校验错误 · `3` 部分成功（调用 `retry-failed`）· `4` 结果未知（输出 `task_id` / `idempotency_key`，Agent 续查而非重发）· `130` 提交前中断。

---

## 仓库结构

```text
pixgt-skills/
├── README.md                    # 英文主页与效果展示
├── README_CN.md                 # 简体中文主页与效果展示
├── LICENSE                      # MIT 开源协议
├── SECURITY.md                  # 安全规范与密钥管理
├── docs/
│   └── assets/                  # Logo、首屏横幅、实拍展板与演示 GIF
├── skills/
│   └── pixgt/
│       ├── SKILL.md             # Agent Skill 标准定义（轻量高密度）
│       ├── scripts/
│       │   └── pixgt.py         # 零依赖 Python 3.8+ CLI
│       └── references/
│           ├── api-reference.md # 完整枚举、尺寸规范、限流与错误码
│           └── workflows.md     # 电商工作流、批量格式与故障恢复
├── scripts/
│   └── security_check.py        # 发布前密钥、端点与合规自检脚本
└── tests/
    └── test_pixgt_cli.py        # 离线端到端 Mock 单元测试套件
```

## 本地自检与测试

```bash
python3 scripts/security_check.py
python3 -m unittest discover -s tests -v
```

## 官网入口、定价与核心专题资源

| 资源类别 | 国内站（**流光AI**） | 国际站（**PixGT**） |
| :--- | :--- | :--- |
| **官网首页（每日免费额度）** | [流光AI 电商 AI 视觉官网（`www.pixgt.cn`）](https://www.pixgt.cn/) | [PixGT AI E-Commerce Visual Studio（`www.pixgt.com`）](https://www.pixgt.com/) |
| **工作台充值 / 企业版与定价** | [流光AI 网页工作台（`app.pixgt.cn`）](https://app.pixgt.cn/) | [PixGT 国际定价页（`www.pixgt.com/pricing`）](https://www.pixgt.com/pricing/) · [Web Studio](https://app.pixgt.com/) |
| **Open API v1 开发者文档** | [流光AI 开放平台文档（`docs.pixgt.cn`）](https://docs.pixgt.cn/) | [PixGT Open API Docs（`docs.pixgt.com`）](https://docs.pixgt.com/) |
| **核心解决方案专题** | [AI 商品套图](https://www.pixgt.cn/solutions/ai-product-image/) · [AI 服装套图](https://www.pixgt.cn/solutions/ai-apparel-suite/) · [AI 服装试穿](https://www.pixgt.cn/solutions/ai-clothing-try-on/) | [AI Product Photography](https://www.pixgt.com/solutions/ai-product-image/) · [AI Apparel Set](https://www.pixgt.com/solutions/ai-apparel-suite/) · [AI Virtual Try-On](https://www.pixgt.com/solutions/ai-clothing-try-on/) |
| **20+ 在线工具与平台指南** | [20+ 电商 AI 视觉工具](https://www.pixgt.cn/tools/) · [亚马逊商品图指南](https://www.pixgt.cn/platforms/amazon-product-image/) | [All 20+ AI Tools](https://www.pixgt.com/tools/) · [Amazon Guide](https://www.pixgt.com/platforms/amazon-product-image/) · [TikTok Shop Guide](https://www.pixgt.com/platforms/tiktok-shop-product-image/) |

- **商务合作与技术支持**：support@pixgt.com

---

<p align="center">
  由 <a href="https://www.pixgt.cn/"><strong>流光AI</strong></a> &amp; <a href="https://www.pixgt.com/"><strong>PixGT</strong></a> 官方维护 ·
  <a href="https://app.pixgt.cn/"><strong>每日免费试用 &amp; 充值</strong></a> ·
  <a href="https://www.pixgt.com/pricing/"><strong>国际版定价</strong></a> ·
  <a href="https://www.pixgt.cn/tools/"><strong>20+ 在线工具</strong></a> ·
  <a href="https://docs.pixgt.cn/"><strong>API 文档</strong></a> ·
  <a href="https://github.com/pixgt-ai/pixgt-skills"><strong>点亮 GitHub Star ★</strong></a>
</p>

## 开源协议

[MIT](LICENSE)
