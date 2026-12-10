const userPref = window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark"
let storedTheme: string | null = null
try {
  storedTheme = localStorage.getItem("theme")
} catch {
  // Ignore storage restrictions
}
document.documentElement.setAttribute("saved-theme", storedTheme ?? userPref)
