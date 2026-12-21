import { defineConfig } from 'vite';

// Link previews (Instagram, WhatsApp) need an absolute image URL.
// Set VITE_SITE_URL (e.g. https://example.com); Vercel and Cloudflare Pages are detected.
function absoluteShareImage() {
  const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL;
  const site = (
    process.env.VITE_SITE_URL || (vercel ? `https://${vercel}` : process.env.CF_PAGES_URL) || ''
  ).replace(/\/$/, '');

  return {
    name: 'absolute-share-image',
    transformIndexHtml: (html) =>
      site ? html.replaceAll('content="/assets/og.jpg"', `content="${site}/assets/og.jpg"`) : html,
  };
}

export default defineConfig({
  plugins: [absoluteShareImage()],
  // Older in-app webviews
  build: { target: ['es2019', 'safari13', 'chrome80'] },
});
