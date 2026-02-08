---
name: x-article-auto-illustration
description: "X Article 自动配图流水线。读取纯文字 Markdown，基于 Anchor-Lock Protocol 自动分析内容、生成配图、注入图片，最终通过 x-article-publisher 发布草稿。支持 z-image/jimeng/gemini 三后端，会话级风格锁定。"
license: MIT
metadata:
  version: 1.0.0
  model: claude-opus-4-6
  domains: [content-creation, illustration, publishing, automation]
  type: orchestrator
  inputs: [markdown-file]
  outputs: [illustrated-article, x-articles-draft]
---

# X Article 自动配图流水线

读取纯文字 Markdown → 自动分析内容 → 生成配图 → 注入图片 → 发布到 X Articles 草稿。

基于 **Anchor-Lock Protocol（锚点锁定协议）** — 语义锚点定位 + 会话级后端锁定 + AST 感知注入。

---

## Quick Start

```bash
# 基础用法：纯文字 Markdown → 自动配图 → 发布草稿
/x-article-auto-illustration path/to/article.md

# 指定风格
/x-article-auto-illustration path/to/article.md --style watercolor

# 指定生图后端
/x-article-auto-illustration path/to/article.md --backend jimeng

# 指定配图数量
/x-article-auto-illustration path/to/article.md --count 5

# 仅生成配图不发布
/x-article-auto-illustration path/to/article.md --no-publish

# 跳过配图直接发布（降级为 x-article-publisher）
/x-article-auto-illustration path/to/article.md --no-illustration
```

---

## Triggers

- `/x-article-auto-illustration {file}` — 主命令
- `自动配图发布` — 中文触发
- `auto illustrate and publish` — 英文触发
- `给文章配图并发布到X` — 完整中文
- `publish with auto images` — 完整英文

---

## Prerequisites

| 依赖 | 用途 | 获取方式 |
|------|------|---------|
| `MODELSCOPE_API_KEY` | z-image 后端 | 环境变量或 z-image/config/secrets.md |
| `JIMENG_TOKEN` | jimeng 后端 | 环境变量（jimeng 网站 sessionid） |
| `GEMINI_API_KEY` | gemini 后端 | 环境变量或 gemini-image/config/secrets.md |
| Python 3 + Pillow | 封面裁剪 | `pip install Pillow` |
| jq | JSON 解析 | `brew install jq` (macOS) |

---

## Backend Configuration

**所有易变的 API 端点和模型名集中在此。** 当后端 API 变更时，只需修改此表：

| 后端 | 端点 | 模型 | 认证方式 |
|------|------|------|---------|
| z-image | 通过 `~/.claude/skills/z-image/scripts/generate.py` 封装 | Z-Image-Turbo | `$MODELSCOPE_API_KEY` |
| jimeng | `https://jimeng1.duckcloud.fun/v1/images/generations` | `jimeng-4.5` | `$JIMENG_TOKEN` |
| gemini | `http://127.0.0.1:8045/v1/chat/completions` | `gemini-3-pro-image` | `$GEMINI_API_KEY` |

> **维护提示**：当 jimeng 或 gemini 的端点/模型名变更时，更新此表和下方 Phase 1 中对应的 curl 命令。

---

## Quick Reference

| 参数 | 选项 | 默认值 |
|------|------|--------|
| `--style` | notion, watercolor, elegant, blueprint, warm, vintage 等 20+ 风格（完整列表见 article-illustrator） | 自动匹配 |
| `--backend` | z-image, jimeng, gemini | z-image |
| `--count` | 1-10 | 自动（基于文章长度） |
| `--max-count` | 1-10 | 10 |
| `--no-publish` | 仅生成带图 Markdown | false |
| `--no-illustration` | 跳过配图 | false |
| `--output` | 图片输出目录 | 文章同目录/images/ |

---

## How It Works

