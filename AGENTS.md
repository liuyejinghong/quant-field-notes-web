# quant-field-notes-web

本仓为 **Quartz 4 静态站点发布仓**，与上游纯 Markdown 仓 `quant-field-notes` 解耦。流水线见 `.github/workflows/deploy.yml`，本地预览见 `README.md`。

## 维护范围
- 预处理与挂链：`scripts/prepare_content.py`（`CONCEPT_MAP`、`CARD_ALIASES`、索引/首页/更新日志）
- 站点配置与视觉：`quartz.config.ts`、`quartz.layout.ts`、`site.meta.ts`、`styles/custom.scss`、`components/`
- 发布流水线：`.github/workflows/deploy.yml`

## 本地预处理门禁
改动 `scripts/prepare_content.py` 后依次执行：
```bash
python3 -m py_compile scripts/prepare_content.py
python3 scripts/prepare_content.py --source ../quant-field-notes --out _quartz/content --meta-out _quartz/site.release.ts
git diff --check
```
- 内置链接校验（`verify_links`）与 CommonMark 加粗边界校验（`verify_commonmark_bold`），失败非零退出。
- `CONCEPT_MAP` 仅收无歧义术语，目标为上游 `kb/` 相对路径，运行时按长度降序匹配。

## 硬约束
- **禁止直接编辑衍生内容**：知识卡仅改上游仓；`_quartz/`、`_data/` 及 `--meta-out` 生成的 `site.release.ts` 不手改。
- **显式暂存**：仅用 `git add <path>`，禁止 `git add -A` 或 `git add .`。
- **保持极薄**：不写本机绝对路径或私有信息，不重复 `README.md` 克隆步骤。
