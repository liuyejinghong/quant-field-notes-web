import { QuartzConfig } from "./quartz/cfg"
import * as Plugin from "./quartz/plugins"

const umamiWebsiteId = process.env.UMAMI_WEBSITE_ID?.trim()

const config: QuartzConfig = {
  configuration: {
    pageTitle: "Quant Field Notes",
    pageTitleSuffix: " | Quant Field Notes",
    enableSPA: true,
    enablePopovers: true,
    analytics: umamiWebsiteId
      ? {
          provider: "umami",
          websiteId: umamiWebsiteId,
          host: "https://cloud.umami.is",
        }
      : null,
    locale: "zh-CN",
    baseUrl: "liuyejinghong.github.io/quant-field-notes-web",
    ignorePatterns: ["private", "templates", ".obsidian"],
    defaultDateType: "modified",
    theme: {
      fontOrigin: "googleFonts",
      cdnCaching: true,
      typography: {
        header: "Inter",
        body: "Inter",
        code: "JetBrains Mono",
      },
      colors: {
        lightMode: {
          light: "#ffffff",
          lightgray: "#e6e6e9",
          gray: "#6e6e73",
          darkgray: "#27272a",
          dark: "#09090b",
          secondary: "#0066cc",
          tertiary: "#09090b",
          highlight: "rgba(0, 102, 204, 0.08)",
          textHighlight: "#fef08a88",
        },
        darkMode: {
          light: "#09090b",
          lightgray: "#232329",
          gray: "#98989f",
          darkgray: "#d4d4d8",
          dark: "#fafafa",
          secondary: "#4da3ff",
          tertiary: "#fafafa",
          highlight: "rgba(77, 163, 255, 0.13)",
          textHighlight: "#eab30855",
        },
      },
    },
  },
  plugins: {
    transformers: [
      Plugin.FrontMatter(),
      Plugin.CreatedModifiedDate({
        priority: ["frontmatter", "filesystem"],
      }),
      Plugin.SyntaxHighlighting({
        theme: {
          light: "github-light",
          dark: "github-dark",
        },
        keepBackground: false,
      }),
      Plugin.ObsidianFlavoredMarkdown({ enableInHtmlEmbed: false }),
      Plugin.GitHubFlavoredMarkdown(),
      Plugin.TableOfContents(),
      Plugin.CrawlLinks({ markdownLinkResolution: "relative", prettyLinks: false }),
      Plugin.Description(),
      Plugin.Latex({ renderEngine: "katex" }),
    ],
    filters: [Plugin.RemoveDrafts()],
    emitters: [
      Plugin.AliasRedirects(),
      Plugin.ComponentResources(),
      Plugin.ContentPage(),
      Plugin.FolderPage(),
      Plugin.TagPage(),
      Plugin.ContentIndex({
        enableSiteMap: true,
        enableRSS: true,
      }),
      Plugin.Assets(),
      Plugin.Static(),
      Plugin.Favicon(),
      Plugin.NotFoundPage(),
    ],
  },
}

export default config