```
纯文字 Markdown
    │
    ▼
┌─────────────────────────────────────────────────┐
│ Phase 0: 内容分析 + 锚点规划 (Claude 对话内)     │
│ • 解析文章结构、类型、调性                       │
│ • 确定配图数量和风格                             │
│ • 为每张图找到语义锚点（原文精确子串）           │
│ • 生成图片 prompt                                │
│ • 输出 manifest.json                             │
├─────────────────────────────────────────────────┤
│ Phase 1: 图片生成 (curl API 调用)                │
│ • 会话级后端锁定（首图定终身）                   │
│ • z-image/jimeng/gemini 三后端                   │
│ • 封面图 4:3 生成 → crop_cover.py 裁剪为 3:2    │
│ • 正文图 16:9 直接生成                           │
│ • 失败 = SKIP，绝不降级到异构后端               │
├─────────────────────────────────────────────────┤
│ Phase 2: Markdown 注入 (Claude AST 感知)         │
│ • 基于语义锚点定位插入位置                       │
│ • indexOf 精确匹配，找不到就 SKIP               │
│ • 代码块/表格为禁止插图区域                      │
│ • 输出 article-with-images.md                    │
├─────────────────────────────────────────────────┤
│ Phase 3: 发布 (复用 x-article-publisher)         │
│ • parse_markdown.py 解析带图 Markdown            │
│ • 浏览器自动化发布到 X Articles 草稿             │
│ • NEVER publish — 只保存草稿                     │
└─────────────────────────────────────────────────┘
    │
    ▼
X Articles 草稿（带封面图 + 正文配图）
```

---

## Anchor-Lock Protocol（锚点锁定协议）

本 skill 的核心创新。解决三个致命问题：

| 问题 | 错误假设 | 协议方案 |
|------|---------|---------|
| 定位漂移 | 行号/索引是稳定的 | **语义锚点** — 用原文精确子串定位 |
| 风格割裂 | 混合后端可接受 | **后端锁定** — 单次进程=单一风格 |
| 语法破坏 | 字符串替换是安全的 | **AST 感知** — Claude 理解 Markdown 结构 |

### 1. 语义锚点 (Semantic Anchor)

每张图的位置用原文精确子串标记，而非行号或段落索引：

```json
{
  "id": "illust-01",
  "anchor": {
    "section_path": ["什么是 Prompt Engineering"],
    "semantic_fragment": "设计和优化 AI 输入的艺术",
    "position": "after"
  },
  "prompt": "..."
}
```

**规则：**
- `semantic_fragment` 必须是原文的精确子串（15-50 字符）
- 用 `indexOf` 定位，找不到 = SKIP（严禁猜测）
- `section_path` 提供面包屑上下文，辅助定位

### 2. 会话级后端锁定 (Session-Level Backend Locking)

```
单次 CLI 进程 = 单一视觉风格

默认 z-image
  → 首张图成功 → 锁定 z-image，全篇不变
  → 首张图失败 → 重试 3 次（指数退避）
    → 仍失败 → 整体切换 jimeng
      → jimeng 也失败 → 整体切换 gemini
        → gemini 也失败 → 放弃配图，降级为纯文字发布

一旦锁定后端，单张图失败 = SKIP 该图，绝不切换后端
```

### 3. AST 感知注入

Claude 自身就是最好的 AST 感知引擎：
- 读取 Markdown，理解结构
- 在语义锚点对应段落之后插入 `![](images/illust-01.jpg)`
- **禁止插图区域**：代码块、表格、及其紧邻段落
- 找不到锚点就跳过，绝不破坏原文结构

---

## Phase 0: 内容分析 + 锚点规划

Claude 在对话内执行以下分析，输出 `manifest.json`：

### Step 0.1: 读取文章

```
读取用户提供的 Markdown 文件全文。
```

### Step 0.2: 分析文章

确定以下信息：

| 分析项 | 输出 |
|--------|------|
| 文章类型 | 技术/商业/个人成长/科学/历史/生活 |
| 推荐风格 | 基于类型自动匹配（用户可覆盖） |
| 文章长度 | 字数统计 |
| 配图数量 | 基于长度（见密度表） |

**配图密度表：**

| 文章长度 | 配图数（含封面） | 硬上限 |
|---------|----------------|--------|
| < 1000 字 | 1-3 | 10 |
| 1000-3000 字 | 3-6 | 10 |
| 3000-5000 字 | 5-8 | 10 |
| > 5000 字 | 6-10 | 10 |

**风格自动匹配：**

