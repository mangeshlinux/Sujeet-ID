import { defineConfig } from 'vite';

// Link previews (Instagram, WhatsApp) need an absolute image URL.
// Set VITE_SITE_URL (e.g. https://example.com); Vercel and Cloudflare Pages are detected; the GitHub workflow sets it.
function absoluteShareImage() {
  const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL;
  const site = (
    process.env.VITE_SITE_URL || (vercel ? `https://${vercel}` : process.env.CF_PAGES_URL) || ''
  ).replace(/\/$/, '');

  return {
    name: 'absolute-share-image',
    transformIndexHtml: (html) =>
      site ? html.replace(/content="[^"]*\/assets\/og\.jpg"/g, `content="${site}/assets/og.jpg"`) : html,
  };
}

export default defineConfig({
  // GitHub Pages serves a project site from /<repo>/
  base: process.env.BASE_PATH || '/',
  plugins: [absoluteShareImage()],
  // Older in-app webviews
  build: { target: ['es2019', 'safari13', 'chrome80'] },
});
