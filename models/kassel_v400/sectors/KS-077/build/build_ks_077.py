#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-077 — Jungfernkopf Ost / Rothenberg South (Tier 3) Cycle 4 Builder.

Splits KS-077 ([5200, 5800, -10100, -9400]) into 12 strictly disjoint sub-block GLBs
(<= 2.20 MiB each, all 512 px PBR) with LoD2/OSM-deduped real footprints & heights:
  1. ks077_nw_west_bauhaus    — Bauhaus hero big-box (3D channel letters, warm vestibule/showroom), TOP-Auto
  2. ks077_nw_north_retail    — NW north retail sheds, Spiegel-Shop, service yards
  3. ks077_nw_east_retail     — JYSK / Netto / Fressnapf / Cafe / Bunsenstr. shops
  4. ks077_nw_east_works      — NW-east residential row & workshops north of -9924.75
  5. ks077_ne_south_west      — NE Bunsenstrasse south-west works yards
  6. ks077_ne_south_east      — NE Bunsenstrasse south-east logistics works
  7. ks077_ne_north_west      — NE north-west houses, NE corner curb apron & shops
  8. ks077_ne_north_east      — NE north-east Toeniesweg / Niedervellmarer houses & yards
  9. ks077_sw_west_works      — SW M100 / M101 / M81 industrial halls
 10. ks077_sw_east_works      — SW M10 / M30 / M58 / M14 / M16 / M17 industrial park
 11. ks077_se_tram_corridor   — SE Hollaendische Strasse tram island stop, platform, sheds & east curve
 12. ks077_se_alstom_works    — SE Alstom works, M72, Einfahrt Nord & logistics loading bays
"""
from __future__ import annotations

import math
import os
import random
import sys

# Pre-import Blender-native C extensions before ksh path adjustments
try:
    import PIL  # noqa: F401
    from PIL import Image  # noqa: F401
except Exception:
    pass
try:
    import numpy  # noqa: F401
except Exception:
    pass

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de

SECTOR_ID = "KS-077"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-077"
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
TILES = [[410, 379], [410, 380], [410, 381], [411, 379], [411, 380], [411, 381]]

BLOCKS = [
    {
        "key": "nw_w_s",
        "id": "ks077_nw_west_bauhaus",
        "name": "KS-077 NW-West Bauhaus Hero Big-Box & Forecourt",
        "bounds": (5200.25, 5340.00, -9955.75, -9752.25),
        "anchor": (5265.00, -9860.00),
        "radius": 240.0,
        "pbr_dim": 512,
    },
    {
        "key": "nw_w_n",
        "id": "ks077_nw_north_retail",
        "name": "KS-077 NW-North Retail (TOP-Auto, Spiegel-Shop, sheds)",
        "bounds": (5200.25, 5340.00, -10099.75, -9955.75),
        "anchor": (5265.00, -10028.00),
        "radius": 240.0,
        "pbr_dim": 512,
    },
    {
        "key": "nw_e_s",
        "id": "ks077_nw_east_retail",
        "name": "KS-077 NW-East Retail Belt (JYSK, Netto, Fressnapf, Cafe)",
        "bounds": (5340.00, 5499.75, -9924.75, -9752.25),
        "anchor": (5420.00, -9838.00),
        "radius": 240.0,
        "pbr_dim": 512,
    },
    {
        "key": "nw_e_n",
        "id": "ks077_nw_east_works",
        "name": "KS-077 NW-East Works & Residential Row",
        "bounds": (5340.00, 5499.75, -10099.75, -9924.75),
        "anchor": (5420.00, -10012.00),
        "radius": 260.0,
        "pbr_dim": 512,
    },
    {
        "key": "ne_s_w",
        "id": "ks077_ne_south_west",
        "name": "KS-077 NE-South West Works Yards",
        "bounds": (5500.25, 5555.25, -10099.75, -9885.00),
        "fp_bounds": (5500.25, 5555.25, -10099.75, -9878.00),
        "anchor": (5528.00, -9992.00),
        "radius": 220.0,
        "pbr_dim": 512,
    },
    {
        "key": "ne_s_e",
        "id": "ks077_ne_south_east",
        "name": "KS-077 NE-South East Logistics Works",
        "bounds": (5555.25, 5799.75, -10099.75, -9885.00),
        "fp_bounds": (5555.25, 5799.75, -10099.75, -9878.00),
        "anchor": (5678.00, -9992.00),
        "radius": 260.0,
        "pbr_dim": 512,
    },
    {
        "key": "ne_n_w",
        "id": "ks077_ne_north_west",
        "name": "KS-077 NE-North West Houses, Shops & Corner Apron",
        "bounds": (5500.25, 5670.25, -9885.00, -9752.25),
        "fp_bounds": (5500.25, 5670.25, -9892.00, -9752.25),
        "anchor": (5585.00, -9818.00),
        "radius": 220.0,
        "pbr_dim": 512,
    },
    {
        "key": "ne_n_e",
        "id": "ks077_ne_north_east",
        "name": "KS-077 NE-North East Toeniesweg Houses & Yards",
        "bounds": (5670.25, 5799.75, -9885.00, -9752.25),
        "fp_bounds": (5670.25, 5799.75, -9892.00, -9752.25),
        "anchor": (5735.00, -9818.00),
        "radius": 200.0,
        "pbr_dim": 512,
    },
    {
        "key": "sw_w",
        "id": "ks077_sw_west_works",
        "name": "KS-077 SW-West Works (M100, M101, M81)",
        "bounds": (5200.25, 5320.25, -9751.75, -9400.25),
        "anchor": (5260.00, -9576.00),
        "radius": 300.0,
        "pbr_dim": 512,
    },
    {
        "key": "sw_e",
        "id": "ks077_sw_east_works",
        "name": "KS-077 SW-East Works (M10, M30, M58, M14, M16, M17)",
        "bounds": (5320.25, 5454.75, -9751.75, -9400.25),
        "anchor": (5388.00, -9576.00),
        "radius": 300.0,
        "pbr_dim": 512,
    },
    {
        "key": "se_t",
        "id": "ks077_se_tram_corridor",
        "name": "KS-077 SE Tram Corridor & Hollaendische Strasse Stop",
        "bounds": (5455.25, 5799.75, -9751.75, -9651.75),
        "anchor": (5628.00, -9702.00),
        "radius": 260.0,
        "pbr_dim": 512,
    },
    {
        "key": "se_w",
        "id": "ks077_se_alstom_works",
        "name": "KS-077 SE Alstom Works & Logistics Bays",
        "bounds": (5455.25, 5799.75, -9651.75, -9400.25),
        "anchor": (5628.00, -9526.00),
        "radius": 320.0,
        "pbr_dim": 512,
    },
]

WALL_MATS = ["plaster_cream_de", "plaster_warm_de", "brick_sand_de", "plaster_grey_de", "brick_red_de"]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Platform polygon (Hollaendische Strasse tram stop) & tram tracks for obstacle checks
PLAT_POLY = [
    (5480.9, -9747.2), (5482.7, -9747.0), (5530.7, -9740.6), (5529.2, -9742.1),
    (5527.1, -9744.1), (5483.3, -9750.7), (5481.3, -9751.0),
]
TRAM_LINES = []
FSB_TRAM_TRACKS = []
EXTRA_WALK_LINES = []
PLACED_LAMPS = []
PLACED_CARS = []
PLACED_TRUCKS = []
TREE_BLOCKS = {}


# ---------------------------------------------------------------------------
# Material registration
# ---------------------------------------------------------------------------
def _register_custom_mats(sc: MapScene, pbr_dim: int = 512) -> None:
    mb = sc.mat_bank
    mb.register_solid_mat("RM_ZebraStripeDE", (0.86, 0.86, 0.84), 0.72, 0.0, 0.18)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.88, 0.88, 0.86), 0.78, 0.0, 0.25)
    mb.register_solid_mat("RM_WhiteStripeDE", (0.90, 0.90, 0.88), 0.65, 0.0, 0.28)
    mb.register_solid_mat("RM_TramRailSteel", (0.30, 0.31, 0.33), 0.30, 0.88, 0.50)
    mb.register_solid_mat("RM_TramCobbleBed", (0.23, 0.23, 0.24), 0.84, 0.0, 0.18)
    mb.register_solid_mat("WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30)
    mb.register_solid_mat("CatenaryWireDE", (0.10, 0.11, 0.12), 0.55, 0.75, 0.35)
    mb.register_solid_mat("SolarPanelDE", (0.06, 0.10, 0.16), 0.25, 0.35, 0.55)
    mb.register_solid_mat("IndustrialTrimDE", (0.20, 0.22, 0.24), 0.62, 0.30, 0.30)
    mb.register_solid_mat("RoofMonitorDE", (0.30, 0.32, 0.34), 0.55, 0.45, 0.35)
    mb.register_solid_mat("VentDuctDE", (0.55, 0.57, 0.60), 0.55, 0.55, 0.35)
    mb.register_solid_mat("BauhausRedDE", (0.58, 0.025, 0.025), 0.52, 0.10, 0.35)
    mb.register_solid_mat("BauhausLetterDE", (0.93, 0.92, 0.88), 0.42, 0.08, 0.40)
    mb.register_solid_mat("BauhausAccentDE", (0.86, 0.30, 0.03), 0.48, 0.08, 0.35)
    mb.register_solid_mat("BauhausInteriorLightDE", (0.98, 0.95, 0.86), 0.55, 0.0, 0.28)
    mb.register_solid_mat("BauhausSoffitLightDE", (0.95, 0.92, 0.83), 0.58, 0.0, 0.30)
    mb.register_solid_mat("PlatformJointBandDE", (0.24, 0.24, 0.23), 0.80, 0.0, 0.24)
    mb.register_solid_mat("PlatformBenchPavingDE", (0.42, 0.32, 0.24), 0.78, 0.0, 0.26)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.86, 0.68, 0.09), 0.62, 0.05, 0.30)
    mb.register_solid_mat("WasteBinGreenDE", (0.07, 0.22, 0.10), 0.58, 0.15, 0.30)
    mb.register_solid_mat("WasteBinBlueDE", (0.06, 0.13, 0.36), 0.58, 0.15, 0.30)
    mb.register_solid_mat("WasteBinGreyDE", (0.24, 0.25, 0.27), 0.62, 0.20, 0.30)
    mb.register_solid_mat("WasteBinLidDE", (0.14, 0.15, 0.16), 0.55, 0.15, 0.30)
    mb.register_solid_mat("TruckBoxWhiteDE", (0.84, 0.85, 0.86), 0.46, 0.10, 0.35)
    mb.register_solid_mat("TruckBoxBlueDE", (0.06, 0.16, 0.38), 0.46, 0.10, 0.35)
    mb.register_solid_mat("TruckBoxRedDE", (0.52, 0.06, 0.06), 0.46, 0.10, 0.35)
    mb.register_solid_mat("TruckRibDE", (0.60, 0.62, 0.65), 0.42, 0.45, 0.34)
    mb.register_solid_mat("TruckStripeDE", (0.72, 0.15, 0.10), 0.44, 0.12, 0.34)
    mb.register_solid_mat("PlatformBenchPavingBDE", (0.50, 0.39, 0.28), 0.80, 0.0, 0.24)
    mb.register_solid_mat("BauhausShelfSteelDE", (0.20, 0.19, 0.18), 0.50, 0.40, 0.34)
    mb.register_solid_mat("DockBumperDE", (0.05, 0.05, 0.055), 0.85, 0.0, 0.20)
    mb.register_solid_mat("HeadlightLensDE", (0.93, 0.91, 0.80), 0.10, 0.05, 0.80)
    mb.register_solid_mat("IndicatorAmberDE", (0.86, 0.42, 0.04), 0.18, 0.05, 0.60)
    try:
        for _k, _sp in mb._tex_specs.items():
            if isinstance(_sp, dict):
                if int(_sp.get("max_dim", 512)) > pbr_dim:
                    _sp["max_dim"] = int(pbr_dim)
        # Upgrade plinth & corrugated roof-metal maps from 256 -> pbr_dim (sources are 1024px)
        for _k in ("plinth_dark_de", "roof_metal_de"):
            if _k in mb._tex_specs:
                mb._tex_specs[_k]["max_dim"] = int(pbr_dim)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Custom PIL brand / warm-interior textures (baseline SOF0 JPEG, registered on mat_bank)
# ---------------------------------------------------------------------------
def _bh_hex_panel(dr, x0, y0, x1, y1, fill, outline=None, width=2):
    dr.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=width)


def _ensure_custom_tex(sc: MapScene) -> dict:
    """Generate crisp baseline-JPEG interior / showroom / logo textures once per cache dir."""
    from PIL import Image as _Im, ImageDraw as _Dr, ImageFont as _Ft
    mb = sc.mat_bank
    cache = getattr(mb, "cache_dir", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tex"))
    os.makedirs(cache, exist_ok=True)
    font_b = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_r = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    def _save(im, key):
        path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
        if not os.path.exists(path):
            im.convert("RGB").save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
        mb._proc_files[f"ShopSign_{key}"] = path
        return f"ShopSign_{key}"

    out = {}
    # 1) Warm lit entrance vestibule backdrop: cream interior wall, ceiling light cove, orange promo strip,
    #    tall gondola shelving silhouettes, hanging promo banners & header brand wordmark
    key = "ks077_bh_interior_v6"
    path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
    if not os.path.exists(path):
        W, H = 768, 320
        im = _Im.new("RGB", (W, H), (238, 222, 186))
        dr = _Dr.Draw(im)
        # ceiling gradient cooler -> bright strip
        for y in range(34):
            c = 250 - int(20 * y / 34)
            dr.line([(0, y), (W, y)], fill=(c, c - 8, c - 28))
        dr.rectangle([0, 34, W, 46], fill=(252, 246, 224))
        # recessed ceiling light coves
        for cx in (W * 0.18, W * 0.50, W * 0.82):
            dr.rounded_rectangle([cx - 68, 8, cx + 68, 26], radius=6, fill=(255, 252, 238))
        # warm wall gradient
        for y in range(46, H):
            f = (y - 46) / float(H - 46)
            r = int(236 - 26 * f); g = int(216 - 32 * f); b = int(176 - 38 * f)
            dr.line([(0, y), (W, y)], fill=(r, g, b))
        # red promo header band with BAUHAUS
        dr.rectangle([0, 58, W, 124], fill=(168, 26, 22))
        f_big = _Ft.truetype(font_b, 46)
        bb = dr.textbbox((0, 0), "BAUHAUS", font=f_big)
        dr.text(((W - (bb[2] - bb[0])) // 2, 62), "BAUHAUS", font=f_big, fill=(250, 248, 242))
        # hanging orange promo banners between racks
        for bx in (150, 400, 632):
            dr.polygon([(bx, 128), (bx + 46, 128), (bx + 46, 186), (bx + 23, 172), (bx, 186)], fill=(214, 104, 22))
            dr.rectangle([bx + 8, 142, bx + 38, 152], fill=(250, 246, 234))
            dr.rectangle([bx + 10, 158, bx + 36, 164], fill=(250, 246, 234))
        # tall dark gondola shelving racks with lit shelf edges + varied product blocks
        shelf_xs = [28, 146, 264, 382, 500, 648]
        for i, sx in enumerate(shelf_xs):
            sw = 104 if sx not in (28, 648) else 80
            dr.rectangle([sx - 3, 140, sx + sw + 3, 302], fill=(72, 56, 42))
            dr.rectangle([sx, 146, sx + sw, 296], fill=(118, 92, 66))
            for row, ry in enumerate((158, 202, 246)):
                dr.rectangle([sx + 2, ry, sx + sw - 2, ry + 4], fill=(250, 244, 224))
                dr.rectangle([sx + 4, ry + 4, sx + sw - 4, ry + 40], fill=(196, 176, 142))
                cols = [(206, 92, 24), (236, 232, 222), (188, 36, 30), (60, 112, 170), (232, 186, 42), (86, 138, 70)]
                bx = sx + 7
                k = 0
                while bx + 16 < sx + sw - 6:
                    bw = 12 + ((i * 7 + k * 5 + row * 3) % 14)
                    c = cols[(i * 3 + k * 2 + row) % len(cols)]
                    bh_ = 18 + ((k * 3 + i) % 16)
                    if row == 1 and k % 3 == 1:
                        # paint can silhouette (round top)
                        dr.ellipse([bx, ry + 20, bx + bw, ry + 20 + bh_], fill=c)
                    else:
                        dr.rectangle([bx, ry + 40 - bh_, min(sx + sw - 6, bx + bw), ry + 40], fill=c)
                    bx += bw + 4; k += 1
        # floor with reflection band
        dr.rectangle([0, 296, W, H], fill=(92, 86, 78))
        for gx in (60, 230, 420, 590):
            dr.rectangle([gx, 296, gx + 34, H], fill=(118, 110, 98))
        # dark door mullion silhouettes in front (interior posts)
        for mx in (W * 0.34, W * 0.66):
            dr.rectangle([mx - 3, 46, mx + 3, H], fill=(48, 50, 54))
        out["bh_interior"] = _save(im, key)

    # 2) Showroom display window bay texture: warm cream wall, tall glazing reflections,
    #    dark shelving silhouettes with lit shelf edges, product stacks, orange promo cards & entry portal
    key = "ks077_bh_showroom_v6"
    path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
    if not os.path.exists(path):
        W, H = 512, 256
        im = _Im.new("RGB", (W, H), (232, 216, 180))
        dr = _Dr.Draw(im)
        for y in range(H):
            f = y / float(H - 1)
            r = int(236 - 54 * f); g = int(220 - 60 * f); b = int(182 - 66 * f)
            dr.line([(0, y), (W, y)], fill=(r, g, b))
        # bright ceiling light panels
        for cx in (96, 256, 416):
            dr.rounded_rectangle([cx - 58, 6, cx + 58, 26], radius=6, fill=(255, 250, 232))
        # orange promo header strip
        dr.rectangle([0, 36, W, 64], fill=(208, 96, 20))
        f_m = _Ft.truetype(font_b, 20)
        dr.text((14, 38), "BAUHAUS  KASSEL", font=f_m, fill=(252, 248, 238))
        # hanging aisle signs + warm pendant lamps
        for cx in (74, 196, 318, 440):
            dr.line([(cx, 0), (cx, 30)], fill=(42, 42, 46), width=2)
            dr.polygon([(cx - 16, 30), (cx + 16, 30), (cx + 10, 46), (cx - 10, 46)], fill=(250, 244, 224))
            dr.rectangle([cx - 18, 70, cx + 18, 96], fill=(176, 26, 22))
            dr.rectangle([cx - 13, 78, cx + 13, 88], fill=(250, 246, 236))
        # tall dark gondola shelving silhouettes with lit shelf edges and product blocks
        cols = [(198, 92, 24), (230, 228, 218), (186, 34, 28), (58, 106, 164), (238, 190, 42), (92, 142, 74), (140, 136, 128)]
        for sx in range(8, W - 28, 62):
            dr.rectangle([sx - 2, 78, sx + 54, 240], fill=(66, 52, 40))
            dr.rectangle([sx, 84, sx + 50, 236], fill=(118, 94, 70))
            for ri, ry in enumerate((96, 138, 180)):
                dr.rectangle([sx + 2, ry + 38, sx + 48, ry + 41], fill=(252, 246, 226))
                for k in range(4):
                    if (sx // 62 + ri + k) % 4 == 0:
                        c = cols[(sx // 62 + ri + k) % len(cols)]
                        dr.ellipse([sx + 6 + k * 11, ry + 12, sx + 6 + k * 11 + 9, ry + 36], fill=c)
                    else:
                        c = cols[(sx // 62 + ry // 44 + k) % len(cols)]
                        hh = 18 + ((k * 5 + sx // 31) % 10)
                        dr.rectangle([sx + 6 + k * 11, ry + 38 - hh, sx + 6 + k * 11 + 9, ry + 38], fill=c)
        # entry portal frame silhouette (dark door opening at right-centre)
        dr.rectangle([356, 120, 404, 244], fill=(58, 48, 40))
        dr.rectangle([362, 128, 398, 236], fill=(36, 38, 42))
        dr.rectangle([378, 128, 382, 236], fill=(14, 14, 16))
        # floor + aisle shadow
        dr.rectangle([0, 240, W, H], fill=(98, 92, 84))
        # subtle vertical glass reflection bands
        for gx, gw in ((60, 16), (150, 8), (300, 20), (420, 10)):
            dr.rectangle([gx, 0, gx + gw, H], fill=(246, 246, 244))
        out["bh_showroom"] = _save(im, key)

    # 3) Bauhaus wall logo sign (crisp white-on-red, no border)
    key = "ks077_bh_logo"
    path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
    if not os.path.exists(path):
        W, H = 768, 132
        im = _Im.new("RGB", (W, H), (172, 24, 22))
        dr = _Dr.Draw(im)
        f_big = _Ft.truetype(font_b, 88)
        bb = dr.textbbox((0, 0), "BAUHAUS", font=f_big)
        dr.text(((W - (bb[2] - bb[0])) // 2, (H - (bb[3] - bb[1])) // 2 - bb[1]), "BAUHAUS", font=f_big,
                fill=(250, 248, 242))
        out["bh_logo"] = _save(im, key)

    # 4) Bauhaus channel-letter fill texture (solid cream-white with subtle bevel gradient)
    key = "ks077_bh_letter"
    path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
    if not os.path.exists(path):
        W, H = 64, 64
        im = _Im.new("RGB", (W, H), (246, 244, 238))
        dr = _Dr.Draw(im)
        dr.rectangle([0, 0, W, 4], fill=(255, 255, 250))
        dr.rectangle([0, H - 5, W, H], fill=(206, 204, 198))
        out["bh_letter"] = _save(im, key)

    # Always register cached files on mat_bank (pre-existing files from prior runs must still embed)
    # 5) Delivery-truck livery panel ("DRIVESIM LOGISTIK" + red/blue chevrons, baseline JPEG)
    key = "ks077_truck_livery"
    path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
    if not os.path.exists(path):
        W, H = 256, 96
        im = _Im.new("RGB", (W, H), (236, 238, 240))
        dr = _Dr.Draw(im)
        dr.rectangle([0, 0, W, 10], fill=(178, 28, 24))
        dr.rectangle([0, H - 10, W, H], fill=(28, 62, 128))
        for k in range(7):
            x0 = 152 + k * 15
            dr.polygon([(x0, 34), (x0 + 9, 34), (x0 + 16, 48), (x0 + 9, 62), (x0, 62), (x0 + 7, 48)], fill=(178, 28, 24))
        f_s = _Ft.truetype(font_b, 21)
        dr.text((10, 16), "DRIVESIM", font=f_s, fill=(24, 40, 86))
        f_s2 = _Ft.truetype(font_b, 15)
        dr.text((10, 50), "LOGISTIK", font=f_s2, fill=(70, 76, 86))
        out["truck_livery"] = _save(im, key)

    # 6) Cycle 8/9: platform timber-plank wood-grain textures (baseline SOF0 JPEG, 256x64, light/dark oak tones)
    #    with darker cross-cut end-grain bands (U < 0.055 and U > 0.945) sampled by the plank end bevels
    for k_pl, base_rgb, streak_amp in (("ks077_plank_light_g2", (176, 134, 90), 28.0), ("ks077_plank_dark_g2", (138, 102, 66), 24.0)):
        key = k_pl
        path = os.path.join(cache, f"mk_ShopSign_{key}.jpg")
        if not os.path.exists(path):
            Wp, Hp = 256, 64
            im = _Im.new("RGB", (Wp, Hp), base_rgb)
            px = im.load()
            for y in range(Hp):
                for x in range(Wp):
                    t = x / float(Wp); sv_ = y / float(Hp)
                    # longitudinal wood grain streaks along U (plank length) with gentle wave + dark knots
                    wv = 0.5 + 0.5 * math.sin(sv_ * 21.0 + 1.4 * math.sin(t * 7.0 + sv_ * 5.0))
                    gv = 0.5 + 0.5 * math.sin(sv_ * 43.0 + 2.2 * math.sin(t * 11.0 + 0.7))
                    knot = max(0.0, 1.0 - math.hypot((t - 0.31) * 3.2, (sv_ - 0.44) * 4.5)) ** 2
                    knot2 = max(0.0, 1.0 - math.hypot((t - 0.74) * 3.8, (sv_ - 0.62) * 5.2)) ** 2
                    val = (wv - 0.5) * streak_amp + (gv - 0.5) * streak_amp * 0.45 - knot * 26.0 - knot2 * 22.0
                    edge = min(y, Hp - 1 - y) / 5.0
                    if edge < 1.0:
                        val -= (1.0 - edge) * 12.0
                    # Cycle 9: end-grain cross-cut zones at both U ends (concentric growth rings, darker tone)
                    if t < 0.055 or t > 0.945:
                        uc = (t / 0.055) if t < 0.055 else ((1.0 - t) / 0.055)
                        eg_ring = 0.5 + 0.5 * math.sin(sv_ * 34.0 + uc * 16.0 + 1.8 * math.sin(sv_ * 7.0))
                        val = -34.0 - uc * 10.0 + (eg_ring - 0.5) * 26.0
                    px[x, y] = (max(24, min(232, int(base_rgb[0] + val))),
                                max(16, min(192, int(base_rgb[1] + val * 0.78))),
                                max(10, min(142, int(base_rgb[2] + val * 0.55))))
            im.save(path, format="JPEG", quality=80, optimize=True, progressive=False, subsampling=2)
        mb._proc_files[f"ShopSign_{key}"] = path
        out[k_pl] = f"ShopSign_{key}"

    # Always register cached files on mat_bank (pre-existing files from prior runs must still embed)
    for k2 in ("ks077_bh_interior_v6", "ks077_bh_showroom_v6", "ks077_bh_logo", "ks077_bh_letter", "ks077_truck_livery",
               "ks077_plank_light_g2", "ks077_plank_dark_g2"):
        p2 = os.path.join(cache, f"mk_ShopSign_{k2}.jpg")
        if os.path.exists(p2):
            mb._proc_files[f"ShopSign_{k2}"] = p2
            out[k2] = f"ShopSign_{k2}"
    return out


_CAB_GLASS_BOUND = set()


def _ensure_cab_glass_mat(sc):
    """Cycle 8: register tinted translucent truck-cab glazing (glTF alphaMode='BLEND', doubleSided, RGBA PNG)."""
    from mapkit import furniture_de as _fde
    sc_key = sc.name
    if sc_key not in _CAB_GLASS_BOUND:
        try:
            _fde._ensure_all_furnde_textures()
        except Exception:
            pass
        cache = getattr(sc.mat_bank, "cache_dir", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
        os.makedirs(cache, exist_ok=True)
        png_path = os.path.join(cache, "mk_cab_glass_tint_de.png")
        if not os.path.exists(png_path):
            from PIL import Image as _Im, ImageDraw as _Dr
            Wg, Hg = 64, 64
            im = _Im.new("RGBA", (Wg, Hg), (24, 38, 54, 168))
            dr = _Dr.Draw(im)
            for y in range(Hg):
                f = y / float(Hg - 1)
                a = int(148 + 36 * (1.0 - f))          # 0.58..0.72 translucency
                cv = int(22 + 22 * (1.0 - f))
                dr.line([(0, y), (Wg, y)], fill=(cv, cv + 14, cv + 30, a))
            # diagonal cool sky-reflection bands (still translucent so cab interior reads through)
            for (x0, wd, a2) in ((12, 7, 66), (24, 3, 44), (42, 9, 56)):
                dr.polygon([(x0, 0), (x0 + wd, 0), (x0 + wd - 20, Hg), (x0 - 20, Hg)], fill=(168, 194, 214, a2))
            im.save(png_path, format="PNG", optimize=True)
        defs = getattr(_fde, "_TEX_MAT_DEFS", None)
        if isinstance(defs, dict):
            defs["FurnDE_CabGlassTint"] = (png_path, 0.08, 0.10, 0.58, True, "blend")
        try:
            _fde._bind_furniture_materials(sc)
        except Exception:
            pass
        _CAB_GLASS_BOUND.add(sc_key)
    return "FurnDE_CabGlassTint"


# ---------------------------------------------------------------------------
# Cycle 4 street-life helpers: box trucks, bike racks, wheelie bins, bollards, gutters
# ---------------------------------------------------------------------------
def _add_safe_truck(sc, wx, wz, yaw_deg, bounds, polys=None, box_mat="TruckBoxWhiteDE", cab_col=(226, 228, 230),
                    L=6.8, W=2.42, clear_pad=1.2):
    """Grounded compact German 7.5t box truck (cab + cargo box + chassis + 6 wheels flush on FSB).
    Validates strictly off-asphalt, clear of buildings/platform/tram/walkways; registers prop anchor + collider."""
    x0b, x1b, z0b, z1b = bounds
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    if not (x0b + 4.5 < wx < x1b - 4.5 and z0b + 4.5 < wz < z1b - 4.5):
        return False
    pts = []
    for fx in (-0.5, -0.2, 0.0, 0.25, 0.5):
        for fz in (-0.5, 0.0, 0.5):
            lx, lz = fx * L, fz * W
            pts.append((wx + lx * c + lz * s, wz - lx * s + lz * c))
    if any(sc.is_asphalt(px, pz) for px, pz in pts):
        return False
    for px, pz in pts:
        for dx, dz in ((0.75, 0), (-0.75, 0), (0, 0.75), (0, -0.75)):
            if sc.is_asphalt(px + dx, pz + dz):
                return False
    if not _flat_spot_ok(sc, wx, wz, 2.0):
        return False
    if polys and _dist_to_polys(wx, wz, polys) < (0.5 * W + 2.2):
        return False
    if polys and any(_dist_to_polys(px, pz, polys) < clear_pad for px, pz in pts):
        return False
    if _dist_to_poly(wx, wz, PLAT_POLY) < 5.6:
        return False
    if _dist_to_polyline(wx, wz, TRAM_LINES) < 4.8:
        return False
    if _dist_to_sidewalk_lines(wx, wz) < 4.2:
        return False
    from mapkit.props import _xform_point, _add_oriented_box_world, _add_wheel
    from mapkit.terrain_math import footprint_min_ground_y
    for pa in sc.prop_anchors:
        if pa.get("kind", "").startswith(("car_", "truck_")) and math.hypot(pa["pos_xz"][0] - wx, pa["pos_xz"][1] - wz) < 0.5 * (L + 4.5):
            return False
    gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5 * L * 0.78))
    yg = gmin + 0.004
    if float(sc.ground_y(wx, wz)) - yg > 0.035:
        return False
    paint = sc.mat_bank.register_car_paint(tuple(float(v) / 255.0 for v in cab_col))
    sc.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    sc.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
    # Chassis rails / dark underbody
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, 0.0, 0.0, 0.44, 0.86, L - 0.55, W * 0.82, "plinth_dark_de")
    # Cab (front): open greenhouse shell with tinted BLEND glass and visible dark cab interior
    cab_glass = _ensure_cab_glass_mat(sc)
    cab_x0, cab_x1 = L * 0.5 - 2.02, L * 0.5 - 0.12
    cab_len = cab_x1 - cab_x0
    cab_cx = 0.5 * (cab_x0 + cab_x1)
    # lower body below the window sill, roof header and rear bulkhead
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_cx, 0.0, 0.86, 1.44, cab_len, W * 0.95, paint)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_cx, 0.0, 2.22, 2.44, cab_len, W * 0.95, paint)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x0 + 0.10, 0.0, 1.44, 2.22, 0.20, W * 0.95, paint)
    # front A-pillars framing the windshield opening
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.085, side * (W * 0.475 - 0.08),
                                1.44, 2.22, 0.17, 0.16, paint)
    # dark rubber cab floor liner + dark rear liner so the light body paint never shows through the glazing
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_cx - 0.03, 0.0, 1.40, 1.46, cab_len - 0.40, W * 0.86, "plinth_dark_de")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x0 + 0.215, 0.0, 1.46, 2.20, 0.03, W * 0.86, "plinth_dark_de")
    # Cycle 8: tinted translucent BLEND cab glass (windshield + side panes) showing seats/dash inside
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.028, 0.0, 1.435, 2.225, 0.045, W * 0.95 - 0.30, cab_glass)
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_cx + 0.015, side * (W * 0.475 - 0.025),
                                1.435, 2.225, cab_len - 0.33, 0.04, cab_glass)
    # Cargo box (rear): tall insulated white/blue/red box with dark corner rails
    bx0, bx1 = -L * 0.5 + 0.14, cab_x0 - 0.24
    bxc = 0.5 * (bx0 + bx1); blen = bx1 - bx0
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bxc, 0.0, 0.96, 3.12, blen, W, box_mat)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bxc, 0.0, 0.88, 0.99, blen + 0.04, W + 0.04, "IndustrialTrimDE")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bxc, 0.0, 3.08, 3.20, blen + 0.04, W + 0.02, "GalvSteelDE")
    # Rear roller door seam + bumper + red tail lights
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bx0 - 0.02, 0.0, 1.10, 2.96, 0.06, W * 0.88, "GarageDoorSteelDE")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bx0 + 0.04, 0.0, 0.48, 0.64, 0.10, W * 0.92, "plinth_dark_de")
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bx0 + 0.02, side * W * 0.36, 0.74, 0.90, 0.06, 0.34, "RedSteelDE")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.02, side * W * 0.34, 0.66, 0.82, 0.06, 0.32, "GalvSteelDE")
    # 6 wheels: front pair + dual rear pair, flush on ground
    for wlx, wr, ww in ((L * 0.5 - 1.08, 0.40, 0.24), (-L * 0.5 + 1.35, 0.40, 0.28)):
        for side in (-1.0, 1.0):
            _add_wheel(sc, wx, wz, yg, yaw_deg, wlx, side * (W * 0.5 - 0.12), wr, wr, ww, segs=12)
            # Cycle 5 wheel-arch trim cheek (dark anthracite cladding hugging wheel top)
            _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, wlx, side * (W * 0.5 - 0.02), wr + 0.03, wr + 0.16, 1.02, 0.09, "plinth_dark_de")
            # Cycle 6: protruding alloy hub cap on outer wheel face
            hy = side * (W * 0.5 - 0.12 + 0.5 * ww + 0.025)
            _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, wlx, hy, wr - 0.095, wr + 0.095, 0.17, 0.05, "GalvSteelDE")
            # Cycle 6: dark rubber mudflap behind each wheel
            _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, wlx - 0.46, side * (W * 0.5 - 0.13), 0.26, 0.60, 0.05, 0.34, "plinth_dark_de")
    # Cycle 6/7: cargo-box vertical corrugation ribs + livery side stripes + painted livery logo panels
    stripe_mat = "TruckStripeDE" if box_mat == "TruckBoxWhiteDE" else ("GalvSteelDE" if box_mat == "TruckBoxBlueDE" else "TruckBoxWhiteDE")
    try:
        _ensure_custom_tex(sc)
        livery_key = "ShopSign_ks077_truck_livery"
    except Exception:
        livery_key = None
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, bxc, side * (W * 0.5 + 0.018), 1.30, 1.62, blen - 0.52, 0.03, stripe_mat)
        # Cycle 7: livery logo decal panel on the cargo side above the stripe (faces side +/-)
        if livery_key:
            lx0, lx1 = bxc - 1.05, bxc + 1.05
            ly = side * (W * 0.5 + 0.036)
            ya, yb = 1.74, 2.52
            pA = _xform_point(wx, wz, yg, yaw_deg, lx0, ly, ya)
            pB = _xform_point(wx, wz, yg, yaw_deg, lx1, ly, ya)
            pC = _xform_point(wx, wz, yg, yaw_deg, lx1, ly, yb)
            pD = _xform_point(wx, wz, yg, yaw_deg, lx0, ly, yb)
            lp = [sc.to_local(*pA), sc.to_local(*pB), sc.to_local(*pC), sc.to_local(*pD)]
            # outward normal in local coords: local +Y left -> world -X at yaw 0 ; for side=+1 (left) local ly>0 => local normal +Y
            # build with explicit uvs and enforce winding matching outward (+side * local Y)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            # local outward for left side (+ly) is local -X? compute via transform of world normal
            wx_n, _, wz_n = _xform_point(0.0, 0.0, 0.0, yaw_deg, 0.0, side, 0.0)
            nl = sc.to_local(wx_n * 0.0 + 0.0, 0.0, 0.0)
            # simpler: compare face normal dot with transformed local Y vector
            dx_n, dy_n, dz_n = _xform_point(0.0, 0.0, 0.0, yaw_deg, 1.0, side, 1.0)  # local lx=1,ly=side,lz=1 -> delta gives local axes combo
            # Use world-space normal from local plane instead: compute outward by checking dot with world (side direction)
            wx_t, wy_t, wz_t = _xform_point(wx, wz, yg, yaw_deg, bxc, side * (W * 0.5 + 1.0), 2.1)
            cx_w = 0.25 * (pA[0] + pB[0] + pC[0] + pD[0]); cz_w = 0.25 * (pA[2] + pB[2] + pC[2] + pD[2])
            out_x, out_z = wx_t - wx, wz_t - wz
            # world normal via local cross: convert cn (local blender) back by testing winding in world directly
            wA, wB, wC, wD = pA, pB, pC, pD
            w1 = (wB[0] - wA[0], wB[1] - wA[1], wB[2] - wA[2])
            w2 = (wD[0] - wA[0], wD[1] - wA[1], wD[2] - wA[2])
            wn = (w1[1] * w2[2] - w1[2] * w2[1], w1[2] * w2[0] - w1[0] * w2[2], w1[0] * w2[1] - w1[1] * w2[0])
            if wn[0] * out_x + wn[2] * out_z < 0.0:
                lp = [lp[1], lp[0], lp[3], lp[2]]
            idxs = [sc.mesh.add_vert(*q) for q in lp]
            sc.mesh.add_face(idxs, livery_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        for ri in range(4):
            rx = bx0 + blen * (ri + 0.5) / 4.0
            _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, rx, side * (W * 0.5 + 0.012), 1.06, 3.04, 0.055, 0.024, "TruckRibDE")
    # Cycle 7/8: cab interior behind the tinted glass - dashboard top, steering wheel/column + twin seat backs
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.36, 0.0, 1.44, 1.60, 0.30, W * 0.82, "IndustrialTrimDE")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.42, -W * 0.05, 1.56, 1.615, 0.16, W * 0.30, "plinth_dark_de")
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x0 + 0.72, side * (W * 0.22), 1.44, 1.94, 0.16, 0.46, "IndustrialTrimDE")
    # steering wheel rim (dark square ring) + column in front of the left-hand driver seat
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.66, -W * 0.22, 1.52, 1.80, 0.06, 0.34, "plinth_dark_de")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.52, -W * 0.22, 1.50, 1.58, 0.24, 0.10, "plinth_dark_de")
    # Cycle 5 polish: side mirrors, cab roof air deflector, front grille & bumper trim
    for side in (-1.0, 1.0):
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.24, side * (W * 0.5 + 0.12), 1.62, 2.02, 0.10, 0.16, "plinth_dark_de")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.28, side * (W * 0.5 + 0.03), 1.88, 1.94, 0.06, 0.26, "plinth_dark_de")
    # sloped cab roof air deflector (two stepped boxes rising toward cargo box)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x0 + 0.72, 0.0, 2.44, 2.70, 0.86, W * 0.86, paint)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x0 + 0.24, 0.0, 2.44, 2.92, 0.72, W * 0.90, paint)
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.015, 0.0, 1.08, 1.38, 0.05, W * 0.52, "plinth_dark_de")
    for side in (-1.0, 1.0):
        # Cycle 10: dark headlight bezel + bright lens + amber corner indicator
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.022, side * W * 0.325, 0.99, 1.23, 0.06, 0.38, "plinth_dark_de")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.006, side * (W * 0.325 - 0.035), 1.035, 1.185, 0.04, 0.24, "HeadlightLensDE")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.006, side * (W * 0.325 + 0.135), 1.04, 1.18, 0.04, 0.075, "IndicatorAmberDE")
    # Cycle 9: front chrome grille badge + emblem inset, and twin slanted black wiper blades on the windshield
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.008, 0.0, 1.15, 1.27, 0.03, 0.36, "GalvSteelDE")
    _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.024, 0.0, 1.185, 1.235, 0.018, 0.17, "plinth_dark_de")
    wx_f, _, wz_f = _xform_point(0.0, 0.0, 0.0, yaw_deg, 1.0, 0.0, 0.0)
    out_front = (wx_f, 0.0, wz_f)
    wx_s, _, wz_s = _xform_point(0.0, 0.0, 0.0, yaw_deg, 0.0, 1.0, 0.0)
    lx_w = cab_x1 + 0.004
    for (ly_lo, ly_hi) in ((-W * 0.30, -W * 0.10), (W * 0.06, W * 0.26)):
        z_lo, z_hi = 1.46, 1.75
        bl = 0.024
        # thin slanted blade with a perpendicular width in the (ly, lz) windshield plane
        dl = ly_hi - ly_lo; dz_ = z_hi - z_lo
        Ln_w = math.hypot(dl, dz_) or 1.0
        py, pz_ = -dz_ / Ln_w * bl, dl / Ln_w * bl
        wpts = [
            _xform_point(wx, wz, yg, yaw_deg, lx_w, ly_lo - py, z_lo - pz_),
            _xform_point(wx, wz, yg, yaw_deg, lx_w, ly_lo + py, z_lo + pz_),
            _xform_point(wx, wz, yg, yaw_deg, lx_w, ly_hi + py, z_hi + pz_),
            _xform_point(wx, wz, yg, yaw_deg, lx_w, ly_hi - py, z_hi - pz_),
        ]
        _wquad(sc, wpts, "plinth_dark_de", out_front, uv_scale=1.0)
        # wiper pivot boss at the cowl base + galvanized wiper arm rising to the blade midpoint
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 - 0.006, ly_lo, 1.44, 1.475, 0.03, 0.075, "plinth_dark_de")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.004, ly_lo + 0.035, 1.46, 1.61, 0.028, 0.032, "GalvSteelDE")
        _add_oriented_box_world(sc, wx, wz, yg, yaw_deg, cab_x1 + 0.006, ly_lo + 0.055, 1.585, 1.625, 0.03, 0.07, "plinth_dark_de")
    sc.prop_anchors.append({
        "kind": "car_truck_box",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3),
        "anchor_y": round(yg, 3),
        "bottom_y": round(yg, 3),
        "embed_m": 0.0,
        "overridden_base": False,
    })
    sc.register_collision_box(f"{sc.name}_truck_{len(sc.collision_boxes) + 1:02d}", "vehicle",
                              wx, wz, L, W, float(yaw_deg) + 90.0, yg, 3.2)
    return True


def _dist_to_sidewalk_lines(x, z, extra=None):
    lines = list(EXTRA_WALK_LINES)
    if extra:
        lines.extend(extra)
    best = 1e9
    for pts in lines:
        for i in range(len(pts) - 1):
            ax, az = pts[i]; bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz or 1.0
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
            d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
            if d < best:
                best = d
    return best


def _flat_spot_ok(sc, wx, wz, half_r=0.7):
    """True if local terrain under a small prop footprint varies <= 0.07 m (no slope / raised edge)."""
    ys = []
    for dx, dz in ((0.0, 0.0), (half_r, 0.0), (-half_r, 0.0), (0.0, half_r), (0.0, -half_r),
                   (half_r * 0.7, half_r * 0.7), (-half_r * 0.7, half_r * 0.7),
                   (half_r * 0.7, -half_r * 0.7), (-half_r * 0.7, -half_r * 0.7)):
        if sc.is_asphalt(wx + dx, wz + dz):
            return False
        ys.append(float(sc.fsb.surface_y(wx + dx, wz + dz, mode="max_ground")))
    return (max(ys) - min(ys)) <= 0.07


def _add_bike_rack(sc, wx, wz, yaw_deg, bounds, polys=None, bays=3):
    """Grounded galvanized German Anlehnbuegel bike rack hoops (buried 0.15 m, 0.92 m tall)."""
    p = _safe_spot(sc, wx, wz, bounds, pad_off=0.9, radius_check=1.45, polys=polys, bld_margin=0.9)
    if p is None:
        return False
    wx, wz = p
    if _dist_to_sidewalk_lines(wx, wz) < 2.3:
        return False
    if not _flat_spot_ok(sc, wx, wz, 1.15):
        return False
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    pitch = 0.72
    # validate every hoop post is clear of asphalt
    pts = []
    for bi in range(bays):
        ox = (bi - 0.5 * (bays - 1)) * pitch
        px = wx + ox * c; pz = wz - ox * s
        for sg in (-0.28, 0.28):
            qx = px + sg * (-s); qz = pz + sg * c
            if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx + 0.25, qz) or sc.is_asphalt(qx - 0.25, qz) or sc.is_asphalt(qx, qz + 0.25) or sc.is_asphalt(qx, qz - 0.25):
                return False
            if not (bounds[0] + 0.4 < qx < bounds[1] - 0.4 and bounds[2] + 0.4 < qz < bounds[3] - 0.4):
                return False
            pts.append((qx, qz))
    gy = float(sc.ground_y(wx, wz))
    for bi in range(bays):
        ox = (bi - 0.5 * (bays - 1)) * pitch
        px = wx + ox * c; pz = wz - ox * s
        for sg in (-0.28, 0.28):
            qx = px + sg * (-s); qz = pz + sg * c
            qlx, qly, qlz = sc.to_local(qx, gy, qz)
            sc.mesh.add_cylinder_world(qlx, qly, qlz - 0.16, qlz + 0.86, 0.025, "GalvSteelDE", segs=6, cap_top=True)
        _add_box_rot(sc, px, gy + 0.86, pz, 0.62, 0.05, 0.05, rad, "GalvSteelDE", skip_bottom=True)
    return True


def _add_wheelie_bin(sc, wx, wz, yaw_deg, bounds, polys=None, color="WasteBinGreenDE"):
    """Grounded 240 L German wheelie bin (body + tapered lid + 2 wheels)."""
    p = _safe_spot(sc, wx, wz, bounds, pad_off=0.9, radius_check=0.85, polys=polys, bld_margin=0.7)
    if p is None:
        return False
    wx, wz = p
    if _dist_to_sidewalk_lines(wx, wz) < 1.9:
        return False
    if not _flat_spot_ok(sc, wx, wz, 0.55):
        return False
    # validate all body corners & wheel points off asphalt
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    for lx in (-0.31, 0.0, 0.31):
        for lz in (-0.38, 0.38):
            px = wx + lx * c + lz * s; pz = wz - lx * s + lz * c
            if sc.is_asphalt(px, pz) or sc.is_asphalt(px + 0.15 * c, pz - 0.15 * s) or sc.is_asphalt(px - 0.15 * c, pz + 0.15 * s):
                return False
    gy = float(sc.ground_y(wx, wz))
    _add_box_rot(sc, wx, gy + 0.50, wz, 0.58, 0.92, 0.72, rad, color)
    _add_box_rot(sc, wx, gy + 0.99, wz, 0.63, 0.09, 0.78, rad, "WasteBinLidDE", skip_bottom=True)
    for sg in (-0.24, 0.24):
        px = wx + sg * s; pz = wz + sg * c
        lx, ly, lz = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.05, lz + 0.55, 0.14, "CarTireDE", segs=8, cap_top=True)
    return True


def _gutter_elbow_lean(sc, fr, uc, ya, yb, d_out):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    pts = [(p0x + ux * (uc - 0.058) + nx * d_out, ya, p0z + uz * (uc - 0.058) + nz * d_out),
           (p0x + ux * (uc + 0.058) + nx * d_out, ya, p0z + uz * (uc + 0.058) + nz * d_out),
           (p0x + ux * (uc + 0.058) + nx * d_out, yb, p0z + uz * (uc + 0.058) + nz * d_out),
           (p0x + ux * (uc - 0.058) + nx * d_out, yb, p0z + uz * (uc - 0.058) + nz * d_out)]
    _wquad(sc, pts, "GalvSteelDE", (nx, 0.0, nz))
    bot = [(p0x + ux * (uc - 0.058) + nx * 0.09, ya, p0z + uz * (uc - 0.058) + nz * 0.09),
           (p0x + ux * (uc + 0.058) + nx * 0.09, ya, p0z + uz * (uc + 0.058) + nz * 0.09),
           (p0x + ux * (uc + 0.058) + nx * d_out, ya, p0z + uz * (uc + 0.058) + nz * d_out),
           (p0x + ux * (uc - 0.058) + nx * d_out, ya, p0z + uz * (uc - 0.058) + nz * d_out)]
    _wquad(sc, bot, "GalvSteelDE", (0.0, -1.0, 0.0))


def _add_rear_drainage(sc, bld_h, n_edges, main_edge, is_hall, idx, small_shed=False):
    """Roof gutter edge strip + 2-4 rainwater downspouts on industrial/retail flat-roof rear & side faces.
    Cycle 6: small_shed=True also covers 4-8 edge small flat-roof sheds (perimeter troughs + elbow shoes)."""
    if not is_hall and not small_shed and idx % 3 != 0:
        return 0
    placed = 0
    y_top = float(bld_h.eave_y) + 0.50
    y_bot = float(bld_h.plinth_top_y) - 0.25
    min_L = 4.8 if small_shed else 9.0
    max_faces = 1 if small_shed else 99
    nfaces_done = 0
    # Place downspouts on secondary long faces (rear/sides)
    for fi in range(n_edges):
        if fi == main_edge:
            continue
        if nfaces_done >= max_faces:
            break
        fr = bld_h.faces[str(fi)]
        Lf = fr["L"]
        if Lf < min_L:
            continue
        if small_shed and Lf < 6.0 and fi == ((main_edge + 2) % n_edges):
            # prefer the two adjacent secondary faces on tiny sheds
            continue
        nsp = 2 if Lf >= 24.0 else 1
        for k in range(nsp):
            uc = Lf * (k + 0.5) / nsp
            p0x, p0z = fr["p0"]
            px = p0x + fr["ux"] * uc + fr["nx"] * 0.14
            pz = p0z + fr["uz"] * uc + fr["nz"] * 0.14
            lx, ly, lz = sc.to_local(px, y_bot, pz)
            if small_shed:
                sc.mesh.add_cylinder_world(lx, ly, lz - 0.25, lz + (y_top - y_bot) + 0.15, 0.05, "GalvSteelDE", segs=5, cap_top=True)
                # small discharge elbow shoe (2 lean quads: front + underside)
                _gutter_elbow_lean(sc, fr, uc, y_bot + 0.16, y_bot + 0.27, 0.36)
            else:
                sc.mesh.add_cylinder_world(lx, ly, lz - 0.25, lz + (y_top - y_bot) + 0.15, 0.065, "GalvSteelDE", segs=6, cap_top=True)
            placed += 1
        # horizontal gutter trough at eave on this face
        if (n_edges <= 6 and Lf <= 80.0) or (small_shed and Lf <= 32.0):
            _fascia_box(sc, fr, 0.25, Lf - 0.25, float(bld_h.eave_y) + 0.36, y_top + 0.07, 0.14, 0.36, "GalvSteelDE", mat_top="GalvSteelDE")
        nfaces_done += 1
    return placed


def _gutter_lean_detail(sc, fr, eave_y, y_bot, Lf, is_small, idx):
    """Cycle 6: lean gutter hardware (bracket straps, elbow shoes, pipe collars) using 2-4 tri quads."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def fq(u0, u1, y0, y1, d, mat, out=None):
        pts = [(p0x + ux * u0 + nx * d, y0, p0z + uz * u0 + nz * d),
               (p0x + ux * u1 + nx * d, y0, p0z + uz * u1 + nz * d),
               (p0x + ux * u1 + nx * d, y1, p0z + uz * u1 + nz * d),
               (p0x + ux * u0 + nx * d, y1, p0z + uz * u0 + nz * d)]
        _wquad(sc, pts, mat, out if out else (nx, 0.0, nz))

    # gutter hanger straps on the trough front face (lean: 1-2 per eave face)
    nb = 1 if (is_small or Lf < 8.0) else 2
    for bk in range(nb):
        ub = Lf * (bk + 0.5) / nb
        fq(ub - 0.045, ub + 0.045, eave_y - 0.20, eave_y - 0.01, 0.315, "DarkMetalFrameDE")
    # downspouts with discharge elbow shoe + pipe collars
    stations = (0.16, 0.84) if Lf >= 9.0 else ((0.50,) if Lf < 6.2 else (0.22, 0.78))
    for frac in stations:
        uc = Lf * frac
        px = p0x + ux * uc + nx * 0.13
        pz = p0z + uz * uc + nz * 0.13
        lx, ly, lz = sc.to_local(px, y_bot, pz)
        cy_bot = lz + 0.24
        cy_top = lz + (eave_y - 0.14 - y_bot) + 0.12
        sc.mesh.add_cylinder_world(lx, ly, cy_bot, cy_top, 0.045, "GalvSteelDE", segs=5, cap_top=True)
        # elbow discharge shoe: outward front quad (+ underside quad on larger houses)
        fq(uc - 0.058, uc + 0.058, y_bot + 0.14, y_bot + 0.27, 0.42, "GalvSteelDE")
        if not is_small:
            bot_pts = [(p0x + ux * (uc - 0.058) + nx * 0.09, y_bot + 0.14, p0z + uz * (uc - 0.058) + nz * 0.09),
                       (p0x + ux * (uc + 0.058) + nx * 0.09, y_bot + 0.14, p0z + uz * (uc + 0.058) + nz * 0.09),
                       (p0x + ux * (uc + 0.058) + nx * 0.42, y_bot + 0.14, p0z + uz * (uc + 0.058) + nz * 0.42),
                       (p0x + ux * (uc - 0.058) + nx * 0.42, y_bot + 0.14, p0z + uz * (uc - 0.058) + nz * 0.42)]
            _wquad(sc, bot_pts, "GalvSteelDE", (0.0, -1.0, 0.0))
        # pipe wall collar strap (lean: 1 for small, 2 for larger)
        nbr = 1 if is_small else 2
        for bi in range(nbr):
            by = y_bot + 0.75 + bi * max(0.6, (eave_y - y_bot - 1.35) * 0.55)
            fq(uc - 0.06, uc + 0.06, by, by + 0.06, 0.195, "DarkMetalFrameDE")
    return len(stations)


