#!/usr/bin/env python3
"""Prepare upstream quant-field-notes Markdown for Quartz 4 with first-occurrence concept auto-linking."""
from __future__ import annotations

import argparse
import os
import re
import shutil
from pathlib import Path

DOMAIN_TITLES: dict[str, tuple[str, str]] = {
    "01-foundations": ("01 · 数理基础与术语", "Foundations & Glossary"),
    "02-strategies": ("02 · 策略家族百科", "Strategy Library"),
    "03-backtesting-validation": ("03 · 回测验证与反过拟合", "Backtesting & Validation"),
    "04-execution-microstructure": ("04 · 执行微结构与链上机制", "Execution, Microstructure & On-Chain"),
    "05-risk-portfolio": ("05 · 风控与仓位组合", "Risk & Portfolio Construction"),
    "06-research-systems": ("06 · 量化系统与模型架构", "Research Systems, Models & Data"),
    "07-postmortems-cases": ("07 · 外部案例与实证尸检", "Postmortems & Empirical Case Studies"),
    "08-agent-workflows": ("08 · AI 辅助量化工作流与护栏", "Agent Workflows & Safety Guardrails"),
    "09-indicators-factors": ("09 · 技术指标与量化因子库", "Indicators & Alpha Factors"),
}

# Curated unambiguous quant concepts -> canonical relative path inside kb/
# Sorted longer-first at runtime to prevent partial-match collisions.
CONCEPT_MAP: list[tuple[str, str]] = [
    ("Avellaneda-Stoikov", "04-execution-microstructure/avellaneda-stoikov-and-glft-mm.md"),
    ("GLFT", "04-execution-microstructure/avellaneda-stoikov-and-glft-mm.md"),
    ("Almgren-Chriss", "04-execution-microstructure/algorithms-twap-vwap-almgren-chriss.md"),
    ("Maker-First", "04-execution-microstructure/maker-first-and-adverse-selection.md"),
    ("Microprice", "04-execution-microstructure/lob-queue-priority-and-microprice.md"),
    ("Queue Position", "04-execution-microstructure/queue-position-and-latency-modeling.md"),
    ("VPIN", "04-execution-microstructure/vpin-and-order-flow-toxicity.md"),
    ("LVR", "04-execution-microstructure/uniswap-v3-lvr-and-jit.md"),
    ("无常损失", "04-execution-microstructure/uniswap-v3-lvr-and-jit.md"),
    ("UFR", "04-execution-microstructure/retail-zero-fee-market-making.md"),
    ("Deflated Sharpe", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("DSR", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("CSCV", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("PBO", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("Hansen SPA", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("Purged K-Fold", "03-backtesting-validation/walk-forward-and-cpcv.md"),
    ("CPCV", "03-backtesting-validation/walk-forward-and-cpcv.md"),
    ("Trade Autopsy", "03-backtesting-validation/trade-loss-forensics.md"),
    ("Triple Barrier", "01-foundations/triple-barrier-and-meta-labeling.md"),
    ("元标签", "01-foundations/triple-barrier-and-meta-labeling.md"),
    ("Fractional Differentiation", "01-foundations/fractional-differentiation.md"),
    ("分数阶差分", "01-foundations/fractional-differentiation.md"),
    ("Ornstein-Uhlenbeck", "01-foundations/cointegration-hurst-and-ou.md"),
    ("Hurst", "01-foundations/cointegration-hurst-and-ou.md"),
    ("Kalman", "01-foundations/kalman-filter-and-state-space.md"),
    ("卡尔曼滤波", "01-foundations/kalman-filter-and-state-space.md"),
    ("GARCH", "01-foundations/garch-har-volatility-modeling.md"),
    ("Copula", "01-foundations/extreme-value-theory-and-copulas.md"),
    ("凯利公式", "05-risk-portfolio/kelly-criterion.md"),
    ("Black-Litterman", "05-risk-portfolio/mvo-shrinkage-and-black-litterman.md"),
    ("HRP", "05-risk-portfolio/hierarchical-risk-parity-hrp.md"),
    ("CVaR", "05-risk-portfolio/var-cvar-and-stress-testing.md"),
    ("Volatility Drag", "05-risk-portfolio/volatility-drag-and-leverage-decay.md"),
    ("SuperSmoother", "09-indicators-factors/ehlers-dsp-filters-and-cycles.md"),
    ("Roofing Filter", "09-indicators-factors/ehlers-dsp-filters-and-cycles.md"),
    ("MAMA/FAMA", "09-indicators-factors/ehlers-dsp-filters-and-cycles.md"),
    ("Nadaraya-Watson", "09-indicators-factors/kernel-regression-and-knn-indicators.md"),
    ("Lorentzian", "09-indicators-factors/kernel-regression-and-knn-indicators.md"),
    ("Volume Profile", "09-indicators-factors/volume-profile-and-footprint-microstructure.md"),
    ("Footprint", "09-indicators-factors/volume-profile-and-footprint-microstructure.md"),
    ("Anchored VWAP", "09-indicators-factors/vwap-and-anchored-vwap.md"),
    ("VWAP", "09-indicators-factors/vwap-and-anchored-vwap.md"),
    ("CVD", "09-indicators-factors/cvd-and-order-flow-delta.md"),
    ("Heikin-Ashi", "09-indicators-factors/heikin-ashi-and-renko-bars.md"),
    ("SuperTrend", "09-indicators-factors/adaptive-moving-averages.md"),
    ("KAMA", "09-indicators-factors/adaptive-moving-averages.md"),
    ("Chandelier Exit", "09-indicators-factors/parabolic-sar-and-chandelier-exit.md"),
    ("Donchian", "09-indicators-factors/ichimoku-and-donchian-channels.md"),
    ("Connors RSI", "09-indicators-factors/rsi-connors-and-ibs.md"),
    ("Order Block", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("FVG", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("WorldQuant 101", "09-indicators-factors/worldquant-101-alphas.md"),
    ("Alpha158", "09-indicators-factors/alpha158-and-expression-engines.md"),
    ("KunQuant", "09-indicators-factors/alpha158-and-expression-engines.md"),
    ("CFTC COT", "09-indicators-factors/cot-and-sentiment-positioning.md"),
    ("HftBacktest", "06-research-systems/hftbacktest-architecture.md"),
    ("NautilusTrader", "06-research-systems/nautilus-trader-architecture.md"),
    ("PySystemTrade", "06-research-systems/pysystemtrade-architecture.md"),
    ("Qlib", "06-research-systems/qlib-methodology-and-crypto-migration.md"),
    ("RD-Agent", "06-research-systems/rd-agent-and-research-automation.md"),
    ("Knight Capital", "07-postmortems-cases/case-knight-capital-2012.md"),
    ("LTCM", "07-postmortems-cases/case-ltcm-1998.md"),
    ("Volmageddon", "07-postmortems-cases/case-volmageddon-xiv-2018.md"),
    ("EWMAC", "02-strategies/multi-asset/ewmac-trend-forecast.md"),
    ("Dual Thrust", "02-strategies/multi-asset/dual-thrust.md"),
    ("R-Breaker", "02-strategies/multi-asset/r-breaker.md"),
    ("PEAD", "02-strategies/equities/post-earnings-drift.md"),
    ("Piotroski F", "02-strategies/equities/piotroski-f-score.md"),
]

# Protected inline spans where auto-linking must NEVER touch text
PROTECTED_SPAN_RE = re.compile(
    r"(\[[^\]]*\]\([^)]+\)|`[^`]+`|\$\$[^$]+\$\$|\$[^$\n]+\$|https?://\S+)"
)
EXISTING_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+\.md(?:#[^)]+)?)\)")
MAX_AUTO_LINKS_PER_CARD = 8


def _is_ascii_term(term: str) -> bool:
    return all(ord(ch) < 128 for ch in term)


def _compile_concept_patterns(out_dir: Path) -> list[tuple[str, re.Pattern[str], Path]]:
    compiled: list[tuple[str, re.Pattern[str], Path]] = []
    for term, rel_target in sorted(CONCEPT_MAP, key=lambda x: -len(x[0])):
        target_path = (out_dir / rel_target).resolve()
        if not target_path.exists():
            continue
        esc = re.escape(term)
        if _is_ascii_term(term):
            pat = re.compile(rf"(?<![A-Za-z0-9_/-]){esc}(?![A-Za-z0-9_/-])")
        else:
            pat = re.compile(esc)
        compiled.append((term, pat, target_path))
    return compiled


def autolink_card(md_path: Path, patterns: list[tuple[str, re.Pattern[str], Path]]) -> int:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return 0
    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        return 0
    fm_block, body = parts[0], parts[1]

    self_abs = md_path.resolve()
    linked_targets: set[Path] = {self_abs}
    prose_only = body.split("\n## 关联卡片", 1)[0]
    for raw_t in EXISTING_LINK_RE.findall(prose_only):
        if raw_t.startswith(("http://", "https://")):
            continue
        clean = raw_t.split("#", 1)[0]
        linked_targets.add((md_path.parent / clean).resolve())

    lines = body.splitlines()
    out_lines: list[str] = []
    in_code = False
    in_math_block = False
    in_related = False
    injected = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            out_lines.append(line)
            continue
        if stripped.startswith("$$"):
            if stripped == "$$" or stripped.count("$$") == 1:
                in_math_block = not in_math_block
            out_lines.append(line)
            continue
        if stripped.startswith("## 关联卡片"):
            in_related = True
            out_lines.append(line)
            continue
        if (
            in_code
            or in_math_block
            or in_related
            or not stripped
            or stripped.startswith(("#", "|", "---"))
            or injected >= MAX_AUTO_LINKS_PER_CARD
        ):
            out_lines.append(line)
            continue

        # Process only plain-text segments outside protected spans
        segments = PROTECTED_SPAN_RE.split(line)
        for idx in range(0, len(segments), 2):
            seg = segments[idx]
            if not seg or injected >= MAX_AUTO_LINKS_PER_CARD:
                continue
            for term, pat, target_abs in patterns:
                if injected >= MAX_AUTO_LINKS_PER_CARD:
                    break
                if target_abs in linked_targets:
                    continue
                m = pat.search(seg)
                if not m:
                    continue
                rel_link = os.path.relpath(target_abs, md_path.parent).replace(os.sep, "/")
                seg = seg[: m.start()] + f"[{m.group(0)}]({rel_link})" + seg[m.end() :]
                linked_targets.add(target_abs)
                injected += 1
            segments[idx] = seg
        out_lines.append("".join(segments))

    if injected > 0:
        md_path.write_text(fm_block + "\n---\n" + "\n".join(out_lines) + "\n", encoding="utf-8")
    return injected


def build_homepage(src_root: Path, out_dir: Path) -> None:
    index_src = src_root / "INDEX.md"
    raw = index_src.read_text(encoding="utf-8")
    # Remove HTML anchors and top CLI code tip that refers to local scripts, rewrite kb/ links
    body = re.sub(r"<a id=\"[^\"]+\"></a>\n", "", raw)
    body = body.replace("](kb/", "](")
    body = re.sub(r"\]\(#(0[1-9]-[a-z-]+)\)", r"](\1/index.md)", body)
    fm = (
        "---\n"
        'title: "Quant Field Notes · 量化实战知识库"\n'
        'description: "面向人类与 AI Agent 的高密度结构化量化交易知识库（187 张原子卡 · 交互式知识图谱 · 反向链接 · 悬停预览）"\n'
        "---\n\n"
    )
    (out_dir / "index.md").write_text(fm + body, encoding="utf-8")


def build_domain_indexes(out_dir: Path) -> None:
    for dom, (zh, en) in DOMAIN_TITLES.items():
        dom_dir = out_dir / dom
        if not dom_dir.exists():
            continue
        cards = sorted(p for p in dom_dir.rglob("*.md") if p.name != "index.md")
        lines = [
            "---",
            f'title: "{zh}"',
            f'description: "{en} ({len(cards)} 张卡片)"',
            "---",
            "",
            f"# {zh}",
            "",
            f"> **{en}** · 本域共收录 **{len(cards)}** 张原子知识卡。",
            "",
            "| 卡片 | 一句话核心判断 |",
            "| :--- | :--- |",
        ]
        for c in cards:
            txt = c.read_text(encoding="utf-8")
            m_t = re.search(r'^title:\s*"?(.+?)"?$', txt, re.M)
            m_s = re.search(r'^summary:\s*"?(.+?)"?$', txt, re.M)
            title = m_t.group(1).strip() if m_t else c.stem
            summary = (m_s.group(1).strip() if m_s else "").replace("|", "\\|")
            rel = c.relative_to(dom_dir).as_posix()
            lines.append(f"| [{title}]({rel}) | {summary} |")
        (dom_dir / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_links(out_dir: Path) -> list[str]:
    broken: list[str] = []
    for p in sorted(out_dir.rglob("*.md")):
        txt = p.read_text(encoding="utf-8")
        in_code = False
        for line in txt.splitlines():
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            line_no_code = re.sub(r"`[^`]*`", "", line)
            for raw_t in EXISTING_LINK_RE.findall(line_no_code):
                if raw_t.startswith(("http://", "https://")):
                    continue
                clean = raw_t.split("#", 1)[0]
                if not (p.parent / clean).resolve().exists():
                    broken.append(f"{p.relative_to(out_dir)} -> {raw_t}")
    return broken


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Path to upstream quant-field-notes repo")
    parser.add_argument("--out", required=True, help="Path to Quartz content/ output directory")
    args = parser.parse_args()

    src_root = Path(args.source).resolve()
    kb_src = src_root / "kb"
    out_dir = Path(args.out).resolve()

    if not kb_src.exists():
        raise SystemExit(f"Upstream kb/ not found at {kb_src}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy all kb/**/*.md directly into out_dir/
    copied = 0
    for src_file in sorted(kb_src.rglob("*.md")):
        rel = src_file.relative_to(kb_src)
        dst = out_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        copied += 1

    # 2. Apply Wikipedia-style first-occurrence concept auto-linking
    patterns = _compile_concept_patterns(out_dir)
    total_links = 0
    linked_cards = 0
    for md_file in sorted(out_dir.rglob("*.md")):
        if md_file.name == "glossary.md":
            continue
        n = autolink_card(md_file, patterns)
        if n > 0:
            total_links += n
            linked_cards += 1

    # 3. Generate root homepage and 9 domain index pages
    build_homepage(src_root, out_dir)
    build_domain_indexes(out_dir)

    # 4. Verify zero broken relative links
    broken = verify_links(out_dir)
    if broken:
        for b in broken[:20]:
            print(f"BROKEN LINK: {b}")
        raise SystemExit(f"Failed link verification ({len(broken)} broken links)")

    print(
        f"Prepared {copied} cards + 10 index pages in {out_dir} | "
        f"Auto-linked {total_links} first-occurrence concepts across {linked_cards} cards | 0 broken links."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
