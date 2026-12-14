export interface NavLinkItem {
  label: string
  /** Target slug relative to site root ("" or "index" for homepage) */
  slug: string
  /** Prefix used to highlight active section in top pill navigation */
  matchPrefix?: string
}

export const SITE_META = {
  brandPrimary: "Quant",
  brandSecondary: "FieldNotes",
  tagline: "量化实战知识库",
  github: {
    owner: "liuyejinghong",
    repo: "quant-field-notes",
    url: "https://github.com/liuyejinghong/quant-field-notes",
    profileUrl: "https://github.com/liuyejinghong",
    webRepoUrl: "https://github.com/liuyejinghong/quant-field-notes-web",
    fieldLabUrl: "https://github.com/liuyejinghong/field-lab",
    branch: "main",
    label: "GitHub",
  },
  x: {
    handle: "ethan_fieldlab",
    displayName: "关注 X",
    url: "https://x.com/ethan_fieldlab",
  },
  navLinks: [
    { label: "总览", slug: "index", matchPrefix: "index" },
    { label: "流派地图", slug: "styles", matchPrefix: "styles" },
    { label: "策略库", slug: "02-strategies/index", matchPrefix: "02-strategies" },
    { label: "回测验真", slug: "03-backtesting-validation/index", matchPrefix: "03-backtesting-validation" },
    { label: "盘口执行", slug: "04-execution-microstructure/index", matchPrefix: "04-execution-microstructure" },
    { label: "指标因子", slug: "09-indicators-factors/index", matchPrefix: "09-indicators-factors" },
    { label: "暴雷复盘", slug: "07-postmortems-cases/index", matchPrefix: "07-postmortems-cases" },
  ] satisfies NavLinkItem[],
} as const
