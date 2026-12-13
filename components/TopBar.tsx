import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "../components/types"
import { FullSlug, pathToRoot, resolveRelative } from "../util/path"
import { SITE_META } from "../../site.meta"
import { SITE_RELEASE } from "../../site.release"
// @ts-ignore
import themeInitScript from "./scripts/theme-init.inline"
// @ts-ignore
import topbarScript from "./scripts/topbar.inline"

const TopBar: QuartzComponent = (props: QuartzComponentProps) => {
  const { fileData } = props
  const currentSlug = (fileData.slug ?? "index") as FullSlug
  const homeHref = pathToRoot(currentSlug)
  const changelogHref = resolveRelative(currentSlug, "changelog" as FullSlug)
  const isChangelog = currentSlug === "changelog"
  const releaseTitle = SITE_RELEASE.updatedDate
    ? `当前版本 ${SITE_RELEASE.version} · 更新于 ${SITE_RELEASE.updatedDate}（点击查看更新日志）`
    : `当前版本 ${SITE_RELEASE.version}（点击查看更新日志）`

  return (
    <div class="qfn-topbar" role="banner">
      <div class="qfn-topbar-inner">
        <div class="qfn-brand-group">
          <a class="qfn-brand" href={homeHref} aria-label="Quant Field Notes 首页">
            <span class="qfn-brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none">
                <rect
                  x="2.5"
                  y="2.5"
                  width="19"
                  height="19"
                  rx="5.5"
                  stroke="currentColor"
                  stroke-width="1.75"
                />
                <path
                  d="M7 14.5L10.3 11L13.1 13.4L17 8.8"
                  stroke="currentColor"
                  stroke-width="1.75"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
                <circle cx="17" cy="8.8" r="1.4" fill="currentColor" />
              </svg>
            </span>
            <span class="qfn-brand-text">
              <strong>{SITE_META.brandPrimary}</strong>
              <span>{SITE_META.brandSecondary}</span>
            </span>
          </a>

          <a
            class={`qfn-version-pill${isChangelog ? " is-active" : ""}`}
            href={changelogHref}
            data-match-prefix="changelog"
            aria-current={isChangelog ? "page" : undefined}
            aria-label={releaseTitle}
            title={releaseTitle}
          >
            <svg
              class="qfn-version-icon"
              viewBox="0 0 24 24"
              width="13"
              height="13"
              fill="none"
              stroke="currentColor"
              stroke-width="1.9"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
              <path d="M12 7v5l3 2" />
            </svg>
            <span class="qfn-version-tag">{SITE_RELEASE.version}</span>
            <span class="qfn-version-label">更新日志</span>
          </a>
        </div>

        <nav class="qfn-nav-pill" aria-label="主导航">
          {SITE_META.navLinks.map((item) => {
            const href =
              item.slug === "index"
                ? homeHref
                : resolveRelative(currentSlug, item.slug as FullSlug)
            const isActive =
              item.matchPrefix === "index"
                ? currentSlug === "index"
                : currentSlug === item.matchPrefix ||
                  currentSlug.startsWith(`${item.matchPrefix}/`)
            return (
              <a
                href={href}
                data-match-prefix={item.matchPrefix ?? item.slug}
                aria-current={isActive ? "page" : undefined}
                class={isActive ? "is-active" : undefined}
              >
                {item.label}
              </a>
            )
          })}
        </nav>

        <div class="qfn-topbar-actions">
          <a
            class="qfn-social-pill qfn-gh-pill"
            href={SITE_META.github.url}
            target="_blank"
            rel="noopener noreferrer"
            data-gh-repo={`${SITE_META.github.owner}/${SITE_META.github.repo}`}
            aria-label={`在 GitHub 查看 ${SITE_META.github.owner}/${SITE_META.github.repo} 并点亮 Star`}
            title={`GitHub 开源仓库 · ${SITE_META.github.owner}/${SITE_META.github.repo}`}
          >
            <svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true">
              <path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56 0-.28-.01-1.02-.02-2-3.2.7-3.87-1.54-3.87-1.54-.52-1.33-1.28-1.69-1.28-1.69-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.02 1.76 2.68 1.25 3.34.96.1-.74.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11.03 11.03 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.62 1.58.23 2.75.11 3.04.74.8 1.18 1.82 1.18 3.08 0 4.41-2.69 5.39-5.26 5.67.41.36.78 1.06.78 2.14 0 1.54-.01 2.79-.01 3.17 0 .31.21.67.8.56A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
            </svg>
            <span class="qfn-pill-label">{SITE_META.github.label}</span>
            <span class="qfn-gh-count" aria-label="GitHub Stars">
              Star
            </span>
          </a>

          <a
            class="qfn-social-pill qfn-x-pill"
            href={SITE_META.x.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`在 X 关注 @${SITE_META.x.handle}`}
            title={`在 X (Twitter) 关注 @${SITE_META.x.handle}`}
          >
            <svg viewBox="0 0 24 24" width="13" height="13" fill="currentColor" aria-hidden="true">
              <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
            </svg>
            <span class="qfn-pill-label">{SITE_META.x.displayName}</span>
          </a>

          <button
            type="button"
            class="qfn-theme-slot qfn-theme-toggle"
            aria-label="切换浅色或深色模式"
            title="切换浅色 / 深色模式"
          >
            <svg
              class="qfn-icon-sun"
              viewBox="0 0 24 24"
              width="16"
              height="16"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2.5v2" />
              <path d="M12 19.5v2" />
              <path d="M4.93 4.93l1.41 1.41" />
              <path d="M17.66 17.66l1.41 1.41" />
              <path d="M2.5 12h2" />
              <path d="M19.5 12h2" />
              <path d="M6.34 17.66l-1.41 1.41" />
              <path d="M19.07 4.93l-1.41 1.41" />
            </svg>
            <svg
              class="qfn-icon-moon"
              viewBox="0 0 24 24"
              width="15"
              height="15"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M20.354 15.354A9 9 0 0 1 8.646 3.646 9.003 9.003 0 0 0 12 21a9.003 9.003 0 0 0 8.354-5.646Z" />
            </svg>
          </button>
        </div>
      </div>

      <span class="qfn-rail-node qfn-rail-node-left" aria-hidden="true" />
      <span class="qfn-rail-node qfn-rail-node-right" aria-hidden="true" />
    </div>
  )
}

TopBar.beforeDOMLoaded = themeInitScript
TopBar.afterDOMLoaded = topbarScript

export default (() => TopBar) satisfies QuartzComponentConstructor