def _add_pitched_gutters(sc, bld_h, n_edges, main_edge, area, roof, idx):
    """Cycle 5/6: modeled boxed-eave gutter troughs + lean brackets/elbows & galvanized downspouts on pitched houses."""
    if n_edges != 4:
        return 0
    try:
        Ls = [float(bld_h.faces[str(i)]["L"]) for i in range(4)]
    except Exception:
        return 0
    eave_y = float(bld_h.eave_y)
    y_bot = float(bld_h.plinth_top_y) - 0.15
    if roof == "gable":
        eave_faces = (0, 2) if Ls[0] >= Ls[1] else (1, 3)
    else:
        eave_faces = (main_edge, (main_edge + 2) % 4) if area < 260.0 else (0, 1, 2, 3)
    placed = 0
    is_small = area < 42.0
    for fi in eave_faces:
        fr = bld_h.faces[str(fi)]
        Lf = float(fr["L"])
        if Lf < 3.8:
            continue
        # shallow galvanized box gutter hanging under the eave overhang
        _fascia_box(sc, fr, 0.12, Lf - 0.12, eave_y - 0.16, eave_y - 0.02, 0.06, 0.30,
                    "GalvSteelDE", mat_top="GalvSteelDE")
        placed += _gutter_lean_detail(sc, fr, eave_y, y_bot, Lf, is_small, idx)
    return placed


def _add_pallet_stack(sc, wx, wz, yaw_deg, bounds, polys=None):
    """Loading-bay stacked Euro pallets + cardboard cartons (grounded, flat ground only)."""
    p = _safe_spot(sc, wx, wz, bounds, pad_off=0.9, radius_check=1.15, polys=polys, bld_margin=0.8)
    if p is None:
        return False
    wx, wz = p
    if _dist_to_sidewalk_lines(wx, wz) < 2.2:
        return False
    if not _flat_spot_ok(sc, wx, wz, 0.85):
        return False
    gy = float(sc.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    for lvl in range(3):
        _add_box_rot(sc, wx, gy + 0.075 + lvl * 0.30, wz, 1.12, 0.13, 0.86, rad + (0.04 if lvl == 2 else 0.0), "brick_sand_de")
        if lvl == 0:
            _add_box_rot(sc, wx, gy + 0.31, wz, 0.96, 0.34, 0.72, rad + 0.06, "TruckBoxWhiteDE")
        elif lvl == 1:
            _add_box_rot(sc, wx, gy + 0.60, wz, 0.82, 0.26, 0.62, rad - 0.07, "TruckBoxBlueDE")
    return True


def _add_granite_apron(sc):
    """Cycle 4 NE corner flush dropped-curb granite apron connecting spec chains ne_38388/ne_38389.
    Continuous 2.2 m wide beveled BordsteinGranitDE strip with smooth 1-D longitudinal profile
    (zero seam gap, curb_wavy=0, road_hits=0: top stays ~road+0.03..0.04 over asphalt, >=ground+0.04)."""
    import numpy as np
    from mapkit.terrain_math import smooth_road_edge_y
    P1 = (5643.20, -9848.13)
    P0 = (5637.80, -9845.89)
    # Exact endpoint y_top from full spec sidewalk chains (verified against mapkit smoothing)
    yA, yB = 164.2565, 164.4642
    nA = (-0.32821, -0.94460)   # left normal (side=+1)
    W = 2.2
    nseg = 12
    dx, dz = P0[0] - P1[0], P0[1] - P1[1]
    # verify/smooth profile staying >= max_ground+0.036 and <= road+0.30 (curb mat exemption)
    y_raw = [yA + (yB - yA) * (k / float(nseg)) for k in range(nseg + 1)]
    # ensure top >= local max_ground + 0.042 at all 6 lateral stations
    for k in range(nseg + 1):
        t = k / float(nseg)
        bx, bz = P1[0] + dx * t, P1[1] + dz * t
        gm = 0.0
        for d in (0.0, 0.3, 0.7, 1.1, 1.6, 2.0, 2.2):
            px, pz = bx + nA[0] * d, bz + nA[1] * d
            try:
                gy = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
            except Exception:
                gy = float(sc.ground_y(px, pz))
            if gy > gm:
                gm = gy
        y_raw[k] = max(y_raw[k], gm + 0.044)
    # keep smooth: ensure monotone gentle grade, clamp steps <= 0.036 m
    ys = list(y_raw)
    for _ in range(2):
        for k in range(1, nseg):
            ys[k] = min(ys[k], ys[k - 1] + 0.034)
        ys[-1] = min(ys[-1], ys[-2] + 0.034)
        for k in range(nseg - 1, 0, -1):
            ys[k] = min(ys[k], ys[k + 1] + 0.034)
    ys[0] = yA
    ys[-1] = yB

    def base(t):
        return (P1[0] + dx * t, P1[1] + dz * t)

    # top surface (two lateral rows for slight crown: inner edge follows curb elevation,
    # outer half tapers 6 mm down to drain toward the works yard)
    def top_pt(k, frac):
        t = k / float(nseg)
        bx, bz = base(t)
        ppx, ppz = bx + nA[0] * W * frac, bz + nA[1] * W * frac
        y = ys[k] - 0.008 * frac
        try:
            gy = float(sc.fsb.surface_y(ppx, ppz, mode="max_ground"))
            if not sc.is_asphalt(ppx, ppz) and y < gy + 0.040:
                y = gy + 0.040
        except Exception:
            pass
        return (ppx, y, ppz)

    for k in range(nseg):
        # outer top strip (frac 0.5..1.0) and inner strip (0..0.5) for smooth terrain follow
        for fa, fb in ((0.0, 0.5), (0.5, 1.0)):
            p00 = top_pt(k, fa); p10 = top_pt(k + 1, fa)
            p11 = top_pt(k + 1, fb); p01 = top_pt(k, fb)
            _wquad(sc, [p00, p10, p11, p01], "BordsteinGranitDE", (0.0, 1.0, 0.0), uv_scale=0.7, force_up=True)
        # outer vertical side face (side of sidewalk toward yard) — kept >= local surface
        # so the granite curb material always satisfies the 0..0.30 m curb-height exemption
        o0 = top_pt(k, 1.0); o1 = top_pt(k + 1, 1.0)
        sb0 = float(sc.fsb.surface_y(o0[0], o0[2], mode="max_ground"))
        sb1 = float(sc.fsb.surface_y(o1[0], o1[2], mode="max_ground"))
        gyb0 = max(o0[1] - 0.16, sb0 + 0.012)
        gyb1 = max(o1[1] - 0.16, sb1 + 0.012)
        gyb0 = min(gyb0, o0[1] - 0.004); gyb1 = min(gyb1, o1[1] - 0.004)
        _wquad(sc, [(o0[0], o0[1], o0[2]), (o1[0], o1[1], o1[2]), (o1[0], gyb1, o1[2]), (o0[0], gyb0, o0[2])],
               "BordsteinGranitDE", (nA[0], 0.0, nA[1]), uv_scale=0.7)
        # inner (road-side) low beveled dropped-curb riser (2 cm lip, stays above road +0.04 m)
        i0 = top_pt(k, 0.0); i1 = top_pt(k + 1, 0.0)
        r0y = i0[1] - 0.022; r1y = i1[1] - 0.022
        _wquad(sc, [(i0[0], r0y, i0[2]), (i1[0], r1y, i1[2]), (i1[0], i1[1], i1[2]), (i0[0], i0[1], i0[2])],
               "BordsteinGranitDE", (-nA[0], 0.0, -nA[1]), uv_scale=0.7)
    # end caps flush to adjacent sidewalk end caps (2 cm lip)
    bA = base(0.0); bB = base(1.0)
    for (bx, bz), yv, sgn in ((bA, ys[0], -1.0), (bB, ys[-1], 1.0)):
        g0 = (bx, yv, bz); g1 = (bx + nA[0] * W, yv - 0.008, bz + nA[1] * W)
        gb0 = (bx, yv - 0.020, bz); gb1 = (bx + nA[0] * W, yv - 0.024, bz + nA[1] * W)
        _wquad(sc, [g0, g1, gb1, gb0], "BordsteinGranitDE", (sgn * dx, 0.0, sgn * dz), uv_scale=0.7)
    return nseg


# ---------------------------------------------------------------------------
# Polygon & asphalt-safety helpers
# ---------------------------------------------------------------------------
def _poly_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _point_in_poly(px, pz, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, zi = pts[i]
        xj, zj = pts[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_to_poly(x, z, poly):
    if _point_in_poly(x, z, poly):
        return 0.0
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz or 1.0
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
        d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
        if d < best:
            best = d
    return best


def _dist_to_polys(x, z, polys):
    best = 1e9
    for poly in polys:
        d = _dist_to_poly(x, z, poly)
        if d < best:
            best = d
            if best <= 0.0:
                return 0.0
    return best


def _dist_to_polyline(x, z, lines):
    best = 1e9
    for pts in lines:
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz or 1.0
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
            d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
            if d < best:
                best = d
    return best


def _clean_poly(pts, eps=0.25, max_pts=9):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _clip_poly_rect(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev, pin = cur, cin
        return out

    def ix_x(p, q, xv):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xv - p[0]) / dx
        return (xv, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zv):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zv - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zv)

    pts = list(poly)
    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda p, q: ix_x(p, q, xmin))
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda p, q: ix_x(p, q, xmax))
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda p, q: ix_z(p, q, zmin))
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda p, q: ix_z(p, q, zmax))
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.12:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.12:
        clean.pop()
    return clean


