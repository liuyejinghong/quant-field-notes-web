#!/usr/bin/env python3
"""Apply idempotent UX fixes to cloned Quartz v4 scripts before building.

Fixes:
1. Global Graph modal auto-closes synchronously before SPA navigation when a node is clicked.
2. Global Graph (485+ nodes) raises label fade-in zoom threshold and performs screen-space
   bounding-box overlap culling so labels never turn into an unreadable pile when zoomed in.
3. Search eliminates stale previews and async race conditions (searchSeq / previewSeq guards,
   immediate preview clear on new input, direct Enter navigation, duplicate click handler removal).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


def replace_exact(content: str, old: str, new: str, label: str, done_marker: str | None = None) -> str:
    marker = done_marker if done_marker is not None else new
    if marker in content:
        print(f"SKIP (already patched): {label}")
        return content
    count = content.count(old)
    if count != 1:
        raise RuntimeError(f"Patch {label!r} expected 1 match, found {count}")
    print(f"PATCHED: {label}")
    return content.replace(old, new, 1)


def patch_graph(path: Path) -> None:
    text = path.read_text(encoding="utf-8")

    # 1. Helper to close global graph modal before navigating & capture global flag
    text = replace_exact(
        text,
        """  const slug = simplifySlug(fullSlug)
  const visited = getVisited()
  removeAllChildren(graph)""",
        """  const slug = simplifySlug(fullSlug)
  const isGlobalGraph = graph.classList.contains("global-graph-container")
  const closeGlobalGraphOverlay = () => {
    document.querySelectorAll<HTMLElement>(".global-graph-outer.active").forEach((el) => {
      el.classList.remove("active")
      const sb = el.closest(".sidebar") as HTMLElement | null
      if (sb) sb.style.zIndex = ""
    })
  }
  const visited = getVisited()
  removeAllChildren(graph)""",
        "graph: init close helper",
    )

    # 2. Close global graph on drag-click navigation
    text = replace_exact(
        text,
        """            const node = graphData.nodes.find((n) => n.id === event.subject.id) as NodeData
            const targ = resolveRelative(fullSlug, node.id)
            window.spaNavigate(new URL(targ, window.location.toString()))""",
        """            const node = graphData.nodes.find((n) => n.id === event.subject.id) as NodeData
            const targ = resolveRelative(fullSlug, node.id)
            closeGlobalGraphOverlay()
            window.spaNavigate(new URL(targ, window.location.toString()))""",
        "graph: close on drag-click navigate",
    )

    # 3. Close global graph on plain click navigation
    text = replace_exact(
        text,
        """      node.gfx.on("click", () => {
        const targ = resolveRelative(fullSlug, node.simulationData.id)
        window.spaNavigate(new URL(targ, window.location.toString()))
      })""",
        """      node.gfx.on("click", () => {
        const targ = resolveRelative(fullSlug, node.simulationData.id)
        closeGlobalGraphOverlay()
        window.spaNavigate(new URL(targ, window.location.toString()))
      })""",
        "graph: close on click navigate",
    )

    # 4. Also call cleanup inside navigate-triggered global close via active check in animate loop
    text = replace_exact(
        text,
        """          // zoom adjusts opacity of labels too
          const scale = transform.k * opacityScale
          let scaleOpacity = Math.max((scale - 1) / 3.75, 0)
          const activeNodes = nodeRenderData.filter((n) => n.active).flatMap((n) => n.label)

          for (const label of labelsContainer.children) {
            if (!activeNodes.includes(label)) {
              label.alpha = scaleOpacity
            }
          }""",
        """          // zoom adjusts opacity of labels with higher threshold + overlap culling for global graph
          const zoomEff = transform.k * opacityScale
          const activeNodes = new Set(nodeRenderData.filter((n) => n.active).map((n) => n.label))
          if (isGlobalGraph) {
            const scaleOpacity = Math.min(1, Math.max((zoomEff - 2.2) / 1.4, 0))
            if (scaleOpacity <= 0.01) {
              for (const n of nodeRenderData) {
                if (!activeNodes.has(n.label)) n.label.alpha = 0
              }
            } else {
              const placed: Array<[number, number, number, number]> = []
              for (const n of nodeRenderData) {
                const lbl = n.label
                if (activeNodes.has(lbl)) {
                  const px = (lbl.x * transform.k) + transform.x
                  const py = (lbl.y * transform.k) + transform.y
                  const halfW = Math.min(lbl.width * transform.k * 0.55, 110)
                  const h = Math.max(lbl.height * transform.k, 14)
                  placed.push([px - halfW, py - h, px + halfW, py + 4])
                }
              }
              const ordered = [...nodeRenderData].sort((a, b) => {
                const da = graphData.links.filter((l) => l.source.id === a.simulationData.id || l.target.id === a.simulationData.id).length
                const db = graphData.links.filter((l) => l.source.id === b.simulationData.id || l.target.id === b.simulationData.id).length
                return db - da
              })
              for (const n of ordered) {
                const lbl = n.label
                if (activeNodes.has(lbl)) continue
                const px = (lbl.x * transform.k) + transform.x
                const py = (lbl.y * transform.k) + transform.y
                const halfW = Math.min(Math.max(lbl.width * transform.k * 0.55, 28), 110)
                const h = Math.max(lbl.height * transform.k, 14)
                const box: [number, number, number, number] = [px - halfW, py - h - 4, px + halfW, py + 4]
                const overlaps = placed.some(
                  (p) => !(box[2] < p[0] || box[0] > p[2] || box[3] < p[1] || box[1] > p[3]),
                )
                if (overlaps) {
                  lbl.alpha = 0
                } else {
                  lbl.alpha = scaleOpacity
                  placed.push(box)
                }
              }
            }
          } else {
            const scaleOpacity = Math.max((zoomEff - 1) / 3.75, 0)
            for (const label of labelsContainer.children) {
              if (!activeNodes.has(label)) {
                label.alpha = scaleOpacity
              }
            }
          }""",
        "graph: zoom threshold and collision culling",
    )

    path.write_text(text, encoding="utf-8")


def patch_search(path: Path) -> None:
    text = path.read_text(encoding="utf-8")

    # 1. Sequence counters to drop stale async search & preview results
    text = replace_exact(
        text,
        """  let currentHover: HTMLInputElement | null = null""",
        """  let currentHover: HTMLInputElement | null = null
  let searchSeq = 0
  let previewSeq = 0""",
        "search: add sequence counters",
    )

    # 2. Invalidate in-flight search/preview when hiding search
    text = replace_exact(
        text,
        """  function hideSearch() {
    container.classList.remove("active")""",
        """  function hideSearch() {
    searchSeq++
    previewSeq++
    currentHover = null
    container.classList.remove("active")""",
        "search: invalidate seq on hide",
    )

    # 3. Direct Enter navigation without stale async await displayPreview
    text = replace_exact(
        text,
        """      if (results.contains(document.activeElement)) {
        const active = document.activeElement as HTMLInputElement
        if (active.classList.contains("no-match")) return
        await displayPreview(active)
        active.click()
      } else {
        const anchor = document.getElementsByClassName("result-card")[0] as HTMLInputElement | null
        if (!anchor || anchor.classList.contains("no-match")) return
        await displayPreview(anchor)
        anchor.click()
      }""",
        """      if (results.contains(document.activeElement)) {
        const active = document.activeElement as HTMLInputElement
        if (active.classList.contains("no-match")) return
        active.click()
      } else {
        const anchor = results.querySelector(".result-card") as HTMLInputElement | null
        if (!anchor || anchor.classList.contains("no-match")) return
        anchor.click()
      }""",
        "search: direct Enter navigation",
    )

    # 4. Remove duplicate click handler in resultToHTML
    text = replace_exact(
        text,
        """    itemTile.addEventListener("click", (event) => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
      hideSearch()
    })

    const handler = (event: MouseEvent) => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
      hideSearch()
    }""",
        """    // deduped click handler
    const handler = (event: MouseEvent) => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
      hideSearch()
    }""",
        "search: deduplicate click handler",
    )

    # 5. Guard displayPreview against stale async fetches & clear when no match
    text = replace_exact(
        text,
        """  async function displayPreview(el: HTMLElement | null) {
    if (!searchLayout || !enablePreview || !el || !preview) return
    const slug = el.id as FullSlug
    const innerDiv = await fetchContent(slug).then((contents) =>
      contents.flatMap((el) => [...highlightHTML(currentSearchTerm, el as HTMLElement).children]),
    )
    previewInner = document.createElement("div")
    previewInner.classList.add("preview-inner")
    previewInner.append(...innerDiv)
    preview.replaceChildren(previewInner)

    // scroll to longest
    const highlights = [...preview.getElementsByClassName("highlight")].sort(
      (a, b) => b.innerHTML.length - a.innerHTML.length,
    )
    highlights[0]?.scrollIntoView({ block: "start" })
  }""",
        """  async function displayPreview(el: HTMLElement | null) {
    if (!searchLayout || !enablePreview || !preview) return
    if (!el || el.classList.contains("no-match") || !el.id) {
      previewSeq++
      removeAllChildren(preview)
      return
    }
    const myPreviewSeq = ++previewSeq
    const slug = el.id as FullSlug
    const termSnapshot = currentSearchTerm
    const contents = await fetchContent(slug)
    if (myPreviewSeq !== previewSeq || !container.classList.contains("active")) return
    const innerDiv = contents.flatMap((node) => [
      ...highlightHTML(termSnapshot, node as HTMLElement).children,
    ])
    if (myPreviewSeq !== previewSeq || !container.classList.contains("active")) return
    previewInner = document.createElement("div")
    previewInner.classList.add("preview-inner")
    previewInner.append(...innerDiv)
    preview.replaceChildren(previewInner)

    // scroll to longest
    const highlights = [...preview.getElementsByClassName("highlight")].sort(
      (a, b) => b.innerHTML.length - a.innerHTML.length,
    )
    highlights[0]?.scrollIntoView({ block: "start" })
  }""",
        "search: guard displayPreview with previewSeq",
    )

    # 6. Clear preview immediately on new input and drop out-of-order search results
    text = replace_exact(
        text,
        """  async function onType(e: HTMLElementEventMap["input"]) {
    if (!searchLayout || !index) return
    currentSearchTerm = (e.target as HTMLInputElement).value
    searchLayout.classList.toggle("display-results", currentSearchTerm !== "")
    searchType = currentSearchTerm.startsWith("#") ? "tags" : "basic\"""",
        """  async function onType(e: HTMLElementEventMap["input"]) {
    if (!searchLayout || !index) return
    const mySearchSeq = ++searchSeq
    previewSeq++
    if (preview) removeAllChildren(preview)
    const rawTerm = (e.target as HTMLInputElement).value
    currentSearchTerm = rawTerm
    searchLayout.classList.toggle("display-results", rawTerm !== "")
    if (rawTerm.trim() === "") {
      currentHover = null
      removeAllChildren(results)
      return
    }
    searchType = currentSearchTerm.startsWith("#") ? "tags" : "basic\"""",
        "search: clear preview and guard onType start",
    )

    text = replace_exact(
        text,
        """    const finalResults = [...allIds].map((id) => formatForDisplay(currentSearchTerm, id))
    await displayResults(finalResults)""",
        """    if (mySearchSeq !== searchSeq || !container.classList.contains("active")) return
    const finalResults = [...allIds].map((id) => formatForDisplay(currentSearchTerm, id))
    await displayResults(finalResults)""",
        "search: drop stale async search results",
    )

    path.write_text(text, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quartz", default="_quartz", help="Path to cloned Quartz directory")
    args = ap.parse_args()
    q = Path(args.quartz)
    graph_script = q / "quartz" / "components" / "scripts" / "graph.inline.ts"
    search_script = q / "quartz" / "components" / "scripts" / "search.inline.ts"
    patch_graph(graph_script)
    patch_search(search_script)
    print("All Quartz UX patches applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
