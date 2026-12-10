# Quant Field Notes Web · 量化实战知识库在线阅读版

> ### 🔀 入口导航
> - **📖 人类直接阅读**：**[打开在线网页版](https://liuyejinghong.github.io/quant-field-notes-web/)**（交互式知识图谱、正文术语悬停预览、反向链接与全站秒搜）
> - **🤖 给 AI Agent 挂载**：前往主仓库 **[`liuyejinghong/quant-field-notes`](https://github.com/liuyejinghong/quant-field-notes)**（30 秒接入 Claude Code / Antigravity / Cursor / Codex，按需检索不爆上下文）

## 架构设计：数据仓与展示仓完全解耦

| 仓库 | 职责 | 特点 |
| :--- | :--- | :--- |
| **[quant-field-notes](https://github.com/liuyejinghong/quant-field-notes)** | 纯 Markdown 知识资产 + 零依赖 CLI/门禁 + Agent Skill | 零前端依赖、极薄上下文、适配 `tobi/qmd` 与各类 AI Agent |
| **quant-field-notes-web**（本仓） | Quartz 4 静态站点配置 + 构建期概念自动内联脚本 + GitHub Pages 流水线 | 打开浏览器即读：交互式知识图谱、反向链接（Backlinks）、悬停浮窗预览（Popover）、KaTeX 公式与全文检索 |

## 核心特性

1. **零污染构建**：CI 在构建期临时拉取 `jackyzha0/quartz@v4` 与 `liuyejinghong/quant-field-notes@main`，主数据仓库永远保持纯 Markdown，无需安装 Obsidian 或本地服务。
2. **构建期首次术语自动内联（Wikipedia First-Occurrence Auto-Linker）**：`scripts/prepare_content.py` 仅在网页编译副本中，将正文首次出现的权威量化术语（如 `GLFT`、`LVR`、`VPIN`、`DSR`、`PBO`、`UFR`、`SuperSmoother`、`Nadaraya-Watson`、`Microprice` 等）自动挂链到对应定义卡，严格跳过标题、代码块、LaTeX 公式、表格与已有链接；在网页端自动激活**悬停预览 + 点击直跳 + 双向图谱边 + Backlinks**。
3. **每日定时 + 手动一键同步**：每天定时拉取上游数据仓最新卡片并发布至 GitHub Pages，也可在 Actions 页面随时手动触发 `Deploy Quartz 4 Site`。

## 本地调试（可选）

```bash
git clone --depth 1 --branch v4 https://github.com/jackyzha0/quartz.git _quartz
cp quartz.config.ts quartz.layout.ts _quartz/
python3 scripts/prepare_content.py --source ../quant-field-notes --out _quartz/content
cd _quartz && npm ci && npx quartz build --serve
```

## License

- 本仓库构建脚本与配置：[MIT License](LICENSE)
- 上游知识卡内容遵循 [`quant-field-notes`](https://github.com/liuyejinghong/quant-field-notes) 原协议（CC BY 4.0）