| 文章类型 | 推荐风格 |
|---------|---------|
| 技术教程 | notion, blueprint |
| 商业分析 | elegant, editorial |
| 个人成长 | warm, watercolor |
| 科学解读 | scientific, intuition-machine |
| 历史文化 | vintage |
| 生活方式 | nature, playful |

### Step 0.3: 生成 manifest.json

为每张配图确定语义锚点和 prompt，输出结构化 manifest：

```json
{
  "article": {
    "file": "path/to/article.md",
    "title": "文章标题",
    "type": "技术教程",
    "word_count": 3200,
    "style": "notion"
  },
  "backend": "z-image",
  "images": [
    {
      "id": "cover",
      "type": "cover",
      "anchor": null,
      "prompt": "A clean minimalist workspace with code editor, soft lighting, top-heavy composition, subject centered, no text no words no typography",
      "size": "1216x912",
      "crop_to": "3:2",
      "status": "pending"
    },
    {
      "id": "illust-01",
      "type": "body",
      "anchor": {
        "section_path": ["什么是 Prompt Engineering"],
        "semantic_fragment": "设计和优化 AI 输入的艺术",
        "position": "after"
      },
      "prompt": "Abstract visualization of human communicating with AI through structured language, notion style, clean lines",
      "size": "1024x576",
      "status": "pending"
    }
  ]
}
```

**manifest 规则：**

| 字段 | 规则 |
|------|------|
| `id` | 封面固定 `cover`，正文 `illust-01` 到 `illust-09` |
| `type` | `cover` 或 `body` |
| `anchor.semantic_fragment` | 原文精确子串，15-50 字符，用 indexOf 可定位 |
| `anchor.section_path` | 最近的标题层级路径（面包屑） |
| `anchor.position` | 固定 `after`（在锚点所在段落之后插入） |
| `prompt` | 英文，描述画面内容，包含风格关键词 |
| `size` | 封面 `1216x912`(4:3)，正文 `1024x576`(16:9) |
| `crop_to` | 仅封面需要，值为 `3:2` |

**锚点选择原则：**
- 选择段落中最具辨识度的子串（避免"请参考"等通用短语）
- 优先选择包含专有名词、数字、或独特表述的片段
- 禁止在代码块、表格、引用块内选择锚点
- 每个锚点在全文中必须唯一（indexOf 只命中一次）

将 manifest 保存到文章同目录：`path/to/manifest.json`

---

## Phase 1: 图片生成

基于 manifest.json 逐张生成图片。**会话级后端锁定**在此阶段执行。

### 后端锁定流程

```
读取 manifest.backend（默认 z-image）
  │
  ├─ 生成第 1 张图（封面）
  │   ├─ 成功 → 锁定该后端，继续生成剩余图片
  │   └─ 失败 → 重试 3 次（指数退避：5s, 15s, 45s）
  │       └─ 仍失败 → 切换到下一个后端（jimeng → gemini）
  │           └─ 所有后端都失败 → 放弃配图，降级纯文字发布
  │
  ├─ 后端已锁定后，生成第 2-N 张图
  │   ├─ 成功 → 更新 manifest status = "done"
  │   └─ 失败 → 重试 2 次 → 仍失败 → status = "skipped"
  │       （绝不切换后端，保持风格一致）
  │
  └─ 全部完成 → 保存更新后的 manifest.json
```

### 后端 A: z-image（默认）

使用 z-image skill 的 generate.py：

```bash
# 正文图 16:9
python ~/.claude/skills/z-image/scripts/generate.py \
  "prompt text here" \
  --style notion \
  --size 1024x576 \
  --output path/to/images/

# 封面图 4:3
python ~/.claude/skills/z-image/scripts/generate.py \
  "prompt text here, subject centered, top-heavy composition" \
  --style notion \
  --size 1216x912 \
  --output path/to/images/

# 封面裁剪 4:3 → 3:2
python ~/.claude/skills/x-article-auto-illustration/scripts/crop_cover.py \
  path/to/images/cover.png
```

### 后端 B: jimeng

