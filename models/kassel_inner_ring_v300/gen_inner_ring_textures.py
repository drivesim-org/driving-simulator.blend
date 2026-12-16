#!/usr/bin/env python3
"""
Generate compact, crisp, strictly baseline JPEG (SOF0) and PNG PBR textures
and a 2048x1024 signage atlas for Wave 7 -- Kassel Historic Inner Ring.
Zero Cyrillic, zero progressive JPEG, zero WebP.
"""
import os
import random
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def save_jpg(img, name, quality=86):
    p = os.path.join(OUT_DIR, name)
    img.convert("RGB").save(p, "JPEG", quality=quality, progressive=False, optimize=True)
    return os.path.getsize(p)


def save_png(img, name):
    p = os.path.join(OUT_DIR, name)
    img.save(p, "PNG", optimize=True)
    return os.path.getsize(p)


def load_font(size, bold=True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for fp in cands:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def gen_ashlar_stone(name, base_rgb, mortar_rgb, rows=12, cols=6, jitter=16, rough_blocks=False, seed=1):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), mortar_rgb)
    dr = ImageDraw.Draw(img)
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        y0 = int(r * rh) + 2
        y1 = int((r + 1) * rh) - 2
        xoff = int((r % 2) * cw * 0.5)
        for c in range(-1, cols + 1):
            x0 = int(c * cw + xoff) + 2
            x1 = int((c + 1) * cw + xoff) - 2
            dv = rng.randint(-jitter, jitter)
            dr_c = rng.randint(-jitter // 2, jitter // 2)
            col = tuple(max(0, min(255, base_rgb[i] + dv + (dr_c if i == 0 else 0))) for i in range(3))
            dr.rectangle([x0, y0, x1, y1], fill=col)
            bx0, bx1 = max(0, x0), min(W - 1, x1)
            by0, by1 = max(0, y0), min(H - 1, y1)
            if rough_blocks and bx1 > bx0 + 2 and by1 > by0 + 2:
                for _ in range(18):
                    px = rng.randint(bx0, bx1 - 1)
                    py = rng.randint(by0, by1 - 1)
                    pw = rng.randint(4, 18)
                    ph = rng.randint(2, 6)
                    s = rng.randint(-20, 18)
                    c2 = tuple(max(0, min(255, col[i] + s)) for i in range(3))
                    dr.rectangle([px, py, min(bx1, px + pw), min(by1, py + ph)], fill=c2)
    return save_jpg(img, name)


def gen_stucco(name, base_rgb, jitter=10, seed=7):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(4200):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        w = rng.randint(3, 18)
        h = rng.randint(2, 12)
        d = rng.randint(-jitter, jitter)
        c = tuple(max(0, min(255, base_rgb[i] + d)) for i in range(3))
        dr.rectangle([x, y, x + w, y + h], fill=c)
    return save_jpg(img, name)


def gen_standing_seam_copper(name, seed=19):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (56, 146, 126))
    dr = ImageDraw.Draw(img)
    n_seams = 16
    sw = W / n_seams
    for i in range(n_seams):
        x0 = int(i * sw)
        x1 = int((i + 1) * sw)
        d = rng.randint(-12, 12)
        c = (max(0, min(255, 58 + d)), max(0, min(255, 152 + d)), max(0, min(255, 130 + d)))
        dr.rectangle([x0, 0, x1, H], fill=c)
        # Subtle vertical patina streaks
        for _ in range(14):
            sx = rng.randint(x0 + 2, max(x0 + 2, x1 - 3))
            sy = rng.randint(0, H - 60)
            sh = rng.randint(30, 140)
            dd = rng.randint(-18, 20)
            sc = (max(0, min(255, c[0] + dd)), max(0, min(255, c[1] + dd)), max(0, min(255, c[2] + dd)))
            dr.rectangle([sx, sy, sx + 2, sy + sh], fill=sc)
        # Standing seam highlight & shadow
        dr.rectangle([x0, 0, x0 + 2, H], fill=(32, 92, 78))
        dr.rectangle([x0 + 2, 0, x0 + 4, H], fill=(92, 188, 166))
    return save_jpg(img, name)