def _poly_clear_of_asphalt(sc, pts, pad=0.62, interior_grid=3):
    """Verify all polygon edges (+outward pad) AND interior grid samples are strictly off GM_ASPHALT."""
    n = len(pts)
    if n < 3:
        return False
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    cx0, cz0 = _poly_centroid(pts)

    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        ns = max(1, int(math.ceil(dl / 1.0)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if (sc.is_asphalt(ex, ez)
                    or sc.is_asphalt(ex + nx * pad, ez + nz * pad)
                    or sc.is_asphalt(ex - nx * pad, ez - nz * pad)):
                return False
    try:
        corners, metrics = kbk.oriented_rect_from_poly(pts)
        ocx, ocz = metrics["cx"], metrics["cz"]
        oL, oW, oyaw = metrics["length"], metrics["width"], metrics["yaw_rad"]
        ca, sa = math.cos(oyaw), math.sin(oyaw)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = ocx + su * oL * ca - sv * oW * sa
                wz = ocz + su * oL * sa + sv * oW * ca
                if sc.is_asphalt(wx, wz):
                    return False
    except Exception:
        pass
    for ix in range(interior_grid):
        fx = (ix + 0.5) / interior_grid
        for iz in range(interior_grid):
            fz = (iz + 0.5) / interior_grid
            px, pz = x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz
            if _point_in_poly(px, pz, pts) and sc.is_asphalt(px, pz):
                return False
    for ix in range(5):
        for iz in range(5):
            px = x0 + (x1 - x0) * (ix + 0.5) / 5.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 5.0
            if _point_in_poly(px, pz, pts) and sc.is_asphalt(px, pz):
                return False
    return not sc.is_asphalt(cx0, cz0)


def _safe_footprints(sc, poly, bounds, min_area=13.0, pad=0.62):
    """Return list of CCW footprints strictly inside block bounds and off GM_ASPHALT.
    Tries 10-vertex fidelity first (keeps Bauhaus footprint accurate), then 8 vertices,
    then a shifted-centroid shrink fallback for footprints clipped by a road on one side."""
    x0b, x1b, z0b, z1b = bounds
    raw24 = _clean_poly(poly, eps=0.25, max_pts=24)
    raw = _clip_poly_rect(raw24, x0b + 0.30, x1b - 0.30, z0b + 0.30, z1b - 0.30)
    if len(raw) < 3:
        return []

    def try_clean(cl, max_pts):
        cl2 = _clean_poly(cl, eps=0.25, max_pts=max_pts)
        if len(cl2) < 3 or abs(_poly_area(cl2)) < min_area:
            return None
        pts = cl2 if _poly_area(cl2) > 0 else list(reversed(cl2))
        cx0, cz0 = _poly_centroid(pts)
        for fac in (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.79, 0.76, 0.73, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50, 0.45, 0.40):
            test = [(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in pts]
            if abs(_poly_area(test)) < min_area:
                continue
            if _poly_clear_of_asphalt(sc, test, pad=pad):
                return test
        return None

    for mp in (10, 8):
        t = try_clean(raw, mp)
        if t is not None:
            return [t]
    # Shifted-centroid fallback (e.g. triangle "roof" structure way/227693140 crossed by road 35745)
    if len(raw) >= 3:
        base = [tuple(p) for p in raw]
        if _poly_area(base) < 0:
            base = list(reversed(base))
        cx0, cz0 = _poly_centroid(base)
        for fac in (0.85, 0.78, 0.72, 0.66, 0.60, 0.54, 0.48):
            best = None
            best_area = 0.0
            for dx in (0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10, 12, -12):
                for dz in (0, 2, -2, 4, -4, 6, -6, 8, -8):
                    test = [(cx0 + dx + (p[0] - cx0) * fac, cz0 + dz + (p[1] - cz0) * fac) for p in base]
                    a = abs(_poly_area(test))
                    if a < min_area or a <= best_area:
                        continue
                    if not all(x0b + 0.35 <= p[0] <= x1b - 0.35 and z0b + 0.35 <= p[1] <= z1b - 0.35 for p in test):
                        continue
                    if not _poly_clear_of_asphalt(sc, test, pad=pad):
                        continue
                    cl = _clean_poly(test, eps=0.25, max_pts=8)
                    if len(cl) < 3 or abs(_poly_area(cl)) < min_area:
                        continue
                    t2 = cl if _poly_area(cl) > 0 else list(reversed(cl))
                    if not all(x0b + 0.35 <= p[0] <= x1b - 0.35 and z0b + 0.35 <= p[1] <= z1b - 0.35 for p in t2):
                        continue
                    if _poly_clear_of_asphalt(sc, t2, pad=pad):
                        best = t2
                        best_area = a
            if best is not None:
                return [best]
    return []


def _try_rect_fp(sc, fp, bounds, min_area=24.0):
    """Upgrade a >4-gon footprint to its OBB rectangle for pitched roofs if clear of asphalt."""
    if len(fp) == 4:
        return fp
    area = abs(_poly_area(fp))
    if area < min_area:
        return None
    try:
        corners, metrics = kbk.oriented_rect_from_poly(fp)
    except Exception:
        return None
    if float(metrics.get("area", 1e9)) > area * 1.36:
        return None
    x0b, x1b, z0b, z1b = bounds
    cx, cz = _poly_centroid(corners)
    pts = [(float(p[0]), float(p[1])) for p in corners]
    if _poly_area(pts) < 0:
        pts = list(reversed(pts))
    if not all(x0b + 0.4 < p[0] < x1b - 0.4 and z0b + 0.4 < p[1] < z1b - 0.4 for p in pts):
        return None
    for fac in (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.81, 0.78):
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if abs(_poly_area(test)) < min_area:
            continue
        if _poly_clear_of_asphalt(sc, test, pad=0.62):
            return test
    return None


# ---------------------------------------------------------------------------
# Lean 3D geometry helpers
# ---------------------------------------------------------------------------
def _quad_face(sc, fr, ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    l_pts = [sc.to_local(*pt(ua, ya)), sc.to_local(*pt(ub, ya)),
             sc.to_local(*pt(ub, yb)), sc.to_local(*pt(ua, yb))]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts2 = tuple(l_pts)
    else:
        pts2 = (l_pts[1], l_pts[0], l_pts[3], l_pts[2])
    idxs = [sc.mesh.add_vert(*p) for p in pts2]
    u0_, v0_, u1_, v1_ = uv
    sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="simple"):
    """Lean 3D Germanic window: glass atlas quad + projecting sill + frame strips (~10-14 tris)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    _quad_face(sc, fr, u0, u1, y0, y1, 0.028, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style == "simple":
        _quad_face(sc, fr, u0 - 0.06, u1 + 0.06, y0 - 0.10, y0, 0.11, frame_mat)
        _quad_face(sc, fr, u0, u1, y1, y1 + 0.07, 0.07, frame_mat)
        _quad_face(sc, fr, u0 - 0.06, u0, y0, y1, 0.07, frame_mat)
        _quad_face(sc, fr, u1, u1 + 0.06, y0, y1, 0.07, frame_mat)
        return
    fw, fd = 0.085, 0.07
    _quad_face(sc, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    _quad_face(sc, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    _quad_face(sc, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    _quad_face(sc, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    um = uc
    _quad_face(sc, fr, um - 0.032, um + 0.032, y0 + fw, y1 - fw, 0.06, frame_mat)
    if style == "raffstore":
        _quad_face(sc, fr, u0 + fw, u1 - fw, y1 - wh * 0.26, y1 - fw, 0.045, "RedSteelDE")
        _quad_face(sc, fr, u0 - 0.05, u1 + 0.05, y1 + 0.02, y1 + 0.16, fd + 0.02, "RedSteelDE")
    _quad_face(sc, fr, u0 - 0.06, u1 + 0.06, y0 - 0.11, y0 - 0.08, 0.13, frame_mat)


def _emit_ribbon_strip(sc, fr, u0, u1, wy0, wh, frame_mat="DarkMetalFrameDE"):
    """Industrial ribbon window band: glass strip + sill + head (~6 tris)."""
    y0, y1 = wy0, wy0 + wh
    _quad_face(sc, fr, u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.02, 0.10, 0.90, 0.88))
    _quad_face(sc, fr, u0 - 0.05, u1 + 0.05, y1, y1 + 0.09, 0.09, frame_mat)
    _quad_face(sc, fr, u0 - 0.05, u1 + 0.05, y0 - 0.10, y0, 0.12, frame_mat)


def _emit_garage_door(sc, fr, uc, ww, wh, frame_mat="DarkMetalFrameDE", y0=None):
    """Industrial rolling steel door (GarageDoorSteelDE) + dark portal frame (~8 tris).
    Default y0 sits above both the building plinth and the local outside terrain."""
    if y0 is None:
        px = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.4
        pz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.4
        try:
            gy = float(sc.ground_y(px, pz))
        except Exception:
            gy = float(fr.get("y_base", 0.65))
        y0 = max(float(fr.get("y_base", 0.65)) + 0.03, gy + 0.08)
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    _quad_face(sc, fr, u0, u1, y0, y1, 0.055, "GarageDoorSteelDE")
    _quad_face(sc, fr, u0 - 0.16, u0, y0, y1 + 0.16, 0.10, frame_mat)
    _quad_face(sc, fr, u1, u1 + 0.16, y0, y1 + 0.16, 0.10, frame_mat)
    _quad_face(sc, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.20, 0.12, frame_mat)
    # small concrete step/apron below the door
    _quad_face(sc, fr, u0 - 0.2, u1 + 0.2, y0 - 0.14, y0, 0.35, "concrete_conc")
    # dark rubber dock bumpers at the door jambs (grounded on apron, skip if too narrow)
    if ww >= 2.4:
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        for su in (u0 - 0.34, u1 + 0.34):
            bx = p0x + ux * su + nx * 0.16
            bz = p0z + uz * su + nz * 0.16
            _add_box_rot(sc, bx, y0 + 0.42, bz, 0.30, 0.62, 0.26, math.atan2(-uz, ux), "DockBumperDE", skip_bottom=True)


def _emit_door(sc, fr, uc, floor_h, frame_mat="DarkMetalFrameDE"):
    """Lean 3D entrance door: dark plinth door leaf + frame jambs + projecting canopy (~10 tris)."""
    ww, wh = 1.12, min(2.18, max(1.2, floor_h - 0.62))
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    px = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.4
    pz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.4
    try:
        gy_d = float(sc.ground_y(px, pz))
    except Exception:
        gy_d = float(fr.get("y_base", 0.65))
    y0 = max(float(fr.get("y_base", 0.65)) + 0.02, gy_d + 0.05)
    y1 = y0 + wh
    _quad_face(sc, fr, u0, u1, y0, y1, 0.06, "plinth_dark_de")
    _quad_face(sc, fr, u0 - 0.10, u0, y0, y1 + 0.10, 0.10, frame_mat)
    _quad_face(sc, fr, u1, u1 + 0.10, y0, y1 + 0.10, 0.10, frame_mat)
    _quad_face(sc, fr, u0, u1, y1, y1 + 0.11, 0.10, frame_mat)
    _quad_face(sc, fr, u0 - 0.28, u1 + 0.28, y1 + 0.14, y1 + 0.26, 0.62, frame_mat)


def _add_box_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None, skip_bottom=False):
    """Rotated box centered at world (cx, cy, cz), dimensions (sx, sy, sz).
    yaw_rad maps local +x to world (cos, -sin) in (x,z)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz)
    b1 = w2l(hx, -hy, -hz)
    b2 = w2l(hx, -hy, hz)
    b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz)
    t1 = w2l(hx, hy, -hz)
    t2 = w2l(hx, hy, hz)
    t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _wquad(sc, w_pts, mat, out_world, uv_scale=0.5, force_up=False):
    """Emit a 4-vertex world quad with outward winding facing out_world=(ox,oy,oz)."""
    lp = [sc.to_local(*p) for p in w_pts]
    p0, p1, p2, p3 = lp
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_world[0], -out_world[2], out_world[1])
    if force_up:
        if cnz < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
    elif cnx * ol[0] + cny * ol[1] + cnz * ol[2] < 0.0:
        p0, p1, p2, p3 = p0, p3, p2, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale, force_up=force_up)


def _wquad_uv(sc, w_pts, mat, out_world, uvs=None, force_up=False):
    """Cycle 8: 4-vertex world quad with explicit per-corner UVs and outward winding."""
    lp = [sc.to_local(*p) for p in w_pts]
    p0, p1, p2, p3 = lp
    if uvs is None:
        uv0, uv1, uv2, uv3 = (0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)
    else:
        uv0, uv1, uv2, uv3 = uvs
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_world[0], -out_world[2], out_world[1])
    flip = False
    if force_up:
        if cnz < 0.0:
            flip = True
    elif cnx * ol[0] + cny * ol[1] + cnz * ol[2] < 0.0:
        flip = True
    if flip:
        p0, p1, p2, p3 = p0, p3, p2, p1
        uv0, uv1, uv2, uv3 = uv0, uv3, uv2, uv1
    idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_face(idxs, mat, uvs=[uv0, uv1, uv2, uv3], smooth=False)


def _wtri(sc, w_pts, mat, out_world, uv_scale=0.5):
    lp = [sc.to_local(*p) for p in w_pts]
    p0, p1, p2 = lp
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_world[0], -out_world[2], out_world[1])
    if cnx * ol[0] + cny * ol[1] + cnz * ol[2] < 0.0:
        lp = [lp[0], lp[2], lp[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    u = 1.0 / (2.0 * float(uv_scale or 1.0))
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (u, 0.0), (0.5 * u, u)], smooth=False)


def _densify_poly(pts, step=8.0):
    out = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / max(1.0, float(step)))))
        for k in range(n):
            t = k / float(n)
            out.append((round(ax + (bx - ax) * t, 2), round(az + (bz - az) * t, 2)))
    out.append((round(pts[-1][0], 2), round(pts[-1][1], 2)))
    return out


def _sample_surf(sc, x, z):
    if sc.is_asphalt(x, z):
        return float(sc.road_y(x, z))
    return float(sc.ground_y(x, z))


def _clip_polyline_bounds(pts, bounds, pad=0.8, min_len=3.0):
    """Exact parametric clip of a polyline to an inset rectangle.
    Returns contiguous runs whose endpoints hit the boundary exactly (zero seam gap/overlap)."""
    xmin = bounds[0] + pad
    xmax = bounds[1] - pad
    zmin = bounds[2] + pad
    zmax = bounds[3] - pad

    def clip_seg(ax, az, bx, bz):
        dx, dz = bx - ax, bz - az
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, ax - xmin), (dx, xmax - ax), (-dz, az - zmin), (dz, zmax - az)):
            if abs(p) < 1e-12:
                if q < 0.0:
                    return None
            else:
                r = q / p
                if p < 0.0:
                    if r > t1:
                        return None
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        return None
                    if r < t1:
                        t1 = r
                if t0 > t1:
                    return None
        return (ax + dx * t0, az + dz * t0, ax + dx * t1, az + dz * t1)

    runs = []
    cur = []
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        if math.hypot(bx - ax, bz - az) < 1e-4:
            continue
        r = clip_seg(ax, az, bx, bz)
        if r is None:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        sx, sz, ex, ez = r
        if not cur:
            cur = [(sx, sz), (ex, ez)]
        else:
            lx, lz = cur[-1]
            if math.hypot(lx - sx, lz - sz) < 0.05:
                cur.append((ex, ez))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = [(sx, sz), (ex, ez)]
    if len(cur) >= 2:
        runs.append(cur)
    good = []
    for r in runs:
        ln = sum(math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]) for i in range(len(r) - 1))
        if ln >= min_len:
            good.append(r)
    return good


def _rdp_simplify(pts, eps=0.12):
    """Ramer-Douglas-Peucker simplification of a 2D polyline (keeps exact endpoints)."""
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        ax, az = pts[a]
        bx, bz = pts[b]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz) or 1e-9
        imax, dmax = -1, 0.0
        for i in range(a + 1, b):
            px, pz = pts[i]
            d = abs((px - ax) * dz - (pz - az) * dx) / L
            if d > dmax:
                dmax = d
                imax = i
        if dmax > eps and imax > 0:
            keep[imax] = True
            stack.append((a, imax))
            stack.append((imax, b))
    return [pts[i] for i in range(len(pts)) if keep[i]]


def _resample_run(pts, max_seg=8.0):
    """Subdivide any straight segment longer than max_seg so quads follow terrain smoothly."""
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / max_seg)))
        for k in range(1, n + 1):
            out.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    return out


def _add_tram_rails_and_bed(sc, bounds, fsb_tracks):
    """Embed twin RM_TramRailSteel rails & RM_TramCobbleBed strip (+0.027..+0.031 m)
    along live FSB tram tracks inside block bounds, with per-corner smooth terrain snapping."""
    added_rail = 0
    added_bed = 0

    def corner_y(x, z, lift):
        if sc.is_asphalt(x, z):
            return float(sc.road_y(x, z)) + lift
        return float(sc.ground_y(x, z)) + lift

    for pts in fsb_tracks:
        for run0 in _clip_polyline_bounds(pts, bounds, pad=0.9):
            # Cycle 6: drop redundant micro-segments on dense FSB polylines (0.12 m tolerance, 8 m max span)
            run = _resample_run(_rdp_simplify(run0, 0.22), 10.0)
            for i in range(len(run) - 1):
                stack = [(run[i], run[i + 1], 0)]
                while stack:
                    a, b, depth = stack.pop()
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    if L < 0.25:
                        continue
                    dx, dz = b[0] - a[0], b[1] - a[1]
                    L2 = math.hypot(dx, dz) or 1.0
                    nx, nz = -dz / L2, dx / L2
                    hw = 0.95
                    cs = [
                        (a[0] - nx * hw, a[1] - nz * hw),
                        (a[0] + nx * hw, a[1] + nz * hw),
                        (b[0] + nx * hw, b[1] + nz * hw),
                        (b[0] - nx * hw, b[1] - nz * hw),
                    ]
                    yc = [corner_y(cx, cz, 0.027) for cx, cz in cs]
                    if (max(yc) - min(yc) > 0.21 or abs(yc[2] - yc[1]) > 0.16) and L > 2.6 and depth < 3:
                        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
                        stack.append((a, (mx, mz), depth + 1))
                        stack.append(((mx, mz), b, depth + 1))
                        continue
                    lp = [sc.to_local(cs[k][0], yc[k], cs[k][1]) for k in range(4)]
                    sc.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "RM_TramCobbleBed", uv_scale=0.5, force_up=True)
                    added_bed += 1
                    for sgn in (-1.0, 1.0):
                        off = sgn * 0.7175
                        rh = 0.032
                        rc = [
                            (a[0] + nx * (off - rh), a[1] + nz * (off - rh)),
                            (a[0] + nx * (off + rh), a[1] + nz * (off + rh)),
                            (b[0] + nx * (off + rh), b[1] + nz * (off + rh)),
                            (b[0] + nx * (off - rh), b[1] + nz * (off - rh)),
                        ]
                        ry = [corner_y(cx, cz, 0.031) for cx, cz in rc]
                        lq = [sc.to_local(rc[k][0], ry[k], rc[k][1]) for k in range(4)]
                        sc.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], "RM_TramRailSteel", uv_scale=0.5, force_up=True)
                        added_rail += 1
    return added_rail, added_bed


def _add_catenary_tracks(sc, bounds, fsb_tracks, polys=None, spacing=27.0, mast_bounds=None):
    """Masts + cantilever arms + contact wires along all FSB tram tracks in block bounds.
    Contact wires reach exact clip boundaries (incl. sub-block seams) so spans stay continuous."""
    x0b, x1b, z0b, z1b = bounds
    mx0, mx1, mz0, mz1 = mast_bounds if mast_bounds is not None else bounds
    placed_masts = []
    n_masts = 0
    for pts3 in fsb_tracks:
        pts = [(float(p[0]), float(p[1])) for p in pts3]
        for run in _clip_polyline_bounds(pts, bounds, pad=2.4):
            total = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
            if total < 8.0:
                continue
            nst = max(2, int(round(total / spacing)))

            def point_at(d):
                acc = 0.0
                for i in range(len(run) - 1):
                    seg = math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1])
                    if d <= acc + seg or i == len(run) - 2:
                        t = max(0.0, min(1.0, (d - acc) / max(seg, 1e-6)))
                        return (run[i][0] + (run[i + 1][0] - run[i][0]) * t,
                                run[i][1] + (run[i + 1][1] - run[i][1]) * t,
                                (run[i + 1][0] - run[i][0]) / max(seg, 1e-6),
                                (run[i + 1][1] - run[i][1]) / max(seg, 1e-6))
                    acc += seg
                return (run[-1][0], run[-1][1], 1.0, 0.0)

            wire_pts = []
            for k in range(nst + 1):
                d = total * k / float(nst)
                d = max(0.0, min(total, d))
                tx, tz, ux, uz = point_at(d)
                nx, nz = -uz, ux
                ty = _sample_surf(sc, tx, tz)
                wire_pts.append((tx, ty, tz))
                if k == 0 or k == nst:
                    continue
                if any(math.hypot(tx - mx, tz - mz) < spacing * 0.52 for mx, mz in placed_masts):
                    continue
                mast = None
                for dist in (4.3, 5.1, 5.9, 6.8, 3.7, 7.6, 8.8, 10.0, 11.5, 13.0):
                    for sgn in (1, -1):
                        mx, mz = tx + sgn * nx * dist, tz + sgn * nz * dist
                        if not (mx0 + 2.7 < mx < mx1 - 2.7 and mz0 + 2.7 < mz < mz1 - 2.7):
                            continue
                        ok = True
                        for r in (0.0, 0.45, 0.85):
                            for a in range(8):
                                if sc.is_asphalt(mx + r * math.cos(a * math.pi / 4.0), mz + r * math.sin(a * math.pi / 4.0)):
                                    ok = False
                                    break
                            if not ok:
                                break
                        if ok and polys and _dist_to_polys(mx, mz, polys) < 1.6:
                            ok = False
                        if ok:
                            mast = (mx, mz, sgn)
                            break
                    if mast:
                        break
                if mast is None:
                    continue
                mx, mz, sgn = mast
                placed_masts.append((mx, mz))
                gy = _sample_surf(sc, mx, mz)
                lx, ly, lz = sc.to_local(mx, gy, mz)
                sc.mesh.add_cylinder_world(lx, ly, lz - 0.9, lz + 0.34, 0.23, "concrete_conc", segs=6, cap_top=True)
                sc.mesh.add_cylinder_world(lx, ly, lz + 0.30, lz + 8.75, 0.095, "DarkMetalFrameDE", segs=6, cap_top=True)
                dirx, dirz = -sgn * nx, -sgn * nz
                dist_arm = math.hypot(tx - mx, tz - mz) + 0.35
                axx = mx + 0.5 * dist_arm * dirx
                azz = mz + 0.5 * dist_arm * dirz
                _add_box_rot(sc, axx, gy + 7.65, azz, dist_arm, 0.065, 0.065,
                             math.atan2(-dirz, dirx), "DarkMetalFrameDE", skip_bottom=True)
                n_masts += 1
            for i in range(len(wire_pts) - 1):
                xa, ya, za = wire_pts[i]
                xb, yb, zb = wire_pts[i + 1]
                gap = math.hypot(xb - xa, zb - za)
                if gap > 70.0 or gap < 1.5:
                    continue
                wya = ya + 6.55
                wyb = yb + 6.55
                for frac in (0.25, 0.5, 0.75):
                    cx = xa + (xb - xa) * frac
                    cz = za + (zb - za) * frac
                    if sc.is_asphalt(cx, cz):
                        need = float(sc.road_y(cx, cz)) + 5.65
                        if wya < need:
                            wya = need
                        if wyb < need:
                            wyb = need
                p0 = sc.to_local(xa, wya, za)
                p1 = sc.to_local(xb, wyb, zb)
                sc.mesh.add_quad_auto_uv(
                    (p0[0], p0[1] - 0.022, p0[2]),
                    (p1[0], p1[1] - 0.022, p1[2]),
                    (p1[0], p1[1] + 0.022, p1[2]),
                    (p0[0], p0[1] + 0.022, p0[2]),
                    "CatenaryWireDE", uv_scale=0.3,
                )
    return n_masts


def _add_world_box(sc, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    sc.mesh.add_box_world((x0 - ax, -(z1 - az), y0 - ay), (x1 - ax, -(z0 - az), y1 - ay), mat)


def _tile_clear(sc, x0, x1, z0, z1):
    for ix in range(4):
        for iz in range(4):
            px = x0 + (x1 - x0) * (ix + 0.5) / 4.0
            pz = z0 + (z1 - z0) * (iz + 0.5) / 4.0
            if sc.is_asphalt(px, pz):
                return False
    for px in (x0, 0.5 * (x0 + x1), x1):
        for pz in (z0, 0.5 * (z0 + z1), z1):
            if sc.is_asphalt(px, pz):
                return False
    return True


def _add_lawn_patch(sc, cx, cz, half=2.4, mat="grass", lift=0.035, nx=2, nz=2):
    x0, x1 = cx - half, cx + half
    z0, z1 = cz - half, cz + half
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
    for ix in range(nx):
        for iz in range(nz):
            xa, xb = x0 + ix * dx, x0 + (ix + 1) * dx
            za, zb = z0 + iz * dz, z0 + (iz + 1) * dz
            if not _tile_clear(sc, xa, xb, za, zb):
                continue
            p00 = sc.to_local(xa, sc.ground_y(xa, za) + lift, za)
            p10 = sc.to_local(xb, sc.ground_y(xb, za) + lift, za)
            p11 = sc.to_local(xb, sc.ground_y(xb, zb) + lift, zb)
            p01 = sc.to_local(xa, sc.ground_y(xa, zb) + lift, zb)
            sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, mat, uv_scale=0.25, force_up=True)


def _add_catenary_masts_and_wires(sc, bounds, mast_specs):
    """Concrete base + steel mast + cantilever arm + contact wire between masts."""
    x0b, x1b, z0b, z1b = bounds
    placed = []
    for mx, mz, arm_yaw, arm_len in mast_specs:
        p = _safe_spot(sc, mx, mz, bounds, pad_off=1.2, radius_check=0.9)
        if p is None:
            continue
        mx, mz = p
        gy = sc.ground_y(mx, mz)
        lx, ly, lz = sc.to_local(mx, gy, mz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.9, lz + 0.34, 0.23, "concrete_conc", segs=6, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.30, lz + 8.7, 0.095, "DarkMetalFrameDE", segs=6, cap_top=True)
        ax = mx + 0.5 * arm_len * math.cos(arm_yaw)
        az = mz + 0.5 * arm_len * math.sin(arm_yaw)
        _add_box_rot(sc, ax, gy + 7.85, az, arm_len, 0.065, 0.065, -arm_yaw, "DarkMetalFrameDE")
        tipx = mx + arm_len * math.cos(arm_yaw)
        tipz = mz + arm_len * math.sin(arm_yaw)
        placed.append((gy, tipx, tipz, mx, mz))
    # connect consecutive masts whose tips are within 95 m
    for i in range(len(placed) - 1):
        gy0, tx0, tz0, mx0, mz0 = placed[i]
        gy1, tx1, tz1, mx1, mz1 = placed[i + 1]
        if math.hypot(tx1 - tx0, tz1 - tz0) > 95.0:
            continue
        y0w = gy0 + 6.55
        y1w = gy1 + 6.55
        # Ensure contact wire stays >= +5.45 m above any asphalt below its span
        midx, midz = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
        if sc.is_asphalt(midx, midz):
            ry = sc.road_y(midx, midz)
            if min(y0w, y1w) < ry + 5.45:
                y0w = max(y0w, ry + 5.55)
                y1w = max(y1w, ry + 5.55)
        w0 = sc.to_local(tx0, y0w, tz0)
        w1 = sc.to_local(tx1, y1w, tz1)
        sc.mesh.add_quad_auto_uv(
            (w0[0], w0[1] - 0.022, w0[2]),
            (w1[0], w1[1] - 0.022, w1[2]),
            (w1[0], w1[1] + 0.022, w1[2]),
            (w0[0], w0[1] + 0.022, w0[2]),
            "CatenaryWireDE", uv_scale=0.3,
        )


# ---------------------------------------------------------------------------
# Safe placement helpers
# ---------------------------------------------------------------------------
def _safe_spot(sc, wx, wz, bounds, pad_off=0.8, radius_check=1.4, polys=None, bld_margin=0.0):
    """Find nearby point inside bounds strictly clear of GM_ASPHALT by radius_check."""
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 0.9, 1.8, 2.8, 4.0, 5.5):
        for k in range(8 if rad > 0 else 1):
            ang = k * math.pi / 4.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
                    z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
                continue
            ok = True
            for r in (0.0, radius_check * 0.6, radius_check):
                for a in range(8):
                    if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if polys and bld_margin > 0.0 and _dist_to_polys(cx, cz, polys) < bld_margin:
                continue
            return (round(cx, 2), round(cz, 2))
    return None


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.5, polys=None, bld_margin=1.0, base_y_fn=None, **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check, polys=polys, bld_margin=bld_margin)
    if p is None:
        return None
    if base_y_fn is not None:
        try:
            by = base_y_fn(p[0], p[1])
            if by is not None:
                kwargs["base_y"] = float(by)
        except Exception:
            pass
    try:
        if getattr(fn, "__self__", None) is not None:
            return fn(p, **kwargs)
        return fn(sc, p, **kwargs)
    except Exception as exc:
        print(f"[KS-077][warn] prop {getattr(fn, '__name__', fn)} at {p}: {exc}", flush=True)
        return None


def _safe_tree(sc, wx, wz, bounds, placed_trees, polys=None, species="linden", scale=0.95, yaw=0.0, min_sep=8.5):
    p = _safe_spot(sc, wx, wz, bounds, pad_off=2.2, radius_check=2.0, polys=polys, bld_margin=3.1)
    if p is None:
        return False
    if _dist_to_polyline(p[0], p[1], TRAM_LINES) < 5.0:
        return False
    if _dist_to_poly(p[0], p[1], PLAT_POLY) < 5.0:
        return False
    for tx, tz in placed_trees:
        if math.hypot(p[0] - tx, p[1] - tz) < min_sep:
            return False
    try:
        sc.add_tree(p, species=species, scale=scale, yaw_deg=yaw)
        # register_tree omits 'species'; stamp it so register_sector_scenes emits the true species GLB
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = species
        placed_trees.append(p)
        return True
    except Exception:
        return False


def _safe_hedge(sc, pts, bounds, seed, polys=None, height=1.05, width=0.75, max_len=11.0):
    """Place trimmed privet hedge only on the longest asphalt/building-free contiguous sub-run."""
    x0b, x1b, z0b, z1b = bounds
    dens = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 1.0)))
        for k in range(n + 1):
            if i > 0 and k == 0:
                continue
            dens.append((x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n))
    runs = []
    cur = []
    for x, z in dens:
        ok = (not sc.is_asphalt(x, z)) and (x0b + 0.6 < x < x1b - 0.6 and z0b + 0.6 < z < z1b - 0.6)
        if ok:
            for r in (0.55, 1.05):
                for a in range(8):
                    if sc.is_asphalt(x + r * math.cos(a * math.tau / 8.0), z + r * math.sin(a * math.tau / 8.0)):
                        ok = False
                        break
                if not ok:
                    break
        if ok and polys and _dist_to_polys(x, z, polys) < 1.1:
            ok = False
        if ok and _dist_to_polyline(x, z, TRAM_LINES) < 2.0:
            ok = False
        if ok and _dist_to_poly(x, z, PLAT_POLY) < 1.3:
            ok = False
        if ok:
            cur.append((round(x, 2), round(z, 2)))
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    if not runs:
        return False
    best = max(runs, key=lambda r: len(r))
    if len(best) < 2:
        return False
    safe = [best[0]]
    acc = 0.0
    for p in best[1:]:
        d = math.hypot(p[0] - safe[-1][0], p[1] - safe[-1][1])
        if acc + d > max_len:
            break
        safe.append(p)
        acc += d
    if len(safe) < 6:  # at least ~5 m run
        return False
    try:
        sc.add_hedge(safe, height=height, width=width, style="privet_trimmed", seed=seed)
        return True
    except Exception as exc:
        print(f"[KS-077][warn] hedge {seed}: {exc}", flush=True)
        return False


def _safe_sidewalk(sc, bounds, pts, side=+1, width=2.2, sett_gutter=0.22):
    """Lay paver sidewalk + curb along a pre-verified smooth asphalt-free stretch."""
    x0b, x1b, z0b, z1b = bounds
    dens = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 0.8)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            dens.append((round(ax + (bx - ax) * t, 2), round(az + (bz - az) * t, 2)))
    if len(dens) < 2:
        return False
    for x, z in dens:
        if not (x0b + 0.8 < x < x1b - 0.8 and z0b + 0.8 < z < z1b - 0.8 and not sc.is_asphalt(x, z)):
            return False
    for i in range(len(dens) - 1):
        ax, az = dens[i]
        bx, bz = dens[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.2:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz * side, ux * side
        for dd in (-0.35, 0.0, width * 0.5, width + 0.15):
            if sc.is_asphalt(ax + nx * dd, az + nz * dd) or sc.is_asphalt(bx + nx * dd, bz + nz * dd):
                return False
    try:
        sc.add_sidewalk(dens, side=side, width=width, curb_h=0.12,
                        paver="concrete_block_de", sett_gutter=sett_gutter, guard_asphalt=True)
        EXTRA_WALK_LINES.append(dens)
        return True
    except Exception as exc:
        print(f"[KS-077][warn] sidewalk {pts[0]}: {exc}", flush=True)
        return False


def _registered_box_hits_asphalt(sc, cx, cz, L, W, box_yaw_deg):
    """True if any sampled point of a registered collision box (verify.py 3x3 grid + corners) lies on asphalt."""
    rad = math.radians(box_yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.48, -0.42, 0.0, 0.42, 0.48):
        for sv in (-0.48, -0.42, 0.0, 0.42, 0.48):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _safe_parked_car(sc, wx, wz, yaw, bounds, polys, style="sedan", color=(190, 193, 197),
                     placed_cars=None, pad_margin=2.2, allow_nudge=True):
    """Place a parked car/delivery van only on strictly off-asphalt ground clear of buildings,
    sidewalks, tram tracks and the tram platform (wheel_sink=0 via auto ground sampling)."""
    from mapkit.terrain_math import footprint_min_ground_y
    x0, x1, z0, z1 = bounds
    L, W = {"sedan": (4.46, 1.78), "wagon": (4.62, 1.80), "van": (4.95, 1.92)}.get(style, (4.46, 1.78))
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    off_list = (0.0, 1.2, 2.4, 3.8, 5.2) if allow_nudge else (0.0,)
    for off_r in off_list:
        for k in range(8 if off_r > 0 else 1):
            ang = k * math.pi / 4.0
            cx, cz = wx + off_r * math.cos(ang), wz + off_r * math.sin(ang)
            if not (x0 + pad_margin + 2.6 < cx < x1 - pad_margin - 2.6 and
                    z0 + pad_margin + 2.6 < cz < z1 - pad_margin - 2.6):
                continue
            pts = []
            for fx in (-0.5, -0.25, 0.0, 0.25, 0.5):
                for fz in (-0.5, 0.0, 0.5):
                    lx, lz = fx * L, fz * W
                    pts.append((cx + lx * c + lz * s, cz - lx * s + lz * c))
            ring_ok = not any(sc.is_asphalt(px, pz) for px, pz in pts)
            if ring_ok:
                for px, pz in pts[::3]:
                    for dx, dz in ((0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9)):
                        if sc.is_asphalt(px + dx, pz + dz):
                            ring_ok = False
                            break
                    if not ring_ok:
                        break
            if not ring_ok:
                continue
            if polys and _dist_to_polys(cx, cz, polys) < 2.8:
                continue
            if _dist_to_poly(cx, cz, PLAT_POLY) < 3.2:
                continue
            if _dist_to_polyline(cx, cz, TRAM_LINES) < 3.6:
                continue
            if any(_dist_to_polys(px, pz, polys) < 1.4 for px, pz in pts):
                continue
            if placed_cars and any(math.hypot(cx - px, cz - pz) < 3.6 for px, pz in placed_cars):
                continue
            if _dist_to_sidewalk_lines(cx, cz) < 3.4:
                continue
            # Cycle 6: exact audit collision-box grid check (box registered at yaw+90 by mapkit)
            if _registered_box_hits_asphalt(sc, cx, cz, L, W, float(yaw) + 90.0):
                continue
            try:
                gmin = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=0.5 * L * 0.75))
                if float(sc.ground_y(cx, cz)) - (gmin + 0.004) > 0.030:
                    continue
            except Exception:
                pass
            try:
                sc.add_parked_car((round(cx, 2), round(cz, 2)), float(yaw), style=style, color=color)
                if placed_cars is not None:
                    placed_cars.append((round(cx, 2), round(cz, 2)))
                return True
            except Exception as exc:
                print(f"[KS-077][warn] parked car at ({cx:.1f},{cz:.1f}): {exc}", flush=True)
                return False
    return False


PARKED_CARS = [
    # (x, z, yaw_deg, style, color_rgb) — pre-scanned clear off-asphalt bays
    # NW-west (Bauhaus / TOP-Auto forecourts)
    (5259.0, -9972.0, 0.0, "van", (228, 230, 232)),
    (5291.0, -9956.0, 0.0, "wagon", (28, 42, 78)),
    (5315.0, -9932.0, 0.0, "sedan", (222, 224, 226)),
    (5315.0, -9836.0, 0.0, "sedan", (142, 26, 26)),
    (5299.0, -9844.0, 0.0, "van", (205, 208, 210)),
    # NW-east (JYSK / Netto / Fressnapf lots)
    (5358.0, -9939.0, 0.0, "sedan", (168, 172, 176)),
    (5366.0, -9955.0, 0.0, "van", (230, 232, 234)),
    (5446.0, -9923.0, 0.0, "sedan", (38, 70, 128)),
    # NE-north
    (5718.0, -9816.0, 0.0, "sedan", (196, 198, 200)),
    (5750.0, -9792.0, 0.0, "van", (224, 226, 228)),
    # NE-south
    (5520.2, -10002.8, 0.0, "sedan", (212, 214, 216)),
    (5506.2, -10016.8, 0.0, "wagon", (26, 44, 86)),
    (5534.2, -9953.8, 0.0, "van", (232, 234, 236)),
    (5534.2, -10079.8, 0.0, "van", (198, 200, 202)),
    (5520.2, -10072.8, 0.0, "wagon", (58, 62, 68)),
    (5506.2, -10065.8, 0.0, "sedan", (226, 228, 230)),
    # SW (M10 / M30 works bays)
    (5206.2, -9703.8, 0.0, "sedan", (192, 194, 196)),
    (5220.2, -9710.8, 0.0, "van", (222, 224, 226)),
]


