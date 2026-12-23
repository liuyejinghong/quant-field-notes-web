# Quant Field Notes Web · 量化实战知识库在线阅读版

> Note: The 485 field notes on the live site are currently written in Chinese.

> ### 入口导航
> - **人类直接阅读**：**[打开在线网页版](https://liuyejinghong.github.io/quant-field-notes-web/)**（Apple 极简液态玻璃主题、交互式知识图谱、正文术语悬停预览、反向链接与全站秒搜）
> - **给 AI Agent 挂载**：前往主仓库 **[`liuyejinghong/quant-field-notes`](https://github.com/liuyejinghong/quant-field-notes)**（30 秒接入 Antigravity / Cursor / Codex / Pi，按需检索不爆上下文）

## 架构设计：数据仓与展示仓完全解耦

| 仓库 | 职责 | 特点 |
| :--- | :--- | :--- |
| **[quant-field-notes](https://github.com/liuyejinghong/quant-field-notes)** | 纯 Markdown 知识资产 + 零依赖 CLI/门禁 + Agent Skill | 零前端依赖、极薄上下文、适配 `tobi/qmd` 与各类 AI Agent |
| **quant-field-notes-web**（本仓） | Quartz 4 静态站点配置 + 苹果极简液态玻璃主题与顶栏组件 + GitHub Pages 流水线 | 打开浏览器即读：全宽液态玻璃顶栏（GitHub 实时 Star / X 导流）、交互式知识图谱、反向链接、悬停浮窗预览、KaTeX 公式与全文检索 |

## 核心特性

1. **零污染构建**：CI 在构建期临时拉取 `jackyzha0/quartz@v4` 与 `liuyejinghong/quant-field-notes@main`，主数据仓库永远保持纯 Markdown，无需安装 Obsidian 或本地服务。
2. **Apple 极简 + 液态玻璃主题**：通过 `styles/custom.scss`、`site.meta.ts` 与 `components/` 零侵入注入自定义顶栏、正文一键复制 / Markdown 源码胶囊、浅/深双色模式与液态玻璃悬停浮窗。
3. **构建期首次术语自动内联**：`scripts/prepare_content.py` 仅在网页编译副本中，将正文首次出现的权威量化术语（如 `GLFT`、`LVR`、`VPIN`、`DSR`、`PBO`、`UFR`、`SuperSmoother`、`Nadaraya-Watson`、`Microprice` 等）自动挂链到对应定义卡，严格跳过标题、代码块、LaTeX 公式、表格与已有链接。
4. **每日定时 + 手动一键同步**：每天定时拉取上游数据仓最新卡片并发布至 GitHub Pages，也可在 Actions 页面随时手动触发 `Deploy Quartz 4 Site`。

## 本地调试

```bash
git clone --depth 1 --branch v4 https://github.com/jackyzha0/quartz.git _quartz
cp quartz.config.ts quartz.layout.ts site.meta.ts _quartz/
cp styles/custom.scss _quartz/quartz/styles/custom.scss
rm -rf _quartz/quartz/custom-components && cp -r components _quartz/quartz/custom-components
python3 scripts/prepare_content.py --source ../quant-field-notes --out _quartz/content
cd _quartz && npm ci && npx quartz build --serve
```

## 自定义配置入口

- **导流链接与顶栏导航**：编辑 `site.meta.ts`（GitHub 仓库/实时 Star、X 账号与顶栏分区导航）
- **视觉样式与液态玻璃材质**：编辑 `styles/custom.scss`
- **自定义组件**：`components/TopBar.tsx`、`components/ArticleActions.tsx`、`components/SidebarBadge.tsx`

## License

- 本仓库构建脚本与配置：[MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE)
- 上游知识卡与原创文档遵循 [`quant-field-notes`](https://github.com/liuyejinghong/quant-field-notes) 协议：默认采用 **MITNC-1.0**（仅 46 篇改编卡中源自 `@RitOnchain/awesome-claude-trading` 的基础内容保留 `CC BY 4.0` 例外）