def gen_grid_tiles(name, base_rgb, line_rgb, nx=16, ny=16, jitter=8, seed=23):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), line_rgb)
    dr = ImageDraw.Draw(img)
    tw, th = W / nx, H / ny
    for j in range(ny):
        for i in range(nx):
            d = rng.randint(-jitter, jitter)
            c = tuple(max(0, min(255, base_rgb[k] + d)) for k in range(3))
            dr.rectangle([int(i * tw) + 1, int(j * th) + 1, int((i + 1) * tw) - 1, int((j + 1) * th) - 1], fill=c)
    return save_jpg(img, name)


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
    ty = y0 + (y1 - y0 - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (30, 32, 36))
    dr = ImageDraw.Draw(img)

    # Note: Pillow y=0 is TOP -> glTF v=1 is TOP!
    # We keep exact non-overlapping pixel boxes and record normalized UVs (v0=1-y1/H, v1=1-y0/H).

    # 1. rathaus_frieze: [0..1240, 0..176] -> v=[0.828..1.000]
    dr.rectangle([4, 4, 1236, 172], fill=(166, 144, 118), outline=(108, 92, 72), width=6)
    dr.rectangle([16, 16, 1224, 160], outline=(218, 198, 168), width=3)
    draw_centered(dr, (160, 20, 1080, 156), "RATHAUS  KASSEL", load_font(82, True), (58, 42, 28))
    # Small blue-and-white Kassel crest shield on left & right
    for cx in (92, 1148):
        dr.polygon([(cx - 32, 42), (cx + 32, 42), (cx + 30, 108), (cx, 138), (cx - 30, 108)], fill=(22, 82, 158), outline=(232, 202, 104))
        dr.line([(cx - 26, 56), (cx + 26, 114)], fill=(242, 242, 244), width=8)

    # 2. martinskirche_clock: [1260..1620, 0..360] -> v=[0.648..1.000]
    cx, cy, rad = 1440, 180, 166
    dr.rectangle([1260, 0, 1620, 360], fill=(38, 42, 48))
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(24, 28, 34), outline=(218, 178, 72), width=10)
    dr.ellipse([cx - rad + 22, cy - rad + 22, cx + rad - 22, cy + rad - 22], outline=(196, 156, 60), width=3)
    for k in range(12):
        a = math.radians(k * 30 - 90)
        x0, y0 = cx + int((rad - 36) * math.cos(a)), cy + int((rad - 36) * math.sin(a))
        x1, y1 = cx + int((rad - 14) * math.cos(a)), cy + int((rad - 14) * math.sin(a))
        dr.line([(x0, y0), (x1, y1)], fill=(232, 194, 86), width=8 if k % 3 == 0 else 5)
    dr.line([(cx, cy), (cx + 76, cy - 68)], fill=(238, 202, 92), width=11)
    dr.line([(cx, cy), (cx - 38, cy - 110)], fill=(238, 202, 92), width=8)
    dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(238, 202, 92))

    # 3. hbf_db_logo: [1640..2044, 0..360] -> v=[0.648..1.000]
    dr.rectangle([1644, 8, 2040, 352], fill=(216, 26, 34), outline=(244, 244, 244), width=12)
    dr.rounded_rectangle([1676, 38, 2008, 322], radius=26, fill=(216, 26, 34), outline=(248, 248, 248), width=18)
    draw_centered(dr, (1684, 48, 2000, 312), "DB", load_font(196, True), (250, 250, 250))

    # 4. hbf_hauptbahnhof (iconic glowing yellow-box sign!): [0..1240, 190..360]
    dr.rectangle([4, 194, 1236, 356], fill=(248, 212, 96), outline=(44, 44, 48), width=8)
    for lx in range(106, 1200, 102):
        dr.line([(lx, 198), (lx, 352)], fill=(140, 118, 56), width=3)
    draw_centered(dr, (18, 202, 1222, 348), "H A U P T B A H N H O F", load_font(78, True), (26, 26, 30))

    # 5. hbf_kulturbahnhof (bold red KulturBahnhof!): [0..1020, 376..556]
    dr.rectangle([4, 380, 1016, 552], fill=(34, 38, 44), outline=(72, 76, 84), width=4)
    draw_centered(dr, (18, 388, 1002, 544), "KulturBahnhof", load_font(106, True), (226, 34, 38))

    # 6. markthalle_sign (gleaming gold MARKTHALLE on warm stone!): [1036..2044, 376..556]
    dr.rectangle([1040, 380, 2040, 552], fill=(82, 68, 52), outline=(146, 124, 96), width=6)
    draw_centered(dr, (1054, 388, 2026, 544), "M A R K T H A L L E", load_font(78, True), (236, 198, 92))

    # 7. landesmuseum_sign: [0..1020, 572..740]
    dr.rectangle([4, 576, 1016, 736], fill=(214, 174, 68), outline=(112, 98, 76), width=6)
    draw_centered(dr, (16, 582, 1004, 676), "HESSISCHES LANDESMUSEUM", load_font(54, True), (42, 34, 24))
    draw_centered(dr, (16, 674, 1004, 728), "BRUEDER-GRIMM-PLATZ 5  -  KASSEL", load_font(30, False), (64, 52, 36))

    # 8. grimmwelt_sign: [1036..2044, 572..740]
    dr.rectangle([1040, 576, 2040, 736], fill=(228, 224, 214), outline=(52, 50, 46), width=6)
    draw_centered(dr, (1056, 584, 2024, 680), "GRIMMWELT KASSEL", load_font(72, True), (28, 28, 30))
    draw_centered(dr, (1056, 678, 2024, 728), "WEINBERGSTRASSE 21", load_font(30, False), (92, 88, 80))

    # 9. kvg_rathaus: [0..640, 756..1020]
    dr.rectangle([4, 760, 636, 1016], fill=(24, 68, 128), outline=(236, 196, 36), width=8)
    dr.ellipse([36, 796, 148, 908], fill=(242, 202, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (36, 796, 148, 908), "H", load_font(74, True), (20, 120, 52))
    draw_centered(dr, (164, 792, 622, 876), "Rathaus /", load_font(54, True), (248, 248, 250))
    draw_centered(dr, (164, 868, 622, 938), "Fuenffensterstr.", load_font(44, True), (242, 206, 58))
    draw_centered(dr, (30, 944, 616, 1002), "KVG  TRAM  1  3  4  5  6  8  RT", load_font(30, True), (218, 232, 248))

    # 10. treppenstrasse_sign: [656..1340, 756..1020]
    dr.rectangle([660, 760, 1336, 1016], fill=(40, 44, 52), outline=(228, 196, 48), width=8)
    draw_centered(dr, (674, 782, 1322, 878), "TREPPENSTRASSE", load_font(60, True), (248, 246, 236))
    draw_centered(dr, (674, 882, 1322, 948), "STADT CAFE  -  PASSAGE", load_font(38, True), (236, 196, 54))
    draw_centered(dr, (674, 948, 1322, 1000), "KASSEL  1953", load_font(28, False), (186, 196, 210))

    # 11. martinskirche_plaque: [1356..2044, 756..1020]
    dr.rectangle([1360, 760, 2040, 1016], fill=(54, 46, 40), outline=(74, 168, 146), width=8)
    draw_centered(dr, (1374, 786, 2026, 882), "ST. MARTINSKIRCHE", load_font(56, True), (244, 236, 218))
    draw_centered(dr, (1374, 884, 2026, 952), "MARTINSPLATZ 5  -  KASSEL", load_font(34, False), (112, 206, 184))
    draw_centered(dr, (1374, 952, 2026, 1000), "EVANGELISCHE HAUPTKIRCHE", load_font(26, False), (206, 196, 178))

    return save_png(img, "ir_sign_atlas.png")


if __name__ == "__main__":
    sizes = [
        ("ir_rathaus_sandstone.jpg", gen_ashlar_stone("ir_rathaus_sandstone.jpg", (166, 138, 112), (96, 78, 62), rows=14, cols=6, jitter=18, rough_blocks=True, seed=11)),
        ("ir_landesmuseum_yellow.jpg", gen_stucco("ir_landesmuseum_yellow.jpg", (212, 174, 76), jitter=11, seed=12)),
        ("ir_grimmwelt_stone.jpg", gen_ashlar_stone("ir_grimmwelt_stone.jpg", (206, 202, 192), (144, 140, 132), rows=22, cols=8, jitter=15, rough_blocks=True, seed=13)),
        ("ir_gothic_sandstone.jpg", gen_ashlar_stone("ir_gothic_sandstone.jpg", (142, 114, 88), (82, 66, 52), rows=16, cols=7, jitter=20, rough_blocks=True, seed=14)),
        ("ir_copper_turquoise.jpg", gen_standing_seam_copper("ir_copper_turquoise.jpg", seed=15)),
        ("ir_plaza_teal_granite.jpg", gen_grid_tiles("ir_plaza_teal_granite.jpg", (164, 176, 174), (118, 128, 126), nx=12, ny=12, jitter=9, seed=16)),
        ("ir_retro_tile_pastel.jpg", gen_grid_tiles("ir_retro_tile_pastel.jpg", (196, 194, 186), (146, 144, 138), nx=18, ny=18, jitter=7, seed=17)),
        ("ir_sign_atlas.png", gen_sign_atlas()),
    ]
    tot = sum(s for _, s in sizes)
    for n, s in sizes:
        print(f"  [TEX] {n:30s}: {s/1024:6.1f} KB")
    print(f"[TEX] Total Wave 7 textures: {tot/1024:.1f} KB ({len(sizes)} files)")
