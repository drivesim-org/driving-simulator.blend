#!/usr/bin/env python3
"""
Procedural PBR texture and 1:1 signage atlas generator for Kassel Hauptbahnhof /
Kulturbahnhof v2 (Rainer-Dierichs-Platz 1, 34117 Kassel).

Generates strictly baseline JPEG images (progressive=False, optimize=False, 0 WebP,
0 SOF2) so DriveSim's stb_image loader and glTF pipeline stay 100% compliant.
Run with system python3 BEFORE launching headless Blender.
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_kulturbahnhof_v2"
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def save_baseline_jpg(img: Image.Image, name: str, quality: int = 86):
    path = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=False)
    kb = os.path.getsize(path) / 1024.0
    print(f"  [TEX] {name:28s} {img.size[0]}x{img.size[1]}  {kb:6.1f} KB")
    return path


def load_font(size: int, bold: bool = True, italic: bool = False):
    candidates = []
    if bold and italic:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
        ]
    elif bold:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
    else:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def gen_wood_vault():
    """Warm honey-cedar acoustic slatted timber ceiling for RegioTram arch canopy."""
    W, H = 1024, 1024
    rng = random.Random(42)
    img = Image.new("RGB", (W, H), (178, 126, 76))
    dr = ImageDraw.Draw(img)
    n_slats = 32
    slat_w = W / n_slats
    for i in range(n_slats):
        x0 = int(i * slat_w)
        x1 = int((i + 1) * slat_w)
        tone = rng.randint(-14, 14)
        r = max(110, min(220, 186 + tone))
        g = max(75, min(175, 134 + int(tone * 0.8)))
        b = max(40, min(120, 82 + int(tone * 0.6)))
        dr.rectangle([x0 + 3, 0, x1 - 2, H], fill=(r, g, b))
        # Subtle vertical wood grain streaks
        for s in range(6):
            gx = rng.randint(x0 + 4, max(x0 + 5, x1 - 3))
            dg = rng.randint(-12, 10)
            dr.line([(gx, 0), (gx, H)], fill=(r + dg, g + int(dg * 0.8), b + int(dg * 0.6)), width=1)
        # Dark acoustic groove between slats
        dr.rectangle([x0, 0, x0 + 3, H], fill=(42, 30, 20))
        dr.rectangle([x1 - 2, 0, x1, H], fill=(55, 38, 25))
        # Occasional butt joint across slat
        jy = rng.randint(80, H - 80)
        dr.line([(x0 + 3, jy), (x1 - 2, jy)], fill=(70, 48, 30), width=2)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.4))
    save_baseline_jpg(img, "kb_wood_vault.jpg", 85)


def gen_teal_plaza():
    """Iconic mint/teal-green resin-aggregate paving of Rainer-Dierichs-Platz."""
    W, H = 1024, 1024
    rng = random.Random(101)
    img = Image.new("RGB", (W, H), (146, 184, 168))
    px = img.load()
    for y in range(H):
        for x in range(W):
            n = rng.randint(-10, 10)
            # Subtle aggregate grain
            sp = rng.randint(-18, 18) if rng.random() < 0.08 else 0
            r = max(0, min(255, 145 + n + sp))
            g = max(0, min(255, 184 + n + sp))
            b = max(0, min(255, 168 + n + sp))
            px[x, y] = (r, g, b)
    dr = ImageDraw.Draw(img)
    # Subtle expansion joint grid every 256 px (matching real Rainer-Dierichs-Platz panels)
    for k in range(0, W, 256):
        dr.line([(k, 0), (k, H)], fill=(116, 148, 136), width=2)
        dr.line([(0, k), (W, k)], fill=(116, 148, 136), width=2)
    save_baseline_jpg(img, "kb_teal_plaza.jpg", 84)


def gen_travertine():
    """Warm pale horizontal-veined 1950s German travertine limestone ashlar."""
    W, H = 512, 512
    rng = random.Random(77)
    img = Image.new("RGB", (W, H), (206, 194, 170))
    dr = ImageDraw.Draw(img)
    # Horizontal travertine bands and stone courses
    course_h = 64
    for row in range(H // course_h):
        y0 = row * course_h
        offset = (row % 2) * 64
        for col in range(-1, W // 128 + 2):
            x0 = col * 128 + offset
            t = rng.randint(-10, 10)
            base = (204 + t, 191 + t, 167 + int(t * 0.9))
            dr.rectangle([x0, y0, x0 + 127, y0 + course_h - 1], fill=base, outline=(156, 144, 122))
            for _ in range(18):
                vy = rng.randint(y0 + 2, y0 + course_h - 3)
                vx0 = rng.randint(x0 + 2, x0 + 90)
                vx1 = min(x0 + 125, vx0 + rng.randint(15, 55))
                dt = rng.randint(-16, 8)
                dr.line([(vx0, vy), (vx1, vy)], fill=(base[0] + dt, base[1] + dt, base[2] + dt), width=1)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    save_baseline_jpg(img, "kb_travertine.jpg", 85)


def gen_basalt_pave():
    """Dark basalt stone slabs and cobblestone paving bands."""
    W, H = 512, 512
    rng = random.Random(303)
    img = Image.new("RGB", (W, H), (68, 72, 76))
    dr = ImageDraw.Draw(img)
    sz = 32
    for ry in range(0, H, sz):
        off = (ry // sz % 2) * 16
        for rx in range(-sz, W + sz, sz):
            t = rng.randint(-14, 14)
            col = (72 + t, 75 + t, 79 + t)
            dr.rectangle([rx + off + 1, ry + 1, rx + off + sz - 2, ry + sz - 2], fill=col, outline=(46, 48, 52))
    save_baseline_jpg(img, "kb_basalt_pave.jpg", 84)


def gen_platform_concrete():
    """Clean German DB station concrete platform paving slabs."""
    W, H = 512, 512
    rng = random.Random(515)
    img = Image.new("RGB", (W, H), (168, 167, 162))
    dr = ImageDraw.Draw(img)
    sz = 64
    for ry in range(0, H, sz):
        for rx in range(0, W, sz):
            t = rng.randint(-9, 9)
            c = (168 + t, 166 + t, 161 + t)
            dr.rectangle([rx + 1, ry + 1, rx + sz - 2, ry + sz - 2], fill=c, outline=(132, 130, 126))
    # Subtle grain
    px = img.load()
    for y in range(H):
        for x in range(W):
            n = rng.randint(-5, 5)
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    save_baseline_jpg(img, "kb_platform_concrete.jpg", 84)


def gen_terracotta_roof():
    """Warm terracotta clay roof tiles for the 152m Suedfluegel pitched roof."""
    W, H = 512, 512
    rng = random.Random(612)
    img = Image.new("RGB", (W, H), (164, 82, 52))
    dr = ImageDraw.Draw(img)
    tw, th = 24, 32
    for row in range(H // th):
        y0 = row * th
        off = (row % 2) * (tw // 2)
        for col in range(-1, W // tw + 2):
            x0 = col * tw + off
            t = rng.randint(-14, 14)
            c = (max(90, min(215, 168 + t)), max(45, min(130, 82 + int(t * 0.6))), max(30, min(95, 52 + int(t * 0.4))))
            dr.rectangle([x0 + 1, y0 + 1, x0 + tw - 1, y0 + th - 2], fill=c)
            dr.line([(x0, y0 + th - 1), (x0 + tw, y0 + th - 1)], fill=(96, 44, 28), width=2)
            dr.line([(x0, y0), (x0, y0 + th)], fill=(118, 56, 36), width=1)
    save_baseline_jpg(img, "kb_terracotta_roof.jpg", 84)


def gen_blinds_window():
    """1950s modernist window glazing with silver aluminum horizontal Jalousien slats."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (32, 46, 62))
    dr = ImageDraw.Draw(img)
    # Subtle sky-blue to dark-interior vertical reflection gradient on lower half
    for y in range(H):
        f = y / float(H)
        r = int(42 + 28 * (1 - f))
        g = int(58 + 38 * (1 - f))
        b = int(76 + 44 * (1 - f))
        dr.line([(0, y), (W, y)], fill=(r, g, b))
    # Upper 55%: crisp silver horizontal Venetian blind slats (Raffstore / Jalousien!)
    blind_h = int(H * 0.56)
    for y in range(0, blind_h, 10):
        dr.rectangle([0, y, W, y + 6], fill=(198, 203, 208))
        dr.rectangle([0, y + 6, W, y + 8], fill=(140, 146, 154))
        dr.rectangle([0, y + 8, W, y + 10], fill=(74, 82, 92))
    # Subtle vertical ladder-cord lines on the blinds
    for cx in (W // 4, 3 * W // 4):
        dr.line([(cx, 0), (cx, blind_h)], fill=(120, 126, 134), width=2)
    # Crisp white window frame border
    dr.rectangle([0, 0, W - 1, H - 1], outline=(232, 232, 228), width=12)
    dr.line([(W // 2, 0), (W // 2, H)], fill=(224, 224, 220), width=8)
    dr.line([(0, int(H * 0.72)), (W, int(H * 0.72))], fill=(224, 224, 220), width=6)
    save_baseline_jpg(img, "kb_blinds_window.jpg", 85)


def gen_ballast():
    """Crushed dark granite railway ballast gravel."""
    W, H = 512, 512
    rng = random.Random(888)
    img = Image.new("RGB", (W, H), (88, 86, 84))
    dr = ImageDraw.Draw(img)
    for _ in range(9000):
        x = rng.randint(0, W - 6)
        y = rng.randint(0, H - 6)
        sz = rng.randint(2, 6)
        t = rng.randint(-30, 34)
        c = (max(30, min(175, 92 + t)), max(30, min(170, 88 + t)), max(28, min(165, 84 + t)))
        dr.rectangle([x, y, x + sz, y + sz], fill=c)
    save_baseline_jpg(img, "kb_ballast.jpg", 82)


def draw_clock_face(dr, cx, cy, rad, skeleton=False):
    if skeleton:
        # High-contrast 1950s skeleton wall clock (Nordfluegel & Suedfluegel!)
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(238, 236, 228), outline=(28, 30, 34), width=8)
        dr.ellipse([cx - int(rad * 0.84), cy - int(rad * 0.84), cx + int(rad * 0.84), cy + int(rad * 0.84)],
                   outline=(32, 34, 38), width=4)
        for i in range(12):
            ang = math.radians(i * 30 - 90)
            r0 = rad * 0.72
            r1 = rad * 0.96
            w = 9 if i % 3 == 0 else 5
            dr.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                     (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=(24, 26, 30), width=w)
        # Hands at 10:10
        for ang_deg, hl, hw in [(-150, 0.54, 11), (-30, 0.74, 8)]:
            a = math.radians(ang_deg)
            dr.line([(cx, cy), (cx + rad * hl * math.cos(a), cy + rad * hl * math.sin(a))], fill=(22, 24, 28), width=hw)
        dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(24, 26, 28))
    else:
        # Classic German DB station analog clock (white face, black radial ticks, red second hand)
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(246, 246, 244), outline=(48, 52, 58), width=10)
        for i in range(60):
            ang = math.radians(i * 6 - 90)
            is_hr = (i % 5 == 0)
            r0 = rad * (0.72 if is_hr else 0.84)
            r1 = rad * 0.91
            w = 8 if is_hr else 3
            dr.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                     (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=(22, 24, 28), width=w)
        # Hour hand (10:10), minute hand, red DB lollipop second hand
        for ang_deg, hl, hw, col in [(-148, 0.56, 10, (20, 22, 26)), (-30, 0.80, 7, (20, 22, 26)), (95, 0.72, 4, (215, 28, 32))]:
            a = math.radians(ang_deg)
            dr.line([(cx, cy), (cx + rad * hl * math.cos(a), cy + rad * hl * math.sin(a))], fill=col, width=hw)
        a_s = math.radians(95)
        sx, sy = cx + rad * 0.62 * math.cos(a_s), cy + rad * 0.62 * math.sin(a_s)
        dr.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(215, 28, 32))
        dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(22, 24, 28))


