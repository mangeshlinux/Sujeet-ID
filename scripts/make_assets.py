import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = Path(sys.argv[1])
out = root / "public" / "assets"
out.mkdir(parents=True, exist_ok=True)
src = Image.open(root / "sujeet visuals.jpeg").convert("RGB")

# Artwork only: inside the white frame, above the name strip
art = src.crop((109, 86, 755, 998))
art = art.resize((art.width * 2, art.height * 2), Image.LANCZOS)
art = art.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
art.save(out / "art.jpg", quality=88, optimize=True, progressive=True)


def crumpled(w, h, seed=7):
    """Dark creased paper: flat tilted facets with thin fold lines."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = np.zeros((h, w), np.float32)
    for size, amp in ((300, 1.0), (130, 0.6), (55, 0.28)):
        wobble = [
            np.asarray(Image.fromarray(rng.random((h // 40, w // 40)).astype(np.float32)).resize((w, h), Image.BICUBIC)) - 0.5
            for _ in range(2)
        ]
        x, y = xx / size + wobble[0] * 0.12, yy / size + wobble[1] * 0.12
        ix, iy = np.floor(x).astype(int) + 1, np.floor(y).astype(int) + 1
        gw, gh = w // size + 5, h // size + 5
        px, py, sx, sy, base = (rng.random((gh, gw)).astype(np.float32) for _ in range(5))
        best = np.full((h, w), 9.0, np.float32)
        facet = np.zeros((h, w), np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cx, cy = ix + dx, iy + dy
                ox, oy = x - (cx - 1 + px[cy, cx]), y - (cy - 1 + py[cy, cx])
                d = np.hypot(ox, oy)
                closer = d < best
                tilt = (sx[cy, cx] - 0.5) * ox + (sy[cy, cx] - 0.5) * oy + (base[cy, cx] - 0.5) * 0.6
                facet = np.where(closer, tilt, facet)
                best = np.where(closer, d, best)
        shade += amp * facet
    soft = Image.fromarray(np.clip(128 + shade * 100, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8))
    shade = (np.asarray(soft, np.float32) - 128) / 100
    tone = 17 + shade * 13 + rng.normal(0, 1.8, (h, w))
    return Image.fromarray(np.clip(tone, 0, 255).astype(np.uint8), "L")


# Film grain tile
noise = np.random.default_rng(3).integers(0, 256, (320, 320), dtype=np.uint8)
grain = Image.merge("LA", (Image.fromarray(noise, "L"), Image.new("L", (320, 320), 14)))
grain.save(out / "grain.png", optimize=True)

# Link preview (WhatsApp, Instagram DMs)
og = crumpled(1200, 630, seed=11).convert("RGB")
glow = Image.new("L", (1200, 630), 0)
ImageDraw.Draw(glow).ellipse((300, -40, 900, 670), fill=70)
glow = glow.filter(ImageFilter.GaussianBlur(120))
og = Image.composite(Image.new("RGB", og.size, (242, 184, 7)), og, glow)
poster = src.crop((109, 86, 755, 1066))
poster = poster.resize((round(poster.width * 570 / poster.height), 570), Image.LANCZOS)
og.paste(poster, ((1200 - poster.width) // 2, 30))
og.save(out / "og.jpg", quality=88, optimize=True)

# Favicon: the face from the poster
icon = src.crop((277, 310, 487, 520)).resize((180, 180), Image.LANCZOS)
icon.save(out / "icon.png", optimize=True)


# ---------- camera lens and bokeh ----------

SIZE = 2800  # drawn at 2x, saved at 1400
YELLOW = (247, 187, 14)


def polar(size):
    """Radius (0..1) and angle (clockwise from the top) of every pixel."""
    axis = (np.arange(size, dtype=np.float32) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(axis, axis)
    return np.hypot(x, y), np.arctan2(x, -y).astype(np.float32)


def paint(canvas, mask, colour):
    """Fill the masked pixels; colour is a grey level array or an (r, g, b)."""
    if isinstance(colour, tuple):
        canvas[mask] = colour
    else:
        canvas[mask] = np.clip(colour[mask], 0, 255)[:, None]


def metal(theta, base, gain):
    """Brushed metal lit from the top left, with a weaker bounce opposite."""
    key = np.cos(theta + 0.8) ** 2
    return base + gain * key**4 * np.where(np.cos(theta + 0.8) > 0, 1.0, 0.55)


def arc_text(img, text, radius, angle, size, colour, spacing=1.1, flip=False):
    """Engrave text along a circle, centred on an angle in degrees."""
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", size)
    except OSError:
        font = ImageFont.load_default(size)
    r = radius * img.width / 2
    widths = [font.getlength(c) * spacing for c in text]
    turn = -1 if flip else 1  # flipped text reads upright along the bottom
    at = angle - turn * np.degrees(sum(widths) / r) / 2
    for char, width in zip(text, widths):
        mid = at + turn * np.degrees(width / r) / 2
        tile = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((size, size), char, font=font, fill=colour, anchor="mm")
        tile = tile.rotate(-(mid + (180 if flip else 0)), Image.BICUBIC)
        a = np.radians(mid)
        x = img.width / 2 + r * np.sin(a) - size
        y = img.height / 2 - r * np.cos(a) - size
        img.alpha_composite(tile, (round(x), round(y)))
        at += turn * np.degrees(width / r)


def save_layer(canvas, alpha):
    img = Image.fromarray(np.dstack([canvas, alpha]).astype(np.uint8), "RGBA")
    return img


def lens_body():
    r, t = polar(SIZE)
    rgb = np.zeros((SIZE, SIZE, 3), np.float32)
    rng = np.random.default_rng(5)
    brushed = rng.normal(0, 1, 4096).astype(np.float32)[(r * 1900).astype(int)]

    def ring(a, b):
        return (r >= a) & (r < b)

    # outer bezel and rubber grip
    paint(rgb, ring(0.985, 0.998), metal(t, 40, 190))
    ridge = np.cos(t * 150)
    grip = metal(t, 15, 55) + ridge * (9 + 26 * np.cos(t + 0.8) ** 2) + brushed * 2
    paint(rgb, ring(0.895, 0.985), grip)
    paint(rgb, ring(0.889, 0.895), metal(t, 30, 160))
    # bed for the turning scale ring
    paint(rgb, ring(0.755, 0.889), metal(t, 14, 30) + brushed * 1.6)
    paint(rgb, ring(0.74, 0.755), metal(t, 34, 175))
    # front face with the engraving
    paint(rgb, ring(0.645, 0.74), metal(t, 13, 26) + brushed * 1.3)
    paint(rgb, ring(0.632, 0.645), YELLOW)
    rgb[ring(0.632, 0.645)] *= (0.62 + 0.38 * np.cos(t + 0.8) ** 2)[ring(0.632, 0.645), None]
    # threads stepping down to the glass
    steps = 0.5 + 0.5 * np.sin(r * 620)
    paint(rgb, ring(0.56, 0.632), metal(t, 6, 62) * (0.35 + 0.65 * steps))
    paint(rgb, ring(0.552, 0.56), metal(t, 40, 180))

    # glass: near black with coated reflections
    glass = r < 0.552
    depth = (r / 0.552) ** 2
    rgb[glass] = np.stack([5 + depth * 9, 6 + depth * 9, 9 + depth * 13], -1)[glass]
    axis = (np.arange(SIZE, dtype=np.float32) + 0.5) / SIZE * 2 - 1
    x, y = np.meshgrid(axis, axis)

    def glow(cx, cy, sx, sy, colour, strength):
        g = np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2)) * strength
        rgb[glass] += g[glass, None] * (np.array(colour, np.float32) - rgb[glass])

    for radius, start, width, colour, strength in (
        (0.50, -0.85, 0.75, (90, 130, 255), 0.75),
        (0.43, 2.30, 0.60, (255, 170, 40), 0.65),
        (0.33, -0.95, 0.55, (170, 90, 255), 0.45),
        (0.515, 1.55, 0.45, (60, 220, 190), 0.4),
    ):
        arc = np.exp(-(((r - radius) / 0.016) ** 2))
        sweep = np.exp(-((np.angle(np.exp(1j * (t - start))) / width) ** 2))
        g = (arc * sweep * strength).astype(np.float32)
        rgb[glass] += g[glass, None] * (np.array(colour, np.float32) - rgb[glass])
    glow(-0.27, -0.31, 0.09, 0.05, (235, 240, 255), 0.55)
    glow(0.30, 0.33, 0.05, 0.05, (255, 196, 80), 0.5)

    alpha = np.clip((0.998 - r) * SIZE / 2, 0, 1) * 255
    img = save_layer(np.clip(rgb, 0, 255), alpha)

    ink = (226, 224, 218, 235)
    arc_text(img, "SUJEET VISUALS  CINEMA PRIME", 0.692, 0, 74, ink, 1.18)
    arc_text(img, "50mm  1:1.4", 0.692, 90, 74, ink, 1.18)
    arc_text(img, "PHOTOGRAPHY  &  VIDEOGRAPHY", 0.692, 180, 66, ink, 1.18, flip=True)
    arc_text(img, "\u00d877", 0.692, 270, 74, (*YELLOW, 255), 1.18)
    return img


def lens_ring():
    """Transparent layer with the distance and aperture scale, turned by the page."""
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    mid = SIZE / 2
    for i in range(144):
        a = np.radians(i * 2.5)
        major = i % 6 == 0
        r1, r2 = mid * (0.852 if major else 0.866), mid * 0.882
        draw.line(
            [(mid + r1 * np.sin(a), mid - r1 * np.cos(a)), (mid + r2 * np.sin(a), mid - r2 * np.cos(a))],
            fill=(232, 230, 224, 220 if major else 120),
            width=8 if major else 4,
        )
    for i, label in enumerate(["INF", "5", "3", "2", "1.5", "1.2", "1", "0.8", "0.6", "0.45"]):
        arc_text(img, label, 0.815, i * 36 + 12, 78, (236, 234, 228, 255))
    for i, label in enumerate(["16", "11", "8", "5.6", "4", "2.8", "2", "1.4", "ft", "m"]):
        arc_text(img, label, 0.782, i * 36 - 6, 52, (*YELLOW, 235))
    return img


def bokeh(w=1080, h=1920):
    """Out-of-focus lights seen through a seven-blade aperture."""
    rng = np.random.default_rng(21)
    img = Image.new("RGB", (w, h), (8, 8, 8))
    colours = [(247, 187, 14), (255, 140, 30), (255, 232, 190), (247, 187, 14), (90, 130, 200)]
    for i in range(46):
        # weighted to the edges, so the middle stays calm behind the card
        side = rng.random() ** 2.2 / 2
        cx = (side if rng.random() < 0.5 else 1 - side) * w
        cy = rng.random() * h
        rad = 18 + rng.random() ** 2 * 80
        colour = colours[rng.integers(len(colours))]
        strength = 30 + rng.random() * 62
        points = [(cx + rad * np.sin(k * 2 * np.pi / 7), cy - rad * np.cos(k * 2 * np.pi / 7)) for k in range(7)]
        mask = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(mask)
        d.polygon(points, fill=round(strength))
        d.line(points + points[:2], fill=round(strength * 1.5), width=3, joint="curve")
        mask = mask.filter(ImageFilter.GaussianBlur(1.5 + rng.random() * 7))
        img = Image.composite(Image.new("RGB", (w, h), colour), img, mask)
    return img


for name, layer in (("lens", lens_body()), ("lens-ring", lens_ring())):
    layer.resize((1400, 1400), Image.LANCZOS).save(out / f"{name}.webp", quality=90, method=6)
bokeh().save(out / "bokeh.jpg", quality=80, optimize=True, progressive=True)
