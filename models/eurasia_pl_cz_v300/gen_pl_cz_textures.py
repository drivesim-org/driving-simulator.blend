#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PolyHaven CC0 PBR texture processor & crisp 1024x1024 Signage Atlas generator
for DriveSim 3.0.0 Poland & Czechia iconic landmarks:
  1. pl_swiecko_a2_border_gateway (DE-PL A12/A2 Oder bridge & Swiecko border plaza)
  2. pl_warsaw_pkin_centrum       (Palace of Culture and Science + Marszalkowska ZTM boulevard)
  3. cz_prague_nusle_vysehrad_gateway (Nusle Bridge D1 Magistrala + Nusle/Vysehrad skyline)

Strictly baseline JPEG (SOF0, progressive=False, 0 SOF2, 0 WebP, 0 Cyrillic).
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
PH_ARCH = "/home/user/.gemini/antigravity/brain/3ff3d25e-54d7-4226-b466-0516791bc6d6/scratch/polyhaven_arch"

os.makedirs(TEX_DIR, exist_ok=True)


def save_baseline_jpg(img, name, quality=78):
    out = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(out, format="JPEG", quality=quality, progressive=False, optimize=False)
    return out


def _font(size, bold=True, serif=False):
    if serif:
        cands = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ]
    else:
        cands = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    for p in cands:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _load_ph(folder, filename, size=512, tint=None, brightness=1.0, contrast=1.0):
    path = os.path.join(folder, filename)
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    if tint is not None or brightness != 1.0 or contrast != 1.0:
        arr = np.asarray(im, dtype=np.float32) / 255.0
        if contrast != 1.0:
            arr = (arr - 0.5) * contrast + 0.5
        arr = arr * brightness
        if tint is not None:
            t = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
            # Blend luminance-preserving tint so stone/plaster grain stays 100% real PolyHaven
            lum = (arr[:, :, 0:1] * 0.299 + arr[:, :, 1:2] * 0.587 + arr[:, :, 2:3] * 0.114)
            arr = arr * 0.35 + (lum * 1.45) * t * 0.65
        arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
        im = Image.fromarray(arr, "RGB")
    return im


def build_polyhaven_pbr_sets():
    """Resize and color-calibrate real PolyHaven 1K CC0 PBR maps to 512px baseline JPEGs."""
    specs = [
        # (stem, folder, ph_id, diff_tint, bright, contrast, q_diff, q_nor, q_rough)
        ("ph_asphalt",     PH_CACHE, "asphalt_04",                None,                  0.92, 1.05, 76, 72, 70),
        ("ph_conc_wall",   PH_ARCH,  "concrete_wall_006",         (0.76, 0.75, 0.72),    1.04, 1.02, 78, 72, 70),
        ("ph_conc_floor",  PH_CACHE, "concrete_floor_02",         (0.78, 0.77, 0.74),    1.00, 1.00, 76, 72, 70),
        ("ph_pkin_stone",  PH_ARCH,  "large_sandstone_blocks_01", (0.86, 0.81, 0.72),    1.06, 1.04, 80, 74, 70),
        ("ph_cobble",      PH_CACHE, "cobblestone_pavement",      (0.70, 0.68, 0.65),    0.96, 1.04, 76, 72, 70),
        ("ph_metal",       PH_ARCH,  "metal_plate_02",            (0.74, 0.77, 0.80),    1.05, 1.02, 76, 72, 70),
        ("ph_brick_pave",  PH_CACHE, "brick_pavement_02",         (0.68, 0.44, 0.38),    0.95, 1.04, 76, 72, 70),
        ("ph_cz_ochre",    PH_ARCH,  "clay_plaster",              (0.92, 0.74, 0.42),    1.06, 1.02, 78, 72, 70),
        ("ph_cz_terra",    PH_ARCH,  "grey_plaster_02",           (0.84, 0.50, 0.38),    1.02, 1.02, 78, 72, 70),
        ("ph_cz_cream",    PH_ARCH,  "grey_plaster_02",           (0.93, 0.88, 0.76),    1.08, 1.00, 78, 72, 70),
        ("ph_cz_roof",     PH_ARCH,  "clay_roof_tiles_02",        (0.82, 0.36, 0.22),    1.04, 1.06, 80, 74, 70),
    ]
    for stem, folder, ph_id, tint, br, ct, qd, qn, qr in specs:
        im_d = _load_ph(folder, f"{ph_id}_diffuse_1k.jpg", 512, tint=tint, brightness=br, contrast=ct)
        save_baseline_jpg(im_d, f"{stem}_diff.jpg", qd)
        im_n = _load_ph(folder, f"{ph_id}_nor_gl_1k.jpg", 512)
        save_baseline_jpg(im_n, f"{stem}_nor.jpg", qn)
        im_r = _load_ph(folder, f"{ph_id}_rough_1k.jpg", 512)
        save_baseline_jpg(im_r, f"{stem}_rough.jpg", qr)
    print(f"[PBR] Prepared {len(specs)} PolyHaven PBR sets (diff + nor + rough) in {TEX_DIR}")


