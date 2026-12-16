#!/usr/bin/env python3
"""
Generate high-resolution architectural PBR textures for DriveSim 3.0.0
Big-4 German Hero Landmarks (strictly baseline JPEG, 0 progressive SOF2, 0 Cyrillic).
Combines real Poly Haven PBR maps with bespoke architectural detail atlases.
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/germany_hero_landmarks/textures"
os.makedirs(OUT_DIR, exist_ok=True)

PH_SANDSTONE_04 = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300/textures/polyhaven/sandstone_blocks_04_diff.jpg"
PH_SANDSTONE_04_N = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300/textures/polyhaven/sandstone_blocks_04_nor.jpg"
PH_SANDSTONE_05 = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300/textures/polyhaven/sandstone_blocks_05_diff.jpg"
PH_CHURCH_STONE = "/home/user/Documents/driving-simulator.blend/models/kassel_autobahn_wave12_v300/textures/w12_church_stone.jpg"
PH_CONCRETE = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300/textures/polyhaven/concrete_wall_008_diff.jpg"
PH_METAL = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300/textures/polyhaven/metal_plate_diff.jpg"
PH_VERDIGRIS = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300/textures/polyhaven/green_metal_rust_diff.jpg"
PH_COBBLESTONE = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300/textures/polyhaven/cobblestone_02_diff.jpg"


def save_baseline_jpg(img: Image.Image, name: str, quality: int = 86):
    path = os.path.join(OUT_DIR, name)
    img.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)
    print(f"Wrote {name} ({img.size[0]}x{img.size[1]}, {os.path.getsize(path)//1024} KB)")


def load_font(size: int, bold: bool = True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_brandenburg_sandstone_and_relief():
    """Warm cream-ochre Elbe sandstone for Brandenburger Tor + classical frieze/attic relief."""
    base = Image.open(PH_SANDSTONE_05).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    # Warm Elbe sandstone tone (golden cream-buff)
    r, g, b = base.split()
    r = r.point(lambda v: min(255, int(v * 1.12 + 16)))
    g = g.point(lambda v: min(255, int(v * 1.04 + 10)))
    b = b.point(lambda v: min(255, int(v * 0.88 + 4)))
    sand = Image.merge("RGB", (r, g, b))
    sand = ImageEnhance.Contrast(sand).enhance(0.92)
    save_baseline_jpg(sand, "de_bt_sandstone_diff.jpg", 86)

    # Classical Doric metope/triglyph frieze & Attic bas-relief strip (1024x512)
    w, h = 1024, 512
    img = sand.resize((w, h), Image.LANCZOS)
    draw = ImageDraw.Draw(img)
    # Upper half (y 0..256): Attic sculptural bas-relief panel (Triumphal Procession of Peace)
    draw.rectangle([16, 18, w - 16, 238], fill=(192, 174, 142), outline=(120, 105, 82), width=6)
    draw.rectangle([28, 30, w - 28, 226], outline=(228, 212, 182), width=3)
    # Sculpted relief figures silhouetted in warm light/shadow
    rng = random.Random(1791)
    for i in range(18):
        cx = 64 + i * 52
        cy = 135
        # Shadow side
        draw.ellipse([cx - 10, cy - 58, cx + 12, cy - 34], fill=(138, 122, 95))
        draw.polygon([(cx - 16, cy + 78), (cx - 11, cy - 30), (cx + 14, cy - 28), (cx + 18, cy + 78)], fill=(146, 130, 102))
        # Highlight carved edge
        draw.ellipse([cx - 12, cy - 60, cx + 8, cy - 36], fill=(224, 208, 178))
        draw.polygon([(cx - 18, cy + 76), (cx - 13, cy - 32), (cx + 10, cy - 30), (cx + 14, cy + 76)], fill=(214, 198, 166))
        # Drapery folds
        for f in range(-8, 10, 5):
            draw.line([(cx + f, cy - 20), (cx + f + rng.randint(-3, 3), cy + 72)], fill=(158, 142, 114), width=2)

    # Lower half (y 256..512): Triglyph & Metope frieze with guttae
    draw.rectangle([0, 256, w, 286], fill=(175, 158, 128))
    draw.rectangle([0, 480, w, 512], fill=(155, 139, 112))
    n_trig = 8
    step = w // n_trig
    for i in range(n_trig):
        tx = i * step + 10
        # Triglyph block
        draw.rectangle([tx, 286, tx + 44, 478], fill=(212, 196, 166), outline=(126, 111, 88), width=2)
        for gx in (tx + 9, tx + 21, tx + 33):
            draw.rectangle([gx, 294, gx + 5, 470], fill=(125, 110, 86))
            draw.line([(gx + 6, 294), (gx + 6, 470)], fill=(235, 220, 192), width=2)
        # Metope carved medallion between triglyphs
        mx = tx + 44 + (step - 44) // 2
        my = 382
        draw.rectangle([tx + 46, 292, tx + step - 4, 474], fill=(184, 168, 138))
        draw.ellipse([mx - 26, my - 38, mx + 26, my + 38], fill=(212, 196, 168), outline=(138, 122, 98), width=3)
        draw.ellipse([mx - 14, my - 24, mx + 14, my + 24], fill=(166, 150, 122))
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    save_baseline_jpg(img, "de_bt_relief_frieze.jpg", 86)

    # Patinated verdigris bronze for Quadriga
    vb = Image.open(PH_VERDIGRIS).convert("RGB").resize((512, 512), Image.LANCZOS)
    r, g, b = vb.split()
    r = r.point(lambda v: int(v * 0.65 + 22))
    g = g.point(lambda v: min(255, int(v * 0.96 + 34)))
    b = b.point(lambda v: min(255, int(v * 0.85 + 28)))
    vb = Image.merge("RGB", (r, g, b))
    save_baseline_jpg(vb, "de_bt_quadriga_bronze.jpg", 86)


def gen_fernsehturm_and_weltzeituhr():
    """Faceted reflective stainless steel sphere texture + Urania-Weltzeituhr 24-city drum atlas."""
    # 1. Faceted stainless-steel sphere panels (1024x1024)
    w, h = 1024, 1024
    metal = Image.open(PH_METAL).convert("RGB").resize((w, h), Image.LANCZOS)
    metal = ImageEnhance.Brightness(metal).enhance(1.55)
    metal = ImageEnhance.Color(metal).enhance(0.18)
    draw = ImageDraw.Draw(metal)
    cols, rows = 16, 12
    cw, rh = w / cols, h / rows
    rng = random.Random(1969)
    for row in range(rows):
        for col in range(cols):
            x0, y0 = col * cw, row * rh
            x1, y1 = (col + 1) * cw, (row + 1) * rh
            xm, ym = (x0 + x1) * 0.5, (y0 + y1) * 0.5
            # Pyramid-faceted 4 triangles per stainless-steel panel (authentic Fernsehturm cladding!)
            shades = [
                (224 + rng.randint(-8, 8), 229 + rng.randint(-8, 8), 236 + rng.randint(-6, 6)),
                (176 + rng.randint(-10, 10), 182 + rng.randint(-10, 10), 190 + rng.randint(-8, 8)),
                (148 + rng.randint(-10, 10), 154 + rng.randint(-10, 10), 162 + rng.randint(-8, 8)),
                (204 + rng.randint(-8, 8), 210 + rng.randint(-8, 8), 218 + rng.randint(-6, 6)),
            ]
            draw.polygon([(x0, y0), (x1, y0), (xm, ym)], fill=shades[0])
            draw.polygon([(x1, y0), (x1, y1), (xm, ym)], fill=shades[1])
            draw.polygon([(x1, y1), (x0, y1), (xm, ym)], fill=shades[2])
            draw.polygon([(x0, y1), (x0, y0), (xm, ym)], fill=shades[3])
            draw.rectangle([x0, y0, x1, y1], outline=(92, 98, 106), width=2)
            draw.line([(x0, y0), (x1, y1)], fill=(120, 126, 134), width=1)
            draw.line([(x1, y0), (x0, y1)], fill=(120, 126, 134), width=1)
    # Blend subtly with brushed metal grain
    base_m = Image.open(PH_METAL).convert("RGB").resize((w, h), Image.LANCZOS)
    base_m = ImageEnhance.Brightness(base_m).enhance(1.65)
    base_m = ImageEnhance.Color(base_m).enhance(0.10)
    out = Image.blend(metal, base_m, 0.22)
    save_baseline_jpg(out, "de_fernsehturm_sphere_steel.jpg", 88)

    # 2. Fernsehturm dark sloped panoramic window belt (1024x256)
    ww, wh = 1024, 256
    win = Image.new("RGB", (ww, wh), (24, 34, 48))
    wd = ImageDraw.Draw(win)
    # Warm interior ceiling strip + horizon reflection gradient
    for y in range(wh):
        t = y / wh
        if t < 0.14 or t > 0.86:
            c = (155, 162, 170)
        elif t < 0.42:
            c = (int(42 + 48 * t), int(58 + 55 * t), int(82 + 65 * t))
        else:
            c = (int(28 + 38 * (1 - t)), int(36 + 34 * (1 - t)), int(44 + 28 * (1 - t)))
        wd.line([(0, y), (ww, y)], fill=c)
    # Subtle warm interior lighting silhouettes inside Tele-Cafe / Observation Deck
    n_bays = 30
    bw = ww / n_bays
    for i in range(n_bays):
        bx0 = int(i * bw)
        bx1 = int((i + 1) * bw)
        wd.rectangle([bx0 + 6, 46, bx1 - 6, 86], fill=(115, 102, 78))
        wd.rectangle([bx0 + 4, 150, bx1 - 4, 198], fill=(34, 42, 54))
        wd.rectangle([bx0 - 2, 0, bx0 + 3, wh], fill=(168, 175, 184))
    save_baseline_jpg(win, "de_fernsehturm_window_belt.jpg", 86)

    # 3. Urania-Weltzeituhr 24-sided aluminum drum texture (2048x512)
    uw, uh = 2048, 512
    uimg = Image.new("RGB", (uw, uh), (190, 194, 198))
    ud = ImageDraw.Draw(uimg)
    # Brushed anodized aluminum top & bottom zones + golden-amber rotating 24h band in center
    ud.rectangle([0, 0, uw, 212], fill=(184, 188, 194))
    ud.rectangle([0, 212, uw, 224], fill=(60, 62, 66))
    ud.rectangle([0, 224, uw, 300], fill=(214, 176, 88))  # iconic rotating golden 24h ring!
    ud.rectangle([0, 300, uw, 312], fill=(60, 62, 66))
    ud.rectangle([0, 312, uw, uh], fill=(176, 180, 186))
    # Top/bottom brushed frames
    ud.rectangle([0, 0, uw, 18], fill=(120, 124, 130))
    ud.rectangle([0, uh - 18, uw, uh], fill=(112, 116, 122))

    zones = [
        ("LONDON", "LISBON", "CASABLANCA"),
        ("BERLIN", "PARIS", "ROM"),
        ("ATHEN", "KAIRO", "KAPSTADT"),
        ("MOSKAU", "BAGDAD", "NAIROBI"),
        ("BAKU", "DUBAI", "TBILISI"),
        ("KARATSCHI", "TASCHKENT", "PERM"),
        ("ALMATY", "DHAKA", "OMSK"),
        ("BANGKOK", "JAKARTA", "HANOI"),
        ("PEKING", "SHANGHAI", "MANILA"),
        ("TOKIO", "SEOUL", "PJONGJANG"),
        ("SYDNEY", "MELBOURNE", "WLADIWOST."),
        ("MAGADAN", "NOUMEA", "HONIARA"),
        ("AUCKLAND", "SUVA", "KAMTSCHAT."),
        ("APIA", "NUKUALOFA", "MIDWAY"),
        ("HONOLULU", "PAPEETE", "RAROTONGA"),
        ("ANCHORAGE", "NOME", "JUNEAU"),
        ("LOS ANG.", "SAN FRAN.", "VANCOUVER"),
        ("DENVER", "EDMONTON", "PHOENIX"),
        ("MEXIKO", "CHICAGO", "HAVANNA"),
        ("NEW YORK", "LIMA", "MONTREAL"),
        ("CARACAS", "SANTIAGO", "LA PAZ"),
        ("RIO DE J.", "BUENOS A.", "BRASILIA"),
        ("S.GEORGIEN", "RECIFE", "FERNANDO"),
        ("AZOREN", "KAP VERD.", "PRAIA"),
    ]
    f_city = load_font(15, bold=True)
    f_hour = load_font(34, bold=True)
    col_w = uw / 24.0
    for i, (c1, c2, c3) in enumerate(zones):
        x0 = int(i * col_w)
        x1 = int((i + 1) * col_w)
        xc = int((x0 + x1) * 0.5)
        # Vertical panel seam
        ud.line([(x0, 0), (x0, uh)], fill=(96, 100, 106), width=3)
        ud.line([(x0 + 3, 0), (x0 + 3, uh)], fill=(220, 224, 228), width=2)
        # Highlight Berlin panel slightly
        if c1 == "BERLIN":
            ud.rectangle([x0 + 5, 22, x1 - 3, 208], fill=(208, 212, 218))
            ud.rectangle([x0 + 5, 316, x1 - 3, uh - 22], fill=(204, 208, 214))
        # Hour number on golden rotating band (1..24)
        hr_str = str((i + 12) % 24 or 24)
        ud.text((xc, 262), hr_str, fill=(32, 26, 18), font=f_hour, anchor="mm")
        # City names above and below
        ud.text((xc, 78), c1, fill=(34, 38, 44), font=f_city, anchor="mm")
        ud.text((xc, 148), c2, fill=(44, 48, 54), font=f_city, anchor="mm")
        ud.text((xc, 375), c3, fill=(38, 42, 48), font=f_city, anchor="mm")
        ud.text((xc, 438), f"UTC{(i - 1):+d}" if i <= 13 else f"UTC{(i - 25):+d}", fill=(68, 72, 78), font=f_city, anchor="mm")
    save_baseline_jpg(uimg, "de_weltzeituhr_cities.jpg", 88)

    # 4. Crisp architectural concrete for Fernsehturm shaft
    conc = Image.open(PH_CONCRETE).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    conc = ImageEnhance.Brightness(conc).enhance(1.16)
    conc = ImageEnhance.Color(conc).enhance(0.65)
    cd = ImageDraw.Draw(conc)
    # Subtle horizontal slip-form pour joints & vertical ribs
    for y in range(0, 1024, 64):
        cd.line([(0, y), (1024, y)], fill=(154, 154, 150), width=2)
    for x in range(0, 1024, 64):
        cd.line([(x, 0), (x, 1024)], fill=(168, 168, 164), width=1)
    save_baseline_jpg(conc, "de_fernsehturm_concrete.jpg", 85)


def gen_frankfurt_textures():
    """Silver-aluminum curtain wall for Commerzbank, deep cobalt-blue glass for Main Tower,
    and banded dark-glass/white-spandrel facade for Eurotower."""
    # 1. Commerzbank silver-aluminum & neutral reflective glass curtain wall (1024x1024)
    w, h = 1024, 1024
    cb = Image.new("RGB", (w, h), (168, 178, 188))
    d = ImageDraw.Draw(cb)
    rng = random.Random(1997)
    floors = 12
    bays = 16
    fh = h / floors
    bw = w / bays
    for fl in range(floors):
        y0 = int(fl * fh)
        y1 = int((fl + 1) * fh)
        # Silver aluminum spandrel band
        d.rectangle([0, y0, w, y0 + int(fh * 0.28)], fill=(198, 204, 210))
        d.line([(0, y0 + int(fh * 0.28)), (w, y0 + int(fh * 0.28))], fill=(120, 128, 136), width=2)
        for b in range(bays):
            x0 = int(b * bw)
            x1 = int((b + 1) * bw)
            # Subtle sky reflection + random lit office interiors
            lit = rng.random() < 0.22
            if lit:
                gc = (188 + rng.randint(-12, 12), 182 + rng.randint(-12, 12), 156 + rng.randint(-10, 10))
            else:
                v = rng.randint(-14, 16)
                gc = (max(40, 92 + v), max(55, 114 + v), max(75, 136 + v))
            d.rectangle([x0 + 3, y0 + int(fh * 0.30), x1 - 3, y1 - 3], fill=gc)
            # Subtle diagonal sky sheen
            d.polygon([(x0 + 3, y0 + int(fh * 0.30)), (x1 - 3, y0 + int(fh * 0.30)), (x0 + 3, y0 + int(fh * 0.65))],
                      fill=(min(255, gc[0] + 22), min(255, gc[1] + 24), min(255, gc[2] + 28)))
            # Vertical crisp aluminum mullion
            d.rectangle([x0 - 2, y0, x0 + 3, y1], fill=(210, 216, 222))
    save_baseline_jpg(cb, "de_ffm_commerzbank_glass.jpg", 86)

    # 2. Main Tower deep reflective sapphire-blue cylindrical glass curtain wall (1024x1024)
    mt = Image.new("RGB", (w, h), (38, 76, 118))
    md = ImageDraw.Draw(mt)
    rng = random.Random(1999)
    floors = 16
    bays = 24
    fh = h / floors
    bw = w / bays
    for fl in range(floors):
        y0 = int(fl * fh)
        y1 = int((fl + 1) * fh)
        # Sleek blue-steel horizontal shadow spandrel
        md.rectangle([0, y0, w, y0 + int(fh * 0.22)], fill=(30, 56, 88))
        for b in range(bays):
            x0 = int(b * bw)
            x1 = int((b + 1) * bw)
            v = rng.randint(-14, 22)
            # Characteristic Main Tower bright cyan-sapphire glass reflection
            gc = (max(25, 58 + v), max(60, 118 + v), max(105, 174 + v))
            if rng.random() < 0.14:
                gc = (118, 152, 176)
            md.rectangle([x0 + 2, y0 + int(fh * 0.24), x1 - 2, y1 - 2], fill=gc)
            md.rectangle([x0 - 1, y0, x0 + 2, y1], fill=(138, 168, 196))
    save_baseline_jpg(mt, "de_ffm_maintower_glass.jpg", 86)

    # 3. Eurotower crisp alternating pale-silver horizontal spandrels & dark-navy ribbon windows
    et = Image.new("RGB", (w, h), (186, 194, 202))
    ed = ImageDraw.Draw(et)
    rng = random.Random(1977)
    floors = 16
    bays = 20
    fh = h / floors
    bw = w / bays
    for fl in range(floors):
        y0 = int(fl * fh)
        y1 = int((fl + 1) * fh)
        # Signature wide light-silver horizontal spandrel fascia of Eurotower
        ed.rectangle([0, y0, w, y0 + int(fh * 0.44)], fill=(208, 214, 220))
        ed.line([(0, y0 + int(fh * 0.44)), (w, y0 + int(fh * 0.44))], fill=(96, 108, 122), width=2)
        for b in range(bays):
            x0 = int(b * bw)
            x1 = int((b + 1) * bw)
            v = rng.randint(-10, 14)
            gc = (36 + v, 56 + v, 86 + v)
            if rng.random() < 0.18:
                gc = (146, 148, 134)
            ed.rectangle([x0 + 2, y0 + int(fh * 0.46), x1 - 2, y1 - 2], fill=gc)
            ed.line([(x0, y0 + int(fh * 0.44)), (x0, y1)], fill=(122, 132, 142), width=2)
    save_baseline_jpg(et, "de_ffm_eurotower_glass.jpg", 86)


def gen_koelner_dom_textures():
    """Authentic dark weathered Cologne trachyte/sandstone + Gothic West window tracery & openwork spire."""
    # 1. Dark weathered Cologne Cathedral Gothic stone (1024x1024)
    st = Image.open(PH_SANDSTONE_04).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    ch = Image.open(PH_CHURCH_STONE).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    blended = Image.blend(st, ch, 0.42)
    # Authentic dark charcoal-taupe / sooty weathered Drachenfels trachyte patina (iconic Koelner Dom!)
    r, g, b = blended.split()
    r = r.point(lambda v: int(v * 0.48 + 18))
    g = g.point(lambda v: int(v * 0.46 + 17))
    b = b.point(lambda v: int(v * 0.43 + 16))
    dark_dom = Image.merge("RGB", (r, g, b))
    dark_dom = ImageEnhance.Contrast(dark_dom).enhance(1.18)
    # Subtle vertical rain-streaking weathering
    dd = ImageDraw.Draw(dark_dom)
    rng = random.Random(1248)
    for _ in range(180):
        sx = rng.randint(0, 1023)
        sy = rng.randint(0, 700)
        ln = rng.randint(90, 320)
        dd.line([(sx, sy), (sx + rng.randint(-2, 2), sy + ln)], fill=(42, 40, 38), width=rng.randint(1, 3))
    dark_dom = dark_dom.filter(ImageFilter.GaussianBlur(radius=0.5))
    save_baseline_jpg(dark_dom, "de_koeln_dark_gothic_stone.jpg", 86)

    # 2. Slightly lighter carved Gothic detail sandstone (for mullions, pinnacles, crockets, portals)
    r2, g2, b2 = blended.split()
    r2 = r2.point(lambda v: int(v * 0.64 + 26))
    g2 = g2.point(lambda v: int(v * 0.61 + 24))
    b2 = b2.point(lambda v: int(v * 0.56 + 22))
    detail_dom = Image.merge("RGB", (r2, g2, b2))
    save_baseline_jpg(detail_dom, "de_koeln_carved_stone.jpg", 86)

    # 3. High-Gothic pointed lancet & stained-glass tracery window atlas (1024x1024)
    w, h = 1024, 1024
    tr = Image.new("RGB", (w, h), (22, 24, 30))
    td = ImageDraw.Draw(tr)
    # Stained glass jewel background (deep cobalt, crimson, amber, emerald leaded diamonds)
    rng = random.Random(1880)
    jewels = [(38, 62, 118), (118, 36, 44), (142, 108, 42), (38, 92, 74), (48, 44, 72)]
    cell = 24
    for gy in range(0, h, cell):
        for gx in range(0, w, cell):
            jc = rng.choice(jewels)
            td.rectangle([gx + 2, gy + 2, gx + cell - 2, gy + cell - 2], fill=jc, outline=(18, 18, 22), width=2)
    # Stone gothic mullions & pointed arches (4 main lancet bays + grand rose tracery wheel at top)
    stone_c = (116, 110, 102)
    stone_hi = (146, 138, 128)
    stone_sh = (56, 52, 48)
    # Border frame
    td.rectangle([0, 0, w, 26], fill=stone_c)
    td.rectangle([0, h - 26, w, h], fill=stone_c)
    td.rectangle([0, 0, 26, h], fill=stone_c)
    td.rectangle([w - 26, 0, w, h], fill=stone_c)
    # Vertical primary & secondary stone mullions
    for x in (128, 256, 384, 512, 640, 768, 896):
        mw = 18 if x in (256, 512, 768) else 10
        td.rectangle([x - mw // 2, 280, x + mw // 2, h], fill=stone_c)
        td.line([(x - mw // 2, 280), (x - mw // 2, h)], fill=stone_hi, width=2)
        td.line([(x + mw // 2, 280), (x + mw // 2, h)], fill=stone_sh, width=2)
    # Horizontal transoms
    for y in (420, 680, 900):
        td.rectangle([20, y - 8, w - 20, y + 8], fill=stone_c)
    # Pointed lancet arches at top of bays
    for bx in (128, 384, 640, 896):
        td.arc([bx - 128, 220, bx + 128, 460], 180, 360, fill=stone_c, width=16)
    # Grand circular Gothic rose/quatrefoil tracery at top center
    cx, cy, rr = 512, 190, 162
    td.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=stone_c, width=22)
    td.ellipse([cx - rr + 24, cy - rr + 24, cx + rr - 24, cy + rr - 24], outline=stone_hi, width=6)
    for k in range(12):
        ang = k * math.pi / 6.0
        px = cx + int(math.cos(ang) * (rr - 14))
        py = cy + int(math.sin(ang) * (rr - 14))
        td.line([(cx, cy), (px, py)], fill=stone_c, width=10)
        fx = cx + int(math.cos(ang + math.pi / 12.0) * (rr * 0.65))
        fy = cy + int(math.sin(ang + math.pi / 12.0) * (rr * 0.65))
        td.ellipse([fx - 26, fy - 26, fx + 26, fy + 26], outline=stone_c, width=8)
    td.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(162, 126, 54), outline=stone_c, width=10)
    save_baseline_jpg(tr, "de_koeln_tracery_window.jpg", 86)

    # 4. Openwork Gothic spire lattice tracery (dark void pierced by stone quatrefoils/ribs)
    sp = dark_dom.copy()
    sd = ImageDraw.Draw(sp)
    for row in range(8):
        for col in range(8):
            x0, y0 = col * 128, row * 128
            # Deep dark openwork aperture inside each Gothic tracery diamond
            sd.polygon([(x0 + 64, y0 + 14), (x0 + 114, y0 + 64), (x0 + 64, y0 + 114), (x0 + 14, y0 + 64)],
                       fill=(22, 22, 26), outline=(128, 122, 114), width=8)
            sd.ellipse([x0 + 40, y0 + 40, x0 + 88, y0 + 88], outline=(136, 130, 120), width=6)
            # Pointed lancet arch rib
            sd.line([(x0 + 64, y0), (x0 + 128, y0 + 64)], fill=(144, 138, 128), width=5)
            sd.line([(x0 + 64, y0), (x0, y0 + 64)], fill=(144, 138, 128), width=5)
    save_baseline_jpg(sp, "de_koeln_spire_openwork.jpg", 86)

    # 5. Patinated weathered lead-grey / verdigris cathedral roof
    rf = Image.open(PH_VERDIGRIS).convert("RGB").resize((512, 512), Image.LANCZOS)
    r, g, b = rf.split()
    r = r.point(lambda v: int(v * 0.45 + 34))
    g = g.point(lambda v: int(v * 0.56 + 44))
    b = b.point(lambda v: int(v * 0.52 + 40))
    rf = Image.merge("RGB", (r, g, b))
    rd = ImageDraw.Draw(rf)
    for x in range(0, 512, 16):
        rd.line([(x, 0), (x, 512)], fill=(54, 66, 62), width=2)
    save_baseline_jpg(rf, "de_koeln_roof_patina.jpg", 85)


if __name__ == "__main__":
    gen_brandenburg_sandstone_and_relief()
    gen_fernsehturm_and_weltzeituhr()
    gen_frankfurt_textures()
    gen_koelner_dom_textures()
    print("All Big-4 German Hero architectural textures generated cleanly.")