```bash
# 正文图 16:9
curl -s -X POST 'https://jimeng1.duckcloud.fun/v1/images/generations' \
  -H "Authorization: Bearer $JIMENG_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "jimeng-4.5",
    "prompt": "prompt text here",
    "ratio": "16:9",
    "resolution": "2k"
  }'
# 响应: {"data": [{"url": "https://..."}, ...]}  取 data[0].url 下载

# 封面图 4:3
curl -s -X POST 'https://jimeng1.duckcloud.fun/v1/images/generations' \
  -H "Authorization: Bearer $JIMENG_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "jimeng-4.5",
    "prompt": "prompt text here, subject centered, top-heavy composition",
    "ratio": "4:3",
    "resolution": "2k"
  }'
# 下载后裁剪
python ~/.claude/skills/x-article-auto-illustration/scripts/crop_cover.py \
  path/to/images/cover.jpg
```

### 后端 C: gemini

```bash
# 正文图 16:9（注意：端点和模型名见 Backend Configuration 表）
RESPONSE=$(curl -s --noproxy '*' -X POST "http://127.0.0.1:8045/v1/chat/completions" \
  -H "Authorization: Bearer $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  --max-time 180 \
  -d '{
    "model": "gemini-3-pro-image",
    "messages": [{"role": "user", "content": "prompt text here"}],
    "size": "1280x720"
  }')
# 响应: choices[0].message.content = "![image](data:image/jpeg;base64,...)"
# 提取 base64 并保存：
python ~/.claude/skills/x-article-auto-illustration/scripts/save_base64_image.py \
  "$(echo "$RESPONSE" | jq -r '.choices[0].message.content')" \
  path/to/images/illust-01.jpg

# 封面图 4:3
RESPONSE=$(curl -s --noproxy '*' -X POST "http://127.0.0.1:8045/v1/chat/completions" \
  -H "Authorization: Bearer $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  --max-time 180 \
  -d '{
    "model": "gemini-3-pro-image",
    "messages": [{"role": "user", "content": "prompt text here, subject centered, top-heavy composition"}],
    "size": "1216x896"
  }')
# 保存 + 裁剪
python ~/.claude/skills/x-article-auto-illustration/scripts/save_base64_image.py \
  "$(echo "$RESPONSE" | jq -r '.choices[0].message.content')" \
  path/to/images/cover.jpg
python ~/.claude/skills/x-article-auto-illustration/scripts/crop_cover.py \
  path/to/images/cover.jpg
```

### 图片命名规范

| 类型 | 文件名 | 说明 |
|------|--------|------|
| 封面 | `cover.jpg` 或 `cover.png` | 裁剪后 3:2 |
| 正文 | `illust-01.jpg` ... `illust-09.jpg` | 16:9 |

所有图片保存到：`{文章目录}/images/`

### 生成后更新 manifest

每张图生成后，更新 manifest.json 中对应条目的 status：

| status | 含义 |
|--------|------|
| `pending` | 待生成 |
| `done` | 生成成功，`image_path` 已填充 |
| `skipped` | 生成失败，已跳过 |

---

## Phase 2: Markdown 注入

基于 manifest.json 中 status=done 的图片，将图片引用注入原文 Markdown。

### 注入流程

```
读取原文 Markdown 全文
  │
  ├─ 遍历 manifest.images（跳过 status != done 的条目）
  │
  ├─ 对于封面图（id=cover）：
  │   └─ 在文章标题（第一个 # 标题）之后插入：
  │       ![cover](images/cover.jpg)
  │
  ├─ 对于正文图（id=illust-XX）：
  │   ├─ 取 anchor.semantic_fragment
  │   ├─ 在原文中执行 indexOf 精确匹配
  │   │   ├─ 找到 → 定位到该片段所在段落的末尾
  │   │   │   └─ 在段落末尾的下一行插入空行 + 图片引用
  │   │   └─ 找不到 → SKIP，打印警告，绝不猜测
  │   │
  │   └─ 安全检查：
  │       ├─ 插入点在代码块内？→ SKIP
  │       ├─ 插入点在表格内？→ SKIP
  │       └─ 插入点在 HTML 块内？→ SKIP
  │
  └─ 输出 article-with-images.md
```

### 注入格式

```markdown
<!-- 封面图：标题之后 -->
# 文章标题

![cover](images/cover.jpg)

正文第一段...

<!-- 正文图：锚点段落之后 -->
这是包含"设计和优化 AI 输入的艺术"的段落。

![illust-01](images/illust-01.jpg)

下一个段落...
```

