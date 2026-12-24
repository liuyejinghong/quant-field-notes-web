import { PageLayout, SharedLayout } from "./quartz/cfg"
import * as Component from "./quartz/components"
import TopBar from "./quartz/custom-components/TopBar"
import ArticleActions from "./quartz/custom-components/ArticleActions"
import SidebarBadge from "./quartz/custom-components/SidebarBadge"
import { SITE_META } from "./site.meta"

export const sharedPageComponents: SharedLayout = {
  head: Component.Head(),
  header: [TopBar()],
  afterBody: [],
  footer: Component.Footer({
    links: {
      "QuantPort 官网": "https://quantport.cloud",
      "ChartLoom": "https://chart.quantport.cloud",
      "GitHub (quant-field-notes)": SITE_META.github.url,
      "X (Twitter)": SITE_META.x.url,
      "Field Lab 审计工具": SITE_META.github.fieldLabUrl,
      "网页站源码": SITE_META.github.webRepoUrl,
    },
  }),
}

export const defaultContentPageLayout: PageLayout = {
  beforeBody: [
    Component.ConditionalRender({
      component: Component.Breadcrumbs(),
      condition: (page) => page.fileData.slug !== "index",
    }),
    Component.ArticleTitle(),
    Component.ContentMeta(),
    ArticleActions(),
    Component.TagList(),
  ],
  left: [
    Component.Search(),
    Component.Explorer({
      title: "知识主题导航",
      folderDefaultState: "collapsed",
      folderClickBehavior: "link",
      filterFn: (node) => node.slugSegment !== "tags" && node.slugSegment !== "changelog",
      sortFn: (a, b) => {
        if (a.isFolder && b.isFolder) {
          return a.slugSegment.localeCompare(b.slugSegment, undefined, {
            numeric: true,
            sensitivity: "base",
          })
        }
        if (!a.isFolder && !b.isFolder) {
          return a.displayName.localeCompare(b.displayName, "zh-CN", {
            numeric: true,
            sensitivity: "base",
          })
        }
        return a.isFolder ? -1 : 1
      },
    }),
    SidebarBadge(),
  ],
  right: [
    Component.DesktopOnly(Component.TableOfContents()),
    Component.Graph({
      localGraph: {
        drag: true,
        zoom: true,
        depth: 1,
        scale: 1.15,
        repelForce: 0.6,
        centerForce: 0.3,
        linkDistance: 35,
        fontSize: 0.65,
        opacityScale: 1,
        showTags: false,
      },
      globalGraph: {
        drag: true,
        zoom: true,
        depth: -1,
        scale: 0.85,
        repelForce: 0.9,
        centerForce: 0.2,
        linkDistance: 46,
        fontSize: 0.5,
        opacityScale: 1,
        showTags: false,
      },
    }),
    Component.Backlinks(),
  ],
}

export const defaultListPageLayout: PageLayout = {
  beforeBody: [
    Component.Breadcrumbs(),
    Component.ArticleTitle(),
    Component.ContentMeta(),
    ArticleActions(),
  ],
  left: [
    Component.Search(),
    Component.Explorer({
      title: "知识主题导航",
      folderDefaultState: "collapsed",
      folderClickBehavior: "link",
      filterFn: (node) => node.slugSegment !== "tags" && node.slugSegment !== "changelog",
      sortFn: (a, b) => {
        if (a.isFolder && b.isFolder) {
          return a.slugSegment.localeCompare(b.slugSegment, undefined, {
            numeric: true,
            sensitivity: "base",
          })
        }
        if (!a.isFolder && !b.isFolder) {
          return a.displayName.localeCompare(b.displayName, "zh-CN", {
            numeric: true,
            sensitivity: "base",
          })
        }
        return a.isFolder ? -1 : 1
      },
    }),
    SidebarBadge(),
  ],
  right: [],
}
