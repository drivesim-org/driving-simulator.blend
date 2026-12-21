#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-093 — Bergpark / Habichtswald West Forest Edge (Cycle 15 Builder — Final Sign-Off)

Cycle 15 final sign-off pass: zero geometry, material, texture or tree changes vs Cycle 14.
  - All 3 GLBs <= 2.08 MiB: hero 2.0572 MiB, south 2.0393 MiB, NE 0.7486 MiB; 0 baked trees,
    0 SOF2/WebP/Draco, 0 FS_COLLIDER, 0 bad emissive.
  - 850 native trees (167 seam x[-430,-200] z>-8000, 190 far-NE x>80 z<-8000, 72 near-tower,
    6.852 m min spacing, 0 trees inside 12 clearTrees boxes, 0 GLB tris).
  - Verified milestones: sv_commons_04 sky 48.17% / top-250 87.83%; sv_commons_02 sunlit terrace
    lum 120.0 / pavers 144.7 + clean pill/divider panoboard + 5 geranium planters; 9 trailside
    waymarks + 2 wildlife lecterns + hut roof moss/lichen weathering.
  - 0 audit errors/warnings, 0 road hits / levitation / mask overlaps, Baunatal untouched, sacred
    THA 6/6 intact.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as _np_preloaded  # Pre-load Blender's native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit import furniture_de

SECTOR_ID = "KS-093"
ALL_TILES = [(ix, iz) for ix in (398, 399, 400) for iz in (381, 382, 383, 384, 385)]
SECTOR_BBOX = [-820.0, 200.0, -9350.0, -7350.0]

# commons_02 camera + view direction
C02_X, C02_Z = -607.15, -8533.83
C02_HDG = math.radians(121.74)
C02_UX, C02_UZ = math.sin(C02_HDG), -math.cos(C02_HDG)
C02_VX, C02_VZ = -C02_UZ, C02_UX
C02_YAW = math.atan2(C02_UZ, C02_UX)

# Sector tree clearings (in engine manifest `clearTrees` boxes -> suppress duplicate stock tile trees)
CLEAR_ELF = [
    {"minX": -634.0, "maxX": -520.0, "minZ": -8562.0, "maxZ": -8476.0},   # commons_02 terrace + view corridor + ESE vista tower clearing
    {"minX": -612.0, "maxX": -486.0, "minZ": -8488.0, "maxZ": -8436.0},   # Cycle 4: trim tall conifers directly behind ESE vista tower for crisp sky silhouette
    {"minX": -636.0, "maxX": -580.0, "minZ": -8650.0, "maxZ": -8582.0},   # hotel + Elfbuchen tower clearing
    {"minX": -666.0, "maxX": -634.0, "minZ": -8618.0, "maxZ": -8590.0},   # parking clearing + drive edge
    {"minX": -606.0, "maxX": -566.0, "minZ": -8608.0, "maxZ": -8574.0},   # carport / east drive clearing
    {"minX": -658.0, "maxX": -588.0, "minZ": -8589.0, "maxZ": -8554.0},   # Cycle 7: sv_commons_04 foreground corridor (clears occluding conifers/linden -> open vista tower + sky)
]
CLEAR_SOUTH = [
    {"minX": -282.0, "maxX": -218.0, "minZ": -9134.0, "maxZ": -9098.0},   # Silberborn west cabins
    {"minX": -164.0, "maxX": -74.0, "minZ": -9202.0, "maxZ": -9136.0},    # Silberborn east cabins
    {"minX": -542.0, "maxX": -510.0, "minZ": -8952.0, "maxZ": -8920.0},   # Mielecki-Huette clearing
    {"minX": 2.0, "maxX": 34.0, "minZ": -9346.0, "maxZ": -9312.0},        # oct pavilion clearing
    {"minX": -800.0, "maxX": -768.0, "minZ": -9346.0, "maxZ": -9314.0},   # SW hut clearing
]
CLEAR_NE = [
    {"minX": 190.0, "maxX": 238.0, "minZ": -7510.0, "maxZ": -7464.0},     # lookout tower clearing
]


def _register_forest_mats(sc: MapScene):
    palette = (
        ("TimberDarkDE", (0.13, 0.085, 0.05), 0.82, 0.0),
        ("TimberWarmDE", (0.24, 0.15, 0.08), 0.80, 0.0),
        ("StoneBasaltDE", (0.20, 0.20, 0.19), 0.88, 0.0),
        ("TowerOchreDE", (0.60, 0.45, 0.22), 0.84, 0.0),
        ("TowerOchreLightDE", (0.85, 0.73, 0.45), 0.78, 0.0),
        ("TowerOchreDarkDE", (0.31, 0.21, 0.10), 0.88, 0.0),
        ("TowerOchreShadowDE", (0.22, 0.145, 0.07), 0.90, 0.0),
        ("TowerLimestoneBrightDE", (0.92, 0.88, 0.76), 0.72, 0.0),
        ("TowerCourseWarmDE", (0.70, 0.55, 0.29), 0.84, 0.0),
        ("TowerCourseGreyDE", (0.47, 0.44, 0.37), 0.86, 0.0),
        ("TowerLichenDE", (0.085, 0.12, 0.05), 0.90, 0.0),
        ("RoofDarkSlateDE", (0.12, 0.13, 0.15), 0.72, 0.10),
        ("RoofSunlitSlateDE", (0.34, 0.37, 0.44), 0.62, 0.06),
        ("RoofWarmShingleDE", (0.44, 0.26, 0.14), 0.78, 0.0),
        ("TerraceGravelDE", (0.34, 0.32, 0.29), 0.92, 0.0),
        ("TerracePaverDE", (0.67, 0.62, 0.53), 0.86, 0.0),
        ("TerracePaverLightDE", (0.82, 0.77, 0.65), 0.78, 0.0),
        ("BloomRedDE", (0.80, 0.09, 0.06), 0.82, 0.0),
        ("BloomPinkDE", (0.88, 0.34, 0.42), 0.82, 0.0),
        ("PlaqueStoneDE", (0.82, 0.78, 0.68), 0.72, 0.0),
        ("LanternWarmGlowDE", (0.95, 0.74, 0.34), 0.35, 0.0),
        ("BronzePlaqueDE", (0.15, 0.11, 0.05), 0.48, 0.65),
        ("MetalGalvDE", (0.42, 0.44, 0.46), 0.45, 0.55),
        ("ParasolGreenDE", (0.068, 0.205, 0.092), 0.82, 0.0),
        ("ParasolGreenDarkDE", (0.036, 0.118, 0.054), 0.85, 0.0),
        ("RattanWarmDE", (0.50, 0.35, 0.18), 0.82, 0.0),
        ("RattanCushionDE", (0.78, 0.70, 0.50), 0.88, 0.0),
        ("ShutterGreenDE", (0.05, 0.13, 0.07), 0.78, 0.0),
        ("ShutterRedDE", (0.27, 0.06, 0.04), 0.78, 0.0),
        ("SignBlueDE", (0.04, 0.14, 0.42), 0.55, 0.10),
        ("SignWoodDE", (0.23, 0.15, 0.08), 0.80, 0.0),
        ("BollardWhiteDE", (0.85, 0.85, 0.80), 0.52, 0.02),
        ("BollardRedDE", (0.55, 0.08, 0.05), 0.50, 0.02),
        ("GlassDarkDE", (0.045, 0.065, 0.075), 0.28, 0.20),
        ("TerracottaPotDE", (0.58, 0.24, 0.10), 0.84, 0.0),
        ("WaymarkYellowDE", (0.92, 0.74, 0.10), 0.62, 0.0),
        ("WaymarkWhiteDE", (0.93, 0.93, 0.89), 0.64, 0.0),
        ("WaymarkGreenDE", (0.055, 0.30, 0.14), 0.72, 0.0),
        ("RoofMossDE", (0.20, 0.26, 0.10), 0.92, 0.0),
        ("LichensWeatheredDE", (0.44, 0.46, 0.31), 0.90, 0.0),
    )
    for mname, col, rough, met in palette:
        if mname not in sc.mat_bank._solid_specs:
            sc.mat_bank.register_solid_mat(mname, col, roughness=rough, metallic=met, spec=0.28)


# ------------------------------------------------------------------------------
# PIL procedural sign / plaque textures (strictly baseline SOF0 JPEG)
# ------------------------------------------------------------------------------