### 禁止插图区域（Exclusion Zones）

以下区域内及其紧邻的上下一行，禁止插入图片：

| 区域 | 识别方式 |
|------|---------|
| 代码块 | ` ``` ` 围栏之间 |
| 表格 | `\|` 开头的连续行 |
| HTML 块 | `<div>`, `<table>` 等标签之间 |
| 引用块 | `>` 开头的连续行（可选，默认允许在引用块后插图） |

### 注入铁律

1. **indexOf 找不到 = SKIP** — 绝不用模糊匹配、正则、或"最接近的段落"替代
2. **不修改原文任何字符** — 只在段落之间插入新行
3. **图片引用用相对路径** — `images/illust-01.jpg`，不用绝对路径
4. **每张图前后各一个空行** — 确保 Markdown 渲染正确
5. **保持图片顺序** — 按 manifest 中的顺序从上到下注入

输出文件保存为：`{文章目录}/article-with-images.md`

---

## Phase 3: 发布到 X Articles 草稿

复用 `x-article-publisher` skill 将带图 Markdown 发布为草稿。

### 发布流程

```
article-with-images.md
  │
  ├─ 调用 parse_markdown.py 解析
  │   python ~/.claude/skills/x-article-publisher/scripts/parse_markdown.py \
  │     path/to/article-with-images.md
  │   → 输出 JSON：title, cover_image, content_images[], html, total_blocks
  │
  ├─ 启动浏览器自动化（Playwright MCP）
  │   ├─ 导航到 X Articles 编辑器
  │   ├─ 填入标题
  │   ├─ 粘贴 HTML 内容
  │   ├─ 上传封面图（如果有）
  │   ├─ 按 block_index 插入正文图片
  │   └─ 保存为草稿（NEVER publish）
  │
  └─ 告知用户："草稿已保存，请在 X 编辑器中检查配图效果"
```

### 关键约束

- **NEVER publish** — 只保存草稿，用户手动发布
- 如果 `--no-publish` 参数被指定，跳过 Phase 3，只输出 `article-with-images.md`
- 如果 `--no-illustration` 参数被指定，跳过 Phase 0-2，直接用原文调用 x-article-publisher

---

## Critical Rules

### 铁律（违反任何一条 = 流程失败）

| # | 规则 | 原因 |
|---|------|------|
| 1 | **NEVER publish** — 只保存草稿 | 防止未审核内容发布 |
| 2 | **indexOf 找不到 = SKIP** | 防止图片插入错误位置 |
| 3 | **单次进程 = 单一后端** | 防止视觉风格割裂 |
| 4 | **不修改原文任何字符** | 只插入，不删改 |
| 5 | **封面 prompt 必须包含 no text no words** | 防止生图带文字（X Articles 标题由 CSS 叠加） |
| 6 | **硬上限 10 张图** | 防止积分浪费和发布超时 |
| 7 | **代码块/表格内禁止插图** | 防止破坏 Markdown 结构 |

### 错误处理

| 场景 | 处理方式 |
|------|---------|
| 文件不存在 | 报错退出 |
| 文件不是 Markdown | 报错退出 |
| 所有后端都失败 | 降级为纯文字发布（无配图） |
| 单张图生成失败（后端已锁定） | SKIP 该图，继续下一张 |
| 锚点找不到 | SKIP 该图，打印警告 |
| 图片数量为 0（全部 SKIP） | 降级为纯文字发布 |

---

## Anti-Patterns

| 避免 | 原因 | 正确做法 |
|------|------|---------|
| 用行号定位插入点 | 格式化后行号漂移 | 用语义锚点（原文子串） |
| 混用 z-image 和 gemini | 风格割裂比没图更糟 | 会话级后端锁定 |
| 在代码块后紧跟插图 | 视觉干扰，破坏阅读节奏 | 代码块为禁止插图区域 |
| 用模糊匹配替代精确匹配 | MVP 阶段引入不必要复杂度 | indexOf 精确匹配 + SKIP |
| 封面图带文字 | 与 X Articles 标题重叠 | negative prompt: no text |
| 一次生成超过 10 张图 | 积分浪费，发布超时 | 硬上限 10 张 |
| 生成失败时降级到异构后端 | 风格不一致 | SKIP 该图 |
| 修改原文内容 | 破坏用户创作 | 只在段落间插入图片引用 |

---

## Scripts

本 skill 包含两个辅助脚本：

### crop_cover.py

裁剪封面图从 4:3 到 3:2（X Articles 封面要求）。

```bash
# 基础用法（覆盖原文件）
python ~/.claude/skills/x-article-auto-illustration/scripts/crop_cover.py input.jpg

