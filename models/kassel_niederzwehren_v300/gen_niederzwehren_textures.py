#!/usr/bin/env python3
"""
Generate compact, strictly baseline JPEG/PNG PBR textures and crisp 2048x1024
signage/shopfront atlas for Kassel-Niederzwehren & Brueckenhof Crossing.
ZERO WebP, ZERO progressive JPEG, ZERO Cyrillic.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img: Image.Image, name: str, quality: int = 84):
    path = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)
    return path


def save_png(img: Image.Image, name: str):
    path = os.path.join(TEX_DIR, name)
    img.save(path, format="PNG", optimize=True)
    return path


def height_to_normal(h: np.ndarray, strength: float = 2.0) -> Image.Image:
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nz = np.ones_like(h)
    ln = np.sqrt(dx * dx + dy * dy + nz * nz) + 1e-8
    nx = (-dx / ln) * 0.5 + 0.5
    ny = (dy / ln) * 0.5 + 0.5
    nzz = (nz / ln) * 0.5 + 0.5
    rgb = np.stack([nx, ny, nzz], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def fbm_noise(size: int, seed: int, octaves=(4, 8, 16, 32, 64)) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    tot = 0.0
    for freq in octaves:
        g = rng.random((freq, freq), dtype=np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        tot += amp
        amp *= 0.52
    return acc / max(tot, 1e-6)


def make_stucco(name: str, base_rgb, seed: int, make_nor: bool = False):
    S = 512
    n1 = fbm_noise(S, seed, (6, 14, 32, 64, 128))
    rng = np.random.default_rng(seed + 11)
    fine = rng.normal(0.0, 0.035, (S, S)).astype(np.float32)
    val = 0.90 + 0.18 * (n1 - 0.5) + fine
    # Subtle vertical rain-streak weathering
    streak = fbm_noise(S, seed + 22, (8, 32))
    val *= (0.97 + 0.06 * (streak - 0.5))
    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = np.clip(base_rgb[c] * val, 0, 255)
    save_jpg(Image.fromarray(arr.astype(np.uint8)), name, 82)
    if make_nor:
        h = (n1 * 0.65 + np.clip(fine * 3.0 + 0.5, 0, 1) * 0.35)
        save_jpg(height_to_normal(h, 2.2), name.replace(".jpg", "_nor.jpg"), 82)


def make_brick(name: str, base_rgb, seed: int):
    S = 512
    rows = 16
    cols = 8
    rh = S // rows
    cw = S // cols
    rng = np.random.default_rng(seed)
    arr = np.full((S, S, 3), (175, 170, 162), dtype=np.float32)  # mortar
    h = np.full((S, S), 0.15, dtype=np.float32)
    n_grain = fbm_noise(S, seed + 5, (16, 48, 96))
    for r in range(rows):
        off = (cw // 2) if (r % 2 == 1) else 0
        y0 = r * rh + 2
        y1 = (r + 1) * rh - 2
        for c in range(-1, cols + 1):
            x0 = c * cw + off + 2
            x1 = (c + 1) * cw + off - 2
            ix0, ix1 = max(0, x0), min(S, x1)
            if ix1 <= ix0:
                continue
            tone = rng.uniform(0.84, 1.14)
            warm = rng.uniform(-10, 10)
            bcol = np.array([
                np.clip(base_rgb[0] * tone + warm, 0, 255),
                np.clip(base_rgb[1] * tone, 0, 255),
                np.clip(base_rgb[2] * tone - warm * 0.5, 0, 255),
            ], dtype=np.float32)
            arr[y0:y1, ix0:ix1] = bcol * (0.88 + 0.24 * n_grain[y0:y1, ix0:ix1, None])
            h[y0:y1, ix0:ix1] = 0.78 + 0.18 * n_grain[y0:y1, ix0:ix1]
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 84)
    save_jpg(height_to_normal(h, 3.8), name.replace(".jpg", "_nor.jpg"), 82)


def make_roof_tiles(name: str, base_rgb, seed: int, make_nor: bool = True):
    S = 512
    rows = 12
    cols = 16
    rh = S / rows
    cw = S / cols
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    row_i = np.floor(yy / rh).astype(np.int32)
    col_i = np.floor(xx / cw).astype(np.int32)
    u = (xx % cw) / cw
    v = (yy % rh) / rh
    # Frankfurter Pfanne sinusoidal tile wave + step overlap
    wave = 0.5 + 0.5 * np.sin(u * 2.0 * math.pi)
    lap = np.clip(v * 1.15, 0.0, 1.0)
    rng = np.random.default_rng(seed)
    tile_var = rng.uniform(0.86, 1.13, (rows + 2, cols + 2))[row_i, col_i]
    moss = fbm_noise(S, seed + 9, (6, 18, 48))
    shade = (0.76 + 0.24 * wave) * (0.72 + 0.28 * lap) * tile_var
    # Crisp dark horizontal shadow directly under tile overlap
    shadow = np.where(v < 0.11, 0.62, 1.0)
    shade *= shadow
    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base_rgb[c] * shade * (0.90 + 0.20 * (moss - 0.5))
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 84)
    if make_nor:
        h = wave * 0.55 + lap * 0.45
        save_jpg(height_to_normal(h, 4.2), name.replace(".jpg", "_nor.jpg"), 82)


def make_plinth_stone(name: str, seed: int):
    S = 512
    rows = 10
    rh = S // rows
    rng = np.random.default_rng(seed)
    n = fbm_noise(S, seed + 3, (8, 24, 64))
    arr = np.full((S, S, 3), (95, 92, 86), dtype=np.float32)
    h = np.full((S, S), 0.15, dtype=np.float32)
    for r in range(rows):
        y0, y1 = r * rh + 2, (r + 1) * rh - 2
        x = 0
        while x < S:
            bw = int(rng.integers(58, 128))
            x1 = min(S - 2, x + bw)
            tone = rng.uniform(0.75, 1.15)
            col = np.array([124 * tone, 118 * tone, 108 * tone], dtype=np.float32)
            arr[y0:y1, x + 2:x1] = col * (0.82 + 0.34 * n[y0:y1, x + 2:x1, None])
            h[y0:y1, x + 2:x1] = 0.65 + 0.30 * n[y0:y1, x + 2:x1]
            x += bw
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)
    save_jpg(height_to_normal(h, 4.0), name.replace(".jpg", "_nor.jpg"), 82)


def make_sidewalk_paver(name: str, seed: int):
    S = 512
    n = fbm_noise(S, seed, (8, 24, 64, 128))
    arr = np.zeros((S, S, 3), dtype=np.float32)
    base = np.array([174.0, 170.0, 162.0], dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base[c] * (0.86 + 0.24 * (n - 0.5))
    h = 0.72 + 0.15 * n
    # Concrete 50x50cm sidewalk grid joints (8x8 slabs)
    step = S // 8
    rng = np.random.default_rng(seed + 19)
    for r in range(8):
        for c in range(8):
            y0, y1 = r * step, (r + 1) * step
            x0, x1 = c * step, (c + 1) * step
            arr[y0:y1, x0:x1] *= rng.uniform(0.93, 1.07)
            arr[y0:y0 + 2, x0:x1] *= 0.62
            arr[y0:y1, x0:x0 + 2] *= 0.62
            h[y0:y0 + 2, x0:x1] = 0.18
            h[y0:y1, x0:x0 + 2] = 0.18
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)
    save_jpg(height_to_normal(h, 2.8), name.replace(".jpg", "_nor.jpg"), 82)


def make_cobble_tram(name: str, seed: int):
    S = 512
    rows, cols = 24, 16
    rh, cw = S // rows, S // cols
    rng = np.random.default_rng(seed)
    n = fbm_noise(S, seed + 7, (12, 36, 96))
    arr = np.full((S, S, 3), (72, 70, 68), dtype=np.float32)
    h = np.full((S, S), 0.15, dtype=np.float32)
    for r in range(rows):
        off = (cw // 2) if (r % 2) else 0
        y0, y1 = r * rh + 2, (r + 1) * rh - 1
        for c in range(-1, cols + 1):
            x0, x1 = max(0, c * cw + off + 2), min(S, (c + 1) * cw + off - 1)
            if x1 <= x0:
                continue
            g = rng.uniform(96, 138)
            tint = rng.uniform(-6, 6)
            col = np.array([g + tint, g, g - tint * 0.6], dtype=np.float32)
            arr[y0:y1, x0:x1] = col * (0.86 + 0.26 * n[y0:y1, x0:x1, None])
            h[y0:y1, x0:x1] = 0.72 + 0.22 * n[y0:y1, x0:x1]
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)
    save_jpg(height_to_normal(h, 3.8), name.replace(".jpg", "_nor.jpg"), 82)


def make_hedge_tex(name: str, seed: int):
    S = 512
    rng = np.random.default_rng(seed)
    n = fbm_noise(S, seed, (12, 32, 64, 128))
    arr = np.zeros((S, S, 3), dtype=np.float32)
    arr[:, :, 0] = 34 + 36 * n
    arr[:, :, 1] = 66 + 68 * n
    arr[:, :, 2] = 24 + 24 * n
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    # Dense small dark/light privet leaves
    for _ in range(3800):
        x = int(rng.integers(0, S))
        y = int(rng.integers(0, S))
        rx = int(rng.integers(3, 8))
        ry = int(rng.integers(2, 6))
        sh = float(rng.uniform(0.55, 1.32))
        col = (int(min(255, 38 * sh)), int(min(255, 78 * sh)), int(min(255, 28 * sh)))
        dr.ellipse([(x - rx, y - ry), (x + rx, y + ry)], fill=col)
    save_jpg(im, name, 84)
    lum = np.asarray(im.convert("L"), dtype=np.float32) / 255.0
    save_jpg(height_to_normal(lum, 3.2), name.replace(".jpg", "_nor.jpg"), 80)


def make_wood_timber(name: str, base_rgb, seed: int):
    S = 256
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    n = fbm_noise(S, seed, (8, 24, 64))
    grain = 0.5 + 0.5 * np.sin((yy * 0.45 + n * 16.0))
    val = 0.80 + 0.26 * grain + 0.14 * (n - 0.5)
    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = np.clip(base_rgb[c] * val, 0, 255)
    save_jpg(Image.fromarray(arr.astype(np.uint8)), name, 84)


def make_awning(name: str, col_a, col_b):
    S = 256
    im = Image.new("RGB", (S, S), col_a)
    dr = ImageDraw.Draw(im)
    stripe = 32
    for x in range(0, S, stripe * 2):
        dr.rectangle([(x, 0), (x + stripe - 1, S - 1)], fill=col_b)
    # Subtle woven fabric grain
    arr = np.asarray(im, dtype=np.float32)
    n = fbm_noise(S, 777, (32, 64))
    arr *= (0.93 + 0.14 * (n[:, :, None] - 0.5))
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 84)


def load_font(size: int, bold: bool = True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered_text(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) * 0.5 - bb[0]
    ty = y0 + (y1 - y0 - th) * 0.5 - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill)


def make_sign_atlas():
    """
    2048x1024 crisp PNG signage, KVG tram stop, StVO signs & Kassel shopfront fascia atlas!
    UV convention for Blender: (u0, v0, u1, v1) where v=0 is BOTTOM of image, v=1 is TOP.
    Pixel y = (1 - v) * H.
    """
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (236, 236, 236))
    dr = ImageDraw.Draw(im)

    def px_box(u0, v0, u1, v1):
        return (int(round(u0 * W)), int(round((1.0 - v1) * H)), int(round(u1 * W)), int(round((1.0 - v0) * H)))

    # ---------------- ROW 1 (TOP HALF: v = 0.52 .. 1.00) ----------------
    # 1. KVG Tram Stop Board: Dennhaeuser Strasse (u=0.00..0.24, v=0.52..1.00)
    x0, y0, x1, y1 = px_box(0.00, 0.52, 0.24, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 246, 244), outline=(30, 50, 110), width=6)
    # Yellow/green German (H) top band
    dr.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 130], fill=(242, 198, 22))
    cx_h, cy_h = (x0 + x1) // 2, y0 + 69
    dr.ellipse([cx_h - 46, cy_h - 46, cx_h + 46, cy_h + 46], fill=(242, 198, 22), outline=(14, 108, 48), width=11)
    draw_centered_text(dr, (cx_h - 38, cy_h - 38, cx_h + 38, cy_h + 38), "H", load_font(62, True), (14, 108, 48))
    # KVG blue name banner
    dr.rectangle([x0 + 8, y0 + 138, x1 - 8, y0 + 258], fill=(16, 68, 152))
    draw_centered_text(dr, (x0 + 16, y0 + 144, x1 - 16, y0 + 198), "Dennhäuser Straße", load_font(38, True), (255, 255, 255))
    draw_centered_text(dr, (x0 + 16, y0 + 202, x1 - 16, y0 + 250), "KVG Kassel · Tram 5 · 6 · 7", load_font(26, True), (250, 214, 48))
    # Line badges + timetable mockup
    badges = [("5", (210, 32, 42)), ("6", (22, 128, 62)), ("7", (232, 122, 16)), ("N5", (28, 42, 88))]
    for bi, (lbl, col) in enumerate(badges):
        bx = x0 + 28 + bi * 110
        dr.rounded_rectangle([bx, y0 + 280, bx + 92, y0 + 340], radius=10, fill=col)
        draw_centered_text(dr, (bx, y0 + 280, bx + 92, y0 + 340), lbl, load_font(34, True), (255, 255, 255))
    dr.rectangle([x0 + 24, y0 + 362, x1 - 24, y1 - 22], fill=(232, 236, 240), outline=(140, 150, 162), width=3)
    draw_centered_text(dr, (x0 + 30, y0 + 372, x1 - 30, y0 + 412), "Richtung Baunatal / Innenstadt", load_font(24, True), (28, 36, 52))
    draw_centered_text(dr, (x0 + 30, y0 + 418, x1 - 30, y0 + 462), "Mo-Fr alle 7-10 Min · NVV", load_font(22, False), (50, 58, 70))

    # 2. KVG DFI LED Departure Display (u=0.25..0.52, v=0.78..1.00)
    x0, y0, x1, y1 = px_box(0.25, 0.78, 0.52, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(16, 19, 24), outline=(65, 72, 84), width=8)
    dr.rectangle([x0 + 14, y0 + 12, x1 - 14, y0 + 54], fill=(18, 64, 140))
    draw_centered_text(dr, (x0 + 18, y0 + 14, x1 - 18, y0 + 52), "Dennhäuser Straße   KVG", load_font(28, True), (255, 255, 255))
    rows_dfi = [
        ("5  Baunatal Großenritte", "2 min"),
        ("6  Ihringshäuser Str.", "5 min"),
        ("7  Mattenberg", "8 min"),
    ]
    for ri, (dst, mins) in enumerate(rows_dfi):
        ry = y0 + 68 + ri * 48
        dr.text((x0 + 24, ry), dst, font=load_font(26, True), fill=(255, 194, 38))
        dr.text((x1 - 115, ry), mins, font=load_font(26, True), fill=(255, 212, 64))

    # 3. StVO Zeichen 267 Verbot der Einfahrt (u=0.25..0.38, v=0.52..0.77)
    x0, y0, x1, y1 = px_box(0.25, 0.52, 0.38, 0.77)
    dr.rectangle([x0, y0, x1, y1], fill=(242, 242, 242))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rad = min(x1 - x0, y1 - y0) // 2 - 12
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(198, 22, 28), outline=(248, 248, 248), width=6)
    dr.rectangle([cx - int(rad * 0.76), cy - int(rad * 0.17), cx + int(rad * 0.76), cy + int(rad * 0.17)], fill=(250, 250, 250))

    # 4. StVO Zeichen 250 + Anlieger frei (u=0.39..0.52, v=0.52..0.77)
    x0, y0, x1, y1 = px_box(0.39, 0.52, 0.52, 0.77)
    dr.rectangle([x0, y0, x1, y1], fill=(244, 244, 242))
    cx, cy = (x0 + x1) // 2, y0 + 92
    rad = 78
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(250, 250, 250), outline=(198, 22, 28), width=22)
    # Zusatzzeichen 1020-30 Anlieger frei
    dr.rounded_rectangle([x0 + 18, y0 + 182, x1 - 18, y1 - 12], radius=8, fill=(250, 250, 250), outline=(24, 24, 24), width=5)
    draw_centered_text(dr, (x0 + 24, y0 + 186, x1 - 24, y1 - 16), "Anlieger frei", load_font(30, True), (18, 18, 18))

    # 5. StVO Zeichen 205 Yield (u=0.53..0.65, v=0.76..1.00)
    x0, y0, x1, y1 = px_box(0.53, 0.76, 0.65, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(245, 245, 245))
    tri_out = [(x0 + 14, y0 + 18), (x1 - 14, y0 + 18), ((x0 + x1) // 2, y1 - 16)]
    tri_in = [(x0 + 52, y0 + 44), (x1 - 52, y0 + 44), ((x0 + x1) // 2, y1 - 58)]
    dr.polygon(tri_out, fill=(202, 22, 28))
    dr.polygon(tri_in, fill=(250, 250, 250))

    # 6. StVO Zeichen 222 Rechts vorbei (u=0.66..0.77, v=0.76..1.00)
    x0, y0, x1, y1 = px_box(0.66, 0.76, 0.77, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(242, 242, 242))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rad = min(x1 - x0, y1 - y0) // 2 - 12
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(18, 76, 168), outline=(248, 248, 248), width=6)
    # White diagonal-down-right arrow
    dr.line([(cx - 46, cy - 46), (cx + 38, cy + 38)], fill=(252, 252, 252), width=22)
    dr.polygon([(cx + 52, cy + 52), (cx + 52, cy - 4), (cx - 4, cy + 52)], fill=(252, 252, 252))

    # 7. StVO Zeichen 201-50 Andreaskreuz (u=0.78..0.90, v=0.76..1.00)
    x0, y0, x1, y1 = px_box(0.78, 0.76, 0.90, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(242, 242, 242))
    # X arms white with red tips
    dr.line([(x0 + 26, y0 + 26), (x1 - 26, y1 - 26)], fill=(252, 252, 252), width=36)
    dr.line([(x1 - 26, y0 + 26), (x0 + 26, y1 - 26)], fill=(252, 252, 252), width=36)
    dr.line([(x0 + 26, y0 + 26), (x0 + 78, y0 + 78)], fill=(205, 22, 28), width=36)
    dr.line([(x1 - 26, y1 - 26), (x1 - 78, y1 - 78)], fill=(205, 22, 28), width=36)
    dr.line([(x1 - 26, y0 + 26), (x1 - 78, y0 + 78)], fill=(205, 22, 28), width=36)
    dr.line([(x0 + 26, y1 - 26), (x0 + 78, y1 - 78)], fill=(205, 22, 28), width=36)
    dr.line([(x0 + 26, y0 + 26), (x1 - 26, y1 - 26)], fill=(40, 40, 40), width=3)

    # 8. StVO Leitbake 605 + Zeichen 237 Radweg + Zeichen 306 + Zeichen 274-50 (u=0.91..1.00, v=0.52..1.00)
    # 605 Leitbake (u=0.91..0.955, v=0.52..1.00)
    x0, y0, x1, y1 = px_box(0.91, 0.52, 0.955, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(248, 248, 248))
    for k in range(-2, 7):
        yy = y0 + k * 90
        dr.polygon([(x0, yy), (x1, yy + 55), (x1, yy + 98), (x0, yy + 43)], fill=(206, 24, 28))
    # 306 Priority diamond (u=0.955..1.00, v=0.76..1.00)
    x0, y0, x1, y1 = px_box(0.955, 0.76, 1.00, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(244, 244, 244))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r1, r2 = 40, 27
    dr.polygon([(cx, cy - r1), (cx + r1, cy), (cx, cy + r1), (cx - r1, cy)], fill=(252, 252, 252), outline=(25, 25, 25), width=3)
    dr.polygon([(cx, cy - r2), (cx + r2, cy), (cx, cy + r2), (cx - r2, cy)], fill=(242, 188, 16))
    # 237 Radweg (u=0.955..1.00, v=0.52..0.75)
    x0, y0, x1, y1 = px_box(0.955, 0.52, 1.00, 0.75)
    dr.rectangle([x0, y0, x1, y1], fill=(242, 242, 242))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r = 40
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 76, 168), outline=(248, 248, 248), width=4)
    # Minimal crisp white bicycle icon
    dr.ellipse([cx - 26, cy + 2, cx - 6, cy + 22], outline=(252, 252, 252), width=3)
    dr.ellipse([cx + 6, cy + 2, cx + 26, cy + 22], outline=(252, 252, 252), width=3)
    dr.line([(cx - 16, cy + 12), (cx - 2, cy - 8), (cx + 12, cy - 8), (cx + 16, cy + 12), (cx - 4, cy + 12), (cx - 16, cy + 12)], fill=(252, 252, 252), width=3)

    # 9. Blue/White Mural Corner Panels + KVG Shelter Map (u=0.53..0.90, v=0.52..0.75)
    x0, y0, x1, y1 = px_box(0.53, 0.52, 0.71, 0.75)
    dr.rectangle([x0, y0, x1, y1], fill=(238, 242, 248), outline=(52, 76, 118), width=6)
    dr.rectangle([x0 + 14, y0 + 14, x1 - 14, y0 + 54], fill=(22, 82, 162))
    draw_centered_text(dr, (x0 + 18, y0 + 16, x1 - 18, y0 + 52), "KASSEL TRAMNETZ · KVG", load_font(24, True), (255, 255, 255))
    # Stylized colored tram lines on city map
    dr.line([(x0 + 40, y1 - 30), (x0 + 140, y0 + 140), (x1 - 50, y0 + 80)], fill=(210, 32, 42), width=8)
    dr.line([(x0 + 50, y0 + 110), (x0 + 170, y0 + 150), (x1 - 40, y1 - 35)], fill=(22, 132, 62), width=8)
    dr.line([(x0 + 90, y1 - 24), (x0 + 190, y0 + 120), (x1 - 80, y0 + 70)], fill=(235, 136, 18), width=7)
    for px, py in [(x0 + 140, y0 + 140), (x0 + 170, y0 + 150), (x0 + 190, y0 + 120)]:
        dr.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 255, 255), outline=(25, 25, 25), width=3)

    # Corner blue/white mural artwork (matching match3_dennhaeuser_sv.png right corner house!)
    x0, y0, x1, y1 = px_box(0.72, 0.52, 0.90, 0.75)
    dr.rectangle([x0, y0, x1, y1], fill=(42, 92, 148), outline=(242, 242, 238), width=8)
    dr.rectangle([x0 + 20, y0 + 20, x1 - 20, y1 - 75], fill=(82, 138, 192))
    dr.polygon([(x0 + 20, y1 - 75), (x0 + 140, y0 + 75), (x0 + 240, y1 - 75)], fill=(232, 212, 178))
    dr.polygon([(x0 + 180, y1 - 75), (x0 + 280, y0 + 55), (x1 - 20, y1 - 75)], fill=(198, 172, 134))
    draw_centered_text(dr, (x0 + 18, y1 - 68, x1 - 18, y1 - 18), "NIEDERZWEHREN", load_font(28, True), (250, 250, 248))

    # ---------------- ROW 2 (BOTTOM HALF: v = 0.00 .. 0.50 — SHOPFRONTS & LANDMARKS!) ----------------
    shops = [
        # (u0, v0, u1, v1, bg, fg, accent, line1, line2)
        (0.00, 0.34, 0.32, 0.50, (24, 62, 42),   (246, 224, 148), (222, 184, 72), "KIOSK ANNO 1900",           "Tabak · Zeitschriften · Kaffee"),
        (0.33, 0.34, 0.66, 0.50, (124, 28, 34),  (252, 244, 226), (236, 192, 96), "BÄCKEREI & KONDITOREI",     "Frische Brötchen · Niederzwehren"),
        (0.67, 0.34, 1.00, 0.50, (248, 248, 248),(196, 22, 28),   (22, 68, 128),  "A  WEHRTURM-APOTHEKE",      "Frankfurter Straße · Kassel"),
        (0.00, 0.17, 0.32, 0.33, (52, 34, 26),   (250, 232, 190), (218, 152, 54), "CAFÉ MÄRCHENVIERTEL",       "Espresso · Kuchen · Eiscafé"),
        (0.33, 0.17, 0.66, 0.33, (158, 32, 28),  (252, 248, 242), (240, 206, 86), "FLEISCHEREI NORDHESSEN",    "Ahle Wurscht · Warmer Imbiss"),
        (0.67, 0.17, 1.00, 0.33, (34, 42, 54),   (242, 245, 250), (146, 182, 218),"FRISEURSALON KASSEL",       "Frankfurter Straße · Damen & Herren"),
    ]
    for (u0, v0, u1, v1, bg, fg, acc, l1, l2) in shops:
        x0, y0, x1, y1 = px_box(u0, v0, u1, v1)
        dr.rectangle([x0, y0, x1, y1], fill=bg, outline=acc, width=6)
        dr.rectangle([x0 + 10, y1 - 24, x1 - 10, y1 - 10], fill=acc)
        draw_centered_text(dr, (x0 + 18, y0 + 14, x1 - 18, y0 + 88), l1, load_font(42, True), fg)
        draw_centered_text(dr, (x0 + 18, y0 + 90, x1 - 18, y1 - 28), l2, load_font(25, False), (235, 235, 235) if sum(bg) < 400 else (40, 50, 68))

    # Bottom strip (v = 0.00 .. 0.16): Landmark plaques + German Street Name Signs!
    # Elisabeth-Selbert-Haus plaque (u=0.00..0.33, v=0.00..0.16)
    x0, y0, x1, y1 = px_box(0.00, 0.00, 0.33, 0.16)
    dr.rectangle([x0, y0, x1, y1], fill=(26, 62, 118), outline=(232, 204, 128), width=6)
    draw_centered_text(dr, (x0 + 16, y0 + 14, x1 - 16, y0 + 86), "ELISABETH-SELBERT-HAUS", load_font(38, True), (255, 255, 255))
    draw_centered_text(dr, (x0 + 16, y0 + 90, x1 - 16, y1 - 16), "Frankfurter Straße 298 · Kulturhaus Niederzwehren", load_font(23, False), (238, 218, 162))

    # Christliche Gemeinde Kassel-Brueckenhof (u=0.34..0.66, v=0.00..0.16)
    x0, y0, x1, y1 = px_box(0.34, 0.00, 0.66, 0.16)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 245, 240), outline=(52, 68, 92), width=6)
    # Simple cross on left
    cx_c, cy_c = x0 + 54, (y0 + y1) // 2
    dr.rectangle([cx_c - 6, cy_c - 44, cx_c + 6, cy_c + 44], fill=(42, 62, 98))
    dr.rectangle([cx_c - 28, cy_c - 22, cx_c + 28, cy_c - 10], fill=(42, 62, 98))
    draw_centered_text(dr, (x0 + 96, y0 + 16, x1 - 14, y0 + 86), "CHRISTLICHE GEMEINDE", load_font(36, True), (32, 48, 76))
    draw_centered_text(dr, (x0 + 96, y0 + 90, x1 - 14, y1 - 16), "Kassel-Brückenhof · Brückenhofstr. 48", load_font(24, False), (78, 86, 98))

    # German white/black Street Name Signs (u=0.67..1.00, v=0.00..0.16 — 4 stacked!)
    st_names = [
        (0.67, 0.08, 0.83, 0.16, "Brückenhofstraße"),
        (0.84, 0.08, 1.00, 0.16, "Hannah-Arendt-Str."),
        (0.67, 0.00, 0.83, 0.075, "U. Bornwiesenstr."),
        (0.84, 0.00, 1.00, 0.075, "Dennhäuser Straße"),
    ]
    for (u0, v0, u1, v1, stxt) in st_names:
        x0, y0, x1, y1 = px_box(u0, v0, u1, v1)
        dr.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], radius=8, fill=(250, 250, 248), outline=(22, 22, 22), width=5)
        draw_centered_text(dr, (x0 + 10, y0 + 6, x1 - 10, y1 - 6), stxt, load_font(28, True), (18, 18, 18))

    save_png(im, "nz_sign_atlas.png")
    print("[TEX] Saved nz_sign_atlas.png (2048x1024)")


def main():
    print("=== GENERATING NIEDERZWEHREN & BRUECKENHOF BASELINE PBR TEXTURES ===")
    make_stucco("nz_stucco_cream.jpg",      (226, 218, 202), 101, make_nor=True)
    make_stucco("nz_stucco_ochre.jpg",      (214, 186, 134), 102, make_nor=False)
    make_stucco("nz_stucco_terracotta.jpg", (206, 154, 128), 103, make_nor=False)
    make_stucco("nz_stucco_sage.jpg",       (182, 192, 178), 104, make_nor=False)
    make_stucco("nz_stucco_white.jpg",      (236, 234, 228), 105, make_nor=False)
    make_brick("nz_brick_red.jpg",          (148,  66,  52), 201)
    make_roof_tiles("nz_roof_clay_red.jpg", (152,  66,  44), 301, make_nor=True)
    make_roof_tiles("nz_roof_orange.jpg",   (204,  92,  42), 302, make_nor=False)
    make_roof_tiles("nz_roof_slate_dark.jpg",( 62,  64,  68), 303, make_nor=True)
    make_roof_tiles("nz_roof_brown.jpg",    (112,  72,  48), 304, make_nor=False)
    make_plinth_stone("nz_plinth_stone.jpg", 401)
    make_sidewalk_paver("nz_sidewalk_paver.jpg", 501)
    make_cobble_tram("nz_cobble_tram.jpg", 601)
    make_hedge_tex("nz_hedge_foliage.jpg", 701)
    make_wood_timber("nz_wood_fachwerk_red.jpg",  (144,  48,  34), 801)
    make_wood_timber("nz_wood_fachwerk_dark.jpg", ( 54,  38,  28), 802)
    make_awning("nz_awning_red.jpg",  (176, 36, 36), (242, 236, 224))
    make_awning("nz_awning_blue.jpg", ( 32, 66, 124), (242, 238, 228))
    make_sign_atlas()
    tot = sum(os.path.getsize(os.path.join(TEX_DIR, f)) for f in os.listdir(TEX_DIR))
    print(f"=== TEXTURES COMPLETE: {len(os.listdir(TEX_DIR))} files, {tot/1024:.1f} KB total ===")


if __name__ == "__main__":
    main()
