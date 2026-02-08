# X Article 自动配图流水线

> 读取纯文字 Markdown → 自动分析内容 → 生成配图 → 注入图片 → 发布到 X Articles 草稿

基于 **Anchor-Lock Protocol（锚点锁定协议）** — 语义锚点定位 + 会话级后端锁定 + AST 感知注入。

这是一个 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) Skill，运行在 Claude 对话环境中。

## 工作流程

```
纯文字 Markdown
    │
    ▼
Phase 0: 内容分析 + 锚点规划 (Claude 对话内)
    │  → 解析文章结构、类型、调性
    │  → 确定配图数量和风格
    │  → 为每张图找到语义锚点（原文精确子串）
    │  → 输出 manifest.json
    ▼
Phase 1: 图片生成 (z-image / jimeng / gemini)
    │  → 会话级后端锁定（首图定终身）
    │  → 封面 4:3 生成 → 裁剪为 3:2
    │  → 正文图 16:9 直接生成
    ▼
Phase 2: Markdown 注入 (AST 感知)
    │  → 基于语义锚点定位插入位置
    │  → 代码块/表格为禁止插图区域
    │  → 输出 article-with-images.md
    ▼
Phase 3: 发布 (复用 x-article-publisher)
    │  → 浏览器自动化发布到 X Articles 草稿
    │  → NEVER publish — 只保存草稿
    ▼
X Articles 草稿（带封面图 + 正文配图）
```

## Quick Start

```bash
# 基础用法
/x-article-auto-illustration path/to/article.md

# 指定风格
/x-article-auto-illustration path/to/article.md --style watercolor

# 指定生图后端
/x-article-auto-illustration path/to/article.md --backend jimeng

# 指定配图数量
/x-article-auto-illustration path/to/article.md --count 5

# 仅生成配图不发布
/x-article-auto-illustration path/to/article.md --no-publish
```

## Anchor-Lock Protocol 核心

解决三个致命问题：

| 问题 | 错误假设 | 协议方案 |
|------|----------|----------|
| 定位漂移 | 行号/索引是稳定的 | **语义锚点** — 用原文精确子串定位 |
| 风格割裂 | 混合后端可接受 | **后端锁定** — 单次进程 = 单一风格 |
| 语法破坏 | 字符串替换是安全的 | **AST 感知** — Claude 理解 Markdown 结构 |

## 生图后端

| 后端 | 模型 | 认证 |
|------|------|------|
| z-image (默认) | Z-Image-Turbo | `$MODELSCOPE_API_KEY` |
| jimeng | jimeng-4.5 | `$JIMENG_TOKEN` |
| gemini | gemini-3-pro-image | `$GEMINI_API_KEY` |

## 前置依赖

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI 环境
- Python 3 + Pillow (`pip install Pillow`)
- jq (`brew install jq` on macOS)
- 至少一个生图后端的 API Key

## 安装

将本仓库克隆到 Claude Code skills 目录：

```bash
git clone https://github.com/yangliu2060/x-article-auto-illustration.git \
  ~/.claude/skills/x-article-auto-illustration
```

## 参数速查

| 参数 | 选项 | 默认值 |
|------|------|--------|
| `--style` | notion, watercolor, elegant, blueprint, warm, vintage 等 | 自动匹配 |
| `--backend` | z-image, jimeng, gemini | z-image |
| `--count` | 1-10 | 自动（基于文章长度） |
| `--max-count` | 1-10 | 10 |
| `--no-publish` | 仅生成带图 Markdown | false |
| `--no-illustration` | 跳过配图 | false |

## 项目结构

```
x-article-auto-illustration/
├── SKILL.md                      # 完整 skill 定义（详细协议规范）
├── README.md
└── scripts/
    ├── crop_cover.py             # 封面图 4:3 → 3:2 裁剪
    └── save_base64_image.py      # Gemini base64 图片提取保存
```

## 铁律

1. **NEVER publish** — 只保存草稿
2. **indexOf 找不到 = SKIP** — 绝不猜测插入位置
3. **单次进程 = 单一后端** — 风格一致性高于可用性
4. **不修改原文任何字符** — 只插入，不删改
5. **封面 prompt 必须包含 no text no words** — 防止生图带文字
6. **硬上限 10 张图** — 防止积分浪费
7. **代码块/表格内禁止插图** — 防止破坏 Markdown 结构

## 相关 Skills

| Skill | 关系 |
|-------|------|
| x-article-publisher | Phase 3 复用，浏览器自动化发布 |
| z-image | 默认生图后端 |
| jimeng-skill | 备选生图后端 |
| gemini-image | 备选生图后端 |

## License

MIT