# 指定输出路径
python ~/.claude/skills/x-article-auto-illustration/scripts/crop_cover.py input.jpg output.jpg
```

数学：4:3 (1.333) → 3:2 (1.500)，裁剪顶部和底部各 ~5.5%（中心裁剪）。

### save_base64_image.py

从 Gemini API 响应中提取 base64 图片数据并保存。

```bash
# 从字符串保存
python ~/.claude/skills/x-article-auto-illustration/scripts/save_base64_image.py \
  "data:image/jpeg;base64,/9j/4AAQ..." output.jpg

# 从 stdin 保存
echo "$BASE64_DATA" | python ~/.claude/skills/x-article-auto-illustration/scripts/save_base64_image.py \
  - output.jpg

# 从文件保存
python ~/.claude/skills/x-article-auto-illustration/scripts/save_base64_image.py \
  response.txt output.jpg
```

---

## Verification Checklist

执行完成后，检查以下项目：

- [ ] manifest.json 已生成，所有锚点在原文中可 indexOf 定位
- [ ] 所有图片已保存到 `images/` 目录
- [ ] 封面图已裁剪为 3:2 比例
- [ ] article-with-images.md 已生成
- [ ] 原文内容未被修改（仅插入了图片引用）
- [ ] 没有图片插入在代码块或表格内
- [ ] 所有图片使用同一后端生成（风格一致）
- [ ] X Articles 草稿已保存（如未指定 --no-publish）
- [ ] 告知用户检查草稿

---

## Related Skills

| Skill | 关系 |
|-------|------|
| `x-article-publisher` | Phase 3 复用，负责浏览器自动化发布 |
| `article-illustrator` | 配图规划参考，20+ 风格定义 |
| `z-image` | 默认生图后端 |
| `jimeng-skill` | 备选生图后端 |
| `gemini-image` | 备选生图后端 |
| `cover-image` | 封面图风格参考 |

---

## Extension Points

1. **Levenshtein 模糊匹配** — 当 indexOf 精确匹配不够用时，引入模糊匹配（阈值 0.85）
2. **Dry-Run Level 2** — 执行 Planner + Injector 全部逻辑，跳过生图 API
3. **failed_injections.json** — 遥测输出，记录所有 SKIP 的图片和原因
4. **自适应阈值引擎** — 根据章节类型动态调整匹配阈值
5. **批量处理** — 支持一次处理多篇文章

---

## Obsolescence Triggers

以下外部变化会导致本 skill 需要更新：

| 触发事件 | 影响范围 | 缓解措施 |
|---------|---------|---------|
| jimeng API 端点变更 | Phase 1 jimeng curl 命令失效 | 更新 Backend Configuration 表和 Phase 1 curl 命令 |
| gemini 本地代理端口/模型名变更 | Phase 1 gemini curl 命令失效 | 更新 Backend Configuration 表和 Phase 1 curl 命令 |
| z-image generate.py CLI 参数变更 | Phase 1 z-image 调用失效 | 更新 Phase 1 z-image 命令 |
| X Articles 编辑器 UI 重构 | Phase 3 浏览器自动化失效 | 更新 x-article-publisher skill（本 skill 仅调用） |
| Playwright MCP 接口变更 | Phase 3 浏览器自动化失效 | 更新 x-article-publisher skill |
| parse_markdown.py 输出格式变更 | Phase 3 数据解析失效 | 适配新的 JSON 输出格式 |
| X Articles 封面比例从 3:2 变更 | crop_cover.py 裁剪比例错误 | 修改 crop_cover.py 的目标比例 |

**核心协议（Anchor-Lock Protocol）不受上述变化影响** — 语义锚点、后端锁定、AST 感知注入是架构级设计，不依赖任何特定 API。
