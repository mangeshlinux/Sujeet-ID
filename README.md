# Sujeet Visuals

One-screen hanging ID card for a photography and videography brand. Plain HTML, CSS and JavaScript, built with Vite. No WebGL, so it runs in the Instagram in-app browser.

## Commands

```bash
npm install
npm run dev
npm run build
```

## Files

- `index.html`: page text.
- `src/style.css`: layout and colours.
- `src/main.js`: swing and drag motion.
- `public/assets/`: card artwork, camera lens, bokeh, grain, link preview and icon.
- `scripts/make_assets.py`: rebuilds those from `sujeet visuals.jpeg` (`python scripts/make_assets.py .`, needs Pillow and NumPy).

## Link previews

Set `VITE_SITE_URL=https://your-domain` when building so the preview image gets an absolute URL (Vercel and Cloudflare Pages are detected).
