import { defineConfig, type Plugin } from "vite";

// SITE_BASE: the path the host serves the site under. SITE_URL: the production address that makes
// og:image, og:url, canonical absolute (the page stays noindex until published).
const siteUrl = (process.env.SITE_URL ?? "").replace(/\/?$/, "/");
const hasUrl = siteUrl !== "/";

function siteMeta(): Plugin {
  return {
    name: "site-meta",
    transformIndexHtml(html, ctx) {
      if (!hasUrl || !ctx.filename.endsWith("index.html")) return html;
      return html
        .replace('<meta property="og:image" content="share.png">', `<meta property="og:image" content="${siteUrl}share.png">\n  <meta property="og:url" content="${siteUrl}">`)
        .replace('<link rel="icon"', `<link rel="canonical" href="${siteUrl}">\n  <link rel="icon"`);
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" });
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [siteMeta()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
