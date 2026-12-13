import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "../components/types"
import { SITE_META } from "../../site.meta"
// @ts-ignore
import actionsScript from "./scripts/actions.inline"

function buildSourceUrl(slug: string | undefined): string {
  const base = `${SITE_META.github.url}/blob/${SITE_META.github.branch}`
  if (!slug || slug === "index") {
    return `${SITE_META.github.url}#readme`
  }
  if (slug === "changelog") {
    return `${base}/CHANGELOG.md`
  }
  if (slug.endsWith("/index")) {
    const dir = slug.slice(0, -"/index".length)
    return `${SITE_META.github.url}/tree/${SITE_META.github.branch}/kb/${dir}`
  }
  return `${base}/kb/${slug}.md`
}

const ArticleActions: QuartzComponent = ({ fileData }: QuartzComponentProps) => {
  const slug = fileData.slug
  const sourceUrl = buildSourceUrl(slug)
  const isHome = !slug || slug === "index"
  const isChangelog = slug === "changelog"

  return (
    <div class="qfn-article-actions" role="group" aria-label="页面快捷操作">
      <button type="button" class="qfn-action-chip qfn-copy-page-btn">
        <svg
          class="qfn-icon-copy"
          viewBox="0 0 24 24"
          width="14"
          height="14"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <rect x="9" y="9" width="13" height="13" rx="2.5" />
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
        </svg>
        <svg
          class="qfn-icon-check"
          viewBox="0 0 24 24"
          width="14"
          height="14"
          fill="none"
          stroke="currentColor"
          stroke-width="2.1"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <polyline points="20 6 9 17 4 12" />
        </svg>
        <span class="qfn-copy-label">复制页面</span>
      </button>

      <a
        class="qfn-action-chip"
        href={sourceUrl}
        target="_blank"
        rel="noopener noreferrer"
      >
        <svg
          viewBox="0 0 24 24"
          width="14"
          height="14"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
          <line x1="8" y1="13" x2="16" y2="13" />
          <line x1="8" y1="17" x2="13" y2="17" />
        </svg>
        <span>{isHome ? "AI Agent 开源仓库" : isChangelog ? "CHANGELOG 源码" : "Markdown 源码"}</span>
      </a>
    </div>
  )
}

ArticleActions.afterDOMLoaded = actionsScript

export default (() => ArticleActions) satisfies QuartzComponentConstructor
