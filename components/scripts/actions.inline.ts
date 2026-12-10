document.addEventListener("nav", () => {
  const buttons = document.querySelectorAll<HTMLButtonElement>(".qfn-copy-page-btn")
  for (const btn of buttons) {
    const onClick = async () => {
      const title =
        document.querySelector(".article-title")?.textContent?.trim() ||
        document.title ||
        "Quant Field Notes"
      const article = document.querySelector<HTMLElement>("article.popover-hint")
      const bodyText = article ? article.innerText.trim() : ""
      const payload = `# ${title}\n\nSource: ${window.location.href}\n\n${bodyText}`

      try {
        await navigator.clipboard.writeText(payload)
        const label = btn.querySelector<HTMLElement>(".qfn-copy-label")
        btn.classList.add("is-copied")
        if (label) label.textContent = "已复制"
        window.setTimeout(() => {
          btn.classList.remove("is-copied")
          if (label) label.textContent = "复制页面"
        }, 1800)
      } catch {
        const label = btn.querySelector<HTMLElement>(".qfn-copy-label")
        if (label) label.textContent = "复制失败"
        window.setTimeout(() => {
          if (label) label.textContent = "复制页面"
        }, 1800)
      }
    }

    btn.addEventListener("click", onClick)
    window.addCleanup(() => btn.removeEventListener("click", onClick))
  }
})