def _place_parked_cars(sc, bounds, polys, extra=None, allow_nudge=True):
    """Place curated + pre-scanned off-asphalt parked cars/vans within strict block bounds."""
    cnt = 0
    for wx, wz, yaw, style, col in PARKED_CARS:
        if not (bounds[0] + 5.0 < wx < bounds[1] - 5.0 and bounds[2] + 5.0 < wz < bounds[3] - 5.0):
            continue
        if _safe_parked_car(sc, wx, wz, yaw, bounds, polys, style=style, color=col, placed_cars=PLACED_CARS,
                            allow_nudge=allow_nudge):
            cnt += 1
    if extra:
        for wx, wz, yaw, style, col in extra:
            if not (bounds[0] + 5.0 < wx < bounds[1] - 5.0 and bounds[2] + 5.0 < wz < bounds[3] - 5.0):
                continue
            if _safe_parked_car(sc, wx, wz, yaw, bounds, polys, style=style, color=col, placed_cars=PLACED_CARS,
                                allow_nudge=allow_nudge):
                cnt += 1
    return cnt


def _safe_lamps(sc, pts, bounds, polys=None, spacing=30.0, height=7.8):
    for x, z in pts:
        p = _safe_spot(sc, x, z, bounds, radius_check=1.2, polys=polys, bld_margin=1.2)
        if p is None:
            continue
        if any(math.hypot(p[0] - lx, p[1] - lz) < 13.5 for lx, lz in PLACED_LAMPS):
            continue
        n_before = len(sc.lamp_positions)
        try:
            sc.add_lamp_row([p], spacing=spacing, style="de_galv_led", min_dedup_m=16.0, height=height)
            if len(sc.lamp_positions) > n_before:
                PLACED_LAMPS.append(tuple(sc.lamp_positions[-1]))
        except Exception as exc:
            print(f"[KS-077][warn] lamp {p}: {exc}", flush=True)


def _make_quad_rm(sc, wp, mat="RM_ZebraStripeDE"):
    lp = []
    for wx, wz in wp:
        ry = float(sc.road_y(wx, wz))
        lp.append(sc.to_local(wx, ry + 0.022, wz))
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if ny < 0.0:
        lp = [lp[0], lp[3], lp[2], lp[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _add_rm_stop_line(sc, cx, cz, perp_deg, length=3.6, width=0.42, segs=None):
    """Crisp German Haltlinie stop bar using RM_WhiteStripeDE (flush +0.022 m, tiles <= 0.68 m)."""
    dx, dz = math.cos(math.radians(perp_deg)), math.sin(math.radians(perp_deg))
    vx, vz = -dz, dx
    made = 0
    nseg = segs or max(1, int(math.ceil(length / 0.68)))
    for k in range(nseg):
        a = -length * 0.5 + length * k / nseg
        b = -length * 0.5 + length * (k + 1) / nseg
        wp = [
            (cx + dx * a - vx * width * 0.5, cz + dz * a - vz * width * 0.5),
            (cx + dx * b - vx * width * 0.5, cz + dz * b - vz * width * 0.5),
            (cx + dx * b + vx * width * 0.5, cz + dz * b + vz * width * 0.5),
            (cx + dx * a + vx * width * 0.5, cz + dz * a + vz * width * 0.5),
        ]
        if all(sc.is_asphalt(px, pz) for px, pz in wp):
            _make_quad_rm(sc, wp, "RM_WhiteStripeDE")
            made += 1
    return made


def _add_rm_arrow(sc, cx, cz, dir_deg, shaft_len=2.3, shaft_w=0.22, head_len=0.95, head_w=0.74):
    """German lane direction arrow using RM_WhiteStripeDE (+0.022 m, segments <= 0.70 m)."""
    dx, dz = math.cos(math.radians(dir_deg)), math.sin(math.radians(dir_deg))
    vx, vz = -dz, dx
    total = shaft_len + head_len
    s0 = -total * 0.5
    made = 0
    nseg = max(2, int(math.ceil(shaft_len / 0.68)))
    for k in range(nseg):
        a = s0 + shaft_len * k / nseg
        b = s0 + shaft_len * (k + 1) / nseg
        wp = [
            (cx + dx * a - vx * shaft_w, cz + dz * a - vz * shaft_w),
            (cx + dx * b - vx * shaft_w, cz + dz * b - vz * shaft_w),
            (cx + dx * b + vx * shaft_w, cz + dz * b + vz * shaft_w),
            (cx + dx * a + vx * shaft_w, cz + dz * a + vz * shaft_w),
        ]
        if all(sc.is_asphalt(px, pz) for px, pz in wp):
            _make_quad_rm(sc, wp, "RM_WhiteStripeDE")
            made += 1
    # arrowhead triangle (split into 2 small quads for clean terrain snapping)
    b0 = s0 + shaft_len - 0.05
    bm = s0 + shaft_len + head_len * 0.45
    tip = (cx + dx * (s0 + total), cz + dz * (s0 + total))
    for sgn in (-1.0, 1.0):
        lw0 = (cx + dx * b0 + vx * sgn * head_w, cz + dz * b0 + vz * sgn * head_w)
        lw1 = (cx + dx * b0 + vx * sgn * shaft_w, cz + dz * b0 + vz * sgn * shaft_w)
        mw0 = (cx + dx * bm + vx * sgn * head_w * 0.45, cz + dz * bm + vz * sgn * head_w * 0.45)
        if all(sc.is_asphalt(px, pz) for px, pz in (lw0, lw1, mw0)):
            wp = [lw1, mw0, (cx + dx * bm, cz + dz * bm), (cx + dx * b0, cz + dz * b0)]
            _make_quad_rm(sc, wp, "RM_WhiteStripeDE")
            made += 1
        if all(sc.is_asphalt(px, pz) for px, pz in (lw0, mw0, tip)):
            wp = [lw0, tip, tip, mw0]
            # use degenerate-safe tri via tiny inner quad
            wp2 = [lw0, (0.5 * (lw0[0] + tip[0]), 0.5 * (lw0[1] + tip[1])),
                   (0.5 * (mw0[0] + tip[0]), 0.5 * (mw0[1] + tip[1])), mw0]
            _make_quad_rm(sc, wp2, "RM_WhiteStripeDE")
            made += 1
    return made


def _add_rm_crosswalk(sc, cx, cz, walk_deg, length=8.0, width=3.0, stripes=5):
    """Crisp German zebra crossing using RM_ZebraStripeDE (+0.022 m flush, tiles <= 0.70 m).
    `walk_deg` is the pedestrian walking axis (across the carriageway)."""
    x0 = cx
    z0 = cz
    dx = math.cos(math.radians(walk_deg))
    dz = math.sin(math.radians(walk_deg))
    x1, z1 = x0 + dx * length, z0 + dz * length
    x0, z0 = x0 - dx * length * 0.5, z0 - dz * length * 0.5
    x1, z1 = x0 + dx * length, z0 + dz * length
    ddx, ddz = x1 - x0, z1 - z0
    L = math.hypot(ddx, ddz)
    if L < 1.5 or not sc.is_asphalt(cx, cz):
        return 0
    ux, uz = ddx / L, ddz / L
    vx, vz = -uz, ux
    W = float(width)
    pitch = L / max(1, stripes)
    bar_w = min(0.50, pitch * 0.55)
    nv_tiles = max(1, int(round(W / 0.70)))
    dtile = W / nv_tiles
    made = 0
    for b in range(stripes):
        u_c = (b + 0.5) * pitch
        ua, ub = u_c - bar_w * 0.5, u_c + bar_w * 0.5
        for tv in range(nv_tiles):
            va = -W * 0.5 + tv * dtile
            vb = va + dtile
            wp = [
                (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
            ]
            mx = sum(p[0] for p in wp) * 0.25
            mz = sum(p[1] for p in wp) * 0.25
            if not sc.is_asphalt(mx, mz):
                continue
            _make_quad_rm(sc, wp)
            made += 1
    return made


def _emit_stvo_sign(sc, pos_xz, yaw=0.0, code="Z205", height=2.2, base_y=None):
    """Grounded German StVO sign (pole + front atlas plate + dark back plate).
    Uses world->local consistently and has no detached clamp components."""
    from mapkit.props import STVO_ATLAS_UV
    from mapkit.terrain_math import footprint_min_ground_y
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    height = float(height)
    if base_y is not None:
        gmin = float(base_y)
    else:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45))
    anchor_y = gmin - 0.24
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_bot = anchor_y - sc.anchor_y
    z_g = gmin - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_ATLAS_UV.get(code) or STVO_ATLAS_UV["Z205"]
    u0, v0, u1, v1 = uv_rect
    plate_cz = z_g + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    front_d, back_d = 0.025, 0.008
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    sc.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ---------------------------------------------------------------------------
# Matched LoD2/OSM building builder (lean 3D fenestration on ALL 4 facades)
# ---------------------------------------------------------------------------
KEY_INDUSTRIAL = {
    "Alstom", "M10", "M30", "M100", "M101", "M58", "M72", "M16", "M17", "M14", "Einfahrt Nord",
}
KEY_SHOPS = {
    "Bauhaus", "JYSK", "Netto Marken-Discount", "Fressnapf", "TOP-Auto Service Center",
    "Spiegel-Shop Kassel", "Zweirad Schira", "DT Automobile Kassel", "M81", "Cafe",
}


def _pick_style(bld, idx, district, is_industrial, is_retail):
    nm = (bld.get("name") or "").strip()
    sh = (bld.get("shop_name") or "").strip()
    bm = (bld.get("building_material") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 10.0)

    if bm == "brick":
        return "brick_red_de", "flat", "roof_metal_de"
    if nm == "Bauhaus":
        return "plaster_cream_de", "flat", "roof_slate_de"
    if nm in ("JYSK", "TOP-Auto Service Center"):
        return "plaster_grey_de", "flat", "roof_metal_de"
    if nm == "Netto Marken-Discount":
        return "plaster_warm_de", "flat", "roof_metal_de"
    if nm == "Fressnapf":
        return "plaster_grey_de", "flat", "roof_slate_de"
    if is_industrial:
        walls = ["plaster_grey_de", "concrete_conc", "plaster_cream_de", "brick_sand_de"]
        return walls[idx % len(walls)], "flat", ("roof_metal_de" if idx % 3 else "roof_slate_de")
    if bt in ("garages", "garage", "greenhouse", "roof", "hut", "shed"):
        return "concrete_conc", "flat", "roof_metal_de"
    if bt in ("apartments", "residential", "house") or (h < 7.2 and area < 220 and district in ("ne", "se")):
        if bt == "apartments" or h >= 14.0:
            wall = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
            return wall, "gable", "roof_slate_de"
        wall = WALL_MATS[idx % len(WALL_MATS)]
        roof = "gable" if idx % 3 != 2 else "hip"
        roof_mat = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"
        return wall, roof, roof_mat
    if "gabled" in rs:
        return WALL_MATS[idx % len(WALL_MATS)], "gable", "roof_clay_de"
    if "flat" in rs or bt in ("retail", "commercial", "office", "kiosk"):
        return ("plaster_cream_de" if idx % 2 == 0 else "plaster_grey_de"), "flat", "roof_slate_de"
    if h <= 6.4 and area <= 260:
        return WALL_MATS[idx % len(WALL_MATS)], "gable", "roof_clay_de"
    walls = ["plaster_cream_de", "plaster_grey_de", "brick_sand_de", "plaster_warm_de"]
    return walls[idx % len(walls)], "flat", ("roof_metal_de" if area >= 350 else "roof_slate_de")


def _roof_inside_pts(fp, cx, cz, offsets):
    """Return world points guaranteed inside polygon and >= 1.0 m from its edges."""
    out = []
    n = len(fp)
    for ox, oz in offsets:
        px, pz = cx + ox, cz + oz
        if not _point_in_poly(px, pz, fp):
            continue
        dmin = 1e9
        for i in range(n):
            ax, az = fp[i]
            bx, bz = fp[(i + 1) % n]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz or 1.0
            t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
            d = math.hypot(px - (ax + t * dx), pz - (az + t * dz))
            if d < dmin:
                dmin = d
        if dmin >= 0.9:
            out.append((px, pz))
    return out


def _roof_pts_margin(fp, margin=2.6, step=11.0, max_pts=256):
    """Deterministic grid points inside polygon, >= margin from every edge, sorted center-out."""
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
    n = len(fp)
    out = []
    st = max(1.5, float(step))
    nx = max(1, int((x1 - x0) / st))
    nz = max(1, int((z1 - z0) / st))
    for ix in range(nx):
        px = x0 + (ix + 0.5) * (x1 - x0) / nx
        for iz in range(nz):
            pz = z0 + (iz + 0.5) * (z1 - z0) / nz
            if not _point_in_poly(px, pz, fp):
                continue
            dmin = 1e9
            for i in range(n):
                ax, az = fp[i]
                bx, bz = fp[(i + 1) % n]
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz or 1.0
                t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
                d = math.hypot(px - (ax + t * dx), pz - (az + t * dz))
                if d < dmin:
                    dmin = d
            if dmin >= margin:
                out.append((px, pz))
    out.sort(key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2)
    return out[:max_pts]


def _spread_pts(gpts, n, offset=0):
    """Pick n points evenly across the full center-out list (includes outer roof corners)."""
    if not gpts or n <= 0:
        return []
    m = len(gpts)
    if n >= m:
        return list(gpts)
    out = []
    for k in range(n):
        idx = int(math.floor((k + 0.5 + 0.13 * offset) * m / float(n))) % m
        out.append(gpts[idx])
    return out


def _dist_to_edges(px, pz, poly):
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz or 1.0
        t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
        d = math.hypot(px - (ax + t * dx), pz - (az + t * dz))
        if d < best:
            best = d
    return best


def _roof_box_fits(fp, px, pz, sx, sz, yaw, margin=0.9):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5
    for fx in (-hx, 0.0, hx):
        for fz in (-hz, 0.0, hz):
            if fx == 0.0 and fz == 0.0:
                continue
            wx = px + fx * c + fz * s
            wz = pz - fx * s + fz * c
            if not _point_in_poly(wx, wz, fp):
                return False
            if _dist_to_edges(wx, wz, fp) < margin:
                return False
    return True


def _add_roof_box_fit(sc, fp, px, pz, cy, sx, sy, sz, yaw, mat, margin=0.9):
    """Add a roof box only if its footprint fits inside the roof polygon; auto-shrinks/rotates.
    Returns the placed length (0.0 if it could not fit)."""
    for yaw_try in (yaw, yaw + math.pi * 0.5):
        for sc_len in (1.0, 0.82, 0.66, 0.50, 0.36):
            ln = sx * sc_len
            if _roof_box_fits(fp, px, pz, ln, sz, yaw_try, margin=margin):
                _add_box_rot(sc, px, cy, pz, ln, sy, sz, yaw_try, mat, skip_bottom=True)
                return ln
    return 0.0


def _fascia_box(sc, fr, ua, ub, ya, yb, d0, d1, mat_body, mat_front=None, uv_front=(0.0, 0.0, 1.0, 1.0), mat_top=None):
    """3D projecting fascia / sign box attached to a facade frame (front, top, bottom, 2 sides)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(a, b, c, d_, mat, out, uvs=None, uv_scale=0.5):
        if uvs is not None:
            lp = [sc.to_local(*pt) for pt in (a, b, c, d_)]
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            ol = (out[0], -out[2], out[1])
            u0_, v0_, u1_, v1_ = uvs
            if cn[0] * ol[0] + cn[1] * ol[1] + cn[2] * ol[2] >= 0.0:
                idxs = [sc.mesh.add_vert(*pt) for pt in lp]
                uvv = [(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)]
            else:
                idxs = [sc.mesh.add_vert(*pt) for pt in (lp[1], lp[0], lp[3], lp[2])]
                uvv = [(u1_, v0_), (u0_, v0_), (u0_, v1_), (u1_, v1_)]
            sc.mesh.add_face(idxs, mat, uvs=uvv, smooth=False)
        else:
            _wquad(sc, [a, b, c, d_], mat, out, uv_scale=uv_scale)

    # front face
    q(P(ua, ya, d1), P(ub, ya, d1), P(ub, yb, d1), P(ua, yb, d1),
      mat_front or mat_body, (nx, 0.0, nz), uvs=uv_front if mat_front else None)
    # top & bottom
    mt = mat_top or mat_body
    q(P(ua, yb, d0), P(ub, yb, d0), P(ub, yb, d1), P(ua, yb, d1), mt, (0.0, 1.0, 0.0))
    q(P(ua, ya, d0), P(ub, ya, d0), P(ub, ya, d1), P(ua, ya, d1), mat_body, (0.0, -1.0, 0.0))
    # ends
    q(P(ua, ya, d0), P(ua, yb, d0), P(ua, yb, d1), P(ua, ya, d1), mat_body, (-ux, 0.0, -uz))
    q(P(ub, ya, d0), P(ub, yb, d0), P(ub, yb, d1), P(ub, ya, d1), mat_body, (ux, 0.0, uz))


def _add_bh_shelf_bay(sc, fr, u0, u1, y0, y1, d_back, d_front, ncartons=4):
    """Cycle 7/8: real 3D gondola shelving inside a Bauhaus storefront reveal (back panel, 3 shelf boards,
    front lips and mini product cartons) for true parallax behind the glazing."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(a, b, c, d_, mat, out):
        _wquad(sc, [P(*a), P(*b), P(*c), P(*d_)], mat, out, uv_scale=0.6)

    # dark back panel inside the reveal
    q((u0, y0, d_back), (u1, y0, d_back), (u1, y1, d_back), (u0, y1, d_back), "BauhausShelfSteelDE", (nx, 0.0, nz))
    # side cheeks of shelving unit
    for uu, sg in ((u0, -1.0), (u1, 1.0)):
        q((uu, y0, d_back), (uu, y0, d_front), (uu, y1, d_front), (uu, y1, d_back), "BauhausShelfSteelDE", (ux * sg, 0.0, uz * sg))
    # 3 shelf boards: top surface + front lip
    ys = (y0 + 0.42, y0 + 0.92, y1 - 0.42)
    cols = ("TruckBoxWhiteDE", "BauhausAccentDE", "TruckBoxRedDE", "TruckBoxBlueDE", "TruckBoxWhiteDE")
    for si, ysx in enumerate(ys):
        q((u0, ysx, d_back), (u1, ysx, d_back), (u1, ysx, d_front), (u0, ysx, d_front), "plaster_warm_de", (0.0, 1.0, 0.0))
        q((u0, ysx - 0.06, d_front), (u1, ysx - 0.06, d_front), (u1, ysx, d_front), (u0, ysx, d_front), "BauhausShelfSteelDE", (nx, 0.0, nz))
        # product blocks: mini cartons per shelf, front + top only
        nb = int(ncartons)
        bw = (u1 - u0) / nb
        for bi in range(nb):
            ua = u0 + bw * bi + 0.08
            ub = u0 + bw * (bi + 1) - 0.10
            bh = 0.22 + 0.07 * ((bi + si) % 3)
            yb = ysx
            col = cols[(bi + si * 2 + int(abs(u0 * 7))) % len(cols)]
            q((ua, yb, d_front - 0.02), (ub, yb, d_front - 0.02), (ub, yb + bh, d_front - 0.02), (ua, yb + bh, d_front - 0.02),
              col, (nx, 0.0, nz))
            q((ua, yb + bh, d_front - 0.02), (ub, yb + bh, d_front - 0.02), (ub, yb + bh, d_back + 0.04), (ua, yb + bh, d_back + 0.04),
              col, (0.0, 1.0, 0.0))


def _emit_bh_letters(sc, fr, uc, y_mid, hgt, d_back, d_front, mat="BauhausLetterDE"):
    """Bold 3D extruded white channel-letter 'BAUHAUS' logo projected from a facade frame."""
    # unit letter box: width 0.68, height 1.0, stroke thickness 0.22 ; patterns in fractional (x, y) coords (y up 0..1, x 0..0.68)
    W = 0.84
    st = 0.27
    pats = {
        "B": [(0.0, st, 0.0, 1.0), (0.0, W, 1.0 - st, 1.0), (0.0, W, 0.0, st),
              (W - st, W, 0.55, 1.0 - st), (W - st, W, st, 0.45), (0.0, W, 0.37, 0.55)],
        "A": [(0.0, st, 0.0, 0.78), (W - st, W, 0.0, 0.78), (0.0, W, 1.0 - st, 1.0),
              (0.0, W, 0.36, 0.54), (0.0, st, 0.78, 1.0), (W - st, W, 0.78, 1.0)],
        "U": [(0.0, st, 0.0, 1.0), (W - st, W, 0.0, 1.0), (0.0, W, 0.0, st)],
        "H": [(0.0, st, 0.0, 1.0), (W - st, W, 0.0, 1.0), (0.0, W, 0.40, 0.60)],
        "S": [(0.0, W, 1.0 - st, 1.0), (0.0, st, 0.52, 1.0), (0.0, W, 0.40, 0.60),
              (W - st, W, 0.0, 0.48), (0.0, W, 0.0, st)],
    }
    word = "BAUHAUS"
    gap = 0.20
    total_w = len(word) * W + (len(word) - 1) * gap
    x0 = uc - 0.5 * total_w * hgt
    y0 = y_mid - 0.5 * hgt
    for ci, ch in enumerate(word):
        bx = x0 + ci * (W + gap) * hgt
        for (lx0, lx1, ly0, ly1) in pats[ch]:
            ua = bx + lx0 * hgt; ub = bx + lx1 * hgt
            ya = y0 + ly0 * hgt; yb = y0 + ly1 * hgt
            _fascia_box(sc, fr, ua, ub, ya, yb, d_back, d_front, mat, mat_top=mat)


def _in_b(bounds, x, z, margin=0.0):
    x0, x1, z0, z1 = bounds
    return (x0 + margin <= x < x1 - margin) and (z0 + margin <= z < z1 - margin)


def _add_cart_corral(sc, wx, wz, yaw, length=5.2, width=1.15):
    """Bauhaus steel shopping-cart corral: corner/mid posts, twin side rails, branded end panels."""
    gy = float(sc.ground_y(wx, wz))
    c, s = math.cos(yaw), math.sin(yaw)
    lx_h, lz_h = length * 0.5, width * 0.5

    def wp(lx, lz):
        return (wx + lx * c + lz * s, wz - lx * s + lz * c)

    post_pts = [(-lx_h, -lz_h), (-lx_h, lz_h), (lx_h, -lz_h), (lx_h, lz_h), (0.0, -lz_h), (0.0, lz_h)]
    for plx, plz in post_pts:
        px, pz = wp(plx, plz)
        lx_, ly_, lz_ = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(lx_, ly_, lz_ - 0.18, lz_ + 0.98, 0.04, "GalvSteelDE", segs=6, cap_top=True)
    # twin horizontal rails each side
    for side in (-1.0, 1.0):
        for ry in (0.50, 0.90):
            px, pz = wp(0.0, side * lz_h)
            _add_box_rot(sc, px, gy + ry, pz, length, 0.045, 0.045, yaw + math.pi * 0.5, "GalvSteelDE", skip_bottom=True)
    # end panels + mid divider panel (red branded faces on ends)
    for sx_, mat in ((-lx_h, "BauhausRedDE"), (lx_h, "BauhausRedDE")):
        px, pz = wp(sx_, 0.0)
        _add_box_rot(sc, px, gy + 0.54, pz, 0.05, 0.78, width - 0.06, yaw + math.pi * 0.5, mat)
    px, pz = wp(0.0, 0.0)
    _add_box_rot(sc, px, gy + 0.52, pz, 0.035, 0.72, width - 0.08, yaw + math.pi * 0.5, "GalvSteelDE")
    # low retaining sills at base of end panels
    for sx_ in (-lx_h, lx_h):
        px, pz = wp(sx_, 0.0)
        _add_box_rot(sc, px, gy + 0.07, pz, 0.12, 0.14, width, yaw + math.pi * 0.5, "concrete_conc")


def _polys_overlap(a, b, pad=0.05):
    ax0, ax1, az0, az1 = _bbox_of(a)
    bx0, bx1, bz0, bz1 = _bbox_of(b)
    if min(ax1, bx1) - max(ax0, bx0) <= pad or min(az1, bz1) - max(az0, bz0) <= pad:
        return False
    for p in a:
        if _point_in_poly(p[0], p[1], b):
            return True
    for p in b:
        if _point_in_poly(p[0], p[1], a):
            return True
    def seg_ix(p1, p2, p3, p4):
        def ccw(A, B, C):
            return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])
        return ccw(p1, p3, p4) != ccw(p2, p3, p4) and ccw(p1, p2, p3) != ccw(p1, p2, p4)
    for i in range(len(a)):
        p1, p2 = a[i], a[(i + 1) % len(a)]
        for j in range(len(b)):
            if seg_ix(p1, p2, b[j], b[(j + 1) % len(b)]):
                return True
    return False


def _add_dormer(sc, bld_h, edge_key, uc, wd, short_span, wall_mat, roof_mat, frame_mat):
    """Gabled street-facing roof dormer with proud-framed 3D window on a pitched roof slope."""
    fr = bld_h.faces[str(edge_key)]
    L = fr["L"]
    if L < 5.5:
        return False
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    roof_h = float(getattr(bld_h, "roof_h", 2.2))
    eave_y = float(bld_h.eave_y)
    u_c = max(0.9, min(L - 0.9, uc))
    wd = min(1.75, max(1.0, wd))
    d_front = 0.58
    dd = min(1.85, max(1.0, short_span * 0.24))
    denom = short_span * 0.5 + 0.32

    def y_roof(d_in):
        return (eave_y - 0.08) + (roof_h + 0.08) * (d_in + 0.32) / denom

    y_base = y_roof(d_front)
    gh = min(0.46, wd * 0.28)
    dh = min(1.42, max(0.95, roof_h * 0.52))
    max_dh = (eave_y + roof_h - 0.12 - gh) - y_base
    dh = min(dh, max_dh)
    if dh < 0.80:
        return False
    y_top = y_base + dh
    y_bot = y_base - 0.45

    def Pp(u, y, d_in):
        return (p0x + ux * u - nx * d_in, y, p0z + uz * u - nz * d_in)

    # front face
    _wquad(sc, [Pp(u_c - wd * 0.5, y_bot, d_front), Pp(u_c + wd * 0.5, y_bot, d_front),
                Pp(u_c + wd * 0.5, y_top, d_front), Pp(u_c - wd * 0.5, y_top, d_front)],
           wall_mat, (nx, 0.0, nz), uv_scale=0.5)
    # side cheeks
    _wquad(sc, [Pp(u_c + wd * 0.5, y_bot, d_front + dd), Pp(u_c + wd * 0.5, y_bot, d_front),
                Pp(u_c + wd * 0.5, y_top, d_front), Pp(u_c + wd * 0.5, y_top, d_front + dd)],
           wall_mat, (ux, 0.0, uz), uv_scale=0.5)
    _wquad(sc, [Pp(u_c - wd * 0.5, y_bot, d_front), Pp(u_c - wd * 0.5, y_bot, d_front + dd),
                Pp(u_c - wd * 0.5, y_top, d_front + dd), Pp(u_c - wd * 0.5, y_top, d_front)],
           wall_mat, (-ux, 0.0, -uz), uv_scale=0.5)
    # gable triangles
    apex_f = Pp(u_c, y_top + gh, d_front)
    apex_b = Pp(u_c, y_top + gh, d_front + dd)
    _wtri(sc, [Pp(u_c + wd * 0.5, y_top, d_front), Pp(u_c - wd * 0.5, y_top, d_front), apex_f],
          wall_mat, (nx, 0.0, nz), uv_scale=0.5)
    _wtri(sc, [Pp(u_c + wd * 0.5, y_top, d_front + dd), Pp(u_c - wd * 0.5, y_top, d_front + dd), apex_b],
          wall_mat, (-nx, 0.0, -nz), uv_scale=0.5)
    # two mini roof slopes
    ov = 0.08
    lf0 = Pp(u_c - wd * 0.5 - ov, y_top, d_front - ov)
    lr0 = Pp(u_c - wd * 0.5 - ov, y_top, d_front + dd + ov)
    rf0 = Pp(u_c + wd * 0.5 + ov, y_top, d_front - ov)
    rr0 = Pp(u_c + wd * 0.5 + ov, y_top, d_front + dd + ov)
    r_f = Pp(u_c, y_top + gh + 0.03, d_front - ov)
    r_r = Pp(u_c, y_top + gh + 0.03, d_front + dd + ov)
    _wquad(sc, [lf0, lr0, r_r, r_f], roof_mat, (-ux - 0.4 * nx, 0.8, -uz - 0.4 * nz), uv_scale=0.5)
    _wquad(sc, [rf0, rr0, r_r, r_f], roof_mat, (ux - 0.4 * nx, 0.8, uz - 0.4 * nz), uv_scale=0.5)
    # front window frame
    fr_d = {
        "p0": (p0x + ux * (u_c - wd * 0.5) - nx * d_front, p0z + uz * (u_c - wd * 0.5) - nz * d_front),
        "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": wd,
    }
    ww = min(0.88, wd * 0.52)
    wh = min(0.86, max(0.55, dh - 0.34))
    if ww > 0.5 and wh > 0.5:
        _emit_window(sc, fr_d, wd * 0.5, y_base + 0.14, ww, wh, frame_mat, wall_mat, style="simple")
    return True


