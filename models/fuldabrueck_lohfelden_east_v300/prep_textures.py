#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prepare compact baseline-JPEG Poly Haven PBR textures, Hessian village Fachwerk,
commercial/logistics cladding, opaque doors, and local German fascia signage for
Zone C: Fuldabrueck (Bergshausen, Doernhagen, Dennhausen) & Lohfelden v3.0.0.

Strict compliance:
  - Baseline JPEG only (progressive=False, 0 SOF2 markers, 0 WebP)
  - 100% ASCII/German strings and comments (0 Cyrillic)
  - Compact texture sizes so every deployed sector GLB stays well below 3.45 MiB
"""

import os
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont, ImageEnhance

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PH_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
BAU_TEX = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300/textures"

os.makedirs(TEX_DIR, exist_ok=True)


def _save_baseline_jpg(img: Image.Image, out_path: str, size=(512, 512), quality=82) -> int:
    rgb = img.convert("RGB")
    if size is not None and rgb.size != size:
        rgb = rgb.resize(size, Image.Resampling.LANCZOS)
    rgb.save(out_path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    raw = open(out_path, "rb").read()
    assert b"\xff\xc2" not in raw, f"Forbidden progressive SOF2 JPEG in {out_path}"
    return len(raw)


def _tint_polyhaven(src_name: str, out_name: str, tint_rgb, size=(512, 512), quality=82, contrast=1.0) -> int:
    src = os.path.join(PH_DIR, src_name)
    im = Image.open(src).convert("RGB")
    if size is not None:
        im = im.resize(size, Image.Resampling.LANCZOS)
    if abs(contrast - 1.0) > 1e-3:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr[:, :, 0] *= tint_rgb[0]
    arr[:, :, 1] *= tint_rgb[1]
    arr[:, :, 2] *= tint_rgb[2]
    out = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB")
    return _save_baseline_jpg(out, os.path.join(TEX_DIR, out_name), size=None, quality=quality)


def _copy_normal(src_name: str, out_name: str, size=(512, 512), quality=74) -> int:
    src = os.path.join(PH_DIR, src_name)
    im = Image.open(src).convert("RGB")
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, out_name), size=size, quality=quality)


def _load_font(size: int, bold: bool = True):
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def build_hessian_fachwerk_tex() -> int:
    """Authentic Nordhessen Fachwerk timber framing on Poly Haven warm lime plaster."""
    src = os.path.join(PH_DIR, "painted_plaster_wall_diff.jpg")
    im = Image.open(src).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr[:, :, 0] *= 0.99
    arr[:, :, 1] *= 0.95
    arr[:, :, 2] *= 0.84
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)

    oak_dark = (64, 43, 30)
    oak_mid = (82, 56, 38)
    oak_edge = (44, 28, 19)

    def beam(x0, y0, x1, y1):
        dr.rectangle([x0, y0, x1, y1], fill=oak_dark, outline=oak_edge, width=2)
        if (x1 - x0) > (y1 - y0):
            dr.line([(x0 + 2, (y0 + y1) // 2), (x1 - 2, (y0 + y1) // 2)], fill=oak_mid, width=4)
        else:
            dr.line([((x0 + x1) // 2, y0 + 2), ((x0 + x1) // 2, y1 - 2)], fill=oak_mid, width=4)

    # Horizontal sill, mid-rail (Brustriegel), and top plate beams
    beam(0, 0, 511, 22)
    beam(0, 242, 511, 266)
    beam(0, 488, 511, 511)
    # Vertical posts (Staender)
    for px in (0, 162, 334, 490):
        beam(px, 0, min(511, px + 22), 511)
    # Diagonal Hessian braces (Streben) in outer bays
    for (p0, p1) in [
        ((20, 242), (164, 22)),
        ((492, 242), (354, 22)),
        ((20, 488), (164, 266)),
        ((492, 488), (354, 266)),
    ]:
        dr.line([p0, p1], fill=oak_dark, width=18)
        dr.line([p0, p1], fill=oak_mid, width=5)

    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "hessian_fachwerk.jpg"), size=(512, 512), quality=84)


def build_entrance_door_tex() -> int:
    """German multi-family & residential entrance door with aluminum frame, buzzer & mailbox bank."""
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (54, 58, 64))
    dr = ImageDraw.Draw(im)

    dr.rectangle([0, 0, W - 1, H - 1], fill=(52, 56, 62), outline=(34, 38, 44), width=8)
    # Top transom light (opaque tinted architectural panel, strictly 0.0 emissive)
    dr.rectangle([20, 18, W - 20, 114], fill=(42, 50, 58), outline=(86, 90, 96), width=4)
    for gx in range(32, W - 30, 20):
        dr.line([(gx, 24), (gx - 26, 108)], fill=(58, 70, 82), width=3)

    # Door leaf + recessed dark safety glass strip + brushed steel bar handle
    dr.rectangle([20, 128, 326, H - 14], fill=(48, 52, 58), outline=(84, 88, 94), width=5)
    dr.rectangle([48, 156, 298, 404], fill=(32, 40, 48), outline=(92, 96, 102), width=4)
    dr.polygon([(56, 164), (190, 164), (112, 396), (56, 396)], fill=(54, 66, 78))
    dr.rectangle([60, 314, 286, 330], fill=(198, 202, 206), outline=(118, 122, 126), width=2)
    dr.rectangle([26, 418, 320, H - 20], fill=(74, 78, 84), outline=(50, 54, 58), width=2)

    # German Briefkastenanlage (brushed aluminum mailboxes + intercom)
    dr.rectangle([340, 128, W - 20, H - 14], fill=(176, 180, 184), outline=(82, 86, 92), width=5)
    dr.rectangle([356, 148, W - 36, 246], fill=(198, 202, 206), outline=(110, 114, 118), width=3)
    for r in range(4):
        by = 162 + r * 20
        dr.rectangle([368, by, 428, by + 12], fill=(238, 236, 224), outline=(120, 120, 116), width=1)
        dr.ellipse([446, by + 1, 458, by + 13], fill=(42, 44, 48))
    for r in range(6):
        my = 262 + r * 36
        dr.rectangle([356, my, W - 36, my + 30], fill=(166, 170, 174), outline=(104, 108, 112), width=2)
        dr.rectangle([368, my + 8, W - 48, my + 16], fill=(42, 46, 50))

    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "entrance_door_de.jpg"), size=(512, 512), quality=84)


def build_garage_door_tex() -> int:
    """Opaque matte ribbed painted-steel German sectional garage door (0.0 emissive)."""
    src = os.path.join(BAU_TEX, "baunatal_garage_door.png")
    if os.path.exists(src):
        im = Image.open(src).convert("RGB")
        return _save_baseline_jpg(im, os.path.join(TEX_DIR, "garage_door_steel.jpg"), size=(512, 512), quality=84)

    W, H = 512, 512
    im = Image.new("RGB", (W, H), (210, 208, 202))
    dr = ImageDraw.Draw(im)
    for x in range(0, W, 16):
        dr.rectangle([x, 0, x + 10, H], fill=(218, 216, 210))
        dr.rectangle([x + 11, 0, x + 13, H], fill=(174, 172, 166))
        dr.rectangle([x + 14, 0, x + 15, H], fill=(230, 228, 222))
    for y in (128, 256, 384):
        dr.rectangle([0, y - 3, W, y + 2], fill=(136, 136, 132))
    dr.rectangle([232, 342, 280, 360], fill=(42, 44, 48), outline=(120, 122, 126), width=2)
    dr.rectangle([0, H - 18, W, H], fill=(40, 42, 44))
    dr.rectangle([0, 0, W - 1, H - 1], outline=(134, 134, 130), width=8)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "garage_door_steel.jpg"), size=(512, 512), quality=84)


def build_cladding_steel_tex() -> int:
    """Ribbed galvanized / light-grey industrial Trapezblech wall sandwich panel (0.0 emissive)."""
    W, H = 512, 512
    arr = np.zeros((H, W, 3), dtype=np.float32)
    rng = np.random.default_rng(9102)
    # Vertical trapezoidal flutes repeating every 32 px
    x = np.arange(W, dtype=np.float32)
    phase = (x % 32.0) / 32.0
    shade = np.where(phase < 0.35, 0.84, np.where(phase < 0.45, 0.70, np.where(phase < 0.80, 0.76, 0.90)))
    # Subtle horizontal panel seam joints
    y_seam = np.ones((H, 1), dtype=np.float32)
    for sy in (128, 256, 384):
        y_seam[sy - 2 : sy + 2, 0] = 0.62
    pat = (shade[None, :] * y_seam)[:, :, None]
    noise = rng.normal(0.0, 0.012, (H, W, 1))
    arr[:, :, 0] = (pat[:, :, 0] * 0.96 + noise[:, :, 0]) * 235.0
    arr[:, :, 1] = (pat[:, :, 0] * 0.98 + noise[:, :, 0]) * 238.0
    arr[:, :, 2] = (pat[:, :, 0] * 1.00 + noise[:, :, 0]) * 242.0
    im = Image.fromarray(np.clip(arr, 40, 236).astype(np.uint8), "RGB")
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "cladding_steel.jpg"), size=(512, 512), quality=82)


def build_loading_dock_door_tex() -> int:
    """Opaque German logistics sectional roller bay door with dark rubber dock seal & hazard chevrons (0.0 emissive)."""
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (54, 58, 64))
    dr = ImageDraw.Draw(im)

    # Thick black rubber dock shelter seal framing left, right, top
    dr.rectangle([0, 0, W - 1, H - 1], fill=(38, 40, 44))
    # Yellow/black industrial clearance stripes on outer rubber flaps
    for sy in range(28, H - 40, 48):
        dr.polygon([(6, sy), (28, sy - 14), (28, sy + 6), (6, sy + 20)], fill=(216, 174, 24))
        dr.polygon([(W - 28, sy - 14), (W - 6, sy), (W - 6, sy + 20), (W - 28, sy + 6)], fill=(216, 174, 24))

    # Recessed industrial grey-silver ribbed sectional roller door slats
    dx0, dx1, dy0, dy1 = 36, W - 36, 32, H - 14
    dr.rectangle([dx0, dy0, dx1, dy1], fill=(138, 144, 150), outline=(44, 48, 52), width=4)
    slat_h = 44
    for y in range(dy0, dy1, slat_h):
        dr.rectangle([dx0 + 2, y, dx1 - 2, min(dy1, y + slat_h - 4)], fill=(154, 160, 166))
        dr.rectangle([dx0 + 2, min(dy1, y + slat_h - 4), dx1 - 2, min(dy1, y + slat_h)], fill=(96, 102, 108))
        # Fine micro-ribbing
        for ry in range(y + 8, min(dy1, y + slat_h - 6), 10):
            dr.line([(dx0 + 4, ry), (dx1 - 4, ry)], fill=(136, 142, 148), width=2)

    # Row of 3 dark opaque polycarbonate inspection panes (strictly dark, 0.0 emissive)
    py0, py1 = dy0 + 96, dy0 + 132
    for px in (72, 200, 328):
        dr.rectangle([px, py0, px + 112, py1], fill=(34, 42, 50), outline=(48, 52, 56), width=4)

    # Heavy steel dock bumper blocks & bottom weather seal
    dr.rectangle([dx0, H - 30, dx1, H - 10], fill=(34, 36, 38))
    dr.rectangle([10, H - 72, 46, H - 8], fill=(28, 30, 32), outline=(88, 90, 94), width=2)
    dr.rectangle([W - 46, H - 72, W - 10, H - 8], fill=(28, 30, 32), outline=(88, 90, 94), width=2)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "loading_dock_door.jpg"), size=(512, 512), quality=84)


def build_village_shop_signs_tex() -> int:
    """4x2 crisp Nordhessen / Fuldabrueck / Lohfelden main-street fascia signs (100% ASCII, 0.0 emissive)."""
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (36, 40, 48))
    dr = ImageDraw.Draw(im)
    signs = [
        ((0, 0, 512, 128),      (126, 38, 30),  (250, 240, 216), "BAECKEREI & CAFE"),
        ((512, 0, 1024, 128),   (28, 86, 56),   (248, 248, 244), "LOHFELDEN APOTHEKE"),
        ((0, 128, 512, 256),    (34, 52, 86),   (246, 246, 242), "FRISEUR HAUPTSTRASSE"),
        ((512, 128, 1024, 256), (144, 62, 28),  (252, 246, 230), "LANDFLEISCHEREI"),
        ((0, 256, 512, 384),    (58, 42, 32),   (244, 224, 158), "GASTHOF ZUR FULDA"),
        ((512, 256, 1024, 384), (176, 28, 32),  (248, 248, 246), "SPARKASSE & SERVICE"),
        ((0, 384, 512, 512),    (58, 76, 44),   (246, 244, 234), "BLUMEN & GARTEN"),
        ((512, 384, 1024, 512), (108, 32, 44),  (250, 246, 238), "PIZZERIA & BISTRO"),
    ]
    fnt = _load_font(36, bold=True)
    for box, bg, fg, txt in signs:
        x0, y0, x1, y1 = box
        dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=bg, outline=(228, 224, 214), width=4)
        _draw_centered(dr, box, txt, fnt, fg)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "village_signs_de.jpg"), size=(1024, 512), quality=84)


def build_industriepark_signs_tex() -> int:
    """4x2 crisp German logistics & commercial park fascia signs for Industriepark A7 (100% ASCII)."""
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (30, 36, 44))
    dr = ImageDraw.Draw(im)
    signs = [
        ((0, 0, 512, 128),      (24, 58, 108),  (248, 248, 246), "LOGISTIK ZENTRUM A7"),
        ((512, 0, 1024, 128),   (186, 46, 30),  (252, 248, 240), "SPEDITION NORDHESSEN"),
        ((0, 128, 512, 256),    (38, 46, 56),   (238, 198, 42),  "GEWERBEPARK KASSEL"),
        ((512, 128, 1024, 256), (22, 86, 62),   (248, 250, 248), "PACKZENTRUM LOHFELDEN"),
        ((0, 256, 512, 384),    (44, 62, 88),   (246, 248, 250), "NUTZFAHRZEUGE SERVICE"),
        ((512, 256, 1024, 384), (154, 78, 24),  (252, 248, 238), "BAUSTOFFE & TECHNIK"),
        ((0, 384, 512, 512),    (26, 78, 124),  (244, 248, 252), "KUEHLLOGISTIK FULDA"),
        ((512, 384, 1024, 512), (48, 52, 58),   (244, 244, 240), "INDUSTRIEPARK A7"),
    ]
    fnt = _load_font(34, bold=True)
    for box, bg, fg, txt in signs:
        x0, y0, x1, y1 = box
        dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=bg, outline=(218, 222, 228), width=4)
        _draw_centered(dr, box, txt, fnt, fg)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "industriepark_signs_de.jpg"), size=(1024, 512), quality=84)


def main():
    total = 0
    jobs = [
        # Shared Poly Haven stucco base (5 variants tinted via glTF baseColorFactor!) + normal
        ("stucco_white.jpg",    lambda: _tint_polyhaven("painted_plaster_wall_diff.jpg", "stucco_white.jpg", (0.97, 0.97, 0.95), (512, 512), 80)),
        ("stucco_nor.jpg",      lambda: _copy_normal("painted_plaster_wall_nor.jpg", "stucco_nor.jpg", (512, 512), 74)),
        # Nordhessen Fachwerk + Red & Buff Klinker brick (facades + courtyard brick walls!)
        ("hessian_fachwerk.jpg", build_hessian_fachwerk_tex),
        ("klinker_red.jpg",     lambda: _tint_polyhaven("red_brick_03_diff.jpg", "klinker_red.jpg", (0.96, 0.90, 0.86), (512, 512), 80, 1.05)),
        ("klinker_red_nor.jpg", lambda: _copy_normal("red_brick_03_nor.jpg", "klinker_red_nor.jpg", (512, 512), 74)),
        ("klinker_buff.jpg",    lambda: _tint_polyhaven("brick_wall_001_diff.jpg", "klinker_buff.jpg", (1.02, 0.94, 0.82), (512, 512), 80)),
        # Pitched roofs (clay tiles + dark slate) + normal
        ("roof_clay.jpg",       lambda: _tint_polyhaven("clay_roof_tiles_02_diff.jpg", "roof_clay.jpg", (1.04, 0.88, 0.78), (512, 512), 80)),
        ("roof_clay_nor.jpg",   lambda: _copy_normal("clay_roof_tiles_02_nor.jpg", "roof_clay_nor.jpg", (512, 512), 74)),
        ("roof_slate.jpg",      lambda: _tint_polyhaven("roof_slates_02_diff.jpg", "roof_slate.jpg", (0.86, 0.88, 0.92), (512, 512), 80)),
        # Plinths & industrial concrete
        ("concrete_plinth.jpg", lambda: _tint_polyhaven("concrete_wall_008_diff.jpg", "concrete_plinth.jpg", (0.82, 0.82, 0.80), (512, 512), 78)),
        ("stone_plinth.jpg",    lambda: _tint_polyhaven("sandstone_blocks_04_diff.jpg", "stone_plinth.jpg", (0.88, 0.84, 0.78), (512, 512), 80)),
        # Courtyard & truck apron surfaces
        ("courtyard_asphalt.jpg", lambda: _tint_polyhaven("asphalt_02_diff.jpg", "courtyard_asphalt.jpg", (0.90, 0.92, 0.94), (512, 512), 78)),
        ("courtyard_pavers.jpg",  lambda: _tint_polyhaven("rectangular_paving_diff.jpg", "courtyard_pavers.jpg", (0.95, 0.94, 0.91), (512, 512), 80)),
        ("hedge_foliage.jpg",     lambda: _tint_polyhaven("park_grass_diff.jpg", "hedge_foliage.jpg", (0.52, 0.74, 0.40), (256, 256), 78)),
        # Opaque doors, industrial metal cladding & fascia signage
        ("garage_door_steel.jpg",   build_garage_door_tex),
        ("entrance_door_de.jpg",    build_entrance_door_tex),
        ("cladding_steel.jpg",      build_cladding_steel_tex),
        ("loading_dock_door.jpg",   build_loading_dock_door_tex),
        ("village_signs_de.jpg",    build_village_shop_signs_tex),
        ("industriepark_signs_de.jpg", build_industriepark_signs_tex),
    ]
    for name, fn in jobs:
        sz = fn()
        total += sz
        print(f"  [TEX] {name:28s}: {sz / 1024.0:6.1f} KB")
    print(f"Total texture kit: {total / 1024.0:.1f} KB ({total / (1024.0 * 1024.0):.2f} MiB)")


if __name__ == "__main__":
    main()
