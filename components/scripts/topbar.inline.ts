const STAR_CACHE_PREFIX = "qfn:gh-stars:"
const STAR_CACHE_TTL_MS = 15 * 60 * 1000
const THEME_SWEEP_MS = 680
const THEME_SWEEP_EASING = "cubic-bezier(0.22, 1, 0.36, 1)"

type ThemeMode = "light" | "dark"

function formatCompactCount(n: number): string {
  if (n >= 1000) {
    const k = n / 1000
    return `${k >= 10 ? k.toFixed(0) : k.toFixed(1)}k`
  }
  return String(n)
}

function syncActiveTopNav() {
  const slug = document.body.getAttribute("data-slug") || "index"
  const links = document.querySelectorAll<HTMLAnchorElement>(".qfn-nav-pill a[data-match-prefix]")
  for (const link of links) {
    const prefix = link.getAttribute("data-match-prefix") || ""
    const isActive =
      prefix === "index"
        ? slug === "index" || slug === ""
        : slug === prefix || slug.startsWith(`${prefix}/`)
    if (isActive) {
      link.setAttribute("aria-current", "page")
      link.classList.add("is-active")
    } else {
      link.removeAttribute("aria-current")
      link.classList.remove("is-active")
    }
  }
}

function applyTheme(theme: ThemeMode, persist = true) {
  document.documentElement.setAttribute("saved-theme", theme)
  if (persist) {
    try {
      localStorage.setItem("theme", theme)
    } catch {
      // Ignore storage errors
    }
  }
  const event = new CustomEvent("themechange", { detail: { theme } })
  document.dispatchEvent(event)
}

let themeTransitionBusy = false

function toggleThemeWithLiquidSweep(trigger: HTMLElement, ev?: MouseEvent) {
  if (themeTransitionBusy) return
  const current =
    document.documentElement.getAttribute("saved-theme") === "dark" ? "dark" : "light"
  const next: ThemeMode = current === "dark" ? "light" : "dark"

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches
  const startVT = (
    document as Document & {
      startViewTransition?: (cb: () => void) => {
        ready: Promise<void>
        finished: Promise<void>
      }
    }
  ).startViewTransition

  if (reducedMotion || typeof startVT !== "function") {
    applyTheme(next)
    return
  }

  const rect = trigger.getBoundingClientRect()
  const hasPointerCoords = ev && ev.clientX > 0 && ev.clientY > 0
  const x = hasPointerCoords ? ev.clientX : rect.left + rect.width / 2
  const y = hasPointerCoords ? ev.clientY : rect.top + rect.height / 2
  const maxRadius = Math.hypot(
    Math.max(x, window.innerWidth - x),
    Math.max(y, window.innerHeight - y),
  )

  themeTransitionBusy = true
  const root = document.documentElement
  const vw = window.innerWidth
  const vh = window.innerHeight
  const xPct = ((x / vw) * 100).toFixed(4)
  const yPct = ((y / vh) * 100).toFixed(4)
  const refLen = Math.hypot(vw, vh) / Math.SQRT2
  const rPct = ((maxRadius / refLen) * 100).toFixed(4)

  root.setAttribute("data-theme-transition", next)

  const ring = document.createElement("div")
  ring.className = `qfn-theme-wave qfn-theme-wave--${next}`
  ring.setAttribute("aria-hidden", "true")
  ring.style.left = `${x - maxRadius}px`
  ring.style.top = `${y - maxRadius}px`
  ring.style.width = `${maxRadius * 2}px`
  ring.style.height = `${maxRadius * 2}px`

  const transition = startVT.call(document, () => {
    applyTheme(next)
    document.body.appendChild(ring)
  })

  transition.ready
    .then(() => {
      root.animate(
        {
          clipPath: [
            `circle(0% at ${xPct}% ${yPct}%)`,
            `circle(${rPct}% at ${xPct}% ${yPct}%)`,
          ],
        },
        {
          duration: THEME_SWEEP_MS,
          easing: THEME_SWEEP_EASING,
          pseudoElement: "::view-transition-new(root)",
        },
      )

      root.animate(
        [
          { transform: "scale(0.01)", opacity: 0.96 },
          { transform: "scale(0.55)", opacity: 0.78, offset: 0.55 },
          { transform: "scale(1.02)", opacity: 0 },
        ],
        {
          duration: THEME_SWEEP_MS,
          easing: THEME_SWEEP_EASING,
          pseudoElement: "::view-transition-new(qfn-wave)",
        },
      )
    })
    .catch(() => {
      // Fallback already applied inside startViewTransition callback
    })

  transition.finished
    .catch(() => {})
    .finally(() => {
      ring.remove()
      root.removeAttribute("data-theme-transition")
      themeTransitionBusy = false
    })
}

async function hydrateGitHubStars() {
  const badges = document.querySelectorAll<HTMLElement>("[data-gh-repo]")
  for (const badge of badges) {
    const repo = badge.getAttribute("data-gh-repo")
    const countEl = badge.querySelector<HTMLElement>(".qfn-gh-count")
    if (!repo || !countEl) continue

    const cacheKey = `${STAR_CACHE_PREFIX}${repo}`
    try {
      const raw = sessionStorage.getItem(cacheKey)
      if (raw) {
        const parsed = JSON.parse(raw) as { stars?: number; ts?: number }
        if (
          typeof parsed.stars === "number" &&
          typeof parsed.ts === "number" &&
          Date.now() - parsed.ts < STAR_CACHE_TTL_MS
        ) {
          if (parsed.stars > 0) {
            countEl.textContent = formatCompactCount(parsed.stars)
            countEl.classList.add("is-loaded")
          }
          continue
        }
      }
    } catch {
      // Ignore storage errors (private browsing, quota)
    }

    try {
      const res = await fetch(`https://api.github.com/repos/${repo}`, {
        headers: { Accept: "application/vnd.github+json" },
      })
      if (!res.ok) continue
      const data = (await res.json()) as { stargazers_count?: number }
      if (typeof data.stargazers_count === "number") {
        if (data.stargazers_count > 0) {
          countEl.textContent = formatCompactCount(data.stargazers_count)
          countEl.classList.add("is-loaded")
        }
        try {
          sessionStorage.setItem(
            cacheKey,
            JSON.stringify({ stars: data.stargazers_count, ts: Date.now() }),
          )
        } catch {
          // Ignore storage errors
        }
      }
    } catch {
      // Offline or rate-limited: keep fallback label silently
    }
  }
}

document.addEventListener("nav", () => {
  syncActiveTopNav()
  void hydrateGitHubStars()

  const themeButtons = document.querySelectorAll<HTMLButtonElement>(".qfn-theme-toggle")
  for (const btn of themeButtons) {
    const onClick = (ev: MouseEvent) => toggleThemeWithLiquidSweep(btn, ev)
    btn.addEventListener("click", onClick)
    window.addCleanup(() => btn.removeEventListener("click", onClick))
  }

  const colorSchemeMQ = window.matchMedia("(prefers-color-scheme: dark)")
  const onSystemThemeChange = (e: MediaQueryListEvent) => {
    applyTheme(e.matches ? "dark" : "light", false)
  }
  colorSchemeMQ.addEventListener("change", onSystemThemeChange)
  window.addCleanup(() => colorSchemeMQ.removeEventListener("change", onSystemThemeChange))
})