def _build_one_wing(sc, bld, fp, idx, district, block_id, bounds, polys=None):
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    area = abs(_poly_area(fp))
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    btype = (bld.get("building_type") or "").lower()
    shop_name = (bld.get("shop_name") or "").strip()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()

    is_industrial = (name in KEY_INDUSTRIAL) or btype in ("industrial", "warehouse", "roof") or (
        area >= 650.0 and btype not in ("retail",))
    is_retail = (name in KEY_SHOPS) or btype in ("retail", "kiosk")
    is_resid = btype in ("residential", "apartments", "house") or h_total >= 11.0 and area < 700.0 and district == "ne"

    wall_mat, roof, roof_mat = _pick_style(bld, idx, district, is_industrial, is_retail)
    # Widen pitched roofs to mixed residential / small Hesse works houses (non-quad upgraded via OBB below)
    prefer_pitched = (not is_industrial) and (not is_retail) and (
        btype in ("apartments", "residential", "house")
        or (btype in ("yes", "shed") and h_total <= 10.8 and area <= 340.0 and district in ("ne", "nw", "se"))
    )
    if prefer_pitched and roof == "flat":
        roof = "gable" if (idx % 2 == 0 or btype == "apartments") else "hip"
        roof_mat = "roof_clay_de" if idx % 2 == 0 else "roof_slate_de"
    if n_edges != 4 and roof != "flat":
        rect_fp = _try_rect_fp(sc, fp, bounds, min_area=24.0)
        if rect_fp is not None and polys is not None and any(_polys_overlap(rect_fp, q, pad=0.06) for q in polys):
            rect_fp = None
        if rect_fp is not None:
            fp = rect_fp
            n_edges = 4
            cx, cz = _poly_centroid(fp)
            area = abs(_poly_area(fp))
        else:
            roof, roof_mat = "flat", "roof_slate_de"

    # ---- floor / height calculation matching BuildingHandle roof rise ----
    if roof == "flat":
        roof_add = 0.55
        if h_total > 14.0:
            floor_h = 3.15
        else:
            floor_h = 2.95
        floors = max(1, int(round((h_total - 0.65 - 0.45) / floor_h)))
        if floors == 1:
            floor_h = max(2.20, h_total - 0.65 - 0.45)
        else:
            floor_h = max(2.55, (h_total - 0.65 - 0.45) / floors)
    else:
        try:
            c4, m4 = kbk.oriented_rect_from_poly(fp)
            short_span = min(float(m4.get("length", 10.0)), float(m4.get("width", 10.0)))
        except Exception:
            short_span = 10.0
        roof_h_est = min(3.6, max(1.6, short_span * 0.30)) if roof == "gable" else min(3.4, max(1.5, short_span * 0.28))
        roof_add = roof_h_est
        base_fh = 2.95 if h_total > 8.0 else 2.80
        floors = max(1, min(6, int(round((h_total - 0.65 - roof_h_est) / base_fh))))
        floor_h = max(2.45, (h_total - 0.65 - roof_h_est) / floors)

    bld_h = sc.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_{idx:03d}",
    )

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    # Named retail shopfront only on true retail/commercial shops (not industrial hall IDs)
    shop_on_main = bool(shop_name) and is_retail and (name not in KEY_INDUSTRIAL) and name != "Bauhaus" and edge_lens[0][1] >= 8.0
    has_shop = False
    if shop_on_main:
        try:
            sign = shop_name[:22].upper()
            awning = (152, 34, 34) if (idx % 2 == 0 or name == "Bauhaus") else None
            bld_h.add_shopfront(
                str(main_edge),
                ground_h=min(3.45, max(2.15, floor_h - 0.10)),
                sign_text=sign,
                awning_color=awning,
                frame_mat="DarkMetalFrameDE",
                margin_ratio=0.05,
            )
            has_shop = True
        except Exception:
            has_shop = False

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_hall = is_industrial and area >= 250.0
    is_small = (not is_hall) and area < 185.0
    is_apartments = (btype == "apartments") or (h_total >= 16.0 and area < 700.0)

    # ---- emit fenestration on ALL edges (zero blank walls) ----
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.4:
            continue
        is_main = (ei == main_edge)

        if is_hall:
            # Industrial halls: ribbon glazing bands + rolling steel garage doors on ground floor
            bay_w = 16.0 if is_main else 21.0
            nb = max(1, min(8 if is_main else 6, int(round(L / bay_w))))
            u_off = 0.85
            usable = max(1.0, L - 2.0 * u_off)
            bw = usable / nb
            wh = min(1.45, max(0.75, floor_h - 1.25))
            # rolling doors on main edge (bays 0..1) and some secondary long edges
            n_doors = 0
            if is_main and L >= 11.0:
                n_doors = min(nb, 2 if L >= 26.0 else 1)
            elif (ei == second_edge) and L >= 18.0 and (idx % 2 == 0):
                n_doors = 1
            elif L >= 24.0 and (ei % 4 == 0) and (idx % 3 == 0):
                n_doors = 1
            door_w = min(4.0, max(2.6, bw * 0.42))
            door_h = min(3.65, max(2.45, floor_h - 0.32))
            for b in range(nb):
                uc = u_off + bw * (b + 0.5)
                if b < n_doors and not (has_shop and is_main):
                    _emit_garage_door(sc, fr, uc, min(door_w, bw * 0.72), door_h, frame_mat=frame_mat)
                    start_fl = 1
                    # cheap wall infill skip: ribbon band starts above door on same bay
                else:
                    start_fl = 1 if (has_shop and is_main) else 0
                # On bays with garage doors, only emit upper-floor ribbon (skip ground floor ribbon above door)
                rw = bw * 0.74
                for fl in range(start_fl, floors):
                    fl_y0 = bld_h.plinth_top_y + fl * floor_h
                    wy0 = fl_y0 + max(0.55, (floor_h - wh) * 0.55)
                    if wy0 + wh > bld_h.eave_y - 0.30:
                        wy0 = max(fl_y0 + 0.25, bld_h.eave_y - 0.30 - wh)
                    if wy0 < bld_h.plinth_top_y + 0.20:
                        continue
                    _emit_ribbon_strip(sc, fr, uc - rw * 0.5, uc + rw * 0.5, wy0, wh, frame_mat=frame_mat)
            continue

        # Non-hall buildings: 3D Germanic windows
        if name == "Bauhaus" and not is_main and L >= 18.0:
            # Bauhaus secondary long faces get the dedicated continuous glazing wrap in roof/brand pass
            continue
        if is_small:
            bay_w = 9.2 if is_main else 13.5
            max_bays = 2 if is_main else 1
        elif is_apartments:
            bay_w = 7.4 if is_main else 9.0
            max_bays = 3 if is_main else 2
        else:
            bay_w = 8.2 if is_main else 11.4
            max_bays = 2 if (is_main and area < 600) else (3 if is_main else 2)
        u_off = 0.85
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(max_bays, int(round(usable / bay_w))))
        start_fl = 1 if ((has_shop or name == "Bauhaus") and is_main) else 0
        if floors <= start_fl:
            continue
        ww = min(1.70 if is_apartments else (1.48 if is_main else 1.22), (usable / max(1, nb)) * 0.46)
        wh = min(1.60 if is_apartments else 1.42, floor_h - 0.95)
        if wh < 0.55:
            continue
        wstyle = "casement" if (is_main and (is_apartments or idx % 3 == 0)) else "simple"
        if is_main and idx % 7 == 0 and not is_apartments:
            wstyle = "raffstore"
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.80
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.28, bld_h.eave_y - 0.22 - wh)
            if wy0 < bld_h.plinth_top_y - 0.05:
                continue
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style=wstyle)

    # Large rolling door for industrial named halls without shopfront (e.g. M101 / M14)
    if is_industrial and not is_hall and not has_shop and edge_lens[0][1] >= 8.0 and floors >= 1:
        try:
            fr0 = bld_h.faces[str(main_edge)]
            _emit_garage_door(sc, fr0, fr0["L"] * 0.5, min(4.2, fr0["L"] * 0.32),
                              min(3.6, max(2.4, floor_h - 0.3)), frame_mat=frame_mat)
        except Exception:
            pass

    # Entrance door portal on non-shop residential/commercial buildings (lean)
    if (not has_shop and not is_hall and floors >= 1 and edge_lens[1][1] >= 6.5 and idx % 2 == 0):
        try:
            fr2 = bld_h.faces[str(second_edge)]
            _emit_door(sc, fr2, fr2["L"] * 0.5, floor_h, frame_mat="DarkMetalFrameDE")
        except Exception:
            pass

    # Balconies on apartments / 19.4m towers
    if is_apartments and floors >= 3:
        try:
            _add_tower_balconies(sc, bld_h, second_edge, floors, floor_h, idx)
        except Exception:
            pass

    # ---- roof clutter (all strictly within footprint & supported on roof) ----
    try:
        roof_top_box = bld_h.eave_y + 0.50  # parapet top = eave + 0.55
        if roof == "flat":
            # --- BAUHAUS hero: stepped red relief fascia + 3D extruded channel letters + warm lit storefront ---
            if name == "Bauhaus":
                _ensure_custom_tex(sc)
                logo_key = "ShopSign_ks077_bh_logo"
                show_key = "ShopSign_ks077_bh_showroom_v6"
                int_key = "ShopSign_ks077_bh_interior_v6"
                red_key = sc.mat_bank.make_shop_sign_tex("BAUHAUS", bg_rgb=(176, 24, 22), fg_rgb=(250, 248, 244))
                eave_y = float(bld_h.eave_y)
                for fi in range(n_edges):
                    fr = bld_h.faces[str(fi)]
                    Lf = fr["L"]
                    if Lf < 18.0:
                        continue
                    is_main_face = (fi == main_edge)
                    # stepped red relief fascia: dark drip trim + main red band + raised red cap step
                    _fascia_box(sc, fr, 0.8, Lf - 0.8, eave_y + 0.18, eave_y + 0.30, 0.10, 0.58, "DarkMetalFrameDE", mat_top="DarkMetalFrameDE")
                    _fascia_box(sc, fr, 1.0, Lf - 1.0, eave_y + 0.30, eave_y + 1.82, 0.10, 0.56, "BauhausRedDE", mat_top="BauhausRedDE")
                    _fascia_box(sc, fr, 1.0, Lf - 1.0, eave_y + 1.82, eave_y + 1.94, 0.10, 0.66, "BauhausRedDE", mat_top="BauhausAccentDE")
                    # raised red relief backing panels (plain red so only the extruded 3D letters read)
                    npan = max(1, int(Lf // 33.0))
                    pw = min(12.2, Lf / npan * 0.54)
                    for pi in range(npan):
                        uc = Lf * (pi + 0.5) / npan
                        _fascia_box(sc, fr, uc - pw * 0.5, uc + pw * 0.5, eave_y + 0.42, eave_y + 1.72,
                                    0.56, 0.72, "BauhausRedDE", mat_front="BauhausRedDE", mat_top="DarkMetalFrameDE")
                        # bold 3D extruded white channel letters proud of the relief panel (fill ~85% of panel width)
                        _emit_bh_letters(sc, fr, uc, eave_y + 1.07, 1.12, 0.72, 0.97, mat="BauhausLetterDE")
                    # warm lit glazed storefront wrap on secondary long faces
                    if not is_main_face:
                        bay_w = 9.5
                        nb = max(1, min(9, int(round((Lf - 2.4) / bay_w))))
                        usable = max(1.0, Lf - 2.4)
                        bw = usable / nb
                        for b in range(nb):
                            uc = 1.2 + bw * (b + 0.5)
                            # Cycle 6: recessed backdrop (d=0.16) behind glazing at d=0.21 for real parallax
                            _quad_face(sc, fr, uc - bw * 0.40, uc + bw * 0.40, bld_h.plinth_top_y + 0.55,
                                       bld_h.plinth_top_y + 2.85, 0.16,
                                       show_key if b % 3 else int_key, uv=(0.0, 0.0, 1.0, 1.0))
                            _quad_face(sc, fr, uc - bw * 0.40, uc + bw * 0.40, bld_h.plinth_top_y + 0.55,
                                       bld_h.plinth_top_y + 2.85, 0.21, "BusShelterGlassDE")
                            for du in (-bw * 0.40, bw * 0.40):
                                _quad_face(sc, fr, uc + du - 0.08, uc + du + 0.08, bld_h.plinth_top_y + 0.45,
                                           bld_h.plinth_top_y + 2.95, 0.25, "DarkMetalFrameDE")
                            _quad_face(sc, fr, uc - bw * 0.42, uc + bw * 0.42, bld_h.plinth_top_y + 2.86,
                                       bld_h.plinth_top_y + 2.98, 0.26, "DarkMetalFrameDE")
                            for fl in range(1, floors):
                                wy0 = bld_h.plinth_top_y + fl * floor_h + max(0.55, (floor_h - 1.35) * 0.50)
                                if wy0 + 1.35 > bld_h.eave_y - 0.35:
                                    wy0 = bld_h.eave_y - 0.35 - 1.35
                                _emit_ribbon_strip(sc, fr, uc - bw * 0.40, uc + bw * 0.40, wy0, 1.35, frame_mat="DarkMetalFrameDE")
                # high-mast parking-lot lighting on Bauhaus forecourt (verified off-asphalt & inside block)
                for mx, mz in [(5300.0, -9930.0), (5290.0, -9950.0), (5310.0, -9900.0)]:
                    if not (bounds[0] + 2.0 < mx < bounds[1] - 2.0 and bounds[2] + 2.0 < mz < bounds[3] - 2.0):
                        continue
                    if sc.is_asphalt(mx, mz) or _dist_to_poly(mx, mz, fp) < 1.8:
                        continue
                    gy = float(sc.ground_y(mx, mz))
                    lx, ly, lz = sc.to_local(mx, gy, mz)
                    sc.mesh.add_cylinder_world(lx, ly, lz - 0.7, lz + 11.5, 0.11, "GalvSteelDE", segs=6, cap_top=True)
                    _add_box_rot(sc, mx, gy + 11.4, mz, 1.5, 0.16, 0.55, 0.0, "IndustrialTrimDE", skip_bottom=True)
                    _add_box_rot(sc, mx, gy + 11.26, mz, 1.1, 0.10, 0.38, 0.0, "GalvSteelDE", skip_bottom=True)
                # --- Main-face warm lit showroom storefront + entrance glass vestibule + cantilever canopy ---
                fr_m = bld_h.faces[str(main_edge)]
                Lm = fr_m["L"]
                ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
                p0x, p0z = fr_m["p0"]
                if Lm >= 60.0:
                    uc = Lm * 0.50
                    yaw_f = math.atan2(-uz, ux)
                    gx0, gz0 = p0x + ux * uc, p0z + uz * uc
                    gy = float(sc.ground_y(gx0 + nx * 2.0, gz0 + nz * 2.0))
                    v_top = bld_h.plinth_top_y + floor_h - 0.12
                    v_bot = gy - 0.18
                    hw, dp = 5.0, 3.55
                    # storefront glazing band (skip bays under the entrance vestibule footprint)
                    sf_y0 = bld_h.plinth_top_y + 0.30
                    sf_y1 = bld_h.plinth_top_y + 2.86
                    margin = 3.4
                    nbay = 12
                    bw = (Lm - 2.0 * margin) / nbay
                    for bi in range(nbay):
                        bu0 = margin + bi * bw
                        bu1 = bu0 + bw
                        if bu1 > uc - hw - 0.30 and bu0 < uc + hw + 0.30:
                            # leave center bays open for the glass entrance vestibule (backdrop built inside it)
                            continue
                        mat_bay = show_key if bi % 3 != 1 else int_key
                        # Cycle 6: deeper storefront reveal - recessed interior backdrop (d=0.22) behind glass at d=0.27,
                        # with protruding dark door-jamb portals & display plinths for real 3D parallax
                        _quad_face(sc, fr_m, bu0, bu1, bld_h.plinth_top_y + 0.04, sf_y0, 0.05, "plinth_dark_de")
                        _quad_face(sc, fr_m, bu0 + 0.10, bu1 - 0.10, sf_y0, sf_y1, 0.22, mat_bay, uv=(0.0, 0.0, 1.0, 1.0))
                        # side reveal walls closing the gap between wall plane (0.04) and recessed backdrop (0.22)
                        for du_r, out_r in ((bu0 + 0.10, 1.0), (bu1 - 0.10, -1.0)):
                            _quad_face(sc, fr_m, du_r - 0.04, du_r + 0.04, sf_y0, sf_y1, 0.13, "plaster_warm_de")
                        _quad_face(sc, fr_m, bu0 + 0.10, bu1 - 0.10, sf_y0 - 0.02, sf_y0 + 0.06, 0.13, "plinth_dark_de")
                        _quad_face(sc, fr_m, bu0 + 0.10, bu1 - 0.10, sf_y0, sf_y1, 0.27, "BusShelterGlassDE")
                        # protruding dark aluminum door-frame portal (jambs + lintel project to d=0.34)
                        for du in (0.0, bw):
                            _fascia_box(sc, fr_m, bu0 + du - 0.085, bu0 + du + 0.085, bld_h.plinth_top_y + 0.04, sf_y1 + 0.10, 0.05, 0.34, "DarkMetalFrameDE")
                        _fascia_box(sc, fr_m, bu0 - 0.085, bu1 + 0.085, sf_y1 - 0.02, sf_y1 + 0.12, 0.05, 0.38, "DarkMetalFrameDE")
                        # center mullion & transom bars at glass plane
                        _quad_face(sc, fr_m, bu0 + bw * 0.5 - 0.06, bu0 + bw * 0.5 + 0.06, bld_h.plinth_top_y + 0.04, sf_y1 + 0.06, 0.315, "DarkMetalFrameDE")
                        _quad_face(sc, fr_m, bu0, bu1, sf_y0 - 0.08, sf_y0 + 0.02, 0.30, "DarkMetalFrameDE")
                        # Cycle 8: real 3D gondola shelving inside EVERY non-vestibule show bay
                        # (the 3 original hero bays keep 4 cartons/shelf; the other 7 bays use 3/shelf for budget)
                        if bi in (1, 4, 9):
                            _add_bh_shelf_bay(sc, fr_m, bu0 + 0.30, bu1 - 0.30, sf_y0, sf_y1 - 0.06, 0.215, 0.16, ncartons=4)
                        else:
                            _add_bh_shelf_bay(sc, fr_m, bu0 + 0.30, bu1 - 0.30, sf_y0, sf_y1 - 0.06, 0.215, 0.16, ncartons=3)

                    def VP(u, y, d):
                        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

                    # continuous projecting red steel entrance canopy / awning across the storefront
                    aw_y = bld_h.plinth_top_y + floor_h + 0.04
                    aw_d, aw_drop = 1.25, 0.20
                    _wquad(sc, [VP(margin, aw_y, 0.10), VP(Lm - margin, aw_y, 0.10),
                                VP(Lm - margin, aw_y - aw_drop, 0.10 + aw_d), VP(margin, aw_y - aw_drop, 0.10 + aw_d)],
                           "RedSteelDE", (nx * 0.35, 1.0, nz * 0.35), uv_scale=0.5)
                    # Cycle 5: light non-emissive soffit panels + aligned light strips under the canopy
                    # (brightens the storefront band at 24 m without any emission)
                    soff_hw = aw_d * 0.5
                    for bi in range(nbay):
                        bu0 = margin + bi * bw + 0.25
                        bu1 = bu0 + bw - 0.50
                        if bu1 > uc - hw - 0.30 and bu0 < uc + hw + 0.30:
                            continue
                        d_mid = 0.10 + 0.5 * aw_d
                        y_mid_under = aw_y - 0.5 * aw_drop - 0.035
                        # full-bay light soffit fascia panel (faces downward)
                        _wquad(sc, [VP(bu0, y_mid_under, 0.18), VP(bu1, y_mid_under, 0.18),
                                    VP(bu1, y_mid_under, 0.10 + aw_d - 0.12), VP(bu0, y_mid_under, 0.10 + aw_d - 0.12)],
                               "BauhausSoffitLightDE", (0.0, -1.0, 0.0), uv_scale=0.6)
                        # bright linear troffer strip down the canopy centre (non-emissive off-white)
                        _wquad(sc, [VP(bu0 + 0.55, y_mid_under - 0.012, d_mid - 0.16), VP(bu1 - 0.55, y_mid_under - 0.012, d_mid - 0.16),
                                    VP(bu1 - 0.55, y_mid_under - 0.012, d_mid + 0.16), VP(bu0 + 0.55, y_mid_under - 0.012, d_mid + 0.16)],
                               "BauhausInteriorLightDE", (0.0, -1.0, 0.0), uv_scale=0.6)
                    _wquad(sc, [VP(margin, aw_y - aw_drop, 0.10 + aw_d), VP(Lm - margin, aw_y - aw_drop, 0.10 + aw_d),
                                VP(Lm - margin, aw_y - aw_drop - 0.16, 0.10 + aw_d), VP(margin, aw_y - aw_drop - 0.16, 0.10 + aw_d)],
                           "BauhausRedDE", (nx, 0.0, nz), uv_scale=0.6)
                    _wquad(sc, [VP(margin, aw_y, 0.10), VP(Lm - margin, aw_y, 0.10),
                                VP(Lm - margin, aw_y - 0.02, 0.10), VP(margin, aw_y - 0.02, 0.10)],
                           "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=0.6)
                    # two large red signage strips with white logo above the canopy (interrupted by center lettering)
                    for (su0, su1) in ((margin + 1.5, uc - hw - 0.8), (uc + hw + 0.8, Lm - margin - 1.5)):
                        _quad_face(sc, fr_m, su0, su1, sf_y1 + 0.14, sf_y1 + 0.98, 0.16, "BauhausRedDE")
                        nlog = max(1, int((su1 - su0) // 11.0))
                        lw = min(8.6, (su1 - su0) / nlog * 0.62)
                        for li in range(nlog):
                            lc = su0 + (su1 - su0) * (li + 0.5) / nlog
                            _quad_face(sc, fr_m, lc - lw * 0.5, lc + lw * 0.5, sf_y1 + 0.22, sf_y1 + 0.90, 0.21, logo_key, uv=(0.0, 0.0, 1.0, 1.0))
                    # Front facade of vestibule (d=dp): kickplate, glazing, red header
                    _wquad(sc, [VP(uc - hw, v_bot + 0.30, dp), VP(uc + hw, v_bot + 0.30, dp),
                                VP(uc + hw, v_top - 0.42, dp), VP(uc - hw, v_top - 0.42, dp)],
                           "BusShelterGlassDE", (nx, 0.0, nz), uv_scale=0.6)
                    _wquad(sc, [VP(uc - hw, v_bot, dp), VP(uc + hw, v_bot, dp),
                                VP(uc + hw, v_bot + 0.34, dp), VP(uc - hw, v_bot + 0.34, dp)],
                           "plinth_dark_de", (nx, 0.0, nz), uv_scale=0.6)
                    _wquad(sc, [VP(uc - hw, v_top - 0.46, dp), VP(uc + hw, v_top - 0.46, dp),
                                VP(uc + hw, v_top + 0.04, dp), VP(uc - hw, v_top + 0.04, dp)],
                           "BauhausRedDE", (nx, 0.0, nz), uv_scale=0.6)
                    # warm lit interior vestibule backdrop depth: rear wall, side walls, floor, ceiling + light coves
                    # Cycle 6: deeper vestibule (idp 0.42 -> 0.62 m) with real glass double-door frame + handles
                    ib0, ib1 = v_bot + 0.32, v_top - 0.44
                    idp = 0.62
                    _wquad(sc, [VP(uc - hw + 0.10, ib0, idp), VP(uc + hw - 0.10, ib0, idp),
                                VP(uc + hw - 0.10, ib1, idp), VP(uc - hw + 0.10, ib1, idp)],
                           int_key, (nx, 0.0, nz), uv_scale=0.6)
                    # Cycle 6: interior glass door portal inside the vestibule (frame + twin handles)
                    d_id = 0.46
                    for sgn_k in (-1.0, 0.0, 1.0):
                        mu_k = uc + sgn_k * 1.55
                        _wquad(sc, [VP(mu_k - 0.055, ib0, d_id), VP(mu_k + 0.055, ib0, d_id),
                                    VP(mu_k + 0.055, ib1, d_id), VP(mu_k - 0.055, ib1, d_id)],
                               "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=0.6)
                    _wquad(sc, [VP(uc - 1.62, ib1 - 0.10, d_id), VP(uc + 1.62, ib1 - 0.10, d_id),
                                VP(uc + 1.62, ib1, d_id), VP(uc - 1.62, ib1, d_id)],
                           "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=0.6)
                    for sgn_k in (-1.0, 1.0):
                        mu_k = uc + sgn_k * 0.15
                        _wquad(sc, [VP(mu_k - 0.025, ib0 + 0.95, d_id - 0.04), VP(mu_k + 0.025, ib0 + 0.95, d_id - 0.04),
                                    VP(mu_k + 0.025, ib0 + 1.42, d_id - 0.04), VP(mu_k - 0.025, ib0 + 1.42, d_id - 0.04)],
                               "GalvSteelDE", (nx, 0.0, nz), uv_scale=0.6)
                    # warm side return walls inside vestibule
                    for sgn in (-1.0, 1.0):
                        cu = uc + sgn * (hw - 0.10)
                        _wquad(sc, [VP(cu, ib0, idp), VP(cu, ib0, dp - 0.1),
                                    VP(cu, ib1, dp - 0.1), VP(cu, ib1, idp)],
                               "BauhausInteriorLightDE", (-ux * sgn, 0.0, -uz * sgn), uv_scale=0.6)
                    # vestibule floor slab + ceiling soffit with 3 recessed light strips
                    _wquad(sc, [VP(uc - hw + 0.05, v_bot + 0.32, idp), VP(uc + hw - 0.05, v_bot + 0.32, idp),
                                VP(uc + hw - 0.05, v_bot + 0.32, dp - 0.05), VP(uc - hw + 0.05, v_bot + 0.32, dp - 0.05)],
                           "concrete_block_de", (0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
                    _wquad(sc, [VP(uc - hw + 0.05, ib1, idp), VP(uc + hw - 0.05, ib1, idp),
                                VP(uc + hw - 0.05, ib1, dp - 0.05), VP(uc - hw + 0.05, ib1, dp - 0.05)],
                           "plaster_warm_de", (0.0, -1.0, 0.0), uv_scale=0.5)
                    for lu in (-2.6, 0.0, 2.6):
                        _wquad(sc, [VP(uc + lu - 1.05, ib1 - 0.03, idp + 0.25), VP(uc + lu + 1.05, ib1 - 0.03, idp + 0.25),
                                    VP(uc + lu + 1.05, ib1 - 0.03, dp - 0.45), VP(uc + lu - 1.05, ib1 - 0.03, dp - 0.45)],
                               "BauhausInteriorLightDE", (0.0, -1.0, 0.0), uv_scale=0.6)
                    # mullions (vertical dark frame fins)
                    for k in range(7):
                        mu = uc - hw + 0.12 + (2.0 * hw - 0.24) * k / 6.0
                        _wquad(sc, [VP(mu - 0.07, v_bot + 0.30, dp + 0.06), VP(mu + 0.07, v_bot + 0.30, dp + 0.06),
                                    VP(mu + 0.07, v_top - 0.42, dp + 0.06), VP(mu - 0.07, v_top - 0.42, dp + 0.06)],
                               "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=0.6)
                    # side cheeks (glass + frames)
                    for sgn in (-1.0, 1.0):
                        cu = uc + sgn * hw
                        _wquad(sc, [VP(cu, v_bot + 0.30, idp), VP(cu, v_bot + 0.30, dp),
                                    VP(cu, v_top - 0.42, dp), VP(cu, v_top - 0.42, idp)],
                               "BusShelterGlassDE", (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
                        _wquad(sc, [VP(cu, v_bot, 0.05), VP(cu, v_bot, dp + 0.05),
                                    VP(cu, v_bot + 0.34, dp + 0.05), VP(cu, v_bot + 0.34, 0.05)],
                               "plinth_dark_de", (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
                        _wquad(sc, [VP(cu, v_top - 0.46, 0.05), VP(cu, v_top - 0.46, dp + 0.05),
                                    VP(cu, v_top + 0.04, dp + 0.05), VP(cu, v_top + 0.04, 0.05)],
                               "BauhausRedDE", (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
                        for dd in (0.12, idp * 0.55 + 0.25, dp):
                            _wquad(sc, [VP(cu, v_bot + 0.20, dd - 0.06), VP(cu, v_bot + 0.20, dd + 0.06),
                                        VP(cu, v_top, dd + 0.06), VP(cu, v_top, dd - 0.06)],
                                   "DarkMetalFrameDE", (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
                    # vestibule flat roof cap (slightly proud) + cantilever canopy above
                    cy0, cy1 = v_top + 0.04, v_top + 0.22
                    chw, cdp = hw + 0.75, dp + 0.55
                    _wquad(sc, [VP(uc - chw, cy1, 0.15), VP(uc + chw, cy1, 0.15),
                                VP(uc + chw, cy1, cdp), VP(uc - chw, cy1, cdp)],
                           "THA7WindowAtlasDE", (0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
                    _wquad(sc, [VP(uc - chw, cy1, cdp), VP(uc + chw, cy1, cdp),
                                VP(uc + chw, cy0, cdp), VP(uc - chw, cy0, cdp)],
                           "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=0.6)
                    for sgn in (-1.0, 1.0):
                        cu = uc + sgn * chw
                        _wquad(sc, [VP(cu, cy0, 0.15), VP(cu, cy1, 0.15),
                                    VP(cu, cy1, cdp), VP(cu, cy0, cdp)],
                               "DarkMetalFrameDE", (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
                    # slim steel support columns under canopy front corners
                    for sgn in (-1.0, 1.0):
                        px, py, pz = VP(uc + sgn * (hw + 0.25), 0.0, dp + 0.25)
                        cx_l, cy_l, cz_l = sc.to_local(px, gy, pz)
                        sc.mesh.add_cylinder_world(cx_l, cy_l, cz_l - 0.25, cz_l + (cy0 - gy), 0.085,
                                                   "DarkMetalFrameDE", segs=8, cap_top=True)
                    # --- Bauhaus shopping-cart corrals on the forecourt beside the entrance ---
                    for du_c in (-8.2, 8.2):
                        px, pz = VP(uc + du_c, 0.0, 7.6)[0], VP(uc + du_c, 0.0, 7.6)[2]
                        if sc.is_asphalt(px, pz) or _dist_to_poly(px, pz, fp) < 3.0:
                            continue
                        _add_cart_corral(sc, px, pz, yaw_f, length=5.2, width=1.15)

            # --- Other retail brand fascia bands (JYSK / Netto / Fressnapf / TOP-Auto) ---
            if name in ("JYSK", "Netto Marken-Discount", "Fressnapf", "TOP-Auto Service Center") and edge_lens[0][1] >= 16.0:
                bg_map = {
                    "JYSK": ((24, 50, 110), (250, 250, 250)),
                    "Netto Marken-Discount": ((242, 198, 22), (32, 30, 28)),
                    "Fressnapf": ((186, 28, 26), (250, 248, 244)),
                    "TOP-Auto Service Center": ((22, 70, 132), (248, 248, 248)),
                }
                bg, fg = bg_map[name]
                key = sc.mat_bank.make_shop_sign_tex(name[:18].upper(), bg_rgb=bg, fg_rgb=fg)
                fr_main = bld_h.faces[str(main_edge)]
                Lm = fr_main["L"]
                sw = min(15.0, Lm * 0.42)
                _quad_face(sc, fr_main, Lm * 0.5 - sw * 0.5, Lm * 0.5 + sw * 0.5,
                           bld_h.eave_y + 0.30, bld_h.eave_y + 1.62, 0.24, key)

            # --- Industrial & large retail roofs: dense roofscape (monitors, sawtooth ridges, skylights, HVAC rows, solar arrays) ---
            is_big_hall = (not is_retail) and (name in KEY_INDUSTRIAL or area >= 3500.0 or name == "Bauhaus")
            is_huge_hall = (not is_retail and area >= 3500.0) or name == "Bauhaus"
            if is_big_hall:
                fr_main = bld_h.faces[str(main_edge)]
                yaw_t = math.atan2(-fr_main["uz"], fr_main["ux"])
                Lm = fr_main["L"]
                margin = 3.6 if area >= 5000.0 else 2.6
                step = 15.0 if area >= 9000.0 else (11.0 if area >= 4500.0 else 8.0)
                gpts = _roof_pts_margin(fp, margin=margin, step=step)
                if not gpts:
                    gpts = _roof_pts_margin(fp, margin=1.8, step=max(4.0, step * 0.6))
                npts = len(gpts)
                # 1) distributed rows of roof monitors / sawtooth ridges with skylight glass strips (covers outer corners too)
                mon_len = min(16.0 if is_huge_hall else 10.0, max(4.0, Lm * (0.14 if is_huge_hall else 0.12)))
                mon_depth = 2.2 if is_huge_hall else 1.5
                mon_h = 1.25 if is_huge_hall else 0.85
                n_mon = min(npts, 18 if is_huge_hall else (8 if area >= 4500.0 else 4))
                mon_pts = _spread_pts(gpts, n_mon, offset=0.0)
                mon_placed = 0
                for k, (px, pz) in enumerate(mon_pts):
                    ln = _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + mon_h * 0.5, mon_len, mon_h, mon_depth,
                                           yaw_t, "RoofMonitorDE", margin=0.8)
                    if ln <= 0.0:
                        continue
                    mon_placed += 1
                    # bright skylight ridge sitting along the monitor crown
                    _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + mon_h + 0.09, ln * 0.86, 0.18, mon_depth * 0.58,
                                      yaw_t, "GalvSteelDE", margin=0.6)
                    # flanking clerestory skylight strip
                    if is_huge_hall and k < 10:
                        q = _spread_pts(gpts, n_mon * 2, offset=1.0)
                        if k < len(q):
                            qx, qz = q[k]
                            _add_roof_box_fit(sc, fp, qx, qz, bld_h.eave_y + 0.16 + 0.28, mon_len * 0.9, 0.26, mon_depth * 0.85,
                                              yaw_t, "GalvSteelDE", margin=0.8)
                # 2) long sawtooth / ridge strips distributed across the hull (outer corners included)
                if is_huge_hall:
                    saw_pts = _spread_pts(gpts, min(npts, 10), offset=2.0)
                    for k, (px, pz) in enumerate(saw_pts):
                        ln = _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 0.55, mon_len * 1.35, 0.36, 3.4,
                                               yaw_t, "RoofMonitorDE", margin=0.8)
                        if ln > 0.0:
                            _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 0.78, ln * 0.85, 0.16, 1.1,
                                              yaw_t, "SolarPanelDE", margin=0.6)
                # 3) HVAC turbine / air-handling rows (plinth/base + duct cap + vent pipes)
                nhvac = min(npts, 10 if is_huge_hall else (5 if area >= 4500.0 else 2))
                for px, pz in _spread_pts(gpts, nhvac, offset=3.0):
                    ln = _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 0.62, 2.6, 1.24, 1.7,
                                           yaw_t, "plaster_grey_de", margin=0.7)
                    if ln > 0.0:
                        _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 1.34, ln * 0.75, 0.22, 1.15,
                                          yaw_t, "VentDuctDE", margin=0.6)
                        lx, ly, lz = sc.to_local(px + 0.5 * math.cos(yaw_t), bld_h.eave_y + 1.78, pz - 0.5 * math.sin(yaw_t))
                        sc.mesh.add_cylinder_world(lx, ly, lz + 0.60, lz + 1.55, 0.30, "VentDuctDE", segs=6, cap_top=True)
                # 4) large solar PV field panels
                nsol = min(npts, 12 if is_huge_hall else (5 if area >= 4500.0 else 2))
                for px, pz in _spread_pts(gpts, nsol, offset=4.0):
                    _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 0.26, min(18.0, mon_len * 1.2), 0.22, 3.0,
                                      yaw_t, "SolarPanelDE", margin=0.7)
                # 5) roof access hatches / vents on medium halls
                if not is_huge_hall and npts:
                    px, pz = gpts[0]
                    _add_roof_box_fit(sc, fp, px, pz, bld_h.eave_y + 0.16 + 0.30, 1.4, 0.60, 1.4, yaw_t, "IndustrialTrimDE", margin=0.6)
            elif area >= 450.0:
                rpts = _roof_inside_pts(fp, cx, cz, [(0.0, 0.0), (2.7, 0.0), (-2.7, 0.0), (0.0, 2.7), (0.0, -2.7), (2.2, 2.2), (-2.2, -2.2)])
                if rpts:
                    fr_main = bld_h.faces[str(main_edge)]
                    yaw_t = math.atan2(-fr_main["uz"], fr_main["ux"])
                    px, pz = rpts[0]
                    sk_len = min(11.0, max(3.0, edge_lens[0][1] * 0.16))
                    _add_box_rot(sc, px, roof_top_box + 0.18, pz, sk_len, 0.55, 2.2, yaw_t, "GalvSteelDE")
                if len(rpts) >= 2:
                    px, pz = rpts[1]
                    _add_box_rot(sc, px, roof_top_box + 0.60, pz, 2.8, 1.20, 1.9, math.atan2(-bld_h.faces[str(main_edge)]["uz"], bld_h.faces[str(main_edge)]["ux"]), "plaster_grey_de")
                    _add_box_rot(sc, px, roof_top_box + 1.30, pz, 2.1, 0.22, 1.35, math.atan2(-bld_h.faces[str(main_edge)]["uz"], bld_h.faces[str(main_edge)]["ux"]), "VentDuctDE")
            elif area >= 150.0 and idx % 2 == 0:
                rpts = _roof_inside_pts(fp, cx, cz, [(0.0, 0.0), (2.2, 0.0), (0.0, 2.2)])
                if rpts:
                    px, pz = rpts[0]
                    w_b = min(2.8, max(1.5, area * 0.04))
                    _add_world_box(sc, px - w_b * 0.5, roof_top_box, pz - w_b * 0.38,
                                   px + w_b * 0.5, roof_top_box + 0.85, pz + w_b * 0.38,
                                   "plaster_grey_de")
            # Rooftop brand sign panels
            if name in ("Bauhaus", "Netto Marken-Discount", "JYSK") and edge_lens[0][1] >= 14.0:
                fr_main = bld_h.faces[str(main_edge)]
                yaw_t = math.atan2(-fr_main["uz"], fr_main["ux"])
                sx = fr_main["p0"][0] + fr_main["ux"] * fr_main["L"] * 0.5 - fr_main["nx"] * 2.0
                sz = fr_main["p0"][1] + fr_main["uz"] * fr_main["L"] * 0.5 - fr_main["nz"] * 2.0
                mat = "RedSteelDE" if name in ("Bauhaus", "Netto Marken-Discount") else "IndustrialTrimDE"
                s_w = min(12.0, edge_lens[0][1] * 0.34)
                _add_box_rot(sc, sx, bld_h.eave_y + 2.35, sz, s_w, 1.95, 0.42, yaw_t, mat)
            # Generic parapet trim band on non-brand flat commercial/industrial roofs
            if not is_big_hall and name not in ("Bauhaus", "JYSK", "Netto Marken-Discount", "Fressnapf", "TOP-Auto Service Center"):
                fr_main = bld_h.faces[str(main_edge)]
                if fr_main["L"] >= 10.0:
                    _quad_face(sc, fr_main, 1.2, fr_main["L"] - 1.2, bld_h.eave_y + 0.05, bld_h.eave_y + 0.42, 0.19, "IndustrialTrimDE")
        elif roof in ("gable", "hip"):
            # chimneys (brick + concrete cap) placed near ridge inside footprint
            try:
                c_pts = _roof_pts_margin(fp, margin=1.6, step=3.5)
            except Exception:
                c_pts = [(cx, cz)]
            if c_pts and floors >= 1:
                offs = [(0.0, 0.0), (2.2, 0.0), (-2.2, 0.0), (0.0, 1.8), (1.6, 1.4)] if roof == "gable" else [(0.0, 0.0), (1.8, 0.0), (-1.8, 0.0)]
                n_ch = 2 if (area >= 90.0 and idx % 2 == 0 and district != "ne") else 1
                if district == "ne" and idx % 3 != 0:
                    n_ch = 0
                for ci in range(n_ch):
                    px, pz = c_pts[(ci * 2 + (idx % 3)) % len(c_pts)]
                    d_ch = 1.25 if ci == 0 else 0.55
                    y_ch_top = bld_h.eave_y + roof_add * (0.78 if ci == 0 else 0.58) + 0.75
                    y_ch_bot = bld_h.eave_y + roof_add * 0.18
                    _add_world_box(sc, px - 0.34, y_ch_bot, pz - 0.34, px + 0.34, y_ch_top, pz + 0.34, "brick_red_de")
                    _add_world_box(sc, px - 0.42, y_ch_top, pz - 0.42, px + 0.42, y_ch_top + 0.12, pz + 0.42, "concrete_conc")
                    if ci == 0 and floors >= 2 and district != "ne":
                        _add_world_box(sc, px - 0.18, y_ch_top + 0.12, pz - 0.18, px + 0.18, y_ch_top + 0.62, pz + 0.18, "GalvSteelDE")
            # roof skylight on selected pitched houses
            if c_pts and idx % 4 == 0 and district != "ne":
                px, pz = c_pts[-1]
                _add_box_rot(sc, px, bld_h.eave_y + roof_add * 0.62, pz, 1.15, 0.16, 1.15,
                             math.atan2(-bld_h.faces["0"]["uz"], bld_h.faces["0"]["ux"]), "GalvSteelDE")
            # Gabled dormers on eave slopes of pitched houses
            if area >= 88.0 and n_edges == 4 and (idx % 3 == 0 or (btype == "apartments" and idx % 2 == 0)):
                opp_edge = (main_edge + 2) % 4
                short_span = bld_h.faces[str((main_edge + 1) % 4)]["L"]
                if short_span >= 6.6:
                    edges_d = [(main_edge, 0.50)]
                    if area >= 175.0 and idx % 5 == 0:
                        edges_d.append((opp_edge, 0.36))
                    for ekey, frac in edges_d:
                        fr_d = bld_h.faces[str(ekey)]
                        if fr_d["L"] < 6.2:
                            continue
                        uc = fr_d["L"] * frac
                        try:
                            _add_dormer(sc, bld_h, ekey, uc, min(1.60, max(1.05, fr_d["L"] * 0.21)),
                                        short_span, wall_mat, roof_mat, FRAME_MATS[idx % len(FRAME_MATS)])
                        except Exception:
                            pass
    except Exception as exc:
        print(f"[KS-077][warn] roof clutter {block_id}_{idx:03d}: {exc}", flush=True)

    # ---- Cycle 4: rear-facade loading doors, rainwater downspouts & roof gutters on halls ----
    try:
        is_heavy = bool(is_hall or name in KEY_INDUSTRIAL or area >= 1800.0)
        if is_heavy and roof == "flat":
            fr_main0 = bld_h.faces[str(main_edge)]
            yaw_h = math.atan2(-fr_main0["uz"], fr_main0["ux"])
            # rear / secondary long faces loading doors (GarageDoorSteelDE, terrain-aware)
            for fi in range(n_edges):
                if fi == main_edge:
                    continue
                fr = bld_h.faces[str(fi)]
                Lf = fr["L"]
                if Lf < 15.0:
                    continue
                nd = 2 if (Lf >= 34.0 and (fi == (main_edge + 2) % n_edges or name in ("Alstom", "M100", "M10", "M30"))) else 1
                if not (fi == (main_edge + 2) % n_edges or name in ("Alstom", "M100", "M10", "M30", "M101", "M58", "M72")):
                    continue
                dw = min(4.0, max(2.8, Lf * 0.16))
                dh = min(3.65, max(2.6, floor_h - 0.30))
                for k in range(nd):
                    uc = Lf * (k + 0.5) / nd
                    # clear of corners & any existing window/door frame zone
                    if uc < dw * 0.5 + 1.2 or uc > Lf - dw * 0.5 - 1.2:
                        continue
                    _emit_garage_door(sc, fr, uc, dw, dh, frame_mat="DarkMetalFrameDE")
                    # steel bollard guards flanking dock door
                    for sg in (-1.0, 1.0):
                        bx = fr["p0"][0] + fr["ux"] * (uc + sg * (dw * 0.5 + 0.55)) + fr["nx"] * 0.55
                        bz = fr["p0"][1] + fr["uz"] * (uc + sg * (dw * 0.5 + 0.55)) + fr["nz"] * 0.55
                        if sc.is_asphalt(bx, bz):
                            continue
                        gyb = float(sc.ground_y(bx, bz))
                        lxb, lyb, lzb = sc.to_local(bx, gyb, bz)
                        sc.mesh.add_cylinder_world(lxb, lyb, lzb - 0.30, lzb + 0.95, 0.075, "GalvSteelDE", segs=6, cap_top=True)
            _add_rear_drainage(sc, bld_h, n_edges, main_edge, True, idx)
        elif roof == "flat" and ((idx % 3 == 0 and n_edges <= 6) or ((n_edges >= 5 and n_edges <= 8 and area <= 420.0) or (n_edges == 4 and 20.0 <= area <= 70.0))):
            small_shed = bool((n_edges >= 5 and area <= 420.0) or (n_edges == 4 and area <= 70.0))
            _add_rear_drainage(sc, bld_h, n_edges, main_edge, False, idx, small_shed=small_shed)
        elif roof in ("gable", "hip") and n_edges == 4 and area >= 24.0 and not is_hall:
            # Cycle 5/6: gutter troughs + brackets/elbows + downspouts on pitched houses (>= 24 m2)
            _add_pitched_gutters(sc, bld_h, n_edges, main_edge, area, roof, idx)
    except Exception as exc:
        print(f"[KS-077][warn] rear service {block_id}_{idx:03d}: {exc}", flush=True)

    return bld_h


def _add_tower_balconies(sc, bld_h, face_key, floors, floor_h, idx):
    fr = bld_h.faces[str(face_key)]
    L = fr["L"]
    if L < 7.0:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw_f = math.atan2(-uz, ux)
    n_floors = min(floors, 7)
    for fl in range(1, n_floors):
        yb = bld_h.plinth_top_y + fl * floor_h
        for frac in (0.30, 0.70):
            uc = L * frac
            bx = p0x + ux * uc + nx * 0.58
            bz = p0z + uz * uc + nz * 0.58
            _add_box_rot(sc, bx, yb - 0.06, bz, 2.6, 0.14, 1.10, yaw_f, "concrete_conc")
            rx = p0x + ux * uc + nx * 1.06
            rz = p0z + uz * uc + nz * 1.06
            _add_box_rot(sc, rx, yb + 0.46, rz, 2.6, 0.98, 0.05, yaw_f, "DarkMetalFrameDE")


# ---------------------------------------------------------------------------
# Sub-block details (all coordinates pre-validated off asphalt & buildings)
# ---------------------------------------------------------------------------
def _load_walk_spec():
    import json
    sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ks077_sidewalk_spec.json")
    if os.path.exists(sp):
        try:
            return json.load(open(sp, "r", encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _seam_bounds(key, bounds, pad):
    """Expand block bounds across interior sector seams by the inward clip pad so rails,
    wires and sidewalks from adjacent sub-blocks meet cleanly at the seam.
    Parent 0.5 m-margin seams get +0.25 extra so post-clip endpoints land at the gap centre."""
    x0, x1, z0, z1 = bounds
    if key == "nw_w_s":
        x1 += pad            # internal zero-gap to nw_e_s at x=5340
        z1 += pad + 0.25     # parent gap to SW at z=-9752.0
    elif key == "nw_w_n":
        x1 += pad            # internal zero-gap to nw_e_n at x=5340
        z1 += pad            # internal zero-gap to nw_w_s at z=-9955.75
    elif key == "nw_e_s":
        x0 -= pad            # internal zero-gap to nw_w_s at x=5340
        x1 += pad + 0.25     # parent gap to NE at x=5500.0
        z1 += pad + 0.25     # parent gap to SW/SE at z=-9752.0
    elif key == "nw_e_n":
        x0 -= pad            # internal zero-gap to nw_w_n at x=5340
        x1 += pad + 0.25     # parent gap to NE at x=5500.0
        z1 += pad            # internal zero-gap to nw_e_s at z=-9924.75
    elif key == "ne_s_w":
        x0 -= pad + 0.25     # parent gap to NW at x=5500.0
        x1 += pad            # internal zero-gap to ne_s_e at x=5555.25
        z1 += pad            # internal zero-gap to ne_n_w at z=-9885.0
    elif key == "ne_s_e":
        x0 -= pad            # internal zero-gap to ne_s_w at x=5555.25
        z1 += pad            # internal zero-gap to ne_n_e at z=-9885.0
    elif key == "ne_n_w":
        x0 -= pad + 0.25     # parent gap to NW at x=5500.0
        x1 += pad            # internal zero-gap to ne_n_e at x=5670.25
        z0 -= pad            # internal zero-gap to ne_s_w at z=-9885.0
        z1 += pad + 0.25     # parent gap to SE at z=-9752.0
    elif key == "ne_n_e":
        x0 -= pad            # internal zero-gap to ne_n_w at x=5670.25
        z0 -= pad            # internal zero-gap to ne_s_e at z=-9885.0
        z1 += pad + 0.25     # parent gap to SE at z=-9752.0
    elif key == "sw_w":
        x1 += pad            # internal zero-gap to sw_e at x=5320.25
        z0 -= pad + 0.25     # parent gap to NW at z=-9752.0
    elif key == "sw_e":
        x0 -= pad            # internal zero-gap to sw_w at x=5320.25
        z0 -= pad + 0.25     # parent gap to NW at z=-9752.0
    elif key == "se_t":
        x0 -= pad + 0.25     # parent gap to SW at x=5455.0
        z0 -= pad + 0.25     # parent gap to NE at z=-9752.0
        z1 += pad            # internal zero-gap to se_w at z=-9651.75
    elif key == "se_w":
        x0 -= pad + 0.25     # parent gap to SW at x=5455.0
        z0 -= pad            # internal zero-gap to se_t at z=-9651.75
    return (x0, x1, z0, z1)


def _apply_spec_sidewalks(sc, key, bounds):
    spec = _load_walk_spec()
    base = "nw" if key.startswith("nw") else ("ne" if key.startswith("ne") else key)
    cnt = 0
    sb = _seam_bounds(key, bounds, 0.15)
    for k, d in spec.items():
        if d.get("blk") != base:
            continue
        pts = [tuple(pt) for pt in d["pts"]]
        for run in _clip_polyline_bounds(pts, sb, pad=0.15):
            if len(run) < 2:
                continue
            try:
                sc.add_sidewalk([(float(p[0]), float(p[1])) for p in run], side=int(d["side"]), width=float(d["width"]),
                                curb_h=0.12, paver="concrete_block_de", sett_gutter=0.0, guard_asphalt=False)
                cnt += 1
            except Exception as exc:
                print(f"[KS-077][warn] spec sidewalk {k}: {exc}", flush=True)
    return cnt


# ---------------------------------------------------------------------------
# Raised granite-coped tram island platform (Cycle 3)
# ---------------------------------------------------------------------------
_PLAT_CX = 5502.171428571429
_PLAT_CZ = -9746.100000000000
_PLAT_U = (0.98971907, 0.14302505)     # long axis (west -> east)
_PLAT_N = (-0.14302505, 0.98971907)    # right normal (+t = south side)
_PLAT_S_MIN = -21.30
_PLAT_S_MAX = 28.45
_PLAT_DECK_LIFT = 0.16
_PLAT_END_LIFT = 0.050
_PLAT_POLY5 = (9.925371383477468e-09, 9.996756799642827e-08, -8.81870294556468e-06,
               -3.510922247986306e-05, -0.00439148698085909, 166.84328769077968)


def _plat_st(x, z):
    dx, dz = x - _PLAT_CX, z - _PLAT_CZ
    return (dx * _PLAT_U[0] + dz * _PLAT_U[1], dx * _PLAT_N[0] + dz * _PLAT_N[1])


def _plat_xy(s, t):
    return (_PLAT_CX + _PLAT_U[0] * s + _PLAT_N[0] * t,
            _PLAT_CZ + _PLAT_U[1] * s + _PLAT_N[1] * t)


def _plat_plane_y(x, z):
    """Cycle 4: exact deg-5 ground-fit profile along platform axis s (RMS 0.007 m, min margin +0.05 m)."""
    s, _t = _plat_st(x, z)
    c = _PLAT_POLY5
    return (((((c[0] * s + c[1]) * s + c[2]) * s + c[3]) * s + c[4]) * s + c[5])


def _plat_lift(s):
    """Cosine-eased ramp lifts: 0.05 m buried-feather tips -> 0.16 m flat deck."""
    Ld, Le = _PLAT_DECK_LIFT, _PLAT_END_LIFT
    if s < -18.2:
        t = max(0.0, min(1.0, (s + 21.30) / 3.10))
        return Le + (Ld - Le) * (0.5 - 0.5 * math.cos(math.pi * t))
    if s > 24.8:
        t = max(0.0, min(1.0, (28.45 - s) / 3.65))
        return Le + (Ld - Le) * (0.5 - 0.5 * math.cos(math.pi * t))
    return Ld


def _slab_top_y(sc, x, z):
    """Top surface elevation of the raised tram island slab if (x,z) lies on it, else None."""
    if not _point_in_poly(x, z, PLAT_POLY):
        return None
    s, _t = _plat_st(x, z)
    return _plat_plane_y(x, z) + _plat_lift(s)


def _plat_section(poly_ccw, sv):
    ts = []
    n_p = len(poly_ccw)
    for i in range(n_p):
        a = poly_ccw[i]
        b = poly_ccw[(i + 1) % n_p]
        sa, ta = _plat_st(*a)
        sb, tb = _plat_st(*b)
        if (sa - sv) * (sb - sv) < 0.0:
            f = (sv - sa) / (sb - sa)
            ts.append(ta + (tb - ta) * f)
        elif abs(sa - sv) < 1e-9:
            ts.append(ta)
        elif abs(sb - sv) < 1e-9:
            ts.append(tb)
    if len(ts) < 2:
        return None
    return min(ts), max(ts)


def _add_vant_bay_pad(sc, cx, cz, yaw_deg, L=7.4, W=3.1):
    """Cycle 7/8: compacted paver van bay pad with kerb frame + painted bay outline under the SE-T service van,
    PLUS a paved lay-by connector apron across the grass verge & embankment ending in a dropped granite kerb
    at the Hollaendische Strasse asphalt edge. Per-vertex terrain-snapped; strictly off GM_ASPHALT."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def wpt(lx, lz):
        return (cx + lx * c + lz * s, cz - lx * s + lz * c)

    def snap(lx, lz, lift):
        wx, wz = wpt(lx, lz)
        if sc.is_asphalt(wx, wz):
            return None
        gy = float(sc.ground_y(wx, wz))
        try:
            gm = float(sc.fsb.surface_y(wx, wz, mode="max_ground"))
            if gm > gy:
                gy = gm
        except Exception:
            pass
        return (wx, gy + lift, wz)

    # 1) compacted paver van bay pad (4x2 cells)
    nx_g, nz_g = 4, 2
    grid = []
    for ix in range(nx_g + 1):
        row = []
        for iz in range(nz_g + 1):
            lx = (ix / nx_g - 0.5) * L
            lz = (iz / nz_g - 0.5) * W
            p = snap(lx, lz, 0.035)
            if p is None:
                return 0
            row.append(p)
        grid.append(row)
    for ix in range(nx_g):
        for iz in range(nz_g):
            p00 = grid[ix][iz]; p10 = grid[ix + 1][iz]; p11 = grid[ix + 1][iz + 1]; p01 = grid[ix][iz + 1]
            _wquad(sc, [p00, p10, p11, p01], "concrete_block_de", (0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)

    # 2) Cycle 8/9: paved connector apron from the pad's road edge across the flat verge, up the embankment and
    #    across the plateau to a dropped granite kerb at the real asphalt boundary (all vertices strictly off asphalt)
    #    Cycle 9: trapezoidal flare toward the road (6.8 m at pad -> 8.3 m at kerb) + flush granite flank edge strips
    c_lx = L * 0.5 - 0.03
    nx_c = 2
    lat_pave = [(-W * 0.5, 0.035), (-2.20, 0.035), (-2.74, 0.036), (-2.96, 0.038),
                (-3.08, 0.039), (-3.20, 0.041), (-3.34, 0.041), (-3.50, 0.041), (-4.02, 0.040), (-4.28, 0.040)]
    flare_add = 0.52

    def hw_at(lz):
        tf = max(0.0, min(1.0, (-lz - W * 0.5) / (4.28 - W * 0.5)))
        return c_lx + flare_add * tf

    # row-major [lz_idx][x_idx] with x_idx in (0=left edge, 1=center, 2=right edge)
    rows_ap = []
    for (lz, lift) in lat_pave:
        hwk = hw_at(lz)
        row = []
        for kx in range(nx_c + 1):
            lx = (kx / nx_c - 0.5) * (2.0 * hwk)
            p = snap(lx, lz, lift)
            if p is None:
                return 0
            row.append(p)
        rows_ap.append(row)
    for iz in range(len(lat_pave) - 1):
        for kx in range(nx_c):
            p00 = rows_ap[iz][kx]; p10 = rows_ap[iz][kx + 1]
            p11 = rows_ap[iz + 1][kx + 1]; p01 = rows_ap[iz + 1][kx]
            _wquad(sc, [p00, p10, p11, p01], "concrete_block_de", (0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
    # flush granite border strips along both flared flanks (14 cm wide; each strip ~2.8 m long)
    for side_x in (-1.0, 1.0):
        for iz in range(len(lat_pave) - 1):
            lz0, _ = lat_pave[iz]; lz1, _ = lat_pave[iz + 1]
            hw0, hw1 = hw_at(lz0), hw_at(lz1)
            xa = side_x * hw0; xb = side_x * hw1
            xi0 = side_x * (hw0 - 0.15); xi1 = side_x * (hw1 - 0.15)
            p00 = snap(xi0, lz0, 0.044); p10 = snap(xa, lz0, 0.044)
            p11 = snap(xb, lz1, 0.044); p01 = snap(xi1, lz1, 0.044)
            if None in (p00, p10, p11, p01):
                continue
            _wquad(sc, [p00, p10, p11, p01], "granite_de", (0.0, 1.0, 0.0), uv_scale=0.7, force_up=True)
    # keep kerb_in/out using the flared half-width at the road edge
    hw_k = hw_at(-4.28)

    # 3) dropped granite kerb stone band along the road edge (auto-fitted to the GM_ASPHALT boundary per column;
    #    granite curb material is exempt from road-hits within 0..0.30 m above road, drops down to meet carriageway)
    def road_edge_lz(lx):
        for k in range(1, 64):
            lz = -4.24 - k * 0.005
            wx, wz = wpt(lx, lz)
            if sc.is_asphalt(wx, wz):
                return lz
        return -4.46

    kerb_in = []
    kerb_out = []
    kerb_bot = []
    for kx in range(nx_c + 1):
        lx = (kx / nx_c - 0.5) * (2.0 * hw_k)
        elz = road_edge_lz(lx)
        pin = snap(lx, -4.24, 0.046)
        wx_o, wz_o = wpt(lx, elz - 0.025)
        try:
            ry_o = float(sc.fsb.surface_y(wx_o, wz_o, mode="road"))
        except Exception:
            ry_o = float(sc.ground_y(wx_o, wz_o))
        gy_edge, _ = wpt(lx, elz + 0.02)
        gy_pl = float(sc.ground_y(*wpt(lx, elz + 0.02)))
        y_top_o = max(gy_pl + 0.024, ry_o + 0.118)
        y_bot_o = ry_o + 0.022
        if pin is None:
            return 1
        kerb_in.append(pin)
        kerb_out.append((wx_o, y_top_o, wz_o))
        kerb_bot.append((wx_o, y_bot_o, wz_o))
    for kx in range(nx_c):
        # top face of the dropped granite kerb stone
        _wquad(sc, [kerb_in[kx], kerb_in[kx + 1], kerb_out[kx + 1], kerb_out[kx]],
               "BordsteinGranitDE", (0.0, 1.0, 0.0), uv_scale=0.7, force_up=True)
        # vertical granite kerb riser dropping from the stone face down to the carriageway edge
        _wquad(sc, [kerb_out[kx], kerb_out[kx + 1], kerb_bot[kx + 1], kerb_bot[kx]],
               "BordsteinGranitDE", (-s, 0.0, -c), uv_scale=0.9)

    # 4) unified painted yellow bay outline (pad rectangle + flared connector side lines to the dropped kerb)
    def mark_strip(p0, p1, nseg, lift=0.008, w=0.12):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Ln = math.hypot(dx, dz) or 1.0
        px, pz = -dz / Ln * w * 0.5, dx / Ln * w * 0.5
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            a = (p0[0] + dx * t0, p0[1] + dz * t0)
            b = (p0[0] + dx * t1, p0[1] + dz * t1)
            quad = []
            for (qlx, qlz, sgn) in ((a[0], a[1], 1.0), (a[0], a[1], -1.0), (b[0], b[1], -1.0), (b[0], b[1], 1.0)):
                wx, wz = wpt(qlx + px * sgn, qlz + pz * sgn)
                if sc.is_asphalt(wx, wz):
                    return
                gy = float(sc.ground_y(wx, wz))
                quad.append((wx, gy + 0.035 + lift, wz))
            _wquad(sc, quad, "PlatformTactileYellowDE", (0.0, 1.0, 0.0), uv_scale=1.0, force_up=True)

    def mark_polyline(pts_lxz, lift=0.008, w=0.12):
        for i in range(len(pts_lxz) - 1):
            a0, a1 = pts_lxz[i]; b0, b1 = pts_lxz[i + 1]
            seg_len = math.hypot(b0 - a0, b1 - a1)
            mark_strip((a0, a1), (b0, b1), max(1, int(round(seg_len / 0.65))), lift=lift, w=w)

    hL, hW = L * 0.5 - 0.22, W * 0.5 - 0.22
    hw_mk = hw_at(-4.14) - 0.32
    mark_strip((-hL, hW), (hL, hW), 4)
    # left/right connector side lines run straight along the pad, then flare gently with the apron edge to lz=-4.14
    mark_polyline([(-hL, hW), (-hL, -2.0), (-hw_mk, -4.14)])
    mark_polyline([(hL, hW), (hL, -2.0), (hw_mk, -4.14)])
    mark_strip((-hw_mk, -4.14), (hw_mk, -4.14), 5)
    return 1


def _add_raised_platform(sc):
    """Build the true raised tram island slab: granite-coped perimeter ring, buried skirt,
    sloped end ramps, concrete-block paver deck and recessed yellow tactile strips."""
    poly = list(PLAT_POLY)
    if _poly_area(poly) < 0:
        poly = list(reversed(poly))
    cw = 0.34  # granite coping ring width
    skirt = 0.85
    stations = [-21.30, -20.6, -19.5, -18.4, -17.0, -14.0, -9.5, -4.5,
                0.5, 5.5, 10.5, 15.5, 19.8, 22.8, 24.8, 25.8, 26.8,
                27.9, 28.45]
    rows = []
    for sv in stations:
        sec = _plat_section(poly, sv)
        if sec is None:
            continue
        tmin, tmax = sec
        if tmax - tmin < 0.16:
            continue
        lift = _plat_lift(sv)
        rows.append({"s": sv, "tmin": tmin, "tmax": tmax, "lift": lift})
    if len(rows) < 2:
        return 0

    def y_at(sv, x, z, extra=0.0):
        return _plat_plane_y(x, z) + _plat_lift(sv) + extra

    def quad_top(p00, p10, p11, p01, mat, uv_scale=0.6):
        # p* = (x, y, z) world, ordered around top
        _wquad(sc, [p00, p10, p11, p01], mat, (0.0, 1.0, 0.0), uv_scale=uv_scale, force_up=True)

    def quad_vert(a0, a1, b0, b1, mat, uv_scale=0.6):
        # vertical quad: a0/a1 on top edge, b0/b1 on bottom edge; derive outward normal from centroid
        mx = 0.25 * (a0[0] + a1[0] + b0[0] + b1[0])
        mz = 0.25 * (a0[2] + a1[2] + b0[2] + b1[2])
        dx, dz = a1[0] - a0[0], a1[2] - a0[2]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        # ensure outward relative to platform centroid
        if (mx - _PLAT_CX) * nx + (mz - _PLAT_CZ) * nz < 0.0:
            nx, nz = -nx, -nz
        _wquad(sc, [a0, a1, b1, b0], mat, (nx, 0.0, nz), uv_scale=uv_scale)

    n_quads = 0
    for i in range(len(rows) - 1):
        A, B = rows[i], rows[i + 1]
        # outer corner points
        xl_a, zl_a = _plat_xy(A["s"], A["tmin"])
        xr_a, zr_a = _plat_xy(A["s"], A["tmax"])
        xl_b, zl_b = _plat_xy(B["s"], B["tmin"])
        xr_b, zr_b = _plat_xy(B["s"], B["tmax"])
        yla, yra = y_at(A["s"], xl_a, zl_a), y_at(A["s"], xr_a, zr_a)
        ylb, yrb = y_at(B["s"], xl_b, zl_b), y_at(B["s"], xr_b, zr_b)
        wa = A["tmax"] - A["tmin"]
        wb = B["tmax"] - B["tmin"]

        # outer vertical skirt faces (left = north edge, right = south edge)
        ybot = _plat_plane_y(0.5 * (xl_a + xl_b), 0.5 * (zl_a + zl_b)) - skirt
        quad_vert((xl_a, yla, zl_a), (xl_b, ylb, zl_b),
                  (xl_a, ybot, zl_a), (xl_b, ybot, zl_b), "granite_de", uv_scale=0.8)
        quad_vert((xr_a, yra, zr_a), (xr_b, yrb, zr_b),
                  (xr_a, ybot, zr_a), (xr_b, ybot, zr_b), "granite_de", uv_scale=0.8)
        n_quads += 2

        if wa <= 2.0 * cw + 0.10 or wb <= 2.0 * cw + 0.10:
            # narrow end zone: full-width granite coping band
            quad_top((xl_a, yla, zl_a), (xl_b, ylb, zl_b), (xr_b, yrb, zr_b), (xr_a, yra, zr_a),
                     "granite_de", uv_scale=0.6)
            n_quads += 1
            continue

        # coping ring band widths clamped for narrow rows
        cwa = min(cw, max(0.12, (wa - 0.2) * 0.5))
        cwb = min(cw, max(0.12, (wb - 0.2) * 0.5))
        xil_a, zil_a = _plat_xy(A["s"], A["tmin"] + cwa)
        xir_a, zir_a = _plat_xy(A["s"], A["tmax"] - cwa)
        xil_b, zil_b = _plat_xy(B["s"], B["tmin"] + cwb)
        xir_b, zir_b = _plat_xy(B["s"], B["tmax"] - cwb)
        yil_a, yir_a = y_at(A["s"], xil_a, zil_a), y_at(A["s"], xir_a, zir_a)
        yil_b, yir_b = y_at(B["s"], xil_b, zil_b), y_at(B["s"], xir_b, zir_b)
        # left & right granite coping tops
        quad_top((xl_a, yla, zl_a), (xl_b, ylb, zl_b), (xil_b, yil_b, zil_b), (xil_a, yil_a, zil_a),
                 "granite_de", uv_scale=0.7)
        quad_top((xir_a, yir_a, zir_a), (xir_b, yir_b, zir_b), (xr_b, yrb, zr_b), (xr_a, yra, zr_a),
                 "granite_de", uv_scale=0.7)
        # inner concrete-block paver deck, split across mid-width for smoother UVs
        xmid_a, zmid_a = _plat_xy(A["s"], 0.5 * (A["tmin"] + A["tmax"]))
        xmid_b, zmid_b = _plat_xy(B["s"], 0.5 * (B["tmin"] + B["tmax"]))
        ymid_a = y_at(A["s"], xmid_a, zmid_a)
        ymid_b = y_at(B["s"], xmid_b, zmid_b)
        quad_top((xil_a, yil_a, zil_a), (xil_b, yil_b, zil_b), (xmid_b, ymid_b, zmid_b), (xmid_a, ymid_a, zmid_a),
                 "concrete_block_de", uv_scale=0.5)
        quad_top((xmid_a, ymid_a, zmid_a), (xmid_b, ymid_b, zmid_b), (xir_b, yir_b, zir_b), (xir_a, yir_a, zir_a),
                 "concrete_block_de", uv_scale=0.5)
        n_quads += 4

    # End caps (west / east) dropping to buried skirt bottom
    for idx_c, sgn_out in ((0, -1.0), (len(rows) - 1, 1.0)):
        R = rows[idx_c]
        sv = R["s"]
        xl, zl = _plat_xy(sv, R["tmin"])
        xr, zr = _plat_xy(sv, R["tmax"])
        ytop = y_at(sv, xl, zl)
        yb = _plat_plane_y(0.5 * (xl + xr), 0.5 * (zl + zr)) - skirt
        ox, oz = _PLAT_U[0] * sgn_out, _PLAT_U[1] * sgn_out
        _wquad(sc, [(xl, ytop, zl), (xr, ytop, zr), (xr, yb, zr), (xl, yb, zl)],
               "granite_de", (ox, 0.0, oz), uv_scale=0.8)
        n_quads += 1

    # Cycle 5: transverse granite expansion-joint / contrast bands across the paver deck
    for sj in (-15.0, -10.5, -6.0, -1.5, 3.0, 7.5, 12.0, 16.5, 21.0):
        sec_j = _plat_section(poly, sj)
        if sec_j is None or (sec_j[1] - sec_j[0]) < 1.2:
            continue
        w_j = 0.11
        tj0, tj1 = sec_j[0] + 0.34, sec_j[1] - 0.34
        if tj1 - tj0 < 0.45:
            continue
        pa0 = _plat_xy(sj - w_j * 0.5, tj0); pa1 = _plat_xy(sj + w_j * 0.5, tj0)
        pb1 = _plat_xy(sj + w_j * 0.5, tj1); pb0 = _plat_xy(sj - w_j * 0.5, tj1)
        wp = []
        for (px, pz) in (pa0, pa1, pb1, pb0):
            yy = _plat_plane_y(px, pz) + _plat_lift(sj) + 0.006
            wp.append((px, yy, pz))
        _wquad(sc, wp, "PlatformJointBandDE", (0.0, 1.0, 0.0), uv_scale=0.8, force_up=True)
        n_quads += 1
    # Cycle 5: longitudinal granite contrast inlay strip down the deck centre line (3 runs between joints)
    for (sa_l, sb_l) in ((-18.0, -10.5), (-10.5, 3.0), (3.0, 16.5), (16.5, 24.0)):
        sec_a = _plat_section(poly, sa_l); sec_b = _plat_section(poly, sb_l)
        if sec_a is None or sec_b is None:
            continue
        tma = 0.5 * (sec_a[0] + sec_a[1]); tmb = 0.5 * (sec_b[0] + sec_b[1])
        wl = 0.045
        q = [_plat_xy(sa_l, tma - wl), _plat_xy(sb_l, tmb - wl), _plat_xy(sb_l, tmb + wl), _plat_xy(sa_l, tma + wl)]
        wp = []
        for k, (px, pz) in enumerate(q):
            svx = sa_l if k in (0, 3) else sb_l
            wp.append((px, _plat_plane_y(px, pz) + _plat_lift(svx) + 0.005, pz))
        _wquad(sc, wp, "PlatformJointBandDE", (0.0, 1.0, 0.0), uv_scale=0.8, force_up=True)
        n_quads += 1

    # Cycle 6: warm timber-board bench-back paving strips along the waiting side (t = +edge, behind shelters/benches)
    # plus darker granite border inlays framing both yellow tactile guidance strips for stronger deck contrast
    for (sb0, sb1) in ((-15.5, -8.0), (-8.0, -0.5), (-0.5, 7.0), (7.0, 14.5), (14.5, 21.0)):
        sec_a = _plat_section(poly, sb0); sec_b = _plat_section(poly, sb1)
        if sec_a is None or sec_b is None:
            continue
        # warm timber-board waiting strip inboard of the south tactile band (on the deck center-south side)
        ta0, ta1 = sec_a[1] - 1.74, sec_a[1] - 1.08
        tb0, tb1 = sec_b[1] - 1.74, sec_b[1] - 1.08
        if (ta1 - ta0) < 0.45 or (tb1 - tb0) < 0.45:
            continue
        if min(ta0, tb0) < min(sec_a[0], sec_b[0]) + 0.40:
            continue
        # Cycle 8: split each strip into ~1.7 m timber planks (alternating warm toned wood-grain textures)
        # with 4-sided bevelled edges (chamfer strips) and dark transverse joints
        Ls = sb1 - sb0
        npl = max(2, int(round(Ls / 1.7)))
        for pi_k in range(npl):
            pa_s = sb0 + Ls * pi_k / npl + (0.03 if pi_k > 0 else 0.0) * 0.5
            pb_s = sb0 + Ls * (pi_k + 1) / npl - (0.03 if pi_k < npl - 1 else 0.0) * 0.5
            seca = _plat_section(poly, pa_s); secb = _plat_section(poly, pb_s)
            if seca is None or secb is None:
                continue
            ta0p, ta1p = seca[1] - 1.74, seca[1] - 1.08
            tb0p, tb1p = secb[1] - 1.74, secb[1] - 1.08

            def PP(sv, tv, lift):
                px, pz = _plat_xy(sv, tv)
                return (px, _plat_plane_y(px, pz) + _plat_lift(sv) + lift, pz)

            inset, t_top, t_rim = 0.028, 0.010, 0.003
            sa_in, sb_in = pa_s + inset, pb_s - inset
            ua0, ua1 = ta0p + inset, ta1p - inset
            ub0, ub1 = tb0p + inset, tb1p - inset
            mat_pl = "ShopSign_ks077_plank_light_g2" if (pi_k + int(abs(sb0))) % 2 == 0 else "ShopSign_ks077_plank_dark_g2"
            u0_tx, u1_tx = 0.065, 0.935
            # alternate grain orientation per plank (flip U/V) so adjacent boards never look identical
            v_flip = (pi_k % 2) == 1
            v0_t, v1_t = (1.0, 0.0) if v_flip else (0.0, 1.0)
            # top face (explicit longitudinal wood-grain UVs kept inside the non-end-grain span)
            _wquad_uv(sc, [PP(sa_in, ua0, t_top), PP(sb_in, ub0, t_top), PP(sb_in, ub1, t_top), PP(sa_in, ua1, t_top)],
                      mat_pl, (0.0, 1.0, 0.0),
                      uvs=[(u0_tx, v0_t), (u1_tx, v0_t), (u1_tx, v1_t), (u0_tx, v1_t)], force_up=True)
            n_quads += 1
            # 4-sided chamfered bevel strips dropping from top face to outer rim:
            # long edges sample shaded rim rows (V 0.03 / 0.97), transverse ends sample dark end-grain zones (U end bands)
            _wquad_uv(sc, [PP(sa_in, ua0, t_top), PP(sb_in, ub0, t_top), PP(sb_in, tb0p, t_rim), PP(sa_in, ta0p, t_rim)],
                      mat_pl, (0.0, 1.0, 0.0), uvs=[(u0_tx, 0.12), (u1_tx, 0.12), (u1_tx, 0.02), (u0_tx, 0.02)], force_up=True)
            _wquad_uv(sc, [PP(sa_in, ua1, t_top), PP(sb_in, ub1, t_top), PP(sb_in, tb1p, t_rim), PP(sa_in, ta1p, t_rim)],
                      mat_pl, (0.0, 1.0, 0.0), uvs=[(u0_tx, 0.88), (u1_tx, 0.88), (u1_tx, 0.98), (u0_tx, 0.98)], force_up=True)
            _wquad_uv(sc, [PP(sa_in, ua0, t_top), PP(sa_in, ua1, t_top), PP(pa_s, ta1p, t_rim), PP(pa_s, ta0p, t_rim)],
                      mat_pl, (0.0, 1.0, 0.0), uvs=[(0.038, 0.0), (0.010, 0.0), (0.010, 1.0), (0.038, 1.0)], force_up=True)
            _wquad_uv(sc, [PP(sb_in, ub0, t_top), PP(sb_in, ub1, t_top), PP(pb_s, tb1p, t_rim), PP(pb_s, tb0p, t_rim)],
                      mat_pl, (0.0, 1.0, 0.0), uvs=[(0.962, 0.0), (0.990, 0.0), (0.990, 1.0), (0.962, 1.0)], force_up=True)
            n_quads += 4
            # dark transverse plank joint at the plank boundary (shares rim elevation lines with both neighbours)
            if pi_k < npl - 1:
                sj = sb0 + Ls * (pi_k + 1) / npl
                secj = _plat_section(poly, sj)
                if secj is not None:
                    tj0, tj1 = secj[1] - 1.74, secj[1] - 1.08
                    qj = [_plat_xy(sj - 0.015, tj0), _plat_xy(sj + 0.015, tj0), _plat_xy(sj + 0.015, tj1), _plat_xy(sj - 0.015, tj1)]
                    wpj = []
                    for (px, pz) in qj:
                        wpj.append((px, _plat_plane_y(px, pz) + _plat_lift(sj) + 0.0025, pz))
                    _wquad(sc, wpj, "PlatformJointBandDE", (0.0, 1.0, 0.0), uv_scale=0.8, force_up=True)
                    n_quads += 1
    # Yellow tactile guidance strips on both long edges over the flat deck section
    for side_t, sgn in ((1, 1.0), (-1, -1.0)):
        s_start, s_end = -18.2, 24.6
        nseg = 10
        for k in range(nseg):
            sa = s_start + (s_end - s_start) * k / nseg
            sb = s_start + (s_end - s_start) * (k + 1) / nseg
            sec_a = _plat_section(poly, sa)
            sec_b = _plat_section(poly, sb)
            if sec_a is None or sec_b is None:
                continue
            t_lo_a, t_hi_a = sec_a[0] + 0.60, sec_a[0] + 1.02
            t_lo_b, t_hi_b = sec_b[0] + 0.60, sec_b[0] + 1.02
            if sgn < 0:
                t_lo_a, t_hi_a = sec_a[1] - 1.02, sec_a[1] - 0.60
                t_lo_b, t_hi_b = sec_b[1] - 1.02, sec_b[1] - 0.60
            if (t_hi_a - t_lo_a) < 0.3 or (t_hi_b - t_lo_b) < 0.3:
                continue
            p0 = _plat_xy(sa, t_lo_a)
            p1 = _plat_xy(sb, t_lo_b)
            p2 = _plat_xy(sb, t_hi_b)
            p3 = _plat_xy(sa, t_hi_a)
            wp = []
            for (px, pz), svx in ((p0, sa), (p1, sb), (p2, sb), (p3, sa)):
                yy = _plat_plane_y(px, pz) + _plat_lift(svx) + 0.010
                wp.append((px, yy, pz))
            _wquad(sc, wp, "PlatformTactileYellowDE", (0.0, 1.0, 0.0), uv_scale=1.0, force_up=True)
            n_quads += 1
            # Cycle 6: dark granite contrast border strips flanking the yellow tactile band
            if k % 2 == 0:
                dt_edge = (sec_b[0] - sec_a[0]) if sgn > 0 else (sec_b[1] - sec_a[1])
                for (bb0, bb1) in ((t_lo_a - 0.16, t_lo_a - 0.02), (t_hi_a + 0.02, t_hi_a + 0.16)):
                    sc_b0, sc_b1 = bb0 + dt_edge, bb1 + dt_edge
                    qb = [_plat_xy(sa, bb0), _plat_xy(sb, sc_b0), _plat_xy(sb, sc_b1), _plat_xy(sa, bb1)]
                    wpb = []
                    for (px, pz), svx in zip(qb, (sa, sb, sb, sa)):
                        yy = _plat_plane_y(px, pz) + _plat_lift(svx) + 0.008
                        wpb.append((px, yy, pz))
                    _wquad(sc, wpb, "PlatformJointBandDE", (0.0, 1.0, 0.0), uv_scale=0.8, force_up=True)
                    n_quads += 1
    return n_quads


def _add_tactile_strip(sc, pts, side, d0, d1, lift=0.012):
    """Yellow tactile guidance strip alongside platform sidewalk edge."""
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.2:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz * side, ux * side
        corners = [
            (ax + nx * d0, az + nz * d0),
            (ax + nx * d1, az + nz * d1),
            (bx + nx * d1, bz + nz * d1),
            (bx + nx * d0, bz + nz * d0),
        ]
        lp = []
        for wx, wz in corners:
            y = max(float(sc.road_y(wx, wz)), float(sc.ground_y(wx, wz))) + 0.128 + lift
            lp.append(sc.to_local(wx, y, wz))
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny < 0.0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
        idxs = [sc.mesh.add_vert(*pt) for pt in lp]
        sc.mesh.add_face(idxs, "PlatformTactileYellowDE",
                         uvs=[(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)], smooth=False)


def _add_timetable_vitrine(sc, wx, wz, yaw_deg, width=1.25, base_y=None):
    """Double-post glass NVV timetable vitrine on the tram platform."""
    gy = float(base_y) if base_y is not None else max(float(sc.road_y(wx, wz)), float(sc.ground_y(wx, wz)))
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    nx, nz = -uz, ux
    # posts
    for sgn in (-0.5, 0.5):
        px = wx + ux * width * sgn
        pz = wz + uz * width * sgn
        lx, ly, lz = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.4, lz + 2.15, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)
    # casing + timetable sheet
    _add_box_rot(sc, wx, gy + 1.42, wz, width + 0.14, 1.22, 0.09, rad, "IndustrialTrimDE")
    cx = wx + nx * 0.052
    cz = wz + nz * 0.052
    fx, fz = ux, uz
    rx, rz = -uz * 1.0, ux * 1.0
    # plane outward along (nx, nz): choose quad ordering via helper _wquad
    p0 = (cx + fx * width * 0.44 - rx * 0.46, gy + 1.42, cz + fz * width * 0.44 - rz * 0.46)
    p1 = (cx + fx * width * 0.44 + rx * 0.46, gy + 1.42, cz + fz * width * 0.44 + rz * 0.46)
    p2 = (cx - fx * width * 0.44 + rx * 0.46, gy + 1.42, cz - fz * width * 0.44 + rz * 0.46)
    p3 = (cx - fx * width * 0.44 - rx * 0.46, gy + 1.42, cz - fz * width * 0.44 - rz * 0.46)
    # hmm build clean rectangle using y extents
    y0, y1 = gy + 0.90, gy + 1.92
    c0 = (cx - ux * width * 0.42, y0, cz - uz * width * 0.42)
    c1 = (cx + ux * width * 0.42, y0, cz + uz * width * 0.42)
    c2 = (cx + ux * width * 0.42, y1, cz + uz * width * 0.42)
    c3 = (cx - ux * width * 0.42, y1, cz - uz * width * 0.42)
    lp = [sc.to_local(*pt) for pt in (c0, c1, c2, c3)]
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ol = (nx, 0.0, -nz)  # local y axis corresponds to -world z
    if cn[0] * ol[0] + cn[1] * ol[1] + cn[2] * ol[2] < 0.0:
        lp = [lp[3], lp[2], lp[1], lp[0]]
    idxs = [sc.mesh.add_vert(*pt) for pt in lp]
    sc.mesh.add_face(idxs, "FurnDE_NVV_Timetable", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # little roof cap
    _add_box_rot(sc, wx, gy + 2.12, wz, width + 0.22, 0.07, 0.34, rad, "IndustrialTrimDE")


VEHICLE_COLORS = [
    (222, 224, 226), (32, 44, 78), (146, 28, 28), (58, 62, 68),
    (198, 200, 202), (26, 86, 128), (232, 234, 236), (92, 96, 100),
    (44, 96, 70), (176, 178, 182),
]
TRUCK_BOX_MATS = ["TruckBoxWhiteDE", "TruckBoxBlueDE", "TruckBoxRedDE", "TruckBoxWhiteDE"]


def _place_block_street_life(sc, key, bounds, polys):
    """Cycle 4: curated + pre-scanned delivery trucks, extra parked cars with variety."""
    import json as _json
    sp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ks077_street_spots_c4.json")
    data = {}
    if os.path.exists(sp_path):
        try:
            data = _json.load(open(sp_path, "r", encoding="utf-8"))
        except Exception:
            data = {}
    # curated box trucks at loading bays (manually chosen from validated clean spots)
    curated_trucks = {
        "nw_w_s": [(5326, -9915, 8.0, 0), (5206, -9771, 90.0, 1)],
        "nw_w_n": [(5262, -10059, 0.0, 2), (5326, -9979, 0.0, 0), (5270, -9963, 4.0, 1)],
        "nw_e_s": [(5474, -9923, 0.0, 0), (5394, -9795, 0.0, 2), (5450, -9771, 0.0, 0)],
        "nw_e_n": [(5378, -10043, 0.0, 1), (5434, -9963, 0.0, 0), (5346, -10083, 0.0, 2)],
        "ne_s_w": [(5522, -9995, 0.0, 0), (5506, -10067, 0.0, 1), (5514, -10091, 0.0, 2)],
        "ne_s_e": [(5730, -9907, 0.0, 0), (5600, -10029, 0.0, 1), (5664, -10055, 0.0, 0)],
        "ne_n_w": [(5562, -9805, 0.0, 0)],
        "ne_n_e": [(5730, -9821, 0.0, 1)],
        "sw_w": [(5262, -9711, 0.0, 0), (5242, -9622, 0.0, 1)],
        "sw_e": [(5416, -9725, 0.0, 2), (5398, -9622, 0.0, 0)],
        "se_t": [],
        "se_w": [(5501, -9518, 0.0, 0), (5709, -9510, 0.0, 1), (5509, -9502, 0.0, 2), (5661, -9446, 0.0, 0), (5661, -9430, 0.0, 1)],
    }
    nt = 0
    for (tx, tz, tyaw, mi) in curated_trucks.get(key, []):
        if any(math.hypot(tx - px, tz - pz) < 7.5 for px, pz in PLACED_TRUCKS):
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.0 for px, pz in PLACED_CARS):
            continue
        if _add_safe_truck(sc, float(tx), float(tz), float(tyaw), bounds, polys=polys,
                           box_mat=TRUCK_BOX_MATS[mi % len(TRUCK_BOX_MATS)]):
            PLACED_TRUCKS.append((float(tx), float(tz)))
            nt += 1
    # extra parked cars: pick evenly spaced valid clean spots per block (tuned to stay <= 2.18 MiB at 512 px)
    extra_cap = {"nw_w_s": 0, "nw_w_n": 4, "nw_e_s": 4, "nw_e_n": 3, "ne_s_w": 4, "ne_s_e": 4,
                 "ne_n_w": 2, "ne_n_e": 3, "sw_w": 3, "sw_e": 4, "se_t": 0, "se_w": 4}.get(key, 3)
    cands = list(data.get("cars", {}).get(key, []))
    nc = 0
    for i, (cx, cz) in enumerate(cands):
        if nc >= extra_cap:
            break
        if any(math.hypot(cx - px, cz - pz) < 6.5 for px, pz in PLACED_CARS + PLACED_TRUCKS):
            continue
        # avoid existing curated PARKED_CARS coordinates
        if any(math.hypot(cx - px, cz - pz) < 5.5 for px, pz, *_ in PARKED_CARS):
            continue
        styles = ("sedan", "wagon", "sedan", "van", "sedan")
        style = styles[i % len(styles)] if key != "se_t" else "sedan"
        col = VEHICLE_COLORS[(i * 3 + len(key)) % len(VEHICLE_COLORS)]
        if _safe_parked_car(sc, float(cx), float(cz), 0.0, bounds, polys, style=style, color=col, placed_cars=PLACED_CARS):
            nc += 1
    print(f"[KS-077] {key} street-life trucks={nt} extra_cars={nc}", flush=True)
    return nt, nc


def _place_block_street_furniture(sc, key, bounds, polys):
    """Cycle 4: bike racks, wheelie-bin clusters, bollards, StVO signs, extra lamps, pallet stacks."""
    from mapkit import furniture_de as _fde
    n_bins = n_bikes = n_pallets = 0
    # bike racks on retail/station frontages
    bikes = {
        "nw_w_s": [(5312.0, -9838.0, 15.0)],
        "nw_w_n": [(5298.0, -10018.0, 10.0), (5246.0, -9978.0, 10.0)],
        "nw_e_s": [(5362.0, -9812.0, 5.0), (5408.0, -9838.0, 25.0), (5446.0, -9864.0, 15.0)],
        "nw_e_n": [(5384.0, -9962.0, 10.0)],
        "ne_s_w": [(5522.0, -9964.0, 10.0), (5512.0, -10032.0, 10.0)],
        "ne_s_e": [(5628.0, -9938.0, 10.0), (5694.0, -9978.0, 10.0), (5762.0, -9940.0, 10.0)],
        "ne_n_w": [],
        "ne_n_e": [(5722.0, -9818.0, 20.0), (5750.0, -9852.0, 20.0)],
        "sw_w": [(5230.0, -9598.0, 15.0), (5268.0, -9662.0, 15.0)],
        "sw_e": [(5368.0, -9618.0, 15.0), (5424.0, -9644.0, 15.0)],
        "se_t": [(5652.0, -9690.0, 20.0)],
        "se_w": [(5490.0, -9572.0, 15.0), (5662.0, -9584.0, 15.0), (5692.0, -9622.0, 15.0)],
    }
    for (bx, bz, by) in bikes.get(key, []):
        if _add_bike_rack(sc, bx, bz, by, bounds, polys=polys, bays=3):
            n_bikes += 1
    # waste bin clusters near loading bays / back entries
    bins = {
        "nw_w_s": [(5326.0, -9904.0, 12.0)],
        "nw_w_n": [(5288.0, -10038.0, 10.0), (5224.0, -10056.0, 10.0)],
        "nw_e_s": [(5436.0, -9856.0, 20.0), (5472.0, -9898.0, 20.0)],
        "nw_e_n": [(5374.0, -10062.0, 10.0)],
        "ne_s_w": [(5508.0, -10004.0, 10.0), (5530.0, -10068.0, 10.0)],
        "ne_s_e": [(5632.0, -9928.0, 10.0), (5700.0, -9970.0, 10.0), (5748.0, -10022.0, 10.0)],
        "ne_n_w": [],
        "ne_n_e": [(5700.0, -9840.0, 20.0), (5756.0, -9858.0, 20.0)],
        "sw_w": [(5220.0, -9590.0, 15.0), (5240.0, -9668.0, 15.0)],
        "sw_e": [(5350.0, -9608.0, 15.0), (5410.0, -9634.0, 15.0)],
        "se_t": [(5672.0, -9688.0, 15.0)],
        "se_w": [(5482.0, -9562.0, 15.0), (5650.0, -9572.0, 15.0), (5672.0, -9628.0, 15.0)],
    }
    bin_cols = ["WasteBinGreenDE", "WasteBinBlueDE", "WasteBinGreyDE"]
    for bi, (bx, bz, by) in enumerate(bins.get(key, [])):
        for k in range(2):
            ox = (k - 0.5) * 0.74
            rad = math.radians(by)
            px = bx + ox * math.cos(rad); pz = bz + ox * math.sin(rad)
            if _add_wheelie_bin(sc, px, pz, by, bounds, polys=polys, color=bin_cols[(bi + k) % 3]):
                n_bins += 1
    # loading-bay pallets
    pallets = {
        "nw_w_n": [(5262.0, -10052.0, 10.0), (5320.0, -9972.0, 10.0)],
        "nw_e_s": [(5462.0, -9918.0, 10.0)],
        "nw_e_n": [],
        "ne_s_w": [(5520.0, -9986.0, 10.0)],
        "ne_s_e": [(5724.0, -9900.0, 10.0), (5602.0, -10018.0, 10.0)],
        "sw_w": [(5262.0, -9704.0, 10.0)],
        "sw_e": [(5418.0, -9708.0, 10.0)],
        "se_w": [(5508.0, -9510.0, 10.0), (5700.0, -9502.0, 10.0), (5654.0, -9438.0, 10.0)],
    }
    for (px, pz, py) in pallets.get(key, []):
        if _add_pallet_stack(sc, px, pz, py, bounds, polys=polys):
            n_pallets += 1
    # extra StVO signs & bollards at loading bays / corner
    sign_sets = {
        "nw_w_s": [(5330.0, -9910.0, 10.0, "Z286")],
        "nw_w_n": [(5264.0, -10066.0, 0.0, "Z283"), (5322.0, -9982.0, 0.0, "Z286")],
        "nw_e_s": [(5470.0, -9914.0, 0.0, "Z283"), (5400.0, -9788.0, 120.0, "Z286")],
        "nw_e_n": [(5380.0, -10040.0, 0.0, "Z283")],
        "ne_s_w": [(5526.0, -9998.0, 0.0, "Z283")],
        "ne_s_e": [(5728.0, -9912.0, 0.0, "Z283"), (5572.0, -9922.0, 120.0, "Z286")],
        "ne_n_w": [(5566.0, -9800.0, 30.0, "Z283")],
        "ne_n_e": [(5734.0, -9826.0, 0.0, "Z283")],
        "sw_w": [(5266.0, -9716.0, 90.0, "Z283")],
        "sw_e": [(5412.0, -9728.0, 0.0, "Z283"), (5402.0, -9616.0, 180.0, "Z286")],
        "se_t": [(5600.0, -9720.0, 30.0, "Z286")],
        "se_w": [(5506.0, -9514.0, 0.0, "Z283"), (5702.0, -9506.0, 0.0, "Z286"), (5658.0, -9444.0, 0.0, "Z283")],
    }
    for (sx, sz, syaw, code) in sign_sets.get(key, []):
        _safe_prop(sc, _emit_stvo_sign, sx, sz, bounds, radius_check=0.8, polys=polys,
                   bld_margin=0.8, yaw=syaw, code=code, height=2.2)
    # bollard protection rows near yards
    bollards = {
        "nw_w_s": [(5332.0, -9904.0), (5332.0, -9911.0)],
        "nw_w_n": [(5266.0, -10048.0), (5270.0, -10048.0), (5274.0, -10048.0)],
        "sw_w": [(5266.0, -9702.0), (5270.0, -9702.0)],
        "se_w": [(5508.0, -9508.0), (5512.0, -9508.0), (5704.0, -9502.0), (5708.0, -9502.0)],
    }
    for (bx, bz) in bollards.get(key, []):
        _safe_prop(sc, _fde.add_stvo_bollard, bx, bz, bounds, radius_check=0.7, polys=polys,
                   bld_margin=0.7, yaw=0.0, style="drop_post")
    return n_bins, n_bikes, n_pallets


def _details_nw(sc, key, bounds, polys, placed_trees):
    n_spec = _apply_spec_sidewalks(sc, key, bounds)
    print(f"[KS-077] {key} spec sidewalks={n_spec}", flush=True)
    # extra short frontage walks at retail edge (strict block bounds automatic via _safe_sidewalk)
    for pts, side, w in [
        ([(5247.0, -9837.0), (5263.0, -9837.0)], 1, 2.2),
        ([(5307.0, -9855.0), (5323.0, -9855.0)], -1, 2.2),
        ([(5319.0, -9909.0), (5330.3, -9920.3)], 1, 2.2),
        ([(5301.0, -9945.0), (5313.0, -9945.0)], 1, 2.2),
    ]:
        _safe_sidewalk(sc, bounds, pts, side=side, width=w, sett_gutter=(0.0 if key == "nw_w_s" else 0.22))

    # Embedded tram rails + cobble bed + full catenary along Hollaendische Strasse diagonal
    sb = _seam_bounds(key, bounds, 0.9)
    nr, nb = _add_tram_rails_and_bed(sc, sb, FSB_TRAM_TRACKS)
    cb = _seam_bounds(key, bounds, 2.4)
    nm = _add_catenary_tracks(sc, cb, FSB_TRAM_TRACKS, polys=polys, spacing=(34.0 if key == "ne_n_w" else 27.0), mast_bounds=bounds)
    print(f"[KS-077] {key} tram rails={nr} bed={nb} auto_masts={nm}", flush=True)

    # Zebra crossings + stop lines + lane arrows (RM_* decals) — partitioned per sub-block (no duplicates)
    if key == "nw_e_s":
        _add_rm_crosswalk(sc, 5354.5, -9756.4, 74.0, length=8.0, width=3.0)
        _add_rm_crosswalk(sc, 5496.9, -9801.8, -26.7 - 90.0, length=8.0, width=2.8)
        _add_rm_crosswalk(sc, 5492.5, -9821.8, 54.8 - 90.0, length=10.0, width=3.0)
        _add_rm_crosswalk(sc, 5492.6, -9808.1, 76.0, length=6.8, width=2.8)
        _add_rm_crosswalk(sc, 5467.2, -9809.5, 158.0, length=5.5, width=2.8)
        _add_rm_stop_line(sc, 5488.0, -9814.0, 62.0, length=3.6, width=0.42)

    # Trimmed privet hedges (alphaMode=MASK) - extended continuous runs
    for i, (pts, seed, mlen) in enumerate([
        ([(5300.0, -9852.0), (5322.0, -9852.0)], 701, 12.0),
        ([(5392.0, -9858.0), (5410.0, -9858.0)], 703, 12.0),
        ([(5320.0, -9935.0), (5335.0, -9935.0)], 705, 11.5),
        ([(5420.0, -9960.0), (5438.0, -9960.0)], 707, 6.0),
        ([(5276.0, -10038.0), (5262.0, -10038.0)], 709, 11.0),
        ([(5350.0, -9784.0), (5366.0, -9784.0)], 711, 11.0),
    ]):
        _safe_hedge(sc, pts, bounds, seed, polys=polys, height=1.05, max_len=mlen)

    # Native trees (no baked geometry) — dense mixed species incl. Bauhaus frontage
    for idx, (tx, tz, sp, scv) in enumerate([
        (5398.2, -9919.8, "linden", 1.00), (5308.2, -9943.8, "oak", 1.05),
        (5350.2, -9817.8, "linden", 0.95), (5272.2, -9799.8, "linden", 0.98),
        (5350.2, -9829.8, "birch", 0.92), (5374.2, -9889.8, "linden", 1.02),
        (5338.2, -9823.8, "linden", 0.96), (5320.2, -9937.8, "oak", 1.00),
        (5404.2, -9907.8, "birch", 0.92), (5350.2, -9805.8, "linden", 0.94),
        (5320.2, -9955.8, "linden", 0.98), (5386.2, -9925.8, "linden", 1.00),
        (5296.2, -9799.8, "oak", 0.96),
        # Cycle 2 additions
        (5325.0, -9875.0, "linden", 0.98), (5310.0, -9895.0, "birch", 0.92),
        (5290.0, -9922.0, "linden", 1.00), (5230.0, -9935.0, "oak", 1.02),
        (5250.0, -9935.0, "linden", 0.96), (5360.0, -9805.0, "linden", 0.94),
        (5380.0, -9845.0, "conifer", 0.95), (5406.8, -9826.8, "linden", 0.98),
        (5440.0, -9840.0, "oak", 1.00), (5445.0, -10020.0, "linden", 0.98),
        (5465.0, -9970.0, "birch", 0.94), (5355.0, -9842.0, "linden", 0.95),
        (5395.0, -9835.0, "oak", 0.98), (5425.0, -9870.0, "linden", 0.96),
        (5315.0, -9975.0, "linden", 0.95), (5366.0, -9968.0, "birch", 0.92),
        (5430.0, -9940.0, "conifer", 0.92), (5470.0, -9895.0, "linden", 0.94),
        (5285.0, -9860.0, "linden", 0.96), (5418.0, -10030.0, "oak", 0.98),
        (5468.0, -10055.0, "linden", 0.95), (5378.0, -10015.0, "linden", 0.95),
        # Cycle 4 additions to replace seam-lost / under-planted NW blocks
        (5296.0, -10052.0, "linden", 0.96), (5308.0, -10042.0, "oak", 0.98),
        (5282.0, -9968.0, "linden", 0.95), (5332.0, -10028.0, "birch", 0.92),
        (5216.0, -9988.0, "linden", 0.96), (5246.0, -10062.0, "linden", 0.94),
        (5372.0, -9972.0, "linden", 0.96), (5444.0, -9968.0, "oak", 0.98),
        (5456.0, -10004.0, "linden", 0.95), (5400.0, -9988.0, "birch", 0.92),
        (5418.0, -10064.0, "linden", 0.96), (5476.0, -10076.0, "oak", 0.98),
        (5292.0, -9892.0, "linden", 0.96), (5248.0, -9916.0, "oak", 0.98),
        (5358.0, -9934.0, "linden", 0.95),
    ]):
        _safe_tree(sc, tx, tz, bounds, placed_trees, polys=polys, species=sp, scale=scv,
                   yaw=(idx * 53.0 + 11.0) % 360.0)

    # Small terrain-conforming lawn patches (parking verges) — strict block ownership
    if key not in ("nw_w_s", "nw_e_n", "ne_n_w", "se_t", "se_w"):
        for cx, cz in [(5350.2, -9817.8), (5322.0, -9938.0), (5400.0, -9920.0), (5330.0, -9880.0), (5368.0, -9905.0),
                       (5260.0, -10036.0), (5410.0, -10040.0), (5382.0, -9976.0)]:
            if _in_b(bounds, cx, cz, 2.0) and not sc.is_asphalt(cx, cz) and _dist_to_polys(cx, cz, polys) > 3.4:
                _add_lawn_patch(sc, cx, cz, half=2.3, mat="grass")

    # Retail parking forecourt furniture
    for bx, bz, yaw in [(5358.0, -9816.0, 10.0), (5392.0, -9848.0, 185.0), (5296.0, -10022.0, 10.0)]:
        _safe_prop(sc, furniture_de.add_german_park_bench, bx, bz, bounds, radius_check=1.5,
                   polys=polys, yaw=yaw, length=1.8)
    for px, pz in [(5376.0, -9812.0), (5330.0, -9858.0), (5432.2, -9875.2), (5318.0, -10010.0), (5442.0, -9960.0)]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.15,
                   polys=polys, yaw=0.0, with_shrub=True, seed=int(px))
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 5350.0, -9814.5, bounds, radius_check=1.1,
               polys=polys, yaw=25.0)
    _safe_prop(sc, furniture_de.add_glass_recycling_bank, 5438.0, -9860.0, bounds, radius_check=3.0,
               polys=polys, yaw=15.0)
    for sx, sz, syaw, code in [(5348.0, -9812.5, 70.0, "205"), (5338.0, -9848.0, 250.0, "Z274-30")]:
        code = "Z" + code if code == "205" else code
        _safe_prop(sc, _emit_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   polys=polys, yaw=syaw, code=code, height=2.2)
    _safe_lamps(sc, [(5330.0, -9840.0), (5375.0, -9840.0), (5420.0, -9830.0),
                     (5302.2, -9927.2), (5380.0, -9940.0), (5450.0, -9900.0), (5312.0, -9890.0),
                     (5268.0, -10016.0), (5412.0, -10022.0), (5246.0, -10060.0)],
                bounds, polys=polys, spacing=28.0, height=7.8)
    _place_parked_cars(sc, bounds, polys)
    _place_block_street_life(sc, key, bounds, polys)
    _place_block_street_furniture(sc, key, bounds, polys)


def _details_ne(sc, key, bounds, polys, placed_trees):
    n_spec = _apply_spec_sidewalks(sc, key, bounds)
    print(f"[KS-077] {key} spec sidewalks={n_spec}", flush=True)
    sb = _seam_bounds(key, bounds, 0.9)
    nr, nb = _add_tram_rails_and_bed(sc, sb, FSB_TRAM_TRACKS)
    cb = _seam_bounds(key, bounds, 2.4)
    nm = _add_catenary_tracks(sc, cb, FSB_TRAM_TRACKS, polys=polys, spacing=27.0, mast_bounds=bounds)
    print(f"[KS-077] {key} tram rails={nr} bed={nb} auto_masts={nm}", flush=True)

    # Zebra crossings + stop lines + lane arrows on Bunsenstrasse / Hollaendische Strasse (ne_n_w owns them)
    if key == "ne_n_w":
        _add_rm_crosswalk(sc, 5520.4, -9817.2, 157.8 - 90.0, length=13.0, width=3.2)
        _add_rm_crosswalk(sc, 5526.3, -9795.3, -124.5 - 90.0, length=10.0, width=3.0)
        _add_rm_crosswalk(sc, 5513.5, -9792.5, 52.1 - 90.0, length=8.0, width=2.8)
        _add_rm_crosswalk(sc, 5592.0, -9826.8, 176.9 - 90.0, length=6.4, width=2.8)
        _add_rm_crosswalk(sc, 5503.4, -9826.9, 142.0, length=8.0, width=3.0)
        _add_rm_stop_line(sc, 5520.5, -9809.5, 62.0, length=3.6, width=0.42)
        _add_rm_stop_line(sc, 5525.0, -9798.0, 62.0, length=3.6, width=0.42)
        _add_rm_stop_line(sc, 5590.0, -9824.0, 170.0, length=3.6, width=0.42)
        _add_rm_stop_line(sc, 5530.0, -9790.0, 62.0, length=3.6, width=0.42)
        _add_rm_stop_line(sc, 5540.0, -9780.0, 62.0, length=3.6, width=0.42)
        _add_rm_arrow(sc, 5540.0, -9821.0, 160.0)
        _add_rm_arrow(sc, 5565.0, -9738.0, 43.0)
        _add_rm_arrow(sc, 5600.0, -9827.0, 160.0)
        _add_rm_arrow(sc, 5620.0, -9832.0, 160.0)
        _add_rm_arrow(sc, 5640.0, -9840.0, 160.0)
        # Cycle 4: continuous flush granite dropped-curb apron closing the NE corner gap
        n_ap = _add_granite_apron(sc)
        print(f"[KS-077] ne_n_w NE corner granite apron segs={n_ap}", flush=True)

    for pts, seed, mlen in [
        ([(5570.0, -9840.0), (5590.0, -9840.0)], 721, 10.5),
        ([(5512.0, -9920.0), (5512.0, -9944.0)], 723, 11.0),
        ([(5720.0, -9802.0), (5736.0, -9802.0)], 725, 11.0),
        ([(5620.0, -9940.0), (5638.0, -9940.0)], 727, 11.0),
    ]:
        _safe_hedge(sc, pts, bounds, seed, polys=polys, height=1.05, max_len=mlen)

    for idx, (tx, tz, sp, scv) in enumerate([
        (5530.2, -9949.8, "oak", 1.04), (5584.2, -9865.8, "linden", 0.98),
        (5710.2, -9967.8, "linden", 1.00), (5704.2, -9979.8, "birch", 0.92),
        (5518.2, -9949.8, "linden", 0.96), (5530.2, -9961.8, "linden", 0.98),
        (5560.2, -9817.8, "linden", 0.94), (5542.2, -9949.8, "birch", 0.92),
        (5596.2, -9871.8, "linden", 0.98), (5650.2, -9907.8, "oak", 1.02),
        (5644.2, -9919.8, "linden", 0.98), (5518.2, -9961.8, "linden", 0.96),
        (5518.2, -9937.8, "linden", 0.96),
        # Cycle 2 additions
        (5560.0, -9845.0, "linden", 0.96), (5570.0, -9870.0, "oak", 1.00),
        (5590.0, -9875.0, "linden", 0.98), (5680.0, -9900.0, "linden", 0.98),
        (5700.0, -9930.0, "conifer", 0.95), (5720.0, -9950.0, "linden", 0.96),
        (5660.0, -9950.0, "oak", 1.02), (5740.0, -9910.0, "linden", 0.96),
        (5610.0, -10010.0, "linden", 0.98), (5640.0, -10030.0, "birch", 0.92),
        (5610.0, -9800.0, "linden", 0.95), (5640.0, -9810.0, "linden", 0.96),
        (5664.0, -9885.0, "oak", 0.98), (5626.0, -9908.0, "linden", 0.94),
        (5548.0, -9890.0, "birch", 0.92), (5728.0, -9975.0, "linden", 0.96),
        (5684.0, -9988.0, "conifer", 0.94), (5596.0, -9928.0, "linden", 0.96),
        (5748.0, -9845.0, "linden", 0.95), (5724.0, -9856.0, "oak", 0.98),
        (5688.0, -9822.0, "linden", 0.96), (5568.0, -10040.0, "linden", 0.96),
        (5560.0, -9976.0, "birch", 0.92), (5632.0, -9948.0, "linden", 0.95),
        # Cycle 4 additions for split blocks
        (5522.0, -10024.0, "linden", 0.96), (5528.0, -10056.0, "oak", 0.98),
        (5508.0, -9982.0, "birch", 0.92), (5536.0, -10084.0, "linden", 0.95),
        (5668.0, -9972.0, "linden", 0.96), (5732.0, -9996.0, "oak", 0.98),
        (5764.0, -9944.0, "linden", 0.95), (5612.0, -9926.0, "linden", 0.96),
        (5784.0, -9968.0, "birch", 0.92), (5644.0, -10076.0, "linden", 0.95),
        (5588.0, -10084.0, "oak", 0.98), (5700.0, -10020.0, "linden", 0.96),
        (5760.0, -9800.0, "linden", 0.95), (5774.0, -9832.0, "oak", 0.98),
        (5694.0, -9786.0, "linden", 0.96), (5720.0, -9806.0, "birch", 0.92),
        (5750.0, -9872.0, "linden", 0.95), (5716.0, -9876.0, "linden", 0.95),
        (5542.0, -9866.0, "linden", 0.96), (5644.0, -9866.0, "oak", 0.98),
    ]):
        _safe_tree(sc, tx, tz, bounds, placed_trees, polys=polys, species=sp, scale=scv,
                   yaw=(idx * 59.0 + 23.0) % 360.0)

    if key not in ("nw_w_s", "nw_e_n", "ne_n_w", "se_t", "se_w"):
        for cx, cz in [(5584.0, -9866.0), (5706.0, -9974.0), (5662.0, -9908.0),
                       (5600.0, -9850.0), (5680.0, -9880.0), (5620.0, -9920.0),
                       (5530.0, -10030.0), (5710.0, -10020.0), (5756.0, -9844.0)]:
            if _in_b(bounds, cx, cz, 2.0) and not sc.is_asphalt(cx, cz) and _dist_to_polys(cx, cz, polys) > 4.2:
                _add_lawn_patch(sc, cx, cz, half=2.4, mat="grass")

    # Bunsenstrasse industrial forecourt furniture
    _safe_prop(sc, furniture_de.add_nvv_stop_pylon, 5590.0, -9835.0, bounds, radius_check=1.0,
               polys=polys, yaw=150.0)
    for bx, bz, byaw in [(5562.8, -9821.2, 160.0), (5728.0, -9806.0, 20.0)]:
        _safe_prop(sc, furniture_de.add_german_park_bench, bx, bz, bounds, radius_check=1.5,
                   polys=polys, yaw=byaw, length=1.8)
    if key == "ne_n_w":
        # Cycle 6: glass recycling bank moved to the adjacent ne_n_e side yard to free NE-W budget headroom
        pass
    if key == "ne_n_e":
        # Cycle 6: relocated Weissglas/Braunglas/Gruenglas igloo bank on the Toeniesweg side yard
        _safe_prop(sc, furniture_de.add_glass_recycling_bank, 5720.0, -9840.0, bounds, radius_check=2.1,
                   polys=polys, yaw=20.0)
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 5586.0, -9816.0, bounds, radius_check=1.1,
               polys=polys, yaw=150.0)
    for px, pz in [(5580.0, -9830.8), (5530.0, -9905.0), (5650.0, -9845.0), (5718.0, -9816.0)]:
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.15,
                   polys=polys, yaw=0.0, with_shrub=True, seed=int(px))
    for sx, sz, syaw, code in [(5560.0, -9820.0, 150.0, "Z205"), (5600.0, -9822.0, 330.0, "Z274-30")]:
        _safe_prop(sc, _emit_stvo_sign, sx, sz, bounds, radius_check=0.8,
                   polys=polys, yaw=syaw, code=code, height=2.2)
    _safe_lamps(sc, [(5565.0, -9831.8), (5610.0, -9846.0), (5640.0, -10020.0),
                     (5690.0, -9950.0), (5540.0, -9960.0), (5632.0, -9800.0),
                     (5712.0, -9814.0), (5654.0, -9926.0), (5536.0, -10040.0)],
                bounds, polys=polys, spacing=30.0, height=7.8)
    _place_parked_cars(sc, bounds, polys)
    _place_block_street_life(sc, key, bounds, polys)
    _place_block_street_furniture(sc, key, bounds, polys)


def _details_sw(sc, key, bounds, polys, placed_trees):
    n_spec = _apply_spec_sidewalks(sc, key, bounds)
    print(f"[KS-077] {key} spec sidewalks={n_spec}", flush=True)
    for pts, side, w in [
        ([(5247.0, -9591.0), (5263.0, -9591.0)], 1, 2.2),
        ([(5301.0, -9735.0), (5317.0, -9735.0)], 1, 2.2),
        ([(5301.0, -9747.0), (5307.4, -9753.4)], 1, 2.2),
    ]:
        _safe_sidewalk(sc, bounds, pts, side=side, width=w)

    for pts, seed, mlen in [
        ([(5224.0, -9680.0), (5224.0, -9700.0)], 741, 12.0),
        ([(5330.0, -9724.0), (5352.0, -9724.0)], 743, 13.0),
        ([(5390.0, -9740.0), (5412.0, -9740.0)], 745, 13.0),
        ([(5230.0, -9500.0), (5230.0, -9520.0)], 747, 13.0),
        ([(5360.0, -9610.0), (5382.0, -9610.0)], 749, 12.5),
        ([(5290.0, -9704.0), (5306.0, -9704.0)], 751, 11.5),
    ]:
        _safe_hedge(sc, pts, bounds, seed, polys=polys, height=1.08, max_len=mlen)

    for idx, (tx, tz, sp, scv) in enumerate([
        (5380.2, -9721.8, "linden", 1.00), (5308.2, -9697.8, "linden", 0.98),
        (5314.2, -9499.8, "oak", 1.04), (5416.2, -9595.8, "linden", 1.00),
        (5410.2, -9607.8, "birch", 0.92), (5308.2, -9709.8, "linden", 0.96),
        (5380.2, -9709.8, "birch", 0.92), (5320.2, -9601.8, "linden", 0.98),
        (5320.2, -9697.8, "linden", 0.98), (5368.2, -9721.8, "linden", 0.96),
        (5392.2, -9721.8, "oak", 1.00), (5314.2, -9511.8, "linden", 0.96),
        (5380.2, -9733.8, "linden", 0.98),
        # Cycle 2 additions
        (5290.0, -9480.0, "linden", 0.96), (5305.0, -9560.0, "oak", 1.00),
        (5310.0, -9620.0, "linden", 0.98), (5325.0, -9670.0, "birch", 0.92),
        (5345.0, -9715.0, "linden", 0.96), (5365.0, -9715.0, "linden", 0.98),
        (5400.0, -9410.0, "linden", 0.98), (5380.0, -9420.0, "oak", 1.02),
        (5395.0, -9560.0, "linden", 0.96), (5415.0, -9700.0, "linden", 0.98),
        (5420.0, -9460.0, "conifer", 0.96), (5435.0, -9650.0, "linden", 0.95),
        (5420.0, -9530.0, "birch", 0.92), (5350.0, -9415.0, "linden", 0.96),
        (5372.0, -9485.0, "linden", 0.96), (5344.0, -9565.0, "oak", 0.98),
        (5290.0, -9655.0, "linden", 0.95), (5264.0, -9645.0, "linden", 0.95),
        (5245.0, -9662.0, "linden", 0.94), (5250.0, -9540.0, "linden", 0.94),
        (5326.0, -9472.0, "conifer", 0.94), (5402.0, -9685.0, "linden", 0.96),
        # Cycle 4 additions for split SW blocks
        (5312.0, -9452.0, "linden", 0.96), (5300.0, -9428.0, "oak", 0.98),
        (5236.0, -9456.0, "linden", 0.95), (5244.0, -9524.0, "linden", 0.96),
        (5276.0, -9500.0, "birch", 0.92), (5284.0, -9624.0, "linden", 0.95),
        (5238.0, -9612.0, "oak", 0.98), (5220.0, -9642.0, "linden", 0.94),
        (5310.0, -9684.0, "linden", 0.96), (5296.0, -9662.0, "oak", 0.98),
        (5308.0, -9552.0, "linden", 0.95), (5424.0, -9438.0, "linden", 0.96),
        (5432.0, -9628.0, "oak", 0.98), (5402.0, -9646.0, "linden", 0.95),
        (5428.0, -9578.0, "birch", 0.92), (5388.0, -9502.0, "linden", 0.96),
    ]):
        _safe_tree(sc, tx, tz, bounds, placed_trees, polys=polys, species=sp, scale=scv,
                   yaw=(idx * 61.0 + 17.0) % 360.0)

    for cx, cz in [(5308.0, -9700.0), (5314.0, -9505.0), (5413.0, -9600.0),
                   (5300.0, -9580.0), (5380.0, -9480.0), (5248.0, -9600.0),
                   (5240.0, -9470.0), (5296.0, -9640.0)]:
        if _in_b(bounds, cx, cz, 2.0) and not sc.is_asphalt(cx, cz) and _dist_to_polys(cx, cz, polys) > 3.4:
            _add_lawn_patch(sc, cx, cz, half=2.3, mat="grass")

    _safe_prop(sc, furniture_de.add_german_park_bench, 5248.0, -9582.0, bounds, radius_check=1.5,
               polys=polys, yaw=90.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 5264.0, -9583.1, bounds, radius_check=1.15,
               polys=polys, yaw=0.0, with_shrub=True, seed=5264)
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 5290.0, -9582.0, bounds, radius_check=1.1,
               polys=polys, yaw=80.0)
    _safe_prop(sc, _emit_stvo_sign, 5280.0, -9580.0, bounds, radius_check=0.8,
               polys=polys, yaw=90.0, code="Z205", height=2.2)
    _safe_lamps(sc, [(5247.0, -9700.0), (5310.0, -9735.0), (5330.0, -9600.0),
                     (5385.0, -9728.0), (5415.0, -9570.0), (5334.0, -9560.0),
                     (5336.0, -9460.0), (5320.0, -9500.0), (5246.0, -9640.0), (5420.0, -9466.0)],
                bounds, polys=polys, spacing=30.0, height=8.2)
    _place_parked_cars(sc, bounds, polys)
    _place_block_street_life(sc, key, bounds, polys)
    _place_block_street_furniture(sc, key, bounds, polys)


def _details_se(sc, key, bounds, polys, placed_trees):
    # --- 1. Hollaendische Strasse tram stop (se_t block): raised granite-coped island slab (Cycle 4 refit) ---
    if key == "se_t":
        _ensure_custom_tex(sc)
        n_plat = _add_raised_platform(sc)
        print(f"[KS-077] {key} raised platform quads={n_plat}", flush=True)
        for pts, side, w in [
            ([(5523.0, -9717.0), (5523.0, -9701.0)], 1, 2.2),
            ([(5553.0, -9699.0), (5553.0, -9683.0)], 1, 2.2),
        ]:
            _safe_sidewalk(sc, bounds, pts, side=side, width=w)
    n_spec = _apply_spec_sidewalks(sc, key, bounds)
    print(f"[KS-077] {key} spec sidewalks={n_spec}", flush=True)

    sb = _seam_bounds(key, bounds, 0.9)
    nr, nb = _add_tram_rails_and_bed(sc, sb, FSB_TRAM_TRACKS)
    cb = _seam_bounds(key, bounds, 2.4)
    # Cycle 9: slightly wider catenary span (34 m) on the SE tram corridor trims 2-3 over-dense masts for headroom
    nm = _add_catenary_tracks(sc, cb, FSB_TRAM_TRACKS, polys=polys, spacing=(34.0 if key == "se_t" else 27.0), mast_bounds=bounds)
    print(f"[KS-077] {key} tram rails={nr} bed={nb} auto_masts={nm}", flush=True)

    if key == "se_t":
        # Glass NVV shelters along platform (grounded on slab top where on platform)
        furniture_de._bind_furniture_materials(sc)
        for sx, sz, syaw in [(5490.5, -9747.4, -8.0), (5519.5, -9743.4, -8.0)]:
            _safe_prop(sc, sc.add_bus_shelter, sx, sz, bounds, radius_check=2.2,
                       polys=polys, bld_margin=1.5, yaw=syaw, bays=2, style="de_glass_dark")

        # NVV stop pylons, benches, planters, bollards, StVO signs + timetable vitrine ON the raised slab
        for px, pz, pyaw in [(5497.2, -9746.0, 82.0), (5525.2, -9742.0, 82.0)]:
            _safe_prop(sc, furniture_de.add_nvv_stop_pylon, px, pz, bounds, radius_check=1.0,
                       polys=polys, yaw=pyaw, base_y_fn=_slab_top_y)
        try:
            by_v = _slab_top_y(sc, 5506.2, -9745.8)
            _add_timetable_vitrine(sc, 5506.2, -9745.8, 82.0, width=1.15, base_y=by_v)
        except Exception as exc:
            print(f"[KS-077][warn] vitrine: {exc}", flush=True)
        for bx, bz, byaw in [(5499.8, -9745.9, 82.0)]:
            _safe_prop(sc, furniture_de.add_german_park_bench, bx, bz, bounds, radius_check=1.5,
                       polys=polys, yaw=byaw, length=1.8, base_y_fn=_slab_top_fn)
        for px, pz in [(5486.0, -9748.4), (5523.0, -9742.4)]:
            _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds, radius_check=1.15,
                       polys=polys, yaw=0.0, with_shrub=True, seed=int(px), base_y_fn=_slab_top_fn)
        for bx, bz in [(5484.0, -9748.6), (5526.5, -9741.9)]:
            _safe_prop(sc, furniture_de.add_stvo_bollard, bx, bz, bounds, radius_check=0.8,
                       polys=polys, yaw=0.0, style="drop_post", base_y_fn=_slab_top_fn)
        for sx, sz, syaw, code in [(5503.0, -9745.4, 82.0, "H"), (5488.0, -9748.0, 82.0, "Z205"),
                                   (5518.0, -9742.6, 82.0, "Z205")]:
            _safe_prop(sc, _emit_stvo_sign, sx, sz, bounds, radius_check=0.8,
                       polys=polys, yaw=syaw, code=code, height=2.2, base_y_fn=_slab_top_fn)
        # Platform lighting columns (slim LED masts rooted into the raised island slab)
        for lx0, lz0 in [(5505.4, -9744.3), (5521.8, -9742.3), (5492.0, -9745.9)]:
            if not _point_in_poly(lx0, lz0, PLAT_POLY) or sc.is_asphalt(lx0, lz0):
                continue
            gy = _slab_top_y(sc, lx0, lz0)
            lx, ly, lz = sc.to_local(lx0, gy, lz0)
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.55, lz + 4.9, 0.06, "DarkMetalFrameDE", segs=6, cap_top=True)
            _add_box_rot(sc, lx0, gy + 4.95, lz0, 0.95, 0.08, 0.22, 0.25, "GalvSteelDE", skip_bottom=True)
        # Cable-stayed platform flag mast at the west end of the island (slim pole + double-arm luminaire)
        try:
            fx, fz = 5485.2, -9748.3
            if _point_in_poly(fx, fz, PLAT_POLY):
                fgy = _slab_top_y(sc, fx, fz)
                flx, fly, flz = sc.to_local(fx, fgy, fz)
                sc.mesh.add_cylinder_world(flx, fly, flz - 0.45, flz + 6.2, 0.075, "DarkMetalFrameDE", segs=6, cap_top=True)
                _add_box_rot(sc, fx, fgy + 6.15, fz, 1.25, 0.10, 0.34, -0.14, "GalvSteelDE", skip_bottom=True)
        except Exception as exc:
            print(f"[KS-077][warn] platform mast: {exc}", flush=True)

        # Cycle 7: compacted paver service-van bay pad + painted bay outline beside the grass verge
        nvb = _add_vant_bay_pad(sc, 5653.4, -9679.5, -24.7, L=7.4, W=3.1)
        print(f"[KS-077] se_t van bay pad segs={nvb}", flush=True)
        # Zebra crossings on Holländische Strasse (platform approach)
        _add_rm_crosswalk(sc, 5552.0, -9744.0, 40.0, length=8.0, width=3.0)
        _add_rm_arrow(sc, 5580.0, -9725.0, 43.0)
        # extra platform-side frontage walks / furniture
        for pts, side, w in [
            ([(5538.0, -9754.0), (5566.0, -9754.0)], -1, 2.0),
        ]:
            _safe_sidewalk(sc, bounds, pts, side=side, width=w)

    if key == "se_w":
        # Zebra across reservation approach junction
        _add_rm_crosswalk(sc, 5675.0, -9673.7, 24.7 - 90.0, length=13.0, width=3.0)
        _add_rm_arrow(sc, 5620.0, -9598.0, 47.0)

    # Hedges & trees on the works perimeter / residential fringe
    for pts, seed, mlen in [
        ([(5524.0, -9706.0), (5524.0, -9722.0)], 761, 12.0),
        ([(5560.0, -9710.0), (5576.0, -9710.0)], 763, 11.0),
        ([(5670.0, -9640.0), (5690.0, -9636.0)], 765, 12.0),
        ([(5700.0, -9700.0), (5718.0, -9696.0)], 767, 12.0),
        ([(5748.0, -9414.0), (5760.0, -9400.0)], 773, 12.0),
    ]:
        _safe_hedge(sc, pts, bounds, seed, polys=polys, height=1.05, max_len=mlen)

    for idx, (tx, tz, sp, scv) in enumerate([
        (5689.2, -9709.8, "linden", 1.00), (5731.2, -9679.8, "linden", 0.98),
        (5569.2, -9661.8, "oak", 1.02), (5521.2, -9721.8, "linden", 0.96),
        (5593.2, -9697.8, "linden", 0.98), (5623.2, -9643.8, "birch", 0.92),
        (5617.2, -9631.8, "linden", 0.96), (5587.2, -9709.8, "linden", 0.98),
        (5521.2, -9709.8, "birch", 0.92), (5569.2, -9649.8, "linden", 1.00),
        (5719.2, -9679.8, "oak", 1.02), (5509.2, -9721.8, "linden", 0.94),
        (5701.2, -9709.8, "linden", 0.96),
        # Cycle 2 additions
        (5681.5, -9695.0, "linden", 0.96), (5700.0, -9660.5, "oak", 1.00),
        (5740.0, -9625.0, "linden", 0.98), (5760.0, -9583.0, "birch", 0.92),
        (5770.0, -9530.0, "linden", 0.96), (5743.5, -9510.0, "linden", 0.98),
        (5764.5, -9545.0, "conifer", 0.95), (5770.0, -9500.0, "oak", 1.00),
        (5730.0, -9690.0, "linden", 0.96), (5545.0, -9665.0, "linden", 0.94),
        (5590.0, -9625.0, "birch", 0.92), (5750.0, -9560.0, "linden", 0.96),
        (5772.0, -9480.0, "linden", 0.95), (5756.0, -9460.0, "oak", 0.98),
        (5690.0, -9630.0, "linden", 0.96), (5650.0, -9620.0, "linden", 0.95),
        (5636.0, -9660.0, "conifer", 0.94), (5608.0, -9672.0, "linden", 0.95),
        (5580.0, -9740.0, "linden", 0.94), (5545.0, -9688.0, "linden", 0.95),
        (5768.0, -9602.0, "linden", 0.96), (5776.0, -9518.0, "birch", 0.92),
        # Cycle 4 additions for split SE blocks
        (5612.0, -9692.0, "linden", 0.96), (5615.0, -9665.0, "oak", 0.98),
        (5538.0, -9698.0, "linden", 0.95), (5576.0, -9674.0, "linden", 0.96),
        (5718.0, -9648.0, "birch", 0.92), (5756.0, -9664.0, "linden", 0.95),
        (5530.0, -9560.0, "linden", 0.96), (5518.0, -9640.0, "oak", 0.98),
        (5728.0, -9540.0, "linden", 0.95), (5758.0, -9576.0, "birch", 0.92),
        (5780.0, -9452.0, "linden", 0.96), (5744.0, -9440.0, "oak", 0.98),
        (5522.0, -9484.0, "linden", 0.95), (5684.0, -9482.0, "linden", 0.96),
    ]):
        _safe_tree(sc, tx, tz, bounds, placed_trees, polys=polys, species=sp, scale=scv,
                   yaw=(idx * 67.0 + 31.0) % 360.0)

    if key not in ("nw_w_s", "nw_e_n", "ne_n_w", "se_t", "se_w"):
        for cx, cz in [(5690.0, -9710.0), (5620.0, -9640.0), (5585.0, -9700.0),
                       (5745.0, -9600.0), (5760.0, -9550.0), (5610.0, -9615.0),
                       (5730.0, -9660.0), (5556.0, -9680.0)]:
            if _in_b(bounds, cx, cz, 2.0) and not sc.is_asphalt(cx, cz) and _dist_to_polys(cx, cz, polys) > 3.4:
                _add_lawn_patch(sc, cx, cz, half=2.3, mat="grass")

    # Street furniture along service frontage
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 5524.0, -9708.0, bounds, radius_check=1.15,
               polys=polys, yaw=0.0, with_shrub=True, seed=5524)
    _safe_prop(sc, furniture_de.add_german_park_bench, 5562.0, -9712.0, bounds, radius_check=1.5,
               polys=polys, yaw=8.0, length=1.8)
    _safe_prop(sc, furniture_de.add_glass_recycling_bank, 5590.0, -9642.0, bounds, radius_check=1.6,
               polys=polys, yaw=35.0)
    _safe_lamps(sc, [(5526.2, -9720.0), (5566.0, -9708.0), (5600.0, -9670.0),
                     (5640.0, -9600.0), (5710.0, -9650.0), (5575.0, -9716.0),
                     (5735.0, -9610.0), (5755.0, -9560.0), (5540.0, -9550.0), (5710.0, -9460.0)],
                bounds, polys=polys, spacing=30.0, height=8.0)
    if key == "se_t":
        # Cycle 6: 2 parked service vans on the tram corridor kerb (validated clear of tracks/platform/walks)
        _place_parked_cars(sc, bounds, polys, extra=[
            (5653.4, -9679.5, -24.7, "van", (228, 230, 232)),
            (5731.8, -9673.3, -12.9, "van", (30, 78, 132)),
        ], allow_nudge=False)
    else:
        _place_parked_cars(sc, bounds, polys)
    _place_block_street_life(sc, key, bounds, polys)
    _place_block_street_furniture(sc, key, bounds, polys)


def _slab_top_fn(x, z):
    """base_y_fn adapter for furniture placed on the raised tram platform slab."""
    s, _t = _plat_st(x, z)
    if not _point_in_poly(x, z, PLAT_POLY):
        return None
    return _plat_plane_y(x, z) + _plat_lift(s)


# ---------------------------------------------------------------------------
# Load & dedupe ground truth
# ---------------------------------------------------------------------------
def _bbox_of(poly):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    return min(xs), max(xs), min(zs), max(zs)


def _frac_inside(small, big, n=10):
    x0, x1, z0, z1 = _bbox_of(small)
    tot = cnt = 0
    for ix in range(n):
        for iz in range(n):
            px = x0 + (x1 - x0) * (ix + 0.5) / n
            pz = z0 + (z1 - z0) * (iz + 0.5) / n
            if _point_in_poly(px, pz, small):
                tot += 1
                if _point_in_poly(px, pz, big):
                    cnt += 1
    return cnt / max(1, tot)


def _merge_meta(dst, src):
    for k in ("name", "shop_name", "amenity", "historic", "religion", "levels"):
        if not dst.get(k) and src.get(k):
            dst[k] = src[k]
    if dst.get("building_type") in (None, "", "yes") and src.get("building_type"):
        dst["building_type"] = src["building_type"]
    for k in ("roof_shape", "roof_colour", "building_colour", "building_material"):
        if not dst.get(k) and src.get(k):
            dst[k] = src[k]


def _load_deduped_buildings(gt):
    raw = [dict(b) for b in gt["buildings"]]
    raw.sort(key=lambda b: -float(b.get("area_m2") or 0.0))
    out = []
    for b in raw:
        if float(b.get("area_m2") or 0.0) < 16.0:
            continue
        pb = _bbox_of(b["polygon_world"])
        ba = float(b.get("area_m2") or 0.0)
        drop = False
        for L in out:
            if ba > float(L.get("area_m2") or 0.0) * 0.99:
                continue
            lb = _bbox_of(L["polygon_world"])
            if min(pb[1], lb[1]) <= max(pb[0], lb[0]) or min(pb[3], lb[3]) <= max(pb[2], lb[2]):
                continue
            if _frac_inside(b["polygon_world"], L["polygon_world"]) >= 0.72:
                _merge_meta(L, b)
                drop = True
                break
        if not drop:
            out.append(b)
    out.sort(key=lambda b: -float(b.get("area_m2") or 0.0))
    return out


def _assign_block(b, blocks):
    cx, cz = float(b["cx"]), float(b["cz"])
    if cz < -9752.0:
        if cx < 5500.0:
            if cx < 5340.0:
                return "nw_w_s" if cz >= -9955.75 else "nw_w_n"
            return "nw_e_s" if cz >= -9924.75 else "nw_e_n"
        if cz < -9885.0:
            return "ne_s_w" if cx < 5555.25 else "ne_s_e"
        return "ne_n_w" if cx < 5670.25 else "ne_n_e"
    if cx < 5455.0:
        return "sw_w" if cx < 5320.25 else "sw_e"
    return "se_t" if cz < -9651.75 else "se_w"


# ---------------------------------------------------------------------------
# Main build & registration
# ---------------------------------------------------------------------------
def build_all() -> None:
    global TRAM_LINES, FSB_TRAM_TRACKS, EXTRA_WALK_LINES, PLACED_LAMPS, PLACED_CARS, PLACED_TRUCKS
    gt = kbk.load_sector_gt(SECTOR_ID)
    TILES[:] = list(gt["sector"]["tiles"])
    buildings = _load_deduped_buildings(gt)
    supersedes = list(gt["sector"].get("existing_landmark_ids") or [])
    EXTRA_WALK_LINES[:] = [[tuple(pt) for pt in d["pts"]] for d in _load_walk_spec().values()]
    PLACED_LAMPS[:] = []
    PLACED_CARS[:] = []
    PLACED_TRUCKS[:] = []
    # pre-seed curated PARKED_CARS globally so later blocks cannot double-park on top
    for _wx, _wz, _yaw, _st, _col in PARKED_CARS:
        PLACED_CARS.append((float(_wx), float(_wz)))

    FSB_TRAM_TRACKS = []
    for rr in (gt.get("fsb") or {}).get("tram_rails") or []:
        pts = rr.get("pts") or []
        if len(pts) >= 2:
            FSB_TRAM_TRACKS.append([(float(p[0]), float(p[2])) for p in pts])

    # Tram track polylines for obstacle checks (only 'tram' tracks in sector)
    TRAM_LINES = []
    for tw in (gt.get("osm") or {}).get("tramways") or []:
        if tw.get("railway") != "tram":
            continue
        pts = []
        for g in tw.get("geometry_world") or []:
            if isinstance(g, dict):
                x, z = g.get("wx", g.get("x")), g.get("wz", g.get("z"))
            elif isinstance(g, (list, tuple)) and len(g) >= 2:
                x, z = g[0], g[1]
            else:
                continue
            if x is not None and z is not None:
                pts.append((float(x), float(z)))
        if len(pts) >= 2:
            TRAM_LINES.append(pts)

    by_key = {b["key"]: [] for b in BLOCKS}
    for bld in buildings:
        by_key[_assign_block(bld, BLOCKS)].append(bld)
    print(f"[KS-077] deduped buildings={len(buildings)} by_block={ {k: len(v) for k, v in by_key.items()} }", flush=True)

    detail_fns = {
        "nw_w_s": _details_nw, "nw_w_n": _details_nw,
        "nw_e_s": _details_nw, "nw_e_n": _details_nw,
        "ne_s_w": _details_ne, "ne_s_e": _details_ne,
        "ne_n_w": _details_ne, "ne_n_e": _details_ne,
        "sw_w": _details_sw, "sw_e": _details_sw,
        "se_t": _details_se, "se_w": _details_se,
    }
    scene_specs = []
    placed_trees: list[tuple[float, float]] = []
    grid_max_pts = {"nw": 8, "ne": 8, "sw": 8, "se": 8}

    for cfg in BLOCKS:
        key = cfg["key"]
        if os.environ.get("KS077_ONLY") and key not in os.environ.get("KS077_ONLY").split(","):
            continue
        bounds = cfg["bounds"]
        fp_bounds = cfg.get("fp_bounds", bounds)
        pbr_dim = int(cfg.get("pbr_dim", 384))
        sc = MapScene(name=cfg["id"], tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"], cell_size=8.0)
        _register_custom_mats(sc, pbr_dim=pbr_dim)

        added = 0
        polys = []
        picked = by_key[key]
        for idx, bld in enumerate(picked):
            try:
                fps = _safe_footprints(sc, bld.get("polygon_world") or [], fp_bounds, min_area=13.0, pad=0.62)
                if not fps:
                    # try one more time with slightly smaller pad to rescue tight infill footprints
                    fps = _safe_footprints(sc, bld.get("polygon_world") or [], fp_bounds, min_area=13.0, pad=0.35)
                if not fps:
                    continue
                for w_i, fp in enumerate(fps[:1]):
                    bh = _build_one_wing(sc, bld, fp, idx * 2 + w_i, key, key, fp_bounds, polys=polys)
                    if bh is not None:
                        added += 1
                        polys.append(fp)
            except Exception as exc:
                print(f"[KS-077][warn] {cfg['id']} bld {idx} {bld.get('id')}: {exc}", flush=True)

        tris_b = sc.mesh.triangle_count()
        print(f"[KS-077] {cfg['id']} (pbr={pbr_dim}): buildings={added}/{len(picked)} tris_after_blds={tris_b}", flush=True)

        # Details (wrapped individually so one prop/hedge never aborts a block)
        try:
            if key in ("nw_w_s", "nw_w_n", "nw_e_s", "nw_e_n", "ne_s_w", "ne_s_e", "ne_n_w", "ne_n_e"):
                detail_fns[key](sc, key, bounds, polys, placed_trees)
            else:
                detail_fns[key](sc, key, bounds, polys, placed_trees)
        except Exception as exc:
            import traceback as _tb
            print(f"[KS-077][warn] details {cfg['id']}: {exc}", flush=True)
            _tb.print_exc()

        tris_all = sc.mesh.triangle_count()
        print(f"[KS-077] {cfg['id']}: tris_after_details={tris_all} trees={len(sc.tree_instances)}", flush=True)

        glb_path = os.path.join(LANDMARKS_DIR, f"{cfg['id']}.glb")
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
        print(
            f"[KS-077] {cfg['id']}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris')} "
            f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
            f"wheel_sink={rep.get('wheel_sink_m')} masks={len(rep.get('masks', []))} "
            f"trees={len(rep.get('tree_instances', []))}",
            flush=True,
        )
        if not ok:
            print(f"[KS-077][FAIL] {cfg['id']} errors: {rep.get('errors')}", flush=True)
            print(f"[KS-077][FAIL] {cfg['id']} road_hits_details: {rep.get('road_hit_details')}", flush=True)

        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "_ok": bool(ok),
        })

    failed = [s["id"] for s in scene_specs if not s.get("_ok")]
    if failed:
        print(f"[KS-077][FAIL] blocks failed verify: {failed} — skipping registration", flush=True)
        raise SystemExit(2)
    if os.environ.get("KS077_ONLY"):
        print("[KS-077] partial debug run complete (registration skipped)", flush=True)
        return

    for s in scene_specs:
        s.pop("_ok", None)
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    summary = {k: res.get(k) for k in ("ok", "n_entries", "n_trees", "n_masks", "overlaps", "total_masks", "registered", "superseded")
               if isinstance(res, dict) and k in res}
    print("[KS-077] Registered all 12 sub-block scenes:", summary, flush=True)
    # delete superseded Cycle 3 GLBs that are no longer part of the 12-block set
    keep_ids = {c["id"] for c in BLOCKS}
    superseded_glbs = ["ks077_ne_south_works.glb", "ks077_ne_north_houses.glb", "ks077_sw_works.glb", "ks077_se_alstom_tram.glb"]
    for fn in superseded_glbs:
        if fn.replace(".glb", "") in keep_ids:
            continue
        gp = os.path.join(LANDMARKS_DIR, fn)
        if os.path.exists(gp):
            try:
                os.remove(gp)
                print(f"[KS-077] removed superseded GLB {fn}", flush=True)
            except Exception as exc:
                print(f"[KS-077][warn] could not remove {fn}: {exc}", flush=True)


if __name__ == "__main__":
    build_all()