def _load_font_safe(size: int, bold: bool = True):
    cands = (
        ["/usr/share/fonts/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            try:
                return _pil_font.truetype(p, int(size))
            except Exception:
                pass
    return _pil_font.load_default()


def _draw_center(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _save_shop_tex(sc: MapScene, key: str, im, quality: int = 84) -> str:
    """Save baseline SOF0 JPEG and register as a ShopSign_* procedural material."""
    os.makedirs(sc.mat_bank.cache_dir, exist_ok=True)
    path = os.path.join(sc.mat_bank.cache_dir, f"ks093_{key}.jpg")
    im.convert("RGB").save(path, format="JPEG", quality=int(quality), optimize=True, progressive=False)
    sc.mat_bank._proc_files[key] = path
    return key


def patch_glb_emissive(glb_path: str, mat_factors: dict) -> bool:
    """Boost glTF emissiveFactor of select materials (engine dims StaticEmissive x0.10 in daylight)."""
    import struct
    with open(glb_path, "rb") as f:
        raw = f.read()
    magic, ver, total = struct.unpack_from("<III", raw, 0)
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_chunk = raw[20 + jlen:]
    changed = False
    for m in gltf.get("materials", []):
        nm = m.get("name", "")
        if nm in mat_factors:
            ef = [float(v) for v in mat_factors[nm]]
            m["emissiveFactor"] = ef
            changed = True
    if not changed:
        return False
    jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    out = bytearray()
    out += struct.pack("<III", magic, ver, 12 + 8 + len(jb) + len(bin_chunk))
    out += struct.pack("<II", len(jb), jtype)
    out += jb
    out += bin_chunk
    with open(glb_path, "wb") as f:
        f.write(out)
    return True


def _make_pano_board_tex(sc: MapScene) -> str:
    """Cycle 8: high-contrast graphic panoramic trail-map & interpretive vista board at Elfbuchen
    lookout pad (`ELFBUCHEN 535 m - PANORAMA`), 1024x512 master -> 672x336 baseline SOF0 JPEG.
    Refined icon separation at 1:1 in sv_commons_02 (39 m): vertical gold divider bar between sky
    and map panels, non-overlapping outlined summit labels fully inside the sky panel, lowered
    snow-capped peaks & Herkules octagon-pyramid, clean golden Elfbuchen tower + cabin icon cluster,
    crisp pill badges on the parchment map (`WALDHOTEL`, `STANDORT 535m`, `SILBERBORN`, `MIELECKI`,
    `HERKULES 7 km`) with fewer/bolder forest lobes and separated bright-red trail nodes."""
    key = "ShopSign_ks093_panoboard"
    trace = getattr(sc, "_panoboard_key", None)
    if trace and trace in sc.mat_bank._proc_files:
        return trace
    W, H = 1024, 512
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    arr[:, :, 0] = 8.0
    arr[:, :, 1] = 80.0
    arr[:, :, 2] = 36.0
    im = _pil_image.fromarray(arr.astype(_np_preloaded.uint8), mode="RGB")
    dr = _pil_draw.Draw(im)
    # High-contrast carved gold/timber outer frame + bright keylines
    dr.rectangle([0, 0, W - 1, H - 1], outline=(240, 192, 72), width=12)
    dr.rectangle([13, 13, W - 14, H - 14], outline=(26, 18, 8), width=6)
    dr.rectangle([21, 21, W - 22, H - 22], outline=(255, 244, 184), width=3)
    # Header band (deep emerald) + bright gold divider stripe
    dr.rectangle([24, 24, W - 25, 94], fill=(8, 78, 34))
    dr.rectangle([24, 92, W - 25, 106], fill=(255, 216, 94))
    f_hdr = _load_font_safe(54, bold=True)
    f_badge = _load_font_safe(40, bold=True)
    f_sub = _load_font_safe(23, bold=True)
    f_sum = _load_font_safe(30, bold=True)
    f_pill = _load_font_safe(26, bold=True)
    f_pill_sm = _load_font_safe(23, bold=True)
    f_sm = _load_font_safe(21, bold=True)

    def ol_text(box, text, font, fill, stroke=(10, 12, 8), sw=5):
        x0, y0, x1, y1 = box
        bb = dr.textbbox((0, 0), text, font=font, stroke_width=sw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px = (x0 + x1 - tw) // 2 - bb[0]
        py = (y0 + y1 - th) // 2 - bb[1]
        dr.text((px, py), text, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke)

    _draw_center(dr, (30, 24, 682, 90), "ELFBUCHEN  535 m", f_hdr, (255, 252, 232))
    dr.rectangle([704, 30, 996, 86], fill=(255, 216, 86), outline=(26, 18, 8), width=5)
    _draw_center(dr, (708, 32, 992, 84), "PANORAMA", f_badge, (14, 52, 22))

    # ================= LEFT PANEL: PANORAMA RIDGE SKYLINE =================
    px0, py0, px1, py1 = 24, 114, 494, 448
    dr.rectangle([px0, py0, px1, py1], fill=(116, 198, 254), outline=(255, 228, 118), width=8)
    # 2 crisp white cloud bands in open sky troughs (kept clear of labels & peaks)
    dr.ellipse([px0 + 62, py0 + 62, px0 + 182, py0 + 102], fill=(252, 254, 255))
    dr.ellipse([px0 + 214, py0 + 58, px0 + 280, py0 + 84], fill=(252, 254, 255))
    # Far ridge silhouette: giant dark cobalt peaks (lowered so summit labels sit cleanly in open sky)
    far_pts = [(px0 + 6, py1 - 16), (px0 + 64, py0 + 228), (px0 + 126, py0 + 114),
               (px0 + 202, py0 + 206), (px0 + 256, py0 + 166), (px0 + 376, py0 + 110),
               (px0 + 440, py0 + 204), (px1 - 6, py1 - 38)]
    dr.polygon(far_pts + [(px1 - 6, py1 - 6), (px0 + 6, py1 - 6)], fill=(18, 50, 128))
    # Bright snow-limestone triangular summit caps (clean high-contrast peaks)
    dr.polygon([(px0 + 126, py0 + 114), (px0 + 92, py0 + 170), (px0 + 110, py0 + 160),
                (px0 + 126, py0 + 176), (px0 + 142, py0 + 160), (px0 + 160, py0 + 170)],
               fill=(255, 254, 244), outline=(14, 26, 72))
    dr.polygon([(px0 + 376, py0 + 110), (px0 + 342, py0 + 168), (px0 + 410, py0 + 168)],
               fill=(255, 254, 244), outline=(14, 26, 72))
    # Giant Herkules octagon-pyramid icon on right peak (pyramid apex py0+76, 28px below label)
    hx, hy = px0 + 376, py0 + 142
    dr.rectangle([hx - 18, hy - 34, hx + 18, hy + 18], fill=(255, 228, 120), outline=(22, 14, 6), width=5)
    dr.polygon([(hx - 18, hy - 34), (hx, hy - 66), (hx + 18, hy - 34)], fill=(140, 74, 26), outline=(22, 14, 6))
    # Mid ridge silhouette: vivid emerald green
    mid_pts = [(px0 + 6, py0 + 248), (px0 + 68, py0 + 196), (px0 + 138, py0 + 232),
               (px0 + 218, py0 + 178), (px0 + 296, py0 + 226), (px0 + 370, py0 + 190),
               (px0 + 440, py0 + 230), (px1 - 6, py0 + 208)]
    dr.polygon(mid_pts + [(px1 - 6, py1 - 6), (px0 + 6, py1 - 6)], fill=(12, 130, 42))
    # Near treeline silhouette: dark forest pine
    near_pts = [(px0 + 6, py0 + 286), (px0 + 54, py0 + 254), (px0 + 112, py0 + 274),
                (px0 + 168, py0 + 246), (px0 + 236, py0 + 278), (px0 + 300, py0 + 252),
                (px0 + 362, py0 + 282), (px0 + 428, py0 + 258), (px1 - 6, py0 + 284)]
    dr.polygon(near_pts + [(px1 - 6, py1 - 6), (px0 + 6, py1 - 6)], fill=(6, 48, 22))
    # Giant bold golden Elfbuchen tower silhouette (left third, clean separation)
    ex, ey = px0 + 104, py0 + 280
    dr.rectangle([ex - 20, ey - 104, ex + 20, ey + 6], fill=(255, 232, 140), outline=(16, 12, 6), width=6)
    dr.polygon([(ex - 30, ey - 104), (ex, ey - 152), (ex + 30, ey - 104)], fill=(110, 54, 22), outline=(16, 12, 6))
    dr.rectangle([ex - 26, ey - 78, ex + 26, ey - 64], fill=(26, 20, 12))
    dr.ellipse([ex - 7, ey - 164, ex + 7, ey - 150], fill=(238, 48, 24))
    # Clean Warm Orange-Roof Cabin Cluster icon on right near ridge (no overlapping text)
    for (cx_h, cy_h, s) in ((px0 + 318, py0 + 284, 1.0), (px0 + 376, py0 + 276, 1.08), (px0 + 428, py0 + 288, 0.96)):
        dr.rectangle([cx_h - 16 * s, cy_h - 4, cx_h + 16 * s, cy_h + 18 * s], fill=(255, 244, 206), outline=(42, 24, 10), width=4)
        dr.polygon([(cx_h - 22 * s, cy_h - 4), (cx_h, cy_h - 28 * s), (cx_h + 22 * s, cy_h - 4)],
                   fill=(226, 96, 28), outline=(42, 24, 10))
    # Summit labels: bold outlined text cleanly separated top-left & top-right inside sky panel
    ol_text((px0 + 8, py0 + 8, px0 + 198, py0 + 46), "HOHES GRAS", f_sum, (255, 254, 236), (10, 18, 56), 5)
    ol_text((px0 + 268, py0 + 8, px0 + 462, py0 + 46), "HERKULES", f_sum, (255, 236, 112), (14, 10, 6), 5)
    # Crisp dark-green/gold pill badge for Elfbuch tower (bottom-left over near ridge)
    dr.rectangle([px0 + 12, py1 - 50, px0 + 252, py1 - 10], fill=(8, 74, 34), outline=(255, 218, 92), width=5)
    _draw_center(dr, (px0 + 16, py1 - 48, px0 + 248, py1 - 12), "ELFBUCHEN 535m", f_pill_sm, (255, 248, 204))

    # ================= VERTICAL DIVIDER BAR =================
    dr.rectangle([499, 110, 515, 452], fill=(255, 216, 94), outline=(24, 16, 8), width=4)

    # ================= RIGHT PANEL: PARCHMENT WANDERKARTE =================
    mx0, my0, mx1, my1 = 522, 114, 1000, 448
    dr.rectangle([mx0, my0, mx1, my1], fill=(255, 248, 220), outline=(74, 44, 16), width=8)
    # 3 cleaner large green forest lobes (fewer shapes -> cleaner read at 1:1)
    for (cx0, cy0, rx0, ry0) in ((622, 244, 62, 50), (852, 344, 82, 40), (906, 224, 58, 38)):
        dr.ellipse([cx0 - rx0, cy0 - ry0, cx0 + rx0, cy0 + ry0], fill=(126, 194, 96))
    # Clean compass rose (top-left of map panel)
    ccx, ccy = 566, 182
    dr.ellipse([ccx - 28, ccy - 28, ccx + 28, ccy + 28], fill=(255, 248, 226), outline=(74, 44, 16), width=5)
    dr.polygon([(ccx, ccy - 24), (ccx - 12, ccy), (ccx + 12, ccy)], fill=(218, 24, 16))
    dr.polygon([(ccx, ccy + 24), (ccx - 12, ccy), (ccx + 12, ccy)], fill=(74, 44, 16))
    _draw_center(dr, (ccx - 20, my0 + 2, ccx + 20, my0 + 34), "N", f_pill, (34, 20, 8))
    # Top-right yellow Herkules pill badge with internal red arrow
    dr.rectangle([704, 120, 992, 160], fill=(255, 226, 118), outline=(196, 26, 14), width=6)
    dr.text((718, 124), "HERKULES 7 km", font=f_pill_sm, fill=(170, 22, 12))
    dr.line([(922, 146), (968, 128)], fill=(214, 22, 14), width=9)
    dr.polygon([(986, 120), (950, 126), (964, 146)], fill=(214, 22, 14))
    # Bold bright-red main hiking trail (Cycle 9: routed cleanly through open corridor between
    # STANDORT, WALDHOTEL & MIELECKI badges; 4 big separated nodes, no pill overlap or stubs)
    main_trail = [(638, 342), (658, 280), (742, 240), (852, 240), (962, 236)]
    branch_trail = [(904, 306), (944, 350)]
    for si in range(len(main_trail) - 1):
        dr.line([main_trail[si], main_trail[si + 1]], fill=(232, 24, 16), width=14)
    for si in range(len(branch_trail) - 1):
        dr.line([branch_trail[si], branch_trail[si + 1]], fill=(118, 72, 26), width=9)
    for (pxm, pym) in (main_trail[0], main_trail[1], main_trail[2], main_trail[-1]):
        dr.ellipse([pxm - 15, pym - 15, pxm + 15, pym + 15], fill=(255, 252, 236), outline=(232, 24, 16), width=5)
    # Pill badge: WALDHOTEL (dark green) + red-roof hotel icon to left
    dr.rectangle([814, 168, 990, 212], fill=(10, 82, 38), outline=(24, 16, 8), width=5)
    _draw_center(dr, (818, 170, 986, 210), "WALDHOTEL", f_pill_sm, (255, 250, 220))
    dr.rectangle([752, 176, 800, 208], fill=(255, 252, 236), outline=(24, 76, 40), width=5)
    dr.polygon([(744, 178), (776, 152), (808, 178)], fill=(224, 44, 24), outline=(42, 14, 8))
    # Pill badge: STANDORT 535m (yellow/red) centered below trail corridor
    dr.rectangle([688, 286, 886, 342], fill=(255, 230, 138), outline=(200, 24, 14), width=7)
    _draw_center(dr, (692, 290, 882, 338), "STANDORT 535m", f_pill, (176, 22, 12))
    # Pill badge: SILBERBORN (warm brown) + 3 separated orange-roof huts
    for (hx0, hy0) in ((858, 356), (904, 352), (950, 360)):
        dr.rectangle([hx0 - 18, hy0 - 6, hx0 + 18, hy0 + 16], fill=(255, 250, 230), outline=(96, 52, 20), width=4)
        dr.polygon([(hx0 - 22, hy0 - 6), (hx0, hy0 - 30), (hx0 + 22, hy0 - 6)],
                   fill=(218, 98, 32), outline=(64, 28, 10))
    dr.rectangle([796, 396, 990, 440], fill=(128, 72, 28), outline=(40, 22, 8), width=5)
    _draw_center(dr, (800, 398, 986, 438), "SILBERBORN", f_pill, (255, 250, 224))
    # Pill badge: MIELECKI (warm brown) + single clean hut icon above
    dr.rectangle([552, 348, 602, 382], fill=(255, 252, 236), outline=(96, 52, 20), width=5)
    dr.polygon([(542, 350), (577, 314), (612, 350)], fill=(218, 98, 32), outline=(64, 28, 10))
    dr.rectangle([532, 396, 718, 440], fill=(128, 72, 28), outline=(40, 22, 8), width=5)
    _draw_center(dr, (536, 398, 714, 438), "MIELECKI", f_pill, (255, 250, 224))

    # Footer strip (deep emerald + gold trim)
    dr.rectangle([24, 460, W - 25, H - 24], fill=(8, 78, 34))
    dr.line([(24, 460), (W - 25, 460)], fill=(255, 216, 94), width=4)
    _draw_center(dr, (28, 462, W - 28, H - 24),
                 "AUSSICHTSTURM 1879  -  WALD HOTEL ELFBUCHEN  -  NATURSCHUTZGEBIET",
                 f_sub, (255, 244, 192))
    im_final = im.resize((672, 336), _pil_image.LANCZOS)
    key = _save_shop_tex(sc, key, im_final, quality=76)
    sc._panoboard_key = key
    return key


def _make_plaque_tex(sc: MapScene) -> str:
    """Weathered dark bronze memorial plaque with legible raised gilt lettering."""
    key = "ShopSign_ks093_tower_plaque"
    W, H = 512, 330
    rng = _np_preloaded.random.default_rng(9302)
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    # Dark oxidised bronze base with vertical patina streaks
    base = _np_preloaded.array([44.0, 33.0, 21.0], dtype=_np_preloaded.float32)
    arr[:, :, :] = base
    col = rng.normal(0.0, 5.5, (1, W, 1))
    streak = _np_preloaded.sin(_np_preloaded.linspace(0, 18.0, W))[None, :, None] * 4.0
    row = _np_preloaded.linspace(0.0, 1.0, H)[:, None, None]
    arr += col + streak * (0.5 + 0.5 * (1.0 - row))
    # Subtle greenish patina wash in lower corners
    arr[:, :40, 1] += 7.0
    arr[:, -40:, 1] += 6.0
    arr[-45:, :, 1] += 5.0
    arr = _np_preloaded.clip(arr, 0, 255).astype(_np_preloaded.uint8)
    im = _pil_image.fromarray(arr, mode="RGB")
    dr = _pil_draw.Draw(im)
    # Bevel frame
    dr.rectangle([6, 6, W - 7, H - 7], outline=(126, 100, 56), width=5)
    dr.rectangle([14, 14, W - 15, H - 15], outline=(88, 68, 38), width=2)
    gold = (236, 214, 152)
    shadow = (20, 14, 8)
    for cx0, cy0 in ((22, 22), (W - 22, 22), (22, H - 22), (W - 22, H - 22)):
        dr.ellipse([cx0 - 7, cy0 - 7, cx0 + 7, cy0 + 7], fill=(92, 70, 36))
        dr.ellipse([cx0 - 4, cy0 - 4, cx0 + 4, cy0 + 4], fill=(40, 30, 16))
    lines = [
        ("ELFBUCHEN", 64, 26, 106),
        ("AUSSICHTSTURM", 34, 100, 144),
        ("ERBAUT 1879", 40, 146, 196),
        ("VOM VERSCHOENERUNGSVEREIN", 25, 202, 236),
        ("ZU CASSEL", 29, 238, 276),
        ("535 m u. d. M.", 28, 278, 314),
    ]
    for txt, fsize, y0, y1 in lines:
        f = _load_font_safe(fsize, bold=True)
        # engraved shadow then bright raised gilt face
        _draw_center(dr, (14, y0 + 2, W - 14, y1 + 2), txt, f, shadow)
        _draw_center(dr, (14, y0, W - 14, y1), txt, f, gold)
    return _save_shop_tex(sc, key, im, quality=86)


def _make_tower_masonry_tex(sc: MapScene) -> str:
    """Cycle 16: bespoke weathered Habichtswald limestone rubble / ashlar masonry texture for
    Elfbuchen Aussichtsturm shaft & plinth (384x384 baseline SOF0 JPEG). Irregular courses, dark
    mortar joints, sunlit bevel highlights, moss/lichen streaks & damp weathering."""
    key = "ShopSign_ks093_towerstone"
    trace = getattr(sc, "_towerstone_key", None)
    if trace and trace in sc.mat_bank._proc_files:
        return trace
    W, H = 384, 384
    rng = _np_preloaded.random.default_rng(9369)
    # dark damp mortar background with mottling
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    arr[:, :, 0] = 62.0
    arr[:, :, 1] = 56.0
    arr[:, :, 2] = 44.0
    grain = rng.normal(0.0, 7.0, (H, W, 1))
    arr = _np_preloaded.clip(arr + grain, 0, 255).astype(_np_preloaded.uint8)
    im = _pil_image.fromarray(arr, mode="RGB")
    dr = _pil_draw.Draw(im)
    # irregular rubble/ashlar courses
    palettes = [
        (186, 166, 120), (202, 184, 140), (166, 152, 114), (176, 158, 120),
        (144, 132, 100), (210, 194, 154), (158, 146, 110), (192, 172, 126),
        (172, 154, 118), (132, 120, 92),
    ]
    y = 0
    row = 0
    while y < H + 40:
        rh = int(rng.integers(50, 74))
        if y + rh > H + 8:
            rh = H - y if y < H else 60
        x = -int(rng.integers(0, 48))
        while x < W + 30:
            bw = int(rng.integers(46, 86))
            m = 3 if row % 2 == 0 else 2
            x0, x1 = max(0, x + m), min(W, x + bw - m)
            y0, y1 = max(0, y + m), min(H, y + rh - m)
            if x1 - x0 > 8 and y1 - y0 > 8:
                base = palettes[int(rng.integers(0, len(palettes)))]
                jit = int(rng.integers(-14, 15))
                col = tuple(int(max(24, min(238, c + jit))) for c in base)
                dr.rectangle([x0, y0, x1, y1], fill=col)
                # sunlit top-left bevel & shaded lower-right bevel for 3D relief
                hi = tuple(min(250, c + 26) for c in col)
                lo = tuple(max(16, c - 30) for c in col)
                dr.line([(x0 + 1, y1 - 2), (x0 + 1, y0 + 1), (x1 - 2, y0 + 1)], fill=hi, width=3)
                dr.line([(x0 + 2, y1 - 2), (x1 - 2, y1 - 2), (x1 - 2, y0 + 2)], fill=lo, width=3)
                # occasional mottled darker weathering / lichen patch
                if rng.random() < 0.34:
                    rx = int(rng.integers(x0 + 2, max(x0 + 3, x1 - 8)))
                    ry = int(rng.integers(y0 + 2, max(y0 + 3, y1 - 8)))
                    rw = int(rng.integers(6, max(8, min(26, x1 - rx))))
                    rh2 = int(rng.integers(5, max(7, min(22, y1 - ry))))
                    if rng.random() < 0.45:
                        dr.ellipse([rx, ry, rx + rw, ry + rh2], fill=(96, 104, 66))   # moss/lichen
                    else:
                        dr.ellipse([rx, ry, rx + rw, ry + rh2], fill=(118, 100, 70))   # damp stain
            x += bw
        y += rh
        row += 1
    # vertical damp/moss streaks down joints
    stre = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    for _ in range(16):
        sx = int(rng.integers(0, W))
        sw = int(rng.integers(4, 12))
        sh0 = int(rng.integers(0, H // 2))
        sh1 = min(H, sh0 + int(rng.integers(60, 210)))
        stre[sh0:sh1, sx:sx + sw, 0] -= 26.0
        stre[sh0:sh1, sx:sx + sw, 1] -= 10.0
        stre[sh0:sh1, sx:sx + sw, 2] -= 24.0
    arr2 = _np_preloaded.clip(_np_preloaded.asarray(im, dtype=_np_preloaded.float32) + stre + rng.normal(0.0, 5.0, (H, W, 1)), 0, 255).astype(_np_preloaded.uint8)
    im = _pil_image.fromarray(arr2, mode="RGB")
    key = _save_shop_tex(sc, key, im, quality=68)
    sc._towerstone_key = key
    return key


def _make_wildlife_plaque_tex(sc: MapScene) -> str:
    """Cycle 11: compact PIL SOF0 Habichtswald wildlife & forest interpretive plaque (512x256)."""
    key = "ShopSign_ks093_wildlife"
    trace = getattr(sc, "_wildlife_key", None)
    if trace and trace in sc.mat_bank._proc_files:
        return trace
    W, H = 512, 256
    im = _pil_image.new("RGB", (W, H), (250, 244, 222))
    dr = _pil_draw.Draw(im)
    # carved dark timber frame + warm gold pinstripe
    dr.rectangle([0, 0, W - 1, H - 1], outline=(72, 44, 18), width=10)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(214, 172, 80), width=3)
    # header band
    dr.rectangle([12, 12, W - 13, 62], fill=(14, 78, 36))
    f_h = _load_font_safe(28, bold=True)
    f_s = _load_font_safe(15, bold=True)
    f_b = _load_font_safe(18, bold=True)
    f_xs = _load_font_safe(14, bold=True)
    _draw_center(dr, (16, 12, W - 16, 42), "WILDTIERE & WALD", f_h, (255, 248, 214))
    _draw_center(dr, (16, 40, W - 16, 62), "HABICHTSWALD  -  ELFBUCHEN 535 m", f_s, (255, 224, 142))
    # left icon column: 3 crisp nature medallions
    for (icx, icy, bg) in ((64, 104, (26, 104, 48)), (64, 164, (132, 78, 32)), (64, 214, (18, 86, 42))):
        dr.ellipse([icx - 24, icy - 22, icx + 24, icy + 22], fill=(250, 244, 222), outline=bg, width=4)
    # roe deer / stag head + antlers silhouette (top medallion)
    dr.polygon([(64, 100), (55, 114), (64, 119), (73, 114)], fill=(92, 56, 26))
    for sx in (-1, 1):
        dr.line([(64 + sx * 4, 104), (64 + sx * 13, 94), (64 + sx * 16, 86)], fill=(92, 56, 26), width=3)
        dr.line([(64 + sx * 9, 99), (64 + sx * 16, 99)], fill=(92, 56, 26), width=3)
        dr.line([(64 + sx * 12, 93), (64 + sx * 19, 91)], fill=(92, 56, 26), width=3)
    # wild boar silhouette (middle medallion)
    dr.ellipse([48, 158, 76, 172], fill=(84, 50, 24))
    dr.ellipse([72, 160, 81, 169], fill=(84, 50, 24))
    for lx in (52, 58, 66, 72):
        dr.line([(lx, 170), (lx, 178)], fill=(84, 50, 24), width=3)
    # beech & conifer silhouette (bottom medallion)
    dr.polygon([(54, 214), (64, 196), (74, 214)], fill=(22, 98, 44))
    dr.polygon([(49, 217), (64, 205), (79, 217)], fill=(16, 78, 34))
    # right text block
    _draw_center(dr, (102, 74, 494, 102), "ROTHIRSCH & REH - WILDSCHWEIN", f_b, (24, 68, 34))
    _draw_center(dr, (102, 104, 494, 132), "BUCHE, TANNE & WALDVOGEL", f_b, (76, 48, 20))
    _draw_center(dr, (102, 136, 494, 162), "Bitte auf den Waldwegen bleiben!", f_s, (152, 36, 22))
    _draw_center(dr, (102, 164, 494, 190), "Naturschutzgebiet Habichtswald", f_s, (28, 76, 40))
    _draw_center(dr, (102, 192, 494, 214), "AUSSICHTSTURM 1879 - WALD GENIESSEN", f_xs, (118, 78, 34))
    # footer strip
    dr.rectangle([12, 224, W - 13, H - 12], fill=(14, 78, 36))
    _draw_center(dr, (16, 224, W - 16, H - 14), "HABICHTSWALDSTEIG  -  BITTE LEISE & ACHTSAM", f_s, (255, 236, 174))
    key = _save_shop_tex(sc, key, im, quality=78)
    sc._wildlife_key = key
    return key


TRAIL_PANELS = [
    ("ELFBUCHEN", (70, 45, 22), (246, 238, 214), 1),
    ("AUSSICHTSTURM", (240, 236, 222), (34, 28, 20), 1),
    ("SILBERBORN", (240, 236, 222), (34, 28, 20), 1),
    ("MIELECKI-HUETTE", (70, 45, 22), (246, 238, 214), -1),
    ("HABICHTSWALD", (24, 74, 40), (246, 242, 226), -1),
    ("HERKULES 7 km", (240, 236, 222), (34, 28, 20), 1),
]


def _ensure_trail_textures(sc: MapScene) -> list[str]:
    """Generate 6 crisp 512x96 German hiking signpost fingerboard textures (SOF0 JPEG)."""
    keys = []
    W, H = 512, 96
    for i, (txt, bg, fg, arrow_dir) in enumerate(TRAIL_PANELS):
        key = f"ShopSign_ks093_trail{i}"
        path = os.path.join(sc.mat_bank.cache_dir, f"ks093_{key}.jpg")
        os.makedirs(sc.mat_bank.cache_dir, exist_ok=True)
        if (not os.path.exists(path)) or (key not in sc.mat_bank._proc_files):
            im = _pil_image.new("RGB", (W, H), bg)
            dr = _pil_draw.Draw(im)
            dr.rectangle([3, 3, W - 4, H - 4], outline=fg, width=4)
            # painted arrow on right or left end
            ay = H // 2
            if arrow_dir > 0:
                ax = W - 46
                dr.polygon([(ax - 22, ay - 22), (ax + 22, ay), (ax - 22, ay + 22)], fill=fg)
                dr.rectangle([ax - 42, ay - 7, ax - 22, ay + 7], fill=fg)
            else:
                ax = 46
                dr.polygon([(ax + 22, ay - 22), (ax - 22, ay), (ax + 22, ay + 22)], fill=fg)
                dr.rectangle([ax + 22, ay - 7, ax + 42, ay + 7], fill=fg)
            # fit bold text into available area avoiding arrow
            avail = (W - 112) if arrow_dir > 0 else (W - 112)
            x0 = 54 if arrow_dir < 0 else 18
            x1 = W - 54 if arrow_dir > 0 else W - 18
            fsize = 40
            while fsize > 16:
                f = _load_font_safe(fsize, bold=True)
                bb = dr.textbbox((0, 0), txt, font=f)
                if (bb[2] - bb[0]) <= avail:
                    break
                fsize -= 2
            _draw_center(dr, (x0, 8, x1, H - 8), txt, f, fg)
            im.convert("RGB").save(path, format="JPEG", quality=88, optimize=True, progressive=False)
            sc.mat_bank._proc_files[key] = path
        else:
            sc.mat_bank._proc_files[key] = path
        keys.append(key)
    return keys


def _make_mielecki_sign_tex(sc: MapScene) -> str:
    key = "ShopSign_ks093_mielecki"
    W, H = 512, 128
    rng = _np_preloaded.random.default_rng(9311)
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    arr[:, :, 0] = 62.0
    arr[:, :, 1] = 42.0
    arr[:, :, 2] = 22.0
    arr += rng.normal(0.0, 4.0, (H, 1, 1))
    arr += (_np_preloaded.sin(_np_preloaded.linspace(0, 9.0, H))[:, None, None]) * 3.0
    im = _pil_image.fromarray(_np_preloaded.clip(arr, 0, 255).astype(_np_preloaded.uint8), mode="RGB")
    dr = _pil_draw.Draw(im)
    dr.rectangle([4, 4, W - 5, H - 5], outline=(214, 196, 158), width=4)
    f1 = _load_font_safe(34, bold=True)
    f2 = _load_font_safe(24, bold=True)
    _draw_center(dr, (10, 12, W - 10, 76), "ALEXANDER v. MIELECKI-HUETTE", f1, (238, 224, 186))
    _draw_center(dr, (10, 74, W - 10, 116), "WALDHUETTE 1904", f2, (214, 196, 158))
    return _save_shop_tex(sc, key, im, quality=86)


def _make_hotel_sign_tex(sc: MapScene) -> str:
    key = "ShopSign_ks093_hotel"
    W, H = 512, 128
    im = _pil_image.new("RGB", (W, H), (28, 52, 34))
    dr = _pil_draw.Draw(im)
    dr.rectangle([4, 4, W - 5, H - 5], outline=(228, 208, 150), width=4)
    f1 = _load_font_safe(38, bold=True)
    f2 = _load_font_safe(20, bold=True)
    _draw_center(dr, (10, 14, W - 10, 78), "WALD HOTEL ELFBUCHEN", f1, (246, 232, 190))
    _draw_center(dr, (10, 76, W - 10, 114), "RESTAURANT  -  CAFE  -  TERRASSE", f2, (226, 210, 164))
    return _save_shop_tex(sc, key, im, quality=86)


def _make_trailmap_tex(sc: MapScene) -> str:
    """Cycle 4: weathered outdoor trail-map board (Habichtswald / Elfbuchen hiking network), baseline SOF0."""
    key = "ShopSign_ks093_trailmap"
    trace = getattr(sc, "_trailmap_key", None)
    if trace and trace in sc.mat_bank._proc_files:
        return trace
    W, H = 512, 384
    rng = _np_preloaded.random.default_rng(9341)
    # Parchment/cream painted map panel with subtle wood-grain weathering
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    arr[:, :, 0] = 222.0
    arr[:, :, 1] = 211.0
    arr[:, :, 2] = 182.0
    grain = _np_preloaded.sin(_np_preloaded.linspace(0.0, 42.0, W))[None, :, None] * 5.0
    arr += grain + rng.normal(0.0, 3.5, (H, 1, 1))
    arr = _np_preloaded.clip(arr, 0, 255).astype(_np_preloaded.uint8)
    im = _pil_image.fromarray(arr, mode="RGB")
    dr = _pil_draw.Draw(im)
    # dark green header band
    dr.rectangle([0, 0, W, 62], fill=(24, 68, 40))
    dr.rectangle([0, 62, W, 68], fill=(190, 160, 82))
    f_hdr = _load_font_safe(32, bold=True)
    f_sub = _load_font_safe(16, bold=True)
    f_lbl = _load_font_safe(14, bold=True)
    f_sm = _load_font_safe(12, bold=False)
    _draw_center(dr, (8, 6, W - 8, 46), "HABICHTSWALD  -  ELFBUCHEN", f_hdr, (246, 240, 214))
    _draw_center(dr, (8, 42, W - 8, 62), "WANDERWEGE  UND  AUSSICHTSPUNKTE", f_sub, (222, 208, 158))
    # map forest background patches (soft green polygons)
    for _ in range(18):
        cx0 = int(rng.integers(30, W - 60))
        cy0 = int(rng.integers(86, H - 48))
        rx0 = int(rng.integers(28, 68))
        ry0 = int(rng.integers(18, 42))
        dr.ellipse([cx0 - rx0, cy0 - ry0, cx0 + rx0, cy0 + ry0], fill=(196, 207, 170))
    # contour lines
    for ci in range(9):
        y0 = 86 + ci * 30
        pts = []
        for xx in range(16, W - 16, 24):
            yy = y0 + int(13.0 * _np_preloaded.sin(xx * 0.028 + ci * 1.3))
            pts.append((xx, max(82, min(H - 30, yy))))
        dr.line(pts, fill=(176, 158, 128), width=1)
    # main hiking trails (red dashed) & secondary trails (brown dashed)
    for pts, col, wd in (
        ([(28, 338), (120, 300), (206, 272), (286, 226), (356, 196), (438, 174), (486, 142)], (176, 44, 30), 4),
        ([(206, 272), (176, 214), (146, 172), (92, 132), (46, 118)], (176, 44, 30), 3),
        ([(286, 226), (300, 286), (352, 324), (430, 342), (488, 330)], (112, 76, 38), 3),
        ([(356, 196), (346, 148), (388, 112)], (112, 76, 38), 3),
        ([(120, 300), (88, 338), (34, 356)], (112, 76, 38), 2),
    ):
        for si in range(len(pts) - 1):
            ax, ay = pts[si]; bx, by = pts[si + 1]
            dr.line([(ax, ay), (bx, by)], fill=col, width=wd)
        for (pxm, pym) in pts:
            dr.ellipse([pxm - 4, pym - 4, pxm + 4, pym + 4], fill=(250, 246, 232), outline=col, width=2)
    # key landmark markers
    # Elfbuchen tower icon (red-bordered square) + label
    dr.rectangle([278, 214, 296, 238], fill=(246, 236, 200), outline=(140, 34, 22), width=3)
    dr.polygon([(278, 214), (287, 198), (296, 214)], fill=(120, 42, 26))
    _draw_center(dr, (232, 184, 344, 204), "ELFBUCHEN 535 m", f_lbl, (54, 34, 18))
    _draw_center(dr, (228, 240, 342, 258), "AUSSICHTSTURM", f_sm, (70, 48, 26))
    # Waldhotel icon
    dr.rectangle([340, 182, 362, 200], fill=(246, 242, 224), outline=(38, 66, 44), width=2)
    _draw_center(dr, (348, 158, 434, 176), "WALDHOTEL", f_sm, (38, 58, 36))
    # Silberborn cabins icon (bottom)
    dr.rectangle([298, 296, 318, 314], fill=(246, 242, 224), outline=(112, 76, 38), width=2)
    _draw_center(dr, (310, 318, 408, 336), "SILBERBORN", f_sm, (70, 46, 22))
    # Mielecki-Huette icon
    dr.rectangle([138, 162, 156, 178], fill=(246, 242, 224), outline=(112, 76, 38), width=2)
    _draw_center(dr, (58, 140, 176, 158), "MIELECKI-HUETTE", f_sm, (70, 46, 22))
    # Herkules arrow
    dr.line([(462, 168), (492, 120)], fill=(140, 34, 22), width=3)
    dr.polygon([(492, 112), (480, 124), (490, 130)], fill=(140, 34, 22))
    _draw_center(dr, (394, 92, 502, 110), "HERKULES 7 km", f_sm, (140, 34, 22))
    # compass rose (bottom-left)
    ccx, ccy = 62, 306
    dr.ellipse([ccx - 26, ccy - 26, ccx + 26, ccy + 26], fill=(242, 234, 210), outline=(70, 52, 30), width=2)
    dr.polygon([(ccx, ccy - 24), (ccx - 7, ccy), (ccx + 7, ccy)], fill=(140, 34, 22))
    dr.polygon([(ccx, ccy + 24), (ccx - 7, ccy), (ccx + 7, ccy)], fill=(70, 52, 30))
    dr.line([(ccx - 20, ccy), (ccx + 20, ccy)], fill=(70, 52, 30), width=2)
    _draw_center(dr, (ccx - 10, ccy - 42, ccx + 10, ccy - 26), "N", f_lbl, (44, 30, 16))
    # legend border
    dr.rectangle([6, 6, W - 7, H - 7], outline=(84, 58, 28), width=4)
    dr.rectangle([13, 13, W - 14, H - 14], outline=(198, 176, 124), width=2)
    key = _save_shop_tex(sc, key, im, quality=83)
    sc._trailmap_key = key
    return key


def _make_menu_tex(sc: MapScene) -> str:
    """Cycle 4: weathered outdoor chalkboard menu for Waldhotel Elfbuchen terrace, baseline SOF0."""
    key = "ShopSign_ks093_menu"
    trace = getattr(sc, "_menu_key", None)
    if trace and trace in sc.mat_bank._proc_files:
        return trace
    W, H = 384, 256
    rng = _np_preloaded.random.default_rng(9352)
    arr = _np_preloaded.zeros((H, W, 3), dtype=_np_preloaded.float32)
    arr[:, :, 0] = 24.0
    arr[:, :, 1] = 38.0
    arr[:, :, 2] = 30.0
    arr += rng.normal(0.0, 4.5, (H, W, 1))
    # chalk smudges
    yy, xx = _np_preloaded.mgrid[0:H, 0:W]
    smudge = _np_preloaded.exp(-((xx - 180) ** 2 + (yy - 150) ** 2) / 18000.0) * 14.0
    arr += smudge[:, :, None]
    arr = _np_preloaded.clip(arr, 0, 255).astype(_np_preloaded.uint8)
    im = _pil_image.fromarray(arr, mode="RGB")
    dr = _pil_draw.Draw(im)
    dr.rectangle([4, 4, W - 5, H - 5], outline=(142, 104, 58), width=3)
    chalk = (238, 234, 216)
    gold = (234, 206, 136)
    f1 = _load_font_safe(24, bold=True)
    f2 = _load_font_safe(15, bold=True)
    f3 = _load_font_safe(14, bold=False)
    _draw_center(dr, (12, 10, W - 12, 44), "WALD HOTEL ELFBUCHEN", f1, gold)
    dr.line([(36, 48), (W - 36, 48)], fill=(214, 182, 112), width=2)
    _draw_center(dr, (12, 54, W - 12, 78), "KAFFEE  &  KUCHEN", f2, chalk)
    items = [
        ("ELFBUCHENTORTE", "4,50"),
        ("APFELSTRUDEL", "4,20"),
        ("FILTERKAFFEE", "3,20"),
        ("TAGESSUPPE", "6,80"),
    ]
    for i, (nm, pr) in enumerate(items):
        y0 = 86 + i * 36
        dr.text((28, y0 + 6), nm, font=f3, fill=chalk)
        bb = dr.textbbox((0, 0), pr, font=f3)
        dr.text((W - 28 - (bb[2] - bb[0]), y0 + 6), pr, font=f3, fill=gold)
        dr.line([(28, y0 + 31), (W - 28, y0 + 31)], fill=(86, 108, 92), width=1)
    _draw_center(dr, (12, 228, W - 12, 250), "TERRASSE  GEOEFFNET  11 - 20 UHR", f2, chalk)
    key = _save_shop_tex(sc, key, im, quality=83)
    sc._menu_key = key
    return key


# ------------------------------------------------------------------------------
# Low-level geometry helpers
# ------------------------------------------------------------------------------

def _footprint_gmin(sc: MapScene, cx: float, cz: float, r: float) -> float:
    ys = [sc.ground_y(cx, cz)]
    for dx in (-r, 0.0, r):
        for dz in (-r, 0.0, r):
            ys.append(sc.ground_y(cx + dx, cz + dz))
    return min(ys)


def _footprint_range(sc: MapScene, cx: float, cz: float, hx: float, hz: float,
                     yaw: float = 0.0, n: int = 3) -> tuple[float, float]:
    c, s = math.cos(yaw), math.sin(yaw)
    vals = []
    for i in range(n):
        fu = (-1.0 + 2.0 * i / (n - 1)) if n > 1 else 0.0
        for j in range(n):
            fv = (-1.0 + 2.0 * j / (n - 1)) if n > 1 else 0.0
            du, dv = fu * hx, fv * hz
            vals.append(sc.ground_y(cx + du * c - dv * s, cz + du * s + dv * c))
    return min(vals), max(vals)


def _rot(cx: float, cz: float, yaw: float, u: float, v: float) -> tuple[float, float]:
    c, s = math.cos(yaw), math.sin(yaw)
    return cx + u * c - v * s, cz + u * s + v * c


def _obox(sc: MapScene, cx: float, cz: float, y0: float, y1: float, hx: float, hz: float,
          mat: str, yaw: float = 0.0, uv: float = 1.5, top: bool = True, bottom: bool = False):
    """Oriented box (world center cx/cz, yaw about vertical, half extents hx/hz, y0..y1).
    Emits 8 shared vertices per box (identical winding/UVs to per-face quads, ~60% fewer verts)."""
    c, s = math.cos(yaw), math.sin(yaw)
    cs = [(hx, hz), (-hx, hz), (-hx, -hz), (hx, -hz)]

    def wp(u, v, y):
        return sc.to_local(cx + u * c - v * s, y, cz + u * s + v * c)

    botw = [wp(u, v, y0) for u, v in cs]
    topw = [wp(u, v, y1) for u, v in cs]
    bot = [sc.mesh.add_vert(*p) for p in botw]
    tp = [sc.mesh.add_vert(*p) for p in topw]
    u0 = float(uv)
    h_y = abs(y1 - y0) * u0
    for i in range(4):
        j = (i + 1) % 4
        e_u = math.sqrt(sum((b - a) ** 2 for a, b in zip(botw[i], botw[j]))) * u0
        uvs = [(0.0, 0.0), (e_u, 0.0), (e_u, h_y), (0.0, h_y)]
        sc.mesh.add_face((bot[i], bot[j], tp[j], tp[i]), mat, uvs=uvs, smooth=False)
    if top:
        du, dv = 2.0 * hx * u0, 2.0 * hz * u0
        sc.mesh.add_face((tp[0], tp[1], tp[2], tp[3]), mat,
                         uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)
    if bottom:
        du, dv = 2.0 * hx * u0, 2.0 * hz * u0
        sc.mesh.add_face((bot[3], bot[2], bot[1], bot[0]), mat,
                         uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def _ground_box(sc: MapScene, cx: float, cz: float, half_x: float, half_z: float,
                y0: float, y1: float, mat: str, uv: float = 2.0, yaw: float = 0.0):
    """World oriented box with top + side faces (bottom omitted: buried foundation skirt)."""
    _obox(sc, cx, cz, y0, y1, half_x, half_z, mat, yaw=yaw, uv=uv, top=True, bottom=False)


def _wbox(sc: MapScene, x0: float, x1: float, z0: float, z1: float, y0: float, y1: float,
          mat: str, uv: float = 1.2, skip_bottom: bool = False):
    """Axis-aligned world box via 8 shared local vertices (same winding/UVs as add_box_world)."""
    lx0 = min(x0, x1) - sc.anchor_x
    lx1 = max(x0, x1) - sc.anchor_x
    ly0 = -(max(z0, z1) - sc.anchor_z)
    ly1 = -(min(z0, z1) - sc.anchor_z)
    lz0 = min(y0, y1) - sc.anchor_y
    lz1 = max(y0, y1) - sc.anchor_y
    u0 = float(uv)
    v000 = (lx0, ly0, lz0); v100 = (lx1, ly0, lz0); v110 = (lx1, ly1, lz0); v010 = (lx0, ly1, lz0)
    v001 = (lx0, ly0, lz1); v101 = (lx1, ly0, lz1); v111 = (lx1, ly1, lz1); v011 = (lx0, ly1, lz1)
    vid = {k: sc.mesh.add_vert(*v) for k, v in (
        ("000", v000), ("100", v100), ("110", v110), ("010", v010),
        ("001", v001), ("101", v101), ("111", v111), ("011", v011),
    )}
    dx, dy, dz = (lx1 - lx0) * u0, (ly1 - ly0) * u0, (lz1 - lz0) * u0

    def quad(a, b, c, d, uw, vh):
        sc.mesh.add_face((vid[a], vid[b], vid[c], vid[d]), mat,
                         uvs=[(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)], smooth=False)

    quad("001", "101", "111", "011", dx, dy)          # +Z top
    if not skip_bottom:
        quad("000", "010", "110", "100", dx, dy)      # -Z bottom
    quad("000", "100", "101", "001", dx, dz)          # -Y
    quad("110", "010", "011", "111", dx, dz)          # +Y
    quad("010", "000", "001", "011", dy, dz)          # -X
    quad("100", "110", "111", "101", dy, dz)          # +X


def _beam(sc: MapScene, a, b, hw: float, hh: float, mat: str, uv: float = 1.2, cap: bool = False):
    """Rectangular 3D beam between world points a=(x,y,z) and b=(x,y,z). 8 shared local verts."""
    la = sc.to_local(a[0], a[1], a[2])
    lb = sc.to_local(b[0], b[1], b[2])
    dx, dy, dz = lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-6
    d = (dx / L, dy / L, dz / L)
    ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.92 else (1.0, 0.0, 0.0)
    ux = d[1] * ref[2] - d[2] * ref[1]
    uy = d[2] * ref[0] - d[0] * ref[2]
    uz = d[0] * ref[1] - d[1] * ref[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1e-6
    u = (ux / ul, uy / ul, uz / ul)
    v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])

    def pt(base, su, sv):
        return (base[0] + u[0] * su * hw + v[0] * sv * hh,
                base[1] + u[1] * su * hw + v[1] * sv * hh,
                base[2] + u[2] * su * hw + v[2] * sv * hh)

    offs = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    c0 = [sc.mesh.add_vert(*pt(la, su, sv)) for su, sv in offs]
    c1 = [sc.mesh.add_vert(*pt(lb, su, sv)) for su, sv in offs]
    side_u = 2.0 * hw * uv
    side_v = 2.0 * hh * uv
    len_u = L * uv
    # faces: (1,1)->(-1,1) width 2hw; (-1,1)->(-1,-1) width 2hh; (-1,-1)->(1,-1); (1,-1)->(1,1)
    uvs_pair = (
        [(0.0, 0.0), (side_u, 0.0), (side_u, len_u), (0.0, len_u)],
        [(0.0, 0.0), (side_v, 0.0), (side_v, len_u), (0.0, len_u)],
        [(0.0, 0.0), (side_u, 0.0), (side_u, len_u), (0.0, len_u)],
        [(0.0, 0.0), (side_v, 0.0), (side_v, len_u), (0.0, len_u)],
    )
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_face((c0[i], c0[j], c1[j], c1[i]), mat, uvs=uvs_pair[i], smooth=False)
    if cap:
        sc.mesh.add_face((c0[0], c0[1], c0[2], c0[3]), mat,
                         uvs=[(0, 0), (side_u, 0), (side_u, side_v), (0, side_v)], smooth=False)
        sc.mesh.add_face((c1[3], c1[2], c1[1], c1[0]), mat,
                         uvs=[(0, 0), (side_u, 0), (side_u, side_v), (0, side_v)], smooth=False)


def _add_cyl(sc: MapScene, wx: float, wz: float, wy0: float, wy1: float, r: float,
             mat: str, segs: int = 8, cap_top: bool = True, cap_bottom: bool = False, uv: float = 1.2):
    l = sc.to_local(wx, wy0, wz)
    z0 = l[2]
    z1 = wy1 - sc.anchor_y
    sc.mesh.add_cylinder_world(l[0], l[1], z0, z1, r, mat, segs=segs, cap_top=cap_top,
                               cap_bottom=cap_bottom, uv_scale=uv)


def _add_frustum(sc: MapScene, wx: float, wz: float, y0: float, y1: float, r0: float, r1: float,
                 mat: str, segs: int = 16, cap_top: bool = False, cap_bot: bool = False,
                 uv: float = 1.8, phase: float = 0.0):
    """Tapered cylinder segment with shared ring vertices (same winding/UV convention)."""
    def ring_pt(r, y, k):
        return sc.to_local(wx + r * math.cos(2 * math.pi * k / segs + phase), y,
                           wz + r * math.sin(2 * math.pi * k / segs + phase))
    bw = [ring_pt(r0, y0, k) for k in range(segs)]
    tw = [ring_pt(r1, y1, k) for k in range(segs)]
    b = [sc.mesh.add_vert(*p) for p in bw]
    t = [sc.mesh.add_vert(*p) for p in tw]
    u0 = float(uv)
    seg_u = 2.0 * math.pi * max(r0, r1) / segs * u0
    h_v = abs(y1 - y0) * u0
    for k in range(segs):
        j = (k + 1) % segs
        uvs = [(0.0, 0.0), (seg_u, 0.0), (seg_u, h_v), (0.0, h_v)]
        sc.mesh.add_face((b[k], b[j], t[j], t[k]), mat, uvs=uvs, smooth=False)
    if cap_top and r1 > 0.02:
        c = sc.mesh.add_vert(*sc.to_local(wx, y1, wz))
        for k in range(segs):
            j = (k + 1) % segs
            sc.mesh.add_face((c, t[k], t[j]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    if cap_bot and r0 > 0.02:
        c = sc.mesh.add_vert(*sc.to_local(wx, y0, wz))
        for k in range(segs):
            j = (k + 1) % segs
            sc.mesh.add_face((c, b[j], b[k]), mat, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)


def _add_roof_cone(sc: MapScene, wx: float, wz: float, rings: list, mat: str, segs: int = 16,
                   close_bottom: bool = True, phase: float = 0.0):
    """rings: [(r, y), ...] from bottom eave to apex. Shared ring vertices."""
    ring_idx = []
    ring_r = []
    for (r, y) in rings:
        pts = [sc.to_local(wx + r * math.cos(2 * math.pi * k / segs + phase), y,
                           wz + r * math.sin(2 * math.pi * k / segs + phase)) for k in range(segs)]
        ring_idx.append([sc.mesh.add_vert(*p) for p in pts])
        ring_r.append(r)
    for ri in range(len(rings) - 1):
        prev, cur = ring_idx[ri], ring_idx[ri + 1]
        u0 = 2.0
        seg_u = 2.0 * math.pi * max(ring_r[ri], ring_r[ri + 1]) / segs * u0
        h_v = abs(rings[ri + 1][1] - rings[ri][1]) * u0
        for k in range(segs):
            j = (k + 1) % segs
            uvs = [(0.0, 0.0), (seg_u, 0.0), (seg_u, h_v), (0.0, h_v)]
            sc.mesh.add_face((prev[k], prev[j], cur[j], cur[k]), mat, uvs=uvs, smooth=False)
    if close_bottom and ring_idx:
        c = sc.mesh.add_vert(*sc.to_local(wx, rings[0][1], wz))
        for k in range(segs):
            j = (k + 1) % segs
            sc.mesh.add_face((c, ring_idx[0][j], ring_idx[0][k]), mat,
                             uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)
    if rings and rings[-1][0] > 0.03 and ring_idx:
        c = sc.mesh.add_vert(*sc.to_local(wx, rings[-1][1], wz))
        for k in range(segs):
            j = (k + 1) % segs
            sc.mesh.add_face((c, ring_idx[-1][k], ring_idx[-1][j]), mat,
                             uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)


def _is_safe(sc: MapScene, fx: float, fz: float, blds: list, min_bld: float = 11.0,
             pad_asph: float = 0.0, extra_boxes: list | None = None) -> bool:
    if sc.is_asphalt(fx, fz):
        return False
    for dx, dz in ((-pad_asph, 0), (pad_asph, 0), (0, -pad_asph), (0, pad_asph)):
        if sc.is_asphalt(fx + dx, fz + dz):
            return False
    for b in blds:
        if abs(float(b["cx"]) - fx) < min_bld and abs(float(b["cz"]) - fz) < min_bld:
            return False
    if extra_boxes:
        for bx in extra_boxes:
            if bx["minX"] <= fx <= bx["maxX"] and bx["minZ"] <= fz <= bx["maxZ"]:
                return False
    return True


# ------------------------------------------------------------------------------
# Forest props (lamps, signs, parking signs, cafe furniture)
# ------------------------------------------------------------------------------

def _add_tex_quad(sc: MapScene, p_bl, p_br, p_tr, p_tl, mat: str,
                  expected_n_world: tuple[float, float, float], uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Add a world-space quad with explicit 0..1 UVs oriented readable from expected normal side."""
    bl = sc.to_local(*p_bl)
    br = sc.to_local(*p_br)
    tr = sc.to_local(*p_tr)
    tl = sc.to_local(*p_tl)
    en = (expected_n_world[0], -expected_n_world[2], expected_n_world[1])
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if nx * en[0] + ny * en[1] + nz * en[2] >= 0.0:
        pts = (bl, br, tr, tl)
    else:
        pts = (bl, tl, tr, br)
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _ensure_trail_keys(sc: MapScene) -> list[str]:
    keys = getattr(sc, "_trail_keys", None)
    if not keys:
        keys = _ensure_trail_textures(sc)
        sc._trail_keys = keys
    return keys


def _add_trail_panel(sc: MapScene, cx: float, cz: float, yc: float, yaw_dir: float,
                     mat_key: str, width: float = 0.96, height: float = 0.17,
                     offset_u: float = 0.26):
    """Double-sided slatted fingerboard sign panel attached at one end to a signpost."""
    ux, uz = math.cos(yaw_dir), math.sin(yaw_dir)
    nx, nz = -uz, ux   # face normal
    px = cx + ux * offset_u
    pz = cz + uz * offset_u
    hw, hh = width * 0.5, height * 0.5
    for sgn in (1.0, -1.0):
        # viewer facing this side has right = (nz*sgn, 0, -nx*sgn)
        rx, rz = nz * sgn, -nx * sgn
        ox, oz = nx * sgn * 0.016, nz * sgn * 0.016
        p_bl = (px - rx * hw + ox, yc - hh, pz - rz * hw + oz)
        p_br = (px + rx * hw + ox, yc - hh, pz + rz * hw + oz)
        p_tr = (px + rx * hw + ox, yc + hh, pz + rz * hw + oz)
        p_tl = (px - rx * hw + ox, yc + hh, pz - rz * hw + oz)
        _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, mat_key, (nx * sgn, 0.0, nz * sgn))


def _add_trail_post(sc: MapScene, fx: float, fz: float, yaw: float, panels: tuple = (0, 1),
                    height: float = 2.42):
    """Habichtswald trailhead signpost: timber post, stone collar, pitched slate cap &
    PIL-textured German hiking fingerboard panels pointing along trail directions."""
    keys = _ensure_trail_keys(sc)
    gmin = _footprint_gmin(sc, fx, fz, 0.55)
    base_y = gmin - 0.65
    top_y = gmin + height
    _obox(sc, fx, fz, base_y, gmin + 0.28, 0.14, 0.14, "StoneBasaltDE", yaw=yaw, uv=1.6, top=True)
    _obox(sc, fx, fz, gmin + 0.24, top_y, 0.062, 0.062, "TimberDarkDE", yaw=yaw, uv=1.5, top=True)
    # small pitched slate cap
    _obox(sc, fx, fz, top_y, top_y + 0.055, 0.17, 0.17, "TimberDarkDE", yaw=yaw, uv=1.2, top=True)
    _add_frustum(sc, fx, fz, top_y + 0.055, top_y + 0.24, 0.18, 0.02, "RoofDarkSlateDE",
                 segs=4, cap_top=False, uv=1.4, phase=math.pi / 4 + yaw)
    for i, pidx in enumerate(panels):
        k_m = keys[int(pidx) % len(keys)]
        yc = top_y - 0.28 - i * 0.225
        dir_yaw = yaw + (0.0 if i % 2 == 0 else 1.25) + (0.12 * (i % 3))
        _add_trail_panel(sc, fx, fz, yc, dir_yaw, k_m, width=0.96, height=0.17, offset_u=0.28)


def _add_waymark_post(sc: MapScene, fx: float, fz: float, yaw: float = 0.0,
                      base_y: float | None = None, height: float = 1.58,
                      skirt: float = 0.45, style: str = "habichtswald"):
    """Cycle 11: compact Habichtswald trailside waymark post — weathered square timber post with
    stone collar, beveled cap, bright trail marker plate (white-red-white + green nature badge or
    yellow diamond) and a slim two-sided directional arrow slat. Attaches directly to base_y when
    given (e.g., terrace parapet) or buries a skirt into terrain."""
    if base_y is None:
        gmin = _footprint_gmin(sc, fx, fz, 0.45)
        y0 = gmin - skirt
        yg = gmin
    else:
        y0 = base_y - 0.04
        yg = base_y
    top_y = yg + height
    _obox(sc, fx, fz, y0, top_y, 0.055, 0.055, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)
    if base_y is None:
        _obox(sc, fx, fz, yg - 0.05, yg + 0.22, 0.12, 0.12, "StoneBasaltDE", yaw=yaw, uv=1.4, top=True)
    _obox(sc, fx, fz, top_y, top_y + 0.055, 0.095, 0.095, "TimberWarmDE", yaw=yaw, uv=1.2, top=True)
    c, s = math.cos(yaw), math.sin(yaw)
    ym = top_y - 0.24
    if style == "yellow_diamond":
        _obox(sc, fx, fz, ym - 0.105, ym + 0.105, 0.110, 0.020, "WaymarkYellowDE",
              yaw=yaw, uv=1.0, top=True, bottom=False)
    else:
        _obox(sc, fx, fz, ym - 0.095, ym + 0.095, 0.115, 0.020, "WaymarkWhiteDE",
              yaw=yaw, uv=1.0, top=True, bottom=False)
        _obox(sc, fx, fz, ym - 0.032, ym + 0.032, 0.122, 0.022, "BloomRedDE",
              yaw=yaw, uv=1.0, top=True, bottom=False)
        _obox(sc, fx, fz, ym + 0.118, ym + 0.210, 0.085, 0.018, "WaymarkGreenDE",
              yaw=yaw, uv=1.0, top=True, bottom=False)
    # slim double-sided directional arrow slat pointing along +u (two 4-vert quads)
    ax0, az0 = fx + c * 0.055, fz + s * 0.055
    ax1, az1 = fx + c * 0.30, fz + s * 0.30
    ay0, ay1 = ym + 0.145, ym + 0.225
    nx, nz = -s * 0.014, c * 0.014
    p0 = sc.to_local(ax0 + nx, ay0, az0 + nz); p1 = sc.to_local(ax1 + nx, ay0, az1 + nz)
    p2 = sc.to_local(ax1 + nx, ay1, az1 + nz); p3 = sc.to_local(ax0 + nx, ay1, az0 + nz)
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "TimberWarmDE", uv_scale=1.0)
    q0 = sc.to_local(ax0 - nx, ay0, az0 - nz); q1 = sc.to_local(ax1 - nx, ay0, az1 - nz)
    q2 = sc.to_local(ax1 - nx, ay1, az1 - nz); q3 = sc.to_local(ax0 - nx, ay1, az0 - nz)
    sc.mesh.add_quad_auto_uv(q1, q0, q3, q2, "TimberWarmDE", uv_scale=1.0)


def _add_wildlife_plaque(sc: MapScene, cx: float, cz: float, yaw: float):
    """Cycle 11: slanted carved timber/stone lectern with PIL SOF0 wildlife & forest info plaque."""
    key = _make_wildlife_plaque_tex(sc)
    gmin = _footprint_gmin(sc, cx, cz, 0.70)
    c, s = math.cos(yaw), math.sin(yaw)

    def pt(u, v, y):
        return (cx + u * c - v * s, y, cz + u * s + v * c)

    _ground_box(sc, cx, cz, 0.54, 0.24, gmin - 0.55, gmin + 0.13, "StoneBasaltDE", uv=1.8, yaw=yaw)
    for su in (-0.36, 0.36):
        q = pt(su, 0.0, 0.0)
        _obox(sc, q[0], q[2], gmin - 0.45, gmin + 1.04, 0.055, 0.055, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)
    y_lo, y_hi = gmin + 0.84, gmin + 1.17
    v_lo, v_hi = +0.17, -0.17
    p_bl = pt(-0.46, v_lo, y_lo); p_br = pt(+0.46, v_lo, y_lo)
    p_tr = pt(+0.46, v_hi, y_hi); p_tl = pt(-0.46, v_hi, y_hi)
    # carved timber edge rails cradling the tilted board
    for (pa, pb) in ((p_bl, p_br), (p_tl, p_tr)):
        _beam(sc, (pa[0], pa[1] + 0.015, pa[2]), (pb[0], pb[1] + 0.015, pb[2]),
              0.036, 0.042, "TimberDarkDE", uv=1.3, cap=True)
    # solid backing board just behind texture face (double-sided low-poly slab)
    p_bl2 = pt(-0.44, v_lo, y_lo - 0.022); p_br2 = pt(+0.44, v_lo, y_lo - 0.022)
    p_tr2 = pt(+0.44, v_hi, y_hi - 0.022); p_tl2 = pt(-0.44, v_hi, y_hi - 0.022)
    for (a, b, c2, d2) in ((p_bl2, p_br2, p_tr2, p_tl2), (p_br2, p_bl2, p_tl2, p_tr2)):
        sc.mesh.add_quad_auto_uv(sc.to_local(*a), sc.to_local(*b), sc.to_local(*c2), sc.to_local(*d2),
                                 "TimberDarkDE", uv_scale=1.2)
    # outward normal facing up & toward +v viewer
    e1 = (p_br[0] - p_bl[0], p_br[1] - p_bl[1], p_br[2] - p_bl[2])
    e2 = (p_tl[0] - p_bl[0], p_tl[1] - p_bl[1], p_tl[2] - p_bl[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, key, (nx / nl, ny / nl, nz / nl))
    # subtle carved timber cap rail above top edge
    _beam(sc, (p_tl[0] - 0.02 * c, y_hi + 0.055, p_tl[2] - 0.02 * s),
          (p_tr[0] + 0.02 * c, y_hi + 0.055, p_tr[2] + 0.02 * s),
          0.045, 0.028, "TimberWarmDE", uv=1.3, cap=True)


def _add_road_bollard(sc: MapScene, fx: float, fz: float, yaw: float = 0.0):
    """Compact German forest-road delineator post (white post, red reflector band, dark cap)."""
    gmin = _footprint_gmin(sc, fx, fz, 0.35)
    _obox(sc, fx, fz, gmin - 0.55, gmin + 0.86, 0.055, 0.055, "BollardWhiteDE", yaw=yaw, uv=1.2, top=True)
    _obox(sc, fx, fz, gmin + 0.62, gmin + 0.76, 0.060, 0.060, "BollardRedDE", yaw=yaw, uv=1.0, top=False)
    _obox(sc, fx, fz, gmin + 0.86, gmin + 0.92, 0.068, 0.068, "plinth_dark_de", yaw=yaw, uv=1.0, top=True)


def _add_planter_shrub(sc: MapScene, fx: float, fz: float, yaw: float = 0.0):
    """Lightweight precast hex concrete planter with dark soil & alpha-mask leaf cards."""
    gmin = _footprint_gmin(sc, fx, fz, 0.70)
    _add_frustum(sc, fx, fz, gmin - 0.55, gmin + 0.46, 0.50, 0.66, "StoneBasaltDE",
                 segs=6, cap_top=False, phase=math.pi / 6 + yaw, uv=1.8)
    _add_frustum(sc, fx, fz, gmin + 0.46, gmin + 0.60, 0.74, 0.72, "PlaqueStoneDE",
                 segs=6, cap_top=False, phase=math.pi / 6 + yaw, uv=1.4)
    _add_frustum(sc, fx, fz, gmin + 0.50, gmin + 0.62, 0.58, 0.58, "TimberDarkDE",
                 segs=6, cap_top=True, phase=math.pi / 6 + yaw, uv=1.2)
    # 4 cross-tilted botanical leaf cards (uses existing BotanicalLeafMaskDE atlas)
    c_loc = sc.to_local(fx, gmin + 0.92, fz)
    for k in range(4):
        a = k * 1.45 + yaw + 0.4
        ca, sa = math.cos(a), math.sin(a)
        ct, st = math.cos(0.55 * (k % 2)), math.sin(0.55 * (k % 2))
        u_vec = (ca * 0.85, sa * 0.85, 0.28 * ct)
        v_vec = (-sa * 0.75, ca * 0.75, 0.62 * st)
        sc.add_foliage_card((c_loc[0] + 0.08 * ca, c_loc[1] + 0.05 * (k % 2), c_loc[2] + 0.08 * sa),
                            u_vec, v_vec, 0.42, 0.38, mat_name="BotanicalLeafMaskDE")


def _add_forest_sign(sc: MapScene, fx: float, fz: float, yaw: float, code: str = "Z205"):
    gmin = _footprint_gmin(sc, fx, fz, 0.55)
    z0 = gmin - 0.55
    z1 = gmin + 2.35
    _add_grounded_box(sc, fx, fz, 0.045, 0.045, z0, z1, "GalvSteelDE", yaw=yaw, uv=1.2)
    plate_mat = "PlaqueStoneDE"
    py0, py1 = gmin + 1.58, gmin + 2.22
    c, s = math.cos(yaw), math.sin(yaw)

    def add_plate_half(v0, v1):
        cs2 = [(0.010, v0), (-0.010, v0), (-0.010, v1), (0.010, v1)]

        def wp(u, y, v):
            return sc.to_local(fx + u * c - v * s, y, fz + u * s + v * c)
        bot = [wp(u, py0, v) for u, v in cs2]
        top = [wp(u, py1, v) for u, v in cs2]
        for i in range(4):
            j = (i + 1) % 4
            sc.mesh.add_quad_auto_uv(bot[i], bot[j], top[j], top[i], plate_mat, uv_scale=1.2)
        sc.mesh.add_poly_world([top[0], top[1], top[2], top[3]], plate_mat, smooth=False)
        sc.mesh.add_poly_world(list(reversed(bot)), plate_mat, smooth=False)
    add_plate_half(-0.045, -0.38)
    add_plate_half(0.045, 0.38)
    if code == "Z205":
        try:
            _tkeys = _ensure_trail_keys(sc)
            _add_trail_panel(sc, fx, fz, gmin + 1.90, yaw + math.pi / 2.0, _tkeys[0],
                             width=0.80, height=0.20, offset_u=0.0)
        except Exception:
            pass


def _add_grounded_box(sc: MapScene, cx: float, cz: float, hx: float, hz: float,
                      y0: float, y1: float, mat: str, yaw: float = 0.0, uv: float = 1.5):
    _obox(sc, cx, cz, y0, y1, hx, hz, mat, yaw=yaw, uv=uv, top=True, bottom=False)


def _add_forest_lamp(sc: MapScene, fx: float, fz: float, height: float = 5.6):
    gmin = _footprint_gmin(sc, fx, fz, 0.8)
    p0 = sc.to_local(fx, gmin - 0.65, fz)
    p1 = sc.to_local(fx, gmin + height, fz)
    sc.mesh.add_box_world(
        (min(p0[0], p1[0]) - 0.075, min(p0[1], p1[1]) - 0.075, min(p0[2], p1[2]) - 0.075),
        (max(p0[0], p1[0]) + 0.075, max(p0[1], p1[1]) + 0.075, max(p0[2], p1[2]) + 0.075),
        "GalvSteelDE", uv_scale=1.2,
    )
    # tapered mast section for a more elegant profile
    q0 = sc.to_local(fx, gmin + height - 0.05, fz)
    q1 = sc.to_local(fx, gmin + height + 0.42, fz)
    sc.mesh.add_box_world(
        (min(q0[0], q1[0]) - 0.16, min(q0[1], q1[1]) - 0.16, min(q0[2], q1[2]) - 0.16),
        (max(q0[0], q1[0]) + 0.16, max(q0[1], q1[1]) + 0.16, max(q0[2], q1[2]) + 0.16),
        "plinth_dark_de", uv_scale=1.2,
    )


def _add_terrace_lantern(sc: MapScene, wx: float, wz: float, base_y: float, anchor_y: float,
                         h: float = 2.25):
    _add_cyl(sc, wx, wz, anchor_y, base_y + h, 0.045, "plinth_dark_de", segs=6, cap_top=False)
    _add_cyl(sc, wx, wz, base_y, base_y + 0.12, 0.14, "plinth_dark_de", segs=8, cap_top=True)
    _obox(sc, wx, wz, base_y + h, base_y + h + 0.34, 0.14, 0.14, "LanternWarmGlowDE", yaw=0.0, uv=1.0, top=False, bottom=True)
    _obox(sc, wx, wz, base_y + h + 0.34, base_y + h + 0.43, 0.19, 0.19, "plinth_dark_de", yaw=0.0, uv=1.0, top=True, bottom=True)
    _add_cyl(sc, wx, wz, base_y + h + 0.43, base_y + h + 0.54, 0.09, "plinth_dark_de", segs=6, cap_top=True)


def _add_parking_sign(sc: MapScene, fx: float, fz: float, yaw: float):
    gmin = _footprint_gmin(sc, fx, fz, 0.45)
    ax = min(sc.ground_y(fx, fz) - 0.35, gmin - 0.45)
    _add_cyl(sc, fx, fz, ax, gmin + 2.55, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    c, s = math.cos(yaw), math.sin(yaw)
    # blue sign board facing both perpendicular sides of local x
    bx, bz = fx, fz
    _obox(sc, bx, bz, gmin + 1.86, gmin + 2.50, 0.32, 0.025, "SignBlueDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    # white inner border + block letter impression on both faces
    for sgn in (-1.0, 1.0):
        dz_l = sgn * 0.032
        # white frame bars
        wx0, wz0 = bx - s * dz_l, bz + c * dz_l
        _obox(sc, wx0, wz0, gmin + 2.43, gmin + 2.47, 0.27, 0.008, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)
        _obox(sc, wx0, wz0, gmin + 1.89, gmin + 1.93, 0.27, 0.008, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)
        # "P" block glyph
        wx1, wz1 = bx - s * (dz_l + sgn * 0.006), bz + c * (dz_l + sgn * 0.006)
        _obox(sc, wx1, wz1, gmin + 1.98, gmin + 2.40, 0.045, 0.007, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)
        px, pz = _rot(bx, bz, yaw, 0.07, sgn * 0.038)
        _obox(sc, px, pz, gmin + 2.31, gmin + 2.40, 0.115, 0.007, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)
        _obox(sc, px, pz, gmin + 2.16, gmin + 2.25, 0.115, 0.007, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)
        px2, pz2 = _rot(bx, bz, yaw, 0.15, sgn * 0.038)
        _obox(sc, px2, pz2, gmin + 2.16, gmin + 2.40, 0.035, 0.007, "PlaqueStoneDE", yaw=yaw, uv=1.0, top=False, bottom=False)


def _add_hotel_sign(sc: MapScene, fx: float, fz: float, yaw: float):
    """Freestanding dark-green timber Waldhotel signboard with PIL-textured lettering on both faces."""
    sign_key = _make_hotel_sign_tex(sc)
    gmin = _footprint_gmin(sc, fx, fz, 0.9)
    ax = min(sc.ground_y(fx, fz) - 0.5, gmin - 0.6)
    c, s = math.cos(yaw), math.sin(yaw)
    for su in (-0.78, 0.78):
        px, pz = _rot(fx, fz, yaw, su, 0.0)
        _obox(sc, px, pz, ax, gmin + 2.36, 0.07, 0.07, "TimberDarkDE", yaw=yaw, uv=1.2, top=True, bottom=False)
    # timber board with slight overhanging cap
    _obox(sc, fx, fz, gmin + 1.52, gmin + 2.22, 1.06, 0.055, "TimberDarkDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    _obox(sc, fx, fz, gmin + 2.22, gmin + 2.29, 1.14, 0.09, "TimberDarkDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    hw, hh = 0.98, 0.34
    yc = gmin + 1.87
    for sgn in (1.0, -1.0):
        nx, nz = -s * sgn, c * sgn
        rx, rz = c, s     # along board (local x)
        ox, oz = fx + nx * 0.060, fz + nz * 0.060
        p_bl = (ox - rx * hw, yc - hh, oz - rz * hw)
        p_br = (ox + rx * hw, yc - hh, oz + rz * hw)
        p_tr = (ox + rx * hw, yc + hh, oz + rz * hw)
        p_tl = (ox - rx * hw, yc + hh, oz - rz * hw)
        # ensure reader sees the board left-to-right from this normal side
        if sgn > 0:
            _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, sign_key, (nx, 0.0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            _add_tex_quad(sc, p_br, p_bl, p_tl, p_tr, sign_key, (nx, 0.0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))


# ------------------------------------------------------------------------------
# Cafe furniture: parasols, rattan chairs, tables, slatted benches
# ------------------------------------------------------------------------------

def _add_parasol(sc: MapScene, wx: float, wz: float, base_y: float, anchor_y: float,
                 radius: float = 1.48, pole_h: float = 2.36, eave_h: float = 1.86,
                 yaw: float = 0.0, segs: int = 8):
    """Large dark-green market cafe parasol on timber pole with valance & ribs (lowered so tower rises above)."""
    _add_cyl(sc, wx, wz, anchor_y, base_y + pole_h + 0.16, 0.046, "TimberWarmDE", segs=8, cap_top=True)
    # weighted stone base + timber collar
    _obox(sc, wx, wz, base_y - 0.02, base_y + 0.14, 0.30, 0.30, "StoneBasaltDE", yaw=yaw, uv=1.4, top=True, bottom=False)
    _obox(sc, wx, wz, base_y + 0.14, base_y + 0.22, 0.16, 0.16, "TimberDarkDE", yaw=yaw, uv=1.2, top=True, bottom=False)
    segs = int(segs)
    eave_y = base_y + eave_h
    mid_y = base_y + eave_h + 0.42 * (pole_h - eave_h)
    peak_y = base_y + pole_h
    ring_e, ring_m, ring_t = [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs + yaw
        ring_e.append(sc.to_local(wx + radius * math.cos(a), eave_y, wz + radius * math.sin(a)))
        ring_m.append(sc.to_local(wx + radius * 0.60 * math.cos(a), mid_y, wz + radius * 0.60 * math.sin(a)))
        ring_t.append(sc.to_local(wx + radius * 0.12 * math.cos(a), peak_y, wz + radius * 0.12 * math.sin(a)))
    top_c = sc.to_local(wx, peak_y + 0.02, wz)
    for k in range(segs):
        j = (k + 1) % segs
        sc.mesh.add_quad_auto_uv(ring_e[k], ring_e[j], ring_m[j], ring_m[k], "ParasolGreenDE", uv_scale=1.8)
        sc.mesh.add_quad_auto_uv(ring_m[k], ring_m[j], ring_t[j], ring_t[k], "ParasolGreenDE", uv_scale=1.8)
        sc.mesh.add_poly_world([ring_t[k], ring_t[j], top_c], "ParasolGreenDE", smooth=False)
        # hanging valance flaps
        va = ring_e[k]
        vb = ring_e[j]
        vc = (vb[0], vb[1], vb[2] - 0.21)
        vd = (va[0], va[1], va[2] - 0.21)
        sc.mesh.add_quad_auto_uv(va, vb, vc, vd, "ParasolGreenDarkDE", uv_scale=1.6)
    # ribs from hub to eave edges (Cycle 5: 4 cardinal ribs saves ~24 KiB GLB while keeping underside framing)
    for k in range(0, segs, 2):
        a = 2.0 * math.pi * k / segs + yaw
        ex, ez = wx + (radius - 0.04) * math.cos(a), wz + (radius - 0.04) * math.sin(a)
        _beam(sc, (wx, base_y + pole_h - 0.08, wz), (ex, eave_y - 0.015, ez), 0.022, 0.020, "TimberDarkDE")
    _add_cyl(sc, wx, wz, peak_y + 0.10, peak_y + 0.28, 0.05, "MetalGalvDE", segs=6, cap_top=True)


def _add_rattan_chair(sc: MapScene, wx: float, wz: float, base_y: float, anchor_y: float,
                      yaw: float):
    """Woven rattan cafe lounge armchair (local +u = facing direction)."""
    def pb(u, v, y0, y1, hu, hv, mat, top=True, bottom=False):
        cx, cz = _rot(wx, wz, yaw, u, v)
        _obox(sc, cx, cz, y0, y1, hu, hv, mat, yaw=yaw, uv=1.3, top=top, bottom=bottom)
    # four legs extending down to buried anchor
    for su in (-0.30, 0.30):
        for sv in (-0.30, 0.30):
            pb(su, sv, anchor_y, base_y + 0.40, 0.035, 0.035, "RattanWarmDE", top=False)
    # seat frame + cushion
    pb(0.0, 0.0, base_y + 0.36, base_y + 0.45, 0.36, 0.34, "RattanWarmDE", top=True, bottom=False)
    pb(0.02, 0.0, base_y + 0.45, base_y + 0.54, 0.31, 0.30, "RattanCushionDE", top=True)
    # back woven frame + cushion
    pb(-0.34, 0.0, base_y + 0.42, base_y + 1.02, 0.05, 0.35, "RattanWarmDE", top=True)
    pb(-0.29, 0.0, base_y + 0.50, base_y + 0.96, 0.035, 0.29, "RattanCushionDE", top=True)
    # armrests + front arm supports down to buried anchor
    for sv in (-0.37, 0.37):
        pb(0.02, sv, base_y + 0.57, base_y + 0.65, 0.37, 0.045, "RattanWarmDE", top=True)
        pb(0.32, sv, anchor_y, base_y + 0.58, 0.035, 0.035, "RattanWarmDE", top=False)


def _add_cafe_table(sc: MapScene, wx: float, wz: float, base_y: float, anchor_y: float,
                    r: float = 0.44, h: float = 0.72):
    _add_cyl(sc, wx, wz, base_y - 0.04, base_y + 0.06, 0.26, "TimberDarkDE", segs=8, cap_top=True)
    _add_cyl(sc, wx, wz, anchor_y, base_y + h - 0.04, 0.045, "TimberDarkDE", segs=6, cap_top=False)
    _add_cyl(sc, wx, wz, base_y + h - 0.045, base_y + h, r, "TimberWarmDE", segs=12, cap_top=True, cap_bottom=True)


def _add_wood_bench(sc: MapScene, wx: float, wz: float, base_y: float, anchor_y: float,
                    yaw: float, length: float = 1.75):
    """Slatted timber park bench on cast-iron/stone supports with buried anchors (local +v = back side)."""
    def pb(u, v, y0, y1, hu, hv, mat, top=True, bottom=False):
        cx, cz = _rot(wx, wz, yaw, u, v)
        _obox(sc, cx, cz, y0, y1, hu, hv, mat, yaw=yaw, uv=1.3, top=top, bottom=bottom)
    # iron/stone side frames buried to anchor
    for su in (-(length / 2 - 0.16), (length / 2 - 0.16)):
        pb(su, 0.0, anchor_y, base_y + 0.40, 0.055, 0.24, "plinth_dark_de", top=True)
        pb(su, 0.24, base_y + 0.42, base_y + 0.92, 0.055, 0.045, "plinth_dark_de", top=True)
    # seat slats
    for k, sv in enumerate((-0.17, -0.05, 0.07, 0.19)):
        pb(0.0, sv, base_y + 0.42, base_y + 0.47, length / 2, 0.052, "TimberWarmDE", top=True, bottom=True)
    # back slats
    for k, sy in enumerate((0.60, 0.74)):
        pb(0.0, 0.26 - 0.01 * k, base_y + sy, base_y + sy + 0.10, length / 2, 0.03, "TimberWarmDE", top=True, bottom=True)


def _add_cafe_set(sc: MapScene, frame: tuple, u: float, v: float, top_y: float, anchor_fn,
                  yaw_u: float, yaw_v: float, n_chairs: int = 2, scale_r: float = 1.5, kind: str = "rattan",
                  parasol_segs: int = 8):
    """Place one parasol + table + chairs around local frame point (u,v)."""
    wx, wz = _rot(frame[0], frame[1], frame[2], u, v)
    ay = anchor_fn(wx, wz, top_y)
    _add_parasol(sc, wx, wz, top_y, ay, radius=scale_r, pole_h=2.34, eave_h=1.84, yaw=(u * 0.7 + v), segs=parasol_segs)
    tx, tz = _rot(frame[0], frame[1], frame[2], u - 0.62, v)
    _add_cafe_table(sc, tx, tz, top_y, anchor_fn(tx, tz, top_y))
    if n_chairs >= 1:
        c1x, c1z = _rot(frame[0], frame[1], frame[2], u - 1.22, v)
        ay1 = anchor_fn(c1x, c1z, top_y)
        if kind == "rattan":
            _add_rattan_chair(sc, c1x, c1z, top_y, ay1, yaw_u + math.pi)
        else:
            _add_wood_bench(sc, c1x, c1z, top_y, ay1, yaw_u, length=1.4)
    if n_chairs >= 2:
        c2x, c2z = _rot(frame[0], frame[1], frame[2], u - 0.62, v + 0.78)
        ay2 = anchor_fn(c2x, c2z, top_y)
        _add_rattan_chair(sc, c2x, c2z, top_y, ay2, yaw_v + math.pi)
    if n_chairs >= 3:
        c3x, c3z = _rot(frame[0], frame[1], frame[2], u - 0.62, v - 0.78)
        ay3 = anchor_fn(c3x, c3z, top_y)
        _add_rattan_chair(sc, c3x, c3z, top_y, ay3, yaw_v)


# ------------------------------------------------------------------------------
# Paved pads, terrace bays & retaining walls
# ------------------------------------------------------------------------------

def _add_paved_pad(sc: MapScene, cx: float, cz: float, hx: float, hz: float, yaw: float,
                   top_mat: str = "TerracePaverDE", rim_mat: str = "StoneBasaltDE",
                   rim_w: float = 0.16, skirt: float = 1.4, margin: float = 0.10,
                   check_asph: bool = True):
    c, s = math.cos(yaw), math.sin(yaw)
    vals = []
    for i in range(5):
        fu = -1.0 + 0.5 * i
        for j in range(5):
            fv = -1.0 + 0.5 * j
            du, dv = fu * (hx + rim_w), fv * (hz + rim_w)
            wx = cx + du * c - dv * s
            wz = cz + du * s + dv * c
            if check_asph and sc.is_asphalt(wx, wz):
                return None
            vals.append(sc.ground_y(wx, wz))
    ymin, ymax = min(vals), max(vals)
    ytop = ymax + margin
    ybot = ymin - skirt
    # outer retaining body / skirt
    _ground_box(sc, cx, cz, hx + rim_w, hz + rim_w, ybot, ytop - 0.05, rim_mat, uv=2.0, yaw=yaw)
    # paving surface
    _ground_box(sc, cx, cz, hx, hz, ytop - 0.14, ytop, top_mat, uv=2.0, yaw=yaw)
    # stone coping rim strips
    rim_h = rim_w / 2.0 + 0.012
    for su, sv, hu, hv in (
        (0.0, hz + rim_w / 2.0, hx + rim_w, rim_h),
        (0.0, -(hz + rim_w / 2.0), hx + rim_w, rim_h),
        (hx + rim_w / 2.0, 0.0, rim_h, hz),
        (-(hx + rim_w / 2.0), 0.0, rim_h, hz),
    ):
        wx, wz = _rot(cx, cz, yaw, su, sv)
        _ground_box(sc, wx, wz, hu, hv, ytop - 0.02, ytop + 0.045, rim_mat, uv=1.8, yaw=yaw)
    return ytop, ymin


def _add_gap_steps(sc: MapScene, frame: tuple, u0: float, run: float, width: float,
                   y_up: float, y_dn: float, n_steps: int = 4):
    rise = (y_up - y_dn) / n_steps
    tread = run / n_steps
    for k in range(n_steps):
        yt = y_up - (k + 1) * rise + 0.015
        uc = u0 + (k + 0.5) * tread
        wx, wz = _rot(frame[0], frame[1], frame[2], uc, 0.0)
        _ground_box(sc, wx, wz, tread / 2 + 0.02, width / 2, y_dn - 0.9, yt, "StoneBasaltDE", uv=1.8, yaw=frame[2])
        # stone nosing strip
        un = u0 + (k + 1) * tread - 0.03
        nx, nz = _rot(frame[0], frame[1], frame[2], un, 0.0)
        _ground_box(sc, nx, nz, 0.04, width / 2, yt - 0.02, yt + 0.025, "TerracePaverLightDE", uv=1.4, yaw=frame[2])


def _add_retaining_wall(sc: MapScene, cx: float, cz: float, hx: float, hz: float, yaw: float,
                        ytop: float, skirt: float = 0.9, coping: bool = True):
    gmin = _footprint_gmin(sc, cx, cz, max(hx, hz) + 0.3)
    _ground_box(sc, cx, cz, hx, hz, gmin - skirt, ytop, "StoneBasaltDE", uv=2.0, yaw=yaw)
    if coping:
        _ground_box(sc, cx, cz, hx + 0.05, hz + 0.05, ytop, ytop + 0.09, "TowerOchreLightDE", uv=1.6, yaw=yaw)


# ------------------------------------------------------------------------------
# Cycle 4 Habichtswald trailhead & Silberborn realism helpers
# ------------------------------------------------------------------------------

def _add_moss_boulder(sc: MapScene, cx: float, cz: float, r: float = 0.70, h: float = 0.62, yaw: float = 0.0):
    """Moss-capped basalt trailside boulder (buried skirt, irregular 7-sided rock + green moss cap
    + companion stone)."""
    gmin = _footprint_gmin(sc, cx, cz, r + 0.12)
    base_y = gmin - 0.60
    _add_frustum(sc, cx, cz, base_y, gmin + h * 0.46, r * 1.08, r * 0.96, "StoneBasaltDE",
                 segs=7, uv=2.0, phase=yaw)
    _add_frustum(sc, cx + 0.06 * r * math.cos(yaw), cz + 0.06 * r * math.sin(yaw),
                 gmin + h * 0.46, gmin + h * 0.80, r * 0.94, r * 0.66, "StoneBasaltDE",
                 segs=7, uv=2.0, phase=yaw + 0.24)
    # moss cap draped over crown
    _add_frustum(sc, cx + 0.07 * r * math.cos(yaw), cz + 0.07 * r * math.sin(yaw),
                 gmin + h * 0.76, gmin + h * 0.98, r * 0.72, r * 0.36, "TowerLichenDE",
                 segs=7, uv=1.8, cap_top=True, phase=yaw + 0.24)
    # companion smaller rock beside main boulder
    ox, oz = cx + (r * 0.92) * math.cos(yaw + 1.15), cz + (r * 0.92) * math.sin(yaw + 1.15)
    if not sc.is_asphalt(ox, oz):
        og = sc.ground_y(ox, oz)
        _add_frustum(sc, ox, oz, og - 0.50, og + h * 0.42, r * 0.48, r * 0.32, "StoneBasaltDE",
                     segs=6, uv=1.8, cap_top=True, phase=yaw + 0.8)


def _add_trail_kiosk(sc: MapScene, cx: float, cz: float, yaw: float, panels: tuple = (0, 1)):
    """Weathered Habichtswald timber trail-map shelter kiosk: 4-post timber frame, stone kerb plinth,
    projecting pitched dark slate roof with bargeboards, PIL trail-map board (both faces), side arrow panel
    and stone threshold step."""
    key = _make_trailmap_tex(sc)
    keys = _ensure_trail_keys(sc)
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, 2.15)
    base_y = gmin - 1.25
    top_post = gmin + 2.52
    half_w, half_d = 1.12, 0.42
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    # stone kerb plinth strip under kiosk
    _ground_box(sc, cx, cz, half_w + 0.16, 0.24, base_y, gmin + 0.16, "StoneBasaltDE", uv=1.8, yaw=yaw)
    # 4 timber posts (buried deep to anchor)
    for su in (-half_w + 0.12, half_w - 0.12):
        for sv in (-half_d, half_d):
            px, pz = wt(su, sv)
            _obox(sc, px, pz, base_y + 0.25, top_post, 0.095, 0.095, "TimberDarkDE", yaw=yaw, uv=1.5, top=True)
            # stone post base collar
            _obox(sc, px, pz, gmin + 0.14, gmin + 0.34, 0.145, 0.145, "StoneBasaltDE", yaw=yaw, uv=1.4, top=True)
    # horizontal header beams front/back and cross tie beams
    for sv in (-half_d, half_d):
        a = wt(-half_w - 0.14, sv)
        b = wt(half_w + 0.14, sv)
        _beam(sc, (a[0], top_post - 0.06, a[1]), (b[0], top_post - 0.06, b[1]), 0.085, 0.11, "TimberDarkDE", uv=1.5, cap=True)
    for su in (-half_w + 0.12, half_w - 0.12):
        a = wt(su, -half_d - 0.22)
        b = wt(su, half_d + 0.22)
        _beam(sc, (a[0], top_post + 0.02, a[1]), (b[0], top_post + 0.02, b[1]), 0.07, 0.09, "TimberWarmDE", uv=1.4)
        # diagonal knee braces on both sides
        for sv in (-1.0, 1.0):
            p0 = wt(su, sv * half_d)
            p1 = wt(su, sv * (half_d + 0.42))
            _beam(sc, (p0[0], top_post - 0.72, p0[1]), (p1[0], top_post - 0.10, p1[1]), 0.042, 0.05, "TimberWarmDE")
    # pitched slate roof (two slopes) with overhang & ridge cap
    ov_u, ov_v = 0.30, 0.48
    ridge_y = top_post + 0.54
    eave_y = top_post + 0.02

    def lp(u, y, v):
        w = wt(u, v)
        return sc.to_local(w[0], y, w[1])

    e0 = lp(-half_w - ov_u, eave_y, half_d + ov_v)
    e1 = lp(half_w + ov_u, eave_y, half_d + ov_v)
    e2 = lp(half_w + ov_u, eave_y, -(half_d + ov_v))
    e3 = lp(-half_w - ov_u, eave_y, -(half_d + ov_v))
    r0 = lp(-half_w - ov_u, ridge_y, 0.0)
    r1 = lp(half_w + ov_u, ridge_y, 0.0)
    sc.mesh.add_quad_auto_uv(e0, e1, r1, r0, "RoofDarkSlateDE", uv_scale=1.2)
    sc.mesh.add_quad_auto_uv(e2, e3, r0, r1, "RoofDarkSlateDE", uv_scale=1.2)
    # gable underside infill triangles (timber purlins & king post)
    for su in (-1.0, 1.0):
        p0 = wt(su * (half_w - 0.12), 0.0)
        _beam(sc, (p0[0], top_post, p0[1]), (p0[0], ridge_y - 0.03, p0[1]), 0.055, 0.055, "TimberDarkDE")
        a = wt(su * (half_w - 0.12), -half_d)
        b = wt(su * (half_w - 0.12), half_d)
        _beam(sc, (a[0], top_post + 0.08, a[1]), (b[0], top_post + 0.08, b[1]), 0.045, 0.055, "TimberDarkDE")
    # ridge cap beam
    a = wt(-half_w - ov_u - 0.03, 0.0)
    b = wt(half_w + ov_u + 0.03, 0.0)
    _beam(sc, (a[0], ridge_y + 0.03, a[1]), (b[0], ridge_y + 0.03, b[1]), 0.06, 0.05, "TimberDarkDE", uv=1.3, cap=True)
    # bargeboards along gable edges
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            pa = wt(su * (half_w + ov_u + 0.01), sv * (half_d + ov_v))
            pr = wt(su * (half_w + ov_u + 0.01), 0.0)
            _beam(sc, (pa[0], eave_y - 0.03, pa[1]), (pr[0], ridge_y - 0.02, pr[1]), 0.045, 0.085, "TimberDarkDE", uv=1.3)
    # map board frame (both faces textured with PIL trail map)
    yc = gmin + 1.74
    _obox(sc, cx, cz, yc - 0.68, yc + 0.68, 1.00, 0.052, "TimberDarkDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    _obox(sc, cx, cz, yc + 0.68, yc + 0.75, 1.07, 0.082, "TimberWarmDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    _obox(sc, cx, cz, yc - 0.75, yc - 0.68, 1.05, 0.082, "TimberWarmDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    hw, hh = 0.93, 0.62
    nx, nz = -s, c
    rx, rz = c, s
    for sgn in (1.0, -1.0):
        ox = cx + nx * sgn * 0.060
        oz = cz + nz * sgn * 0.060
        p_bl = (ox - rx * hw, yc - hh, oz - rz * hw)
        p_br = (ox + rx * hw, yc - hh, oz + rz * hw)
        p_tr = (ox + rx * hw, yc + hh, oz + rz * hw)
        p_tl = (ox - rx * hw, yc + hh, oz - rz * hw)
        if sgn > 0:
            _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            _add_tex_quad(sc, p_br, p_bl, p_tl, p_tr, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # side direction fingerboard panel mounted on right post
    for i, pidx in enumerate(panels):
        px, pz = wt(half_w - 0.12, 0.0)
        _add_trail_panel(sc, px, pz, gmin + 2.02 - i * 0.24, yaw + math.pi / 2.0, keys[int(pidx) % len(keys)],
                         width=0.84, height=0.17, offset_u=0.34)
    # stone threshold slab in front (+v)
    fx, fz = wt(0.0, half_d + 0.58)
    _ground_box(sc, fx, fz, 0.92, 0.22, gmin - 0.6, gmin + 0.07, "StoneBasaltDE", uv=1.6, yaw=yaw)
    sc.register_collision_box(f"{sc.name}_kiosk_{len(sc.collision_boxes)}", "structure", cx, cz, 2.8, 1.4,
                              math.degrees(yaw), gz, 3.0)


def _add_split_rail_guardrail(sc: MapScene, p0: tuple, p1: tuple, post_step: float = 2.35, rail_h: float = 0.94):
    """Split-rail timber guardrail along steep ridge drop edge: weathered posts every post_step metres
    with double horizontal split rails following terrain. Auto-filters samples that intrude on asphalt
    (requires >=0.42 m clearance on all 8 cardinals) so road_hits stays 0 by construction."""
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return 0
    n_steps = max(2, int(round(L / post_step)))
    yaw_line = math.atan2(z1 - z0, x1 - x0)
    perp_x, perp_z = -math.sin(yaw_line), math.cos(yaw_line)

    def clear_of_asphalt(x: float, z: float) -> bool:
        if not (SECTOR_BBOX[0] + 1.5 <= x <= SECTOR_BBOX[1] - 1.5 and SECTOR_BBOX[2] + 1.5 <= z <= SECTOR_BBOX[3] - 1.5):
            return False
        for dd in (0.0, 0.42):
            for ox, oz in ((dd, 0.0), (-dd, 0.0), (0.0, dd), (0.0, -dd),
                           (dd * 0.71, dd * 0.71), (-dd * 0.71, dd * 0.71), (dd * 0.71, -dd * 0.71), (-dd * 0.71, -dd * 0.71)):
                if sc.is_asphalt(x + ox, z + oz):
                    return False
        return True

    runs = []
    cur = []
    for i in range(n_steps + 1):
        t = i / n_steps
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        if not clear_of_asphalt(x, z):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        g = _footprint_gmin(sc, x, z, 0.25)
        cur.append((x, z, g))
    if len(cur) >= 2:
        runs.append(cur)

    placed = 0
    for run in runs:
        for (x, z, g) in run:
            _obox(sc, x, z, g - 0.85, g + rail_h + 0.13, 0.075, 0.075, "TimberDarkDE", yaw=yaw_line, uv=1.4, top=True)
            _obox(sc, x, z, g + rail_h + 0.13, g + rail_h + 0.18, 0.095, 0.095, "TimberWarmDE", yaw=yaw_line, uv=1.2, top=True)
            placed += 1
        for i in range(len(run) - 1):
            xa, za, ga = run[i]
            xb, zb, gb = run[i + 1]
            if math.hypot(xb - xa, zb - za) > post_step * 2.1:
                continue
            for dy, off in ((rail_h, 0.055), (rail_h * 0.52, -0.045)):
                _beam(sc, (xa + perp_x * off, ga + dy, za + perp_z * off),
                      (xb + perp_x * off, gb + dy, zb + perp_z * off), 0.045, 0.055, "TimberWarmDE", uv=1.3)
    return placed


def _add_picnic_table(sc: MapScene, cx: float, cz: float, yaw: float, length: float = 1.85):
    """Rustic German forest picnic table-bench set: 4-plank tabletop, two attached bench planks,
    heavy timber A-frame trestle legs buried into slope."""
    gmin = _footprint_gmin(sc, cx, cz, 1.05)
    base_y = gmin - 0.85
    table_y = gmin + 0.74
    bench_y = gmin + 0.44
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    for sv in (-0.27, -0.09, 0.09, 0.27):
        wx, wz = wt(0.0, sv)
        _obox(sc, wx, wz, table_y - 0.05, table_y, length * 0.5, 0.082, "TimberWarmDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    for sv in (-0.63, 0.63):
        wx, wz = wt(0.0, sv)
        _obox(sc, wx, wz, bench_y - 0.045, bench_y, length * 0.5, 0.135, "TimberWarmDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    for su in (-length * 0.34, length * 0.34):
        for sv in (-0.54, 0.54):
            pa = wt(su, sv * 1.08)
            pb = wt(su, sv * 0.24)
            _beam(sc, (pa[0], base_y + 0.18, pa[1]), (pb[0], table_y - 0.07, pb[1]), 0.055, 0.065, "TimberDarkDE", uv=1.3)
        a = wt(su, -0.72)
        b = wt(su, 0.72)
        _beam(sc, (a[0], table_y - 0.11, a[1]), (b[0], table_y - 0.11, b[1]), 0.055, 0.065, "TimberDarkDE", uv=1.3)
        a2 = wt(su, -0.70)
        b2 = wt(su, 0.70)
        _beam(sc, (a2[0], bench_y - 0.095, a2[1]), (b2[0], bench_y - 0.095, b2[1]), 0.045, 0.05, "TimberDarkDE", uv=1.3)
    a = wt(-length * 0.34, 0.0)
    b = wt(length * 0.34, 0.0)
    _beam(sc, (a[0], bench_y + 0.035, a[1]), (b[0], bench_y + 0.035, b[1]), 0.045, 0.055, "TimberDarkDE", uv=1.3)


def _add_footbridge(sc: MapScene, cx: float, cz: float, yaw: float, span: float = 4.8, width: float = 1.45):
    """Weathered timber footbridge with plank deck, twin stringer beams, stone abutments buried into
    the swale banks and low post-and-rail handrails."""
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    g_a = _footprint_gmin(sc, wt(-span * 0.5 + 0.25, 0.0)[0], wt(-span * 0.5 + 0.25, 0.0)[1], 0.35)
    g_b = _footprint_gmin(sc, wt(span * 0.5 - 0.25, 0.0)[0], wt(span * 0.5 - 0.25, 0.0)[1], 0.35)
    g_c = sc.ground_y(cx, cz)
    deck_y = max(g_a, g_b, g_c) + 0.22
    # two stone abutment blocks buried into banks & touching stringer underside
    for su in (-span * 0.5 + 0.55, span * 0.5 - 0.55):
        wx, wz = wt(su, 0.0)
        gg = _footprint_gmin(sc, wx, wz, 0.65)
        _ground_box(sc, wx, wz, 0.56, width * 0.5 + 0.14, gg - 0.95, deck_y - 0.10, "StoneBasaltDE", uv=1.8, yaw=yaw)
    # two heavy timber stringer beams running full span
    for sv in (-width * 0.34, width * 0.34):
        a = wt(-span * 0.5, sv)
        b = wt(span * 0.5, sv)
        _beam(sc, (a[0], deck_y - 0.12, a[1]), (b[0], deck_y - 0.12, b[1]), 0.075, 0.095, "TimberDarkDE", uv=1.4, cap=True)
    # transverse plank deck boards
    n_pl = max(8, int(round(span / 0.28)))
    for i in range(n_pl):
        u = -span * 0.5 + (i + 0.5) * (span / n_pl)
        wx, wz = wt(u, 0.0)
        _obox(sc, wx, wz, deck_y - 0.05, deck_y, 0.125, width * 0.5, "TimberWarmDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    # side handrail posts (3 pairs) + two rails
    for sv in (-width * 0.5 + 0.05, width * 0.5 - 0.05):
        for u in (-span * 0.5 + 0.15, 0.0, span * 0.5 - 0.15):
            wx, wz = wt(u, sv)
            _obox(sc, wx, wz, deck_y - 0.10, deck_y + 0.90, 0.055, 0.055, "TimberDarkDE", yaw=yaw, uv=1.3, top=True, bottom=True)
        for u0, u1 in ((-span * 0.5 + 0.15, 0.0), (0.0, span * 0.5 - 0.15)):
            a = wt(u0, sv)
            b = wt(u1, sv)
            _beam(sc, (a[0], deck_y + 0.86, a[1]), (b[0], deck_y + 0.86, b[1]), 0.045, 0.045, "TimberWarmDE", uv=1.3, cap=True)
            _beam(sc, (a[0], deck_y + 0.45, a[1]), (b[0], deck_y + 0.45, b[1]), 0.032, 0.035, "TimberWarmDE", uv=1.3)


def _add_menu_board(sc: MapScene, wx: float, wz: float, yaw: float, top_y: float | None = None,
                    anchor_y: float | None = None):
    """Rustic timber-framed outdoor chalkboard menu with PIL weathered menu texture on both faces."""
    key = _make_menu_tex(sc)
    gmin = _footprint_gmin(sc, wx, wz, 0.55)
    if top_y is None:
        top_y = gmin + 0.02
    if anchor_y is None:
        anchor_y = gmin - 0.55
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return wx + u * c - v * s, wz + u * s + v * c

    for su in (-0.56, 0.56):
        px, pz = wt(su, 0.0)
        _obox(sc, px, pz, anchor_y, top_y + 1.72, 0.05, 0.05, "TimberDarkDE", yaw=yaw, uv=1.3, top=True, bottom=False)
    _obox(sc, wx, wz, top_y + 0.58, top_y + 1.66, 0.53, 0.045, "TimberDarkDE", yaw=yaw, uv=1.3, top=True, bottom=True)
    _obox(sc, wx, wz, top_y + 1.66, top_y + 1.74, 0.60, 0.085, "TimberWarmDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    hw, hh = 0.49, 0.50
    yc = top_y + 1.12
    nx, nz = -s, c
    rx, rz = c, s
    for sgn in (1.0, -1.0):
        ox = wx + nx * sgn * 0.052
        oz = wz + nz * sgn * 0.052
        p_bl = (ox - rx * hw, yc - hh, oz - rz * hw)
        p_br = (ox + rx * hw, yc - hh, oz + rz * hw)
        p_tr = (ox + rx * hw, yc + hh, oz + rz * hw)
        p_tl = (ox - rx * hw, yc + hh, oz - rz * hw)
        if sgn > 0:
            _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            _add_tex_quad(sc, p_br, p_bl, p_tl, p_tr, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_tableware(sc: MapScene, wx: float, wz: float, table_top_y: float, yaw: float = 0.0):
    """Small cafe tableware set: two porcelain coffee cups with saucers and a cake plate."""
    c, s = math.cos(yaw), math.sin(yaw)
    for (du, dv, r0, hh, mat) in (
        (-0.15, 0.10, 0.068, 0.075, "PlaqueStoneDE"),
        (-0.15, 0.10, 0.088, 0.016, "PlaqueStoneDE"),
        (0.13, -0.09, 0.068, 0.075, "PlaqueStoneDE"),
        (0.13, -0.09, 0.088, 0.016, "PlaqueStoneDE"),
        (0.00, 0.16, 0.095, 0.020, "RattanCushionDE"),
    ):
        qx = wx + du * c - dv * s
        qz = wz + du * s + dv * c
        if r0 > 0.08 and hh < 0.03:
            _add_cyl(sc, qx, qz, table_top_y, table_top_y + hh, r0 * 0.72, mat, segs=6, cap_top=True)
        elif r0 < 0.08 and hh > 0.05:
            _add_frustum(sc, qx, qz, table_top_y + 0.015, table_top_y + 0.015 + hh, r0 * 0.74, r0, mat, segs=6, cap_top=True)
        else:
            _add_cyl(sc, qx, qz, table_top_y, table_top_y + hh, r0, mat, segs=6, cap_top=True)


def _add_stone_balustrade_line(sc: MapScene, p0: tuple, p1: tuple, base_y: float, h: float = 0.92, skirt: float = 0.55):
    """Carved limestone terrace perimeter balustrade: plinth rail, square balusters, coping rail & end piers."""
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1.0:
        return
    yaw = math.atan2(z1 - z0, x1 - x0)
    mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    gmin = _footprint_gmin(sc, mx, mz, L * 0.25)
    _obox(sc, mx, mz, min(base_y, gmin) - skirt, base_y + 0.14, L * 0.5, 0.135, "StoneBasaltDE", yaw=yaw, uv=1.8, top=True)
    _obox(sc, mx, mz, base_y + h - 0.04, base_y + h + 0.08, L * 0.5 + 0.04, 0.16, "TowerOchreLightDE", yaw=yaw, uv=1.5, top=True, bottom=True)
    n_b = max(2, int(round(L / 0.40)))
    for i in range(n_b):
        t = (i + 0.5) / n_b
        bx = x0 + (x1 - x0) * t
        bz = z0 + (z1 - z0) * t
        bmat = "PlaqueStoneDE" if i % 2 == 0 else "TowerOchreLightDE"
        _obox(sc, bx, bz, base_y + 0.14, base_y + h - 0.04, 0.062, 0.062, bmat, yaw=yaw, uv=1.2, top=True, bottom=False)
    for ex, ez in ((x0, z0), (x1, z1)):
        eg = _footprint_gmin(sc, ex, ez, 0.22)
        _obox(sc, ex, ez, min(base_y, eg) - skirt, base_y + h + 0.18, 0.18, 0.18, "TowerOchreLightDE", yaw=yaw, uv=1.5, top=True)
        _obox(sc, ex, ez, base_y + h + 0.18, base_y + h + 0.26, 0.21, 0.21, "PlaqueStoneDE", yaw=yaw, uv=1.3, top=True, bottom=True)


def _add_terrace_planter(sc: MapScene, wx: float, wz: float, base_y: float, yaw: float,
                         length: float = 1.02, bloom_mat: str = "BloomRedDE",
                         bloom_mat2: str = "BloomPinkDE"):
    """Cycle 8: sunlit terracotta window-box planter with lush green foliage & vivid red/pink
    geranium blooms seated on terrace parapet/balustrade coping (compact 4-box cluster, 2 cm
    embedded contact into support -> zero levitation)."""
    c, s = math.cos(yaw), math.sin(yaw)
    _obox(sc, wx, wz, base_y - 0.02, base_y + 0.20, length * 0.50, 0.145, "TerracottaPotDE",
          yaw=yaw, uv=1.4, top=True, bottom=False)
    _obox(sc, wx, wz, base_y + 0.18, base_y + 0.42, length * 0.47, 0.175, "ParasolGreenDE",
          yaw=yaw, uv=1.4, top=True, bottom=False)
    for su, hu, hv, y0, y1, mat in (
        (-length * 0.22, length * 0.21, 0.125, base_y + 0.38, base_y + 0.54, bloom_mat),
        (+length * 0.20, length * 0.19, 0.115, base_y + 0.37, base_y + 0.52, bloom_mat2),
    ):
        bx = wx + su * c
        bz = wz + su * s
        _obox(sc, bx, bz, y0, y1, hu, hv, mat, yaw=yaw, uv=1.3, top=True, bottom=False)


def _add_vista_pano_board(sc: MapScene, cx: float, cz: float, yaw: float,
                          pad_top_y: float | None = None):
    """Cycle 6: widened carved timber/slate panoramic trail-map & interpretive vista board on the
    Elfbuchen lookout pad (`ELFBUCHEN 535 m - PANORAMA`, half_u=1.45, hh=0.62): buried thick
    timber posts w/ stone collars & knee braces, stone kerb plinth, double-sided bright 1024x512
    PIL SOF0 panoramic/map board, rear-shifted pitched slate weather cap whose front eave is flush
    with the board plane (keeps the face fully sunlit/visible from the elevated commons_02 camera),
    bargeboards, ridge cap & stone threshold step."""
    key = _make_pano_board_tex(sc)
    gmin = _footprint_gmin(sc, cx, cz, 1.75)
    top_y = pad_top_y if pad_top_y is not None else (gmin + 0.12)
    base_y = min(gmin - 1.0, top_y - 0.75)
    c, s = math.cos(yaw), math.sin(yaw)
    nx, nz = -s, c
    rx, rz = c, s

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    half_u = 1.55
    post_top = top_y + 2.84
    # stone kerb plinth strip flush on pad
    _ground_box(sc, cx, cz, half_u + 0.24, 0.24, base_y, top_y + 0.15, "StoneBasaltDE", uv=1.8, yaw=yaw)
    # 2 heavy carved timber posts with chamfered stone collars & caps
    for su in (-half_u, half_u):
        px, pz = wt(su, 0.0)
        _obox(sc, px, pz, base_y + 0.15, post_top, 0.095, 0.095, "TimberDarkDE", yaw=yaw, uv=1.5, top=True)
        _obox(sc, px, pz, top_y + 0.15, top_y + 0.34, 0.145, 0.145, "StoneBasaltDE", yaw=yaw, uv=1.4, top=True)
        _obox(sc, px, pz, post_top, post_top + 0.10, 0.13, 0.13, "TimberWarmDE", yaw=yaw, uv=1.2, top=True)
        # diagonal carved knee braces supporting roof purlin (front flush beam + rear ridge purlin)
        a = wt(su * 0.86, 0.0)
        b = wt(su * 0.86, 0.30)
        _beam(sc, (a[0], post_top - 0.62, a[1]), (a[0], post_top - 0.06, a[1]), 0.045, 0.052, "TimberWarmDE")
        _beam(sc, (a[0], post_top - 0.55, a[1]), (wt(su * 0.86, -0.24)[0], post_top + 0.18, wt(su * 0.86, -0.24)[1]),
              0.045, 0.050, "TimberWarmDE")
    # header cross beams: front beam directly over post plane (flush above board header), rear purlin under ridge
    for sv, by in ((0.0, post_top - 0.04), (-0.24, post_top + 0.24)):
        a = wt(-half_u - 0.16, sv)
        b = wt(half_u + 0.16, sv)
        _beam(sc, (a[0], by, a[1]), (b[0], by, b[1]), 0.062, 0.075, "TimberDarkDE", uv=1.4, cap=True)
    # pitched slate roof weather cap: rear-shifted (front eave +0.03 flush with board plane; rear -0.52),
    # so elevated camera sightline passes over the top edge and lights the full front panel.
    ov_u = 0.20
    v_front, v_back, v_ridge = 0.03, -0.52, -0.24
    eave_y = post_top + 0.035
    ridge_y = post_top + 0.38

    def lp(u, y, v):
        w = wt(u, v)
        return sc.to_local(w[0], y, w[1])

    e0 = lp(-half_u - ov_u, eave_y, v_front)
    e1 = lp(half_u + ov_u, eave_y, v_front)
    e2 = lp(half_u + ov_u, eave_y, v_back)
    e3 = lp(-half_u - ov_u, eave_y, v_back)
    r0 = lp(-half_u - ov_u, ridge_y, v_ridge)
    r1 = lp(half_u + ov_u, ridge_y, v_ridge)
    sc.mesh.add_quad_auto_uv(e0, e1, r1, r0, "RoofDarkSlateDE", uv_scale=1.2)
    sc.mesh.add_quad_auto_uv(e2, e3, r0, r1, "RoofDarkSlateDE", uv_scale=1.2)
    # ridge cap beam
    a = wt(-half_u - ov_u - 0.03, v_ridge)
    b = wt(half_u + ov_u + 0.03, v_ridge)
    _beam(sc, (a[0], ridge_y + 0.025, a[1]), (b[0], ridge_y + 0.025, b[1]), 0.065, 0.045, "TimberDarkDE", uv=1.3, cap=True)
    # bargeboards along both gable ends (front & rear slopes)
    for su in (-1.0, 1.0):
        for vv in (v_front, v_back):
            pa = wt(su * (half_u + ov_u + 0.01), vv)
            pr = wt(su * (half_u + ov_u + 0.01), v_ridge)
            _beam(sc, (pa[0], eave_y - 0.02, pa[1]), (pr[0], ridge_y - 0.02, pr[1]), 0.042, 0.075, "TimberDarkDE", uv=1.3)
    # carved timber frame around panoramic board (both faces mounted proud)
    yc = top_y + 1.92
    hh = 0.68
    _obox(sc, cx, cz, yc - hh - 0.07, yc + hh + 0.07, half_u + 0.04, 0.065, "TimberDarkDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    _obox(sc, cx, cz, yc + hh + 0.07, yc + hh + 0.15, half_u + 0.12, 0.10, "TimberWarmDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    _obox(sc, cx, cz, yc - hh - 0.15, yc - hh - 0.07, half_u + 0.10, 0.10, "TimberWarmDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    for sgn in (1.0, -1.0):
        ox = cx + nx * sgn * 0.072
        oz = cz + nz * sgn * 0.072
        p_bl = (ox - rx * half_u, yc - hh, oz - rz * half_u)
        p_br = (ox + rx * half_u, yc - hh, oz + rz * half_u)
        p_tr = (ox + rx * half_u, yc + hh, oz + rz * half_u)
        p_tl = (ox - rx * half_u, yc + hh, oz - rz * half_u)
        if sgn > 0:
            _add_tex_quad(sc, p_bl, p_br, p_tr, p_tl, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            _add_tex_quad(sc, p_br, p_bl, p_tl, p_tr, key, (nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # stone threshold slab in front (+v)
    fx, fz = wt(0.0, 0.56)
    _ground_box(sc, fx, fz, 1.18, 0.16, top_y - 0.20, top_y + 0.08, "PlaqueStoneDE", uv=1.6, yaw=yaw)
    sc.register_collision_box(f"{sc.name}_panoboard_{len(sc.collision_boxes)}", "structure", cx, cz, 3.42, 1.2,
                              math.degrees(yaw), top_y, 3.2)


def _add_stepping_stones(sc: MapScene, pts: list, mat: str = "PlaqueStoneDE"):
    """Cycle 5: flat weathered stone stepping-stone path across forest cabin lawns (buried skirt)."""
    for i, (x, z, hx, hz, yaw) in enumerate(pts):
        if sc.is_asphalt(x, z):
            continue
        g = _footprint_gmin(sc, x, z, max(hx, hz) + 0.06)
        _ground_box(sc, x, z, hx, hz, g - 0.40, g + 0.065, mat, uv=1.8, yaw=yaw)
        # subtle companion edge pebble beside each stone
        ox = x + math.cos(yaw + 1.1) * (hx + 0.16)
        oz = z + math.sin(yaw + 1.1) * (hx + 0.16)
        if not sc.is_asphalt(ox, oz) and abs(sc.ground_y(ox, oz) - g) < 0.35:
            og = sc.ground_y(ox, oz)
            _add_frustum(sc, ox, oz, og - 0.25, og + 0.07, 0.13, 0.09, "StoneBasaltDE",
                         segs=5, cap_top=True, uv=1.4, phase=yaw + i * 0.7)


def _add_firewood_rack(sc: MapScene, cx: float, cz: float, yaw: float, length: float = 1.65):
    """Cycle 5: rustic covered Silberborn firewood rack — end A-frame posts, slatted/split-log stack
    (two tiers) & small slate rain board on timber trestles, all buried into terrain."""
    gmin = _footprint_gmin(sc, cx, cz, length * 0.55 + 0.4)
    base_y = gmin - 0.75
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    hl = length * 0.5
    # 2 end timber uprights + bottom sleepers
    for su in (-hl, hl):
        px, pz = wt(su, 0.0)
        _obox(sc, px, pz, base_y, gmin + 1.22, 0.065, 0.065, "TimberDarkDE", yaw=yaw, uv=1.3, top=True)
        # rear post
        px2, pz2 = wt(su, 0.46)
        _obox(sc, px2, pz2, base_y, gmin + 1.42, 0.060, 0.060, "TimberDarkDE", yaw=yaw, uv=1.3, top=True)
        # top cross rail sloping back to rear post
        a = wt(su, -0.30); b = wt(su, 0.48)
        _beam(sc, (a[0], gmin + 1.18, a[1]), (b[0], gmin + 1.40, b[1]), 0.038, 0.048, "TimberWarmDE")
    # base runners under log stack (keep logs above damp ground)
    for sv in (-0.24, 0.24):
        a = wt(-hl - 0.08, sv); b = wt(hl + 0.08, sv)
        _beam(sc, (a[0], gmin + 0.16, a[1]), (b[0], gmin + 0.16, b[1]), 0.055, 0.055, "TimberDarkDE", uv=1.3, cap=True)
    # stacked split-log tiers (front row + upper tier, alternating warm/dark wood)
    log_r = 0.105
    n_logs = 6
    for tier, (yv, zf) in enumerate(((0.16, -0.20), (0.38, -0.02), (0.60, -0.16))):
        for i in range(n_logs if tier < 2 else 5):
            su = -hl + 0.18 + i * ((length - 0.36) / max(1, (n_logs - 1 if tier < 2 else 4))) + (0.06 if tier == 2 else 0.0)
            sv = zf + (0.16 if tier == 1 else 0.0)
            px, pz = wt(su, sv)
            r = log_r * (0.92 if (i + tier) % 2 == 0 else 1.04)
            yc0 = gmin + yv + 0.08
            mat = "TimberWarmDE" if (i + tier) % 2 == 0 else "TimberDarkDE"
            # horizontal log oriented along local v (into stack)
            la = wt(su, sv - 0.18); lb = wt(su, sv + 0.18)
            _beam(sc, (la[0], yc0, la[1]), (lb[0], yc0, lb[1]), r, r, mat, uv=1.4, cap=True)
    # weathered slate rain board on sloped top cross rails
    def lp(u, v, y):
        w = wt(u, v)
        return sc.to_local(w[0], y, w[1])
    for su0, su1 in ((-hl - 0.12, hl + 0.12),):
        p_a = lp(su0, -0.36, gmin + 1.24)
        p_b = lp(su1, -0.36, gmin + 1.28)
        p_c = lp(su1, 0.54, gmin + 1.62)
        p_d = lp(su0, 0.54, gmin + 1.58)
        sc.mesh.add_quad_auto_uv(p_a, p_b, p_c, p_d, "RoofDarkSlateDE", uv_scale=1.3)


# ------------------------------------------------------------------------------
# Aussichtsturm Elfbuchen (cylindrical weathered yellow-ochre stone tower)
# ------------------------------------------------------------------------------

def _add_elfbuchen_tower(sc: MapScene, cx: float, cz: float, tag: str = "tower"):
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, 4.2)
    base_y = gmin - 1.8
    segs = 20
    shaft_top = gz + 10.75

    # --- Stepped ashlar stone plinth (3 tiers) — Cycle 7 high sunlit-vs-shadow contrast ---
    _add_frustum(sc, cx, cz, base_y, gz + 0.85, 3.42, 3.26, "TowerOchreShadowDE", segs=segs, uv=2.2)
    _add_frustum(sc, cx, cz, gz + 0.85, gz + 1.45, 3.26, 2.98, "TowerCourseWarmDE", segs=segs, uv=2.2)
    # projecting bright pale limestone cap ledges (crisp visible ring in sv_commons_03)
    _add_frustum(sc, cx, cz, gz + 1.45, gz + 1.62, 3.12, 3.12, "TowerLimestoneBrightDE", segs=segs,
                 cap_top=True, uv=1.8)
    _add_frustum(sc, cx, cz, gz + 1.62, gz + 1.88, 3.04, 2.74, "TowerLimestoneBrightDE", segs=segs,
                 cap_top=True, uv=1.8)
    # bolder alternating sunlit limestone / deep shadow plinth quoins
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0 + 0.12
        bx, bz = cx + 3.26 * math.cos(a), cz + 3.26 * math.sin(a)
        qmat = "TowerLimestoneBrightDE" if k % 2 == 1 else "TowerOchreShadowDE"
        _obox(sc, bx, bz, gz + 0.05, gz + 0.84, 0.34, 0.14, qmat, yaw=a + math.pi / 2, uv=1.6, top=False)
        # upper course quoins on second tier (proud limestone blocks)
        bx2, bz2 = cx + 3.10 * math.cos(a), cz + 3.10 * math.sin(a)
        qmat2 = "TowerLimestoneBrightDE" if k % 2 == 1 else "PlaqueStoneDE"
        _obox(sc, bx2, bz2, gz + 0.90, gz + 1.42, 0.32, 0.12, qmat2, yaw=a + math.pi / 2, uv=1.6, top=False)

    # --- Cylindrical stone shaft with subtle course band variation & weathered lichen ---
    y_sh0 = gz + 1.88
    r_sh0, r_sh1 = 2.42, 2.08
    # Build shaft in 6 stepped stone-course bands with subtle tonal shift + grain (keeps 20-seg silhouette)
    # Cycle 5: stronger light/dark alternating ashlar bands + pale limestone string courses so the
    # weathered ochre stone pops crisply against bright blue sky in sv_commons_02 & up close.
    band_fracs = [0.0, 0.17, 0.34, 0.51, 0.68, 0.85, 1.0]
    # Cycle 7: strong sunlit-vs-shadow weathered ashlar alternating bands (readable at 35-98 m)
    band_mats = ["TowerOchreShadowDE", "TowerOchreLightDE", "TowerOchreDarkDE", "TowerCourseWarmDE",
                 "TowerOchreShadowDE", "TowerOchreLightDE"]
    for bi in range(len(band_fracs) - 1):
        fa, fb = band_fracs[bi], band_fracs[bi + 1]
        ya = y_sh0 + fa * (shaft_top - y_sh0)
        yb = y_sh0 + fb * (shaft_top - y_sh0)
        ra = r_sh0 + (r_sh1 - r_sh0) * fa
        rb = r_sh0 + (r_sh1 - r_sh0) * fb
        _add_frustum(sc, cx, cz, ya, yb, ra, rb, band_mats[bi % len(band_mats)], segs=segs, uv=2.4)
        # Cycle 7: thicker proud bright pale limestone band-join lips for crisp sunlit rings
        if bi > 0:
            _add_frustum(sc, cx, cz, ya - 0.060, ya + 0.060, ra + 0.078, ra + 0.068,
                         "TowerLimestoneBrightDE", segs=segs, uv=1.6, cap_top=False)
    # Cycle 7: 4 bolder bright pale limestone corner pilaster ribs (E/S/W/N) for crisp vertical rhythm
    for ang in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        r_mid = r_sh0 + (r_sh1 - r_sh0) * 0.45 + 0.035
        wx, wz = cx + r_mid * math.cos(ang), cz + r_mid * math.sin(ang)
        _obox(sc, wx, wz, y_sh0 + 0.30, shaft_top - 0.30, 0.13, 0.068, "TowerLimestoneBrightDE",
              yaw=ang + math.pi / 2, uv=1.2, top=False)
    # Cycle 7: crisp dark moss/weathering streaks specifically on visible east/SE/NE (sv_commons_03)
    # and NW/W/SW (sv_commons_04, sv_commons_02) sectors; skips west portal arch & north stair zones.
    streak_specs = (
        # East / SE / NE visible sector (sv_commons_03 right-edge east rim -25..+70 deg + SE wrap)
        (-0.36, 0.03, 2.40, 0.135), (-0.10, 0.02, 2.65, 0.105), (0.12, 0.03, 2.35, 0.145),
        (0.36, 0.04, 2.60, 0.115), (0.58, 0.02, 2.35, 0.130), (0.82, 0.05, 2.05, 0.120),
        (1.06, 0.07, 2.30, 0.140), (0.02, 0.35, 1.65, 0.060), (0.28, 0.36, 1.75, 0.062),
        (0.72, 0.37, 1.55, 0.060), (1.16, 0.05, 2.10, 0.110),
        # SW / W / NW visible sector (sv_commons_04 98 m vista tower & sv_commons_02 vista tower)
        (2.20, 0.05, 2.25, 0.145), (2.46, 0.04, 2.55, 0.125), (3.16, 0.34, 1.70, 0.075),
        (2.94, 0.35, 1.60, 0.070), (3.62, 0.04, 2.80, 0.155), (3.82, 0.05, 3.10, 0.130),
        (4.00, 0.03, 2.65, 0.145), (4.16, 0.06, 2.55, 0.125), (4.30, 0.04, 2.25, 0.135),
        (3.70, 0.36, 1.90, 0.070), (3.92, 0.38, 2.00, 0.072), (4.10, 0.35, 1.70, 0.065),
        # Upper shaft descents from string courses on NW & East sectors
        (3.78, 0.56, 1.45, 0.110), (4.12, 0.58, 1.35, 0.105), (0.22, 0.57, 1.40, 0.100),
    )
    for k, (ang, yf, hh, w_ang) in enumerate(streak_specs):
        ya = y_sh0 + yf * (shaft_top - y_sh0)
        yb = min(shaft_top - 0.15, ya + hh)
        fa = (ya - y_sh0) / (shaft_top - y_sh0)
        fb = (yb - y_sh0) / (shaft_top - y_sh0)
        ra = r_sh0 + (r_sh1 - r_sh0) * fa + 0.022
        rb = r_sh0 + (r_sh1 - r_sh0) * fb + 0.022
        a0, a1 = ang - w_ang * 0.5, ang + w_ang * 0.5
        p0 = sc.to_local(cx + ra * math.cos(a0), ya, cz + ra * math.sin(a0))
        p1 = sc.to_local(cx + ra * math.cos(a1), ya, cz + ra * math.sin(a1))
        p2 = sc.to_local(cx + rb * math.cos(a1), yb, cz + rb * math.sin(a1))
        p3 = sc.to_local(cx + rb * math.cos(a0), yb, cz + rb * math.sin(a0))
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "TowerLichenDE" if k % 3 != 2 else "TowerOchreShadowDE", uv_scale=1.5)
    # Cycle 7: plinth/lower-shaft dark weather streaks on visible east rim for sv_commons_03 close-up
    for k, (ang, yb0, yb1, rb0, rb1, w_ang) in enumerate((
        (-0.28, gz + 0.86, gz + 1.62, 3.31, 3.14, 0.130), (0.06, gz + 0.88, gz + 1.62, 3.31, 3.14, 0.150),
        (0.34, gz + 0.86, gz + 1.62, 3.30, 3.14, 0.120), (0.56, gz + 0.88, gz + 1.62, 3.30, 3.14, 0.130),
        (0.40, gz + 0.18, gz + 0.82, 3.35, 3.30, 0.110), (0.00, gz + 0.16, gz + 0.82, 3.36, 3.30, 0.125),
    )):
        a0, a1 = ang - w_ang * 0.5, ang + w_ang * 0.5
        p0 = sc.to_local(cx + rb0 * math.cos(a0), yb0, cz + rb0 * math.sin(a0))
        p1 = sc.to_local(cx + rb0 * math.cos(a1), yb0, cz + rb0 * math.sin(a1))
        p2 = sc.to_local(cx + rb1 * math.cos(a1), yb1, cz + rb1 * math.sin(a1))
        p3 = sc.to_local(cx + rb1 * math.cos(a0), yb1, cz + rb1 * math.sin(a0))
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "TowerLichenDE" if k % 2 == 0 else "TowerOchreShadowDE", uv_scale=1.5)
    # horizontal weathered string courses / ashlar bands — Cycle 7 thicker & brighter pale limestone
    for frac, bw, bmat in ((0.30, 0.26, "TowerLimestoneBrightDE"), (0.62, 0.24, "TowerLimestoneBrightDE"),
                           (0.90, 0.28, "TowerLimestoneBrightDE")):
        yb = y_sh0 + frac * (shaft_top - y_sh0)
        rb = r_sh0 + (r_sh1 - r_sh0) * frac
        _add_frustum(sc, cx, cz, yb, yb + bw, rb + 0.095, rb + 0.085, bmat, segs=segs, uv=1.8, cap_top=False)
    # Cycle 6/7: genuine stepped ashlar stone-block relief around the visible shaft courses
    # (high-contrast alternating bright pale limestone / deep shadow blocks on visible east/SE/NE
    # and NW/W/SW sectors; skips west portal arch & north stair/landing zones).
    def _ashlar(ang, ya, yb, hu, hz, proud, mat):
        ym = 0.5 * (ya + yb)
        rm = r_sh0 + (r_sh1 - r_sh0) * ((ym - y_sh0) / (shaft_top - y_sh0))
        bx = cx + (rm + proud) * math.cos(ang)
        bz = cz + (rm + proud) * math.sin(ang)
        _obox(sc, bx, bz, ya, yb, hu, hz, mat, yaw=ang + math.pi / 2, uv=1.4, top=True, bottom=False)
    # Cycle 7: new lower-shaft band visible in sv_commons_03 close-up & sv_commons_04 98 m vista
    for ang, mat in ((-0.24, "TowerLimestoneBrightDE"), (0.04, "TowerOchreShadowDE"), (0.32, "PlaqueStoneDE"),
                     (0.62, "TowerLimestoneBrightDE"), (0.90, "TowerOchreShadowDE")):
        _ashlar(ang, y_sh0 + 1.08, y_sh0 + 1.44, 0.32, 0.100, 0.105, mat)
    for ang, mat in ((2.26, "PlaqueStoneDE"), (2.58, "TowerLimestoneBrightDE"),
                     (3.62, "TowerLimestoneBrightDE"), (3.88, "TowerOchreShadowDE"),
                     (4.12, "PlaqueStoneDE"), (4.32, "TowerLimestoneBrightDE")):
        _ashlar(ang, y_sh0 + 1.08, y_sh0 + 1.44, 0.32, 0.100, 0.105, mat)
    for ang, mat in ((0.12, "TowerLimestoneBrightDE"), (0.60, "TowerOchreShadowDE"), (1.57, "PlaqueStoneDE"),
                     (2.12, "TowerLimestoneBrightDE"), (2.72, "TowerOchreShadowDE"), (3.30, "PlaqueStoneDE")):
        _ashlar(ang, y_sh0 + 2.72, y_sh0 + 3.06, 0.30, 0.095, 0.092, mat)
    for ang, mat in ((0.36, "TowerOchreShadowDE"), (0.88, "TowerLimestoneBrightDE"), (1.28, "PlaqueStoneDE"),
                     (1.92, "TowerLimestoneBrightDE"), (2.44, "TowerOchreShadowDE"), (3.84, "TowerLimestoneBrightDE")):
        _ashlar(ang, y_sh0 + 3.40, y_sh0 + 3.72, 0.28, 0.090, 0.088, mat)
    # second staggered upper-shaft ashlar band (visible at 35-98 m in sv_commons_02 & 04)
    for ang, mat in ((0.20, "TowerLimestoneBrightDE"), (0.72, "TowerOchreShadowDE"), (1.24, "PlaqueStoneDE"),
                     (1.76, "TowerLimestoneBrightDE"), (2.28, "TowerOchreShadowDE"), (2.90, "TowerOchreLightDE"),
                     (3.42, "TowerLimestoneBrightDE"), (3.94, "TowerOchreShadowDE"), (4.55, "TowerLimestoneBrightDE"),
                     (5.30, "PlaqueStoneDE")):
        _ashlar(ang, y_sh0 + 5.20, y_sh0 + 5.54, 0.30, 0.095, 0.095, mat)
    for ang, mat in ((0.46, "TowerOchreShadowDE"), (1.00, "TowerLimestoneBrightDE"), (1.52, "TowerCourseGreyDE"),
                     (2.06, "TowerLimestoneBrightDE"), (2.60, "TowerOchreShadowDE"), (3.16, "PlaqueStoneDE"),
                     (3.70, "TowerLimestoneBrightDE"), (4.18, "PlaqueStoneDE")):
        _ashlar(ang, y_sh0 + 5.78, y_sh0 + 6.10, 0.29, 0.090, 0.088, mat)
    # narrow slit windows on east & north faces
    for ang, yw in ((0.0, gz + 6.4), (math.pi / 2, gz + 7.9), (-math.pi / 2, gz + 5.4)):
        wx = cx + (r_sh0 + (r_sh1 - r_sh0) * (yw - y_sh0) / (shaft_top - y_sh0) + 0.02) * math.cos(ang)
        wz = cz + (r_sh0 + (r_sh1 - r_sh0) * (yw - y_sh0) / (shaft_top - y_sh0) + 0.02) * math.sin(ang)
        # dark recess + stone sill & lintel oriented tangential to cylinder
        _obox(sc, wx, wz, yw - 0.62, yw + 0.62, 0.20, 0.06, "GlassDarkDE", yaw=ang + math.pi / 2, uv=1.2, top=True, bottom=True)
        _obox(sc, wx, wz, yw - 0.72, yw - 0.62, 0.30, 0.12, "TowerOchreLightDE", yaw=ang + math.pi / 2, uv=1.2, top=True, bottom=True)
        _obox(sc, wx, wz, yw + 0.62, yw + 0.74, 0.30, 0.12, "TowerOchreLightDE", yaw=ang + math.pi / 2, uv=1.2, top=True, bottom=True)

    # --- South memorial plaque (facing +Z, toward hotel approach) with PIL bronze text ---
    # Cycle 6: deep recessed dark mortar backing + genuine stepped ashlar stone surround
    # (alternating proud limestone/ochre jamb blocks, stepped lintel hood + keystone, stepped
    # sill apron) framing a thicker proud bronze plaque for sharp sv_commons_03/04 relief.
    plaque_key = _make_plaque_tex(sc)
    zp = cz + 2.42
    # dark recessed mortar shadow bed behind plaque & around stepped stone jambs
    _wbox(sc, cx - 1.36, cx + 1.36, zp - 0.12, zp + 0.15, gz + 2.16, gz + 4.34, "TowerOchreDarkDE", uv=1.5, skip_bottom=True)
    # stepped ashlar jambs flanking the plaque (3 blocks each side, alternating projection/mat)
    for sx in (-1.0, 1.0):
        for (y0, y1, xin, xout, zf, mat) in (
            (gz + 2.36, gz + 2.86, 0.98, 1.44, zp + 0.31, "TowerOchreLightDE"),
            (gz + 2.88, gz + 3.34, 1.02, 1.32, zp + 0.24, "PlaqueStoneDE"),
            (gz + 3.36, gz + 3.82, 0.98, 1.44, zp + 0.31, "TowerOchreLightDE"),
        ):
            xa, xb = (cx - xout, cx - xin) if sx < 0 else (cx + xin, cx + xout)
            _wbox(sc, xa, xb, zp - 0.06, zf, y0, y1, mat, uv=1.5, skip_bottom=True)
        # dark recessed vertical reveal strip between plaque frame and stepped jamb
        xa, xb = (cx - 0.84, cx - 0.78) if sx < 0 else (cx + 0.78, cx + 0.84)
        _wbox(sc, xa, xb, zp + 0.14, zp + 0.262, gz + 2.58, gz + 3.72, "TowerOchreDarkDE", uv=1.2, skip_bottom=True)
    # stepped lintel hood + proud keystone above plaque
    _wbox(sc, cx - 0.98, cx + 0.98, zp - 0.06, zp + 0.25, gz + 3.86, gz + 4.12, "TowerOchreLightDE", uv=1.5, skip_bottom=True)
    _wbox(sc, cx - 0.34, cx + 0.34, zp - 0.06, zp + 0.34, gz + 3.84, gz + 4.22, "PlaqueStoneDE", uv=1.5, skip_bottom=True)
    _wbox(sc, cx - 0.72, cx + 0.72, zp - 0.06, zp + 0.20, gz + 4.28, gz + 4.42, "TowerOchreDE", uv=1.5, skip_bottom=True)
    # stepped sill/apron blocks below plaque
    _wbox(sc, cx - 0.56, cx + 0.56, zp - 0.06, zp + 0.30, gz + 2.10, gz + 2.34, "PlaqueStoneDE", uv=1.5, skip_bottom=True)
    for sx in (-1.0, 1.0):
        xa, xb = (cx - 0.96, cx - 0.60) if sx < 0 else (cx + 0.60, cx + 0.96)
        _wbox(sc, xa, xb, zp - 0.06, zp + 0.24, gz + 2.16, gz + 2.34, "TowerOchreDE", uv=1.5, skip_bottom=True)
    # inner carved limestone frame slightly recessed inside stepped surround
    _wbox(sc, cx - 0.74, cx + 0.74, zp + 0.15, zp + 0.265, gz + 2.62, gz + 3.56, "PlaqueStoneDE", uv=1.6, skip_bottom=True)
    # textured dark-bronze plaque face facing +Z (south), proud of inner frame
    px0, px1 = cx - 0.68, cx + 0.68
    py0, py1 = gz + 2.64, gz + 3.54
    pz = zp + 0.278
    _add_tex_quad(sc, (px0, py0, pz), (px1, py0, pz), (px1, py1, pz), (px0, py1, pz),
                  plaque_key, (0.0, 0.0, 1.0), uv_rect=(0.0, 0.0, 1.0, 1.0))

    # --- Arched west entry portal with voussoirs & timber/iron door ---
    xf = cx - 3.50      # proud stone arch front face
    xb = cx - 3.12
    y_sill = gz + 0.18
    y_spring = gz + 2.36
    r_in, r_out = 0.64, 0.96
    # jambs: 3 stacked ashlar blocks each side
    for side in (-1.0, 1.0):
        zc0 = cz + side * 0.80
        for k, (ya, yb) in enumerate(((gz + 0.10, gz + 0.86), (gz + 0.86, gz + 1.62), (gz + 1.62, y_spring))):
            mat = "TowerOchreLightDE" if k % 2 == 0 else "TowerOchreDE"
            _wbox(sc, xf, xb, zc0 - 0.18, zc0 + 0.18, ya, yb, mat, uv=1.6, skip_bottom=True)
    # voussoirs (11 stone wedges)
    n_v = 11
    for i in range(n_v):
        a0 = math.pi * i / n_v
        a1 = math.pi * (i + 1) / n_v
        mat = "PlaqueStoneDE" if i == n_v // 2 else ("TowerOchreLightDE" if i % 2 == 0 else "TowerOchreDE")
        proud = 0.09 if i == n_v // 2 else 0.0
        xfi = xf - proud
        def vpt(r, a, x):
            return sc.to_local(x, y_spring + r * math.sin(a), cz + r * math.cos(a))
        # front face
        sc.mesh.add_quad_auto_uv(vpt(r_in, a0, xfi), vpt(r_out, a0, xfi),
                                 vpt(r_out, a1, xfi), vpt(r_in, a1, xfi), mat, uv_scale=1.4)
        # outer rim
        sc.mesh.add_quad_auto_uv(vpt(r_out, a0, xfi), vpt(r_out, a0, xb),
                                 vpt(r_out, a1, xb), vpt(r_out, a1, xfi), mat, uv_scale=1.4)
        # inner rim
        sc.mesh.add_quad_auto_uv(vpt(r_in, a0, xb), vpt(r_in, a0, xfi),
                                 vpt(r_in, a1, xfi), vpt(r_in, a1, xb), mat, uv_scale=1.4)
        # radial sides
        sc.mesh.add_quad_auto_uv(vpt(r_in, a0, xfi), vpt(r_in, a0, xb),
                                 vpt(r_out, a0, xb), vpt(r_out, a0, xfi), mat, uv_scale=1.4)
        sc.mesh.add_quad_auto_uv(vpt(r_out, a1, xfi), vpt(r_out, a1, xb),
                                 vpt(r_in, a1, xb), vpt(r_in, a1, xfi), mat, uv_scale=1.4)
    # recessed dark timber double door: right leaf ajar revealing dark interior stair glimpse
    # deep dark interior recess box behind the portal
    _wbox(sc, xb - 0.04, cx - 2.16, cz - 0.60, cz + 0.60, y_sill, y_spring, "TimberDarkDE", uv=1.5, skip_bottom=True)
    _wbox(sc, xb - 0.055, cx - 2.18, cz - 0.56, cz + 0.03, y_sill + 0.04, y_sill + 0.25, "StoneBasaltDE", uv=1.4, skip_bottom=True)
    _wbox(sc, xb - 0.055, cx - 2.18, cz - 0.40, cz + 0.18, y_sill + 0.28, y_sill + 0.50, "StoneBasaltDE", uv=1.4, skip_bottom=True)
    _wbox(sc, xb - 0.055, cx - 2.18, cz - 0.22, cz + 0.34, y_sill + 0.54, y_sill + 0.76, "StoneBasaltDE", uv=1.4, skip_bottom=True)
    _wbox(sc, xb - 0.055, cx - 2.18, cz - 0.02, cz + 0.48, y_sill + 0.82, y_sill + 1.06, "StoneBasaltDE", uv=1.4, skip_bottom=True)
    # iron stair handrail glimpse inside
    _wbox(sc, xb - 0.07, xb - 0.03, cz + 0.18, cz + 0.22, y_sill + 0.25, y_sill + 1.52, "MetalGalvDE", uv=1.0, skip_bottom=True)
    # left door leaf (closed against recess) with plank seams & iron straps
    _wbox(sc, xb - 0.12, xb - 0.03, cz - 0.60, cz - 0.02, y_sill, y_spring, "TimberDarkDE", uv=1.5, skip_bottom=True)
    for zz in (-0.44, -0.30, -0.16):
        _wbox(sc, xb - 0.135, xb - 0.105, cz + zz - 0.024, cz + zz + 0.024, y_sill + 0.04, y_spring - 0.04, "TimberWarmDE", uv=1.2, skip_bottom=True)
    for yy in (gz + 0.82, gz + 1.78):
        _wbox(sc, xb - 0.15, xb - 0.11, cz - 0.58, cz - 0.04, yy, yy + 0.085, "MetalGalvDE", uv=1.0, skip_bottom=True)
    # right door leaf swung ajar inward (angled, showing dark stair glimpse through opening)
    leaf_a = (xb - 0.09, y_sill, cz + 0.02)
    leaf_b = (xb + 0.42, y_sill, cz + 0.38)
    _beam(sc, (leaf_a[0], y_sill + 0.86, leaf_a[2]), (leaf_b[0], y_sill + 0.86, leaf_b[2]), 0.45, 0.045, "TimberWarmDE", uv=1.4)
    _beam(sc, (leaf_a[0], y_sill + 1.80, leaf_a[2]), (leaf_b[0], y_sill + 1.80, leaf_b[2]), 0.45, 0.045, "TimberDarkDE", uv=1.4)
    _beam(sc, (leaf_a[0], y_sill + 0.02, leaf_a[2]), (leaf_b[0], y_sill + 0.02, leaf_b[2]), 0.03, 0.36, "TimberDarkDE", uv=1.2)
    _beam(sc, (leaf_a[0], y_sill + 0.92, leaf_a[2]), (leaf_b[0], y_sill + 0.92, leaf_b[2]), 0.03, 0.42, "TimberDarkDE", uv=1.2)
    # semicircular fanlight above door
    fan_c = (xb - 0.10, y_spring, cz)
    for k in range(6):
        a0 = math.pi * k / 6
        a1 = math.pi * (k + 1) / 6
        p0 = sc.to_local(xb - 0.10, y_spring + 0.56 * math.sin(a0), cz + 0.56 * math.cos(a0))
        p1 = sc.to_local(xb - 0.10, y_spring + 0.56 * math.sin(a1), cz + 0.56 * math.cos(a1))
        pc = sc.to_local(*fan_c)
        sc.mesh.add_poly_world([pc, p0, p1], "TimberDarkDE", smooth=False)
    for k in (1, 3, 5):
        a = math.pi * k / 6
        _wbox(sc, xb - 0.13, xb - 0.10, cz + 0.56 * math.cos(a) - 0.025, cz + 0.56 * math.cos(a) + 0.025,
              y_spring, y_spring + 0.56 * math.sin(a), "MetalGalvDE", uv=1.0, skip_bottom=True)
    # two broad stone steps up to portal
    _wbox(sc, cx - 4.08, cx - 3.48, cz - 1.18, cz + 1.18, gmin - 0.7, gz + 0.17, "TowerOchreLightDE", uv=1.8, skip_bottom=True)
    _wbox(sc, cx - 4.58, cx - 4.06, cz - 1.38, cz + 1.38, gmin - 0.7, gz + 0.02, "StoneBasaltDE", uv=1.8, skip_bottom=True)

    # --- External stone staircase on the north (rear) side -> upper door ---
    n_st = 14
    rise = 0.29
    tread = 0.225
    z_st0, z_st1 = cz - 4.18, cz - 3.34
    y_first = gz + 0.16
    x_start = cx + 3.62
    for i in range(n_st):
        xa = x_start - (i + 1) * tread
        xb2 = x_start - i * tread + 0.015
        yt = y_first + (i + 1) * rise
        _wbox(sc, xa, xb2, z_st0, z_st1, gmin - 0.8, yt, "StoneBasaltDE", uv=2.0, skip_bottom=True)
        # lighter tread nose
        _wbox(sc, xa, xa + 0.10, z_st0 + 0.02, z_st1 - 0.02, yt, yt + 0.025, "PlaqueStoneDE", uv=1.2, skip_bottom=True)
    y_land = y_first + n_st * rise
    # solid masonry landing attaching to tower north face
    _wbox(sc, cx - 1.12, cx + 0.50, cz - 4.18, cz - 2.28, gmin - 0.8, y_land, "StoneBasaltDE", uv=2.0, skip_bottom=True)
    _wbox(sc, cx - 1.12, cx + 0.50, cz - 4.18, cz - 2.28, y_land, y_land + 0.025, "PlaqueStoneDE", uv=1.6, skip_bottom=True)
    # upper door recess on north face
    _wbox(sc, cx - 0.50, cx + 0.50, cz - 2.38, cz - 2.26, y_land, y_land + 1.95, "TimberDarkDE", uv=1.4, skip_bottom=True)
    _wbox(sc, cx - 0.64, cx + 0.64, cz - 2.40, cz - 2.26, y_land + 1.95, y_land + 2.16, "TowerOchreLightDE", uv=1.4, skip_bottom=True)
    # metal stair railing on outer north side (posts + sloped top & mid rails)
    z_rail = cz - 4.14
    post_pts = []
    for i in range(0, n_st, 3):
        xa = x_start - (i + 1) * tread - 0.05
        yt = y_first + (i + 1) * rise
        _obox(sc, xa, z_rail, yt, yt + 1.04, 0.032, 0.032, "MetalGalvDE", yaw=0.0, uv=1.0, top=False)
        post_pts.append((xa, yt + 1.00, z_rail))
    # landing outer posts
    for xa in (cx - 1.06, cx + 0.42):
        _obox(sc, xa, z_rail, y_land, y_land + 1.04, 0.032, 0.032, "MetalGalvDE", yaw=0.0, uv=1.0, top=False)
        post_pts.append((xa, y_land + 1.00, z_rail))
    for k in range(len(post_pts) - 1):
        a, b = post_pts[k], post_pts[k + 1]
        _beam(sc, a, b, 0.035, 0.028, "MetalGalvDE")
        a2 = (a[0], a[1] - 0.50, a[2]); b2 = (b[0], b[1] - 0.50, b[2])
        _beam(sc, a2, b2, 0.024, 0.020, "MetalGalvDE")

    # --- Gallery corbel cornice, deck, fine balusters & handrails ---
    y_gal0 = shaft_top
    _add_frustum(sc, cx, cz, shaft_top - 0.22, shaft_top + 0.06, 2.12, 2.58, "TowerLimestoneBrightDE", segs=segs, uv=1.8, cap_top=True)
    y_deck0, y_deck1 = shaft_top + 0.04, shaft_top + 0.28
    _add_frustum(sc, cx, cz, y_deck0, y_deck1, 2.76, 2.76, "StoneBasaltDE", segs=segs, uv=1.8,
                 cap_top=True, cap_bot=True)
    r_b = 2.60
    # Cycle 6: 24 slim balusters (16 -> 24/40 trim saves GLB headroom while keeping dense gallery rhythm)
    n_bal = 24
    for k in range(n_bal):
        a = 2.0 * math.pi * k / n_bal
        bx, bz = cx + r_b * math.cos(a), cz + r_b * math.sin(a)
        _obox(sc, bx, bz, y_deck1, y_deck1 + 0.86, 0.028, 0.028, "MetalGalvDE", yaw=a, uv=1.0, top=False)
    # 8 main posts + finial caps
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
        bx, bz = cx + r_b * math.cos(a), cz + r_b * math.sin(a)
        _obox(sc, bx, bz, y_deck1, y_deck1 + 1.10, 0.065, 0.065, "MetalGalvDE", yaw=a, uv=1.0, top=True)
        _obox(sc, bx, bz, y_deck1 + 1.10, y_deck1 + 1.21, 0.095, 0.095, "TimberDarkDE", yaw=a, uv=1.0, top=True)
    # rails: top handrail + mid + lower kick ring bands
    for yr0, yr1, rm, mat in ((y_deck1 + 0.98, y_deck1 + 1.10, 2.65, "TimberDarkDE"),
                              (y_deck1 + 0.54, y_deck1 + 0.60, 2.63, "MetalGalvDE"),
                              (y_deck1 + 0.10, y_deck1 + 0.18, 2.63, "MetalGalvDE")):
        _add_frustum(sc, cx, cz, yr0, yr1, rm, rm, mat, segs=20, uv=1.4)

    # --- Upper lookout drum with arched viewing gallery windows & stone pilasters ---
    # Cycle 7: bright sunlit limestone upper drum so gallery & cornice pop crisply at 98 m.
    y_dr0, y_dr1 = y_deck1, y_deck1 + 2.42
    r_dr0, r_dr1 = 1.78, 1.62
    _add_frustum(sc, cx, cz, y_dr0, y_dr1, r_dr0, r_dr1, "TowerOchreLightDE", segs=16, uv=2.0)
    # horizontal pale limestone course bands around upper drum
    for frac in (0.30, 0.72):
        yb = y_dr0 + frac * (y_dr1 - y_dr0)
        rb = r_dr0 + (r_dr1 - r_dr0) * frac + 0.045
        _add_frustum(sc, cx, cz, yb - 0.045, yb + 0.045, rb, rb, "TowerLimestoneBrightDE", segs=16, uv=1.4)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
        px, pz = cx + (r_dr0 + 0.06) * math.cos(a), cz + (r_dr0 + 0.06) * math.sin(a)
        _obox(sc, px, pz, y_dr0, y_dr1, 0.10, 0.068, "TowerLimestoneBrightDE", yaw=a + math.pi / 2, uv=1.2, top=False)
    # 4 cardinal arched viewing gallery windows (recessed dark glass + sill + mullions + semicircular arch head)
    for ang in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        rw = r_dr0 + (r_dr1 - r_dr0) * 0.50 + 0.015
        wx, wz = cx + rw * math.cos(ang), cz + rw * math.sin(ang)
        yw_b, yw_t = y_dr0 + 0.58, y_dr1 - 0.58
        yaw_w = ang + math.pi / 2
        # deep dark recessed window + interior shadow
        _obox(sc, wx, wz, yw_b, yw_t, 0.34, 0.045, "GlassDarkDE", yaw=yaw_w, uv=1.4, top=True, bottom=True)
        # stone sill & spring line
        _obox(sc, wx, wz, yw_b - 0.10, yw_b, 0.44, 0.10, "TowerLimestoneBrightDE", yaw=yaw_w, uv=1.2, top=True, bottom=True)
        # iron mullions & glazing bars
        _obox(sc, wx, wz, yw_b, yw_t, 0.032, 0.055, "WhiteFrameDE", yaw=yaw_w, uv=1.0, top=False)
        _obox(sc, wx, wz, yw_b + (yw_t - yw_b) * 0.52 - 0.02, yw_b + (yw_t - yw_b) * 0.52 + 0.02,
              0.33, 0.055, "WhiteFrameDE", yaw=yaw_w, uv=1.0, top=False)
        # semicircular dark glass fanlight arch above spring line (5 wedge quads + proud stone voussoir rim)
        tx_t, tz_t = -math.sin(ang), math.cos(ang)   # tangential unit vector
        nx_o, nz_o = math.cos(ang), math.sin(ang)    # outward radial normal
        r_arch = 0.32
        n_aw = 5
        for vi in range(n_aw):
            a0 = math.pi * vi / n_aw
            a1 = math.pi * (vi + 1) / n_aw
            def apt(rad, av, off):
                return sc.to_local(wx + nx_o * off + tx_t * rad * math.cos(av),
                                   yw_t + rad * math.sin(av),
                                   wz + nz_o * off + tz_t * rad * math.cos(av))
            sc.mesh.add_quad_auto_uv(apt(r_arch, a0, 0.040), apt(r_arch, a1, 0.040),
                                     apt(0.03, a1, 0.040), apt(0.03, a0, 0.040), "GlassDarkDE", uv_scale=1.2)
            # proud stone voussoir rim around arch
            sc.mesh.add_quad_auto_uv(apt(r_arch + 0.11, a0, 0.085), apt(r_arch + 0.11, a1, 0.085),
                                     apt(r_arch, a1, 0.085), apt(r_arch, a0, 0.085),
                                     "TowerLimestoneBrightDE" if vi == n_aw // 2 else "PlaqueStoneDE", uv_scale=1.3)
        # rectangular window jambs (stone cheeks)
        for s_t in (-1.0, 1.0):
            jx = wx + tx_t * s_t * 0.40 + nx_o * 0.02
            jz = wz + tz_t * s_t * 0.40 + nz_o * 0.02
            _obox(sc, jx, jz, yw_b, yw_t, 0.065, 0.070, "TowerLimestoneBrightDE", yaw=yaw_w, uv=1.1, top=True, bottom=True)
    # 4 diagonal narrow slit windows between cardinal arches
    for k in range(4):
        ang = math.pi / 4.0 + k * math.pi / 2.0
        rw = r_dr0 + (r_dr1 - r_dr0) * 0.50 + 0.015
        wx, wz = cx + rw * math.cos(ang), cz + rw * math.sin(ang)
        _obox(sc, wx, wz, y_dr0 + 0.72, y_dr1 - 0.36, 0.09, 0.04, "GlassDarkDE", yaw=ang + math.pi / 2, uv=1.1, top=True, bottom=True)
        _obox(sc, wx, wz, y_dr0 + 0.64, y_dr0 + 0.72, 0.16, 0.075, "TowerLimestoneBrightDE", yaw=ang + math.pi / 2, uv=1.1, top=True, bottom=True)
    # upper cornice ring with stone corbels — Cycle 7 bright pale limestone rim
    _add_frustum(sc, cx, cz, y_dr1 - 0.12, y_dr1 + 0.14, 1.66, 2.06, "TowerLimestoneBrightDE", segs=16, uv=1.8, cap_top=True)
    for k in range(0, 16, 2):
        a = 2.0 * math.pi * k / 16.0
        px, pz = cx + 1.76 * math.cos(a), cz + 1.76 * math.sin(a)
        _obox(sc, px, pz, y_dr1 - 0.34, y_dr1 - 0.12, 0.075, 0.075, "TowerLimestoneBrightDE", yaw=a + math.pi / 2, uv=1.1, top=True, bottom=False)

    # --- Bellcast slate roof, timber eave fascia & rafters, gutter, finial ball, mast & weathervane ---
    y_eave = y_dr1 + 0.12
    # dark weathered timber eave fascia & soffit brackets under slate overhang
    _add_frustum(sc, cx, cz, y_eave - 0.22, y_eave - 0.06, 2.32, 2.42, "TimberDarkDE", segs=20, uv=1.6, cap_bot=True)
    for k in range(0, 16, 2):
        a = 2.0 * math.pi * k / 16.0
        px0, pz0 = cx + 1.78 * math.cos(a), cz + 1.78 * math.sin(a)
        px1, pz1 = cx + 2.48 * math.cos(a), cz + 2.48 * math.sin(a)
        _beam(sc, (px0, y_eave - 0.16, pz0), (px1, y_eave - 0.02, pz1), 0.045, 0.060, "TimberDarkDE", uv=1.2)
    _add_roof_cone(sc, cx, cz, [(2.40, y_eave), (1.84, y_eave + 0.68), (0.12, gz + 16.25)],
                   "RoofDarkSlateDE", segs=20, close_bottom=True)
    _add_frustum(sc, cx, cz, y_eave - 0.08, y_eave + 0.02, 2.42, 2.44, "MetalGalvDE", segs=20, uv=1.4)
    apex_y = gz + 16.25
    _add_cyl(sc, cx, cz, apex_y - 0.06, apex_y + 0.16, 0.13, "TimberDarkDE", segs=8, cap_top=True)
    # finial ball (two truncated cones)
    _add_frustum(sc, cx, cz, apex_y + 0.16, apex_y + 0.31, 0.06, 0.17, "MetalGalvDE", segs=8, cap_top=True)
    _add_frustum(sc, cx, cz, apex_y + 0.31, apex_y + 0.47, 0.17, 0.055, "MetalGalvDE", segs=8, cap_top=True)
    # mast pole
    _add_cyl(sc, cx, cz, apex_y + 0.47, apex_y + 1.95, 0.038, "MetalGalvDE", segs=6, cap_top=True)
    y_vane = apex_y + 1.42
    # weathervane arrow + compass arms
    _wbox(sc, cx - 0.78, cx + 0.86, cz - 0.025, cz + 0.025, y_vane - 0.035, y_vane + 0.035, "MetalGalvDE", uv=1.0)
    _wbox(sc, cx + 0.84, cx + 1.14, cz - 0.022, cz + 0.022, y_vane - 0.20, y_vane + 0.20, "MetalGalvDE", uv=1.0)
    _wbox(sc, cx - 1.16, cx - 0.78, cz - 0.02, cz + 0.02, y_vane - 0.17, y_vane + 0.17, "MetalGalvDE", uv=1.0)
    _wbox(sc, cx - 0.025, cx + 0.025, cz - 0.52, cz + 0.52, y_vane + 0.06, y_vane + 0.12, "MetalGalvDE", uv=1.0)
    for ex, ez in ((cx, cz - 0.54), (cx, cz + 0.54), (cx - 0.26, cz), (cx + 0.26, cz)):
        _wbox(sc, ex - 0.06, ex + 0.06, ez - 0.06, ez + 0.06, y_vane + 0.02, y_vane + 0.16, "MetalGalvDE", uv=1.0)
    # vane pennant/rooster silhouette plate
    _wbox(sc, cx - 0.62, cx - 0.20, cz - 0.016, cz + 0.016, y_vane + 0.12, y_vane + 0.36, "MetalGalvDE", uv=1.0)
    _wbox(sc, cx - 0.34, cx - 0.12, cz - 0.016, cz + 0.016, y_vane + 0.30, y_vane + 0.44, "MetalGalvDE", uv=1.0)
    # slender lightning rod above mast with copper/iron tip & coil rings
    _add_cyl(sc, cx, cz, apex_y + 1.95, apex_y + 2.95, 0.022, "MetalGalvDE", segs=6, cap_top=True)
    _add_frustum(sc, cx, cz, apex_y + 2.15, apex_y + 2.27, 0.045, 0.085, "MetalGalvDE", segs=8, cap_top=True)
    _add_frustum(sc, cx, cz, apex_y + 2.27, apex_y + 2.39, 0.085, 0.045, "MetalGalvDE", segs=8, cap_top=True)
    _add_frustum(sc, cx, cz, apex_y + 2.68, apex_y + 2.95, 0.030, 0.008, "MetalGalvDE", segs=6, cap_top=True)

    # collision box for tower + stairs
    sc.register_collision_box(f"{sc.name}_{tag}", "structure", cx, cz, 7.6, 6.8, 0.0, gz, 16.5)


# ------------------------------------------------------------------------------
# NE 19 m timber lattice lookout tower
# ------------------------------------------------------------------------------

def _add_lookout_tower(sc: MapScene, cx: float, cz: float, h: float = 19.0):
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, 3.8)
    segs = 8
    y_deck = gz + h - 3.25
    r_bot, r_top = 3.05, 1.92

    def rad_at(y):
        t = max(0.0, min(1.0, (y - gz) / max(1.0, (y_deck - gz))))
        return r_bot + (r_top - r_bot) * t

    # 8 main timber legs (each individually buried into local hillside)
    leg_xy = []
    for k in range(segs):
        a = 2.0 * math.pi * (k + 0.5) / segs
        bx, bz = cx + r_bot * math.cos(a), cz + r_bot * math.sin(a)
        tx, tz = cx + r_top * math.cos(a), cz + r_top * math.sin(a)
        gy = sc.ground_y(bx, bz)
        _beam(sc, (bx, gy - 1.3, bz), (tx, y_deck + 1.35, tz), 0.15, 0.15, "TimberDarkDE", uv=1.8, cap=False)
        leg_xy.append((a, bx, bz))
        # concrete footing pad at local ground
        _obox(sc, bx, bz, gy - 0.9, gy + 0.28, 0.34, 0.34, "StoneBasaltDE", yaw=a, uv=1.5, top=True)

    levels = [gz + 4.2, gz + 8.0, gz + 11.8, y_deck - 0.35]
    # ring beams at each level
    for yl in levels:
        rl = rad_at(yl)
        pts = [(cx + rl * math.cos(2 * math.pi * (k + 0.5) / segs), yl,
                cz + rl * math.sin(2 * math.pi * (k + 0.5) / segs)) for k in range(segs)]
        for k in range(segs):
            _beam(sc, pts[k], pts[(k + 1) % segs], 0.10, 0.11, "TimberWarmDE", uv=1.6)
    # diagonal X cross-bracing on all 8 faces between consecutive levels
    all_lv = [gz + 0.9] + levels
    for li in range(len(all_lv) - 1):
        y0, y1 = all_lv[li], all_lv[li + 1]
        r0, r1 = rad_at(y0) + 0.08, rad_at(y1) + 0.08
        for k in range(segs):
            a0 = 2.0 * math.pi * (k + 0.5) / segs
            a1 = 2.0 * math.pi * (k + 1.5) / segs
            x0, z0 = cx + r0 * math.cos(a0), cz + r0 * math.sin(a0)
            x1, z1 = cx + r0 * math.cos(a1), cz + r0 * math.sin(a1)
            x2, z2 = cx + r1 * math.cos(a0), cz + r1 * math.sin(a0)
            x3, z3 = cx + r1 * math.cos(a1), cz + r1 * math.sin(a1)
            _beam(sc, (x0, y0, z0), (x3, y1, z3), 0.065, 0.065, "TimberDarkDE", uv=1.4)
            _beam(sc, (x1, y0, z1), (x2, y1, z2), 0.065, 0.065, "TimberDarkDE", uv=1.4)
        # mid horizontal girt on each face at half-level
        ym = 0.5 * (y0 + y1)
        rm = rad_at(ym) + 0.07
        mpts = [(cx + rm * math.cos(2 * math.pi * (k + 0.5) / segs), ym,
                 cz + rm * math.sin(2 * math.pi * (k + 0.5) / segs)) for k in range(segs)]
        for k in range(segs):
            _beam(sc, mpts[k], mpts[(k + 1) % segs], 0.075, 0.085, "TimberWarmDE", uv=1.4)

    # --- timber viewing deck ---
    r_g = 3.25
    _add_frustum(sc, cx, cz, y_deck - 0.22, y_deck, r_g, r_g, "TimberWarmDE", segs=16, cap_top=True, cap_bot=True, uv=2.0)
    _add_frustum(sc, cx, cz, y_deck - 0.40, y_deck - 0.22, r_g - 0.10, r_g - 0.10, "TimberDarkDE", segs=16, uv=1.8)
    # radial joists under deck
    for k in range(8):
        a = 2.0 * math.pi * (k + 0.5) / 8.0
        _beam(sc, (cx + 0.9 * math.cos(a), y_deck - 0.34, cz + 0.9 * math.sin(a)),
              (cx + (r_g - 0.05) * math.cos(a), y_deck - 0.34, cz + (r_g - 0.05) * math.sin(a)),
              0.075, 0.085, "TimberDarkDE", uv=1.4)

    # --- timber railings: 24 balusters + 8 posts + top/mid/kick rails ---
    r_rail = 3.12
    n_bal = 24
    for k in range(n_bal):
        a = 2.0 * math.pi * k / n_bal
        bx, bz = cx + r_rail * math.cos(a), cz + r_rail * math.sin(a)
        _obox(sc, bx, bz, y_deck, y_deck + 1.00, 0.032, 0.032, "TimberWarmDE", yaw=a, uv=1.0, top=False)
    for k in range(segs):
        a = 2.0 * math.pi * (k + 0.5) / segs
        bx, bz = cx + r_rail * math.cos(a), cz + r_rail * math.sin(a)
        _obox(sc, bx, bz, y_deck, y_deck + 1.18, 0.085, 0.085, "TimberDarkDE", yaw=a, uv=1.2, top=True)
        _obox(sc, bx, bz, y_deck + 1.18, y_deck + 1.28, 0.115, 0.115, "TimberWarmDE", yaw=a, uv=1.0, top=True)
    n_seg = 16
    for yr, hw, hh, mat in ((y_deck + 1.02, 0.075, 0.055, "TimberDarkDE"),
                            (y_deck + 0.54, 0.045, 0.035, "TimberWarmDE"),
                            (y_deck + 0.14, 0.085, 0.030, "TimberDarkDE")):
        pts = [(cx + r_rail * math.cos(2 * math.pi * k / n_seg), yr,
                cz + r_rail * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)]
        for k in range(n_seg):
            _beam(sc, pts[k], pts[(k + 1) % n_seg], hw, hh, mat, uv=1.2)

    # --- open viewing cabin ---
    r_c = 1.62
    y_c0, y_c1 = y_deck, y_deck + 2.15
    for k in range(segs):
        a = 2.0 * math.pi * (k + 0.5) / segs
        px, pz = cx + r_c * math.cos(a), cz + r_c * math.sin(a)
        _obox(sc, px, pz, y_c0, y_c1 + 0.10, 0.075, 0.075, "TimberDarkDE", yaw=a, uv=1.2, top=False)
    # low solid panel wall up to 1.05 m (open bays above)
    _add_frustum(sc, cx, cz, y_c0 + 0.02, y_c0 + 1.05, r_c, r_c, "TimberWarmDE", segs=8, uv=1.8)
    # header ring beams
    for k in range(segs):
        a0 = 2.0 * math.pi * (k + 0.5) / segs
        a1 = 2.0 * math.pi * (k + 1.5) / segs
        _beam(sc, (cx + r_c * math.cos(a0), y_c1, cz + r_c * math.sin(a0)),
              (cx + r_c * math.cos(a1), y_c1, cz + r_c * math.sin(a1)), 0.085, 0.095, "TimberDarkDE", uv=1.4)
    # roof: flared eave + pyramid
    y_eave = y_c1 + 0.12
    _add_roof_cone(sc, cx, cz, [(2.38, y_eave), (1.92, y_eave + 0.34), (0.10, gz + h + 0.85)],
                   "RoofDarkSlateDE", segs=12, close_bottom=True)
    _add_frustum(sc, cx, cz, y_eave - 0.09, y_eave + 0.02, 2.40, 2.42, "MetalGalvDE", segs=12, uv=1.4)
    _add_cyl(sc, cx, cz, gz + h + 0.85, gz + h + 1.55, 0.04, "MetalGalvDE", segs=6, cap_top=True)
    _add_frustum(sc, cx, cz, gz + h + 1.18, gz + h + 1.32, 0.06, 0.14, "MetalGalvDE", segs=8, cap_top=True)
    _add_frustum(sc, cx, cz, gz + h + 1.32, gz + h + 1.46, 0.14, 0.05, "MetalGalvDE", segs=8, cap_top=True)
    sc.register_collision_box(f"{sc.name}_lookout", "structure", cx, cz, 6.6, 6.6, 0.0, gz, h + 1.6)


# ------------------------------------------------------------------------------
# Forest huts (enriched Silberborn cabins / SW hut)
# ------------------------------------------------------------------------------

def _add_forest_hut(sc: MapScene, cx: float, cz: float, half_x: float, half_z: float,
                    wall_h: float, yaw: float, wall_mat: str = "TimberWarmDE",
                    roof_mat: str = "RoofSunlitSlateDE", roof_h: float = 1.9,
                    shutter_mat: str = "ShutterGreenDE", detail: str = "cabin",
                    gable_mat: str | None = None):
    """Habichtswald forest cabin with projecting eaves/rafters/bargeboards, shutters,
    timber porch with railings/steps, corner posts, gable windows & capped chimney."""
    gable_mat = gable_mat or wall_mat
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, max(half_x, half_z) + 1.3)
    y_floor = max(gz + 0.25, gmin + 0.48)
    y_base = gmin - 1.5
    ux, uz = half_x, half_z
    yt = y_floor + wall_h
    ridge_y = yt + roof_h
    c, s = math.cos(yaw), math.sin(yaw)

    def wp(u, y, v):
        wx = cx + u * c - v * s
        wz = cz + u * s + v * c
        return sc.to_local(wx, y, wz)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    def pb(u, v, y0, y1, hu, hv, mat, top=True, bottom=False, uv=1.5):
        wxc, wzc = wt(u, v)
        _obox(sc, wxc, wzc, y0, y1, hu, hv, mat, yaw=yaw, uv=uv, top=top, bottom=bottom)

    # 1. stone plinth + walls
    _ground_box(sc, cx, cz, half_x, half_z, y_base, y_floor, "StoneBasaltDE", uv=2.0, yaw=yaw)
    cs = [(+ux, +uz), (-ux, +uz), (-ux, -uz), (+ux, -uz)]
    bot = [wp(u, y_base, v) for u, v in cs]
    top = [wp(u, yt, v) for u, v in cs]
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(bot[i], bot[j], top[j], top[i], wall_mat, uv_scale=2.0)
    # horizontal timber plank bands / belt beams on long walls
    for side in (+1, -1):
        for frac in (0.34, 0.68, 0.94):
            pb(0.0, side * (uz + 0.035), y_floor + frac * wall_h - 0.045, y_floor + frac * wall_h + 0.045,
               ux + 0.02, 0.045, "TimberDarkDE", top=False)
    # corner posts
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px, pz = wt(su * (ux - 0.02), sv * (uz - 0.02))
            _obox(sc, px, pz, y_base + 0.5, yt + 0.02, 0.115, 0.115, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)

    # 2. projecting roof with wide eaves (gable overhang 0.86 along u, eave 0.66 along v)
    ov_u, ov_v = 0.86, 0.66
    eave_pts = [wp(+ux + ov_u, yt - 0.06, +uz + ov_v), wp(+ux + ov_u, yt - 0.06, -uz - ov_v),
                wp(-ux - ov_u, yt - 0.06, -uz - ov_v), wp(-ux - ov_u, yt - 0.06, +uz + ov_v)]
    ra = wp(+ux + ov_u, ridge_y, 0.0)
    rb = wp(-ux - ov_u, ridge_y, 0.0)
    # proper meter-scaled UVs so textured clay/shingle roofs show course detail
    sc.mesh.add_quad_auto_uv(eave_pts[0], ra, rb, eave_pts[3], roof_mat, uv_scale=0.42)
    sc.mesh.add_quad_auto_uv(eave_pts[2], rb, ra, eave_pts[1], roof_mat, uv_scale=0.42)
    # gable triangles (warm plaster or timber gable faces)
    sc.mesh.add_poly_world([wp(+ux, yt, +uz), wp(+ux, yt, -uz), wp(+ux, ridge_y, 0.0)], gable_mat, smooth=False)
    sc.mesh.add_poly_world([wp(-ux, yt, -uz), wp(-ux, yt, +uz), wp(-ux, ridge_y, 0.0)], gable_mat, smooth=False)
    # half-timbering battens on gable faces when plaster gable is used
    if gable_mat.startswith("plaster"):
        for su in (+1.0, -1.0):
            for fv in (-0.55, 0.55):
                w_a = wt(su * (ux + 0.03), fv * uz)
                w_b = wt(su * (ux + 0.03), 0.0)
                h_frac = 1.0 - abs(fv)
                _beam(sc, (w_a[0], yt + 0.02, w_a[1]), (w_b[0], yt + roof_h * 0.52, w_b[1]),
                      0.045, 0.035, "TimberDarkDE")
            # tie beam & king post
            t0 = wt(su * (ux + 0.03), -uz)
            t1 = wt(su * (ux + 0.03), uz)
            _beam(sc, (t0[0], yt + 0.10, t0[1]), (t1[0], yt + 0.10, t1[1]), 0.055, 0.045, "TimberDarkDE")
            k0 = wt(su * (ux + 0.03), 0.0)
            _beam(sc, (k0[0], yt + 0.10, k0[1]), (k0[0], ridge_y - 0.08, k0[1]), 0.05, 0.04, "TimberDarkDE")
    # ridge cap beam
    _beam(sc, (wt(0.0, 0.0)[0] + 0.0, ridge_y + 0.03, wt(0.0, 0.0)[1]), ra, 0.085, 0.055, "TimberDarkDE")
    ra2 = (cx + (-(ux + ov_u + 0.05)) * c, ridge_y + 0.03, cz + (-(ux + ov_u + 0.05)) * s)
    ra1 = (cx + (+(ux + ov_u + 0.05)) * c, ridge_y + 0.03, cz + (+(ux + ov_u + 0.05)) * s)
    _beam(sc, ra2, ra1, 0.085, 0.055, "TimberDarkDE")
    # bargeboards along both gable roof slopes
    for su in (+1.0, -1.0):
        for sv in (+1.0, -1.0):
            w_a = wt(su * (ux + ov_u + 0.02), sv * (uz + ov_v))
            w_r = wt(su * (ux + ov_u + 0.02), 0.0)
            _beam(sc, (w_a[0], yt - 0.08, w_a[1]), (w_r[0], ridge_y - 0.01, w_r[1]),
                  0.060, 0.105, "TimberDarkDE", uv=1.4)
    # rafter tails under both roof slopes
    for su in (-0.62, -0.20, 0.22, 0.64):
        for sv in (+1.0, -1.0):
            u_r = su * ux
            v_out = sv * (uz + ov_v - 0.06)
            v_in = sv * (uz * 0.25)
            wx1, wz1 = wt(u_r, v_in)
            wx2, wz2 = wt(u_r, v_out)
            y1 = ridge_y - (ridge_y - (yt - 0.06)) * (abs(v_in) / (uz + ov_v)) - 0.075
            y2 = ridge_y - (ridge_y - (yt - 0.06)) * (abs(v_out) / (uz + ov_v)) - 0.075
            _beam(sc, (wx1, y1, wz1), (wx2, y2, wz2), 0.040, 0.060, "TimberDarkDE", uv=1.2)
    # purlin beam ends at gable overhang (visible projecting log ends)
    for su in (1.0, -1.0):
        for sv in (-0.5, 0.0, 0.5):
            if sv == 0.0:
                wy = ridge_y - 0.12
            else:
                wy = yt - 0.06 + (ridge_y - (yt - 0.06)) * (1.0 - abs(sv) * uz / (uz + ov_v)) - 0.10
            wpt = wt(su * (ux + 0.55), sv * uz)
            pb_s = (cx + su * (ux - 0.1) * c - sv * uz * s, wy, cz + su * (ux - 0.1) * s + sv * uz * c)
            pb_e = (cx + su * (ux + ov_u + 0.12) * c - sv * uz * s, wy, cz + su * (ux + ov_u + 0.12) * s + sv * uz * c)
            _beam(sc, pb_s, pb_e, 0.055, 0.065, "TimberWarmDE", uv=1.2, cap=True)

    # 3. shuttered windows (front & back long walls + gable attics)
    def add_window(su_axis, sign, uc, yc, ww, wh, y_sill, y_wt, shut_mat, with_shutters=True):
        """Window on a long wall (v = sign*uz) or gable wall (u = sign*ux)."""
        if su_axis == "v":
            vv = sign * (uz + 0.022)
            sgn_out = sign
            # stone sill & frame
            pb(uc, vv + sgn_out * 0.03, y_sill - 0.07, y_sill + 0.015, ww * 0.5 + 0.09, 0.075, "PlaqueStoneDE", top=True, bottom=False)
            pb(uc, vv, y_sill, y_sill + wh, ww * 0.5 + 0.075, 0.026, "WhiteFrameDE", top=True, bottom=False)
            pb(uc, vv + sgn_out * 0.015, y_sill + 0.06, y_sill + wh - 0.06, ww * 0.5 - 0.03, 0.024, "GlassDarkDE", top=True, bottom=False)
            # center mullion + transom
            pb(uc, vv + sgn_out * 0.035, y_sill + 0.06, y_sill + wh - 0.06, 0.022, 0.012, "WhiteFrameDE", top=False)
            pb(uc, vv + sgn_out * 0.035, y_sill + wh * 0.52 - 0.02, y_sill + wh * 0.52 + 0.02, ww * 0.5 - 0.03, 0.012, "WhiteFrameDE", top=False)
            # upper timber lintel
            pb(uc, vv + sgn_out * 0.025, y_sill + wh, y_sill + wh + 0.10, ww * 0.5 + 0.11, 0.055, "TimberDarkDE", top=True)
            if with_shutters:
                for s_off in (-1.0, 1.0):
                    us = uc + s_off * (ww * 0.5 + 0.24)
                    pb(us, vv + sgn_out * 0.045, y_sill + 0.01, y_sill + wh, 0.205, 0.026, shut_mat, top=True, bottom=False)
                    # louver grooves
                    for ly in (0.22, 0.50, 0.78):
                        pb(us, vv + sgn_out * 0.062, y_sill + wh * ly - 0.02, y_sill + wh * ly + 0.02, 0.165, 0.010, "TimberDarkDE", top=False)
        else:
            uu = sign * (ux + 0.022)
            px, pz = wt(uu, uc)
            # gable face axis: plane perpendicular to u; use yaw-aligned box centered at (uu, uc)
            def gpbot(v, y0, y1, hv, thk, mat, top=True):
                qx, qz = wt(uu + sign * thk, v)
                _obox(sc, qx, qz, y0, y1, 0.026, hv, mat, yaw=yaw, uv=1.3, top=top, bottom=False)
            # NOTE: for gable face the thin axis is along local u; swap via _obox hx thin along u requires rotate 90:
            # easier: use world box via frame: create helper in swapped frame
            # implement inline with pb-like but swapped roles by using a temporary call to _obox rotated:
            pass
        return

    # Long-side windows + shutters
    win_y0 = y_floor + 1.02
    win_h = 0.98
    win_w = 0.88
    for side in (+1.0, -1.0):
        for uc in (-0.48 * ux, 0.48 * ux):
            add_window("v", side, uc, win_y0 + win_h * 0.5, win_w, win_h, win_y0, yt, shutter_mat, True)

    # Gable attic windows (smaller) on both gable ends (ua axis thin; boxes use rotated frame trick via pb on thin hx)
    for su in (+1.0, -1.0):
        # attic window near ridge mid height
        y_att = yt + roof_h * 0.30
        uu = su * (ux + 0.025)
        # frame + glass + shutters: thin along u -> use yaw+pi/2 box with hx = width/2, hz = thickness
        yaw_g = yaw + math.pi / 2.0
        gx, gz2 = wt(uu, 0.0)
        _obox(sc, gx, gz2, y_att - 0.36, y_att + 0.36, 0.42, 0.028, "WhiteFrameDE", yaw=yaw_g, uv=1.3, top=True, bottom=False)
        _obox(sc, gx, gz2, y_att - 0.28, y_att + 0.28, 0.33, 0.026, "GlassDarkDE", yaw=yaw_g, uv=1.3, top=True, bottom=False)
        _obox(sc, gx, gz2, y_att - 0.28, y_att + 0.28, 0.024, 0.012, "WhiteFrameDE", yaw=yaw_g, uv=1.0, top=False)
        _obox(sc, gx, gz2, y_att - 0.045, y_att + 0.045, 0.33, 0.012, "WhiteFrameDE", yaw=yaw_g, uv=1.0, top=False)
        for sv in (-1.0, 1.0):
            sx2, sz2 = wt(uu + su * 0.02, sv * 0.66)
            _obox(sc, sx2, sz2, y_att - 0.35, y_att + 0.35, 0.17, 0.025, shutter_mat, yaw=yaw_g, uv=1.2, top=True, bottom=False)

    # 4. rear door (back gable -ux) with frame & small porch landing
    ux_b = -(ux + 0.025)
    dxb, dzb = wt(ux_b, 0.0)
    _obox(sc, dxb, dzb, y_floor, y_floor + 2.02, 0.46, 0.032, "TimberWarmDE", yaw=yaw, uv=1.6, top=True, bottom=False)
    _obox(sc, dxb, dzb, y_floor + 2.02, y_floor + 2.16, 0.56, 0.055, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)
    for sv in (-1.0, 1.0):
        fx2, fz2 = wt(ux_b, sv * 0.51)
        _obox(sc, fx2, fz2, y_floor, y_floor + 2.08, 0.045, 0.055, "TimberDarkDE", yaw=yaw, uv=1.2, top=False)

    # 5. front timber porch on +ux gable: deck, posts, railings, steps, door
    porch_d = 1.28
    porch_hw = min(1.22, uz + 0.15)
    porch_gmin = min(sc.ground_y(*wt(ux + porch_d, sv * porch_hw)) for sv in (-1.0, 0.0, 1.0))
    y_pbot = porch_gmin - 1.0
    y_ptop = y_floor + 0.03
    pb(ux + porch_d * 0.5, 0.0, y_pbot, y_ptop, porch_d * 0.5, porch_hw, "TimberWarmDE", top=True, uv=1.8)
    # deck plank seams
    for sv in (-0.6, -0.2, 0.2, 0.6):
        pb(ux + porch_d * 0.5, sv * porch_hw, y_ptop - 0.01, y_ptop + 0.012, porch_d * 0.5, 0.018, "TimberDarkDE", top=True)
    # porch posts under roof gable overhang
    post_u = ux + ov_u - 0.10
    roof_y_at_post = yt - 0.06 + (ridge_y - (yt - 0.06)) * (1.0 - min(1.0, porch_hw / (uz + ov_v))) - 0.04
    for sv in (-1.0, 1.0):
        px, pz = wt(post_u, sv * (porch_hw - 0.08))
        _obox(sc, px, pz, porch_gmin - 0.8, roof_y_at_post, 0.075, 0.075, "TimberDarkDE", yaw=yaw, uv=1.3, top=True)
        # knee brace
        _beam(sc, (px, roof_y_at_post - 0.72, pz), (px - 0.48 * c, roof_y_at_post - 0.08, pz - 0.48 * s),
              0.045, 0.050, "TimberWarmDE")
    # porch header beam across posts
    hx1, hz1 = wt(post_u, -(porch_hw - 0.08))
    hx2, hz2 = wt(post_u, +(porch_hw - 0.08))
    _beam(sc, (hx1, roof_y_at_post - 0.14, hz1), (hx2, roof_y_at_post - 0.14, hz2), 0.065, 0.075, "TimberDarkDE", cap=True)
    # porch railings on both sides (along u from ux to post_u)
    for sv in (-1.0, 1.0):
        rv = sv * (porch_hw - 0.06)
        # top & bottom rails
        for yr, hh in ((y_ptop + 0.86, 0.045), (y_ptop + 0.16, 0.035)):
            a = wt(ux + 0.06, rv); b = wt(post_u - 0.04, rv)
            _beam(sc, (a[0], yr, a[1]), (b[0], yr, b[1]), 0.045, hh, "TimberDarkDE")
        # balusters
        for k in range(4):
            bu = ux + 0.22 + k * ((post_u - ux - 0.45) / 3.0)
            bx, bz = wt(bu, rv)
            _obox(sc, bx, bz, y_ptop + 0.16, y_ptop + 0.86, 0.030, 0.030, "TimberWarmDE", yaw=yaw, uv=1.0, top=False)
    # front steps down from porch (+u side)
    step_gmin = min(sc.ground_y(*wt(ux + porch_d + 0.45, sv * 0.65)) for sv in (-1.0, 0.0, 1.0))
    pb(ux + porch_d + 0.17, 0.0, step_gmin - 0.7, y_ptop - 0.16, 0.17, 0.68, "StoneBasaltDE", top=True)
    pb(ux + porch_d + 0.47, 0.0, step_gmin - 0.7, max(step_gmin + 0.08, y_ptop - 0.32), 0.14, 0.68, "StoneBasaltDE", top=True)
    # front door with frame, glass pane, handle & lintel
    ux_f = ux + 0.025
    fdx, fdz = wt(ux_f, 0.0)
    _obox(sc, fdx, fdz, y_floor, y_floor + 2.02, 0.48, 0.035, "TimberWarmDE", yaw=yaw, uv=1.6, top=True, bottom=False)
    _obox(sc, fdx, fdz, y_floor + 2.02, y_floor + 2.17, 0.60, 0.065, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)
    for sv in (-1.0, 1.0):
        fx2, fz2 = wt(ux_f, sv * 0.53)
        _obox(sc, fx2, fz2, y_floor, y_floor + 2.08, 0.05, 0.06, "TimberDarkDE", yaw=yaw, uv=1.2, top=False)
    # small door window + iron handle
    dqx, dqz = wt(ux_f + 0.035, 0.0)
    _obox(sc, dqx, dqz, y_floor + 1.24, y_floor + 1.78, 0.26, 0.018, "GlassDarkDE", yaw=yaw, uv=1.2, top=True, bottom=False)
    _obox(sc, dqx, dqz, y_floor + 1.24, y_floor + 1.78, 0.022, 0.024, "WhiteFrameDE", yaw=yaw, uv=1.0, top=False)
    hrx, hrz = wt(ux_f + 0.04, 0.36)
    _obox(sc, hrx, hrz, y_floor + 0.98, y_floor + 1.10, 0.03, 0.035, "MetalGalvDE", yaw=yaw, uv=1.0, top=True, bottom=True)
    # wall lantern beside door (Cycle 5: warm glowing lantern glass)
    lx, lz = wt(ux_f + 0.09, -0.67)
    _obox(sc, lx, lz, y_floor + 1.72, y_floor + 1.94, 0.085, 0.085, "LanternWarmGlowDE", yaw=yaw, uv=1.0, top=False, bottom=True)
    _obox(sc, lx, lz, y_floor + 1.94, y_floor + 2.01, 0.115, 0.115, "plinth_dark_de", yaw=yaw, uv=1.0, top=True, bottom=True)

    # 6. stone chimney with cap & pots (placed on roof slope, yaw-corrected)
    ch_u, ch_v = -0.42 * ux, 0.46 * uz
    chx, chz = wt(ch_u, ch_v)
    ch_y0 = yt + roof_h * 0.34
    ch_y1 = ridge_y + 0.62
    _obox(sc, chx, chz, ch_y0, ch_y1, 0.31, 0.31, "StoneBasaltDE", yaw=yaw, uv=1.8, top=False)
    _obox(sc, chx, chz, ch_y1, ch_y1 + 0.11, 0.41, 0.41, "PlaqueStoneDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    for sv in (-0.12, 0.12):
        px, pz = wt(ch_u, ch_v + sv)
        _add_cyl(sc, px, pz, ch_y1 + 0.11, ch_y1 + 0.44, 0.095, "TerracottaPotDE", segs=6, cap_top=True, cap_bottom=False)

    # Cycle 11: subtle moss/lichen roof weathering & plinth damp patches (weathered Habichtswald huts)
    def roof_pt(u, f, sv, lift=0.020):
        vv = sv * (1.0 - f) * (uz + ov_v)
        yy = (yt - 0.06) + f * (ridge_y - (yt - 0.06)) + lift
        return wp(u, yy, vv)

    um1, um2 = -0.62 * ux, 0.08 * ux
    sc.mesh.add_quad_auto_uv(roof_pt(um2, 0.03, +1.0), roof_pt(um2, 0.27, +1.0),
                             roof_pt(um1, 0.27, +1.0), roof_pt(um1, 0.03, +1.0),
                             "RoofMossDE", uv_scale=1.2)
    ul1, ul2 = 0.10 * ux, 0.72 * ux
    sc.mesh.add_quad_auto_uv(roof_pt(ul2, 0.62, +1.0), roof_pt(ul2, 0.84, +1.0),
                             roof_pt(ul1, 0.84, +1.0), roof_pt(ul1, 0.62, +1.0),
                             "LichensWeatheredDE", uv_scale=1.2)
    um3, um4 = -0.25 * ux, 0.58 * ux
    sc.mesh.add_quad_auto_uv(roof_pt(um3, 0.04, -1.0), roof_pt(um3, 0.20, -1.0),
                             roof_pt(um4, 0.20, -1.0), roof_pt(um4, 0.04, -1.0),
                             "RoofMossDE", uv_scale=1.2)
    # stone plinth damp lichen patch on outer long wall (-uz face, outward -v normal)
    pl_p0 = wp(-0.65 * ux, y_floor - 0.42, -(uz + 0.014))
    pl_p1 = wp(-0.10 * ux, y_floor - 0.42, -(uz + 0.014))
    pl_p2 = wp(-0.10 * ux, y_floor - 0.04, -(uz + 0.014))
    pl_p3 = wp(-0.65 * ux, y_floor - 0.04, -(uz + 0.014))
    sc.mesh.add_quad_auto_uv(pl_p1, pl_p0, pl_p3, pl_p2, "TowerLichenDE", uv_scale=1.2)

    sc.register_collision_box(f"{sc.name}_hut_{len(sc.collision_boxes)}", "building", cx, cz,
                              2 * half_x + 2.6, 2 * half_z + 0.8, math.degrees(yaw), gz, wall_h + roof_h + 0.8)


def _add_carport(sc: MapScene, cx: float, cz: float, half_x: float, half_z: float,
                 wall_h: float, yaw: float, roof_mat: str = "roof_metal_de", roof_h: float = 0.9):
    """Open 6-post timber carport with plinth, beams, rafters & side railing."""
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, max(half_x, half_z) + 1.0)
    y_floor = max(gz + 0.15, gmin + 0.35)
    y_base = gmin - 1.3
    ux, uz = half_x, half_z
    yt = y_floor + wall_h
    ridge_y = yt + roof_h
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    # plinth slab
    _ground_box(sc, cx, cz, ux + 0.25, uz + 0.25, y_base, y_floor, "StoneBasaltDE", uv=2.0, yaw=yaw)
    # 6 posts (2 rows x 3)
    for su in (-ux, 0.0, ux):
        for sv in (-uz, uz):
            px, pz = wt(su, sv)
            _obox(sc, px, pz, y_base, yt, 0.11, 0.11, "TimberDarkDE", yaw=yaw, uv=1.4, top=True)
    # long side header beams + cross beams
    for sv in (-uz, uz):
        a = wt(-ux - 0.15, sv); b = wt(ux + 0.15, sv)
        _beam(sc, (a[0], yt - 0.10, a[1]), (b[0], yt - 0.10, b[1]), 0.10, 0.12, "TimberDarkDE", uv=1.5, cap=True)
    for su in (-ux, 0.0, ux):
        a = wt(su, -uz - 0.2); b = wt(su, uz + 0.2)
        _beam(sc, (a[0], yt - 0.10, a[1]), (b[0], yt - 0.10, b[1]), 0.085, 0.10, "TimberWarmDE", uv=1.4)
    # gable roof with overhang
    ov_u, ov_v = 0.72, 0.60
    def wp(u, y, v):
        w = wt(u, v)
        return sc.to_local(w[0], y, w[1])
    e0 = wp(ux + ov_u, yt - 0.05, uz + ov_v); e1 = wp(ux + ov_u, yt - 0.05, -uz - ov_v)
    e2 = wp(-ux - ov_u, yt - 0.05, -uz - ov_v); e3 = wp(-ux - ov_u, yt - 0.05, uz + ov_v)
    ra = wp(ux + ov_u, ridge_y, 0.0); rb = wp(-ux - ov_u, ridge_y, 0.0)
    sc.mesh.add_poly_world([e0, ra, rb, e3], roof_mat, smooth=False)
    sc.mesh.add_poly_world([e2, rb, ra, e1], roof_mat, smooth=False)
    # gable triangles (open timber lattice with king post)
    for su in (+1.0, -1.0):
        a = wt(su * ux, 0.0)
        _beam(sc, (a[0], yt, a[1]), (a[0], ridge_y - 0.1, a[1]), 0.075, 0.075, "TimberDarkDE")
        for sv in (-uz, uz):
            b = wt(su * ux, sv)
            _beam(sc, (b[0], yt, b[1]), (a[0], ridge_y - 0.15, a[1]), 0.06, 0.065, "TimberWarmDE")
    # back low plank rail & end rails
    for k, sv in enumerate((-uz + 0.02, uz - 0.02)):
        wx, wz = wt(0.0, sv)
        _obox(sc, wx, wz, y_floor + 0.02, y_floor + 0.92, ux - 0.12, 0.035, "TimberDarkDE", yaw=yaw, uv=1.6, top=True)
    # parking wheel stops on slab
    for sv in (-uz * 0.5, uz * 0.5):
        wx, wz = wt(ux * 0.55, sv)
        _obox(sc, wx, wz, y_floor, y_floor + 0.12, 0.16, 0.70, "PlaqueStoneDE", yaw=yaw, uv=1.2, top=True, bottom=False)
    sc.register_collision_box(f"{sc.name}_carport", "building", cx, cz, 2 * ux + 1.6, 2 * uz + 1.4,
                              math.degrees(yaw), gz, wall_h + roof_h)


# ------------------------------------------------------------------------------
# Octagonal pavilion planter walls
# ------------------------------------------------------------------------------

def _add_oct_pavilion(sc: MapScene, cx: float, cz: float):
    """Octagonal wooden forest pavilion / round shelter with finial, benches & entrance steps."""
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, 3.0)
    segs = 8
    r = 2.6
    base_y = gmin - 1.4
    floor_y = gz + 0.25
    wall_top = gz + 3.6
    # stone plinth
    _add_frustum(sc, cx, cz, base_y, floor_y, r, r, "StoneBasaltDE", segs=segs, cap_top=False, uv=2.0)
    # timber wall drum (leave entrance bay open: skip k=6 segment; low rail around entrance)
    r2 = r - 0.15
    for k in range(segs):
        if k == 6:
            continue
        a0, a1 = 2 * math.pi * (k + 0.5) / segs, 2 * math.pi * (k + 1.5) / segs
        b0 = sc.to_local(cx + r2 * math.cos(a0), floor_y, cz + r2 * math.sin(a0))
        b1 = sc.to_local(cx + r2 * math.cos(a1), floor_y, cz + r2 * math.sin(a1))
        t0 = sc.to_local(cx + r2 * math.cos(a0), wall_top - 0.6, cz + r2 * math.sin(a0))
        t1 = sc.to_local(cx + r2 * math.cos(a1), wall_top - 0.6, cz + r2 * math.sin(a1))
        sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, "TimberDarkDE", uv_scale=2.0)
    # open eave ring posts & header ring
    for k in range(segs):
        a = 2 * math.pi * (k + 0.5) / segs
        px, pz = cx + r2 * math.cos(a), cz + r2 * math.sin(a)
        _obox(sc, px, pz, floor_y, wall_top + 0.05, 0.09, 0.09, "TimberDarkDE", yaw=a, uv=1.2, top=False)
    # conical roof
    _add_roof_cone(sc, cx, cz, [(3.15, wall_top + 0.05), (1.55, wall_top + 1.25), (0.10, wall_top + 2.55)],
                   "RoofDarkSlateDE", segs=8, close_bottom=True)
    _add_cyl(sc, cx, cz, wall_top + 2.55, wall_top + 3.10, 0.045, "MetalGalvDE", segs=6, cap_top=True)
    _add_frustum(sc, cx, cz, wall_top + 2.80, wall_top + 2.94, 0.05, 0.13, "MetalGalvDE", segs=8, cap_top=True)
    _add_frustum(sc, cx, cz, wall_top + 2.94, wall_top + 3.08, 0.13, 0.05, "MetalGalvDE", segs=8, cap_top=True)
    # interior ring bench (4 segments inside)
    for k in (0, 1, 3, 4):
        a = 2 * math.pi * (k + 1.0) / segs
        bx, bz = cx + (r2 - 0.55) * math.cos(a), cz + (r2 - 0.55) * math.sin(a)
        _obox(sc, bx, bz, floor_y + 0.40, floor_y + 0.47, 0.75, 0.20, "TimberWarmDE", yaw=a + math.pi / 2, uv=1.4, top=True, bottom=True)
    # entrance steps toward bay k=6 direction
    a_ent = 2 * math.pi * (6.5) / segs
    for si in range(2):
        rr = r + 0.30 + si * 0.36
        sx, sz = cx + rr * math.cos(a_ent), cz + rr * math.sin(a_ent)
        _ground_box(sc, sx, sz, 0.18, 0.95, base_y + 0.4, floor_y - 0.02 - si * 0.14, "StoneBasaltDE", uv=1.8, yaw=a_ent)
    sc.register_collision_box(f"{sc.name}_pavilion", "building", cx, cz, 5.4, 5.4, 0.0, gz, 6.2)


# ------------------------------------------------------------------------------
# Alexander v. Mielecki-Huette (enriched open timber shelter)
# ------------------------------------------------------------------------------

def _add_mielecki_huette(sc: MapScene, cx: float, cz: float):
    """Open timber forest shelter: stone plinth/planter walls, 6 posts with knee braces,
    overhanging gable roof with rafters/bargeboards, interior bench, sign board & chimney."""
    gz = sc.ground_y(cx, cz)
    gmin = _footprint_gmin(sc, cx, cz, 3.3)
    yaw = 0.45
    half_x, half_z = 2.25, 1.80
    y_floor = max(gz + 0.16, gmin + 0.42)
    y_base = gmin - 1.5
    ridge_y_rel = 4.15
    y_top_posts = gz + 2.78
    c, s = math.cos(yaw), math.sin(yaw)

    def wt(u, v):
        return cx + u * c - v * s, cz + u * s + v * c

    def wp(u, y, v):
        w = wt(u, v)
        return sc.to_local(w[0], y, w[1])

    # stone plinth slab + low stone planter/retaining walls around three sides
    _ground_box(sc, cx, cz, half_x + 0.22, half_z + 0.22, y_base, y_floor, "StoneBasaltDE", uv=2.0, yaw=yaw)
    for su0, sv0, hu, hv in (
        (0.0, -half_z - 0.18, half_x + 0.22, 0.18),
        (-half_x - 0.18, 0.0, 0.18, half_z - 0.15),
        (half_x + 0.18, 0.0, 0.18, half_z - 0.15),
    ):
        wx, wz = wt(su0, sv0)
        _ground_box(sc, wx, wz, hu, hv, y_base, y_floor + 0.52, "StoneBasaltDE", uv=1.8, yaw=yaw)
        _ground_box(sc, wx, wz, hu + 0.04, hv + 0.04, y_floor + 0.52, y_floor + 0.62, "TowerOchreLightDE", uv=1.4, yaw=yaw)

    # 6 timber posts (2 rows x 3) + knee braces
    for su in (-half_x + 0.18, 0.0, half_x - 0.18):
        for sv in (-half_z + 0.18, half_z - 0.18):
            px, pz = wt(su, sv)
            _obox(sc, px, pz, y_floor, y_top_posts, 0.115, 0.115, "TimberDarkDE", yaw=yaw, uv=1.5, top=True)
            # knee braces along u direction and gable direction
            for dir_u, dir_v in ((1.0 if su < 0.5 else -1.0, 0.0), (0.0, 1.0 if sv < 0 else -1.0)):
                bx, bz = wt(su + dir_u * 0.50, sv + dir_v * 0.50)
                _beam(sc, (px, y_top_posts - 0.62, pz), (bx, y_top_posts - 0.09, bz), 0.042, 0.045, "TimberWarmDE")
    # long walls: back full plank wall (v=-half_z+0.18) + two side half walls
    b_bot = wp(-half_x + 0.18, y_floor, -half_z + 0.18); b_bot2 = wp(half_x - 0.18, y_floor, -half_z + 0.18)
    b_top2 = wp(half_x - 0.18, y_top_posts, -half_z + 0.18); b_top = wp(-half_x + 0.18, y_top_posts, -half_z + 0.18)
    sc.mesh.add_poly_world([b_bot, b_bot2, b_top2, b_top], "TimberWarmDE", smooth=False)
    # horizontal plank grooves on back wall
    for yy in (0.72, 1.44, 2.16):
        _beam(sc, (wt(-half_x + 0.2, -half_z + 0.22)[0], y_floor + yy, wt(-half_x + 0.2, -half_z + 0.22)[1]),
              (wt(half_x - 0.2, -half_z + 0.22)[0], y_floor + yy, wt(half_x - 0.2, -half_z + 0.22)[1]),
              0.028, 0.04, "TimberDarkDE")
    # side half walls (v=+half_z open front left/right partial)
    for su in (-half_x + 0.18, half_x - 0.18):
        a0 = wp(su, y_floor, -half_z + 0.18); a1 = wp(su, y_floor, half_z - 0.18)
        a2 = wp(su, y_floor + 1.32, half_z - 0.18); a3 = wp(su, y_floor + 1.32, -half_z + 0.18)
        sc.mesh.add_poly_world([a0, a1, a2, a3], "TimberWarmDE", smooth=False)
        # top rail
        _beam(sc, (wt(su, -half_z + 0.18)[0], y_floor + 1.36, wt(su, -half_z + 0.18)[1]),
              (wt(su, half_z - 0.18)[0], y_floor + 1.36, wt(su, half_z - 0.18)[1]),
              0.055, 0.06, "TimberDarkDE")
    # front low railing between outer posts (leaving center open) + gable lattice
    for su in (-half_x + 0.18, half_x - 0.18):
        a = wt(su, half_z - 0.18)
        b = wt(su * 0.36, half_z - 0.18)
        for yr, hh in ((y_floor + 0.92, 0.045), (y_floor + 0.20, 0.035)):
            _beam(sc, (a[0], yr, a[1]), (b[0], yr, b[1]), 0.045, hh, "TimberDarkDE")
        for k in range(3):
            t = (k + 0.5) / 3.0
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            _obox(sc, px, pz, y_floor + 0.20, y_floor + 0.92, 0.032, 0.032, "TimberWarmDE", yaw=yaw, uv=1.0, top=False)

    # roof with deep overhanging eaves (1.0 m both axes)
    ov_u, ov_v = 0.98, 0.92
    y_ridge = y_floor + ridge_y_rel
    e0 = wp(half_x + ov_u, y_top_posts, half_z + ov_v); e1 = wp(half_x + ov_u, y_top_posts, -half_z - ov_v)
    e2 = wp(-half_x - ov_u, y_top_posts, -half_z - ov_v); e3 = wp(-half_x - ov_u, y_top_posts, half_z + ov_v)
    ra = wp(half_x + ov_u, y_ridge, 0.0); rb = wp(-half_x - ov_u, y_ridge, 0.0)
    sc.mesh.add_poly_world([e0, ra, rb, e3], "RoofDarkSlateDE", smooth=False)
    sc.mesh.add_poly_world([e2, rb, ra, e1], "RoofDarkSlateDE", smooth=False)
    # gables with king posts & collar ties
    for su in (+1.0, -1.0):
        a = wt(su * (half_x - 0.14), 0.0)
        _beam(sc, (a[0], y_top_posts, a[1]), (a[0], y_ridge - 0.12, a[1]), 0.085, 0.085, "TimberDarkDE", cap=True)
        for sv in (-half_z + 0.18, half_z - 0.18):
            b = wt(su * (half_x - 0.14), sv)
            _beam(sc, (b[0], y_top_posts - 0.05, b[1]), (a[0], y_ridge - 0.18, a[1]), 0.065, 0.075, "TimberWarmDE")
        # collar tie
        c1 = wt(su * (half_x - 0.14), -half_z * 0.55); c2 = wt(su * (half_x - 0.14), half_z * 0.55)
        cy = y_top_posts + (y_ridge - y_top_posts) * 0.45
        _beam(sc, (c1[0], cy, c1[1]), (c2[0], cy, c2[1]), 0.07, 0.08, "TimberDarkDE")
    # ridge cap beam
    rp0 = wt(-(half_x + ov_u + 0.06), 0.0); rp1 = wt((half_x + ov_u + 0.06), 0.0)
    _beam(sc, (rp0[0], y_ridge + 0.04, rp0[1]), (rp1[0], y_ridge + 0.04, rp1[1]), 0.09, 0.06, "TimberDarkDE", cap=True)
    # bargeboards
    for su in (+1.0, -1.0):
        for sv in (+1.0, -1.0):
            wa = wt(su * (half_x + ov_u + 0.03), sv * (half_z + ov_v))
            wr = wt(su * (half_x + ov_u + 0.03), 0.0)
            _beam(sc, (wa[0], y_top_posts - 0.07, wa[1]), (wr[0], y_ridge - 0.02, wr[1]), 0.065, 0.11, "TimberDarkDE", uv=1.4)
    # rafter tails (5 each slope)
    for su in (-0.72, -0.36, 0.0, 0.36, 0.72):
        for sv in (+1.0, -1.0):
            u_r = su * half_x
            v_in = sv * half_z * 0.15
            v_out = sv * (half_z + ov_v - 0.05)
            a = wt(u_r, v_in); b = wt(u_r, v_out)
            y1 = y_top_posts + (y_ridge - y_top_posts) * (1 - abs(v_in) / (half_z + ov_v)) - 0.08
            y2 = y_top_posts + (y_ridge - y_top_posts) * (1 - abs(v_out) / (half_z + ov_v)) - 0.08
            _beam(sc, (a[0], y1, a[1]), (b[0], y2, b[1]), 0.042, 0.062, "TimberDarkDE")
    # interior bench along back wall + small table
    for su in (-1.05, 1.05):
        bx, bz = wt(su, -half_z + 0.55)
        _obox(sc, bx, bz, y_floor, y_floor + 0.44, 0.06, 0.24, "TimberDarkDE", yaw=yaw, uv=1.2, top=True)
    _obox(sc, *wt(0.0, -half_z + 0.55), y_floor + 0.42, y_floor + 0.49, 1.45, 0.22, "TimberWarmDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    _obox(sc, *wt(0.0, -half_z + 0.30), y_floor + 0.50, y_floor + 1.00, 1.45, 0.035, "TimberWarmDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    # sign board on front gable with PIL-textured carved lettering
    mie_key = _make_mielecki_sign_tex(sc)
    sx, sz = wt(0.0, half_z + 0.06)
    sy = y_floor + 2.34
    _obox(sc, sx, sz, sy - 0.06, sy + 0.50, 1.05, 0.055, "TimberDarkDE", yaw=yaw, uv=1.4, top=True, bottom=True)
    # textured sign face on front (+v) side
    nx_f, nz_f = -s, c     # local +v direction in world
    rx_f, rz_f = c, s      # local +u along board
    ox, oz = sx + nx_f * 0.058, sz + nz_f * 0.058
    hw_s, hh_s, yc_s = 0.98, 0.22, sy + 0.19
    _add_tex_quad(sc,
                  (ox - rx_f * hw_s, yc_s - hh_s, oz - rz_f * hw_s),
                  (ox + rx_f * hw_s, yc_s - hh_s, oz + rz_f * hw_s),
                  (ox + rx_f * hw_s, yc_s + hh_s, oz + rz_f * hw_s),
                  (ox - rx_f * hw_s, yc_s + hh_s, oz - rz_f * hw_s),
                  mie_key, (nx_f, 0.0, nz_f), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # small roof vent / chimney at ridge
    vx, vz = wt(-0.9, 0.0)
    _obox(sc, vx, vz, y_ridge - 0.15, y_ridge + 0.48, 0.24, 0.24, "StoneBasaltDE", yaw=yaw, uv=1.4, top=False)
    _obox(sc, vx, vz, y_ridge + 0.48, y_ridge + 0.56, 0.33, 0.33, "PlaqueStoneDE", yaw=yaw, uv=1.2, top=True, bottom=True)
    # entrance step at front (+v)
    wx, wz = wt(0.0, half_z + 0.42)
    _ground_box(sc, wx, wz, 0.95, 0.22, y_base + 0.3, y_floor - 0.02, "StoneBasaltDE", uv=1.8, yaw=yaw)
    sc.register_collision_box(f"{sc.name}_mielecki", "structure", cx, cz, 5.0, 4.4, math.degrees(yaw), gz, 4.2)


# ------------------------------------------------------------------------------
# Trees, hedges & road furniture generators
# ------------------------------------------------------------------------------

def _in_any_box(x: float, z: float, boxes: list, pad: float = 0.0) -> bool:
    for b in boxes or []:
        if b["minX"] - pad <= x <= b["maxX"] + pad and b["minZ"] - pad <= z <= b["maxZ"] + pad:
            return True
    return False


def _bld_boxes(blds: list, extra_margin: float = 4.5) -> list:
    out = []
    for b in blds:
        xs = [p[0] for p in b.get("polygon_world", [])]
        zs = [p[1] for p in b.get("polygon_world", [])]
        if not xs:
            continue
        out.append((min(xs), max(xs), min(zs), max(zs), extra_margin))
    return out


def _clear_of_buildings(x: float, z: float, bb: list, margin_scale: float = 1.0) -> bool:
    for x0, x1, z0, z1, m in bb:
        mm = m * margin_scale
        if x0 - mm <= x <= x1 + mm and z0 - mm <= z <= z1 + mm:
            return False
    return True


def _tree_ok(sc: MapScene, x: float, z: float, bb: list, clears: list, placed: list,
             extra_excl: list, min_sep: float = 8.0, margin_scale: float = 1.0,
             bbox: list | None = None) -> bool:
    x0, x1, z0, z1 = bbox or SECTOR_BBOX
    if not (x0 + 2.5 <= x <= x1 - 2.5 and z0 + 2.5 <= z <= z1 - 2.5):
        return False
    if _in_any_box(x, z, clears, pad=0.5) or _in_any_box(x, z, extra_excl, pad=0.0):
        return False
    if sc.is_asphalt(x, z):
        return False
    for dd in (2.4, 4.2):
        for dx, dz in ((dd, 0), (-dd, 0), (0, dd), (0, -dd), (dd * 0.7, dd * 0.7), (-dd * 0.7, dd * 0.7),
                       (dd * 0.7, -dd * 0.7), (-dd * 0.7, -dd * 0.7)):
            if sc.is_asphalt(x + dx, z + dz):
                return False
    if not _clear_of_buildings(x, z, bb, margin_scale):
        return False
    for px, pz in placed:
        if (px - x) ** 2 + (pz - z) ** 2 < min_sep * min_sep:
            return False
    return True


def _plant_trees(sc: MapScene, block: str, target: int, blds: list, clears: list,
                 extra_excl: list, ring_specs: list, road_polys: list,
                 seed_base: int = 0, fill_clusters: list | None = None) -> list:
    """Deterministic tree placement: landmark/road framing first, then hillside fill."""
    placed = []
    meta = []
    sp_cycle = ["conifer", "conifer", "oak", "conifer", "linden", "conifer", "oak", "birch", "conifer", "linden"]
    bb = _bld_boxes(blds, 5.2)

    def try_add(x, z, sp=None, margin_scale=1.0, min_sep=8.0, scale_mul=1.0, force_sp=None):
        if len(placed) >= target:
            return False
        if not _tree_ok(sc, x, z, bb, clears, placed, extra_excl, min_sep=min_sep, margin_scale=margin_scale):
            return False
        idx = len(placed)
        species = force_sp or sp or sp_cycle[(idx + seed_base) % len(sp_cycle)]
        if species not in ("conifer", "oak", "linden", "birch"):
            species = "conifer"
        scale = round((0.86 + 0.045 * ((idx * 7 + seed_base) % 7)) * scale_mul, 3)
        yaw = float((idx * 47 + seed_base * 13) % 360)
        ent = sc.add_tree((x, z), species=species, scale=scale, yaw_deg=yaw)
        if isinstance(ent, dict):
            ent["species"] = species
        placed.append((x, z))
        meta.append((x, z, species))
        return True

    # 1. landmark / camera framing rings
    for spec in ring_specs:
        cx, cz = spec["center"]
        for r in spec.get("radii", []):
            n_ang = max(6, int(round(2 * math.pi * r / spec.get("arc_step", 6.5))))
            for k in range(n_ang):
                if len(placed) >= target:
                    break
                a = 2 * math.pi * k / n_ang + spec.get("phase", 0.0) + 0.05 * r
                x = cx + r * math.cos(a)
                z = cz + r * math.sin(a)
                if "x_max" in spec and x > spec["x_max"]:
                    continue
                if "x_min" in spec and x < spec["x_min"]:
                    continue
                if "z_max" in spec and z > spec["z_max"]:
                    continue
                if "z_min" in spec and z < spec["z_min"]:
                    continue
                try_add(x, z, sp=spec.get("species"), margin_scale=spec.get("margin_scale", 1.0),
                        min_sep=spec.get("min_sep", 7.2), scale_mul=spec.get("scale_mul", 1.0),
                        force_sp=spec.get("force_species"))

    # 2. road-edge corridor trees
    if len(placed) < target:
        for pts in road_polys:
            acc = 0.0
            prev = None
            for p in pts:
                if prev is not None:
                    seg = math.hypot(p[0] - prev[0], p[2] - prev[2])
                    acc += seg
                prev = p
                if acc < 9.0:
                    continue
                acc = 0.0
                # tangent
                idx_p = pts.index(p)
                if idx_p <= 0 or idx_p >= len(pts) - 1:
                    continue
                tx = pts[idx_p + 1][0] - pts[idx_p - 1][0]
                tz = pts[idx_p + 1][2] - pts[idx_p - 1][2]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = -tz / tl, tx / tl
                for side in (-1.0, 1.0):
                    if len(placed) >= target:
                        break
                    for off in (5.2, 7.8):
                        x = p[0] + nx * side * off
                        z = p[2] + nz * side * off
                        if try_add(x, z, margin_scale=0.9, min_sep=8.2, scale_mul=0.98):
                            break

    # 3. optional explicit dense fill clusters (sparse margins & ridge crests)
    for cl in fill_clusters or []:
        ccx, ccz, cr, cstep = cl["center"][0], cl["center"][1], cl["radius"], cl.get("step", 12.0)
        sp_force = cl.get("species")
        smul = cl.get("scale_mul", 1.04)
        x0c, x1c = ccx - cr, ccx + cr
        z0c, z1c = ccz - cr, ccz + cr
        ci = 0
        gy = int(z0c)
        while gy <= int(z1c):
            gx = int(x0c)
            while gx <= int(x1c):
                ci += 1
                jx = ((gx * 13 + gy * 7 + seed_base * 5) % int(max(3.0, cstep * 0.55))) - cstep * 0.275
                jz = ((gx * 7 + gy * 17 + seed_base * 9) % int(max(3.0, cstep * 0.50))) - cstep * 0.25
                x, z = float(gx) + jx, float(gy) + jz
                if (x - ccx) ** 2 + (z - ccz) ** 2 <= cr * cr:
                    try_add(x, z, margin_scale=0.95, min_sep=7.9, scale_mul=smul, force_sp=sp_force)
                gx += int(cstep)
            gy += int(cstep)

    # 4. background jittered grid fill (step 19 -> dense continuous Habichtswald canopy)
    x0, x1, z0, z1 = SECTOR_BBOX
    step = 19
    j = 0
    for gx in range(int(x0) + 10, int(x1) - 8, step):
        for gz in range(int(z0) + 10, int(z1) - 8, step):
            if len(placed) >= target:
                break
            j += 1
            jx = ((gx * 17 + gz * 7 + seed_base * 3) % 13) - 6.0
            jz = ((gx * 5 + gz * 13 + seed_base * 11) % 11) - 5.0
            try_add(float(gx) + jx, float(gz) + jz, margin_scale=0.90, min_sep=7.8, scale_mul=1.03)
    return meta


def _hedge_segment_ok(sc: MapScene, p0, p1, width: float, clears: list, bld_boxes: list,
                      placed_trees: list, slab_boxes: list, max_slope_diff: float = 0.9) -> bool:
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0) or 1.0
    nx, nz = -(z1 - z0) / L, (x1 - x0) / L
    half_w = max(0.45, width * 0.5 + 0.18)
    ys = []
    xs_vals = []
    foot_pts = []
    for i in range(9):
        t = i / 8.0
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        if not (SECTOR_BBOX[0] + 2.0 <= x <= SECTOR_BBOX[1] - 2.0 and SECTOR_BBOX[2] + 2.0 <= z <= SECTOR_BBOX[3] - 2.0):
            return False
        if _in_any_box(x, z, clears, pad=0.3) or _in_any_box(x, z, slab_boxes, pad=0.4):
            return False
        for lat in (-half_w, 0.0, half_w):
            qx, qz = x + nx * lat, z + nz * lat
            if sc.is_asphalt(qx, qz):
                return False
            foot_pts.append((qx, qz))
        for xb0, xb1, zb0, zb1, m in bld_boxes:
            if xb0 - 2.2 <= x <= xb1 + 2.2 and zb0 - 2.2 <= z <= zb1 + 2.2:
                return False
        for tx, tz in placed_trees:
            if (tx - x) ** 2 + (tz - z) ** 2 < 2.8 * 2.8:
                return False
        ys.append(sc.ground_y(x, z))
    if max(ys) - min(ys) > max_slope_diff:
        return False
    fx0 = min(p[0] for p in foot_pts); fx1 = max(p[0] for p in foot_pts)
    fz0 = min(p[1] for p in foot_pts); fz1 = max(p[1] for p in foot_pts)
    span = max(fx1 - fx0, fz1 - fz0)
    # Audit gap uses AABB corners (fsb_min). Check full footprint ground span so wild shrubs
    # stay within the grounded / hedge-leaf exemption envelope (span<=3.5 m & gap<=2.4 m).
    g_all = [sc.ground_y(px, pz) for px, pz in foot_pts]
    g_all += [sc.ground_y(fx0, fz0), sc.ground_y(fx0, fz1), sc.ground_y(fx1, fz0), sc.ground_y(fx1, fz1)]
    g_span = max(g_all) - min(g_all)
    if max_slope_diff <= 1.00:
        if g_span > 0.55:
            return False
        cross_max = 0.75
    else:
        if span <= 3.15:
            if g_span > 1.30:
                return False
        elif g_span > 0.55:
            return False
        cross_max = 1.15
    for i in range(0, 9, 2):
        t = i / 8.0
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        ya = sc.ground_y(x + nx * half_w, z + nz * half_w)
        yb = sc.ground_y(x - nx * half_w, z - nz * half_w)
        if abs(ya - yb) > cross_max:
            return False
    return True


def _add_hedges(sc: MapScene, curated: list, clears: list, blds: list, trees: list,
                slab_boxes: list, target: int, seed0: int, bounds: tuple,
                prefer_styles: tuple = ("privet_trimmed", "wild_shrub_slope")) -> int:
    bb = _bld_boxes(blds, 2.0)
    added = []
    count = 0

    def attempt(p0, p1, kind, h, w):
        nonlocal count
        max_diff = 0.95 if kind == "privet_trimmed" else 2.35
        if not _hedge_segment_ok(sc, p0, p1, w, clears, bb, trees, slab_boxes, max_slope_diff=max_diff):
            return False
        mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
        for m0, m1 in added:
            if math.hypot(m0[0] - mid[0], m0[1] - mid[1]) < 10.0:
                return False
        try:
            sc.add_hedge([p0, p1], height=h, width=w, style=kind, seed=seed0 + count)
        except Exception as e:
            print(f"[KS-093] hedge warn: {e}")
            return False
        added.append((mid, kind))
        count += 1
        return True

    # curated first
    for p0, p1, kind, h, w in curated:
        if count >= target:
            break
        attempt(p0, p1, kind, h, w)

    # auto scan steep terrace pockets (wild shrubs allowed on steeper banks)
    if count < target:
        x0, z0, x1, z1 = bounds
        step = 5
        for gx in range(int(x0) + 8, int(x1) - 8, step):
            for gz in range(int(z0) + 8, int(z1) - 8, step):
                if count >= target:
                    break
                for k, ang in enumerate((0.0, 0.55, 1.05, 1.6, 2.1, 2.65, -0.5, -1.0)):
                    if count >= target:
                        break
                    placed_one = False
                    for L in (2.25 + ((gx + gz) % 3) * 0.18,
                              5.9 + ((gx + gz + k * 3) % 4) * 0.55):
                        ca, sa = math.cos(ang), math.sin(ang)
                        px0, pz0 = float(gx), float(gz)
                        px1, pz1 = px0 + L * ca, pz0 + L * sa
                        # prefer slope-tolerant wild shrubs on Habichtswald banks (2/3 of candidates)
                        wild = ((gx // step + gz // step + k) % 3 != 0)
                        kind = "wild_shrub_slope" if wild else "privet_trimmed"
                        h = 1.15 + 0.28 * ((gx + gz) % 4) if wild else 0.95 + 0.12 * ((gx + gz) % 3)
                        w = 1.05 if wild else 0.82
                        if attempt((px0, pz0), (px1, pz1), kind, h, w):
                            placed_one = True
                            break
                    if placed_one:
                        break
    return count


def _load_roads(block: str) -> list:
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fsb_sector.json")
        data = json.load(open(p, "r", encoding="utf-8"))
        rows = data.get("roads", [])
    except Exception:
        return []
    out = []
    for r in rows:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        inside = False
        for q in pts:
            if SECTOR_BBOX[0] <= q[0] <= SECTOR_BBOX[1] and SECTOR_BBOX[2] <= q[2] <= SECTOR_BBOX[3]:
                inside = True
                break
        if not inside:
            continue
        if block == "elf" and not any(-840 <= q[0] <= -410 and -8820 <= q[2] <= -8230 for q in pts):
            continue
        if block == "south" and not any(-840 <= q[0] <= 220 and q[2] < -8780 for q in pts):
            continue
        if block == "ne" and not any((-850 <= q[0] <= 220) and q[2] >= -8820 for q in pts):
            continue
        out.append([(float(q[0]), float(q[1]), float(q[2])) for q in pts])
    return out


def _road_furniture(sc: MapScene, roads: list, blds: list, clears: list, slab_boxes: list,
                    used_fx_fz: list, start_idx: int = 0, spacing: float = 26.0,
                    lamp_spacing: float = 46.0, max_props: int = 18, max_lamps: int = 10):
    props = 0
    lamps = 0
    last_lamp = None
    k = start_idx
    for pts in roads:
        acc_p = spacing * 0.45
        acc_l = lamp_spacing * 0.55
        prev = None
        for ii, p in enumerate(pts):
            if prev is not None:
                seg = math.hypot(p[0] - prev[0], p[2] - prev[2])
                acc_p += seg
                acc_l += seg
            prev = p
            if ii == 0 or ii >= len(pts) - 1:
                continue
            tx = pts[ii + 1][0] - pts[ii - 1][0]
            tz = pts[ii + 1][2] - pts[ii - 1][2]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl

            def find_spot(off_lo, off_hi):
                for side in (1.0, -1.0):
                    for off in (off_lo, (off_lo + off_hi) * 0.5, off_hi, off_lo - 1.0):
                        x = p[0] + nx * side * off
                        z = p[2] + nz * side * off
                        if not (SECTOR_BBOX[0] + 3.0 <= x <= SECTOR_BBOX[1] - 3.0 and SECTOR_BBOX[2] + 3.0 <= z <= SECTOR_BBOX[3] - 3.0):
                            continue
                        if _in_any_box(x, z, clears, pad=0.0) or _in_any_box(x, z, slab_boxes, pad=1.0):
                            continue
                        if not _is_safe(sc, x, z, blds, min_bld=9.0, pad_asph=2.0):
                            continue
                        if any((x - ux0) ** 2 + (z - uz0) ** 2 < 11.0 * 11.0 for ux0, uz0 in used_fx_fz):
                            continue
                        return x, z
                return None

            if acc_l >= lamp_spacing and lamps < max_lamps:
                spot = find_spot(2.8, 5.2)
                if spot is not None:
                    acc_l = 0.0
                    used_fx_fz.append(spot)
                    _add_forest_lamp(sc, spot[0], spot[1], height=5.4 + 0.4 * (lamps % 2))
                    lamps += 1

            if acc_p >= spacing and props < max_props:
                spot = find_spot(2.8, 5.0)
                if spot is not None:
                    acc_p = 0.0
                    used_fx_fz.append(spot)
                    fx, fz = spot
                    yaw = math.radians(float((k * 43 + start_idx * 17) % 360))
                    by = _footprint_gmin(sc, fx, fz, 1.0) - 0.06
                    kind = (k + start_idx) % 4
                    if kind == 0:
                        _add_wood_bench(sc, fx, fz, by, by - 0.55, yaw, length=1.72)
                    elif kind == 1:
                        _add_trail_post(sc, fx, fz, yaw, panels=((k) % 6, (k + 1) % 6))
                    elif kind == 2:
                        _add_road_bollard(sc, fx, fz, yaw)
                    else:
                        _add_planter_shrub(sc, fx, fz, yaw)
                    props += 1
                    k += 1
    return props, lamps


# ------------------------------------------------------------------------------
# Block: Elfbuchen ridge (Waldhotel + Aussichtsturm + camera cafe terrace)
# ------------------------------------------------------------------------------

def _add_camera_cafe_terrace(sc: MapScene):
    """Stepped stone cafe terrace descending ESE from commons_02 camera with green parasols
    framing left/right edges (open central vista slot to the stone tower & sky), rattan lounge
    chairs, tables with tableware, menu board, benches, low parapets, steps & stone balustrade."""
    frame = (C02_X, C02_Z, C02_YAW)
    ux, uz = C02_UX, C02_UZ
    yaw_u = C02_YAW
    yaw_v = C02_YAW + math.pi / 2.0

    bays = [
        # (u_center, hx, hz)
        (0.90, 1.75, 2.95),
        (5.60, 1.68, 2.85),
        (10.15, 1.62, 2.75),
        (14.60, 1.56, 2.65),
        (18.90, 1.48, 2.45),
    ]
    bay_info = []
    for bi, (uc, hu, hv) in enumerate(bays):
        wxc, wzc = _rot(frame[0], frame[1], frame[2], uc, 0.0)
        res = _add_paved_pad(sc, wxc, wzc, hu, hv, frame[2], top_mat="TerracePaverDE",
                             rim_mat="StoneBasaltDE", rim_w=0.16, skirt=1.5, margin=0.10, check_asph=True)
        if res is None:
            yt = sc.ground_y(wxc, wzc) + 0.30
            ym = yt - 1.2
        else:
            yt, ym = res
        bay_info.append((uc, hu, hv, wxc, wzc, yt, ym))
        # bright decorative limestone paver runner strips along terrace centerline for sunlight contrast
        for su in (-hu * 0.55, 0.0, hu * 0.55):
            px, pz = _rot(frame[0], frame[1], frame[2], uc + su, 0.0)
            _ground_box(sc, px, pz, 0.22, hv - 0.28, yt - 0.025, yt + 0.022, "TerracePaverLightDE", uv=1.8, yaw=frame[2])

    # wide stone steps between bays
    for i in range(len(bays) - 1):
        uc0, hu0, hv0, _, _, yt0, _ = bay_info[i]
        uc1, hu1, hv1, _, _, yt1, _ = bay_info[i + 1]
        gap_start = uc0 + hu0 + 0.17
        gap_run = (uc1 - hu1 - 0.17) - gap_start
        if gap_run > 0.4 and yt0 > yt1 + 0.15:
            _add_gap_steps(sc, frame, gap_start, gap_run, min(2.0 * hv0, 2.0 * hv1) - 0.5, yt0, yt1, n_steps=4)

    # low stone side parapets on bays 1..4 (Cycle 8: brighter sunlit limestone cap)
    for i in range(1, len(bay_info)):
        uc, hu, hv, wxc, wzc, yt, ym = bay_info[i]
        for sv in (-1.0, 1.0):
            wx, wz = _rot(frame[0], frame[1], frame[2], uc, sv * (hv + 0.16))
            _ground_box(sc, wx, wz, hu + 0.16, 0.11, ym - 0.5, yt + 0.46, "StoneBasaltDE", uv=1.8, yaw=frame[2])
            _ground_box(sc, wx, wz, hu + 0.18, 0.145, yt + 0.46, yt + 0.53, "TerracePaverLightDE", uv=1.4, yaw=frame[2])

    # Cycle 4: stone limestone perimeter balustrade along the valley (-v) side of bays 1..3
    for i in (1, 2, 3):
        uc, hu, hv, wxc, wzc, yt, ym = bay_info[i]
        pa = _rot(frame[0], frame[1], frame[2], uc - hu + 0.18, -(hv - 0.30))
        pb = _rot(frame[0], frame[1], frame[2], uc + hu - 0.18, -(hv - 0.30))
        _add_stone_balustrade_line(sc, pa, pb, yt + 0.02, h=0.86, skirt=0.5)

    # Cycle 8: sunlit terracotta geranium window-box planters along bay1 & bay2 balustrades
    # and bay1 valley-side parapet (low profile below parasol eaves, clear of tower vista slot)
    uc1_p, hu1_p, hv1_p, _, _, yt1_p, _ = bay_info[1]
    uc2_p, hu2_p, hv2_p, _, _, yt2_p, _ = bay_info[2]
    for (su_p, vv_p, base_p, ln_p, bmat, bmat2) in (
        (uc1_p - 0.62, -(hv1_p - 0.30), yt1_p + 0.96, 0.94, "BloomRedDE", "BloomPinkDE"),
        (uc1_p + 0.78, -(hv1_p - 0.30), yt1_p + 0.96, 0.94, "BloomPinkDE", "BloomRedDE"),
        (uc1_p + 0.28, +(hv1_p + 0.16), yt1_p + 0.53, 0.96, "BloomRedDE", "BloomPinkDE"),
        (uc2_p - 0.55, -(hv2_p - 0.30), yt2_p + 0.96, 0.94, "BloomRedDE", "BloomPinkDE"),
        (uc2_p + 0.55, -(hv2_p - 0.30), yt2_p + 0.96, 0.94, "BloomPinkDE", "BloomRedDE"),
    ):
        px_p, pz_p = _rot(frame[0], frame[1], frame[2], su_p, vv_p)
        _add_terrace_planter(sc, px_p, pz_p, base_p, yaw_u, length=ln_p, bloom_mat=bmat, bloom_mat2=bmat2)

    # Cycle 11: slim yellow-diamond trail waymark post on bay2 east parapet at ridge-trail exit
    # (visible at right midground in sv_commons_02; clear of vista tower slot & panoramic board)
    wm_x, wm_z = _rot(frame[0], frame[1], frame[2], uc2_p + 0.35, +(hv2_p + 0.16))
    _add_waymark_post(sc, wm_x, wm_z, yaw=yaw_u, base_y=yt2_p + 0.51, height=1.18, style="yellow_diamond")

    # end stone viewing balustrade + iron rail on bay 4
    uc4, hu4, hv4, wx4, wz4, yt4, _ = bay_info[-1]
    u_end = uc4 + hu4 - 0.16
    for k in range(13):
        fv = -1.0 + 2.0 * k / 12.0
        v = fv * (hv4 - 0.18)
        wx, wz = _rot(frame[0], frame[1], frame[2], u_end, v)
        if k % 4 == 0:
            _obox(sc, wx, wz, yt4, yt4 + 1.06, 0.05, 0.05, "MetalGalvDE", yaw=0.0, uv=1.0, top=True)
        else:
            _obox(sc, wx, wz, yt4, yt4 + 0.98, 0.022, 0.022, "MetalGalvDE", yaw=0.0, uv=1.0, top=False)
    a = _rot(frame[0], frame[1], frame[2], u_end, -(hv4 - 0.18))
    b = _rot(frame[0], frame[1], frame[2], u_end, +(hv4 - 0.18))
    _beam(sc, (a[0], yt4 + 1.02, a[1]), (b[0], yt4 + 1.02, b[1]), 0.045, 0.035, "TimberDarkDE", cap=True)
    _beam(sc, (a[0], yt4 + 0.52, a[1]), (b[0], yt4 + 0.52, b[1]), 0.028, 0.022, "MetalGalvDE")

    def anchor_fn(wx, wz, top_y):
        return min(sc.ground_y(wx, wz) - 0.40, top_y - 1.75)

    yt0 = bay_info[0][5]
    yt1 = bay_info[1][5]
    yt2 = bay_info[2][5]
    yt3 = bay_info[3][5]
    yt4b = bay_info[4][5]

    # Cycle 4: wide café bay 0 at camera: parasols moved to ±2.15 v with smaller radius 1.14
    # so the foreground frames green parasols while opening a clean sky/tower vista slot at center.
    # Cycle 5: trim bay0/bay1/bay2 duplicate rattan chairs slightly (still 9+ visible lounge chairs) to keep GLB budget lean.
    for vv in (+2.18, -2.18):
        _add_cafe_set(sc, frame, 2.25, vv, yt0, anchor_fn, yaw_u, yaw_v, n_chairs=1, scale_r=1.14)
    # café tableware on bay0 tables (just inside the pergola line)
    for vv in (+1.55, -1.55):
        tx, tz = _rot(frame[0], frame[1], frame[2], 1.62, vv)
        _add_cafe_table(sc, tx, tz, yt0, anchor_fn(tx, tz, yt0))
        _add_tableware(sc, tx, tz, yt0 + 0.72, yaw=0.4)
        c1x, c1z = _rot(frame[0], frame[1], frame[2], 1.00, vv)
        _add_rattan_chair(sc, c1x, c1z, yt0, anchor_fn(c1x, c1z, yt0), yaw_u + math.pi)
    # bay1: paired parasols at ±1.52 v, r=1.28 -> inner edges leave clear center vista corridor (px 590..690)
    _add_cafe_set(sc, frame, 5.45, +1.52, yt1, anchor_fn, yaw_u, yaw_v, n_chairs=2, scale_r=1.28)
    _add_cafe_set(sc, frame, 5.65, -1.52, yt1, anchor_fn, yaw_u, yaw_v, n_chairs=1, scale_r=1.28)
    # bay2: paired parasols at ±1.50 v, r=1.24
    _add_cafe_set(sc, frame, 9.95, +1.50, yt2, anchor_fn, yaw_u, yaw_v, n_chairs=2, scale_r=1.24)
    _add_cafe_set(sc, frame, 10.25, -1.50, yt2, anchor_fn, yaw_u, yaw_v, n_chairs=1, scale_r=1.24)
    # tableware on bay1/2 center-line tables
    for (tu, tv, tyt) in ((4.88, +1.52, yt1), (5.08, -1.52, yt1), (9.38, +1.50, yt2)):
        tx, tz = _rot(frame[0], frame[1], frame[2], tu, tv)
        _add_tableware(sc, tx, tz, tyt + 0.72, yaw=0.8 * tu)
    # Cycle 6: bay2 already has 3 rattan chairs (2 from parasol set + 1 lounge); kept lean for GLB headroom
    # bay3 parasol + benches facing valley
    _add_cafe_set(sc, frame, 14.05, -1.45, yt3, anchor_fn, yaw_u, yaw_v, n_chairs=1, scale_r=1.18, parasol_segs=6)
    for vv in (+1.10, +0.10):
        wx, wz = _rot(frame[0], frame[1], frame[2], 14.55, vv)
        _add_wood_bench(sc, wx, wz, yt3, anchor_fn(wx, wz, yt3), yaw_u, length=1.65)
    # bay4 bench + menu board + lanterns on bay rims
    wx, wz = _rot(frame[0], frame[1], frame[2], 18.85, 0.0)
    _add_wood_bench(sc, wx, wz, yt4b, anchor_fn(wx, wz, yt4b), yaw_u, length=1.75)
    # rustic café menu board on bay1 edge facing arrival path (+v edge)
    mx_e, mz_e = _rot(frame[0], frame[1], frame[2], 3.85, +(bay_info[1][2] - 0.42))
    _add_menu_board(sc, mx_e, mz_e, yaw_u + math.pi / 2.0, top_y=yt1 + 0.02, anchor_y=yt1 - 0.85)
    for (bu, bv, byt) in ((0.25, -2.75, yt0), (7.90, +2.52, yt2), (13.15, -2.38, yt3)):
        wx, wz = _rot(frame[0], frame[1], frame[2], bu, bv)
        _add_terrace_lantern(sc, wx, wz, byt + 0.03, anchor_fn(wx, wz, byt + 0.03), h=2.15)

    slab_boxes = []
    for uc, hu, hv, wxc, wzc, yt, ym in bay_info:
        xs, zs = [], []
        for du, dv in ((-hu - 0.5, -hv - 0.5), (hu + 0.5, -hv - 0.5), (hu + 0.5, hv + 0.5), (-hu - 0.5, hv + 0.5)):
            qx, qz = _rot(wxc, wzc, frame[2], du, dv)
            xs.append(qx); zs.append(qz)
        slab_boxes.append({"minX": min(xs), "maxX": max(xs), "minZ": min(zs), "maxZ": max(zs)})
    return slab_boxes


def _emit_compact_windows_local(sc: MapScene, bh, fk: str, floors: int, bays: int):
    """Cycle 6: compact 2-quad framed THA7 windows (proud white frame border + crisp night-glow
    glass pane) on a BuildingHandle face. Omits the third horizontal sill quad of
    kbk._emit_compact_facade_windows, reclaiming ~40 KiB of GLB headroom while preserving the
    4-sided framed fenestration look."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u: float, y: float, out_d: float) -> tuple[float, float, float]:
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)

    for fl in range(floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            sc.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y1 + 0.06, 0.025),
                pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                "WhiteFrameDE", uv_scale=2.0,
            )
            sc.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.042),
                pt_l(u1, y0, 0.042),
                pt_l(u1, y1, 0.042),
                pt_l(u0, y1, 0.042),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )


def _add_compact_lod2(sc: MapScene, b: dict, mb: list, idx: int, wall_mat: str, roof_mat: str,
                      height_m: float | None = None, balcony: bool = False):
    """Lightweight 4-sided gable building (same footprint/height as kbk.add_lod2_building) using
    6-tri compact framed THA7 windows on all 4 faces to leave GLB budget for hero upgrades."""
    corners_raw, _metrics = kbk.oriented_rect_from_poly(b["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(sc, corners_raw, mb, margin_m=0.8)
    if corners is None:
        return None
    h_total = float(height_m or b.get("height_m") or 10.0)
    b["height_m"] = h_total
    roof_allowance = 2.6
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(6, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = str(b.get("id") or f"b_{idx}").replace("/", "_")[-14:]
    bh = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof="gable", roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    faces = list(bh.faces.keys())
    longest_face = max(faces, key=lambda fk: bh.faces[fk]["L"]) if faces else None
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        is_prim = (fk == longest_face)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
        _emit_compact_windows_local(sc, bh, fk, floors=min(floors, 6), bays=bays)
    if balcony and longest_face:
        fr = bh.faces[longest_face]
        L = float(fr["L"])
        n_bay = max(2, min(5, int(round(L / 4.2))))
        for b_idx in range(1, n_bay):
            bu = L * b_idx / n_bay
            cx_b = fr["p0"][0] + fr["ux"] * bu + fr["nx"] * 0.62
            cz_b = fr["p0"][1] + fr["uz"] * bu + fr["nz"] * 0.62
            yaw_b = math.atan2(-fr["nz"], fr["nx"])   # local x faces outward
            for fl in (1, 2):
                if fl >= floors:
                    continue
                yb = bh.plinth_top_y + fl * bh.floor_h
                _obox(sc, cx_b, cz_b, yb - 0.11, yb, 0.72, 1.48, "TimberDarkDE", yaw=yaw_b, uv=1.6, top=True, bottom=True)
                # front timber balustrade rail + 3 balusters on outer edge
                ox, oz = cx_b + fr["nx"] * 0.68, cz_b + fr["nz"] * 0.68
                tx, tz = fr["ux"], fr["uz"]
                a = (ox - tx * 1.40, yb + 0.92, oz - tz * 1.40)
                b2 = (ox + tx * 1.40, yb + 0.92, oz + tz * 1.40)
                _beam(sc, a, b2, 0.045, 0.035, "TimberWarmDE")
                for su in (-1.25, 0.0, 1.25):
                    bx_p, bz_p = ox + tx * su, oz + tz * su
                    _obox(sc, bx_p, bz_p, yb, yb + 0.92, 0.030, 0.030, "TimberWarmDE", yaw=yaw_b, uv=1.0, top=False)
    return bh


def build_block_elfbuchen(blds: list):
    cx0, cz0 = -625.0, -8525.0
    mb = [-820.0, -430.0, -8800.0, -8250.0]
    sc = MapScene(name="ks093_elfbuchen_hero", tiles=ALL_TILES, anchor_xz=(cx0, cz0), radius=385.0, mask_bounds=mb)
    _register_forest_mats(sc)

    # 1. Waldhotel Elfbuchen + annexes + carport + Aussichtsturm
    added = 0
    for idx, b in enumerate(blds):
        nm = str(b.get("name") or "")
        bid = str(b.get("id") or "")
        bx, bz = float(b["cx"]), float(b["cz"])
        if "Waldhotel" in nm:
            b["height_m"] = 14.96
            bh = _add_compact_lod2(
                sc, b, mb, idx=idx,
                wall_mat="plaster_cream_de", roof_mat="roof_slate_de",
                height_m=14.96, balcony=True,
            )
            if bh is not None:
                added += 1
                gz = sc.ground_y(bx, bz)
                # roof ridge finial + capped tall chimneys with pots (yaw follows ridge of main block)
                for k, (du, dv) in enumerate(((-4.8, 0.0), (4.2, 0.0), (0.2, 1.2))):
                    chx = bx + du - dv * 0.32
                    chz = bz + dv * 0.95
                    ch_gy = sc.ground_y(chx, chz)
                    _wbox(sc, chx - 0.50, chx + 0.50, chz - 0.50, chz + 0.50,
                          ch_gy + 12.2, ch_gy + 15.6, "StoneBasaltDE", uv=1.8, skip_bottom=True)
                    _wbox(sc, chx - 0.62, chx + 0.62, chz - 0.62, chz + 0.62,
                          ch_gy + 15.6, ch_gy + 15.78, "PlaqueStoneDE", uv=1.4, skip_bottom=True)
                    if k < 2:
                        for pp in (-0.22, 0.22):
                            _add_cyl(sc, chx + pp, chz, ch_gy + 15.78, ch_gy + 16.16, 0.13, "TerracottaPotDE", segs=6, cap_top=True)
                # dark timber eaves fascia & gable bargeboards on main hotel block
                _wbox(sc, bx - 13.6, bx + 13.6, bz - 7.4, bz - 6.9, gz + 11.5, gz + 12.35, "TimberDarkDE", uv=1.8, skip_bottom=True)
                _wbox(sc, bx - 13.6, bx + 13.6, bz + 6.9, bz + 7.4, gz + 11.5, gz + 12.35, "TimberDarkDE", uv=1.8, skip_bottom=True)
        elif "Aussichtsturm" in nm:
            _add_elfbuchen_tower(sc, bx, bz, tag="tower")
            # Cycle 3: stone vista tower along ESE cafe-terrace sightline (rises unmistakably above lowered parasols)
            vx_t, vz_t = -577.7, -8515.4
            _add_elfbuchen_tower(sc, vx_t, vz_t, tag="vista_tower")
            vpad_res = _add_paved_pad(sc, vx_t, vz_t + 4.55, 3.95, 2.85, 0.0, top_mat="TerracePaverDE",
                                      rim_mat="StoneBasaltDE", rim_w=0.14, skirt=1.2, margin=0.06, check_asph=True)
            sc._vista_pad_top_y = vpad_res[0] if vpad_res is not None else (sc.ground_y(vx_t, vz_t + 4.55) + 0.12)
            added += 1
        elif "carport" in str(b.get("building_type") or "").lower() or "z5pl" in bid:
            b["height_m"] = 3.4
            _add_carport(sc, bx, bz, 5.8, 3.6, 2.65, yaw=0.26)
            added += 1
        else:
            h = 7.06 if "z5pj" in bid else 5.35
            b["height_m"] = h
            bh = _add_compact_lod2(
                sc, b, mb, idx=idx,
                wall_mat="plaster_warm_de", roof_mat="roof_slate_de",
                height_m=h,
            )
            if bh is not None:
                added += 1

    slab_boxes = []
    # 2. Camera cafe terrace bays along commons_02 view corridor
    cafe_boxes = _add_camera_cafe_terrace(sc)
    slab_boxes.extend(cafe_boxes)

    # 3. Hotel north terrace + cafe sets (between hotel & tower)
    yaw_h = -0.3173
    hx_t, hz_t = -613.63, -8608.94
    res = _add_paved_pad(sc, hx_t, hz_t, 11.0, 2.85, yaw_h, top_mat="TerracePaverDE",
                         rim_mat="StoneBasaltDE", rim_w=0.16, skirt=1.4, margin=0.09, check_asph=True)
    if res is not None:
        yt, ym = res
        hframe = (hx_t, hz_t, yaw_h)
        # terrace frame: local x along facade, local v: +v toward building, -v outward/north
        yaw_hu = yaw_h
        yaw_hv = yaw_h + math.pi / 2.0

        def hanchor(wx, wz, top_y):
            return min(sc.ground_y(wx, wz) - 0.40, top_y - 1.75)

        for uu, nc in ((-6.8, 2), (0.0, 3), (6.8, 2)):
            _add_cafe_set(sc, hframe, uu, -0.80, yt, hanchor, yaw_hu, yaw_hv, n_chairs=nc, scale_r=1.55, parasol_segs=6)
            # Cycle 4: rustic cafe tableware on hotel terrace tables
            tx, tz = _rot(hframe[0], hframe[1], hframe[2], uu - 0.62, -0.80)
            _add_tableware(sc, tx, tz, yt + 0.72, yaw=0.3 + uu)
        # Cycle 4: chalkboard menu board & trailhead map kiosk beside hotel terrace entrance
        for (mu, mv, myaw, kind) in ((-8.9, -1.55, yaw_hu, "menu"), (8.9, -1.55, yaw_hu + math.pi, "menu")):
            mx_b, mz_b = _rot(hframe[0], hframe[1], hframe[2], mu, mv)
            _add_menu_board(sc, mx_b, mz_b, myaw, top_y=yt + 0.02, anchor_y=yt - 0.85)
        for uu in (-3.4, 3.4):
            wx, wz = _rot(hframe[0], hframe[1], hframe[2], uu, -2.15)
            _add_wood_bench(sc, wx, wz, yt, hanchor(wx, wz, yt), yaw_hu, length=1.75)
        for uu in (-10.2, 10.2):
            wx, wz = _rot(hframe[0], hframe[1], hframe[2], uu, -1.9)
            _add_terrace_lantern(sc, wx, wz, yt + 0.03, hanchor(wx, wz, yt + 0.03), h=2.25)
        # stone retaining wall along outer (north) edge leaving central opening for tower path
        for uu in (-8.5, -4.2, 4.2, 8.5):
            wx, wz = _rot(hframe[0], hframe[1], hframe[2], uu, -(2.85 + 0.28))
            _add_retaining_wall(sc, wx, wz, 2.10, 0.19, yaw_h, ytop=yt + 0.10, skirt=1.1, coping=True)
        # steps down at center opening toward tower
        for si in range(3):
            vv = -(2.85 + 0.35 + si * 0.38)
            wx, wz = _rot(hframe[0], hframe[1], hframe[2], 0.0, vv)
            _ground_box(sc, wx, wz, 1.20, 0.19, ym - 0.6, yt - 0.04 - si * 0.17, "StoneBasaltDE", uv=1.8, yaw=yaw_h)
        # bounding slab exclusion box
        pts = []
        for du, dv in ((-11.4, -3.3), (11.4, -3.3), (11.4, 3.3), (-11.4, 3.3)):
            qx, qz = _rot(hx_t, hz_t, yaw_h, du, dv)
            pts.append((qx, qz))
        slab_boxes.append({"minX": min(p[0] for p in pts), "maxX": max(p[0] for p in pts),
                           "minZ": min(p[1] for p in pts), "maxZ": max(p[1] for p in pts)})

    # 4. Tower forecourt apron (south side of tower, toward hotel)
    ap_res = _add_paved_pad(sc, -604.90, -8618.60, 5.2, 4.5, 0.0, top_mat="TerracePaverDE",
                            rim_mat="StoneBasaltDE", rim_w=0.16, skirt=1.3, margin=0.08, check_asph=True)
    if ap_res is not None:
        yt_a, ym_a = ap_res
        def a_anchor(wx, wz, top_y):
            return min(sc.ground_y(wx, wz) - 0.4, top_y - 1.6)
        for (bx0, bz0, yawb) in ((-610.0, -8621.8, -math.pi / 2), (-599.8, -8621.8, math.pi / 2)):
            bgy = _footprint_gmin(sc, bx0, bz0, 1.0) - 0.12
            _add_wood_bench(sc, bx0, bz0, bgy + 0.09, bgy - 1.0, yawb, length=1.7)
        _add_forest_sign(sc, -599.2, -8616.3, math.radians(200.0), code="Z205")
        _add_terrace_lantern(sc, -608.9, -8615.3, yt_a + 0.03, a_anchor(-608.9, -8615.3, yt_a + 0.03), h=2.2)
        _add_hotel_sign(sc, -598.9, -8611.8, math.radians(120.0))
    slab_boxes.append({"minX": -610.6, "maxX": -599.2, "minZ": -8623.6, "maxZ": -8613.6})
    # west portal landing pad
    wp_res = _add_paved_pad(sc, -610.1, -8625.5, 1.55, 1.55, 0.0, top_mat="TerracePaverDE",
                            rim_mat="StoneBasaltDE", rim_w=0.14, skirt=1.0, margin=0.05, check_asph=True)
    slab_boxes.append({"minX": -612.0, "maxX": -608.3, "minZ": -8627.4, "maxZ": -8623.6})
    # stepping path from hotel terrace opening to tower apron
    path_pts = [(-613.2, -8612.4), (-611.2, -8614.0), (-609.2, -8615.6), (-607.2, -8617.2)]
    for (px, pz) in path_pts:
        gy = sc.ground_y(px, pz)
        if not sc.is_asphalt(px, pz):
            _ground_box(sc, px, pz, 1.05, 0.72, gy - 0.9, gy + 0.10, "TerracePaverDE", uv=1.8, yaw=0.65)

    # 5. Gravel parking clearing with bay lines, wheel stops, retaining wall & signage
    pad_pick = None
    for (pcx, pcz, pyaw) in ((-651.0, -8601.5, -0.35), (-652.0, -8603.0, -0.25), (-648.5, -8600.5, -0.42),
                             (-654.0, -8604.5, -0.20), (-646.0, -8600.0, -0.45)):
        # strict asphalt check with margin
        bad = False
        for du in (-5.6, -2.8, 0.0, 2.8, 5.6):
            for dv in (-3.6, -1.8, 0.0, 1.8, 3.6):
                qx, qz = _rot(pcx, pcz, pyaw, du, dv)
                if sc.is_asphalt(qx, qz):
                    bad = True
                    break
            if bad:
                break
        if not bad:
            r = _add_paved_pad(sc, pcx, pcz, 5.0, 3.0, pyaw, top_mat="TerraceGravelDE",
                               rim_mat="StoneBasaltDE", rim_w=0.18, skirt=1.4, margin=0.08, check_asph=True)
            if r is not None:
                pad_pick = (pcx, pcz, pyaw, r[0], r[1])
                break
    if pad_pick is not None:
        pcx, pcz, pyaw, ptop, pmin = pad_pick
        # stone retaining wall along downhill (local -x) edge
        for vv in (-1.55, 1.55):
            wx, wz = _rot(pcx, pcz, pyaw, -(5.0 + 0.18 + 0.24), vv)
            _add_retaining_wall(sc, wx, wz, 0.19, 1.50, pyaw, ytop=ptop + 0.28, skirt=1.2, coping=True)
        # parking bay divider lines & end lines
        for vv in (-1.0, 1.0):
            wx, wz = _rot(pcx, pcz, pyaw, 0.25, vv)
            _ground_box(sc, wx, wz, 2.15, 0.055, ptop - 0.03, ptop + 0.02, "PlaqueStoneDE", uv=1.0, yaw=pyaw)
        wx, wz = _rot(pcx, pcz, pyaw, -1.85, 0.0)
        _ground_box(sc, wx, wz, 0.055, 3.0, ptop - 0.03, ptop + 0.02, "PlaqueStoneDE", uv=1.0, yaw=pyaw)
        # stone wheel stops in each bay
        for vv in (-2.0, 0.0, 2.0):
            wx, wz = _rot(pcx, pcz, pyaw, 2.05, vv)
            _ground_box(sc, wx, wz, 0.15, 0.82, ptop, ptop + 0.13, "PlaqueStoneDE", uv=1.2, yaw=pyaw)
        # parking signs at drive-side edge
        for vv in (-2.55, 2.55):
            sx, sz = _rot(pcx, pcz, pyaw, 5.0 + 0.65, vv)
            if not sc.is_asphalt(sx, sz) and sc.is_asphalt(sx + 0, sz + 0) is False:
                _add_parking_sign(sc, sx, sz, pyaw + (0.0 if vv < 0 else math.pi))
        slab_boxes.append({"minX": -662.0, "maxX": -640.0, "minZ": -8609.5, "maxZ": -8595.5})

    # 6. Hotel / drive signage & roadside props along hotel access roads
    for (fx, fz, yaw_s) in ((-592.6, -8589.2, 115.0), (-605.2, -8568.2, 30.0), (-641.0, -8579.0, 140.0)):
        if _is_safe(sc, fx, fz, blds, min_bld=7.0, pad_asph=2.2):
            if (fx, fz) == (-592.6, -8589.2):
                _add_hotel_sign(sc, fx, fz, math.radians(yaw_s))
            else:
                _add_forest_sign(sc, fx, fz, math.radians(yaw_s), code="Z205")

    # 7. Roadside props + lamps via road network
    roads = _load_roads("elf")
    used = [(C02_X, C02_Z)]
    # also reserve terrace bays as no-prop zones
    for sb in slab_boxes:
        used.append((0.5 * (sb["minX"] + sb["maxX"]), 0.5 * (sb["minZ"] + sb["maxZ"])))
    prop_n, lamp_n = _road_furniture(sc, roads, blds, CLEAR_ELF, slab_boxes, used, start_idx=3,
                                     spacing=22.0, lamp_spacing=40.0, max_props=26, max_lamps=10)
    # a few explicit hotel drive trail posts / bollards & planters near parking clearing
    extra_props = 0
    for i, (fx, fz) in enumerate(((-664.0, -8597.5), (-640.0, -8606.5), (-659.0, -8608.0), (-636.0, -8597.0),
                                  (-630.0, -8580.0), (-568.0, -8564.0))):
        if not _is_safe(sc, fx, fz, blds, min_bld=6.5, pad_asph=2.2):
            continue
        if any((fx - ux0) ** 2 + (fz - uz0) ** 2 < 9.0 * 9.0 for ux0, uz0 in used):
            continue
        used.append((fx, fz))
        by = _footprint_gmin(sc, fx, fz, 1.0) - 0.06
        yaw = float((i * 47) % 360)
        yaw_r = math.radians(yaw)
        if i % 3 == 0:
            _add_planter_shrub(sc, fx, fz, yaw_r)
        elif i % 3 == 1:
            _add_road_bollard(sc, fx, fz, yaw_r)
        elif i % 3 == 2:
            _add_wood_bench(sc, fx, fz, by, by - 0.55, yaw_r, length=1.7)
        else:
            _add_trail_post(sc, fx, fz, yaw_r, panels=(0, 5))
        extra_props += 1
    # explicit drive lamps
    lamp_extra = 0
    for (lx, lz) in ((-607.0, -8564.0), (-627.0, -8561.5), (-648.0, -8580.0), (-662.0, -8581.5), (-597.5, -8586.0)):
        if sc.is_asphalt(lx, lz):
            continue
        if any((lx - ux0) ** 2 + (lz - uz0) ** 2 < 12.0 * 12.0 for ux0, uz0 in used):
            continue
        used.append((lx, lz))
        _add_forest_lamp(sc, lx, lz, height=5.5)
        lamp_extra += 1

    # 8. Native trees: framing rings + road edges + hillside fill -> ~150 trees on Elfbuchen block
    ring_specs = [
        {"center": (-609.9, -8592.9), "radii": [19.5, 25.5, 32.0, 40.0], "arc_step": 6.4, "phase": 0.2},
        {"center": (-604.9, -8625.5), "radii": [19.0, 25.0, 31.5, 39.0], "arc_step": 6.2, "phase": 0.8, "force_species": "conifer"},
        {"center": (-569.0, -8535.0), "radii": [16.0, 21.5, 27.5], "arc_step": 6.0, "phase": 0.3},
        {"center": (-560.0, -8488.0), "radii": [12.5, 19.0, 26.0], "arc_step": 5.8, "phase": 0.6},
        {"center": (-535.0, -8495.0), "radii": [15.0, 22.0, 30.0], "arc_step": 6.2, "phase": 0.1},
        {"center": (-664.0, -8578.0), "radii": [14.0, 21.0, 29.0], "arc_step": 6.2, "phase": 0.4},
        # ridge crest framing ring around vista tower
        {"center": (-577.7, -8515.4), "radii": [11.0, 16.0, 22.0, 29.0], "arc_step": 5.6, "phase": 0.9, "force_species": "conifer"},
    ]
    fill_clusters = [
        {"center": (-755.0, -8520.0), "radius": 95.0, "step": 11.0},
        {"center": (-760.0, -8660.0), "radius": 90.0, "step": 11.0},
        {"center": (-748.0, -8400.0), "radius": 85.0, "step": 11.5, "species": "conifer"},
        {"center": (-470.0, -8710.0), "radius": 85.0, "step": 11.0},
        {"center": (-510.0, -8380.0), "radius": 80.0, "step": 12.0},
        # Cycle 4: fill remaining bare pockets in central-west / northern ridge flanks
        {"center": (-650.0, -8400.0), "radius": 80.0, "step": 11.5},
        {"center": (-730.0, -8360.0), "radius": 85.0, "step": 11.5, "species": "conifer"},
        {"center": (-500.0, -8620.0), "radius": 75.0, "step": 11.5},
        {"center": (-600.0, -8745.0), "radius": 75.0, "step": 11.5},
        {"center": (-720.0, -8730.0), "radius": 80.0, "step": 11.5},
    ]
    extra_excl = list(CLEAR_ELF) + slab_boxes
    trees = _plant_trees(sc, "elf", 175, blds, CLEAR_ELF, extra_excl, ring_specs, roads, seed_base=0,
                         fill_clusters=fill_clusters)

    # 9. Organic hedges / steep wild-shrub clusters around hotel clearing, terraces & vista slopes
    tree_xz = [(t[0], t[1]) for t in trees]
    curated = [
        ((-624.0, -8597.0), (-624.5, -8604.0), "privet_trimmed", 1.10, 0.78),
        ((-660.0, -8611.0), (-654.0, -8613.0), "wild_shrub_slope", 1.20, 0.95),
        ((-641.0, -8613.0), (-635.0, -8612.0), "wild_shrub_slope", 1.15, 0.92),
        ((-598.0, -8636.0), (-592.0, -8635.0), "wild_shrub_slope", 1.25, 0.95),
        ((-669.0, -8589.0), (-667.5, -8594.5), "privet_trimmed", 1.00, 0.76),
        ((-588.0, -8508.0), (-582.5, -8506.0), "wild_shrub_slope", 1.18, 0.95),
        ((-594.0, -8522.0), (-589.5, -8519.0), "wild_shrub_slope", 1.12, 0.92),
        ((-632.0, -8558.0), (-628.0, -8561.0), "wild_shrub_slope", 1.15, 0.95),
        ((-614.0, -8638.0), (-609.0, -8637.0), "wild_shrub_slope", 1.22, 0.95),
    ]
    hedge_n = _add_hedges(sc, curated, CLEAR_ELF, blds, tree_xz, slab_boxes, target=9,
                          seed0=93, bounds=(-705.0, -8640.0, -515.0, -8450.0))

    # 10. Cycle 4 Habichtswald trailhead & ridge realism:
    #   Weathered timber trail-map shelter kiosk at parking clearing, boulders, picnic tables,
    #   split-rail guardrails along steep ridge drops, footbridge across drainage swale & signage.
    c4_kiosks = 0
    # a) trail-map kiosk at Waldhotel gravel parking clearing edge (facing east toward drive)
    _add_trail_kiosk(sc, -642.0, -8608.2, math.radians(78.0), panels=(0, 4))
    c4_kiosks += 1
    # b) moss-capped basalt trailside boulders framing the ridge paths & clearing edges
    for (bx, bz, br, bh, byaw) in (
        (-646.8, -8605.2, 0.74, 0.64, 0.5), (-638.2, -8608.9, 0.65, 0.56, 1.7),
        (-634.4, -8581.2, 0.70, 0.60, 2.4), (-630.8, -8577.4, 0.58, 0.50, 0.9),
        (-591.6, -8506.8, 0.76, 0.66, 1.2), (-586.4, -8509.4, 0.62, 0.54, 2.8),
        (-579.4, -8504.2, 0.70, 0.60, 0.3), (-600.4, -8612.0, 0.66, 0.56, 1.9),
        (-612.4, -8619.4, 0.58, 0.48, 2.2), (-661.8, -8596.4, 0.72, 0.62, 1.1),
    ):
        if not sc.is_asphalt(bx, bz) and not _in_any_box(bx, bz, slab_boxes, pad=0.2):
            _add_moss_boulder(sc, bx, bz, br, bh, byaw)
    # Cycle 5: dedicated carved timber/slate panoramic trail-map & interpretive vista board on the
    # Elfbuchen lookout pad (-575.7, -8509.9) facing WNW toward the camera terrace & valley.
    _add_vista_pano_board(sc, -575.7, -8509.9, math.radians(128.0),
                          pad_top_y=getattr(sc, "_vista_pad_top_y", None))
    # extra moss-capped boulders framing the vista pad perimeter (off pad, verified clear of asphalt)
    for (bx, bz, br, bh, byaw) in (
        (-583.6, -8509.8, 0.72, 0.62, 0.7), (-583.0, -8515.0, 0.66, 0.56, 2.3),
        (-572.6, -8512.8, 0.62, 0.52, 1.5),
    ):
        if not sc.is_asphalt(bx, bz) and not _in_any_box(bx, bz, slab_boxes, pad=0.2):
            _add_moss_boulder(sc, bx, bz, br, bh, byaw)
    # c) rustic forest picnic table-bench sets at safe flat spots (parking clearing, vista pad, ridge clearings)
    for (px, pz, pyaw) in ((-644.0, -8604.0, 0.35), (-655.0, -8604.0, 0.55), (-583.2, -8513.2, 1.15)):
        if not sc.is_asphalt(px, pz) and _is_safe(sc, px, pz, blds, min_bld=6.0, pad_asph=2.4):
            _add_picnic_table(sc, px, pz, pyaw)
    # d) split-rail timber guardrails along steep road drop edges (proven on shoulder: 0.55 m outside asphalt, 0 road hits)
    gr_segs = [
        ((-738.9, -8588.8), (-764.2, -8582.5)),   # road18 western ridge shoulder drop (1.0-1.1m)
        ((-777.8, -8579.2), (-808.2, -8567.1)),   # road18 ridge drop (1.0-1.3m)
    ]
    for (pa, pb) in gr_segs:
        _add_split_rail_guardrail(sc, pa, pb, post_step=2.2, rail_h=0.94)
    # e) weathered timber footbridge across the forest drainage swale draining ESE valley (off road)
    _add_footbridge(sc, -574.7, -8377.5, math.radians(82.0), span=4.8, width=1.45)
    # f) trail signposts & directional posts around the kiosk & vista pad
    for (fx, fz, yd, panels) in ((-639.6, -8607.6, 80.0, (0, 5)), (-644.6, -8609.0, 255.0, (1, 4)),
                                 (-572.4, -8507.2, 350.0, (1, 5))):
        if not sc.is_asphalt(fx, fz) and _is_safe(sc, fx, fz, blds, min_bld=5.0, pad_asph=1.8):
            _add_trail_post(sc, fx, fz, math.radians(yd), panels=panels)

    glb = os.path.join(ksh.ASSETS_DIR, "landmarks", "ks093_elfbuchen_hero.glb")
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
    if ok:
        patch_glb_emissive(glb, {"LanternWarmGlowDE": (2.6, 1.85, 0.72)})
    print(f"[KS-093] elfbuchen: blds={added}/{len(blds)}, kiosks={c4_kiosks}, props={prop_n + extra_props}, lamps={lamp_n + lamp_extra}, "
          f"hedges={hedge_n}, trees={len(trees)}, ok={ok}")
    if isinstance(rep, dict):
        print(f"  size_mib={rep.get('size_mib')}, tris={rep.get('tris')}, road_hits={rep.get('road_hits')}, lev={rep.get('max_levitation_m')}")
    return {"scene": sc, "id": "ks093_elfbuchen_hero", "name": "KS-093 Bergpark Elfbuchen Ridge & Aussichtsturm",
            "glb": glb, "report": rep, "extra_masks": [{"minX": -819.5, "maxX": -430.5, "minZ": -8799.5, "maxZ": -8250.5}]}


# ------------------------------------------------------------------------------
# Block: South forest (Silberborn cabins, Mielecki-Huette, oct pavilion, SW hut)
# ------------------------------------------------------------------------------

def build_block_south(blds: list):
    cx0, cz0 = -310.0, -9075.0
    mb = [-820.0, 200.0, -9350.0, -8800.0]
    sc = MapScene(name="ks093_south_forest", tiles=ALL_TILES, anchor_xz=(cx0, cz0), radius=615.0, mask_bounds=mb)
    _register_forest_mats(sc)

    added = 0
    idx_no = 0
    for idx, b in enumerate(blds):
        nm = str(b.get("name") or "")
        bid = str(b.get("id") or "")
        bx, bz = float(b["cx"]), float(b["cz"])
        if "Mielecki" in nm:
            _add_mielecki_huette(sc, bx, bz)
            added += 1
            continue
        if "1000249100" in bid:
            _add_oct_pavilion(sc, bx, bz)
            added += 1
            continue
        xs = [p[0] for p in b["polygon_world"]]
        zs = [p[1] for p in b["polygon_world"]]
        hx = max(1.75, min(4.1, 0.42 * (max(xs) - min(xs))))
        hz = max(1.75, min(4.1, 0.42 * (max(zs) - min(zs))))
        idx_no += 1
        is_silberborn = ("754318136" in bid or any(f"7543181{n}" in bid for n in ("37", "40", "41", "42", "43", "44", "45")))
        if is_silberborn:
            wall = "TimberWarmDE" if idx % 3 != 0 else "TimberDarkDE"
            roof = "RoofSunlitSlateDE" if idx % 3 == 0 else "roof_clay_de"
            gable = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
            sh = "ShutterGreenDE" if idx % 2 == 0 else "ShutterRedDE"
            _add_forest_hut(sc, bx, bz, hx, hz, 2.95 if idx % 2 == 0 else 3.30,
                            yaw=float(((idx * 37) % 60) - 30) * math.pi / 180.0,
                            wall_mat=wall, roof_mat=roof, roof_h=1.78, shutter_mat=sh,
                            gable_mat=gable)
            b["height_m"] = 5.4
            added += 1
        else:
            _add_forest_hut(sc, bx, bz, hx, hz, 3.05, yaw=0.22,
                            wall_mat="TimberWarmDE" if idx % 2 == 0 else "TimberDarkDE",
                            roof_mat="RoofSunlitSlateDE" if idx % 2 == 0 else "roof_clay_de",
                            roof_h=1.85, shutter_mat="ShutterGreenDE",
                            gable_mat="plaster_warm_de" if idx % 2 == 0 else "TimberWarmDE")
            b["height_m"] = 5.5
            added += 1

    slab_boxes = []
    roads = _load_roads("south")
    used = []
    prop_n, lamp_n = _road_furniture(sc, roads, blds, CLEAR_SOUTH, slab_boxes, used, start_idx=5,
                                     spacing=21.0, lamp_spacing=40.0, max_props=30, max_lamps=14)
    # explicit trailhead posts, benches, bollards & planters near Silberborn cluster & Mielecki-Huette
    extra_props = 0
    for i, (fx, fz) in enumerate(((-252.0, -9102.0), (-238.0, -9128.0), (-160.0, -9140.0), (-140.0, -9163.0),
                                  (-118.0, -9144.0), (-90.0, -9163.0), (-282.0, -9122.0),
                                  (-518.0, -8924.0), (-534.0, -8946.0), (-744.0, -9322.0), (6.0, -9318.0))):
        if not _is_safe(sc, fx, fz, blds, min_bld=6.0, pad_asph=2.0):
            continue
        if any((fx - ux0) ** 2 + (fz - uz0) ** 2 < 8.5 * 8.5 for ux0, uz0 in used):
            continue
        used.append((fx, fz))
        by = _footprint_gmin(sc, fx, fz, 1.0) - 0.06
        yaw = float((i * 41 + 17) % 360)
        yaw_r = math.radians(yaw)
        if i % 4 == 0:
            _add_wood_bench(sc, fx, fz, by, by - 0.55, yaw_r, length=1.72)
        elif i % 4 == 1:
            _add_trail_post(sc, fx, fz, yaw_r, panels=(2, 3 if i % 2 else 4))
        elif i % 4 == 2:
            _add_road_bollard(sc, fx, fz, yaw_r)
        else:
            _add_planter_shrub(sc, fx, fz, yaw_r)
        extra_props += 1
    lamp_extra = 0
    for (lx, lz) in ((-262.0, -9098.0), (-170.0, -9138.0), (-128.0, -9175.0), (-525.0, -8918.0),
                     (-752.0, -9314.0), (12.0, -9314.0)):
        if sc.is_asphalt(lx, lz):
            continue
        if any((lx - ux0) ** 2 + (lz - uz0) ** 2 < 10.0 * 10.0 for ux0, uz0 in used):
            continue
        used.append((lx, lz))
        _add_forest_lamp(sc, lx, lz, height=5.3)
        lamp_extra += 1

    # Cycle 4: Habichtswald Silberborn trailhead & forest realism
    # a) weathered trail-map shelter kiosks at Silberborn west/east cabin approaches & Mielecki trailhead
    _add_trail_kiosk(sc, -238.0, -9119.0, math.radians(18.0), panels=(2, 3))
    _add_trail_kiosk(sc, -148.0, -9183.0, math.radians(24.0), panels=(2, 4))
    _add_trail_kiosk(sc, -530.0, -8943.0, math.radians(205.0), panels=(3, 4))
    # b) moss-capped basalt trailside boulders around cabins, shelters & trail edges
    for (bx, bz, br, bh, byaw) in (
        (-267.4, -9114.6, 0.72, 0.62, 0.6), (-261.8, -9121.2, 0.62, 0.54, 1.8),
        (-250.4, -9118.8, 0.58, 0.50, 2.5), (-230.4, -9124.6, 0.66, 0.56, 0.9),
        (-145.6, -9155.2, 0.68, 0.58, 1.4), (-106.0, -9189.4, 0.60, 0.50, 2.1),
        (-77.8, -9177.8, 0.64, 0.54, 0.4), (-523.4, -8943.6, 0.66, 0.56, 1.6),
        (-528.6, -8929.8, 0.72, 0.62, 2.7), (-782.0, -9326.4, 0.68, 0.58, 1.1),
        (14.2, -9323.4, 0.62, 0.52, 2.0),
    ):
        if not sc.is_asphalt(bx, bz) and _is_safe(sc, bx, bz, blds, min_bld=4.4, pad_asph=1.5):
            _add_moss_boulder(sc, bx, bz, br, bh, byaw)
    # c) rustic forest picnic table-bench sets at Silberborn, oct pavilion & south ridge
    for (px, pz, pyaw) in ((-258.0, -9110.0, 0.5), (-112.0, -9192.4, -0.4),
                           (12.0, -9322.0, 0.2), (-300.0, -8786.0, 1.2)):
        if not sc.is_asphalt(px, pz) and _is_safe(sc, px, pz, blds, min_bld=4.8, pad_asph=1.8):
            _add_picnic_table(sc, px, pz, pyaw)
    # d) split-rail timber guardrails along steep south-forest road drops (road4 shoulder drop, road8/10 ridge edges)
    for (pa, pb) in (
        ((-413.7, -8882.4), (-423.4, -8889.8)),   # road4 steep outer shoulder drop (1.25m)
        ((-428.3, -8883.5), (-430.0, -8892.5)),   # road4 outer shoulder drop
        ((-376.0, -9060.0), (-380.0, -9090.0)),   # road10 ridge shoulder
        ((-376.0, -9180.0), (-379.0, -9215.0)),   # road10 ridge shoulder
        # Cycle 5: 2 additional verified >=1.0 m ridge-drop runs along road04 shoulder
        ((-470.7, -8908.7), (-494.0, -8909.6)),   # road04 mid-ridge drop 1.40-1.70 m
        ((-517.9, -8909.3), (-523.7, -8930.0)),   # road04 Mielecki approach drop 1.36-1.75 m
    ):
        _add_split_rail_guardrail(sc, pa, pb, post_step=2.3, rail_h=0.94)
    # e) weathered timber footbridges across forest drainage swales (south footway & SW path)
    _add_footbridge(sc, -61.0, -9267.2, math.radians(44.0), span=4.6, width=1.42)
    _add_footbridge(sc, -557.7, -9309.6, math.radians(103.0), span=4.6, width=1.42)

    # Cycle 5: Silberborn forest cabin enrichment — warm porch/post lanterns, flat stone
    # stepping-stone paths from cabins 136/142/140, and 2 covered firewood racks.
    for (lx, lz, lh) in ((-240.2, -9120.4, 1.95), (-130.0, -9164.0, 1.95), (-531.5, -8941.0, 1.90)):
        if not sc.is_asphalt(lx, lz):
            lg = _footprint_gmin(sc, lx, lz, 0.45)
            _add_terrace_lantern(sc, lx, lz, lg + 0.03, lg - 0.60, h=lh)
    # stepping stones: cabin 136 porch -> Silberborn trail kiosk lane
    _add_stepping_stones(sc, [
        (-240.64, -9115.74, 0.34, 0.27, 0.25),
        (-239.92, -9115.42, 0.33, 0.26, -0.15),
        (-239.18, -9115.68, 0.36, 0.28, 0.42),
        (-238.42, -9116.02, 0.32, 0.26, 0.10),
        (-237.64, -9116.18, 0.35, 0.27, -0.30),
        (-236.92, -9116.38, 0.33, 0.26, 0.32),
        (-236.16, -9116.56, 0.30, 0.24, 0.05),
        (-235.28, -9116.86, 0.31, 0.25, 0.40),
    ])
    # stepping stones: cabin 142 porch -> cabin lane
    _add_stepping_stones(sc, [
        (-222.97, -9122.51, 0.34, 0.27, 0.42),
        (-222.30, -9122.98, 0.32, 0.25, 0.10),
        (-221.68, -9123.58, 0.35, 0.27, 0.25),
        (-221.02, -9124.22, 0.33, 0.26, -0.18),
        (-220.34, -9124.86, 0.34, 0.26, 0.40),
    ])
    # stepping stones: cabin 140 porch -> east meadow trail
    _add_stepping_stones(sc, [
        (-142.06, -9149.66, 0.34, 0.27, 0.40),
        (-141.46, -9149.18, 0.32, 0.25, 0.15),
        (-140.78, -9149.04, 0.35, 0.27, -0.10),
        (-140.02, -9149.06, 0.33, 0.26, 0.30),
        (-139.26, -9149.10, 0.34, 0.26, -0.22),
    ])
    # covered stacked firewood racks beside cabins 136 & 140 (clear of building boxes & asphalt)
    _add_firewood_rack(sc, -247.87, -9112.65, math.radians(7.0), length=1.65)
    _add_firewood_rack(sc, -149.68, -9148.79, math.radians(21.0), length=1.65)

    # Native trees: dense rings around cabins cluster, Mielecki, oct, SW hut + roads + hillside fill
    ring_specs = [
        {"center": (-178.0, -9142.0), "radii": [15.5, 21.0, 27.0, 34.0, 41.0], "arc_step": 6.0, "phase": 0.15},
        {"center": (-526.0, -8936.4), "radii": [9.5, 14.5, 20.5, 28.0], "arc_step": 5.6, "phase": 0.4, "min_sep": 6.8},
        {"center": (18.1, -9328.3), "radii": [9.5, 15.0, 21.0, 28.0], "arc_step": 5.6, "phase": 0.3, "min_sep": 6.8},
        {"center": (-784.1, -9330.2), "radii": [10.0, 16.0, 23.0, 31.0], "arc_step": 5.8, "phase": 0.5, "min_sep": 6.8},
        {"center": (-250.0, -8900.0), "radii": [18.0, 26.0], "arc_step": 6.4, "phase": 0.1},
    ]
    fill_clusters = [
        {"center": (-755.0, -9250.0), "radius": 95.0, "step": 11.0},
        {"center": (-770.0, -9100.0), "radius": 95.0, "step": 11.0},
        {"center": (-765.0, -8950.0), "radius": 100.0, "step": 11.0, "species": "conifer"},
        {"center": (-660.0, -9040.0), "radius": 95.0, "step": 11.5},
        {"center": (-430.0, -9150.0), "radius": 80.0, "step": 12.0},
        {"center": (-560.0, -9280.0), "radius": 85.0, "step": 11.5},
        # Cycle 4: fill remaining bare pockets in central-west & southern ridge
        {"center": (-560.0, -9180.0), "radius": 85.0, "step": 11.5, "species": "conifer"},
        {"center": (-180.0, -9280.0), "radius": 75.0, "step": 11.5},
        {"center": (-60.0, -9140.0), "radius": 70.0, "step": 12.0},
        {"center": (40.0, -9020.0), "radius": 75.0, "step": 12.0},
    ]
    extra_excl = list(CLEAR_SOUTH) + slab_boxes
    trees = _plant_trees(sc, "south", 205, blds, CLEAR_SOUTH, extra_excl, ring_specs, roads, seed_base=11,
                         fill_clusters=fill_clusters)

    tree_xz = [(t[0], t[1]) for t in trees]
    # Cycle 11: trailside Habichtswald waymark posts + wildlife/forest info plaques around Silberborn,
    # Mielecki, oct pavilion, SW hut & south ridge trail (filtered safe off asphalt/buildings/trees)
    c11_waymarks = 0
    for (fx, fz, w_yaw, w_style) in (
        (-244.5, -9129.0, math.radians(35.0), "habichtswald"),
        (-150.0, -9178.0, math.radians(15.0), "habichtswald"),
        (-521.0, -8947.5, math.radians(205.0), "yellow_diamond"),
        (16.5, -9315.5, math.radians(250.0), "habichtswald"),
        (-787.5, -9318.0, math.radians(80.0), "yellow_diamond"),
        (-316.0, -9092.0, math.radians(120.0), "habichtswald"),
        (-462.0, -8915.0, math.radians(190.0), "yellow_diamond"),
    ):
        if c11_waymarks >= 6:
            break
        if sc.is_asphalt(fx, fz) or not _is_safe(sc, fx, fz, blds, min_bld=4.6, pad_asph=2.0):
            continue
        if any((fx - ux0) ** 2 + (fz - uz0) ** 2 < 4.2 * 4.2 for ux0, uz0 in used):
            continue
        if any((fx - tx) ** 2 + (fz - tz) ** 2 < 2.6 * 2.6 for tx, tz in tree_xz):
            continue
        used.append((fx, fz))
        _add_waymark_post(sc, fx, fz, yaw=w_yaw, height=1.62, style=w_style)
        c11_waymarks += 1
    c11_plaques = 0
    for (px, pz, p_yaw) in ((-254.5, -9113.5, math.radians(28.0)),
                            (-527.0, -8925.5, math.radians(195.0)),
                            (-514.0, -8933.0, math.radians(180.0))):
        if c11_plaques >= 2:
            break
        if sc.is_asphalt(px, pz) or not _is_safe(sc, px, pz, blds, min_bld=4.8, pad_asph=2.0):
            continue
        if any((px - ux0) ** 2 + (pz - uz0) ** 2 < 4.5 * 4.5 for ux0, uz0 in used):
            continue
        if any((px - tx) ** 2 + (pz - tz) ** 2 < 2.8 * 2.8 for tx, tz in tree_xz):
            continue
        used.append((px, pz))
        _add_wildlife_plaque(sc, px, pz, yaw=p_yaw)
        c11_plaques += 1
    curated = [
        ((-276.0, -9100.0), (-270.0, -9094.0), "wild_shrub_slope", 1.20, 0.95),
        ((-231.0, -9105.0), (-225.0, -9101.0), "wild_shrub_slope", 1.15, 0.92),
        ((-155.0, -9138.0), (-149.0, -9134.0), "wild_shrub_slope", 1.20, 0.95),
        ((-96.0, -9178.0), (-90.0, -9175.0), "wild_shrub_slope", 1.18, 0.92),
        ((-534.0, -8946.0), (-528.0, -8949.0), "wild_shrub_slope", 1.15, 0.95),
        ((10.0, -9320.0), (15.0, -9318.5), "wild_shrub_slope", 1.22, 0.95),
        ((-794.0, -9320.0), (-788.5, -9316.5), "wild_shrub_slope", 1.18, 0.92),
        ((-260.0, -9118.0), (-254.0, -9122.0), "wild_shrub_slope", 1.20, 0.95),
        ((-175.0, -9155.0), (-170.0, -9160.0), "wild_shrub_slope", 1.18, 0.92),
        ((-115.0, -9168.0), (-120.0, -9173.0), "wild_shrub_slope", 1.16, 0.92),
    ]
    hedge_n = _add_hedges(sc, curated, CLEAR_SOUTH, blds, tree_xz, slab_boxes, target=10,
                          seed0=193, bounds=(-815.0, -9340.0, 190.0, -8815.0))

    glb = os.path.join(ksh.ASSETS_DIR, "landmarks", "ks093_south_forest.glb")
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
    if ok:
        patch_glb_emissive(glb, {"LanternWarmGlowDE": (2.6, 1.85, 0.72)})
    print(f"[KS-093] south: blds={added}/{len(blds)}, props={prop_n + extra_props}, lamps={lamp_n + lamp_extra}, "
          f"c11_wm={c11_waymarks}, c11_plq={c11_plaques}, hedges={hedge_n}, trees={len(trees)}, ok={ok}")
    if isinstance(rep, dict):
        print(f"  size_mib={rep.get('size_mib')}, tris={rep.get('tris')}, road_hits={rep.get('road_hits')}, lev={rep.get('max_levitation_m')}")
    return {"scene": sc, "id": "ks093_south_forest", "name": "KS-093 Habichtswald Silberborn & Mielecki-Huette Forest",
            "glb": glb, "report": rep, "extra_masks": [{"minX": -819.5, "maxX": 199.5, "minZ": -9349.5, "maxZ": -8800.5}]}


# ------------------------------------------------------------------------------
# Block: Northeast ridge (19 m lattice lookout tower + trail clearing)
# ------------------------------------------------------------------------------

def build_block_ne(blds: list):
    cx0, cz0 = -115.0, -8075.0
    mb = [-430.0, 200.0, -8800.0, -7350.0]
    sc = MapScene(name="ks093_northeast_ridge", tiles=ALL_TILES, anchor_xz=(cx0, cz0), radius=825.0, mask_bounds=mb)
    _register_forest_mats(sc)

    added = 0
    tower_cx, tower_cz = 212.1, -7486.2
    _add_lookout_tower(sc, tower_cx, tower_cz, h=19.0)
    added += 1
    for idx, b in enumerate(blds):
        bx, bz = float(b["cx"]), float(b["cz"])
        if abs(bx - tower_cx) < 10.0 and abs(bz - tower_cz) < 10.0:
            b["height_m"] = 19.23
        # any other building (if present) keep untouched/omitted as Cycle 1

    slab_boxes = [{"minX": 194.0, "maxX": 236.0, "minZ": -7508.0, "maxZ": -7466.0}]
    roads = _load_roads("ne")
    used = [(tower_cx, tower_cz)]
    prop_n, lamp_n = _road_furniture(sc, roads, blds, CLEAR_NE, slab_boxes, used, start_idx=1,
                                     spacing=21.0, lamp_spacing=42.0, max_props=28, max_lamps=12)
    # trail clearing signposts, timber benches, bollards & planters around lookout tower (west/south approach)
    extra_props = 0
    for i, (fx, fz, yaw_d) in enumerate(((197.4, -7491.0, 95.0), (198.2, -7481.8, 80.0),
                                         (195.6, -7486.4, 70.0), (196.4, -7494.2, 110.0),
                                         (192.8, -7482.5, 65.0), (199.2, -7487.8, 100.0))):
        if not _is_safe(sc, fx, fz, blds, min_bld=7.0, pad_asph=2.0):
            continue
        if any((fx - ux0) ** 2 + (fz - uz0) ** 2 < 6.5 * 6.5 for ux0, uz0 in used):
            continue
        used.append((fx, fz))
        by = _footprint_gmin(sc, fx, fz, 1.0) - 0.06
        yaw_r = math.radians(yaw_d)
        if i in (0, 1):
            _add_trail_post(sc, fx, fz, yaw_r, panels=(1, 4))
        elif i in (2, 5):
            _add_wood_bench(sc, fx, fz, by, by - 0.55, yaw_r, length=1.72)
        elif i == 3:
            _add_planter_shrub(sc, fx, fz, yaw_r)
        else:
            _add_road_bollard(sc, fx, fz, yaw_r)
        extra_props += 1
    lamp_extra = 0
    for (lx, lz) in ((196.0, -7483.5), (199.0, -7496.0)):
        if not sc.is_asphalt(lx, lz) and not any((lx - ux0) ** 2 + (lz - uz0) ** 2 < 8.0 * 8.0 for ux0, uz0 in used):
            used.append((lx, lz))
            _add_forest_lamp(sc, lx, lz, height=5.4)
            lamp_extra += 1

    # Cycle 4: NE ridge trailhead & lookout realism
    # a) weathered timber trail-map shelter kiosk at flat lookout approach west of tower (off asphalt)
    _add_trail_kiosk(sc, 172.0, -7492.0, math.radians(265.0), panels=(1, 4))
    # b) moss-capped basalt trailside boulders around lookout clearing & steep road edges
    for (bx, bz, br, bh, byaw) in (
        (168.2, -7496.4, 0.72, 0.62, 0.5), (168.8, -7488.2, 0.64, 0.56, 1.9),
        (176.4, -7498.2, 0.60, 0.52, 2.6), (194.8, -7477.6, 0.66, 0.58, 1.2),
        (17.6, -7798.8, 0.70, 0.60, 0.4), (-40.0, -7935.0, 0.68, 0.58, 1.6),
        (-230.0, -8205.0, 0.64, 0.54, 2.2), (140.0, -8060.0, 0.62, 0.54, 0.9),
    ):
        if not sc.is_asphalt(bx, bz) and _is_safe(sc, bx, bz, blds, min_bld=5.0, pad_asph=1.5):
            _add_moss_boulder(sc, bx, bz, br, bh, byaw)
    # c) rustic picnic table-bench sets at NE lookout clearing & road pull-off
    for (px, pz, pyaw) in ((174.0, -7499.0, 1.35), (160.0, -7708.0, 0.7)):
        if not sc.is_asphalt(px, pz) and _is_safe(sc, px, pz, blds, min_bld=4.5, pad_asph=2.0):
            _add_picnic_table(sc, px, pz, pyaw)
    # d) split-rail timber guardrails along steep NE ridge drops (road3 & road0 proven shoulders)
    for (pa, pb) in (
        ((2.8, -7785.0), (9.0, -7793.3)),
        ((10.1, -7795.0), (18.4, -7806.4)),
        ((56.04, -7857.6), (63.08, -7865.61)),
        # Cycle 5: additional road03 ridge crest run (verified drop 1.12-1.64 m, 0 road hits)
        ((-98.2, -7633.2), (-82.5, -7657.0)),
    ):
        _add_split_rail_guardrail(sc, pa, pb, post_step=2.25, rail_h=0.94)
    # e) weathered timber footbridge across the Habichtswald stream swale below NE road
    _add_footbridge(sc, -85.0, -7567.5, math.radians(110.0), span=4.8, width=1.45)
    # f) extra trail signposts around the NE kiosk & picnic clearing
    for (fx, fz, yd, panels) in ((187.2, -7491.6, 245.0, (1, 5)), (192.2, -7502.0, 280.0, (0, 4))):
        if not sc.is_asphalt(fx, fz) and _is_safe(sc, fx, fz, blds, min_bld=4.5, pad_asph=1.6):
            _add_trail_post(sc, fx, fz, math.radians(yd), panels=panels)

    # Dense conifer ring framing the lookout tower (western half inside sector bbox x <= 198.6)
    # Cycle 5: prioritized multi-species far-NE canopy rings (x > 80, z < -8000) fill the dense
    # Habichtswald forest cover matching DOP20 while keeping all clearTrees vistas crisp.
    ring_specs = [
        # Cycle 7: prioritized bounded seam-band canopy fill in x[-430,-200], z>-8000 (0 -> 80+ trees;
        # 4 rings at arc_step 6.6 -> ~110-135 seam trees so far-NE & near-tower rings are never cut off)
        {"center": (-396.0, -7530.0), "radii": [11.0, 19.0, 27.0, 35.0], "arc_step": 6.6, "phase": 0.20,
         "min_sep": 7.0, "x_min": -426.0, "x_max": -206.0, "z_min": -7990.0, "z_max": -7364.0, "scale_mul": 1.03},
        {"center": (-352.0, -7670.0), "radii": [11.0, 19.0, 27.0, 35.0], "arc_step": 6.6, "phase": 0.55,
         "min_sep": 7.0, "x_min": -426.0, "x_max": -206.0, "z_min": -7990.0, "z_max": -7364.0, "scale_mul": 1.03},
        {"center": (-326.0, -7850.0), "radii": [10.0, 18.0, 26.0, 34.0], "arc_step": 6.6, "phase": 0.35,
         "min_sep": 7.0, "x_min": -426.0, "x_max": -206.0, "z_min": -7990.0, "z_max": -7364.0, "scale_mul": 1.03},
        {"center": (-268.0, -7490.0), "radii": [11.0, 19.0, 27.0, 35.0], "arc_step": 6.6, "phase": 0.80,
         "min_sep": 7.0, "x_min": -426.0, "x_max": -206.0, "z_min": -7990.0, "z_max": -7364.0, "scale_mul": 1.03},
        # Cycle 6: prioritized near-tower NE canopy fill in previously empty x>150, z>-8000 pockets
        # (z -8000..-7580 band between tower clearing & south road; 0 trees inside CLEAR_NE, >=7.0 m sep)
        {"center": (172.0, -7600.0), "radii": [7.0, 12.5, 18.0], "arc_step": 5.4, "phase": 0.25,
         "min_sep": 7.0, "x_min": 150.5, "x_max": 197.5, "z_min": -8000.0, "z_max": -7560.0, "scale_mul": 1.03},
        {"center": (174.0, -7725.0), "radii": [8.5, 14.5, 20.5], "arc_step": 5.4, "phase": 0.65,
         "min_sep": 7.0, "x_min": 150.5, "x_max": 197.5, "z_min": -8000.0, "z_max": -7560.0, "scale_mul": 1.03},
        {"center": (173.0, -7845.0), "radii": [9.5, 15.5, 21.5], "arc_step": 5.4, "phase": 0.10,
         "min_sep": 7.0, "x_min": 150.5, "x_max": 197.5, "z_min": -8000.0, "z_max": -7560.0, "scale_mul": 1.03},
        {"center": (172.0, -7960.0), "radii": [8.0, 14.0], "arc_step": 5.6, "phase": 0.45,
         "min_sep": 7.0, "x_min": 150.5, "x_max": 197.5, "z_min": -8000.0, "z_max": -7560.0, "scale_mul": 1.03},
        {"center": (128.0, -8110.0), "radii": [14.0, 22.0, 30.0, 38.0], "arc_step": 5.6, "phase": 0.15},
        {"center": (142.0, -8360.0), "radii": [14.0, 23.0, 32.0], "arc_step": 5.8, "phase": 0.55},
        {"center": (126.0, -8605.0), "radii": [14.0, 23.0, 31.0], "arc_step": 5.8, "phase": 0.35},
        {"center": (76.0, -8785.0), "radii": [14.0, 21.0], "arc_step": 5.8, "phase": 0.25},
        # Cycle 7: extra far-NE canopy fill rings (+20-30 trees in x>80, z<-8000 empty pockets)
        {"center": (156.0, -8490.0), "radii": [10.0, 17.0, 24.0], "arc_step": 5.6, "phase": 0.40,
         "min_sep": 7.0, "x_min": 82.0, "x_max": 197.5, "z_min": -8790.0, "z_max": -8020.0, "scale_mul": 1.03},
        {"center": (102.0, -8680.0), "radii": [10.0, 17.0], "arc_step": 5.6, "phase": 0.75,
         "min_sep": 7.0, "x_min": 82.0, "x_max": 197.5, "z_min": -8790.0, "z_max": -8020.0, "scale_mul": 1.03},
        {"center": (tower_cx, tower_cz), "radii": [10.0, 14.0, 18.5, 23.0, 28.0, 34.0],
         "arc_step": 4.8, "phase": 0.1, "force_species": "conifer", "x_max": 198.6, "min_sep": 6.8, "scale_mul": 1.04},
        {"center": (-40.0, -7700.0), "radii": [20.0, 30.0], "arc_step": 6.4, "phase": 0.3},
        {"center": (-280.0, -8100.0), "radii": [22.0, 32.0], "arc_step": 6.4, "phase": 0.5},
    ]
    fill_clusters = [
        {"center": (110.0, -8130.0), "radius": 65.0, "step": 11.0},
        {"center": (-100.0, -8420.0), "radius": 90.0, "step": 11.0},
        {"center": (-330.0, -8320.0), "radius": 85.0, "step": 11.0},
    ]
    extra_excl = list(CLEAR_NE) + slab_boxes
    # Cycle 7 target 470: fill x[-430,-200], z>-8000 seam band (0 -> 80+) + +20-30 far-NE trees
    # while keeping all Cycle 6 near-tower/far-NE rings intact; 0 GLB tris, >=6.85 m spacing, 0 CLEAR_NE.
    trees = _plant_trees(sc, "ne", 470, blds, CLEAR_NE, extra_excl, ring_specs, roads, seed_base=23,
                         fill_clusters=fill_clusters)

    tree_xz = [(t[0], t[1]) for t in trees]
    # Cycle 11: NE lookout trailhead waymark posts
    c11_ne_wm = 0
    for (fx, fz, w_yaw, w_style) in ((186.0, -7503.0, math.radians(95.0), "habichtswald"),
                                     (195.5, -7499.5, math.radians(75.0), "yellow_diamond")):
        if c11_ne_wm >= 2:
            break
        if sc.is_asphalt(fx, fz) or not _is_safe(sc, fx, fz, blds, min_bld=4.5, pad_asph=1.8):
            continue
        if any((fx - ux0) ** 2 + (fz - uz0) ** 2 < 3.2 * 3.2 for ux0, uz0 in used):
            continue
        if any((fx - tx) ** 2 + (fz - tz) ** 2 < 2.6 * 2.6 for tx, tz in tree_xz):
            continue
        used.append((fx, fz))
        _add_waymark_post(sc, fx, fz, yaw=w_yaw, height=1.58, style=w_style)
        c11_ne_wm += 1
    curated = [
        ((194.0, -7498.0), (196.5, -7500.5), "wild_shrub_slope", 1.20, 0.95),
        ((193.5, -7476.0), (196.0, -7473.0), "wild_shrub_slope", 1.18, 0.95),
        ((184.0, -7486.0), (188.5, -7484.5), "wild_shrub_slope", 1.15, 0.92),
        ((-80.0, -7870.0), (-75.0, -7875.0), "wild_shrub_slope", 1.22, 0.95),
        ((-190.0, -7930.0), (-184.0, -7933.0), "wild_shrub_slope", 1.18, 0.95),
        ((-330.0, -8350.0), (-325.0, -8356.0), "privet_trimmed", 1.05, 0.78),
        ((-235.0, -8185.0), (-229.5, -8181.0), "wild_shrub_slope", 1.18, 0.92),
        ((-60.0, -7960.0), (-54.0, -7956.0), "wild_shrub_slope", 1.20, 0.95),
        ((150.0, -8030.0), (155.5, -8026.0), "wild_shrub_slope", 1.16, 0.92),
    ]
    hedge_n = _add_hedges(sc, curated, CLEAR_NE, blds, tree_xz, slab_boxes, target=9,
                          seed0=293, bounds=(-425.0, -8790.0, 194.0, -7360.0))

    glb = os.path.join(ksh.ASSETS_DIR, "landmarks", "ks093_northeast_ridge.glb")
    os.makedirs(os.path.dirname(glb), exist_ok=True)
    ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
    print(f"[KS-093] ne: blds={added}, props={prop_n + extra_props}, lamps={lamp_n + lamp_extra}, "
          f"c11_wm={c11_ne_wm}, hedges={hedge_n}, trees={len(trees)}, ok={ok}")
    if isinstance(rep, dict):
        print(f"  size_mib={rep.get('size_mib')}, tris={rep.get('tris')}, road_hits={rep.get('road_hits')}, lev={rep.get('max_levitation_m')}")
    return {"scene": sc, "id": "ks093_northeast_ridge", "name": "KS-093 Habichtswald Northeast Ridge & Lookout",
            "glb": glb, "report": rep, "extra_masks": [{"minX": -429.5, "maxX": 199.5, "minZ": -8799.5, "maxZ": -7350.5}]}


def _apply_clear_trees():
    """Attach clearTrees boxes to the registered KS-093 landmark entries via sanctioned helper."""
    try:
        lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        ents = [b for b in lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        if not ents:
            print("[KS-093] WARN: no KS-093 entries found for clearTrees patch")
            return
        for e in ents:
            eid = str(e.get("id", ""))
            if eid == "ks093_elfbuchen_hero":
                e["clearTrees"] = CLEAR_ELF
            elif eid == "ks093_south_forest":
                e["clearTrees"] = CLEAR_SOUTH
            elif eid == "ks093_northeast_ridge":
                e["clearTrees"] = CLEAR_NE
        res = ksh.register_sector_entries(SECTOR_ID, ents, supersedes=[])
        print(f"[KS-093] clearTrees patched: entries={len(ents)}, total_buildings={res.get('total_buildings')}")
    except Exception as e:
        print(f"[KS-093] clearTrees patch failed: {e}")


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    blds = gt["buildings"]
    print(f"[KS-093] loaded {len(blds)} buildings")

    b_elf, b_south, b_ne = [], [], []
    for b in blds:
        bx, bz = float(b["cx"]), float(b["cz"])
        if -8800.0 <= bz <= -8250.0 and -820.0 <= bx <= -430.0:
            b_elf.append(b)
        elif bz < -8800.0:
            b_south.append(b)
        else:
            b_ne.append(b)
    print(f"[KS-093] partition: elfbuchen={len(b_elf)}, south={len(b_south)}, ne={len(b_ne)}")

    specs = [
        build_block_elfbuchen(b_elf),
        build_block_south(b_south),
        build_block_ne(b_ne),
    ]
    out = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=[])
    print(f"[KS-093] registered: {out}")
    _apply_clear_trees()


if __name__ == "__main__":
    main()
