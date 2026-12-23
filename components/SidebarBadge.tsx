import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "../components/types"
import { SITE_META } from "../../site.meta"

const SidebarBadge: QuartzComponent = ({ allFiles }: QuartzComponentProps) => {
  const cardCount = allFiles.filter(
    (f) =>
      f.slug &&
      f.slug !== "index" &&
      f.slug !== "changelog" &&
      f.slug !== "styles" &&
      !f.slug.endsWith("/index"),
  ).length

  return (
    <a
      class="qfn-sidebar-badge desktop-only"
      href={SITE_META.github.url}
      target="_blank"
      rel="noopener noreferrer"
      title="安装 AI Agent 外挂版（Antigravity / Cursor / Codex / Pi）"
    >
      <span class="qfn-badge-dot" aria-hidden="true" />
      <span class="qfn-badge-title">AI Agent 外挂版</span>
      <span class="qfn-badge-meta">{cardCount} 篇</span>
      <svg
        viewBox="0 0 24 24"
        width="13"
        height="13"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <polyline points="9 18 15 12 9 6" />
      </svg>
    </a>
  )
}

export default (() => SidebarBadge) satisfies QuartzComponentConstructor
