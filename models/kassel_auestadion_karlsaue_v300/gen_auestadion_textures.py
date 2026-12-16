#!/usr/bin/env python3
"""
Generate compact, strictly baseline JPEG/PNG PBR textures and crisp 2048x1024
signage atlas for Kassel Auestadion, Nordhessen Arena / Eissporthalle, Auebad,
and Baroque Schloss Orangerie & Karlsaue Park.
ZERO WebP, ZERO progressive JPEG, ZERO Cyrillic.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img: Image.Image, name: str, quality: int = 82):
    p = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(p, format="JPEG", quality=quality, progressive=False, optimize=True)
    return p


def save_png(img: Image.Image, name: str):
    p = os.path.join(TEX_DIR, name)
    img.save(p, format="PNG", optimize=True)
    return p


def fbm(size: int, seed: int, octaves=(4, 12, 32, 64)) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0; tot = 0.0
    for f in octaves:
        g = rng.random((f, f), dtype=np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        tot += amp; amp *= 0.52
    return acc / max(tot, 1e-6)


def load_font(sz: int, bold: bool = True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, font=font, fill=fill)


def make_pitch_turf():
    """Mowed striped stadium football pitch turf (512x512 baseline JPEG)."""
    S = 512
    n = fbm(S, 11, (8, 24, 64, 128))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    stripe = np.where((np.floor(yy / 32.0) % 2) == 0, 1.06, 0.94)
    arr = np.zeros((S, S, 3), dtype=np.float32)
    arr[:, :, 0] = (54 + 20 * n) * stripe
    arr[:, :, 1] = (114 + 34 * n) * stripe
    arr[:, :, 2] = (38 + 14 * n) * stripe
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_pitch_turf.jpg", 82)


def make_tartan_red():
    """Terracotta-red polyurethane athletics track texture."""
    S = 512
    n = fbm(S, 22, (16, 48, 128))
    rng = np.random.default_rng(23)
    gran = rng.normal(0.0, 0.05, (S, S)).astype(np.float32)
    val = 0.88 + 0.22 * (n - 0.5) + gran
    arr = np.stack([166 * val, 66 * val, 52 * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_tartan_red.jpg", 82)


def make_seats_kassel():
    """Osttribuene red stadium seating tiers with iconic white 'K A S S E L' lettering (matching ref_auestadion.jpg!)."""
    W, H = 1024, 256
    arr = np.zeros((H, W, 3), dtype=np.float32)
    # 16 horizontal concrete/seat tiers with red plastic bucket seats
    for y in range(H):
        row_phase = (y % 16) / 16.0
        sh = 0.72 + 0.34 * (1.0 - abs(row_phase - 0.45) * 1.4)
        arr[y, :, 0] = 188 * sh
        arr[y, :, 1] = 62 * sh
        arr[y, :, 2] = 52 * sh
    # Subtle vertical seat dividers every 8 px
    arr[:, ::8, :] *= 0.84
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    # 4 pale concrete radial stair aisles dividing blocks!
    for ax in (130, 345, 675, 890):
        dr.rectangle([ax - 10, 0, ax + 10, H], fill=(192, 188, 180))
    # BOLD WHITE "K A S S E L" spelled across the center seating block!
    fnt = load_font(126, True)
    draw_centered(dr, (220, 42, 804, 214), "K A S S E L", fnt, (245, 244, 240))
    # Re-apply subtle horizontal row shading over letters so it looks like real white seats!
    a2 = np.asarray(im, dtype=np.float32)
    for y in range(0, H, 16):
        a2[y:y + 3, :, :] *= 0.76
    save_jpg(Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8)), "ak_seats_kassel.jpg", 84)


def make_ribbed_metal(name: str, base_rgb, ribs: int = 32, seed: int = 31):
    S = 512
    n = fbm(S, seed, (8, 32, 64))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rib = 0.86 + 0.16 * np.sin((xx / S) * ribs * 2.0 * math.pi)
    val = rib * (0.92 + 0.14 * (n - 0.5))
    arr = np.stack([base_rgb[0] * val, base_rgb[1] * val, base_rgb[2] * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)


def make_solar_pv():
    S = 256
    im = Image.new("RGB", (S, S), (22, 34, 58))
    dr = ImageDraw.Draw(im)
    for x in range(0, S, 32):
        dr.line([(x, 0), (x, S)], fill=(155, 168, 188), width=2)
    for y in range(0, S, 64):
        dr.line([(0, y), (S, y)], fill=(155, 168, 188), width=2)
    save_jpg(im, "ak_solar_pv.jpg", 84)


def make_stucco_tex(name: str, rgb, seed: int):
    S = 512
    n = fbm(S, seed, (6, 16, 40, 96))
    val = 0.90 + 0.18 * (n - 0.5)
    arr = np.stack([rgb[0] * val, rgb[1] * val, rgb[2] * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), name, 82)


def make_copper_patina():
    S = 512
    n = fbm(S, 55, (6, 18, 48, 96))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    seam = np.where((xx % 32) < 2, 0.78, 1.0)
    arr = np.zeros((S, S, 3), dtype=np.float32)
    arr[:, :, 0] = (86 + 44 * n) * seam
    arr[:, :, 1] = (146 + 48 * n) * seam
    arr[:, :, 2] = (122 + 38 * n) * seam
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_copper_patina.jpg", 82)


def make_gravel_baroque():
    S = 512
    n = fbm(S, 66, (8, 24, 64, 128))
    rng = np.random.default_rng(67)
    speck = rng.normal(0.0, 0.055, (S, S)).astype(np.float32)
    val = 0.90 + 0.18 * (n - 0.5) + speck
    arr = np.stack([204 * val, 192 * val, 166 * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_gravel_baroque.jpg", 82)


def make_water_canal():
    S = 512
    n1 = fbm(S, 77, (4, 12, 28, 64))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rip = 0.5 + 0.5 * np.sin(yy * 0.25 + n1 * 9.0)
    val = 0.80 + 0.28 * n1 + 0.10 * rip
    arr = np.stack([34 * val, 66 * val, 62 * val], axis=-1)
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_water_canal.jpg", 82)


def make_sandstone_baroque():
    S = 512
    n = fbm(S, 88, (8, 24, 64))
    arr = np.full((S, S, 3), (156, 146, 126), dtype=np.float32)
    rows = 8; rh = S // rows
    rng = np.random.default_rng(89)
    for r in range(rows):
        y0, y1 = r * rh + 2, (r + 1) * rh - 2
        off = 48 if (r % 2) else 0
        for c in range(-1, 6):
            x0, x1 = max(0, c * 96 + off + 2), min(S, (c + 1) * 96 + off - 2)
            if x1 <= x0:
                continue
            t = rng.uniform(0.88, 1.10)
            arr[y0:y1, x0:x1] = np.array([196 * t, 184 * t, 158 * t]) * (0.90 + 0.20 * (n[y0:y1, x0:x1, None] - 0.5))
    save_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), "ak_sandstone_baroque.jpg", 82)


def make_sign_atlas():
    """2048x1024 crisp signage atlas for Auestadion, Eissporthalle, Auebad, KVG Tram & Orangerie!"""
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (240, 240, 238))
    dr = ImageDraw.Draw(im)

    def px(u0, v0, u1, v1):
        return (int(round(u0 * W)), int(round((1.0 - v1) * H)), int(round(u1 * W)), int(round((1.0 - v0) * H)))

    # 1. Auestadion LED Scoreboard (u=0.00..0.48, v=0.56..1.00)
    x0, y0, x1, y1 = px(0.00, 0.56, 0.48, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(18, 22, 28), outline=(92, 98, 108), width=10)
    dr.rectangle([x0 + 18, y0 + 18, x1 - 18, y0 + 114], fill=(188, 24, 32))
    draw_centered(dr, (x0 + 24, y0 + 22, x1 - 24, y0 + 110), "AUESTADION KASSEL", load_font(56, True), (255, 255, 255))
    draw_centered(dr, (x0 + 24, y0 + 130, x1 - 24, y0 + 212), "KSV HESSEN KASSEL   2 : 0   GAST", load_font(44, True), (255, 212, 54))
    draw_centered(dr, (x0 + 24, y0 + 236, x1 - 24, y0 + 306), "68'  LÖWEN · REGIONALLIGA SÜDWEST", load_font(32, True), (235, 242, 250))
    dr.rectangle([x0 + 36, y1 - 92, x1 - 36, y1 - 28], fill=(242, 242, 242))
    draw_centered(dr, (x0 + 40, y1 - 90, x1 - 40, y1 - 30), "TRADITION SEIT 1945 · KASSEL", load_font(32, True), (188, 24, 32))

    # 2. KVG Auestadion Tram Hub Totem (u=0.49..0.72, v=0.52..1.00)
    x0, y0, x1, y1 = px(0.49, 0.52, 0.72, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 246, 244), outline=(24, 52, 114), width=6)
    dr.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 126], fill=(242, 198, 22))
    cx, cy = (x0 + x1) // 2, y0 + 67
    dr.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=(242, 198, 22), outline=(14, 108, 48), width=11)
    draw_centered(dr, (cx - 36, cy - 36, cx + 36, cy + 36), "H", load_font(60, True), (14, 108, 48))
    dr.rectangle([x0 + 8, y0 + 134, x1 - 8, y0 + 252], fill=(16, 68, 152))
    draw_centered(dr, (x0 + 16, y0 + 140, x1 - 16, y0 + 196), "Auestadion", load_font(44, True), (255, 255, 255))
    draw_centered(dr, (x0 + 16, y0 + 200, x1 - 16, y0 + 246), "KVG · Tram 5 · 6 · RT5", load_font(26, True), (250, 214, 48))
    for bi, (lbl, col) in enumerate([("5", (210, 32, 42)), ("6", (22, 128, 62)), ("RT5", (16, 98, 178)), ("16", (124, 52, 148))]):
        bx = x0 + 24 + bi * 106
        dr.rounded_rectangle([bx, y0 + 276, bx + 92, y0 + 336], radius=10, fill=col)
        draw_centered(dr, (bx, y0 + 276, bx + 92, y0 + 336), lbl, load_font(30, True), (255, 255, 255))
    draw_centered(dr, (x0 + 20, y0 + 362, x1 - 20, y1 - 24), "Wendeschleife · Eissporthalle · Auebad", load_font(18, True), (32, 42, 58))

    # 3. KVG Auestadion LED DFI Display (u=0.73..1.00, v=0.76..1.00)
    x0, y0, x1, y1 = px(0.73, 0.76, 1.00, 1.00)
    dr.rectangle([x0, y0, x1, y1], fill=(16, 19, 24), outline=(65, 72, 84), width=8)
    dr.rectangle([x0 + 14, y0 + 12, x1 - 14, y0 + 56], fill=(18, 64, 140))
    draw_centered(dr, (x0 + 18, y0 + 14, x1 - 18, y0 + 54), "Auestadion   KVG / NVV", load_font(28, True), (255, 255, 255))
    for ri, (dst, mins) in enumerate([("5  Baunatal Großenritte", "3 min"), ("6  Wolfsanger", "4 min"), ("RT5 Melsungen", "7 min")]):
        ry = y0 + 74 + ri * 50
        dr.text((x0 + 24, ry), dst, font=load_font(26, True), fill=(255, 194, 38))
        dr.text((x1 - 115, ry), mins, font=load_font(26, True), fill=(255, 212, 64))

    # 4. KVG Orangerie Bus Stop (u=0.73..1.00, v=0.52..0.75)
    x0, y0, x1, y1 = px(0.73, 0.52, 1.00, 0.75)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 246, 244), outline=(24, 52, 114), width=6)
    dr.rectangle([x0 + 10, y0 + 10, x0 + 120, y1 - 10], fill=(242, 198, 22))
    draw_centered(dr, (x0 + 18, y0 + 20, x0 + 112, y1 - 20), "H", load_font(68, True), (14, 108, 48))
    dr.rectangle([x0 + 128, y0 + 10, x1 - 10, y1 - 10], fill=(16, 68, 152))
    draw_centered(dr, (x0 + 136, y0 + 24, x1 - 18, y0 + 116), "Orangerie", load_font(46, True), (255, 255, 255))
    draw_centered(dr, (x0 + 136, y0 + 120, x1 - 18, y1 - 24), "Karlsaue · Auedamm · Bus 16", load_font(24, True), (250, 214, 48))

    # 5. Nordhessen Arena / Eissporthalle Kassel Fascia (u=0.00..0.52, v=0.33..0.54)
    x0, y0, x1, y1 = px(0.00, 0.33, 0.52, 0.54)
    dr.rectangle([x0, y0, x1, y1], fill=(16, 54, 108), outline=(146, 196, 238), width=8)
    dr.rectangle([x0 + 12, y1 - 30, x1 - 12, y1 - 12], fill=(228, 186, 48))
    draw_centered(dr, (x0 + 24, y0 + 18, x1 - 24, y0 + 118), "NORDHESSEN ARENA", load_font(64, True), (255, 255, 255))
    draw_centered(dr, (x0 + 24, y0 + 122, x1 - 24, y1 - 36), "EISSPORTHALLE KASSEL · HOME OF THE KASSEL HUSKIES", load_font(28, True), (188, 222, 252))

    # 6. Kassel Huskies Arena Banner (u=0.53..1.00, v=0.33..0.51)
    x0, y0, x1, y1 = px(0.53, 0.33, 1.00, 0.51)
    dr.rectangle([x0, y0, x1, y1], fill=(24, 42, 74), outline=(232, 190, 56), width=8)
    draw_centered(dr, (x0 + 20, y0 + 14, x1 - 20, y0 + 102), "KASSEL HUSKIES", load_font(56, True), (255, 255, 255))
    draw_centered(dr, (x0 + 20, y0 + 106, x1 - 20, y1 - 18), "AM AUESTADION 1 · DEL2 EISHOCKEY", load_font(28, True), (242, 204, 72))

    # 7. Auebad Kassel Fascia (u=0.00..0.48, v=0.16..0.32)
    x0, y0, x1, y1 = px(0.00, 0.16, 0.48, 0.32)
    dr.rectangle([x0, y0, x1, y1], fill=(18, 118, 168), outline=(244, 248, 252), width=6)
    draw_centered(dr, (x0 + 20, y0 + 12, x1 - 20, y0 + 92), "AUEBAD KASSEL", load_font(54, True), (255, 255, 255))
    draw_centered(dr, (x0 + 20, y0 + 96, x1 - 20, y1 - 14), "Hallen- & Freibad · Sauna · Damaschkestraße 25", load_font(26, False), (222, 244, 255))

    # 8. Auestadion Main Gate Fascia (u=0.49..1.00, v=0.16..0.32)
    x0, y0, x1, y1 = px(0.49, 0.16, 1.00, 0.32)
    dr.rectangle([x0, y0, x1, y1], fill=(184, 24, 32), outline=(250, 250, 250), width=6)
    draw_centered(dr, (x0 + 20, y0 + 12, x1 - 20, y0 + 92), "AUESTADION · HAUPTEINGANG", load_font(50, True), (255, 255, 255))
    draw_centered(dr, (x0 + 20, y0 + 96, x1 - 20, y1 - 14), "KSV HESSEN KASSEL · Damaschkestraße / Frankfurter Straße", load_font(25, False), (255, 232, 232))

    # 9. Schloss Orangerie Baroque Heritage Board (u=0.00..0.58, v=0.00..0.15)
    x0, y0, x1, y1 = px(0.00, 0.00, 0.58, 0.15)
    dr.rectangle([x0, y0, x1, y1], fill=(26, 46, 84), outline=(232, 198, 108), width=6)
    draw_centered(dr, (x0 + 20, y0 + 10, x1 - 20, y0 + 82), "SCHLOSS ORANGERIE KASSEL", load_font(48, True), (252, 236, 182))
    draw_centered(dr, (x0 + 20, y0 + 86, x1 - 20, y1 - 12), "Astronomisch-Physikalisches Kabinett · Staatspark Karlsaue", load_font(26, False), (242, 244, 248))

    # 10. Marmorbad Plaque (u=0.59..1.00, v=0.00..0.15)
    x0, y0, x1, y1 = px(0.59, 0.00, 1.00, 0.15)
    dr.rectangle([x0, y0, x1, y1], fill=(246, 242, 230), outline=(176, 138, 62), width=6)
    draw_centered(dr, (x0 + 18, y0 + 10, x1 - 18, y0 + 82), "MARMORBAD KASSEL", load_font(44, True), (48, 42, 34))
    draw_centered(dr, (x0 + 18, y0 + 86, x1 - 18, y1 - 12), "Barockpavillon · 1722–1728 · Karlsaue", load_font(25, False), (92, 82, 66))

    save_png(im, "ak_sign_atlas.png")
    print("[TEX] Saved ak_sign_atlas.png (2048x1024)")


def main():
    print("=== GENERATING AUESTADION, EISSPORTHALLE & ORANGERIE PBR TEXTURES ===")
    make_pitch_turf()
    make_tartan_red()
    make_seats_kassel()
    make_ribbed_metal("ak_arena_roof.jpg",       (206, 196, 174), ribs=40, seed=31)
    make_ribbed_metal("ak_arena_wall_white.jpg", (232, 234, 236), ribs=48, seed=32)
    make_ribbed_metal("ak_arena_wall_blue.jpg",  ( 26,  72, 128), ribs=36, seed=33)
    make_solar_pv()
    make_stucco_tex("ak_baroque_yellow.jpg",     (228, 194, 102), 41)
    make_stucco_tex("ak_baroque_cream.jpg",      (242, 236, 218), 42)
    make_copper_patina()
    make_gravel_baroque()
    make_water_canal()
    make_sandstone_baroque()
    make_sign_atlas()
    tot = sum(os.path.getsize(os.path.join(TEX_DIR, f)) for f in os.listdir(TEX_DIR))
    print(f"=== TEXTURES COMPLETE: {len(os.listdir(TEX_DIR))} files, {tot/1024:.1f} KB total ===")


if __name__ == "__main__":
    main()
