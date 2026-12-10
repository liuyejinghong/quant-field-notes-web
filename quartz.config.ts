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
          light: "#fafaf9",
          lightgray: "#e7e5e4",
          gray: "#a8a29e",
          darkgray: "#44403c",
          dark: "#1c1917",
          secondary: "#0f4c81",
          tertiary: "#0d9488",
          highlight: "rgba(15, 76, 129, 0.10)",
          textHighlight: "#fef08a88",
        },
        darkMode: {
          light: "#0f1115",
          lightgray: "#262932",
          gray: "#717684",
          darkgray: "#d4d7df",
          dark: "#f3f4f6",
          secondary: "#60a5fa",
          tertiary: "#2dd4bf",
          highlight: "rgba(96, 165, 250, 0.14)",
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
      Plugin.CrawlLinks({ markdownLinkResolution: "relative" }),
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