def _draw_star(draw, cx, cy, r_out, r_in, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def _draw_arrow_down(draw, cx, y0, y1, fill):
    w = 14
    draw.rectangle([cx - w // 2, y0, cx + w // 2, y1 - 24], fill=fill)
    draw.polygon([(cx - 24, y1 - 26), (cx + 24, y1 - 26), (cx, y1)], fill=fill)


def make_atlas_swiecko():
    """1024x1024 Signage Atlas for DE-PL Swiecko A12/A2 Border Gateway."""
    im = Image.new("RGB", (1024, 1024), (26, 30, 36))
    dr = ImageDraw.Draw(im)

    # 1. Top-left (0..512, 0..384) -> UV (0..0.5, 0.625..1.0): EU POLSKA 12-star royal blue border sign
    dr.rectangle([4, 4, 508, 380], fill=(12, 56, 152))
    dr.rectangle([14, 14, 498, 370], outline=(244, 246, 248), width=8)
    cx, cy, rad = 256, 192, 146
    for k in range(12):
        ang = -math.pi / 2 + 2 * math.pi * k / 12
        _draw_star(dr, cx + rad * math.cos(ang), cy + rad * math.sin(ang), 18, 7, (250, 212, 24))
    f_eu = _font(46, True)
    bb = dr.textbbox((0, 0), "POLSKA", font=f_eu)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((cx - tw // 2, cy - th // 2 - 4), "POLSKA", font=f_eu, fill=(250, 250, 252))

    # 2. Top-right (512..1024, 0..384) -> UV (0.5..1.0, 0.625..1.0): Polish A2 green motorway gantry
    dr.rectangle([516, 4, 1020, 380], fill=(16, 104, 58))
    dr.rectangle([526, 14, 1010, 370], outline=(244, 246, 248), width=8)
    # Red Polish A2 motorway badge + green E30 shield
    dr.rounded_rectangle([548, 34, 650, 96], radius=10, fill=(208, 28, 34), outline=(248, 248, 248), width=4)
    dr.text((572, 43), "A2", font=_font(40, True), fill=(252, 252, 252))
    dr.rounded_rectangle([672, 34, 784, 96], radius=10, fill=(24, 128, 66), outline=(248, 248, 248), width=4)
    dr.text((688, 43), "E30", font=_font(40, True), fill=(252, 252, 252))
    dr.text((806, 46), "PL", font=_font(36, True), fill=(245, 245, 248))
    dr.text((552, 118), "POZNA\u0143     172", font=_font(40, True), fill=(250, 252, 250))
    dr.text((552, 174), "WARSZAWA   475", font=_font(40, True), fill=(250, 252, 250))
    dr.text((552, 230), "S\u0141UBICE      4", font=_font(34, True), fill=(238, 248, 238))
    _draw_arrow_down(dr, 650, 284, 356, (250, 252, 250))
    _draw_arrow_down(dr, 870, 284, 356, (250, 252, 250))

    # 3. Mid-left (0..512, 384..768) -> UV (0..0.5, 0.25..0.625): Polish national speed limit info board
    dr.rectangle([4, 388, 508, 764], fill=(16, 70, 162))
    dr.rectangle([14, 398, 498, 754], outline=(244, 246, 248), width=8)
    dr.text((130, 412), "POLSKA  km/h", font=_font(36, True), fill=(252, 252, 252))
    rows = [("OBSZAR ZABUD.", "50"), ("DROGA KRAJOWA", "90"), ("EKSPRESOWA S", "120"), ("AUTOSTRADA A", "140")]
    for idx, (lbl, spd) in enumerate(rows):
        yy = 474 + idx * 66
        dr.text((34, yy + 10), lbl, font=_font(26, True), fill=(240, 244, 250))
        dr.ellipse([376, yy - 4, 456, yy + 56], fill=(248, 248, 248), outline=(212, 24, 32), width=7)
        fs = _font(28 if len(spd) == 2 else 24, True)
        b2 = dr.textbbox((0, 0), spd, font=fs)
        dr.text((416 - (b2[2] - b2[0]) // 2, yy + 12), spd, font=fs, fill=(22, 24, 28))

    # 4. Mid-right (512..1024, 384..768) -> UV (0.5..1.0, 0.25..0.625): Westbound A12 Berlin / Frankfurt (Oder) blue gantry
    dr.rectangle([516, 388, 1020, 764], fill=(18, 74, 158))
    dr.rectangle([526, 398, 1010, 754], outline=(244, 246, 248), width=8)
    dr.rounded_rectangle([548, 418, 666, 480], radius=10, fill=(14, 62, 138), outline=(248, 248, 248), width=4)
    dr.text((572, 427), "A12", font=_font(38, True), fill=(252, 252, 252))
    dr.text((692, 427), "DEUTSCHLAND", font=_font(34, True), fill=(250, 214, 36))
    dr.text((552, 504), "FRANKFURT (ODER)", font=_font(36, True), fill=(250, 252, 252))
    dr.text((552, 560), "BERLIN         85", font=_font(40, True), fill=(250, 252, 252))
    _draw_arrow_down(dr, 670, 650, 738, (250, 252, 252))
    _draw_arrow_down(dr, 880, 650, 738, (250, 252, 252))

    # 5. Bottom strip (0..1024, 768..1024) -> UV (0..1.0, 0..0.25): Red-White Polish border bollard & plaza signage
    dr.rectangle([4, 772, 508, 1020], fill=(246, 246, 248))
    for k in range(0, 512, 64):
        dr.rectangle([k, 772, min(508, k + 32), 1020], fill=(208, 26, 36))
    dr.rectangle([516, 772, 1020, 1020], fill=(22, 92, 56))
    dr.rectangle([526, 782, 1010, 1010], outline=(244, 246, 248), width=6)
    dr.text((548, 814), "GRANICA PA\u0143STWA", font=_font(38, True), fill=(252, 252, 252))
    dr.text((548, 878), "\u015AWIECKO - FRANKFURT (ODER)", font=_font(24, True), fill=(242, 224, 128))
    dr.text((548, 932), "AUTOSTRADA A2  |  E30", font=_font(32, True), fill=(238, 248, 240))

    save_baseline_jpg(im, "atlas_swiecko.jpg", 84)


def make_atlas_warsaw_pkin():
    """1024x1024 Signage Atlas for Warsaw PKiN & Marszalkowska Tram Boulevard."""
    im = Image.new("RGB", (1024, 1024), (32, 34, 38))
    dr = ImageDraw.Draw(im)

    # 1. Top strip (0..1024, 0..220) -> UV (0..1.0, 0.785..1.0): PKiN monumental red/blue entrance frieze
    dr.rectangle([0, 0, 1024, 220], fill=(196, 188, 170))
    dr.rectangle([10, 10, 1014, 210], outline=(136, 128, 114), width=4)
    txt = "PA\u0141AC KULTURY I NAUKI"
    f_pkin = _font(64, True, serif=True)
    bb = dr.textbbox((0, 0), txt, font=f_pkin)
    tx = (1024 - (bb[2] - bb[0])) // 2
    ty = (220 - (bb[3] - bb[1])) // 2 - 6
    # Subtle navy-blue 3D drop border matching photo 04_pkin_warsaw_1.jpg
    dr.text((tx + 4, ty + 4), txt, font=f_pkin, fill=(24, 52, 124))
    dr.text((tx, ty), txt, font=f_pkin, fill=(196, 30, 36))

    # 2. Mid-left (0..512, 220..732) -> UV (0..0.5, 0.285..0.785): PKiN Millennium Tower Clock Face (6.3 m)
    cx, cy, rad = 256, 476, 226
    dr.rectangle([0, 220, 512, 732], fill=(178, 168, 150))
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(248, 246, 238), outline=(56, 52, 46), width=14)
    dr.ellipse([cx - rad + 18, cy - rad + 18, cx + rad - 18, cy + rad - 18], outline=(168, 146, 98), width=4)
    for h in range(12):
        ang = -math.pi / 2 + h * math.pi / 6
        r0 = rad - (54 if h % 3 == 0 else 40)
        r1 = rad - 22
        w = 14 if h % 3 == 0 else 8
        dr.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                 (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=(26, 28, 32), width=w)
    # Hands set to iconic 10:10
    dr.line([(cx, cy), (cx - 102, cy - 68)], fill=(22, 24, 28), width=18)
    dr.line([(cx, cy), (cx + 148, cy - 86)], fill=(22, 24, 28), width=12)
    dr.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(182, 144, 52), outline=(28, 26, 24), width=4)

    # 3. Mid-right top (512..1024, 220..476) -> UV (0.5..1.0, 0.535..0.785): Warsaw ZTM Red-Yellow Tram Stop Header
    dr.rectangle([516, 224, 1020, 348], fill=(244, 204, 24))   # Warsaw yellow top band
    dr.rectangle([516, 348, 1020, 472], fill=(210, 28, 36))    # Warsaw red bottom band
    dr.rectangle([524, 232, 1012, 464], outline=(248, 248, 248), width=5)
    dr.text((548, 258), "ZTM  CENTRUM 01", font=_font(44, True), fill=(24, 24, 28))
    dr.text((548, 376), "TRAM  4  15  18  35", font=_font(38, True), fill=(252, 250, 244))

    # 4. Mid-right bottom (512..768, 476..732) -> UV (0.5..0.75, 0.285..0.535): Polish D-6 Pedestrian Crossing Sign
    dr.rectangle([520, 480, 764, 724], fill=(16, 78, 170))
    dr.rectangle([528, 488, 756, 716], outline=(246, 248, 250), width=7)
    dr.polygon([(642, 514), (548, 696), (736, 696)], fill=(248, 248, 250))
    # Zebra bars
    for zx in (574, 608, 642, 676):
        dr.rectangle([zx, 668, zx + 20, 690], fill=(24, 26, 30))
    # Pedestrian silhouette
    dr.ellipse([630, 560, 654, 584], fill=(22, 24, 28))
    dr.line([(642, 584), (642, 632)], fill=(22, 24, 28), width=12)
    dr.line([(642, 600), (620, 624)], fill=(22, 24, 28), width=8)
    dr.line([(642, 600), (664, 620)], fill=(22, 24, 28), width=8)
    dr.line([(642, 632), (622, 666)], fill=(22, 24, 28), width=9)
    dr.line([(642, 632), (662, 666)], fill=(22, 24, 28), width=9)

    # 5. Mid-right far (768..1024, 476..732) -> UV (0.75..1.0, 0.285..0.535): Warsaw ZTM timetable panel
    dr.rectangle([772, 480, 1020, 724], fill=(242, 240, 234))
    dr.rectangle([772, 480, 1020, 536], fill=(210, 28, 36))
    dr.text((792, 492), "WTP WARSZAWA", font=_font(24, True), fill=(252, 252, 252))
    dr.rectangle([772, 536, 1020, 560], fill=(244, 204, 24))
    for row_i, line_txt in enumerate(["4   \u017bERA\u0143 WSCH.  2m", "15  MARYMONT     5m", "18  S\u0141U\u017bEWIEC    7m", "35  BEMOWO       9m"]):
        dr.text((782, 574 + row_i * 34), line_txt, font=_font(16, True), fill=(26, 28, 32))

    # 6. Bottom strip (0..1024, 732..1024) -> UV (0..1.0, 0..0.285): Polish Blue Urban Direction Gantry (Marszalkowska)
    dr.rectangle([6, 738, 1018, 1018], fill=(14, 76, 166))
    dr.rectangle([16, 748, 1008, 1008], outline=(246, 248, 250), width=8)
    dr.text((48, 772), "CENTRUM   |   ul. MARSZA\u0141KOWSKA", font=_font(44, True), fill=(252, 252, 252))
    dr.line([(36, 834), (988, 834)], fill=(240, 244, 250), width=4)
    dr.text((64, 856), "MOKOT\u00d3W", font=_font(38, True), fill=(248, 250, 252))
    dr.text((388, 856), "DW. CENTRALNY", font=_font(38, True), fill=(248, 250, 252))
    dr.text((784, 856), "PRAGA", font=_font(38, True), fill=(248, 250, 252))
    _draw_arrow_down(dr, 175, 914, 992, (250, 252, 252))
    _draw_arrow_down(dr, 530, 914, 992, (250, 252, 252))
    _draw_arrow_down(dr, 860, 914, 992, (250, 252, 252))

    save_baseline_jpg(im, "atlas_warsaw_pkin.jpg", 85)


def make_atlas_prague_nusle():
    """1024x1024 Signage Atlas for Prague Nusle Bridge D1 Magistrala & Vysehrad."""
    im = Image.new("RGB", (1024, 1024), (28, 30, 36))
    dr = ImageDraw.Draw(im)

    # 1. Top-left (0..512, 0..384) -> UV (0..0.5, 0.625..1.0): Czech Green D1 Motorway Gantry (Southbound)
    dr.rectangle([4, 4, 508, 380], fill=(14, 114, 62))
    dr.rectangle([14, 14, 498, 370], outline=(246, 248, 248), width=8)
    dr.rounded_rectangle([36, 36, 138, 96], radius=10, fill=(210, 28, 36), outline=(248, 248, 248), width=4)
    dr.text((58, 45), "D1", font=_font(40, True), fill=(252, 252, 252))
    dr.rounded_rectangle([156, 36, 266, 96], radius=10, fill=(20, 128, 68), outline=(248, 248, 248), width=4)
    dr.text((170, 45), "E50", font=_font(38, True), fill=(252, 252, 252))
    dr.rounded_rectangle([282, 36, 392, 96], radius=10, fill=(20, 128, 68), outline=(248, 248, 248), width=4)
    dr.text((296, 45), "E65", font=_font(38, True), fill=(252, 252, 252))
    dr.text((40, 120), "BRNO           205", font=_font(40, True), fill=(250, 252, 250))
    dr.text((40, 178), "PANKR\u00c1C  |  CHODOV", font=_font(34, True), fill=(242, 250, 242))
    _draw_arrow_down(dr, 140, 268, 354, (250, 252, 250))
    _draw_arrow_down(dr, 260, 268, 354, (250, 252, 250))
    _draw_arrow_down(dr, 380, 268, 354, (250, 252, 250))

    # 2. Top-right (512..1024, 0..384) -> UV (0.5..1.0, 0.625..1.0): Czech Blue Urban Direction Gantry (Northbound)
    dr.rectangle([516, 4, 1020, 380], fill=(16, 74, 162))
    dr.rectangle([526, 14, 1010, 370], outline=(246, 248, 250), width=8)
    dr.rounded_rectangle([548, 36, 650, 96], radius=10, fill=(210, 28, 36), outline=(248, 248, 248), width=4)
    dr.text((570, 45), "D8", font=_font(40, True), fill=(252, 252, 252))
    dr.text((674, 46), "MAGISTR\u00c1LA", font=_font(36, True), fill=(252, 252, 252))
    dr.text((552, 120), "CENTRUM  |  MUZEUM", font=_font(36, True), fill=(250, 252, 252))
    dr.text((552, 178), "VY\u0160EHRAD | KARLOV", font=_font(34, True), fill=(238, 244, 252))
    _draw_arrow_down(dr, 652, 268, 354, (250, 252, 252))
    _draw_arrow_down(dr, 772, 268, 354, (250, 252, 252))
    _draw_arrow_down(dr, 892, 268, 354, (250, 252, 252))

    # 3. Mid-left (0..512, 384..680) -> UV (0..0.5, 0.335..0.625): Classic Prague Red-White Enamel Street Plaque
    dr.rectangle([8, 392, 504, 672], fill=(196, 28, 34))
    dr.rectangle([20, 404, 492, 660], outline=(248, 246, 242), width=8)
    dr.text((64, 444), "NUSELSK\u00dd MOST", font=_font(40, True), fill=(252, 250, 246))
    dr.line([(56, 514), (456, 514)], fill=(248, 244, 236), width=4)
    dr.text((104, 544), "PRAHA 2 - PRAHA 4", font=_font(32, True), fill=(250, 244, 232))
    dr.text((146, 598), "VY\u0160EHRAD / NUSLE", font=_font(26, True), fill=(246, 220, 198))

    # 4. Mid-right (512..1024, 384..680) -> UV (0.5..1.0, 0.335..0.625): Metro C Vysehrad portal sign
    dr.rectangle([520, 392, 1016, 672], fill=(242, 240, 236))
    dr.rectangle([520, 392, 1016, 486], fill=(208, 30, 36))
    dr.text((552, 412), "M   VY\u0160EHRAD   [C]", font=_font(42, True), fill=(252, 252, 252))
    dr.text((552, 516), "PRA\u017dSK\u00c1 INTEGROVAN\u00c1", font=_font(30, True), fill=(30, 32, 36))
    dr.text((552, 566), "DOPRAVA  |  METRO C", font=_font(32, True), fill=(192, 32, 36))
    dr.text((552, 616), "H\u00e1je  <--->  Let\u0148any", font=_font(28, True), fill=(48, 52, 58))

    # 5. Bottom strip (0..1024, 680..1024) -> UV (0..1.0, 0..0.335): Nusle Valley Prague Tenement Shopfronts
    shops = [
        (8,   252, (74, 42, 32),   "KAV\u00c1RNA",   "NUSLE"),
        (264, 508, (32, 74, 52),   "L\u00c9K\u00c1RNA", "U MOSTU"),
        (520, 764, (142, 68, 34),  "PEK\u00c1RNA", "PRAHA 4"),
        (776, 1016,(44, 52, 78),   "HOSPODA",     "POD MOSTEM"),
    ]
    for x0, x1, bgc, l1, l2 in shops:
        dr.rectangle([x0, 688, x1, 1016], fill=bgc)
        dr.rectangle([x0 + 10, 698, x1 - 10, 1006], outline=(238, 212, 148), width=5)
        dr.text((x0 + 22, 760), l1, font=_font(32, True, serif=True), fill=(252, 244, 218))
        dr.text((x0 + 22, 836), l2, font=_font(22, True), fill=(238, 218, 166))

    save_baseline_jpg(im, "atlas_prague_nusle.jpg", 85)


def main():
    build_polyhaven_pbr_sets()
    make_atlas_swiecko()
    make_atlas_warsaw_pkin()
    make_atlas_prague_nusle()
    files = sorted(os.listdir(TEX_DIR))
    tot_kb = sum(os.path.getsize(os.path.join(TEX_DIR, f)) for f in files) / 1024.0
    print(f"[DONE] {len(files)} baseline JPEGs ({tot_kb:.1f} KB total) in {TEX_DIR}")


if __name__ == "__main__":
    main()
