#!/usr/bin/env python3
"""
Generate compact, strictly baseline JPEG/PNG PBR textures and crisp 2048x1024
signage/frieze atlas for Wave 5 Kassel City Center:
  - Museum Fridericianum, Zwehrenturm & Friedrichsplatz
  - Staatstheater Kassel, Documenta-Halle & Ottoneum
  - Koenigsplatz Circular KVG Tram Hub, City-Point & Obere Koenigsstrasse
ZERO WebP, ZERO progressive JPEG, ZERO Cyrillic.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(im: Image.Image, name: str, q: int = 82):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=q, progressive=False, optimize=True)
    return p


def save_png(im: Image.Image, name: str):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True)
    return p


def fbm(sz: int, seed: int, octaves=(4, 12, 32, 64)) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((sz, sz), dtype=np.float32)
    amp = 1.0; tot = 0.0
    for f in octaves:
        g = rng.random((f, f), dtype=np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), mode="L").resize((sz, sz), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        tot += amp; amp *= 0.52
    return acc / max(tot, 1e-6)


def load_font(sz: int, bold: bool = True, serif: bool = False):
    if serif:
        cands = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"]
    elif bold:
        cands = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
    else:
        cands = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, font=font, fill=fill)


def make_stucco(name, rgb, seed):
    S = 512
    n = fbm(S, seed, (6, 18, 48, 96))
    val = 0.91 + 0.16 * (n - 0.5)
    arr = np.stack([rgb[0] * val, rgb[1] * val, rgb[2] * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)


def make_travertine():
    S = 512
    n = fbm(S, 14, (8, 24, 64))
    arr = np.full((S, S, 3), (156, 146, 128), dtype=np.float32)
    rows, cols = 8, 4
    rh, cw = S // rows, S // cols
    rng = np.random.default_rng(15)
    for r in range(rows):
        y0, y1 = r * rh + 2, (r + 1) * rh - 2
        off = (cw // 2) if (r % 2) else 0
        for c in range(-1, cols + 1):
            x0, x1 = max(0, c * cw + off + 2), min(S, (c + 1) * cw + off - 2)
            if x1 <= x0:
                continue
            t = rng.uniform(0.90, 1.09)
            arr[y0:y1, x0:x1] = np.array([208 * t, 196 * t, 174 * t]) * (0.90 + 0.18 * (n[y0:y1, x0:x1, None] - 0.5))
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "cc_travertine.jpg", 82)


def make_auditorium_drum():
    """Silvery-grey modernist Staatstheater curved auditorium panels with subtle square windows (ref_staatstheater.jpg!)."""
    S = 512
    n = fbm(S, 24, (6, 20, 64))
    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c, v in enumerate((194, 198, 202)):
        arr[:, :, c] = v * (0.92 + 0.14 * (n - 0.5))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for x in range(0, S, 64):
        dr.line([(x, 0), (x, S)], fill=(154, 158, 162), width=2)
    for y in range(0, S, 64):
        dr.line([(0, y), (S, y)], fill=(154, 158, 162), width=2)
    # Iconic scattered tiny modernist square relief windows on the Staatstheater drum!
    rng = np.random.default_rng(29)
    for _ in range(18):
        px = int(rng.integers(20, S - 36))
        py = int(rng.integers(24, S - 48))
        dr.rectangle([px, py, px + 14, py + 14], fill=(48, 54, 62), outline=(140, 145, 150), width=1)
    save_jpg(im, "cc_auditorium_grey.jpg", 82)


def make_zinc_doc():
    S = 512
    n = fbm(S, 33, (8, 24, 64))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    seam = np.where((xx % 32) < 2, 0.74, 1.0)
    val = seam * (0.90 + 0.18 * (n - 0.5))
    arr = np.stack([148 * val, 154 * val, 160 * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "cc_zinc_doc.jpg", 82)


def make_slate_shingle():
    S = 512
    n = fbm(S, 44, (12, 36, 96))
    arr = np.full((S, S, 3), (42, 45, 50), dtype=np.float32)
    rows, cols = 16, 12
    rh, cw = S // rows, S // cols
    rng = np.random.default_rng(45)
    for r in range(rows):
        y0, y1 = r * rh + 1, (r + 1) * rh - 1
        off = (cw // 2) if (r % 2) else 0
        for c in range(-1, cols + 1):
            x0, x1 = max(0, c * cw + off + 1), min(S, (c + 1) * cw + off - 1)
            if x1 <= x0:
                continue
            g = rng.uniform(54, 78)
            arr[y0:y1, x0:x1] = np.array([g, g + 2, g + 6]) * (0.88 + 0.22 * (n[y0:y1, x0:x1, None] - 0.5))
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "cc_slate_shingle.jpg", 82)


def make_plaza_pave(name, base_rgb, seed):
    S = 512
    n = fbm(S, seed, (8, 24, 64, 128))
    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base_rgb[c] * (0.88 + 0.22 * (n - 0.5))
    step = S // 12
    rng = np.random.default_rng(seed + 5)
    for r in range(12):
        for c in range(12):
            y0, y1 = r * step, (r + 1) * step
            x0, x1 = c * step, (c + 1) * step
            arr[y0:y1, x0:x1] *= rng.uniform(0.92, 1.08)
            arr[y0:y0 + 1, x0:x1] *= 0.65
            arr[y0:y1, x0:x0 + 1] *= 0.65
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)


def make_sign_atlas():
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (242, 238, 224))
    dr = ImageDraw.Draw(im)

    def px(u0, v0, u1, v1):
        return (int(round(u0 * W)), int(round((1.0 - v1) * H)), int(round(u1 * W)), int(round((1.0 - v0) * H)))

    # 1. MVSEVM FRIDERICIANVM Classical Architrave Frieze (u=0.00..0.62, v=0.84..1.00)
    x0, y0, x1, y1 = px(0.00, 0.84, 0.62, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(242, 232, 198), outline=(176, 162, 124), width=6)
    draw_centered(dr, (x0 + 20, y0 + 12, x1 - 20, y1 - 12), "MVSEVM   FRIDERICIANVM", load_font(62, True, serif=True), (112, 92, 46))

    # 2. Zwehrenturm Classic Gold-on-Black Clock Dial (u=0.63..0.78, v=0.72..1.00)
    x0, y0, x1, y1 = px(0.63, 0.72, 0.78, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(56, 58, 62))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r = min(x1 - x0, y1 - y0) // 2 - 14
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(22, 24, 28), outline=(218, 182, 72), width=10)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        dr.line([(cx + int((r - 28) * math.cos(ang)), cy + int((r - 28) * math.sin(ang))),
                 (cx + int((r - 8) * math.cos(ang)), cy + int((r - 8) * math.sin(ang)))], fill=(228, 194, 82), width=6)
    # Hands at 10:10
    dr.line([(cx, cy), (cx - int(r * 0.52), cy - int(r * 0.30))], fill=(238, 206, 98), width=9)
    dr.line([(cx, cy), (cx + int(r * 0.68), cy - int(r * 0.38))], fill=(238, 206, 98), width=6)

    # 3. KVG Koenigsplatz LED DFI Display (u=0.79..1.00, v=0.72..1.00)
    x0, y0, x1, y1 = px(0.79, 0.72, 1.00, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(16, 19, 24), outline=(65, 72, 84), width=8)
    dr.rectangle([x0 + 12, y0 + 12, x1 - 12, y0 + 62], fill=(18, 64, 140))
    draw_centered(dr, (x0 + 16, y0 + 16, x1 - 16, y0 + 58), "Königsplatz  KVG", load_font(28, True), (255, 255, 255))
    for ri, (dst, mins) in enumerate([("1 Wilhelmshöhe", "1 min"), ("4 Kaufungen", "2 min"), ("6 Brückenhof", "3 min"), ("RT1 Hofgeismar", "5 min")]):
        ry = y0 + 78 + ri * 48
        dr.text((x0 + 18, ry), dst, font=load_font(22, True), fill=(255, 194, 38))
        dr.text((x1 - 92, ry), mins, font=load_font(22, True), fill=(255, 212, 64))

    # 4. Fridericianum 3 Hanging Exhibition Banners (ref_fridericianum.jpg! u=0.00..0.30, v=0.44..0.82)
    banners = [
        (0.00, 0.44, 0.095, 0.82, (82, 128, 202), (255, 255, 255), "DOCUMENTA", "KASSEL"),
        (0.10, 0.44, 0.195, 0.82, (238, 214, 92), (28, 28, 24),    "FRIDERICIANUM", "KUNSTHALLE"),
        (0.20, 0.44, 0.295, 0.82, (196, 54, 48),  (252, 248, 244), "KASSEL", "EXHIBITION"),
    ]
    for (u0, v0, u1, v1, bg, fg, l1, l2) in banners:
        x0, y0, x1, y1 = px(u0, v0, u1, v1)
        dr.rectangle([x0, y0, x1, y1], fill=bg)
        draw_centered(dr, (x0 + 8, y0 + 48, x1 - 8, y0 + 140), l1, load_font(22, True), fg)
        draw_centered(dr, (x0 + 8, y0 + 150, x1 - 8, y0 + 220), l2, load_font(20, False), fg)
        for di in range(4):
            cx_d = x0 + 44 + di * 34
            dr.ellipse([cx_d - 6, y1 - 58, cx_d + 6, y1 - 46], fill=fg)

    # 5. KVG Koenigsplatz Hub Totem (u=0.31..0.54, v=0.40..0.82)
    x0, y0, x1, y1 = px(0.31, 0.40, 0.54, 0.82)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 246, 244), outline=(22, 52, 118), width=6)
    dr.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 110], fill=(242, 198, 22))
    cx, cy = (x0 + x1) // 2, y0 + 59
    dr.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(242, 198, 22), outline=(14, 108, 48), width=10)
    draw_centered(dr, (cx - 32, cy - 32, cx + 32, cy + 32), "H", load_font(54, True), (14, 108, 48))
    dr.rectangle([x0 + 8, y0 + 116, x1 - 8, y0 + 222], fill=(16, 68, 152))
    draw_centered(dr, (x0 + 14, y0 + 122, x1 - 14, y0 + 174), "Königsplatz", load_font(42, True), (255, 255, 255))
    draw_centered(dr, (x0 + 14, y0 + 178, x1 - 14, y0 + 216), "KVG Zentralknoten · Tram & RT", load_font(22, True), (250, 214, 48))
    for bi, (lbl, col) in enumerate([("1", (210, 32, 42)), ("4", (22, 128, 62)), ("6", (232, 122, 16)), ("RT", (16, 98, 178))]):
        bx = x0 + 24 + bi * 106
        dr.rounded_rectangle([bx, y0 + 244, bx + 92, y0 + 300], radius=10, fill=col)
        draw_centered(dr, (bx, y0 + 244, bx + 92, y0 + 300), lbl, load_font(30, True), (255, 255, 255))
    draw_centered(dr, (x0 + 18, y0 + 322, x1 - 18, y1 - 22), "Linien 1 · 3 · 4 · 5 · 6 · 7 · 8 · RT1 · RT4", load_font(20, True), (32, 42, 58))

    # 6. STAATSTHEATER KASSEL Roof & Foyer Fascia (u=0.55..1.00, v=0.52..0.70)
    x0, y0, x1, y1 = px(0.55, 0.52, 1.00, 0.70)
    dr.rectangle([x0, y0, x1, y1], fill=(28, 30, 34), outline=(196, 200, 206), width=6)
    draw_centered(dr, (x0 + 20, y0 + 14, x1 - 20, y0 + 114), "STAATSTHEATER KASSEL", load_font(58, True), (252, 252, 252))
    draw_centered(dr, (x0 + 20, y0 + 118, x1 - 20, y1 - 14), "OPER · SCHAUSPIEL · TANZ · FRIEDRICHSPLATZ 15", load_font(24, False), (218, 214, 198))

    # 7. documenta-Halle Sign (u=0.55..1.00, v=0.35..0.51)
    x0, y0, x1, y1 = px(0.55, 0.35, 1.00, 0.51)
    dr.rectangle([x0, y0, x1, y1], fill=(244, 244, 242), outline=(42, 46, 52), width=6)
    draw_centered(dr, (x0 + 20, y0 + 12, x1 - 20, y0 + 96), "documenta-Halle", load_font(58, True), (22, 24, 28))
    draw_centered(dr, (x0 + 20, y0 + 100, x1 - 20, y1 - 14), "DU-RY-STRASSE 1 · AUSSTELLUNGSHALLE KASSEL", load_font(24, False), (74, 78, 86))

    # 8. CITY-POINT KASSEL Shopping Gallery Fascia (u=0.00..0.54, v=0.18..0.38)
    x0, y0, x1, y1 = px(0.00, 0.18, 0.54, 0.38)
    dr.rectangle([x0, y0, x1, y1], fill=(18, 56, 114), outline=(228, 234, 244), width=8)
    dr.rectangle([x0 + 14, y1 - 28, x1 - 14, y1 - 12], fill=(238, 178, 32))
    draw_centered(dr, (x0 + 24, y0 + 18, x1 - 24, y0 + 114), "CITY-POINT KASSEL", load_font(66, True), (255, 255, 255))
    draw_centered(dr, (x0 + 24, y0 + 118, x1 - 24, y1 - 34), "KÖNIGSPLATZ 61 · SHOPPING · GASTRONOMIE", load_font(28, True), (206, 226, 252))

    # 9. OTTONEUM Naturkundemuseum (u=0.55..1.00, v=0.18..0.34)
    x0, y0, x1, y1 = px(0.55, 0.18, 1.00, 0.34)
    dr.rectangle([x0, y0, x1, y1], fill=(244, 238, 220), outline=(42, 66, 98), width=6)
    draw_centered(dr, (x0 + 20, y0 + 10, x1 - 20, y0 + 86), "OTTONEUM KASSEL", load_font(52, True, serif=True), (32, 52, 82))
    draw_centered(dr, (x0 + 20, y0 + 90, x1 - 20, y1 - 14), "Naturkundemuseum im Ottoneum · Steinweg 2", load_font(25, False), (74, 70, 60))

    # 10. Bottom Row (v=0.00..0.16): KVG Friedrichsplatz + 3 Koenigsstrasse Retail Shopfronts!
    shops = [
        (0.00, 0.00, 0.25, 0.16, (16, 68, 152), (255, 255, 255), (242, 198, 22), "H  Friedrichsplatz", "KVG Tram 1·3·4·5·6"),
        (0.26, 0.00, 0.50, 0.16, (34, 42, 54),  (248, 226, 154), (212, 174, 68), "KÖNIGSGALERIE",      "Obere Königsstraße"),
        (0.51, 0.00, 0.75, 0.16, (132, 32, 36), (252, 246, 234), (236, 196, 98), "CAFÉ KÖNIGSPLATZ",   "Bäckerei · Espresso"),
        (0.76, 0.00, 1.00, 0.16, (26, 68, 48),  (250, 246, 232), (212, 184, 88), "BUCHHANDLUNG",       "Kassel · Innenstadt"),
    ]
    for (u0, v0, u1, v1, bg, fg, acc, l1, l2) in shops:
        x0, y0, x1, y1 = px(u0, v0, u1, v1)
        dr.rectangle([x0, y0, x1, y1], fill=bg, outline=acc, width=5)
        draw_centered(dr, (x0 + 12, y0 + 14, x1 - 12, y0 + 88), l1, load_font(38, True), fg)
        draw_centered(dr, (x0 + 12, y0 + 92, x1 - 12, y1 - 14), l2, load_font(24, False), acc)

    save_png(im, "cc_sign_atlas.png")
    print("[TEX] Saved cc_sign_atlas.png (2048x1024)")


def main():
    print("=== GENERATING WAVE 5 KASSEL CITY CENTER BASELINE PBR TEXTURES ===")
    make_stucco("cc_frid_cream.jpg", (236, 226, 192), 11)
    make_stucco("cc_otto_ochre.jpg", (222, 198, 146), 12)
    make_travertine()
    make_auditorium_drum()
    make_zinc_doc()
    make_slate_shingle()
    make_plaza_pave("cc_plaza_pave.jpg", (186, 182, 174), 51)
    make_plaza_pave("cc_plaza_dark.jpg", (112, 114, 118), 52)
    make_sign_atlas()
    tot = sum(os.path.getsize(os.path.join(TEX_DIR, f)) for f in os.listdir(TEX_DIR))
    print(f"=== TEXTURES COMPLETE: {len(os.listdir(TEX_DIR))} files, {tot/1024:.1f} KB total ===")


if __name__ == "__main__":
    main()
