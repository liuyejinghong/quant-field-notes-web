#!/usr/bin/env python3
"""Prepare upstream quant-field-notes Markdown for Quartz 4 with first-occurrence concept auto-linking."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

DOMAIN_META: dict[str, tuple[str, str, str]] = {
    "01-foundations": (
        "数理基础与术语",
        "概率统计、时间序列、期权定价、协整/卡尔曼/GARCH 与金融机器学习防泄露底座。",
        "Foundations & Glossary",
    ),
    "02-strategies": (
        "策略家族百科",
        "股票、加密、期货、商品、外汇、期权波动率与多资产 60+ 经典及实战策略拆解。",
        "Strategy Library",
    ),
    "03-backtesting-validation": (
        "回测验证与反过拟合",
        "从 12 大回测陷阱、撮合引擎失真到六层反过拟合审计与实盘亏损病因体检。",
        "Backtesting & Validation",
    ),
    "04-execution-microstructure": (
        "执行微结构与盘口",
        "盘口队列、Maker-First 降费、做市模型、零费率高频做市、市场冲击与链上 MEV/LVR。",
        "Execution, Microstructure & On-Chain",
    ),
    "05-risk-portfolio": (
        "风控与仓位组合",
        "凯利公式、波动率拖累、分层回撤熔断、止损几何、HRP 与多策略风险平价配置。",
        "Risk & Portfolio Construction",
    ),
    "06-research-systems": (
        "量化系统与架构",
        "研究栈与执行栈分层、主流开源回测/实盘框架对比、数据源卫生与低延迟工程基础。",
        "Research Systems & Architecture",
    ),
    "07-postmortems-cases": (
        "真实暴雷与实证复盘",
        "涵盖 Knight Capital、LTCM、Volmageddon、加密 3·12、FTX 与公开实盘尸检案例。",
        "Postmortems & Case Studies",
    ),
    "08-agent-workflows": (
        "AI 辅助研究工作流",
        "7 步量化研究流水线、独立挑刺审查清单、实盘安全护栏与变更控制规范。",
        "Agent Workflows & Guardrails",
    ),
    "09-indicators-factors": (
        "技术指标与因子库",
        "拆解量价因子、Ehlers 数字滤波、订单流足迹图，同时排雷重绘与过拟合网红指标。",
        "Indicators & Alpha Factors",
    ),
}

STRATEGY_SUBDOMAIN_TITLES: dict[str, tuple[str, str]] = {
    "commodities": ("大宗商品", "期限结构、展期收益、裂解/压榨价差与商品动量偏度策略。"),
    "crypto": ("加密货币", "永续资金费率、期现与跨所套利、趋势跟踪、新币动量与网格边界。"),
    "currencies": ("外汇市场", "外汇套息与美元套息、货币动量、购买力平价价值与伦敦开盘突破。"),
    "equities": ("股票因子与套利", "横截面/残差动量、价值/质量/低波/BAB、财报漂移、配对与 PCA 统计套利。"),
    "fixed-income": ("固定收益与利率", "国债曲线 NS/NSS 与 PCA 蝶式、IRS 多曲线与负互换利差、TIPS 通胀、公司债因子与 CDS 负基差、Agency MBS 负凸性与 Dollar Roll。"),
    "market-microstructure": ("盘口与订单流", "限价订单簿失衡（OBI）与高频微观结构信号。"),
    "multi-asset": ("多资产与趋势配置", "时间序列动量、海龟突破、EWMAC、波动率目标、风险平价与日内突破体系。"),
    "options-volatility": ("期权与波动率", "波动率风险溢价（VRP）、VIX 期货基差、离散度、Gamma Scalping 与跨式组合。"),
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
    ("Markout", "04-execution-microstructure/markout-and-adverse-selection-audit.md"),
    ("PropAMM", "04-execution-microstructure/metric-xyz-propamm-markout-lp-economics.md"),
    ("Metric.xyz", "04-execution-microstructure/metric-xyz-propamm-markout-lp-economics.md"),
    ("Lead-Lag", "02-strategies/market-microstructure/cross-venue-lead-lag-arbitrage.md"),
    ("MLOFI", "09-indicators-factors/multilevel-ofi-hawkes-and-queue-reactive.md"),
    ("Hawkes", "09-indicators-factors/multilevel-ofi-hawkes-and-queue-reactive.md"),
    ("Queue-Reactive", "09-indicators-factors/multilevel-ofi-hawkes-and-queue-reactive.md"),
    ("DeepLOB", "06-research-systems/deep-lob-and-transformer-microstructure.md"),
    ("TLOB", "06-research-systems/deep-lob-and-transformer-microstructure.md"),
    ("Riskfolio-Lib", "06-research-systems/open-source-quant-projects-landscape.md"),
    ("QuantLib", "01-foundations/stochastic-volatility-heston-sabr-and-quantlib.md"),
    ("Little Heston Trap", "01-foundations/stochastic-volatility-heston-sabr-and-quantlib.md"),
    ("Shifted SABR", "01-foundations/stochastic-volatility-heston-sabr-and-quantlib.md"),
    ("Heston", "01-foundations/stochastic-volatility-heston-sabr-and-quantlib.md"),
    ("SABR", "01-foundations/stochastic-volatility-heston-sabr-and-quantlib.md"),
    ("Marchenko-Pastur", "05-risk-portfolio/rmt-marchenko-pastur-rie-covariance-cleaning.md"),
    ("RIE", "05-risk-portfolio/rmt-marchenko-pastur-rie-covariance-cleaning.md"),
    ("Propagator Model", "04-execution-microstructure/metaorder-propagator-latent-liquidity-impact-decay.md"),
    ("LLOB", "04-execution-microstructure/metaorder-propagator-latent-liquidity-impact-decay.md"),
    ("Closing Cross", "04-execution-microstructure/closing-auction-nasdaq-cross-imbalance.md"),
    ("NOII", "04-execution-microstructure/closing-auction-nasdaq-cross-imbalance.md"),
    ("Pod Shop", "06-research-systems/multi-manager-pod-shop-vs-single-book-architecture.md"),
    ("Center Book", "06-research-systems/multi-manager-pod-shop-vs-single-book-architecture.md"),
    ("Internal Crossing", "06-research-systems/multi-manager-pod-shop-vs-single-book-architecture.md"),
    ("Basket Option", "07-postmortems-cases/case-basket-options-tax-leverage-2014.md"),
    ("ArcticDB", "06-research-systems/timeseries-storage-parquet-duckdb-clickhouse.md"),
    ("gs-quant", "06-research-systems/open-source-quant-projects-landscape.md"),
    ("VectorBT", "03-backtesting-validation/vectorbt-simulation-assumptions.md"),
    ("LVR", "04-execution-microstructure/uniswap-v3-lvr-and-jit.md"),
    ("无常损失", "04-execution-microstructure/uniswap-v3-lvr-and-jit.md"),
    ("UFR", "04-execution-microstructure/retail-zero-fee-market-making.md"),
    ("Deflated Sharpe", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("DSR", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("CSCV", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("PBO", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("Hansen SPA", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("Hansen-Hodrick", "01-foundations/overlapping-horizon-ic-hac-and-hansen-hodrick.md"),
    ("Fama-MacBeth", "01-foundations/cross-sectional-factor-testing-quantile-sort-and-fama-macbeth.md"),
    ("Driscoll-Kraay", "01-foundations/panel-standard-errors-clustering-and-driscoll-kraay.md"),
    ("Shanken 修正", "01-foundations/cross-sectional-factor-testing-quantile-sort-and-fama-macbeth.md"),
    ("因子动量", "02-strategies/equities/factor-momentum-and-timing-rulers.md"),
    ("分析师预期修正", "02-strategies/equities/analyst-estimate-revisions.md"),
    ("Pástor–Stambaugh", "02-strategies/equities/liquidity-risk-pastor-stambaugh.md"),
    ("净股票发行", "02-strategies/equities/net-share-issuance-and-preregistered-holdout.md"),
    ("股东回报率", "02-strategies/equities/dividend-payout-and-shareholder-yield.md"),
    ("总派息率", "02-strategies/equities/dividend-payout-and-shareholder-yield.md"),
    ("Rule 10b-18", "02-strategies/equities/dividend-payout-and-shareholder-yield.md"),
    ("PreTOM", "02-strategies/equities/intramonth-momentum-cycle.md"),
    ("Separate Sleeves", "02-strategies/multi-asset/value-and-momentum-everywhere.md"),
    ("Hierarchical Ridge", "06-research-systems/hierarchical-ml-global-macro.md"),
    ("trend signature plot", "02-strategies/multi-asset/trend-signal-equivalence-and-signature-plots.md"),
    ("Deep Momentum Network", "02-strategies/multi-asset/deep-momentum-changepoint-and-network-momentum.md"),
    ("Network Momentum", "02-strategies/multi-asset/deep-momentum-changepoint-and-network-momentum.md"),
    ("正伽马", "01-foundations/gamma-positive-negative-primer.md"),
    ("负伽马", "01-foundations/gamma-positive-negative-primer.md"),
    ("SqueezeMetrics", "04-execution-microstructure/dealer-inventory-identification-gex-vanna-charm.md"),
    ("Drift V1", "07-postmortems-cases/case-drift-v1-abandoned-refund-vault-2026.md"),
    ("Purged K-Fold", "03-backtesting-validation/walk-forward-and-cpcv.md"),
    ("CPCV", "03-backtesting-validation/walk-forward-and-cpcv.md"),
    ("Trade Autopsy", "03-backtesting-validation/trade-loss-forensics.md"),
    ("Triple Barrier", "01-foundations/triple-barrier-and-meta-labeling.md"),
    ("元标签", "01-foundations/triple-barrier-and-meta-labeling.md"),
    ("Fractional Differentiation", "01-foundations/fractional-differentiation.md"),
    ("分数阶差分", "01-foundations/fractional-differentiation.md"),
    ("Ornstein-Uhlenbeck", "01-foundations/ornstein-uhlenbeck-half-life.md"),
    ("Hurst", "01-foundations/hurst-exponent-and-variance-ratio.md"),
    ("Kalman", "01-foundations/kalman-filter-state-space.md"),
    ("卡尔曼滤波", "01-foundations/kalman-filter-state-space.md"),
    ("GARCH", "01-foundations/garch-and-har-rv-volatility.md"),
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
    ("Lee-Ready", "09-indicators-factors/trade-direction-classification-lee-ready-tick-bvc.md"),
    ("Bulk Volume Classification", "09-indicators-factors/trade-direction-classification-lee-ready-tick-bvc.md"),
    ("topLongShortAccountRatio", "09-indicators-factors/crypto-positioning-and-taker-flow-factors.md"),
    ("topLongShortPositionRatio", "09-indicators-factors/crypto-positioning-and-taker-flow-factors.md"),
    ("Heikin-Ashi", "09-indicators-factors/heikin-ashi-and-renko-bars.md"),
    ("SuperTrend", "09-indicators-factors/adaptive-moving-averages.md"),
    ("KAMA", "09-indicators-factors/adaptive-moving-averages.md"),
    ("Chandelier Exit", "09-indicators-factors/parabolic-sar-and-chandelier-exit.md"),
    ("Donchian", "09-indicators-factors/ichimoku-and-donchian-channels.md"),
    ("Connors RSI", "09-indicators-factors/rsi-connors-and-ibs.md"),
    ("Order Block", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("FVG", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("PD Array", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("Killzone", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("Silver Bullet", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("Judas Swing", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
    ("公允价值缺口", "09-indicators-factors/smart-money-concepts-fvg-ob.md"),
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
    ("Merger Arbitrage", "02-strategies/equities/corporate-events-ma-rebalance-spinoff.md"),
    ("Spin-Off", "02-strategies/equities/corporate-events-ma-rebalance-spinoff.md"),
    ("Form 4", "02-strategies/equities/regulatory-filings-insider-and-buybacks.md"),
    ("edgartools", "02-strategies/equities/regulatory-filings-insider-and-buybacks.md"),
    ("Pre-FOMC", "02-strategies/multi-asset/macro-calendar-fomc-cpi-opex.md"),
    ("IV Crush", "02-strategies/multi-asset/macro-calendar-fomc-cpi-opex.md"),
    ("OpEx", "02-strategies/multi-asset/macro-calendar-fomc-cpi-opex.md"),
    ("Cliff Unlock", "02-strategies/crypto/crypto-token-unlocks-delistings-governance.md"),
    ("Fee Switch", "02-strategies/crypto/crypto-token-unlocks-delistings-governance.md"),
    ("Event Study", "03-backtesting-validation/event-study-methodology-and-pitfalls.md"),
    ("BHAR", "03-backtesting-validation/event-study-methodology-and-pitfalls.md"),
    ("Passivbot", "06-research-systems/passivbot-architecture.md"),
    ("Grid Trading", "02-strategies/crypto/crypto-grid-trading.md"),
    ("Anti-Martingale", "05-risk-portfolio/martingale-dca-anti-martingale-sizing.md"),
    ("Gambler's Ruin", "05-risk-portfolio/martingale-dca-anti-martingale-sizing.md"),
    ("Shannon's Demon", "05-risk-portfolio/volatility-drag-and-leverage-decay.md"),
    ("Rebalancing Premium", "05-risk-portfolio/volatility-drag-and-leverage-decay.md"),
    ("NegRisk", "04-execution-microstructure/polymarket-arbitrage-negrisk-and-oracle-risk.md"),
    ("Kalshi", "04-execution-microstructure/polymarket-arbitrage-negrisk-and-oracle-risk.md"),
    ("py-clob-client", "04-execution-microstructure/polymarket-arbitrage-negrisk-and-oracle-risk.md"),
    ("poly-market-maker", "02-strategies/market-microstructure/prediction-market-clob-market-making.md"),
    ("Crisis Alpha", "02-strategies/multi-asset/managed-futures-cta-architecture.md"),
    ("Managed Futures", "02-strategies/multi-asset/managed-futures-cta-architecture.md"),
    ("SG Trend Indicator", "02-strategies/multi-asset/cta-industry-landscape-benchmarks-cot-and-database-biases.md"),
    ("BTOP50", "02-strategies/multi-asset/cta-industry-landscape-benchmarks-cot-and-database-biases.md"),
    ("Notional Funding", "02-strategies/multi-asset/cta-notional-funding-collateral-yield-and-replication-etfs.md"),
    ("Collateral Yield", "02-strategies/multi-asset/cta-notional-funding-collateral-yield-and-replication-etfs.md"),
    ("Scaling Out", "05-risk-portfolio/optimal-stopping-scaling-out-and-single-slot-arbitration.md"),
    ("Limit Chasing", "04-execution-microstructure/limit-chasing-and-maker-to-taker-optimal-switching.md"),
    ("Execution Jitter", "04-execution-microstructure/bar-boundary-toxicity-funding-settlement-and-execution-jitter.md"),
    ("Cluster Risk Parity", "05-risk-portfolio/cluster-risk-parity-letf-reversion-and-shared-margin-concurrency.md"),
    ("Information Share", "04-execution-microstructure/cross-venue-signal-execution-decoupling-and-price-discovery.md"),
    ("Component Share", "04-execution-microstructure/cross-venue-signal-execution-decoupling-and-price-discovery.md"),
    ("Leave-One-Episode-Out", "03-backtesting-validation/outlier-dominated-returns-and-right-tail-verification.md"),
    ("Break-Even Capacity", "06-research-systems/strategy-capacity-ceiling-and-sqrt-impact-decay.md"),
    ("LDI", "07-postmortems-cases/case-ldi-gilt-crisis-2022.md"),
    ("Carry-to-Peg", "02-strategies/currencies/fx-pegs-carry-to-peg-and-snb-2015-break.md"),
    ("when-issued", "02-strategies/fixed-income/us-treasury-auctions-concession-tails-and-buybacks.md"),
    ("When-Issued", "02-strategies/fixed-income/us-treasury-auctions-concession-tails-and-buybacks.md"),
    ("Treasury Buyback", "02-strategies/fixed-income/us-treasury-auctions-concession-tails-and-buybacks.md"),
    ("NAV 平滑", "03-backtesting-validation/nav-smoothing-unsmoothing-and-sharpe-inflation.md"),
    ("去平滑", "03-backtesting-validation/nav-smoothing-unsmoothing-and-sharpe-inflation.md"),
    ("CoCo-Alpha", "09-indicators-factors/llm-agent-alpha-mining-coco-alpha-and-quantalpha.md"),
    ("QuantaAlpha", "09-indicators-factors/llm-agent-alpha-mining-coco-alpha-and-quantalpha.md"),
    ("TradingAgents", "06-research-systems/multi-agent-llm-trading-frameworks-tradingagents-finrobot.md"),
    ("FinRobot", "06-research-systems/multi-agent-llm-trading-frameworks-tradingagents-finrobot.md"),
    ("QBX", "03-backtesting-validation/llm-alpha-mining-process-audit-and-single-holdout.md"),
    ("Hard to Fool", "03-backtesting-validation/llm-alpha-mining-process-audit-and-single-holdout.md"),
    ("Quantocracy", "06-research-systems/public-quant-communities-and-trend-map.md"),
    ("Quantpedia", "06-research-systems/public-quant-communities-and-trend-map.md"),
    ("RobotWealth", "06-research-systems/public-quant-communities-and-trend-map.md"),
    ("PEG-Bench", "03-backtesting-validation/peg-bench-forecast-to-action-ranking-audit.md"),
    ("Unanimously Bullish", "03-backtesting-validation/llm-ensemble-correlated-bias-and-scoring-mismatch.md"),
    ("micro-shares", "06-research-systems/prediction-market-live-reconciliation-overfills-and-settlement.md"),
    ("OHLC-Safe", "06-research-systems/kline-rendering-stack-downsampling-and-visual-anti-lookahead.md"),
    ("Lightweight Charts", "06-research-systems/kline-rendering-stack-downsampling-and-visual-anti-lookahead.md"),
    ("Pine Script v6", "06-research-systems/pine-script-v6-computation-and-drawing-specification.md"),
    ("RollingWelfordStd", "09-indicators-factors/streaming-indicators-numerical-stability-and-structure-primitives.md"),
    ("Three Line Break", "09-indicators-factors/point-and-figure-kagi-tlb-and-range-bars.md"),
    ("Point & Figure", "09-indicators-factors/point-and-figure-kagi-tlb-and-range-bars.md"),
    ("PIP-VD", "09-indicators-factors/classical-chart-patterns-algorithms-lookahead-and-empirical-evidence.md"),
    ("DimaQuant", "03-backtesting-validation/crypto-backtest-shortcut-ablations-and-smell-tests.md"),
    ("Upbit KRW", "02-strategies/crypto/upbit-krw-listing-pump-fade-short.md"),
    ("PendulumFlow", "06-research-systems/polymarket-orderbook-archive-data-layer-and-nine-traps.md"),
    ("TokenJar", "04-execution-microstructure/uniswap-tokenjar-firepit-and-decaying-threshold-auction.md"),
    ("DecayingThresholdSetter", "04-execution-microstructure/uniswap-tokenjar-firepit-and-decaying-threshold-auction.md"),
    ("vnpy_ctastrategy", "06-research-systems/china-futures-cta-engineering-vnpy.md"),
    ("QuantConnect LEAN", "06-research-systems/lean-engine-architecture.md"),
    ("Commons Clause", "03-backtesting-validation/vectorbt-simulation-assumptions.md"),
    ("AlphaGen", "09-indicators-factors/formulaic-alpha-mining-gp-rl-pitfalls.md"),
    ("gplearn", "09-indicators-factors/formulaic-alpha-mining-gp-rl-pitfalls.md"),
    ("Concretum Bands", "02-strategies/equities/concretum-noise-area-intraday-momentum.md"),
    ("Noise Area", "02-strategies/equities/concretum-noise-area-intraday-momentum.md"),
    ("Overnight Drift", "02-strategies/equities/overnight-vs-intraday.md"),
    ("Liquidity Rewards", "02-strategies/market-microstructure/prediction-market-clob-market-making.md"),
    ("Favorite-Longshot", "02-strategies/market-microstructure/prediction-market-category-strategies-and-pricing.md"),
    ("Open Source Asset Pricing", "06-research-systems/data-sources-and-brokers.md"),
    ("Information Diffusion", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("Shared Analyst Coverage", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("Pseudo-Conglomerate", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("Lazy Prices", "02-strategies/equities/lazy-prices-and-limited-attention-signals.md"),
    ("Volatility Smirk", "02-strategies/options-volatility/option-to-stock-information-diffusion.md"),
    ("IV Spread", "02-strategies/options-volatility/option-to-stock-information-diffusion.md"),
    ("O/S Ratio", "02-strategies/options-volatility/option-to-stock-information-diffusion.md"),
    ("LULD", "04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md"),
    ("Portfolio Margin", "04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md"),
    ("Wash Sale", "04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md"),
    ("Pin Risk", "04-execution-microstructure/options-exercise-assignment-pin-risk-and-settlement.md"),
    ("Box Spread", "04-execution-microstructure/options-exercise-assignment-pin-risk-and-settlement.md"),
    ("Covered Call", "02-strategies/options-volatility/covered-call-csp-wheel-and-collar-mechanics.md"),
    ("Cash-Secured Put", "02-strategies/options-volatility/covered-call-csp-wheel-and-collar-mechanics.md"),
    ("0DTE", "02-strategies/options-volatility/spx-0dte-microstructure-and-dealer-hedging-flows.md"),
    ("VIX1D", "02-strategies/options-volatility/spx-0dte-microstructure-and-dealer-hedging-flows.md"),
    ("SPXW", "02-strategies/options-volatility/spx-0dte-microstructure-and-dealer-hedging-flows.md"),
    ("Repo Specialness", "02-strategies/fixed-income/treasury-yield-curve-pca-butterflies-and-repo-specialness.md"),
    ("Negative Swap Spread", "02-strategies/fixed-income/irs-multicurve-ois-negative-swap-spreads-and-tips-inflation.md"),
    ("Swaption", "02-strategies/fixed-income/irs-multicurve-ois-negative-swap-spreads-and-tips-inflation.md"),
    ("Bachelier", "02-strategies/fixed-income/irs-multicurve-ois-negative-swap-spreads-and-tips-inflation.md"),
    ("Fallen Angels", "02-strategies/fixed-income/corporate-bond-factors-cds-negative-basis-and-otc-execution.md"),
    ("Agency MBS", "02-strategies/fixed-income/agency-mbs-negative-convexity-prepayment-oas-and-tba-rolls.md"),
    ("Dollar Roll", "02-strategies/fixed-income/agency-mbs-negative-convexity-prepayment-oas-and-tba-rolls.md"),
    ("UMBS", "02-strategies/fixed-income/agency-mbs-negative-convexity-prepayment-oas-and-tba-rolls.md"),
    ("EIP-2612", "04-execution-microstructure/onchain-wallet-stablecoin-oracle-and-bridge-risks.md"),
    ("Escape Hatch", "04-execution-microstructure/onchain-wallet-stablecoin-oracle-and-bridge-risks.md"),
    ("Effective Spread", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("Realized Spread", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("Rule 605", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("PFOF", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("Wholesaler", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("Rule 606", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("Rule 612", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("BJZZ", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("miniQMT", "06-research-systems/qmt-xtquant-broker-terminal-quant-platform.md"),
    ("xtquant", "06-research-systems/qmt-xtquant-broker-terminal-quant-platform.md"),
    ("vnpy_xt", "06-research-systems/qmt-xtquant-broker-terminal-quant-platform.md"),
    ("RobustZScoreNorm", "09-indicators-factors/factor-preprocessing-neutralization-and-composite-pipeline.md"),
    ("ICIR", "09-indicators-factors/factor-preprocessing-neutralization-and-composite-pipeline.md"),
    ("CH-3", "07-postmortems-cases/case-anomaly-replication-in-china-a-shares.md"),
    ("CH-4", "07-postmortems-cases/case-anomaly-replication-in-china-a-shares.md"),
    ("q-factor", "07-postmortems-cases/case-anomaly-replication-in-china-a-shares.md"),
    ("Token Loan", "04-execution-microstructure/mm-token-loan-call-option-and-operator-terms.md"),
    ("Vol/PoR", "04-execution-microstructure/exchange-por-forensics-and-counterparty-clawback.md"),
    ("OI/PoR", "04-execution-microstructure/exchange-por-forensics-and-counterparty-clawback.md"),
    ("mNAV", "02-strategies/equities/digital-asset-treasury-mnav-and-dilution.md"),
    ("BTC Yield", "02-strategies/equities/digital-asset-treasury-mnav-and-dilution.md"),
    ("Orderbook EWMA", "02-strategies/crypto/crypto-rwa-stock-perp-weekend-oracle-and-arb.md"),
    ("uniMMR", "05-risk-portfolio/futures-and-margin-sizing.md"),
    ("FoSR", "03-backtesting-validation/functional-data-analysis-backtest-paths.md"),
    ("SoFR", "03-backtesting-validation/functional-data-analysis-backtest-paths.md"),
    ("scikit-fda", "03-backtesting-validation/functional-data-analysis-backtest-paths.md"),
    ("CAViaR", "01-foundations/quantile-regression-caviar-and-tail-modeling.md"),
    ("Quantile Regression", "01-foundations/quantile-regression-caviar-and-tail-modeling.md"),
    ("BVAR", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("FAVAR", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("Broker Emulator", "03-backtesting-validation/tradingview-pinescript-backtest-and-repaint-pitfalls.md"),
    ("Bar Magnifier", "03-backtesting-validation/tradingview-pinescript-backtest-and-repaint-pitfalls.md"),
    ("PineTS", "03-backtesting-validation/tradingview-pinescript-backtest-and-repaint-pitfalls.md"),
    ("PyneCore", "03-backtesting-validation/tradingview-pinescript-backtest-and-repaint-pitfalls.md"),
    ("PyneComp", "03-backtesting-validation/tradingview-pinescript-backtest-and-repaint-pitfalls.md"),
    ("Authorized Participant", "02-strategies/market-microstructure/etf-arbitrage-ap-creation-redemption.md"),
    ("Custom Baskets", "02-strategies/market-microstructure/etf-arbitrage-ap-creation-redemption.md"),
    ("Transfer Coefficient", "05-risk-portfolio/fundamental-law-of-active-management-and-breadth.md"),
    ("Effective Breadth", "05-risk-portfolio/fundamental-law-of-active-management-and-breadth.md"),
    ("Flip Test", "03-backtesting-validation/monte-carlo-and-permutation-tests.md"),
    ("Random Entry Test", "03-backtesting-validation/monte-carlo-and-permutation-tests.md"),
    ("Glosten-Milgrom", "04-execution-microstructure/market-impact-kyle-amihud-sqrt.md"),
    ("Order Anticipators", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("Order Anticipator", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("Quote-Matching", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("Utilitarian Traders", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("Futile Traders", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("qtmath", "06-research-systems/open-source-quant-projects-landscape.md"),
    ("Gann Swing Chart", "09-indicators-factors/gann-swing-chart-and-pivot-breakout.md"),
    ("Gann Swing", "09-indicators-factors/gann-swing-chart-and-pivot-breakout.md"),
    ("HiLo Activator", "09-indicators-factors/gann-swing-chart-and-pivot-breakout.md"),
    ("Frequent Batch Auctions", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("Crumbling Quote", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("Speed Bump", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("D-Limit", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("SPSCQueue", "06-research-systems/low-latency-cpp-rust-quant-basics.md"),
    ("cvxportfolio", "05-risk-portfolio/multi-period-portfolio-optimization-and-transaction-costs.md"),
    ("Aim Portfolio", "05-risk-portfolio/multi-period-portfolio-optimization-and-transaction-costs.md"),
    ("Trade Netting", "05-risk-portfolio/multi-period-portfolio-optimization-and-transaction-costs.md"),
    ("Equity Market Neutral", "02-strategies/equities/market-neutral-factor-neutralization-and-idiosyncratic-sizing.md"),
    ("Random-Maturity Arbitrage", "02-strategies/crypto/perpetual-futures-no-arbitrage-pricing-and-rma.md"),
    ("Gotobi", "02-strategies/currencies/fx-benchmark-fixings-gotobi-and-wmr.md"),
    ("WMR Fix", "02-strategies/currencies/fx-benchmark-fixings-gotobi-and-wmr.md"),
    ("PTFS", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("Lookback Straddle", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("Signature Plot", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("Global Carry Factor", "02-strategies/multi-asset/cross-asset-carry-and-global-carry-factor.md"),
    ("GCAR", "02-strategies/multi-asset/cross-asset-carry-and-global-carry-factor.md"),
    ("Macro Momentum", "02-strategies/multi-asset/systematic-global-macro-and-macro-momentum.md"),
    ("All Weather", "02-strategies/multi-asset/risk-parity.md"),
    ("Vanna-Volga", "02-strategies/options-volatility/dynamic-hedging-shadow-greeks-and-rv-estimators.md"),
    ("Sticky-Strike", "02-strategies/options-volatility/dynamic-hedging-shadow-greeks-and-rv-estimators.md"),
    ("Sticky-Delta", "02-strategies/options-volatility/dynamic-hedging-shadow-greeks-and-rv-estimators.md"),
    ("Forward Volatility", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("Variance Time", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("VVIX", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("Vega Flip", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("Cheapest-to-Deliver", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("Implied Repo Rate", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("Special Repo", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("Tsiveriotis-Fernandes", "02-strategies/multi-asset/convertible-bond-arbitrage-and-slow-moving-capital.md"),
    ("Slow-Moving Capital", "02-strategies/multi-asset/convertible-bond-arbitrage-and-slow-moving-capital.md"),
    ("Cross-Currency Basis", "02-strategies/currencies/fx-carry.md"),
    ("IPCA", "02-strategies/equities/ml-empirical-asset-pricing-and-cross-sectional-models.md"),
    ("Stochastic Discount Factor", "02-strategies/equities/ml-empirical-asset-pricing-and-cross-sectional-models.md"),
    ("Double Machine Learning", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("Neyman Orthogonality", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("Invariant Causal Prediction", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("Backdoor Criterion", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("CDLENGULFING", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("CDLHAMMER", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("CDLMORNINGSTAR", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("Bar-Clock Aliasing", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("Modified Dietz", "05-risk-portfolio/cash-flow-and-nav-accounting-twr-mwr.md"),
    ("OpenFIGI", "06-research-systems/security-master-and-historical-identifiers.md"),
    ("PERMNO", "06-research-systems/security-master-and-historical-identifiers.md"),
    ("Key Rate Duration", "05-risk-portfolio/fixed-income-risk-units-dv01-krd-convexity.md"),
    ("Fencing Token", "06-research-systems/host-failover-dr-and-single-writer-guard.md"),
    ("Form 1099-B", "04-execution-microstructure/tax-lots-cost-basis-and-broker-reconciliation.md"),
    ("W-8BEN", "04-execution-microstructure/tax-lots-cost-basis-and-broker-reconciliation.md"),
    ("MinTRL", "06-research-systems/strategy-incubation-sequential-decay-and-override-accounting.md"),
    ("SPRT", "06-research-systems/strategy-incubation-sequential-decay-and-override-accounting.md"),
    ("Algorithm Aversion", "06-research-systems/strategy-incubation-sequential-decay-and-override-accounting.md"),
    ("Dead-Man's Switch", "06-research-systems/trading-observability-alerting-and-dead-mans-switch.md"),
    ("Cancel-on-Disconnect", "06-research-systems/trading-observability-alerting-and-dead-mans-switch.md"),
    ("Alertmanager", "06-research-systems/trading-observability-alerting-and-dead-mans-switch.md"),
    ("VictoriaMetrics", "06-research-systems/trading-observability-alerting-and-dead-mans-switch.md"),
    ("Signer Isolation", "06-research-systems/trading-infrastructure-opsec-secrets-and-supply-chain.md"),
    ("systemd-creds", "06-research-systems/trading-infrastructure-opsec-secrets-and-supply-chain.md"),
    ("exchange_calendars", "06-research-systems/market-data-ingestion-lob-sync-and-trading-calendars.md"),
    ("CFFEX", "02-strategies/multi-asset/cffex-index-futures-discount-dividend-and-roll-enhancement.md"),
    ("QDII-LOF", "02-strategies/market-microstructure/china-etf-pcf-cash-substitution-and-lof-qdii-arbitrage.md"),
    ("CBBC", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("Mandatory Call Event", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("Closing Auction Session", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("py-futu-api", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("Reg SHO", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("Regulation SHO", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("Short Rebate", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("Payment in Lieu", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("OCC TIMS", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("OCC STANS", "05-risk-portfolio/occ-stans-discount-curve-and-option-margin.md"),
    ("盒式利率", "05-risk-portfolio/occ-stans-discount-curve-and-option-margin.md"),
    ("Form SHO", "02-strategies/equities/short-interest.md"),
    ("HIP-4", "04-execution-microstructure/prediction-markets.md"),
    ("SPAN 2", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("Rule 15c3-3", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("Equity TRS", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("Archegos", "07-postmortems-cases/case-archegos-2021-trs-hidden-leverage-and-pb-fire-sale.md"),
    ("Days-to-Liquidate", "07-postmortems-cases/case-archegos-2021-trs-hidden-leverage-and-pb-fire-sale.md"),
    ("LME Clear", "07-postmortems-cases/case-commodity-delivery-extremes-wti-negative-2020-and-lme-nickel-2022.md"),
    ("Rule 15c3-5", "06-research-systems/pre-trade-risk-gateway-15c3-5-and-kill-switches.md"),
    ("Kill Switch", "06-research-systems/pre-trade-risk-gateway-15c3-5-and-kill-switches.md"),
    ("Price Collar", "06-research-systems/pre-trade-risk-gateway-15c3-5-and-kill-switches.md"),
    ("Internal Netting", "06-research-systems/multi-strategy-virtual-subaccounts-attribution-and-internal-netting.md"),
    ("Rule 17a-7", "06-research-systems/multi-strategy-virtual-subaccounts-attribution-and-internal-netting.md"),
    ("Self-Trade Prevention", "04-execution-microstructure/self-trade-prevention-stp-smp-and-wash-trade-compliance.md"),
    ("Self-Match Prevention", "04-execution-microstructure/self-trade-prevention-stp-smp-and-wash-trade-compliance.md"),
    ("CME Rule 534", "04-execution-microstructure/self-trade-prevention-stp-smp-and-wash-trade-compliance.md"),
    ("Token Bucket", "06-research-systems/exchange-rate-limit-governance-token-buckets-and-priority-queuing.md"),
    ("Spawn Gate", "04-execution-microstructure/ems-parent-child-fsm-iceberg-and-crash-resumption.md"),
    ("Iceberg Order", "04-execution-microstructure/ems-parent-child-fsm-iceberg-and-crash-resumption.md"),
    ("Smart Order Router", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("Latency Equalization", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("Ghost Liquidity", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("Rule 611", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("Intermarket Sweep Order", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("Display-Price Sliding", "06-research-systems/multi-venue-adapter-semantic-leaks-and-capability-matrix.md"),
    ("Capability Matrix", "06-research-systems/multi-venue-adapter-semantic-leaks-and-capability-matrix.md"),
    ("TigerBeetle", "06-research-systems/event-sourced-double-entry-trading-ledger.md"),
    ("Event Sourcing", "06-research-systems/event-sourced-double-entry-trading-ledger.md"),
    ("Position Flip", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("Zero-Crossing", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("IAS 21", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("ASC 830", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("IEEE 754", "06-research-systems/fixed-point-arithmetic-and-deterministic-rounding.md"),
    ("RoundingVariance", "06-research-systems/fixed-point-arithmetic-and-deterministic-rounding.md"),
    ("rust_decimal", "06-research-systems/fixed-point-arithmetic-and-deterministic-rounding.md"),
    ("Chronicle Queue", "06-research-systems/deterministic-event-replay-and-shadow-mirroring.md"),
    ("Intent Diff", "06-research-systems/deterministic-event-replay-and-shadow-mirroring.md"),
    ("Mock Venue", "06-research-systems/mock-venue-chaos-testing-and-invariant-assertions.md"),
    ("VOPR", "06-research-systems/mock-venue-chaos-testing-and-invariant-assertions.md"),
    ("FoundationDB", "06-research-systems/mock-venue-chaos-testing-and-invariant-assertions.md"),
    ("FIX SBE", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("iLink 3", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("OUCH 5.0", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("ITCH 5.0", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("SoupBinTCP", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("OpenOnload", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("DPDK", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("TCP_NODELAY", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("Marginal Polytope", "04-execution-microstructure/combinatorial-prediction-market-arbitrage.md"),
    ("Bregman Projection", "04-execution-microstructure/combinatorial-prediction-market-arbitrage.md"),
    ("OSQP", "06-research-systems/pms-portfolio-rebalance-engine-and-solver-fallback.md"),
    ("Clarabel", "06-research-systems/pms-portfolio-rebalance-engine-and-solver-fallback.md"),
    ("Feature Store", "06-research-systems/pit-feature-store-asof-join-and-scheduling-dag.md"),
    ("ASOF JOIN", "06-research-systems/pit-feature-store-asof-join-and-scheduling-dag.md"),
    ("Rule 15c6-2", "06-research-systems/post-trade-clearing-drop-copy-and-four-way-reconciliation.md"),
    ("Drop Copy", "06-research-systems/post-trade-clearing-drop-copy-and-four-way-reconciliation.md"),
    ("SSVI", "06-research-systems/realtime-portfolio-risk-greeks-and-stress-streaming.md"),
    ("Deep Hedging", "06-research-systems/rl-for-execution-market-making-and-portfolio-control.md"),
    ("Offline RL", "06-research-systems/rl-for-execution-market-making-and-portfolio-control.md"),
    ("Reward Hacking", "06-research-systems/rl-for-execution-market-making-and-portfolio-control.md"),
    ("FinRL", "06-research-systems/rl-for-execution-market-making-and-portfolio-control.md"),
    ("ABIDES", "06-research-systems/rl-for-execution-market-making-and-portfolio-control.md"),
    ("Fixed-Share", "01-foundations/online-learning-concept-drift-and-expert-aggregation.md"),
    ("ADWIN", "01-foundations/online-learning-concept-drift-and-expert-aggregation.md"),
    ("FTRL-Proximal", "01-foundations/online-learning-concept-drift-and-expert-aggregation.md"),
    ("LambdaRank", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("EnbPI", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("Comomentum", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("Expect Tests", "06-research-systems/jane-street-trading-systems-engineering-and-incremental-dag.md"),
    ("Incremental DAG", "06-research-systems/jane-street-trading-systems-engineering-and-incremental-dag.md"),
    ("Whalley-Wilmott", "02-strategies/options-volatility/relative-value-vol-trading-desk-workflow-and-sizing.md"),
    ("Moontower", "02-strategies/options-volatility/relative-value-vol-trading-desk-workflow-and-sizing.md"),
    ("Return Stacking", "05-risk-portfolio/return-stacking-portable-alpha-and-rebalance-timing-luck.md"),
    ("Portable Alpha", "05-risk-portfolio/return-stacking-portable-alpha-and-rebalance-timing-luck.md"),
    ("Rebalance Timing Luck", "05-risk-portfolio/return-stacking-portable-alpha-and-rebalance-timing-luck.md"),
    ("JPMaQS", "06-research-systems/pit-macro-quantamental-state-variables-jpmaqs.md"),
    ("Macrosynergy", "06-research-systems/pit-macro-quantamental-state-variables-jpmaqs.md"),
    ("Effort vs Result", "09-indicators-factors/wyckoff-methodology-quantitative-formalization.md"),
    ("Selling Climax", "09-indicators-factors/wyckoff-methodology-quantitative-formalization.md"),
    ("Strongly Typed GP", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("STGP", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("NSGA-II", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("AutoAlpha", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("PySR", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("Path Signatures", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("MODWT", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("tsfresh", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("catch22", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("WorldQuant BRAIN", "06-research-systems/alpha-factory-institutions-and-open-source-benchmarks.md"),
    ("OpenSourceAP", "06-research-systems/alpha-factory-institutions-and-open-source-benchmarks.md"),
    ("TOST", "03-backtesting-validation/automated-leakage-property-and-paper-live-testing.md"),
    ("QuickCheck", "03-backtesting-validation/automated-leakage-property-and-paper-live-testing.md"),
    ("Absorption Ratio", "09-indicators-factors/indicator-signal-engineering-and-regime-blending.md"),
    ("Rule 13e-4", "02-strategies/equities/odd-lot-tender-offer-arbitrage-and-rule-13e4.md"),
    ("Brinson-Fachler", "05-risk-portfolio/ex-post-performance-and-factor-attribution-brinson-barra.md"),
    ("talib.stream", "09-indicators-factors/indicator-libraries-streaming-parity-and-numerical-audit.md"),
    ("talipp", "09-indicators-factors/indicator-libraries-streaming-parity-and-numerical-audit.md"),
    ("TD Sequential", "09-indicators-factors/retail-trap-indicators-audit-zigzag-td-harmonics.md"),
    ("TimesFM", "06-research-systems/time-series-foundation-models-chronos-timesfm-in-quant.md"),
    ("Chronos-2", "06-research-systems/time-series-foundation-models-chronos-timesfm-in-quant.md"),
    ("Non-Display", "06-research-systems/hft-market-data-hierarchy-sip-direct-feeds-and-source-economics.md"),
    ("OPRA", "06-research-systems/hft-market-data-hierarchy-sip-direct-feeds-and-source-economics.md"),
    ("Raw-First", "06-research-systems/hft-market-data-capture-recorder-and-open-source-collectors.md"),
    ("cryptofeed", "06-research-systems/hft-market-data-capture-recorder-and-open-source-collectors.md"),
    ("tardis-machine", "06-research-systems/hft-market-data-capture-recorder-and-open-source-collectors.md"),
    ("SO_TIMESTAMPING", "06-research-systems/hft-market-data-capture-recorder-and-open-source-collectors.md"),
    ("linuxptp", "06-research-systems/hft-capture-capacity-network-hardware-and-clock-sync.md"),
    ("Tickerplant", "06-research-systems/tiered-market-data-storage-tco-and-utilization-pipeline.md"),
    ("Cloudflare R2", "06-research-systems/tiered-market-data-storage-tco-and-utilization-pipeline.md"),
    ("Backblaze B2", "06-research-systems/tiered-market-data-storage-tco-and-utilization-pipeline.md"),
    ("HIP-3", "02-strategies/crypto/crypto-rwa-stock-perp-weekend-oracle-and-arb.md"),
    ("operlog", "06-research-systems/exchange-matching-engine-architecture.md"),
    ("viabtc_exchange_server", "06-research-systems/exchange-matching-engine-architecture.md"),
    ("Aeron Cluster", "06-research-systems/matching-engine-ha-replication-and-orderbook-structures.md"),
    ("LMAX Disruptor", "06-research-systems/matching-engine-ha-replication-and-orderbook-structures.md"),
    ("exchange-core", "06-research-systems/matching-engine-ha-replication-and-orderbook-structures.md"),
    ("Backstop Liquidator", "04-execution-microstructure/builder-deployed-perp-dex-hip3-oracle-and-liquidity-risks.md"),
    ("Graphiti", "03-backtesting-validation/llm-backtest-temporal-contamination-and-pit-evaluation.md"),
    ("AlphaAgent", "09-indicators-factors/llm-evolutionary-alpha-mining-ast-dedup-and-online-fdr.md"),
    ("R&D-Agent-Quant", "09-indicators-factors/llm-evolutionary-alpha-mining-ast-dedup-and-online-fdr.md"),
    ("SAFFRON", "09-indicators-factors/llm-evolutionary-alpha-mining-ast-dedup-and-online-fdr.md"),
    ("Last Look", "04-execution-microstructure/otc-fx-microstructure-last-look-and-internalization.md"),
    ("FX Global Code", "04-execution-microstructure/otc-fx-microstructure-last-look-and-internalization.md"),
    ("pandas_market_calendars", "06-research-systems/mtf-resampling-causality-trading-calendars-and-dst.md"),
    ("FIFO Exception", "04-execution-microstructure/pro-rata-matching-overquoting-and-queue-games.md"),
    ("Algorithm K", "04-execution-microstructure/pro-rata-matching-overquoting-and-queue-games.md"),
    ("Implied-In", "04-execution-microstructure/implied-orders-and-multi-leg-orderbook-microstructure.md"),
    ("Implied-Out", "04-execution-microstructure/implied-orders-and-multi-leg-orderbook-microstructure.md"),
    ("Nitro Spreads", "04-execution-microstructure/implied-orders-and-multi-leg-orderbook-microstructure.md"),
    ("Cross-Inventory Skew", "04-execution-microstructure/multi-asset-market-making-cross-skew-and-hedging.md"),
    ("Mass Quote", "04-execution-microstructure/automated-option-market-making-svi-mass-quote-mmp.md"),
    ("Display Price Sliding", "04-execution-microstructure/inverted-venues-complex-order-types-and-queue-economics.md"),
    ("D-Peg", "04-execution-microstructure/inverted-venues-complex-order-types-and-queue-economics.md"),
    ("Form ATS-N", "04-execution-microstructure/dark-pools-ats-pinging-and-crypto-rfq-adverse-selection.md"),
    ("Block RFQ", "04-execution-microstructure/dark-pools-ats-pinging-and-crypto-rfq-adverse-selection.md"),
    ("CME Rule 575", "04-execution-microstructure/spoofing-layering-quote-stuffing-and-defense.md"),
    ("Quote Stuffing", "04-execution-microstructure/spoofing-layering-quote-stuffing-and-defense.md"),
    ("Momentum Ignition", "04-execution-microstructure/spoofing-layering-quote-stuffing-and-defense.md"),
    ("CloseToday", "04-execution-microstructure/china-commodity-futures-microstructure-and-institutional-rules.md"),
    ("CloseYesterday", "04-execution-microstructure/china-commodity-futures-microstructure-and-institutional-rules.md"),
    ("Dynamic Circuit Breakers", "04-execution-microstructure/china-commodity-futures-microstructure-and-institutional-rules.md"),
    ("SG STTI", "02-strategies/multi-asset/short-term-cta-stti-and-counter-trend.md"),
    ("NEIXSTTI", "02-strategies/multi-asset/short-term-cta-stti-and-counter-trend.md"),
    ("WASDE", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("On-Warrant", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("Cancelled Warrants", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("QBRC", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("Full Carry", "02-strategies/commodities/commodity-seasonality-calendar-butterfly-and-equity-transmission.md"),
    ("Rule 524.A", "02-strategies/commodities/commodity-seasonality-calendar-butterfly-and-equity-transmission.md"),
    ("Minimum-Torsion", "05-risk-portfolio/cta-dynamic-correlation-enb-and-speed-allocation.md"),
    ("Goldman Roll", "04-execution-microstructure/cta-crowding-rebalancing-footprint-and-roll-congestion.md"),
    ("Obizhaeva-Wang", "04-execution-microstructure/transient-impact-obizhaeva-wang-and-no-dynamic-arbitrage.md"),
    ("No-Dynamic-Arbitrage", "04-execution-microstructure/transient-impact-obizhaeva-wang-and-no-dynamic-arbitrage.md"),
    ("CPPI", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("OBPI", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("TIPP", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("Cash-Lock", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("Rough Volatility", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("Local Volatility", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("rBergomi", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("Autocallable", "02-strategies/options-volatility/autocallable-snowball-dealer-hedging-and-crashes.md"),
    ("Barrier Shift", "02-strategies/options-volatility/autocallable-snowball-dealer-hedging-and-crashes.md"),
    ("Inelastic Markets Hypothesis", "04-execution-microstructure/leveraged-etf-rebalancing-flows-and-inelastic-markets.md"),
    ("Single-Stock ETF", "04-execution-microstructure/leveraged-etf-rebalancing-flows-and-inelastic-markets.md"),
    ("AdaptiveCurveIRM", "04-execution-microstructure/defi-lending-microstructure-irm-liquidations-looping-and-bad-debt.md"),
    ("Morpho Blue", "04-execution-microstructure/defi-lending-microstructure-irm-liquidations-looping-and-bad-debt.md"),
    ("Health Factor", "04-execution-microstructure/defi-lending-microstructure-irm-liquidations-looping-and-bad-debt.md"),
    ("AlephTX", "06-research-systems/aleph-tx-architecture.md"),
    ("UnifiedOms", "06-research-systems/aleph-tx-architecture.md"),
    ("ReleaseGuard", "06-research-systems/aleph-tx-architecture.md"),
    ("JHEQX", "02-strategies/options-volatility/systematic-option-supply-jheqx-collar-and-covered-call-etfs.md"),
    ("Target-Date Fund", "02-strategies/multi-asset/fixed-weight-rebalancing-tdf-and-pension-flows.md"),
    ("Zero-Gamma Flip", "04-execution-microstructure/dealer-inventory-identification-gex-vanna-charm.md"),
    ("Russell Reconstitution", "04-execution-microstructure/passive-indexing-reconstitution-elasticity-and-counterparty-ledger.md"),
    ("LIT Fee Credits", "04-execution-microstructure/perp-dex-market-making-microstructure-and-fee-latency-tradeoff.md"),
    ("Gossip Priority", "04-execution-microstructure/perp-dex-market-making-microstructure-and-fee-latency-tradeoff.md"),
    ("Order Priority", "04-execution-microstructure/perp-dex-market-making-microstructure-and-fee-latency-tradeoff.md"),
    ("Volume Quota", "04-execution-microstructure/perp-dex-market-making-microstructure-and-fee-latency-tradeoff.md"),
    ("MegaVault", "04-execution-microstructure/perp-dex-protocol-vaults-hlp-llp-megavault-gmx.md"),
    ("Retail Price Improvement", "04-execution-microstructure/crypto-rpi-orderflow-segmentation-and-anti-toxic-design.md"),
    ("Quote Fade", "04-execution-microstructure/asymmetric-speed-bumps-and-fragmented-liquidity-externalities.md"),
    ("Designated Proposer Set", "04-execution-microstructure/onchain-clob-validator-mev-and-l1-escape-hatch-mechanics.md"),
    ("Escape Hatch", "04-execution-microstructure/onchain-clob-validator-mev-and-l1-escape-hatch-mechanics.md"),
    ("Quote Throttling", "04-execution-microstructure/mm-online-calibration-queue-value-and-internalization.md"),
    ("Hit-Ratio", "04-execution-microstructure/rfq-dealer-pricing-engine-hit-ratio-and-winners-curse.md"),
    ("Legging Risk", "04-execution-microstructure/multi-leg-legging-risk-triangular-and-cfmm-routing-arbitrage.md"),
    ("Jelly Roll", "02-strategies/options-volatility/options-parity-conversion-jelly-roll-dividend-play-and-box-financing.md"),
    ("Dividend Play", "02-strategies/options-volatility/options-parity-conversion-jelly-roll-dividend-play-and-box-financing.md"),
    ("Epps 效应", "02-strategies/multi-asset/index-cash-futures-adr-dlc-and-intraday-statarb-epps-effect.md"),
    ("Hayashi-Yoshida", "02-strategies/multi-asset/index-cash-futures-adr-dlc-and-intraday-statarb-epps-effect.md"),
    ("Daily Loss Limit", "05-risk-portfolio/intraday-prop-risk-dll-flat-overnight-and-session-gating.md"),
    ("Flat Overnight", "05-risk-portfolio/intraday-prop-risk-dll-flat-overnight-and-session-gating.md"),
    ("断腿风险", "04-execution-microstructure/multi-leg-legging-risk-triangular-and-cfmm-routing-arbitrage.md"),
    # High-signal unambiguous Chinese quant terms
    ("交易日历", "06-research-systems/market-data-ingestion-lob-sync-and-trading-calendars.md"),
    ("周末跳空", "02-strategies/multi-asset/intraday-seasonality-macro-withdrawal-and-weekend-gaps.md"),
    ("多周期重采样", "06-research-systems/mtf-resampling-causality-trading-calendars-and-dst.md"),
    ("前缀不变性", "06-research-systems/mtf-resampling-causality-trading-calendars-and-dst.md"),
    ("整数关口聚类", "04-execution-microstructure/round-number-clustering-and-breakout-orderflow-discrimination.md"),
    ("盘口补单率", "04-execution-microstructure/round-number-clustering-and-breakout-orderflow-discrimination.md"),
    ("超额挂单", "04-execution-microstructure/pro-rata-matching-overquoting-and-queue-games.md"),
    ("隐含订单", "04-execution-microstructure/implied-orders-and-multi-leg-orderbook-microstructure.md"),
    ("倒挂费率场所", "04-execution-microstructure/inverted-venues-complex-order-types-and-queue-economics.md"),
    ("分层诱单", "04-execution-microstructure/spoofing-layering-quote-stuffing-and-defense.md"),
    ("报单塞盘", "04-execution-microstructure/spoofing-layering-quote-stuffing-and-defense.md"),
    ("单向大边保证金", "04-execution-microstructure/china-commodity-futures-microstructure-and-institutional-rules.md"),
    ("三板强制减仓", "04-execution-microstructure/china-commodity-futures-microstructure-and-institutional-rules.md"),
    ("注册仓单", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("注销仓单", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("便利收益率", "02-strategies/commodities/quantamental-inventories-eia-wasde-lme-and-pit-surprises.md"),
    ("有效独立押注数", "05-risk-portfolio/cta-dynamic-correlation-enb-and-speed-allocation.md"),
    ("无动态套利", "04-execution-microstructure/transient-impact-obizhaeva-wang-and-no-dynamic-arbitrage.md"),
    ("瞬时冲击", "04-execution-microstructure/transient-impact-obizhaeva-wang-and-no-dynamic-arbitrage.md"),
    ("组合保险", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("现金锁定", "05-risk-portfolio/cppi-obpi-portfolio-insurance-gap-risk-and-cash-lock.md"),
    ("粗糙波动率", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("局部波动率", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("局部随机波动率", "01-foundations/local-rough-and-local-stochastic-volatility.md"),
    ("自动赎回", "02-strategies/options-volatility/autocallable-snowball-dealer-hedging-and-crashes.md"),
    ("非弹性市场", "04-execution-microstructure/leveraged-etf-rebalancing-flows-and-inelastic-markets.md"),
    ("健康因子", "04-execution-microstructure/defi-lending-microstructure-irm-liquidations-looping-and-bad-debt.md"),
    ("递归循环贷", "04-execution-microstructure/defi-lending-microstructure-irm-liquidations-looping-and-bad-debt.md"),
    ("流动性域", "06-research-systems/aleph-tx-architecture.md"),
    ("封存评估网关", "06-research-systems/aleph-tx-architecture.md"),
    ("固定权重再平衡", "02-strategies/multi-asset/fixed-weight-rebalancing-tdf-and-pension-flows.md"),
    ("目标日期基金", "02-strategies/multi-asset/fixed-weight-rebalancing-tdf-and-pension-flows.md"),
    ("系统性期权供给", "02-strategies/options-volatility/systematic-option-supply-jheqx-collar-and-covered-call-etfs.md"),
    ("带符号库存", "04-execution-microstructure/dealer-inventory-identification-gex-vanna-charm.md"),
    ("被动指数重构", "04-execution-microstructure/passive-indexing-reconstitution-elasticity-and-counterparty-ledger.md"),
    ("耦合放大系数", "04-execution-microstructure/systematic-cohorts-coupled-flows-and-deleveraging.md"),
    ("撤单优先权", "04-execution-microstructure/perp-dex-market-making-microstructure-and-fee-latency-tradeoff.md"),
    ("非对称减速带", "04-execution-microstructure/asymmetric-speed-bumps-and-fragmented-liquidity-externalities.md"),
    ("幽灵流动性", "04-execution-microstructure/asymmetric-speed-bumps-and-fragmented-liquidity-externalities.md"),
    ("闭窗预言机", "04-execution-microstructure/rwa-24x7-perp-market-making-and-cross-world-hedging.md"),
    ("五日线性滚仓", "04-execution-microstructure/rwa-24x7-perp-market-making-and-cross-world-hedging.md"),
    ("逃生舱", "04-execution-microstructure/onchain-clob-validator-mev-and-l1-escape-hatch-mechanics.md"),
    ("特征同源", "06-research-systems/market-data-ingestion-lob-sync-and-trading-calendars.md"),
    ("策略孵化", "06-research-systems/strategy-incubation-sequential-decay-and-override-accounting.md"),
    ("算法厌恶", "06-research-systems/strategy-incubation-sequential-decay-and-override-accounting.md"),
    ("死人开关", "06-research-systems/trading-observability-alerting-and-dead-mans-switch.md"),
    ("反向成交", "06-research-systems/trading-infrastructure-opsec-secrets-and-supply-chain.md"),
    ("双低策略", "02-strategies/multi-asset/china-convertible-bonds-clauses-double-low-and-credit-risk.md"),
    ("有条件回售", "02-strategies/multi-asset/china-convertible-bonds-clauses-double-low-and-credit-risk.md"),
    ("滚贴水", "02-strategies/multi-asset/cffex-index-futures-discount-dividend-and-roll-enhancement.md"),
    ("全收益指数", "02-strategies/multi-asset/cffex-index-futures-discount-dividend-and-roll-enhancement.md"),
    ("申购赎回清单", "02-strategies/market-microstructure/china-etf-pcf-cash-substitution-and-lof-qdii-arbitrage.md"),
    ("退补现金替代", "02-strategies/market-microstructure/china-etf-pcf-cash-substitution-and-lof-qdii-arbitrage.md"),
    ("跨系统转托管", "02-strategies/market-microstructure/china-etf-pcf-cash-substitution-and-lof-qdii-arbitrage.md"),
    ("牛熊证", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("收市竞价", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("市调机制", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("最低上落价位", "04-execution-microstructure/hkex-microstructure-cbbc-mce-cas-and-trading-frictions.md"),
    ("门槛证券", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("替代股息", "04-execution-microstructure/us-stock-loan-reg-sho-rebate-and-buy-in-mechanics.md"),
    ("组合保证金", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("再抵押", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("总收益互换", "05-risk-portfolio/prime-brokerage-portfolio-margin-tims-span-rehypothecation-and-trs.md"),
    ("负油价", "07-postmortems-cases/case-commodity-delivery-extremes-wti-negative-2020-and-lme-nickel-2022.md"),
    ("原油宝", "07-postmortems-cases/case-commodity-delivery-extremes-wti-negative-2020-and-lme-nickel-2022.md"),
    ("追溯撤单", "07-postmortems-cases/case-commodity-delivery-extremes-wti-negative-2020-and-lme-nickel-2022.md"),
    ("前置风控网关", "06-research-systems/pre-trade-risk-gateway-15c3-5-and-kill-switches.md"),
    ("虚拟子账本", "06-research-systems/multi-strategy-virtual-subaccounts-attribution-and-internal-netting.md"),
    ("残差袖套", "06-research-systems/multi-strategy-virtual-subaccounts-attribution-and-internal-netting.md"),
    ("内部净额化", "06-research-systems/multi-strategy-virtual-subaccounts-attribution-and-internal-netting.md"),
    ("自成交预防", "04-execution-microstructure/self-trade-prevention-stp-smp-and-wash-trade-compliance.md"),
    ("优先队列", "06-research-systems/exchange-rate-limit-governance-token-buckets-and-priority-queuing.md"),
    ("令牌桶", "06-research-systems/exchange-rate-limit-governance-token-buckets-and-priority-queuing.md"),
    ("母子单", "04-execution-microstructure/ems-parent-child-fsm-iceberg-and-crash-resumption.md"),
    ("冰山单", "04-execution-microstructure/ems-parent-child-fsm-iceberg-and-crash-resumption.md"),
    ("智能订单路由", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("延迟均衡化", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("幽灵流动性", "04-execution-microstructure/multi-venue-sor-latency-equalization-and-collateral-routing.md"),
    ("语义泄露", "06-research-systems/multi-venue-adapter-semantic-leaks-and-capability-matrix.md"),
    ("能力矩阵", "06-research-systems/multi-venue-adapter-semantic-leaks-and-capability-matrix.md"),
    ("复式记账", "06-research-systems/event-sourced-double-entry-trading-ledger.md"),
    ("事件溯源", "06-research-systems/event-sourced-double-entry-trading-ledger.md"),
    ("双时态", "06-research-systems/event-sourced-double-entry-trading-ledger.md"),
    ("穿零翻仓", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("日内盯市", "05-risk-portfolio/real-time-pnl-cost-basis-and-multi-currency-fx-attribution.md"),
    ("银行家舍入", "06-research-systems/fixed-point-arithmetic-and-deterministic-rounding.md"),
    ("定点算术", "06-research-systems/fixed-point-arithmetic-and-deterministic-rounding.md"),
    ("确定性回放", "06-research-systems/deterministic-event-replay-and-shadow-mirroring.md"),
    ("时间旅行调试", "06-research-systems/deterministic-event-replay-and-shadow-mirroring.md"),
    ("影子镜像", "06-research-systems/deterministic-event-replay-and-shadow-mirroring.md"),
    ("混沌测试", "06-research-systems/mock-venue-chaos-testing-and-invariant-assertions.md"),
    ("故障注入", "06-research-systems/mock-venue-chaos-testing-and-invariant-assertions.md"),
    ("内核旁路", "06-research-systems/wire-protocols-fix-sbe-itch-and-latency-tuning-roi.md"),
    ("关键利率久期", "05-risk-portfolio/fixed-income-risk-units-dv01-krd-convexity.md"),
    ("证券主数据", "06-research-systems/security-master-and-historical-identifiers.md"),
    ("份额化净值", "05-risk-portfolio/cash-flow-and-nav-accounting-twr-mwr.md"),
    ("日本蜡烛图", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("蜡烛图形态", "09-indicators-factors/japanese-candlestick-patterns-empirical-and-engineering.md"),
    ("幸存者偏差", "03-backtesting-validation/point-in-time-and-corporate-actions.md"),
    ("动态前复权", "03-backtesting-validation/point-in-time-and-corporate-actions.md"),
    ("未来函数", "03-backtesting-validation/twelve-backtest-pitfalls.md"),
    ("前视偏差", "03-backtesting-validation/twelve-backtest-pitfalls.md"),
    ("前视泄露", "03-backtesting-validation/twelve-backtest-pitfalls.md"),
    ("多重检验", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("数据窥探", "03-backtesting-validation/overfitting-six-layer-audit.md"),
    ("滚动前推", "03-backtesting-validation/walk-forward-and-cpcv.md"),
    ("事件研究", "03-backtesting-validation/event-study-methodology-and-pitfalls.md"),
    ("逆向选择", "04-execution-microstructure/maker-first-and-adverse-selection.md"),
    ("市场冲击", "04-execution-microstructure/market-impact-kyle-amihud-sqrt.md"),
    ("实施缺口", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("有效价差", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("已实现价差", "04-execution-microstructure/slippage-decomposition-tca.md"),
    ("订单流付费", "04-execution-microstructure/us-equity-order-routing-pfof-and-internalization.md"),
    ("自动减仓", "04-execution-microstructure/perp-funding-mark-algorithm-design-and-adl.md"),
    ("标记价格", "04-execution-microstructure/perp-funding-mark-algorithm-design-and-adl.md"),
    ("微价格", "04-execution-microstructure/lob-queue-priority-and-microprice.md"),
    ("资金费率", "02-strategies/crypto/funding-rate-basis.md"),
    ("期现基差", "02-strategies/crypto/funding-rate-basis.md"),
    ("强平瀑布", "02-strategies/crypto/crypto-liquidation-cascade-reversal.md"),
    ("网格交易", "02-strategies/crypto/crypto-grid-trading.md"),
    ("断崖解锁", "02-strategies/crypto/crypto-token-unlocks-delistings-governance.md"),
    ("并购套利", "02-strategies/equities/corporate-events-ma-rebalance-spinoff.md"),
    ("横截面动量", "02-strategies/equities/cross-sectional-momentum.md"),
    ("残差动量", "02-strategies/equities/residual-momentum.md"),
    ("配对交易", "02-strategies/equities/pairs-trading.md"),
    ("时间序列动量", "02-strategies/multi-asset/time-series-momentum.md"),
    ("波动率目标", "02-strategies/multi-asset/volatility-targeting.md"),
    ("危机 Alpha", "02-strategies/multi-asset/managed-futures-cta-architecture.md"),
    ("风险平价", "02-strategies/multi-asset/risk-parity.md"),
    ("波动率风险溢价", "02-strategies/options-volatility/volatility-risk-premium.md"),
    ("订单簿失衡", "02-strategies/market-microstructure/order-book-imbalance.md"),
    ("波动率拖累", "05-risk-portfolio/volatility-drag-and-leverage-decay.md"),
    ("再平衡溢价", "05-risk-portfolio/volatility-drag-and-leverage-decay.md"),
    ("分层回撤熔断", "05-risk-portfolio/drawdown-circuit-breakers-and-exit.md"),
    ("调仓缓冲区", "05-risk-portfolio/buffering-and-turnover-speed-limit.md"),
    ("层次风险平价", "05-risk-portfolio/hierarchical-risk-parity-hrp.md"),
    ("马丁格尔", "05-risk-portfolio/martingale-dca-anti-martingale-sizing.md"),
    ("反马丁", "05-risk-portfolio/martingale-dca-anti-martingale-sizing.md"),
    ("浮盈滚仓", "05-risk-portfolio/martingale-dca-anti-martingale-sizing.md"),
    ("盈利提现", "05-risk-portfolio/profit-withdrawal-and-off-exchange-reserve.md"),
    ("场外本金隔离", "05-risk-portfolio/profit-withdrawal-and-off-exchange-reserve.md"),
    ("跟单逆向选择", "05-risk-portfolio/capital-tier-leverage-ladder-and-venue-migration.md"),
    ("磨损率", "02-strategies/crypto/crypto-perp-dex-mechanism-arb-and-points-ev.md"),
    ("新闻交易", "02-strategies/crypto/crypto-news-trading-latency-and-mm-defense.md"),
    ("借币期权", "04-execution-microstructure/mm-token-loan-call-option-and-operator-terms.md"),
    ("清算瀑布", "04-execution-microstructure/perp-funding-mark-algorithm-design-and-adl.md"),
    ("协整检验", "01-foundations/cointegration-engle-granger-johansen.md"),
    ("赫斯特指数", "01-foundations/hurst-exponent-and-variance-ratio.md"),
    ("半衰期", "01-foundations/ornstein-uhlenbeck-half-life.md"),
    ("三栏位标签", "01-foundations/triple-barrier-and-meta-labeling.md"),
    ("信息驱动 K 线", "01-foundations/information-driven-bars.md"),
    ("唐奇安通道", "09-indicators-factors/ichimoku-and-donchian-channels.md"),
    ("幂等订单状态机", "06-research-systems/low-latency-cpp-rust-quant-basics.md"),
    ("安全护栏", "08-agent-workflows/agent-trading-safety-guardrails.md"),
    ("启动对账", "06-research-systems/live-oms-reconciliation-and-recovery.md"),
    ("周期对账", "06-research-systems/live-oms-reconciliation-and-recovery.md"),
    ("实盘对账", "06-research-systems/live-oms-reconciliation-and-recovery.md"),
    ("未知回执", "06-research-systems/live-oms-reconciliation-and-recovery.md"),
    ("仓位断层", "06-research-systems/live-oms-reconciliation-and-recovery.md"),
    ("零到一交易系统装配蓝图", "06-research-systems/zero-to-one-trading-system-blueprint.md"),
    ("噪声区", "02-strategies/equities/concretum-noise-area-intraday-momentum.md"),
    ("日内动量", "02-strategies/equities/concretum-noise-area-intraday-momentum.md"),
    ("隔夜漂移", "02-strategies/equities/overnight-vs-intraday.md"),
    ("热门–冷门偏差", "02-strategies/market-microstructure/prediction-market-category-strategies-and-pricing.md"),
    ("成交条件化", "04-execution-microstructure/queue-position-and-latency-modeling.md"),
    ("失败案例库", "07-postmortems-cases/case-falsification-log.md"),
    ("随机矩阵", "05-risk-portfolio/rmt-marchenko-pastur-rie-covariance-cleaning.md"),
    ("传播子模型", "04-execution-microstructure/metaorder-propagator-latent-liquidity-impact-decay.md"),
    ("收盘集合竞价", "04-execution-microstructure/closing-auction-nasdaq-cross-imbalance.md"),
    ("内部撮合", "06-research-systems/multi-manager-pod-shop-vs-single-book-architecture.md"),
    ("一篮子期权", "07-postmortems-cases/case-basket-options-tax-leverage-2014.md"),
    ("信息扩散", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("动量溢出", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("共享分析师", "02-strategies/equities/information-diffusion-and-lead-lag-spillovers.md"),
    ("懒惰价格", "02-strategies/equities/lazy-prices-and-limited-attention-signals.md"),
    ("有限注意力", "02-strategies/equities/lazy-prices-and-limited-attention-signals.md"),
    ("波动率偏斜", "02-strategies/options-volatility/option-to-stock-information-diffusion.md"),
    ("股债动量溢出", "02-strategies/multi-asset/credit-to-equity-and-cross-asset-spillovers.md"),
    ("洗售", "04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md"),
    ("组合保证金", "04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md"),
    ("钉扎风险", "04-execution-microstructure/options-exercise-assignment-pin-risk-and-settlement.md"),
    ("提前指派", "04-execution-microstructure/options-exercise-assignment-pin-risk-and-settlement.md"),
    ("备兑看涨", "02-strategies/options-volatility/covered-call-csp-wheel-and-collar-mechanics.md"),
    ("车轮策略", "02-strategies/options-volatility/covered-call-csp-wheel-and-collar-mechanics.md"),
    ("授权钓鱼", "04-execution-microstructure/onchain-wallet-stablecoin-oracle-and-bridge-risks.md"),
    ("稳定币脱锚", "04-execution-microstructure/onchain-wallet-stablecoin-oracle-and-bridge-risks.md"),
    ("程序化交易报告", "04-execution-microstructure/china-program-trading-reporting-and-hft-rules.md"),
    ("高频交易认定", "04-execution-microstructure/china-program-trading-reporting-and-hft-rules.md"),
    ("价格笼子", "03-backtesting-validation/ashare-backtest-fill-realism-and-frictions.md"),
    ("再标准化", "09-indicators-factors/factor-preprocessing-neutralization-and-composite-pipeline.md"),
    ("指数增强", "02-strategies/equities/china-quant-strategy-landscape-and-industry-evolution.md"),
    ("微盘股流动性危机", "02-strategies/equities/china-quant-strategy-landscape-and-industry-evolution.md"),
    ("多空收益互换", "02-strategies/equities/china-quant-strategy-landscape-and-industry-evolution.md"),
    ("壳价值", "07-postmortems-cases/case-anomaly-replication-in-china-a-shares.md"),
    ("函数型数据分析", "03-backtesting-validation/functional-data-analysis-backtest-paths.md"),
    ("分位数回归", "01-foundations/quantile-regression-caviar-and-tail-modeling.md"),
    ("分位交叉", "01-foundations/quantile-regression-caviar-and-tail-modeling.md"),
    ("Pinball 损失", "01-foundations/quantile-regression-caviar-and-tail-modeling.md"),
    ("Granger 因果", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("脉冲响应", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("信息份额", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("Minnesota 先验", "01-foundations/vector-autoregression-granger-and-bvar.md"),
    ("ETF 套利", "02-strategies/market-microstructure/etf-arbitrage-ap-creation-redemption.md"),
    ("授权参与人", "02-strategies/market-microstructure/etf-arbitrage-ap-creation-redemption.md"),
    ("主动管理基本定律", "05-risk-portfolio/fundamental-law-of-active-management-and-breadth.md"),
    ("有效独立宽度", "05-risk-portfolio/fundamental-law-of-active-management-and-breadth.md"),
    ("反向信号测试", "03-backtesting-validation/monte-carlo-and-permutation-tests.md"),
    ("研究预注册", "03-backtesting-validation/preflight-checklist.md"),
    ("交易者三分法", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("功利型交易者", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("徒劳型交易者", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("订单预测者", "04-execution-microstructure/trader-taxonomy-zero-sum-and-dealer-spread-economics.md"),
    ("江恩摆动图", "09-indicators-factors/gann-swing-chart-and-pivot-breakout.md"),
    ("延迟套利", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("批次拍卖", "04-execution-microstructure/latency-arbitrage-races-and-market-design.md"),
    ("速度层级", "04-execution-microstructure/hft-firm-economics-and-speed-hierarchy.md"),
    ("多期组合优化", "05-risk-portfolio/multi-period-portfolio-optimization-and-transaction-costs.md"),
    ("交易净额化", "05-risk-portfolio/multi-period-portfolio-optimization-and-transaction-costs.md"),
    ("回购特殊性", "02-strategies/fixed-income/treasury-yield-curve-pca-butterflies-and-repo-specialness.md"),
    ("负互换利差", "02-strategies/fixed-income/irs-multicurve-ois-negative-swap-spreads-and-tips-inflation.md"),
    ("坠落天使", "02-strategies/fixed-income/corporate-bond-factors-cds-negative-basis-and-otc-execution.md"),
    ("负凸性", "02-strategies/fixed-income/agency-mbs-negative-convexity-prepayment-oas-and-tba-rolls.md"),
    ("提前偿付", "02-strategies/fixed-income/agency-mbs-negative-convexity-prepayment-oas-and-tba-rolls.md"),
    ("特质波动率定仓", "02-strategies/equities/market-neutral-factor-neutralization-and-idiosyncratic-sizing.md"),
    ("随机到期套利", "02-strategies/crypto/perpetual-futures-no-arbitrage-pricing-and-rma.md"),
    ("钳位资金费", "02-strategies/crypto/perpetual-futures-no-arbitrage-pricing-and-rma.md"),
    ("东京定盘", "02-strategies/currencies/fx-benchmark-fixings-gotobi-and-wmr.md"),
    ("伦敦定盘", "02-strategies/currencies/fx-benchmark-fixings-gotobi-and-wmr.md"),
    ("趋势凸性", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("回望跨式", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("信号饱和", "02-strategies/multi-asset/trend-following-convexity-variance-and-signal-saturation.md"),
    ("发散型策略", "02-strategies/multi-asset/cta-schools-pure-trend-vs-diversified-and-alternative-markets.md"),
    ("另类市场", "02-strategies/multi-asset/cta-schools-pure-trend-vs-diversified-and-alternative-markets.md"),
    ("跨资产套息", "02-strategies/multi-asset/cross-asset-carry-and-global-carry-factor.md"),
    ("全球套息因子", "02-strategies/multi-asset/cross-asset-carry-and-global-carry-factor.md"),
    ("宏观动量", "02-strategies/multi-asset/systematic-global-macro-and-macro-momentum.md"),
    ("股债相关性", "02-strategies/multi-asset/risk-parity.md"),
    ("影子希腊字母", "02-strategies/options-volatility/dynamic-hedging-shadow-greeks-and-rv-estimators.md"),
    ("最小方差 Delta", "02-strategies/options-volatility/dynamic-hedging-shadow-greeks-and-rv-estimators.md"),
    ("远期方差", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("方差时间", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("波动率之波动率", "02-strategies/options-volatility/vol-surface-rv-forward-vol-vvix-and-dealer-flows.md"),
    ("特别开盘报价", "02-strategies/options-volatility/vix-model-free-calculation.md"),
    ("最便宜可交割券", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("隐含回购利率", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("特券回购", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("国债基差", "02-strategies/multi-asset/treasury-cash-futures-basis-and-fi-arbitrage.md"),
    ("可转债套利", "02-strategies/multi-asset/convertible-bond-arbitrage-and-slow-moving-capital.md"),
    ("慢速资本", "02-strategies/multi-asset/convertible-bond-arbitrage-and-slow-moving-capital.md"),
    ("交叉货币基差", "02-strategies/currencies/fx-carry.md"),
    ("随机贴现因子", "02-strategies/equities/ml-empirical-asset-pricing-and-cross-sectional-models.md"),
    ("因果因子投资", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("去偏机器学习", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("后门准则", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("碰撞偏差", "01-foundations/causal-factor-investing-and-debiased-ml.md"),
    ("干扰效应", "08-agent-workflows/rag-and-llm-in-quant-research.md"),
    ("边际多面体", "04-execution-microstructure/combinatorial-prediction-market-arbitrage.md"),
    ("四方对账", "06-research-systems/post-trade-clearing-drop-copy-and-four-way-reconciliation.md"),
    ("概念漂移", "01-foundations/online-learning-concept-drift-and-expert-aggregation.md"),
    ("共形预测", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("对称正交", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("因子拥挤", "09-indicators-factors/ranking-losses-conformal-prediction-and-factor-crowding.md"),
    ("再平衡择时运气", "05-risk-portfolio/return-stacking-portable-alpha-and-rebalance-timing-luck.md"),
    ("缠论", "09-indicators-factors/chan-theory-formalization-and-repainting-audit.md"),
    ("走势中枢", "09-indicators-factors/chan-theory-formalization-and-repainting-audit.md"),
    ("威科夫", "09-indicators-factors/wyckoff-methodology-quantitative-formalization.md"),
    ("艾略特波浪", "09-indicators-factors/elliott-wave-and-fibonacci-empirical-falsification.md"),
    ("斐波那契回撤", "09-indicators-factors/elliott-wave-and-fibonacci-empirical-falsification.md"),
    ("Chainlink Data Streams", "04-execution-microstructure/polymarket-5m-btc-settlement-chainlink-twap-vs-binance.md"),
    ("Brier 分数", "04-execution-microstructure/polymarket-5m-btc-settlement-chainlink-twap-vs-binance.md"),
    ("Binance 事件合约", "02-strategies/crypto/binance-event-contracts-ai-elliott-wave-framework.md"),
    ("Kyle 响应规则", "06-research-systems/llm-informed-trader-kyle-response-rule.md"),
    ("强类型遗传规划", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("抗树膨胀", "09-indicators-factors/typed-gp-and-multiobjective-alpha-mining.md"),
    ("路径签名", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("已实现半方差", "09-indicators-factors/high-dimensional-financial-feature-extraction.md"),
    ("因子生命周期", "06-research-systems/alpha-factory-factor-lifecycle-and-dynamic-weighting.md"),
    ("因子池治理", "06-research-systems/alpha-factory-factor-lifecycle-and-dynamic-weighting.md"),
    ("开源因子基准", "06-research-systems/alpha-factory-institutions-and-open-source-benchmarks.md"),
    ("零股要约", "02-strategies/equities/odd-lot-tender-offer-arbitrage-and-rule-13e4.md"),
    ("夹缝市场", "06-research-systems/capacity-constrained-niche-markets-and-small-capital-edge.md"),
    ("前缀截断", "03-backtesting-validation/automated-leakage-property-and-paper-live-testing.md"),
    ("置信序列", "03-backtesting-validation/automated-leakage-property-and-paper-live-testing.md"),
    ("吸收率", "09-indicators-factors/indicator-signal-engineering-and-regime-blending.md"),
    ("超额债券溢价", "09-indicators-factors/indicator-signal-engineering-and-regime-blending.md"),
    ("事后业绩归因", "05-risk-portfolio/ex-post-performance-and-factor-attribution-brinson-barra.md"),
    ("分层存储", "06-research-systems/tiered-market-data-storage-tco-and-utilization-pipeline.md"),
    ("微突发", "06-research-systems/hft-capture-capacity-network-hardware-and-clock-sync.md"),
    ("撮合引擎", "06-research-systems/exchange-matching-engine-architecture.md"),
    ("组提交", "06-research-systems/exchange-matching-engine-architecture.md"),
    ("时间污染", "03-backtesting-validation/llm-backtest-temporal-contamination-and-pit-evaluation.md"),
    ("磁吸效应", "04-execution-microstructure/ashare-limit-up-magnet-effect-queue-and-dragon-tiger.md"),
    ("龙虎榜", "04-execution-microstructure/ashare-limit-up-magnet-effect-queue-and-dragon-tiger.md"),
    ("在线 FDR", "09-indicators-factors/llm-evolutionary-alpha-mining-ast-dedup-and-online-fdr.md"),
    ("Pendle Boros", "02-strategies/crypto/boros-funding-rate-spread-hedging.md"),
    ("四维选品器", "02-strategies/options-volatility/crypto-options-four-dimensional-selector.md"),
    ("零空间矩阵", "02-strategies/equities/zero-space-matrix-statistical-arbitrage.md"),
    ("1inch 限价单", "04-execution-microstructure/onchain-backrun-and-1inch-limit-order-arbitrage.md"),
    ("24h Roll-Out", "02-strategies/crypto/24h-rollout-display-window-effect.md"),
    ("APFF", "02-strategies/crypto/apff-adaptive-perpetual-factor-factory.md"),
    ("23/5 隔夜", "04-execution-microstructure/us-equities-23-5-overnight-market-structure.md"),
    ("订单流拍卖", "04-execution-microstructure/mev-supply-chain-ofa-and-scaling-limits.md"),
    ("Rollup-Boost", "04-execution-microstructure/onchain-ordering-fcfs-fhe-tee.md"),
    ("GTJA191", "09-indicators-factors/gtja-alpha191-benchmark-and-operator-pitfalls.md"),
    ("AlphaQCM", "09-indicators-factors/synergistic-rl-alpha-mining-alphagen-alphaqcm-alphagpt.md"),
    ("北向资金", "09-indicators-factors/ashare-northbound-margin-factors-and-2024-regime-breaks.md"),
    ("申万 2021", "03-backtesting-validation/ashare-pit-slow-variables-industry-and-universe-pitfalls.md"),
    ("True Backtesting", "03-backtesting-validation/true-backtesting-and-portfolio-estimation.md"),
    ("Rewind 尾部对冲", "02-strategies/options-volatility/option-sizing-tail-hedge-and-hedging-cost.md"),
    ("Shadow Theta", "02-strategies/options-volatility/vol-term-structure-events-shadow-theta-and-futures-gamma.md"),
    ("概率凯利", "05-risk-portfolio/probabilistic-kelly-withdrawals-and-skew-pricing.md"),
    ("magic-trace", "06-research-systems/jane-street-performance-engineering-profiling-allocators-and-message-bus.md"),
    ("惊群重连", "07-postmortems-cases/case-network-partition-six-bugs-and-thundering-herd.md"),
    ("自回归扩散", "06-research-systems/autoregressive-diffusion-orderbook-event-generation.md"),
    ("LPPLS", "02-strategies/equities/lppls-bubble-singularity-shorting.md"),
    ("TDA Mapper", "05-risk-portfolio/tda-mapper-clustering-portfolio-construction.md"),
    ("Fallen Angels", "02-strategies/fixed-income/fallen-angels-hy-forced-selling-and-etf-implementation.md"),
    ("Triangulated Stat Arb", "02-strategies/equities/triangulated-stat-arb-portfolio-of-mispriced-legs.md"),
    ("横截面期权波动率因子", "02-strategies/options-volatility/cross-underlying-option-vol-premia-and-equity-option-factors.md"),
    ("加密永续 Stat Arb", "02-strategies/crypto/crypto-stat-arb-features-ic-decay-and-combination.md"),
    ("FVOL", "02-strategies/equities/fundamental-volatility.md"),
    ("Fundamental Volatility", "02-strategies/equities/fundamental-volatility.md"),
    ("IVOL", "02-strategies/equities/ivol-size-decomposition-and-borrow-costs.md"),
    ("隐含波动率曲面", "02-strategies/options-volatility/iv-surface-gaussian-field-theory-intrinsic-metric.md"),
    ("高斯场", "02-strategies/options-volatility/iv-surface-gaussian-field-theory-intrinsic-metric.md"),
    ("期权复制", "02-strategies/options-volatility/option-replication-with-price-impact-fixed-point.md"),
    ("异象容量", "06-research-systems/equity-anomaly-capacity-and-partial-adjustment.md"),
    ("部分调仓", "06-research-systems/equity-anomaly-capacity-and-partial-adjustment.md"),
    ("异象拥挤", "04-execution-microstructure/anomaly-crowding-and-market-quality-erosion.md"),
    ("对账竞态", "06-research-systems/live-oms-reconciliation-races-and-stale-state.md"),
    ("KAPM", "02-strategies/equities/kapm-kolmogorov-arnold-factor-zoo.md"),
    ("Kolmogorov-Arnold", "02-strategies/equities/kapm-kolmogorov-arnold-factor-zoo.md"),
    ("截断峰度互换", "02-strategies/options-volatility/truncated-kurtosis-swaps-and-tail-risk-premium.md"),
    ("Truncated Kurtosis", "02-strategies/options-volatility/truncated-kurtosis-swaps-and-tail-risk-premium.md"),
    ("按持仓百分比调仓", "04-execution-microstructure/proportional-portfolio-adjustment-and-flow-price-impact.md"),
    ("Self-Driving Portfolio", "06-research-systems/self-driving-portfolio-agentic-asset-management.md"),
    ("自驱动组合", "06-research-systems/self-driving-portfolio-agentic-asset-management.md"),
    ("盘前合约", "02-strategies/crypto/crypto-altcoin-arb-traps-and-negative-funding-squeeze.md"),
    ("指数硬钳位", "02-strategies/crypto/crypto-altcoin-arb-traps-and-negative-funding-squeeze.md"),
    ("负费率借币逼空", "02-strategies/crypto/crypto-altcoin-arb-traps-and-negative-funding-squeeze.md"),
    ("自适应保本", "05-risk-portfolio/adaptive-breakeven-time-decay-and-tagged-exits.md"),
    ("级联时间衰减", "05-risk-portfolio/adaptive-breakeven-time-decay-and-tagged-exits.md"),
    ("多模式状态机", "05-risk-portfolio/adaptive-breakeven-time-decay-and-tagged-exits.md"),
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

    # Remove leading redundant H1 line (Quartz renders frontmatter title as H1)
    body = re.sub(r"^\s*#\s+[^\n]+\n+", "", body, count=1)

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
                # Re-split current seg so later terms never match inside an already-injected link
                sub_parts = PROTECTED_SPAN_RE.split(seg)
                replaced = False
                for s_idx in range(0, len(sub_parts), 2):
                    sub = sub_parts[s_idx]
                    m = pat.search(sub)
                    if not m:
                        continue
                    rel_link = os.path.relpath(target_abs, md_path.parent).replace(os.sep, "/")
                    left_bold = sub[max(0, m.start() - 2) : m.start()] == "**"
                    right_bold = sub[m.end() : m.end() + 2] == "**"
                    if left_bold and right_bold:
                        sub_parts[s_idx] = (
                            sub[: m.start() - 2] + f"[**{m.group(0)}**]({rel_link})" + sub[m.end() + 2 :]
                        )
                    else:
                        # Avoid creating CommonMark CJK bold-flanking bugs when flush with **
                        if right_bold:
                            after_ch = sub[m.end() + 2] if m.end() + 2 < len(sub) else " "
                            if not after_ch.isspace() and not unicodedata.category(after_ch).startswith(("P", "S")):
                                continue
                        if left_bold:
                            before_ch = sub[m.start() - 3] if m.start() - 3 >= 0 else " "
                            if not before_ch.isspace() and not unicodedata.category(before_ch).startswith(("P", "S")):
                                continue
                        sub_parts[s_idx] = sub[: m.start()] + f"[{m.group(0)}]({rel_link})" + sub[m.end() :]
                    replaced = True
                    break
                if replaced:
                    seg = "".join(sub_parts)
                    linked_targets.add(target_abs)
                    injected += 1
            segments[idx] = seg
        out_lines.append("".join(segments))

    md_path.write_text(fm_block + "\n---\n" + "\n".join(out_lines) + "\n", encoding="utf-8")
    return injected


SEMVER_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
CHANGELOG_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
CARD_CODE_RE = re.compile(r"`([a-z0-9][a-z0-9-]+)`")


def _parse_semver(tag: str | None) -> tuple[int, int, int] | None:
    if not tag:
        return None
    m = SEMVER_RE.match(tag.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def load_card_index(src_root: Path) -> dict[str, tuple[str, str]]:
    """Map card_id -> (title, relative_path_inside_kb)."""
    index_path = src_root / "index.json"
    result: dict[str, tuple[str, str]] = {}
    if index_path.exists():
        try:
            raw = json.loads(index_path.read_text(encoding="utf-8"))
            cards = raw.get("cards") if isinstance(raw, dict) else raw
            if isinstance(cards, list):
                for item in cards:
                    if not isinstance(item, dict):
                        continue
                    cid = str(item.get("id", "")).strip()
                    title = str(item.get("title", "")).strip()
                    rel = str(item.get("path", "")).strip()
                    if rel.startswith("kb/"):
                        rel = rel[3:]
                    if cid and title and rel:
                        result[cid] = (title, rel)
                if result:
                    return result
        except Exception:
            pass

    kb_src = src_root / "kb"
    if kb_src.exists():
        for p in sorted(kb_src.rglob("*.md")):
            txt = p.read_text(encoding="utf-8")
            m_id = re.search(r'^id:\s*"?([^"\n]+)"?$', txt, re.M)
            m_t = re.search(r'^title:\s*"?(.+?)"?$', txt, re.M)
            if m_id and m_t:
                result[m_id.group(1).strip()] = (
                    m_t.group(1).strip(),
                    p.relative_to(kb_src).as_posix(),
                )
    return result


def short_card_title(title: str) -> str:
    """Shorten long subtitle titles for compact homepage changelog display."""
    for sep in ("：", ": "):
        if sep in title:
            head = title.split(sep, 1)[0].strip()
            if len(head) >= 4:
                return head
    return title


def linkify_card_ids(
    text: str,
    card_index: dict[str, tuple[str, str]],
    *,
    compact: bool = False,
) -> str:
    def _repl(m: re.Match[str]) -> str:
        cid = m.group(1)
        hit = card_index.get(cid)
        if not hit:
            return m.group(0)
        title, rel_path = hit
        label = short_card_title(title) if compact else title
        return f"[{label}]({rel_path})"

    out = CARD_CODE_RE.sub(_repl, text)
    # Rewrite upstream uppercase root doc links to Quartz lowercase output filenames
    out = re.sub(r"\]\(STYLES\.md(#[^)]+)?\)", r"](styles.md\1)", out)
    out = re.sub(r"\]\(CHANGELOG\.md(#[^)]+)?\)", r"](changelog.md\1)", out)
    return out


def detect_git_release(src_root: Path) -> tuple[str | None, str | None]:
    """Read latest semver tag (vX.Y.Z) and latest commit date from upstream git repo."""
    latest_tag: str | None = None
    latest_date: str | None = None
    try:
        tags_out = subprocess.run(
            ["git", "-C", str(src_root), "tag", "--list", "v*"],
            text=True,
            capture_output=True,
            check=False,
        )
        if tags_out.returncode == 0:
            parsed: list[tuple[tuple[int, int, int], str]] = []
            for line in tags_out.stdout.splitlines():
                tag = line.strip()
                ver = _parse_semver(tag)
                if ver is not None:
                    parsed.append((ver, tag))
            if parsed:
                parsed.sort()
                latest_tag = parsed[-1][1]
        date_out = subprocess.run(
            ["git", "-C", str(src_root), "log", "-1", "--format=%cs"],
            text=True,
            capture_output=True,
            check=False,
        )
        if date_out.returncode == 0 and DATE_RE.match(date_out.stdout.strip()):
            latest_date = date_out.stdout.strip()
    except Exception:
        pass
    return latest_tag, latest_date


def parse_changelog_sections(changelog_text: str) -> list[dict[str, object]]:
    sections: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    for raw_line in changelog_text.splitlines():
        m_h = CHANGELOG_HEADING_RE.match(raw_line)
        if m_h:
            heading = m_h.group(1).strip()
            ver_token = heading.split("·", 1)[0].split("（", 1)[0].strip()
            ver_str = ver_token if (ver_token == "Unreleased" or _parse_semver(ver_token)) else ""
            m_d = DATE_RE.search(heading)
            current = {
                "raw_heading": heading,
                "version": ver_str,
                "date": m_d.group(1) if m_d else "",
                "bullets": [],
            }
            sections.append(current)
            continue
        if current is not None and raw_line.lstrip().startswith("- "):
            bullets = current["bullets"]
            assert isinstance(bullets, list)
            bullets.append(raw_line.lstrip()[2:].strip())
    return sections


def resolve_release_data(
    src_root: Path, total_cards: int
) -> tuple[dict[str, object], list[dict[str, object]]]:
    changelog_path = src_root / "CHANGELOG.md"
    changelog_text = changelog_path.read_text(encoding="utf-8") if changelog_path.exists() else ""
    sections = parse_changelog_sections(changelog_text)
    git_tag, git_date = detect_git_release(src_root)

    doc_versions: list[tuple[tuple[int, int, int], str]] = []
    for sec in sections:
        ver_str = str(sec["version"])
        ver_t = _parse_semver(ver_str)
        if ver_t is not None:
            doc_versions.append((ver_t, ver_str))
    doc_versions.sort()
    doc_latest_tag = doc_versions[-1][1] if doc_versions else None

    git_ver = _parse_semver(git_tag)
    doc_ver = _parse_semver(doc_latest_tag)
    if git_ver and (not doc_ver or git_ver >= doc_ver):
        display_version = git_tag or "v1.0.0"
    elif doc_latest_tag:
        display_version = doc_latest_tag
    else:
        display_version = "v1.0.0"

    has_unreleased = False
    resolved_sections: list[dict[str, object]] = []
    for idx, sec in enumerate(sections):
        ver_str = str(sec["version"])
        sec_date = str(sec["date"]) or (git_date or "")
        raw_heading = str(sec["raw_heading"])
        bullets = list(sec["bullets"])  # type: ignore[arg-type]

        if idx == 0 and ver_str == "Unreleased":
            if git_ver and (not doc_ver or git_ver > doc_ver):
                # Daily patch release already tagged this increment
                display_heading = f"{git_tag} · {sec_date}（{total_cards} 篇）" if sec_date else f"{git_tag}（{total_cards} 篇）"
                short_label = f"{git_tag} · {sec_date}" if sec_date else str(git_tag)
                ver_str = str(git_tag)
            else:
                has_unreleased = True
                display_heading = f"最新动态 · {sec_date}（{total_cards} 篇）" if sec_date else f"最新动态（{total_cards} 篇）"
                short_label = f"最新动态 · {sec_date}" if sec_date else "最新动态"
        else:
            display_heading = raw_heading
            short_label = f"{ver_str} · {sec_date}" if (ver_str and sec_date) else raw_heading

        resolved_sections.append(
            {
                "version": ver_str,
                "date": sec_date,
                "display_heading": display_heading,
                "short_label": short_label,
                "bullets": bullets,
            }
        )

    updated_date = (
        str(resolved_sections[0]["date"])
        if resolved_sections and resolved_sections[0]["date"]
        else (git_date or "")
    )
    release_info: dict[str, object] = {
        "version": display_version,
        "updatedDate": updated_date,
        "cardCount": total_cards,
        "hasUnreleased": has_unreleased,
    }
    return release_info, resolved_sections


def build_changelog_page(
    out_dir: Path,
    card_index: dict[str, tuple[str, str]],
    release_info: dict[str, object],
    sections: list[dict[str, object]],
) -> None:
    version = str(release_info["version"])
    updated_date = str(release_info["updatedDate"])
    total_cards = int(release_info["cardCount"])  # type: ignore[arg-type]
    meta_date = f" · 最近更新：**{updated_date}**" if updated_date else ""

    lines = [
        "---",
        'title: "更新日志"',
        f'description: "Quant Field Notes 版本演进与持续更新记录（当前 {version}，收录 {total_cards} 篇）：新增卡片、内容优化、合并去重与工具架构升级。"',
        "---",
        "",
        f"> 当前版本：**`{version}`** · 全库收录 **{total_cards} 篇**{meta_date}",
        ">",
        "> 这里只记录面向读者的精简版本动态：**新增了什么卡、优化了什么卡、合并了什么卡，以及架构与工具升级**。每张卡片均可鼠标悬停预览或点击直达；完整工程审计流水与发版记录见 [GitHub LOG.md](https://github.com/liuyejinghong/quant-field-notes/blob/main/LOG.md) 与 [GitHub Releases](https://github.com/liuyejinghong/quant-field-notes/releases)。",
        "",
    ]

    for sec in sections:
        lines.append(f"## {sec['display_heading']}")
        lines.append("")
        for bullet in sec["bullets"]:  # type: ignore[union-attr]
            lines.append(f"- {linkify_card_ids(str(bullet), card_index, compact=False)}")
        lines.append("")

    (out_dir / "changelog.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def build_homepage_updates_lines(
    release_info: dict[str, object],
    sections: list[dict[str, object]],
    card_index: dict[str, tuple[str, str]],
) -> list[str]:
    if not sections:
        return []
    version = str(release_info["version"])
    updated_date = str(release_info["updatedDate"])
    total_cards = int(release_info["cardCount"])  # type: ignore[arg-type]
    meta_text = f"{total_cards} 篇 · 更新于 {updated_date}" if updated_date else f"{total_cards} 篇"

    lines = [
        '<div class="qfn-updates-card">',
        '<div class="qfn-updates-head">',
        '<div class="qfn-updates-head-left">',
        '<svg class="qfn-updates-icon" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><path d="M3 3v5h5" /><path d="M12 7v5l3 2" /></svg>',
        '<span class="qfn-updates-title">最近更新</span>',
        f'<span class="qfn-updates-ver"><span class="qfn-updates-dot" aria-hidden="true"></span>{version}</span>',
        f'<span class="qfn-updates-meta">{meta_text}</span>',
        "</div>",
        '<div class="qfn-updates-head-right">',
        "",
        "[完整更新日志 →](changelog.md)",
        "",
        "</div>",
        "</div>",
        '<div class="qfn-updates-body">',
    ]

    # Show at most top 2 release groups and up to 4 concise bullet lines total
    remaining_bullets = 4
    for sec in sections[:2]:
        if remaining_bullets <= 0:
            break
        sec_bullets = list(sec["bullets"])[: min(2, remaining_bullets)]  # type: ignore[arg-type]
        if not sec_bullets:
            continue
        lines.append('<div class="qfn-updates-group">')
        lines.append(f'<div class="qfn-updates-group-label">{sec["short_label"]}</div>')
        lines.append("")
        for bullet in sec_bullets:
            lines.append(f"- {linkify_card_ids(str(bullet), card_index, compact=True)}")
        lines.append("")
        lines.append("</div>")
        remaining_bullets -= len(sec_bullets)

    lines.extend(["</div>", "</div>"])
    return lines


def write_release_meta_ts(meta_out: Path, release_info: dict[str, object]) -> None:
    content = "\n".join(
        [
            "// Auto-generated at build time by scripts/prepare_content.py",
            "export interface SiteReleaseMeta {",
            "  version: string",
            "  updatedDate: string",
            "  cardCount: number",
            "  hasUnreleased: boolean",
            "}",
            "",
            "export const SITE_RELEASE: SiteReleaseMeta = {",
            f'  version: {json.dumps(str(release_info["version"]), ensure_ascii=False)},',
            f'  updatedDate: {json.dumps(str(release_info["updatedDate"]), ensure_ascii=False)},',
            f'  cardCount: {int(release_info["cardCount"])},',
            f'  hasUnreleased: {"true" if release_info["hasUnreleased"] else "false"},',
            "}",
            "",
        ]
    )
    meta_out.parent.mkdir(parents=True, exist_ok=True)
    meta_out.write_text(content, encoding="utf-8")


def build_styles_page(src_root: Path, out_dir: Path) -> bool:
    styles_src = src_root / "STYLES.md"
    if not styles_src.exists():
        return False
    raw = styles_src.read_text(encoding="utf-8")
    body = re.sub(r"^\s*#\s+[^\n]+\n+", "", raw, count=1)
    # In Quartz content/, kb/01-... lives directly at 01-...
    body = re.sub(r"\]\(kb/", "](", body)
    content = (
        "---\n"
        'title: "量化流派与实战路线图"\n'
        'description: "按 9 大量化流派与实战路线（全栈系统工程、多因子 EMN、指标工具箱、统套事件、CTA 宏观、做市执行、期权波动率、加密与预测市场、固收利率）串联全库原子卡片的逻辑视图。"\n'
        "---\n\n"
        + body
    )
    (out_dir / "styles.md").write_text(content, encoding="utf-8")
    return True


def build_homepage(
    src_root: Path,
    out_dir: Path,
    card_index: dict[str, tuple[str, str]],
    release_info: dict[str, object],
    sections: list[dict[str, object]],
) -> None:
    total_cards = sum(
        1 for p in out_dir.rglob("*.md") if p.name not in {"index.md", "changelog.md", "styles.md"}
    )
    domain_rows: list[str] = []
    for dom, (zh, desc, _en) in DOMAIN_META.items():
        dom_dir = out_dir / dom
        cnt = sum(1 for p in dom_dir.rglob("*.md") if p.name != "index.md") if dom_dir.exists() else 0
        domain_rows.append(f"| [**{zh}**]({dom}/index.md) | {desc} | {cnt} 篇 |")

    updates_lines = build_homepage_updates_lines(release_info, sections, card_index)

    content = "\n".join(
        [
            "---",
            'title: "量化实战知识库"',
            f'description: "面向实战交易者与量化研究者的开源知识库：收录 {total_cards} 篇高密度深度文章，覆盖策略、回测验真、盘口微结构、风控与真实暴雷复盘，每篇均写清适用边界与失效方式。"',
            "---",
            "",
            "> **不卖课，不吹圣杯，先写清楚怎么会亏钱。**",
            ">",
            f"> 这里收录了 **{total_cards} 篇**经过去水提纯的量化实战笔记，涵盖从数理基础、指标因子、多资产策略到盘口执行、风控仓位与历史暴雷复盘的完整链路。每一篇都不只讲“原理怎么赚”，更重点写清**失效条件、反面证据与实盘暗坑**。",
            ">",
            "> 🤖 **想让你的 AI 编程/研究助手也拥有这套记忆？** 配套免费开放提供 **[AI Agent 外挂版（GitHub）](https://github.com/liuyejinghong/quant-field-notes)**，支持 Antigravity、Cursor、Codex、Pi 30 秒接入、按需检索不爆上下文。",
            "",
            *updates_lines,
            "",
            "---",
            "",
            "## 这座知识库有什么不一样？",
            "",
            "- **反自欺优先**：所有策略、指标与风控模型均标明证据来源（学术同行评审 / 实证复盘 / 从业者共识），并强制单列「失效方式与反面证据」，帮你第一时间识别重绘、未来函数与过拟合幻觉。",
            "- **全链路实盘视角**：不只是纸面公式，重点拆解回测引擎与实盘的真实落差——跳空穿价、挂单队列排队、逆向选择、手续费拖累、资金费率与极端行情下的相关性崩塌。",
            "- **网状互链，边读边跳**：正文中首次出现的专业术语（如 `GLFT`、`LVR`、`DSR`、`VPIN`、`UFR`）均可**鼠标悬停预览**或点击直达权威解释；右侧实时展示局部/全局知识图谱与反向引用，按 `Cmd / Ctrl + K` 可秒搜全站。",
            "",
            "---",
            "",
            "## 按你的问题，从这里开始读",
            "",
            "### 0. 刚接触量化与实盘交易？先读这组零门槛必看地图",
            "- [量化术语速查表（90+ 核心概念）](01-foundations/glossary.md) — 先统一语言：夏普、回撤、滑点、资金费率、Greeks 与微结构术语一站查清",
            "- [美股账户、结算、保证金与熔断制度实务](04-execution-microstructure/us-equities-account-margin-settlement-and-luld-rules.md) — T+1、2026 PDT 新规、组合保证金、LULD 熔断与 61 天洗售避坑",
            "- [期权实盘清算防坑](04-execution-microstructure/options-exercise-assignment-pin-risk-and-settlement.md) · [备兑看涨 / CSP / 车轮策略真相](02-strategies/options-volatility/covered-call-csp-wheel-and-collar-mechanics.md) — 先避开 17:30 断腿爆仓、除息提前指派与“收租”幻觉",
            "- [链上基础设施防坑手册](04-execution-microstructure/onchain-wallet-stablecoin-oracle-and-bridge-risks.md) — 授权钓鱼、稳定币脱锚/冻结、预言机、L2 排序器停机与跨链桥风险",
            "- [量化策略 7 步研究流水线（含选题排雷标尺）](08-agent-workflows/quant-research-pipeline.md) · [零到一交易系统装配蓝图](06-research-systems/zero-to-one-trading-system-blueprint.md)",
            "",
            "### 1. 担心自己的回测太好看不真实？先做避坑与体检",
            "- [12 个回测陷阱](03-backtesting-validation/twelve-backtest-pitfalls.md) — 90% 的“纸面高夏普、实盘第一周亏损”都踩中了这 12 个坑",
            "- [回测引擎真实度 6 大失真](03-backtesting-validation/backtest-engine-realism-pitfalls.md) — 跳空穿价、费率极性与滑点漏算如何把亏钱策略算成暴利",
            "- [六层反过拟合审计框架](03-backtesting-validation/overfitting-six-layer-audit.md) — 用 DSR、PBO、Hansen SPA 与跨品种零重调给策略测谎",
            "- [交易亏损病因体检（Trade Autopsy）](03-backtesting-validation/trade-loss-forensics.md) — 改策略之前，先分清亏损来自方向、止损插针还是摩擦磨损",
            "",
            "### 2. 想搞懂盘口微结构、被动挂单省费与做市逻辑",
            "- [Maker-First 被动限价执行与逆向选择](04-execution-microstructure/maker-first-and-adverse-selection.md) — 如何靠被动挂单省下实盘手续费，同时不被急行军甩下车",
            "- [个人小资金零费率高频做市](04-execution-microstructure/retail-zero-fee-market-making.md) — 拆解 USDC 零挂单费窗口、Lead-Lag 公允价、UFR 限频与容量天花板",
            "- [做市核心模型：Avellaneda-Stoikov 与 GLFT](04-execution-microstructure/avellaneda-stoikov-and-glft-mm.md) — 理解库存偏斜、保留价与动态价差的底层数学",
            "- [成交量分布 Volume Profile 与 Footprint 足迹图](09-indicators-factors/volume-profile-and-footprint-microstructure.md) — 区分原生逐笔订单流与图表近似估算的真假边界",
            "",
            "### 3. 看多了网红神指标与经典策略，想辨别真假边际",
            "- [核回归（Nadaraya-Watson）与 Lorentzian 指标陷阱](09-indicators-factors/kernel-regression-and-knn-indicators.md) — 揭秘高赞图表“AI 指标”重绘与样本内过拟合的数学真相",
            "- [ICT/SMC 量化形式化：FVG、订单块与 SMT 背离](09-indicators-factors/smart-money-concepts-fvg-ob.md) — 把主观盘面语言翻译成可证伪规则，看清视觉幸存者偏差",
            "- [John Ehlers 数字信号处理滤波体系](09-indicators-factors/ehlers-dsp-filters-and-cycles.md) — SuperSmoother、Roofing Filter 与 MAMA/FAMA 的因果降噪边界",
            "- [波动率管理组合](02-strategies/multi-asset/volatility-targeting.md) · [时间序列动量](02-strategies/multi-asset/time-series-momentum.md) · [资金费率与期现基差](02-strategies/crypto/funding-rate-basis.md)",
            "",
            "### 4. 以史为鉴：看看真实市场是怎么教做人的",
            "- [2018 波动率末日（Volmageddon / XIV 爆仓）](07-postmortems-cases/case-volmageddon-xiv-2018.md) — 做空波动率一夜归零的机械踩踏复盘",
            "- [加密 3·12 与 5·19 连环清算瀑布](07-postmortems-cases/case-crypto-312-and-519-cascades.md) — 流动性蒸发、交易所延迟与连环强平的尾部真相",
            "- [2024 日元套息交易踩踏](07-postmortems-cases/case-carry-trade-unwind-yen-2024.md) · [Knight Capital 45 分钟亏掉 4.4 亿美元](07-postmortems-cases/case-knight-capital-2012.md)",
            "",
            "### 5. 想从零搭建一套不重复造轮子的量化交易系统？",
            "- [零到一交易系统装配蓝图](06-research-systems/zero-to-one-trading-system-blueprint.md) — Reuse / Buy / Own 三分红线、四赛道最小栈与四阶段渐进交付硬门禁",
            "- [实盘 OMS 对账与恢复](06-research-systems/live-oms-reconciliation-and-recovery.md) — 基于 5 套开源实盘内核源码拆解未知回执、启动对账、保护单绑定与硬重启损失",
            "- [GitHub 量化开源生态全景](06-research-systems/open-source-quant-projects-landscape.md) — 按 7 个层级甄别真能打的开源轮子与高星避坑区",
            "- [AI 交易安全护栏原则](08-agent-workflows/agent-trading-safety-guardrails.md) · [量化策略 7 步研究流水线](08-agent-workflows/quant-research-pipeline.md)",
            "",
            "---",
            "",
            "## 九大知识主题导航（按研发职能层）",
            "",
            "> **双视图导航**：下表按**研发职能层**正交划分（适合写回测/风控/执行时按阶段精准查漏）；如果你想按**量化流派**从头到尾系统精读，请直接打开 **[🧭 量化流派与实战路线图（9 大路线）](styles.md)**：",
            "> [1. 全栈系统工程](styles.md#track-1-systems-engineering) · [2. 多因子 / EMN](styles.md#track-2-alpha-factors-emn) · [3. 指标与避雷](styles.md#track-3-indicators-technicals) · [4. 统套与事件驱动](styles.md#track-4-statarb-event-driven) · [5. CTA 与系统宏观](styles.md#track-5-cta-macro) · [6. 做市与最优执行](styles.md#track-6-market-making-execution) · [7. 期权与波动率](styles.md#track-7-options-volatility) · [8. 加密与预测市场](styles.md#track-8-crypto-defi-prediction) · [9. 固收与利率](styles.md#track-9-fixed-income-rates)",
            "",
            "| 主题版块 | 核心内容 | 收录 |",
            "| :--- | :--- | ---: |",
            *domain_rows,
            "",
            "---",
            "",
            "## 把这座知识库装进你的 AI 助手",
            "",
            "如果你日常使用 **Antigravity、Cursor、Codex、Pi** 等 AI 助手写策略或审回测，可以直接挂载本知识库的免费开放 Agent 版本——无需把几十万字硬塞进提示词，AI 会在遇到具体问题时毫秒级检索并只读取最相关的 1–3 篇卡片：",
            "",
            "- **👉 [AI Agent 外挂版 & 30 秒接入指南（GitHub: quant-field-notes）](https://github.com/liuyejinghong/quant-field-notes)** — 纯 Markdown 知识底座 + 零依赖双语检索 CLI + 可选本地语义检索（`tobi/qmd` / MCP）",
            "- **🧪 配套实战审计工具（[Field Lab](https://github.com/liuyejinghong/field-lab)）**：[overfit-guard](https://github.com/liuyejinghong/overfit-guard)（六层反过拟合测谎器） · [trade-autopsy](https://github.com/liuyejinghong/trade-autopsy)（交易亏损病因体检）",
            "- **🌐 QuantPort 公开产品生态**：本站为 **[QuantPort](https://quantport.cloud)** 免费开放量化研究资料库，配套跨资产 AI 看盘与图表研究工具 **[ChartLoom](https://chart.quantport.cloud)**（[在线体验](https://chart.quantport.cloud/demo)）。",
            "",
            "> **免费开放（默认 `MITNC-1.0 · Source-Available`，46 篇上游改编基础内容保留 `CC BY 4.0` 例外）、持续更新**：本站由 [quant-field-notes-web](https://github.com/liuyejinghong/quant-field-notes-web) 自动从主知识库同步构建。左侧目录或顶部搜索栏可随时探索全部主题。",
            "",
        ]
    )
    (out_dir / "index.md").write_text(content, encoding="utf-8")


def build_domain_indexes(out_dir: Path) -> None:
    for dom, (zh, desc, _en) in DOMAIN_META.items():
        dom_dir = out_dir / dom
        if not dom_dir.exists():
            continue
        cards = sorted(p for p in dom_dir.rglob("*.md") if p.name != "index.md")
        lines = [
            "---",
            f'title: "{zh}"',
            f'description: "{desc}"',
            "---",
            "",
            f"> {desc}本主题共收录 **{len(cards)}** 篇文章。",
            "",
            "| 文章 | 核心观点 |",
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

    # Also create clean Chinese folder index pages for 02-strategies subdomains
    strat_dir = out_dir / "02-strategies"
    for sub, (sub_zh, sub_desc) in STRATEGY_SUBDOMAIN_TITLES.items():
        sub_dir = strat_dir / sub
        if not sub_dir.exists():
            continue
        cards = sorted(p for p in sub_dir.glob("*.md") if p.name != "index.md")
        lines = [
            "---",
            f'title: "{sub_zh}"',
            f'description: "{sub_desc}"',
            "---",
            "",
            f"> {sub_desc}本分类共收录 **{len(cards)}** 篇策略拆解。",
            "",
            "| 策略 | 核心观点 |",
            "| :--- | :--- |",
        ]
        for c in cards:
            txt = c.read_text(encoding="utf-8")
            m_t = re.search(r'^title:\s*"?(.+?)"?$', txt, re.M)
            m_s = re.search(r'^summary:\s*"?(.+?)"?$', txt, re.M)
            title = m_t.group(1).strip() if m_t else c.stem
            summary = (m_s.group(1).strip() if m_s else "").replace("|", "\\|")
            lines.append(f"| [{title}]({c.name}) | {summary} |")
        (sub_dir / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_links(out_dir: Path) -> list[str]:
    broken: list[str] = []
    # Build exact-case set so case-insensitive macOS matches Linux CI strictly
    existing_exact = {f.resolve() for f in out_dir.rglob("*.md")}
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
                target = (p.parent / clean).resolve()
                if target not in existing_exact:
                    broken.append(f"{p.relative_to(out_dir)} -> {raw_t}")
    return broken


def verify_commonmark_bold(out_dir: Path) -> list[str]:
    issues: list[str] = []
    for p in sorted(out_dir.rglob("*.md")):
        txt = p.read_text(encoding="utf-8")
        in_code = False
        in_math = False
        for lineno, line in enumerate(txt.splitlines(), 1):
            st = line.strip()
            if st.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            if st.startswith("$$"):
                if st == "$$" or st.count("$$") == 1:
                    in_math = not in_math
                continue
            if in_math:
                continue
            for m in re.finditer(r"\*\*((?:[^*\n]|\*(?!\*))+?)\*\*", line):
                if line[: m.start()].count("`") % 2 == 1:
                    continue
                inner = m.group(1)
                if not inner or inner[0].isspace() or inner[-1].isspace():
                    continue
                before = line[m.start() - 1] if m.start() > 0 else " "
                after = line[m.end()] if m.end() < len(line) else " "
                b_cat = unicodedata.category(before)
                a_cat = unicodedata.category(after)
                s_cat = unicodedata.category(inner[0])
                e_cat = unicodedata.category(inner[-1])
                if e_cat.startswith(("P", "S")) and (not after.isspace() and not a_cat.startswith(("P", "S"))):
                    issues.append(f"{p.relative_to(out_dir)}:{lineno} close: **{inner}**{after}")
                if s_cat.startswith(("P", "S")) and (not before.isspace() and not b_cat.startswith(("P", "S"))):
                    issues.append(f"{p.relative_to(out_dir)}:{lineno} open: {before}**{inner}**")
    return issues


# Redirect slugs emitted via Quartz Plugin.AliasRedirects() for merged/renamed cards
CARD_ALIASES: dict[str, list[str]] = {
    "04-execution-microstructure/perp-funding-mark-algorithm-design-and-adl.md": [
        "04-execution-microstructure/perp-mechanics-mark-adl-margin",
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Path to upstream quant-field-notes repo")
    parser.add_argument("--out", required=True, help="Path to Quartz content/ output directory")
    parser.add_argument(
        "--meta-out",
        default=None,
        help="Optional path to write generated site.release.ts for TopBar version pill",
    )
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
        aliases = CARD_ALIASES.get(rel.as_posix())
        if aliases:
            txt = dst.read_text(encoding="utf-8")
            if txt.startswith("---\n") and "\n---\n" in txt:
                fm_b, b_txt = txt.split("\n---\n", 1)
                if not re.search(r"^aliases\s*:", fm_b, re.M):
                    alias_yaml = "aliases:\n" + "\n".join(f'  - "{a}"' for a in aliases)
                    dst.write_text(fm_b + "\n" + alias_yaml + "\n---\n" + b_txt, encoding="utf-8")
        copied += 1

    # 2. Strip duplicate H1 & apply Wikipedia-style first-occurrence concept auto-linking
    patterns = _compile_concept_patterns(out_dir)
    total_links = 0
    linked_cards = 0
    for md_file in sorted(out_dir.rglob("*.md")):
        if md_file.name == "glossary.md":
            # Only strip duplicate H1 on glossary
            txt = md_file.read_text(encoding="utf-8")
            if txt.startswith("---\n") and "\n---\n" in txt:
                fm_b, b_txt = txt.split("\n---\n", 1)
                b_txt = re.sub(r"^\s*#\s+[^\n]+\n+", "", b_txt, count=1)
                md_file.write_text(fm_b + "\n---\n" + b_txt, encoding="utf-8")
            continue
        n = autolink_card(md_file, patterns)
        if n > 0:
            total_links += n
            linked_cards += 1

    # 3. Generate changelog, style roadmap, root homepage, release metadata, and 9 domain index pages
    card_index = load_card_index(src_root)
    release_info, changelog_sections = resolve_release_data(src_root, copied)
    build_changelog_page(out_dir, card_index, release_info, changelog_sections)
    build_styles_page(src_root, out_dir)
    build_homepage(src_root, out_dir, card_index, release_info, changelog_sections)
    build_domain_indexes(out_dir)
    if args.meta_out:
        write_release_meta_ts(Path(args.meta_out).resolve(), release_info)

    # 4. Verify zero broken relative links & zero CommonMark bold flanking bugs
    broken = verify_links(out_dir)
    if broken:
        for b in broken[:20]:
            print(f"BROKEN LINK: {b}")
        raise SystemExit(f"Failed link verification ({len(broken)} broken links)")

    bold_bugs = verify_commonmark_bold(out_dir)
    if bold_bugs:
        for b in bold_bugs[:20]:
            print(f"COMMONMARK BOLD BUG: {b}")
        raise SystemExit(f"Failed CommonMark bold verification ({len(bold_bugs)} issues)")

    print(
        f"Prepared {copied} cards + 10 index pages + changelog ({release_info['version']}) in {out_dir} | "
        f"Auto-linked {total_links} first-occurrence concepts across {linked_cards} cards | "
        f"0 broken links | 0 CommonMark bold bugs."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