def gen_signage_atlas():
    """
    2048x1024 Master Signage, DFI, Clock & Interior Mural Atlas (kb_signage_atlas.jpg).
    Pixel boxes (x0, y0, x1, y1) from top-left; UV mapping in Blender uses v = 1 - y/1024.
    """
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (36, 40, 46))
    dr = ImageDraw.Draw(img)

    # 1. HAUPTBAHNHOF rooftop white backlit box (4, 4, 1140, 148)
    dr.rectangle([4, 4, 1140, 148], fill=(246, 246, 242), outline=(42, 46, 52), width=6)
    f_hbf = load_font(84, bold=False)
    text_hbf = "H A U P T B A H N H O F"
    bb = dr.textbbox((0, 0), text_hbf, font=f_hbf)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((4 + (1136 - tw) // 2, 4 + (144 - th) // 2 - 8), text_hbf, fill=(24, 26, 30), font=f_hbf)

    # 2. DB Red Rounded-Square Logo Box (1152, 4, 1404, 200)
    dr.rectangle([1152, 4, 1404, 200], fill=(224, 26, 28))
    dr.rounded_rectangle([1166, 18, 1390, 186], radius=24, fill=(224, 26, 28), outline=(252, 252, 250), width=14)
    f_db = load_font(118, bold=True)
    dr.text((1192, 34), "DB", fill=(252, 252, 250), font=f_db)

    # 3. KulturBahnhof Red Script Sign (1416, 4, 2044, 160)
    dr.rectangle([1416, 4, 2044, 160], fill=(248, 247, 242), outline=(220, 218, 212), width=2)
    f_kb = load_font(76, bold=True, italic=True)
    dr.text((1442, 38), "KulturBahnhof", fill=(214, 28, 34), font=f_kb)

    # 4. CARICATURA Red Wall Lettering (4, 160, 560, 280)
    dr.rectangle([4, 160, 560, 280], fill=(242, 240, 234))
    f_car = load_font(68, bold=True, italic=True)
    dr.text((28, 184), "CARICATURA", fill=(218, 32, 30), font=f_car)

    # 5. BURGER KING Red Fascia Sign (572, 160, 1140, 280)
    dr.rectangle([572, 160, 1140, 280], fill=(32, 34, 38))
    dr.ellipse([588, 174, 678, 264], fill=(240, 170, 42), outline=(250, 250, 246), width=4)
    dr.text((606, 198), "BK", fill=(210, 26, 28), font=load_font(40, bold=True))
    dr.text((692, 192), "BURGER KING", fill=(228, 34, 30), font=load_font(48, bold=True))

    # 6. KASSEL KULTURBAHNHOF Vertical Facade Banner (1416, 172, 1740, 560)
    # Matching vibrant green-teal-white graphic "K" banner on 07_caricatura_1.jpg!
    for y in range(172, 560):
        f = (y - 172) / 388.0
        r = int(134 * (1 - f) + 38 * f)
        g = int(196 * (1 - f) + 152 * f)
        b = int(78 * (1 - f) + 178 * f)
        dr.line([(1416, y), (1740, y)], fill=(r, g, b))
    dr.polygon([(1430, 190), (1520, 190), (1520, 540), (1430, 540)], fill=(238, 246, 234))
    dr.polygon([(1520, 345), (1695, 200), (1730, 255), (1570, 385), (1725, 520), (1650, 545), (1515, 410)], fill=(238, 246, 234))
    f_bn = load_font(26, bold=True)
    dr.text((1566, 286), "KASSEL", fill=(24, 58, 72), font=f_bn)
    dr.text((1566, 318), "KULTUR", fill=(24, 58, 72), font=f_bn)
    dr.text((1566, 350), "BAHNHOF", fill=(24, 58, 72), font=f_bn)
    dr.text((1566, 390), "KUNST &", fill=(252, 252, 248), font=load_font(22, bold=True))
    dr.text((1566, 418), "DOCUMENTA", fill=(252, 252, 248), font=load_font(22, bold=True))

    # 7. CARICATURA Poster Gallery Strip (4, 292, 620, 548) - 4 framed colorful art posters!
    dr.rectangle([4, 292, 620, 548], fill=(238, 236, 230))
    poster_cols = [((226, 62, 54), (248, 212, 62)), ((46, 114, 186), (244, 236, 210)),
                   ((64, 164, 96), (246, 230, 74)), ((236, 134, 42), (38, 52, 86))]
    for pi, (bg, fg) in enumerate(poster_cols):
        px0 = 18 + pi * 150
        dr.rectangle([px0, 308, px0 + 130, 532], fill=(28, 30, 34))
        dr.rectangle([px0 + 8, 316, px0 + 122, 524], fill=bg)
        dr.ellipse([px0 + 26, 346, px0 + 104, 428], fill=fg)
        dr.rectangle([px0 + 20, 444, px0 + 110, 496], fill=(248, 248, 244))
        dr.text((px0 + 26, 456), f"ART {pi+1}", fill=(24, 26, 30), font=load_font(22, bold=True))

    # 8. 1950s Modernist Foyer Railway-Map Wall Mural (632, 292, 1404, 560)
    # Matching 01_kulturbahnhof_facade_2.jpg: warm cream-ochre mural with modernist transit lines!
    dr.rectangle([632, 292, 1404, 560], fill=(224, 210, 182), outline=(142, 126, 98), width=4)
    # Stylized geographic wash
    dr.polygon([(660, 320), (880, 306), (1120, 318), (1370, 340), (1350, 530), (1080, 542), (710, 520)], fill=(214, 198, 166))
    # Modernist curved railway lines radiating from KASSEL hub (1018, 426)
    hub = (1018, 426)
    spokes = [
        ((672, 348), (186, 48, 42), 7), ((692, 502), (42, 92, 152), 6),
        ((960, 314), (186, 48, 42), 7), ((1366, 356), (42, 92, 152), 6),
        ((1344, 514), (186, 48, 42), 7), ((1046, 540), (54, 128, 84), 6),
        ((830, 316), (54, 128, 84), 5), ((1212, 316), (196, 134, 38), 5),
    ]
    for pt, col, w in spokes:
        dr.line([hub, pt], fill=col, width=w)
        dr.ellipse([pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9], fill=(245, 240, 228), outline=col, width=4)
    dr.ellipse([hub[0] - 18, hub[1] - 18, hub[0] + 18, hub[1] + 18], fill=(208, 42, 38), outline=(248, 246, 240), width=5)
    dr.text((954, 380), "KASSEL", fill=(36, 34, 32), font=load_font(30, bold=True))
    # Decorative mid-century compass & train silhouette
    dr.ellipse([1280, 316, 1346, 382], outline=(76, 68, 56), width=3)
    dr.line([(1313, 310), (1313, 388)], fill=(76, 68, 56), width=3)
    dr.line([(1274, 349), (1352, 349)], fill=(76, 68, 56), width=3)

    # 9. DB Analog Station Clock (1752, 172, 2044, 464)
    dr.rectangle([1752, 172, 2044, 464], fill=(42, 46, 52))
    draw_clock_face(dr, 1898, 318, 136, skeleton=False)

    # 10. 1950s Facade Skeleton Clock (1752, 476, 2044, 768)
    dr.rectangle([1752, 476, 2044, 768], fill=(238, 236, 228))
    draw_clock_face(dr, 1898, 622, 136, skeleton=True)

    # 11. Platform Section Signs (4, 564, 540, 684) -> 4 signs side by side: "6 A", "A 5.2", "5.1 A", "4 A"
    plat_labels = [("6", "A", True), ("A", "5.2", False), ("5.1", "A", True), ("4", "A", True)]
    for idx, (left_t, right_t, num_left) in enumerate(plat_labels):
        sx0 = 4 + idx * 134
        sx1 = sx0 + 128
        dr.rectangle([sx0, 564, sx1, 684], fill=(16, 44, 108), outline=(230, 232, 236), width=3)
        if num_left:
            dr.rectangle([sx0 + 78, 574, sx1 - 8, 674], fill=(246, 246, 244))
            dr.text((sx0 + 10, 598), left_t, fill=(248, 248, 246), font=load_font(42 if len(left_t) == 1 else 30, bold=True))
            dr.text((sx0 + 89, 598), right_t, fill=(16, 44, 108), font=load_font(42, bold=True))
        else:
            dr.rectangle([sx0 + 8, 574, sx0 + 50, 674], fill=(246, 246, 244))
            dr.text((sx0 + 15, 598), left_t, fill=(16, 44, 108), font=load_font(42, bold=True))
            dr.text((sx0 + 56, 600), right_t, fill=(248, 248, 246), font=load_font(32, bold=True))

    # 12. Compact Hanging DB/NVV Platform DFI Display (552, 572, 1068, 768)
    # Matching RegioTram_und_Straßenbahn_im_Kasseler_Hbf.jpg dark-blue glowing departure display!
    dr.rectangle([552, 572, 1068, 768], fill=(18, 36, 94), outline=(185, 192, 200), width=5)
    dr.rectangle([562, 582, 1058, 624], fill=(24, 56, 138))
    dr.text((574, 590), "Gleis 5 / 6   RegioTram", fill=(250, 250, 246), font=load_font(26, bold=True))
    dr.text((972, 590), "14:22", fill=(250, 230, 120), font=load_font(26, bold=True))
    rows_rt = [
        ("RT1", "Hofgeismar-Hümme", "3 min"),
        ("RT4", "Wolfhagen", "7 min"),
        ("RT5", "Melsungen", "12 min"),
    ]
    for ri, (ln, dst, tm) in enumerate(rows_rt):
        ry = 636 + ri * 40
        dr.rectangle([572, ry, 636, ry + 30], fill=(238, 178, 28))
        dr.text((578, ry + 2), ln, fill=(18, 26, 42), font=load_font(22, bold=True))
        dr.text((650, ry + 2), dst, fill=(252, 232, 142), font=load_font(24, bold=True))
        dr.text((968, ry + 2), tm, fill=(252, 232, 142), font=load_font(24, bold=True))

    # 13. Authentic KVG Cantilevered Forecourt DFI (1080, 572, 1520, 932) -> 440x360 (1.08x0.88 aspect!)
    # Exact 1:1 match to 08_vorplatz_stop_1.jpg!
    dr.rectangle([1080, 572, 1520, 932], fill=(20, 46, 118), outline=(196, 202, 208), width=6)
    # Royal-blue header bar "Hauptbahnhof" + bus icon
    dr.rectangle([1088, 580, 1512, 668], fill=(24, 64, 156))
    dr.text((1104, 594), "Hauptbahnhof", fill=(252, 252, 248), font=load_font(38, bold=True))
    dr.rounded_rectangle([1104, 642, 1168, 662], radius=6, fill=(248, 248, 246))
    dr.text((1114, 644), "BUS", fill=(24, 64, 156), font=load_font(16, bold=True))
    # Dark-navy LED matrix panel with 4 amber departure rows
    dr.rectangle([1094, 680, 1506, 916], fill=(14, 22, 42))
    bus_rows = [
        ("10", "Rasenallee", "2 min"),
        ("12", "Holländischer Pl.", "5 min"),
        ("18", "Wehlheiden", "8 min"),
        ("19", "Königsplatz", "11 min"),
    ]
    for bi, (ln, dst, tm) in enumerate(bus_rows):
        by = 696 + bi * 52
        dr.text((1106, by), ln, fill=(255, 198, 42), font=load_font(28, bold=True))
        dr.text((1156, by), dst, fill=(255, 198, 42), font=load_font(24, bold=False))
        dr.text((1396, by), tm, fill=(255, 198, 42), font=load_font(25, bold=True))

    # 14. Tall Blue KVG/NVV Route Stele (1532, 572, 1740, 1016) - matching 08_vorplatz_stop_1.jpg!
    dr.rectangle([1532, 572, 1740, 1016], fill=(22, 56, 138), outline=(180, 186, 194), width=4)
    # Yellow (H) circle at top
    dr.ellipse([1554, 594, 1638, 678], fill=(246, 204, 28), outline=(22, 92, 48), width=7)
    dr.text((1574, 606), "H", fill=(22, 92, 48), font=load_font(54, bold=True))
    dr.text((1660, 616), "A", fill=(250, 250, 246), font=load_font(44, bold=True))
    dr.text((1546, 702), "Hauptbahnhof", fill=(250, 250, 246), font=load_font(21, bold=True))
    dr.line([(1546, 738), (1726, 738)], fill=(246, 204, 28), width=4)
    for li, (num, nm) in enumerate([("10", "Rasenallee"), ("12", "Holl. Platz"), ("18", "Wehlheiden"), ("19", "Königspl.")]):
        ly = 754 + li * 42
        dr.text((1550, ly), num, fill=(252, 232, 112), font=load_font(24, bold=True))
        dr.text((1592, ly + 2), nm, fill=(244, 246, 250), font=load_font(20, bold=False))
    dr.rectangle([1550, 934, 1722, 998], fill=(242, 242, 236))
    dr.text((1564, 954), "NVV / KVG", fill=(22, 56, 138), font=load_font(24, bold=True))

    # 15. Rainer-Dierichs-Platz Blue Street Sign (4, 696, 540, 810)
    dr.rectangle([4, 696, 540, 810], fill=(20, 66, 146), outline=(248, 248, 246), width=8)
    dr.text((28, 728), "Rainer-Dierichs-Platz", fill=(250, 250, 248), font=load_font(42, bold=True))

    # 16. Foyer Overhead Wayfinding Sign: "zu den Gleisen · Reisezentrum" (4, 822, 540, 924)
    dr.rectangle([4, 822, 540, 924], fill=(22, 48, 112), outline=(230, 232, 236), width=4)
    dr.text((22, 852), "<-  zu den Gleisen  |  Reisezentrum", fill=(250, 250, 248), font=load_font(23, bold=True))

    # 17. Bali-Kino / Suedfluegel Sign (4, 932, 540, 1018)
    dr.rectangle([4, 932, 540, 1018], fill=(42, 34, 32), outline=(236, 186, 62), width=5)
    dr.text((28, 952), "BALI-KINO  ·  GLEIS 1", fill=(248, 212, 84), font=load_font(40, bold=True))

    # 18. Blue-Yellow Kassel Hbf / KulturBahnhof Entrance Info Stele (552, 780, 1068, 1018)
    # Matching 02_himmelsstuermer_2.jpg exact royal-blue stele with tall golden-yellow info panel!
    dr.rectangle([552, 780, 720, 1018], fill=(22, 52, 146))
    dr.text((566, 796), "Kassel Hbf", fill=(248, 248, 246), font=load_font(22, bold=True))
    dr.rectangle([564, 832, 708, 972], fill=(242, 192, 24))
    dr.text((570, 846), "KulturBahnhof", fill=(186, 28, 28), font=load_font(15, bold=True))
    dr.text((572, 876), "Gleise 1-13", fill=(24, 28, 36), font=load_font(17, bold=False))
    dr.text((572, 902), "Bali-Kino", fill=(24, 28, 36), font=load_font(17, bold=False))
    dr.text((572, 928), "Caricatura", fill=(24, 28, 36), font=load_font(17, bold=False))
    # Right half (732, 780, 1068, 1018): Shelter top fascia "Hauptbahnhof" + (H) white flag
    dr.rectangle([732, 780, 1068, 864], fill=(22, 52, 126))
    dr.text((760, 804), "Hauptbahnhof", fill=(250, 250, 248), font=load_font(32, bold=True))
    dr.rectangle([732, 876, 1068, 1018], fill=(246, 246, 242), outline=(22, 56, 138), width=6)
    dr.ellipse([754, 896, 856, 998], fill=(246, 204, 28), outline=(22, 92, 48), width=8)
    dr.text((782, 912), "H", fill=(22, 92, 48), font=load_font(62, bold=True))
    dr.text((876, 918), "Haupt-", fill=(22, 56, 138), font=load_font(34, bold=True))
    dr.text((876, 956), "bahnhof", fill=(22, 56, 138), font=load_font(34, bold=True))

    # 19. DB Gleis 7/8 & 9/10 & 11/12 signs (1752, 780, 2044, 1016)
    for gi, glbl in enumerate(["7  |  8", "9  |  10", "11 | 12"]):
        gy0 = 780 + gi * 78
        dr.rectangle([1752, gy0, 2044, gy0 + 70], fill=(16, 44, 108), outline=(242, 242, 240), width=3)
        dr.text((1806, gy0 + 14), glbl, fill=(250, 250, 248), font=load_font(38, bold=True))

    save_baseline_jpg(img, "kb_signage_atlas.jpg", 88)


if __name__ == "__main__":
    print("=== Generating Kassel Kulturbahnhof v2 Textures ===")
    gen_wood_vault()
    gen_teal_plaza()
    gen_travertine()
    gen_basalt_pave()
    gen_platform_concrete()
    gen_terracotta_roof()
    gen_blinds_window()
    gen_ballast()
    gen_signage_atlas()
    print("=== Done ===")
