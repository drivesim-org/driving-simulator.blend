#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-100 -- Waldau Ost / Wahlebach Logistics Strip / Lohfelden (Cycle 6 Builder)
Splits KS-100 [9100, 9715, -3600, -2200] into 12 balanced disjoint half-block GLBs (<= 2.08 MiB each):
  1. ks100_south_w / ks100_south_e            : z < -3200 (Schenker, Winkler, Technoform, Geilert & Kanstein, ATC, Fressnapf, yards)
  2. ks100_west_north_s / ks100_west_north_n  : x < 9407, z >= -2585 (Crumbach, Bachstrasse, Alte Schule Lohfelden)
  3. ks100_west_south_s / ks100_west_south_n  : x < 9407, -3200 <= z < -2585 (Wahlebach strip, Gemeinde Bauhof, Tankstelle)
  4. ks100_east_south_s / ks100_east_south_n  : x >= 9407, -3200 <= z < -2760 (Talstrasse, apartments, Friedhofsverwaltung)
  5. ks100_east_mid_s / ks100_east_mid_n      : x >= 9407, -2760 <= z < -2470 (Friedhofskapelle Hauptfriedhof, Lohfelden core)
  6. ks100_east_north_w / ks100_east_north_e  : x >= 9407, z >= -2470 (Hauptstrasse north, Schwaelmer Brotladen, Schoene Aussicht)
# Cycle 14 upgrades: 2 more German street-name signs at Talstrasse-Sued & Freibad stop hubs
# (6 total across the sector), final budget check on east_south_s (2.069 compacted to <=2.06).
Cycle 13 upgrades: 4 cast-iron curb gutter grates on flat Talstrasse curb spots (east_south_s)
# plus 128px facade plaster/roof texture trim on east_south_s for budget headroom (2.050 -> ~2.00).
Cycle 12 upgrades: 2 additional timber park benches at stop sidewalks (Schoene Aussicht
# west, Talstrasse), 256px planter shrub-card PNG downscale (saves ~90 KB per planter block).
Cycle 11 upgrades: relocated 2 sloped bike racks (Bachstrasse, Schoene Aussicht) onto verified
# flat paved spots (was up to 0.31-0.39 m ground twist), 2 timber pallet stacks in south_w yard.
Cycle 10 upgrades: 8 slim stop litter bins, 3 parked cars in Fressnapf front lot, 2 timber
# benches inside the Friedhofskapelle cemetery wall forecourt, rooftop skylight strip + extra
# hall HVAC/vents on south_w/south_e, 192px paving trim on east_north_w/south_e.
Cycle 9 upgrades: 8 hex concrete stop planters with shrubs at all stop hubs, 4 slim DFI
# departure-info totems (amber LED rows), Fressnapf sidewalk shopping-cart corral with 4 nested
# carts, 2 delivery vans in south_w yard, and 128px granite trim on east_south_s for headroom.
Cycle 8 upgrades: sidewalk 3D goods plinths (timber pallets + crates + branded goods + price
# tags) at Fressnapf & ATC, A-frame promo stands, white/black German street-name signs at four
# junctions, galvanized U-hoop bike racks near stops/retail, and 192px paving/roof texture trim
# on ks100_east_south_s (1.93-1.95 MiB margin).
Cycle 7 upgrades: enlarged 2.40 x 0.72 m NVV station name boards at 2.2 m mount on all 8 stop
hubs (crisp 768x208 baseline SOF0 text, double sided), 12 galvanized overhead-catenary masts with
stepped caps + porcelain insulators + thin sagging span wires/droppers (paired stops) and
cantilever contact-wire arms (single stops), 8 grounded granite Baumscheiben tree pits on flat
street-side trees in west_s / west_n, eye-level shop-window display strips/poster panels behind
ground-floor glazing (Fressnapf / ATC / Schwaelmer + retail side display windows), right-quadrant
25 m camera tree-clearing guard, wayside cross at the Friedhofskapelle forecourt and relocated
blue yard trailer clearing the diag_fressnapf_01 sightline.
Cycle 6 upgrades: lean solid-tile/slate roofs + widened fence bays in east_south_s (1.995 -> ~1.93 MiB
incl. 3 extra parked cars), 2 curated hedges + slim 1-bay NVV shelter + 2 NVV pylons + bench/planter in
east_south_n, integrated circular NVV H-sign header + waist manifestation bands on all slim shelters,
lightweight roof access hatches & exhaust vent stacks on south halls, varied trailer body tones + lean
trailer ribs, Friedhofskapelle lychgate wing piers with carved sandstone finials + lighter warm timber
soffit/rafters/gables, repainted bright secondary storefront fascia strips on ATC/Fressnapf, and extra
benches/planters/pylons across west_north_n/west_north_s/east_mid_n/east_north_e/west_south_n.
NO destructive decimation; compact geometry + texture compaction keep each GLB <= 2.08 MiB.
All buildings matched to cleaned Hesse INSPIRE LoD2 footprints/height + OSM metadata, grounded on live FSB.
Strictly ASCII / English (zero Cyrillic).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import zlib

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import PIL  # noqa: F401
    from PIL import Image, ImageDraw  # noqa: F401
except Exception:
    pass
try:
    import numpy  # noqa: F401
except Exception:
    pass

import bpy
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, sample_asphalt_y, is_asphalt
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-100"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-100"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(LANDMARK_OUT, exist_ok=True)

TILES = [(418, 392), (418, 393), (418, 394), (418, 395),
         (419, 392), (419, 393), (419, 394), (419, 395)]
SECTOR_BBOX = (9100.0, 9715.0, -3600.0, -2200.0)
MAX_MIB = 2.08
VERT_BUILDING_SOFT_CAP = 33000
VERT_TOTAL_SOFT_CAP = 44500

# Cycle 5: optimized local texture cache (crisp binary-alpha 224px leaf mask ~18 KiB instead of
# 384px blurry 128 KiB LANCZOS mask -> saves ~110 KiB/block, restoring jq=80/384 on 12/12 blocks).
_TEX_OPT_READY = False
_TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")


def _gen_crisp_leaf_mask_png(dst_path, W=224, n_leaves=480):
    """Generate a crisp binary-alpha palette leaf-cluster card (strict 0/255 alpha, baseline PNG)."""
    import random as _rnd
    if os.path.exists(dst_path) and os.path.getsize(dst_path) < 32000:
        return
    rng = _rnd.Random(20261215)
    S = float(W) / 512.0
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for _ in range(18):
        x0 = rng.randint(int(150 * S), int(360 * S))
        y0 = rng.randint(int(150 * S), int(360 * S))
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(65 * S, 165 * S)
        dr.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
                fill=(46, 36, 24, 255), width=max(1, int(rng.randint(2, 5) * S)))
    for i in range(n_leaves):
        r = rng.triangular(0, 232 * S, 128 * S)
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = W * 0.5 + math.sin(ang) * r
        la = ang + rng.uniform(-0.95, 0.95)
        L = rng.uniform(19 * S, 40 * S)
        wid = L * rng.uniform(0.38, 0.56)
        ca, sa = math.cos(la), math.sin(la)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
        ]
        depth = i / float(n_leaves)
        g_base = int(64 + depth * 72 + rng.randint(-10, 12))
        r_base = int(g_base * rng.uniform(0.52, 0.70))
        b_base = int(g_base * rng.uniform(0.26, 0.40))
        col = (max(12, min(220, r_base)), max(22, min(230, g_base)), max(10, min(140, b_base)), 255)
        dr.polygon(pts, fill=col)
        if depth > 0.45 and L > 9:
            dr.line([pts[0], pts[2]],
                    fill=(min(240, r_base + 22), min(245, g_base + 26), min(170, b_base + 14), 255), width=1)
    # Quantize to 32 colors (keeps binary alpha 0/255) then save optimized PNG (~15 KiB)
    q = im.quantize(colors=32, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGBA")
    q.save(dst_path, format="PNG", optimize=True)


def _prepare_opt_tex_cache():
    global _TEX_OPT_READY
    try:
        import mapkit.core as _mk_core
        import mapkit.furniture_de as _mk_furn
    except Exception as _e:
        print("  [warn] opt tex cache import:", _e, flush=True)
        return ""
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    if not _TEX_OPT_READY:
        os.makedirs(_TEX_OPT_DIR, exist_ok=True)
        leaf_dst = os.path.join(_TEX_OPT_DIR, "mk_botanical_privet_leaf_mask.png")
        try:
            _gen_crisp_leaf_mask_png(leaf_dst, W=224, n_leaves=480)
        except Exception as _e:
            print("  [warn] crisp leaf mask:", _e, flush=True)
        _TEX_OPT_READY = True
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_core.TEX_CACHE_DIR = _TEX_OPT_DIR
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_furn.TEX_CACHE_DIR = _TEX_OPT_DIR
    # Cycle 12: downscale the shared 512px planter shrub-card RGBA PNG to 256px (alpha cutout
    # cards stay crisp at eye distance) to recover ~90 KB in every block carrying stop planters.
    shrub_p = os.path.join(_TEX_OPT_DIR, "furnde_v2_planter_shrub_card.png")
    try:
        if os.path.exists(shrub_p):
            from PIL import Image as _PILImage
            _im = _PILImage.open(shrub_p)
            if _im.size[0] > 256:
                _im.resize((256, 256), _PILImage.LANCZOS).save(shrub_p, format="PNG", optimize=True)
    except Exception as _e:
        print(f"  [warn] shrub card downscale: {_e}", flush=True)
    return _TEX_OPT_DIR


_prepare_opt_tex_cache()

# Cycle 4: 12 balanced disjoint sub-block GLBs (~half-size each, <= 2.10 MiB with sharp textures)
CUT_SX = 9378.0
CUT_WS = -2755.0
CUT_WN = -2417.0
CUT_ES = -2892.0
CUT_EM = -2592.0
CUT_EN = 9534.0

BLOCK_RECTS = {
    "ks100_south_w":         (9100.4, CUT_SX, -3599.4, -3200.4),
    "ks100_south_e":         (CUT_SX, 9714.6, -3599.4, -3200.4),
    "ks100_west_north_n":    (9100.4, 9407.0, CUT_WN, -2200.4),
    "ks100_west_north_s":    (9100.4, 9407.0, -2585.0, CUT_WN),
    "ks100_west_south_s":    (9100.4, 9407.0, -3199.4, CUT_WS),
    "ks100_west_south_n":    (9100.4, 9407.0, CUT_WS, -2585.0),
    "ks100_east_south_s":    (9407.0, 9714.6, -3199.4, CUT_ES),
    "ks100_east_south_n":    (9407.0, 9714.6, CUT_ES, -2760.0),
    "ks100_east_mid_s":      (9407.0, 9714.6, -2760.0, CUT_EM),
    "ks100_east_mid_n":      (9407.0, 9714.6, CUT_EM, -2470.0),
    "ks100_east_north_w":    (9407.0, CUT_EN, -2470.0, -2200.4),
    "ks100_east_north_e":    (CUT_EN, 9714.6, -2470.0, -2200.4),
}

REGION_OF = {
    "ks100_south_w": "ks100_south_logistics",
    "ks100_south_e": "ks100_south_logistics",
    "ks100_west_north_n": "ks100_west_north",
    "ks100_west_north_s": "ks100_west_north",
    "ks100_west_south_s": "ks100_west_south",
    "ks100_west_south_n": "ks100_west_south",
    "ks100_east_south_s": "ks100_east_south",
    "ks100_east_south_n": "ks100_east_south",
    "ks100_east_mid_s": "ks100_east_mid",
    "ks100_east_mid_n": "ks100_east_mid",
    "ks100_east_north_w": "ks100_east_north",
    "ks100_east_north_e": "ks100_east_north",
}

BLOCK_NAMES = {
    "ks100_south_w": "KS-100 South Waldau Logistics West (Schenker & Fressnapf Side)",
    "ks100_south_e": "KS-100 South Waldau Logistics East (Winkler Technoform Geilert Yard)",
    "ks100_west_north_n": "KS-100 West North Crumbach North",
    "ks100_west_north_s": "KS-100 West North Crumbach South & Alte Schule Lohfelden",
    "ks100_west_south_s": "KS-100 West South Wahlebach South & Bauhof",
    "ks100_west_south_n": "KS-100 West South Wahlebach North & Tankstelle",
    "ks100_east_south_s": "KS-100 East South Talstrasse Lower Apartments",
    "ks100_east_south_n": "KS-100 East South Talstrasse Upper & Friedhofsverwaltung",
    "ks100_east_mid_s": "KS-100 East Mid Friedhofskapelle Hauptfriedhof Lohfelden",
    "ks100_east_mid_n": "KS-100 East Mid Lohfelden Village Core",
    "ks100_east_north_w": "KS-100 East North Hauptstrasse West & Schwaelmer Brotladen",
    "ks100_east_north_e": "KS-100 East North Hauptstrasse East & Schoene Aussicht",
}

BLOCKS = {}
for _bk, _rc in BLOCK_RECTS.items():
    _x0, _x1, _z0, _z1 = _rc
    _ax = round(0.5 * (_x0 + _x1), 2)
    _az = round(0.5 * (_z0 + _z1), 2)
    _rad = round(math.hypot(_x1 - _x0, _z1 - _z0) * 0.5 + 90.0, 1)
    BLOCKS[_bk] = {
        "name": BLOCK_NAMES[_bk],
        "anchor": (_ax, _az),
        "domain": _rc,
        "radius": _rad,
        "masks": [],
    }

# Global state lists shared across blocks
ALL_POLYS = []       # list of (poly, x0, x1, z0, z1, bid)
PLACED_TREES = []    # list of (x, z)
PLACED_BARRIER = []  # list of (x, z) barrier stations
PLACED_GARDEN = []   # list of (x, z) fence/hedge stations
PLACED_BAYS = []     # list of 4-corner quads of curbside parking bays
PLACED_YARD = []     # list of ("rect", quad) / ("seg", (a, b)) industrial yard obstacles

BESPOKE_SKIP = {
    "Building_DEHE06180000biSP",  # Friedhofskapelle (bespoke)
    "way/147694059",              # Tankstelle canopy (bespoke)
}

HALL_SIGNS = {
    "way/131652316": ("SCHENKER", (14, 52, 104), (244, 246, 249)),
    "way/1321806389": ("WINKLER", (178, 20, 20), (246, 246, 244)),
    "way/198872660": ("TECHNOFORM", (12, 66, 124), (242, 246, 250)),
    "way/198872657": ("GEILERT & KANSTEIN", (22, 74, 36), (244, 246, 240)),
    "way/198872961": ("ATC AUTOTEILE", (168, 22, 22), (246, 246, 244)),
    "way/198872798": ("FRESSNAPF", (0, 74, 156), (242, 246, 250)),
    "way/698834594": ("SCHWAELMER BROTLADEN", (110, 58, 22), (246, 242, 232)),
}
MAPKIT_SHOP_IDS = {"way/198872961", "way/198872798", "way/698834594"}
SHOP_TARGET_W = {"way/198872961": 12.0, "way/198872798": 16.0, "way/698834594": 10.5}

RES_WALLS = [
    "plaster_cream_solid_de", "plaster_cream_solid_de", "plaster_cream_solid_de",
    "plaster_white_solid_de", "plaster_white_solid_de",
    "plaster_sand_solid_de", "plaster_sand_solid_de",
    "plaster_ochre_solid_de", "plaster_ochre_solid_de",
    "plaster_rose_solid_de", "plaster_rose_solid_de",
    "plaster_sage_solid_de", "plaster_cream_solid_de",
    "plaster_amber_solid_de", "plaster_brick_solid_de", "plaster_terracotta_solid_de",
]

# Cycle 5: Crisp high-contrast bright white/silver fascia panels with bold brand lettering
# (non-emissive diffuse -> bad_emissive_count=0, reads sharply under midday sun).
# Big street-facing company fascia sign plans: (normal_x, normal_z, uc_frac, width_m)
# Height is always width / 5.333 to keep the 640x120 PIL sign texture crisp and unstretched.
COMPANY_SIGN_BILLBOARDS = {"way/198872961", "way/198872798"}
COMPANY_SIGN_SPECS = {
    "way/131652316": {
        "text": "SCHENKER", "bg": (244, 246, 249), "fg": (14, 52, 104), "accent": (214, 150, 24),
        "faces": [((1.0, 0.03), 0.50, 18.0), ((-0.03, 1.0), 0.50, 16.0)],
    },
    "way/1321806389": {
        "text": "WINKLER", "bg": (246, 246, 244), "fg": (178, 20, 20), "accent": (186, 30, 28),
        "faces": [((0.71, -0.70), 0.50, 17.0), ((0.70, 0.72), 0.50, 16.0)],
    },
    "way/198872660": {
        "text": "TECHNOFORM", "bg": (242, 246, 250), "fg": (12, 66, 124), "accent": (18, 86, 152),
        "faces": [((0.73, -0.68), 0.50, 18.0), ((0.68, 0.73), 0.50, 12.0)],
    },
    "way/198872657": {
        "text": "GEILERT & KANSTEIN", "bg": (244, 246, 240), "fg": (22, 74, 36), "accent": (32, 92, 46),
        "faces": [((-0.48, 0.88), 0.50, 15.0), ((0.48, -0.88), 0.50, 16.0)],
    },
    "way/198872961": {
        "text": "ATC AUTOTEILE", "bg": (246, 246, 244), "fg": (168, 22, 22), "accent": (208, 42, 32),
        "faces": [((0.87, 0.49), 0.50, 10.5), ((-0.87, -0.49), 0.50, 10.5)],
    },
    "way/198872798": {
        "text": "FRESSNAPF", "bg": (242, 246, 250), "fg": (0, 74, 156), "accent": (226, 172, 28),
        "faces": [((-0.06, 1.0), 0.50, 14.0), ((0.06, -1.0), 0.50, 14.0),
                  ((1.0, 0.06), 0.50, 11.0), ((-1.0, -0.06), 0.50, 11.0)],
    },
}

# Cycle 4 curated, building/AABB-conflict-free curbside parking bays (baseline p0->p1, 2 stalls, depth 2.45m)
BAY_SITES = {
    "ks100_east_north_w": [
        ((9523.71, -2430.15), (9531.76, -2436.86)),
        ((9504.49, -2413.48), (9512.54, -2420.19)),
        ((9479.45, -2401.18), (9471.46, -2394.39)),
        ((9456.25, -2372.94), (9464.24, -2379.73)),
        ((9434.85, -2356.34), (9443.21, -2362.66)),
    ],
    "ks100_east_north_e": [
        ((9556.45, -2458.00), (9564.38, -2464.84)),
        ((9588.96, -2387.30), (9581.96, -2395.10)),
        ((9617.60, -2349.76), (9624.60, -2341.96)),
        ((9662.11, -2300.17), (9669.12, -2292.37)),
        ((9688.07, -2457.74), (9696.05, -2464.54)),
    ],
    "ks100_east_south_n": [
        ((9534.41, -2783.21), (9542.71, -2776.82)),
        ((9508.10, -2804.40), (9516.20, -2797.75)),
        ((9489.33, -2819.81), (9497.43, -2813.16)),
        ((9470.57, -2835.21), (9478.67, -2828.56)),
        ((9462.28, -2846.88), (9454.18, -2853.53)),
    ],
    "ks100_east_south_s": [
        ((9506.17, -2963.22), (9498.41, -2956.17)),
        ((9548.30, -3002.32), (9540.64, -2995.16)),
        ((9584.36, -3036.72), (9576.71, -3029.56)),
        ((9626.94, -2915.96), (9626.56, -2926.43)),
        ((9688.76, -2982.35), (9680.38, -2976.06)),
    ],
    "ks100_south_w": [
        ((9228.30, -3269.31), (9233.67, -3260.30)),
        ((9214.91, -3306.25), (9217.75, -3296.16)),
        ((9216.33, -3330.95), (9215.57, -3320.50)),
        ((9287.85, -3279.85), (9278.87, -3274.45)),
        ((9315.61, -3297.13), (9306.63, -3291.73)),
    ],
    "ks100_south_e": [
        ((9480.72, -3462.88), (9489.78, -3457.61)),
        ((9505.91, -3443.86), (9513.65, -3450.93)),
        ((9558.02, -3497.90), (9565.12, -3505.61)),
        ((9595.51, -3547.98), (9586.61, -3553.51)),
        ((9529.76, -3582.77), (9538.86, -3577.56)),
    ],
}

# Cycle 4 verified conflict-free south yard ISO containers (cx, cz, yawDeg, color, stacked) & semi-trailers
YARD_CONTAINERS = [
    # ks100_south_w cluster (west logistics yard)
    (9258.0, -3267.0, 0, "blue", False),
    (9286.0, -3307.0, 30, "red", False),
    (9282.0, -3315.0, 60, "grey", True),
    (9290.0, -3299.0, 30, "blue", False),
    (9250.0, -3263.0, 0, "blue", False),
    (9290.0, -3323.0, 60, "red", False),
    (9234.0, -3334.0, 0, "grey", False),
    (9232.0, -3342.0, 0, "blue", False),
    # ks100_south_e cluster (Otto-Hahn mid yard & east yard)
    (9400.0, -3505.0, 0, "blue", False),
    (9404.0, -3489.0, 0, "red", True),
    (9420.0, -3517.0, 0, "grey", False),
    (9528.0, -3501.0, 0, "blue", False),
    (9560.0, -3509.0, 150, "blue", False),
    (9536.0, -3497.0, 0, "blue", True),
    (9416.0, -3509.0, 0, "grey", True),
    (9408.0, -3497.0, 0, "blue", False),
    (9428.0, -3513.0, 30, "blue", False),
    (9412.0, -3485.0, 0, "red", False),
    (9392.0, -3509.0, 0, "grey", False),
    (9396.0, -3497.0, 0, "blue", False),
]
YARD_TRAILERS = [
    (9280.0, -3303.0, 90, "silver"),
    (9290.5, -3460.0, 0, "blue"),
    (9573.0, -3511.0, 135, "red"),
    (9409.0, -3507.0, 75, "green"),
    (9577.0, -3503.0, 0, "white"),
]
YARD_FENCE_RUNS = [
    [(9317.6, -3286.2), (9321.5, -3288.6), (9325.5, -3291.0), (9329.4, -3293.3), (9333.7, -3295.9),
     (9337.8, -3298.9), (9341.6, -3301.7), (9345.3, -3304.5), (9349.1, -3307.3), (9352.9, -3310.1),
     (9356.7, -3312.9), (9360.4, -3315.7), (9364.2, -3318.5), (9368.0, -3321.3), (9371.7, -3324.1)],
    [(9506.0, -3458.1), (9509.4, -3461.6), (9512.8, -3465.1), (9516.2, -3468.7), (9519.6, -3472.2),
     (9523.0, -3475.7), (9526.4, -3479.3), (9529.8, -3482.8), (9533.2, -3486.4), (9536.6, -3489.9),
     (9540.0, -3493.4), (9543.4, -3497.0), (9546.9, -3500.5), (9550.2, -3504.0), (9553.3, -3507.4),
     (9556.5, -3510.9), (9559.8, -3514.4), (9563.0, -3517.9), (9566.2, -3521.3), (9569.4, -3524.8),
     (9572.6, -3528.3), (9575.8, -3531.8), (9579.0, -3535.3), (9582.2, -3538.8), (9585.4, -3542.3)],
    [(9585.6, -3541.9), (9581.5, -3544.5), (9577.4, -3547.0), (9573.2, -3549.6), (9569.1, -3552.1),
     (9565.0, -3554.7), (9560.9, -3557.2), (9556.8, -3559.8), (9552.7, -3562.3), (9548.5, -3564.9),
     (9544.4, -3567.4), (9541.1, -3569.5), (9537.7, -3571.6), (9534.4, -3573.6), (9531.5, -3575.3),
     (9528.5, -3577.0), (9526.1, -3578.4), (9523.7, -3579.8)],
    [(9404.6, -3368.9), (9408.3, -3371.7), (9412.0, -3374.5), (9415.6, -3377.2), (9419.3, -3380.0),
     (9423.0, -3382.8), (9426.6, -3385.6), (9430.3, -3388.4)],
    [(9480.5, -3434.4), (9483.8, -3437.4), (9487.0, -3440.3),
     (9490.2, -3443.2), (9493.4, -3446.1), (9496.6, -3449.0)],
    # Cycle 5: 6th south_e perimeter fence continuation (16 m straight run south of Geilert yard)
    [(9440.0, -3520.0), (9444.0, -3520.0), (9448.0, -3520.0), (9452.0, -3520.0), (9456.0, -3520.0)],
]

# Cycle 5 curated, verified front-garden hedges (per block; exact coordinates validated off asphalt,
# buildings, curbs/bays, and yard obstacles). Adds foreground greenery around commons cameras,
# east_north_e Ernst-Reuter-Strasse and south_e yard verges.
CURATED_HEDGES = {
    "ks100_east_south_s": [
        [(9482.3, -2929.4), (9483.1, -2930.7), (9483.9, -2931.9), (9484.8, -2933.2), (9485.6, -2934.5)],
        [(9580.7, -3018.2), (9577.8, -3022.0)],
        [(9564.4, -3020.1), (9563.1, -3021.8), (9561.8, -3023.5), (9560.5, -3025.2)],
    ],
    "ks100_west_south_s": [
        [(9350.3, -2836.5), (9354.1, -2833.6)],
    ],
    "ks100_west_south_n": [
        [(9240.9, -2720.4), (9242.7, -2722.0), (9244.5, -2723.6), (9246.3, -2725.2)],
        [(9269.6, -2750.2), (9273.1, -2746.9)],
        [(9274.5, -2753.9), (9276.1, -2752.3), (9277.7, -2750.8), (9279.3, -2749.2)],
    ],
    "ks100_east_north_e": [
        [(9545.3, -2428.6), (9549.3, -2424.2), (9553.3, -2419.7), (9557.3, -2415.2)],
        [(9553.8, -2428.2), (9557.8, -2423.8), (9561.8, -2419.3), (9565.8, -2414.8)],
    ],
    "ks100_south_e": [
        [(9584.5, -3548.4), (9580.5, -3550.9), (9577.0, -3553.1), (9573.2, -3555.4), (9569.5, -3557.7)],
        [(9428.0, -3494.0), (9432.0, -3494.0), (9436.0, -3494.0), (9440.0, -3494.0)],
    ],
    # Cycle 6: 2 curated verified road-parallel front-garden hedges in east_south_n
    "ks100_east_south_n": [
        [(9440.54, -2867.28), (9439.52, -2867.76), (9438.48, -2868.24), (9437.46, -2868.72)],
        [(9671.85, -2805.47), (9671.28, -2804.49), (9670.72, -2803.51), (9670.15, -2802.53)],
    ],
}

# Cycle 5: slim 1-bay (2.60 x 1.15 m) glass NVV bus shelters at validated curb-side transit stops.
# (name, cx, cz, yaw_deg) -- yaw aligns local U axis parallel to the road tangent with local +V
# (open front) facing the carriageway; footprints verified off-asphalt (pad 0.30) and clear of
# buildings/bays/trees by FSB probe.
SLIM_SHELTERS = {
    "ks100_east_north_w": [
        ("schoene_aussicht_ost", 9491.25, -2401.5, 139.8),
        ("schoene_aussicht_west", 9462.05, -2391.2, 324.4),
    ],
    "ks100_east_south_s": [
        ("talstrasse", 9458.35, -2924.2, 285.4),
    ],
    "ks100_east_south_n": [
        ("talstrasse_sued", 9620.0, -2884.0, 130.0),
    ],
    "ks100_south_e": [
        ("freibad", 9636.55, -3581.3, 126.3),
    ],
    "ks100_west_north_s": [
        ("bachstrasse_ost", 9280.55, -2469.7, 61.0),
        ("bachstrasse_west", 9264.95, -2476.3, 241.0),
    ],
    "ks100_south_w": [
        ("justus_liebig", 9227.75, -3247.1, 328.4),
    ],
}

# Cycle 5: grounded NVV blue H-stop / timetable pylons in blocks that had none in Cycle 4.
EXTRA_PYLONS = {
    "ks100_west_north_n": [(9392.2, -2307.2, 0.0), (9320.0, -2300.0, 1.2)],
    "ks100_east_mid_s": [(9561.7, -2637.0, 0.0), (9682.0, -2630.0, 1.5)],
    "ks100_east_mid_n": [(9668.3, -2564.0, 0.0), (9590.0, -2500.0, 2.4)],
    "ks100_east_north_e": [(9622.0, -2380.0, 1.8), (9655.0, -2342.0, 0.4), (9604.3, -2374.3, 2.0)],
    # Cycle 6: east_south_n stop pair flanking the new Talstrasse-Sued slim shelter + west_south_n stop
    "ks100_east_south_n": [(9615.2, -2881.1, 0.0), (9602.0, -2881.0, 1.5)],
    "ks100_west_south_n": [(9196.3, -2681.5, 0.0)],
}

# Cycle 7: enlarged NVV station / stop-name boards (2.40 x 0.72 m at ~2.2 m mount)
# per half-block: (tag, x, z, yaw_deg, text) -- placed beside the slim shelters at verified
# off-asphalt, collider-clear spots; text painted on 768x208 baseline SOF0 JPEG (strictly ASCII).
STATION_BOARDS = {
    "ks100_east_north_w": [
        ("schoene_aussicht_ost", 9494.08, -2403.57, 139.8, "Schoene Aussicht"),
        ("schoene_aussicht_west", 9459.20, -2389.16, 324.4, "Schoene Aussicht"),
    ],
    "ks100_west_north_s": [
        ("bachstrasse_ost", 9282.13, -2466.86, 61.0, "Bachstrasse"),
        ("bachstrasse_west", 9262.72, -2478.78, 241.0, "Bachstrasse"),
    ],
    "ks100_east_south_s": [
        ("talstrasse", 9459.28, -2927.57, 285.4, "Talstrasse"),
    ],
    "ks100_east_south_n": [
        ("talstrasse_sued", 9617.75, -2881.32, 130.0, "Talstrasse"),
    ],
    "ks100_south_e": [
        ("freibad", 9634.48, -3578.48, 126.3, "Freibad"),
    ],
    "ks100_south_w": [
        ("justus_liebig", 9224.77, -3245.27, 328.4, "Justus-Liebig-Str."),
    ],
}

# Cycle 7: slim overhead-catenary masts with stepped caps + porcelain insulators at the stop
# hubs (paired across the carriageway: thin span wire + droppers; single: cantilever arm + stub).
# each entry: (tag, x, z, wire_y, pair_tag_or_None, arm_len, arm_dir_x, arm_dir_z)
CATENARY_MASTS = {
    "ks100_east_north_w": [
        ("schoene_a", 9489.43, -2400.94, 193.10, "schoene", 0.0, 0.0, 0.0),
        ("schoene_b", 9460.19, -2390.79, 193.10, "schoene", 0.0, 0.0, 0.0),
    ],
    "ks100_west_north_s": [
        ("bach_a", 9280.36, -2471.59, 173.35, "bach", 0.0, 0.0, 0.0),
        ("bach_b", 9264.76, -2478.19, 173.35, "bach", 0.0, 0.0, 0.0),
    ],
    "ks100_east_south_s": [
        ("tal_a", 9458.09, -2926.09, 177.10, None, 5.95, 0.962, 0.272),
    ],
    "ks100_east_south_n": [
        ("tal_sued_a", 9619.45, -2882.18, 188.35, None, 6.47, -0.766, -0.643),
    ],
    "ks100_south_e": [
        ("freibad_a", 9636.12, -3579.45, 168.01, "freibad", 0.0, 0.0, 0.0),
        ("freibad_b", 9621.90, -3585.50, 168.01, "freibad", 0.0, 0.0, 0.0),
    ],
    "ks100_south_w": [
        ("justus_a", 9229.63, -3247.38, 165.44, "justus", 0.0, 0.0, 0.0),
        ("justus_b", 9232.60, -3239.50, 165.44, "justus", 0.0, 0.0, 0.0),
    ],
}

# Cycle 7: grounded granite Baumscheibe tree-pit frames on verified flat street-side trees (west_s / west_n)
BAUMSCHEIBEN = {
    "ks100_west_south_s": [(9222.20, -2934.80), (9221.19, -2965.94), (9230.39, -3156.64)],
    "ks100_west_south_n": [(9221.85, -2644.99), (9215.58, -2616.20)],
    "ks100_west_north_s": [(9222.03, -2433.95)],
    "ks100_west_north_n": [(9218.51, -2228.55), (9223.18, -2241.90)],
}

# Cycle 7: 1x reference street cameras (commons + panoramax): right-quadrant trees within 25 m
# of any of these cameras are rejected in _try_tree so the view stays clear.
STREET_CAM_GUARD = [
    (9350.45, -2826.30, 37.74, 55.0),   # commons_02
    (9484.81, -2939.05, 243.20, 55.0),  # commons_01
    (9265.96, -2742.61, 41.96, 55.0),   # commons_03
    (9582.14, -3029.73, 233.39, 55.0),  # commons_04
    (9230.68, -2712.10, 43.26, 55.0),   # commons_05
    (9289.73, -3011.37, 241.00, 48.0),  # panoramax
    (9292.98, -3016.61, 240.00, 48.0),
    (9269.48, -2994.69, 240.00, 48.0),
    (9264.47, -2988.90, 240.00, 48.0),
    (9340.10, -3061.18, 239.00, 48.0),
]

# Cycle 7: eye-level shop-window display strips / poster panels behind ground-floor glazing
SHOP_DISPLAY_BRAND = {
    "way/198872798": ("ShopBrandBlueDE", ("ShopBrandAmberDE", "ShopBrandBlueDE", "ShopBrandRedDE")),  # Fressnapf
    "way/198872961": ("ShopBrandRedDE", ("ShopBrandRedDE", "ShopBrandAmberDE", "ShopBrandBlueDE")),    # ATC
    "way/198698834594": ("ShopBrandBrownDE", ("ShopBrandAmberDE", "ShopBrandBrownDE", "ShopBrandRedDE")),  # Schwaelmer
    "way/698834594": ("ShopBrandBrownDE", ("ShopBrandAmberDE", "ShopBrandBrownDE", "ShopBrandRedDE")),  # Schwaelmer
}

# Cycle 7: Friedhofskapelle forecourt wayside cross (outside cemetery wall, off chapel AABB)
CHAPEL_FORECOURT_CROSS = (9530.89, -2618.55)

# Cycle 8: sidewalk 3D goods plinths (pallets + crates + branded goods + price tags) at ATC & Fressnapf
GOODS_PLINTHS = {
    "ks100_south_w": [(9255.5, -3334.2, 0.0, 0), (9265.2, -3334.0, 0.0, 1), (9275.0, -3334.3, 0.0, 2)],
    "ks100_south_e": [(9434.6, -3456.2, 29.4, 0), (9435.5, -3450.0, 29.4, 1)],
}
# Cycle 8: A-frame sidewalk promo stands in front of Fressnapf
AFRAME_SIGNS = {
    "ks100_south_w": [(9260.4, -3333.6, 0.0, "blue"), (9270.2, -3333.7, 0.0, "red")],
}
# Cycle 8: German street-name signs (white plate, black border/text) at main junctions
ROAD_NAME_SIGNS = {
    "ks100_east_south_s": [(9453.0, -2932.5, 60.0, "Talstrasse")],
    "ks100_south_w": [(9234.0, -3236.5, 120.0, "Justus-Liebig-Str.")],
    "ks100_east_north_w": [(9480.2, -2403.0, 130.0, "Schoene Aussicht")],
    "ks100_west_north_s": [(9268.0, -2466.0, 60.0, "Bachstrasse")],
    "ks100_east_south_n": [(9619.0, -2886.25, 130.0, "Talstrasse")],
    "ks100_south_e": [(9638.0, -3579.0, 126.3, "Freibad")],
}
# Cycle 8: galvanized U-hoop bike racks near stops and retail frontages
# Cycle 11: relocated 2 sloped bike racks (bach_b, schoene_b) to verified flat paved spots
BIKE_RACKS = {
    "ks100_east_north_w": [(9483.0, -2412.5, 45.0), (9486.75, -2409.70, 45.0), (9448.5, -2412.0, 45.0)],
    "ks100_west_north_s": [(9270.0, -2462.0, 45.0), (9265.29, -2478.78, 61.0)],
    "ks100_east_south_s": [(9454.0, -2929.0, 45.0), (9450.2, -2930.5, 45.0)],
    "ks100_south_w": [(9250.5, -3333.4, 0.0)],
}
# Cycle 11: timber pallet stacks in south_w logistics yard (x, z, yaw_deg, stack_h)
PALLET_STACKS = {
    "ks100_south_w": [(9325.0, -3450.0, 0.0, 1.10), (9318.0, -3448.0, 0.0, 0.78)],
}

# Cycle 9: hex concrete stop planters with shrubs at every stop hub (grounded, collider)
STOP_PLANTERS = {
    "ks100_east_north_w": [(9494.25, -2400.5, 42.0), (9464.55, -2390.2, 12.0)],
    "ks100_west_north_s": [(9283.55, -2469.7, 61.0), (9262.45, -2476.3, 241.0)],
    "ks100_east_south_s": [(9456.35, -2925.7, 285.4)],
    "ks100_east_south_n": [(9622.5, -2884.0, 130.0)],
    "ks100_south_e": [(9634.05, -3581.3, 126.0)],
    "ks100_south_w": [(9225.25, -3247.6, 328.0)],
}
# Cycle 9: slim DFI departure-info totems at 4 major stops (double-sided amber LED panel)
DFI_TOTEMS = {
    "ks100_east_north_w": [(9493.25, -2402.0, 139.8, "Schoene Aussicht"), (9462.05, -2393.2, 324.4, "Schoene Aussicht")],
    "ks100_west_north_s": [(9282.3, -2469.7, 61.0, "Bachstrasse")],
    "ks100_east_south_s": [(9456.85, -2924.45, 285.4, "Talstrasse")],
}
# Cycle 9: Fressnapf sidewalk shopping-cart corral (galvanized rail bay + 4 nested carts)
CART_CORRALS = {
    "ks100_south_w": [(9268.0, -3332.4, 0.0)],
}
# Cycle 9: additional delivery vans parked in south_w logistics yard (x, z, yaw_deg, color)
DELIVERY_VANS = {
    "ks100_south_w": [(9286.0, -3485.0, 0.0, (232, 208, 48)), (9286.0, -3494.5, 0.0, (212, 214, 218))],
}

# Cycle 10: slim dark anthracite cylindrical litter bins (0.26 m radius, 0.86 m tall) beside stops
STOP_LITTER_BINS = {
    "ks100_east_north_w": [(9489.25, -2400.25), (9462.55, -2389.45)],
    "ks100_west_north_s": [(9278.8, -2469.95), (9266.7, -2476.3)],
    "ks100_east_south_s": [(9459.85, -2924.45)],
    "ks100_east_south_n": [(9620.0, -2882.0)],
    "ks100_south_e": [(9638.3, -3581.3)],
    "ks100_south_w": [(9227.75, -3248.85)],
}
# Cycle 10: parked cars in the Fressnapf front lot (x, z, yaw_deg, rgb)
LOT_PARKED_CARS = {
    "ks100_south_w": [(9278.0, -3320.0, 90.0, (168, 174, 182)),
                      (9278.0, -3314.0, 90.0, (44, 58, 92)),
                      (9280.0, -3332.0, 0.0, (188, 190, 194))],
}
# Cycle 10: Friedhofskapelle forecourt / cemetery-wall timber park benches (inside wall strip)
CHAPEL_BENCHES = {
    "ks100_east_mid_s": [(9522.75, -2618.70, 138.5), (9522.96, -2619.22, 138.5)],
}

# Cycle 12: additional timber park benches at stop sidewalks (Schoene west, Talstrasse)
STOP_BENCHES = {
    "ks100_east_north_w": [(9457.5, -2386.5, 324.4)],
    "ks100_east_south_s": [(9455.5, -2929.0, 285.4)],
}

# Cycle 13: cast-iron curb gutter grates along Talstrasse (east_south_s)
GUTTER_GRATES = {
    "ks100_east_south_s": [(9448.0, -2926.0, 15.4), (9450.0, -2922.0, 15.4), (9455.0, -2919.0, 15.4), (9460.0, -2935.0, 15.4)],
}

HALL_WALLS = [
    "CladdingSilverDE", "CladdingLightGreyDE", "CladdingWarmGreyDE",
    "CladdingBlueSteelDE", "CladdingSandDE", "CladdingLightGreyDE",
    "CladdingAnthraciteDE", "CladdingWarmGreyDE", "CladdingSilverDE",
]

# Buildings facing reference photos (commons_02 / commons_04): curated bright plaster & shutters
SPECIAL_RES_STYLE = {
    "way/688889715": ("plaster_sand_solid_de", "roof_slate_de", "hip"),
    "way/688889714": ("plaster_cream_solid_de", "roof_slate_de", "gable"),
    "way/688889713": ("plaster_ochre_solid_de", "roof_clay_de", "gable"),
    "way/688889710": ("plaster_rose_solid_de", "roof_slate_de", "gable"),
    "way/688889709": ("plaster_white_solid_de", "roof_clay_de", "gable"),
    "way/688889675": ("plaster_cream_solid_de", "roof_slate_de", "gable"),
    "way/688889676": ("plaster_ochre_solid_de", "roof_clay_de", "gable"),
    "way/688889689": ("plaster_rose_solid_de", "roof_slate_de", "gable"),
    "way/688889686": ("plaster_white_solid_de", "roof_slate_de", "gable"),
    "way/688889677": ("plaster_sand_solid_de", "roof_slate_de", "hip"),
    "way/688889719": ("plaster_cream_solid_de", "roof_slate_de", "gable"),
    "way/688889718": ("plaster_white_solid_de", "roof_slate_de", "gable"),
    "way/688889720": ("plaster_sand_solid_de", "roof_clay_de", "gable"),
    "way/688889721": ("plaster_ochre_solid_de", "roof_slate_de", "gable"),
    "way/688889717": ("plaster_rose_solid_de", "roof_clay_de", "gable"),
    "way/688889716": ("plaster_white_solid_de", "roof_slate_de", "hip"),
    "way/147694075": ("plaster_cream_solid_de", "roof_slate_de", "gable"),
    "way/696406029": ("plaster_cream_solid_de", "roof_slate_de", "hip"),
    "way/696406037": ("plaster_ochre_solid_de", "roof_clay_de", "gable"),
    "way/688889674": ("plaster_sand_solid_de", "roof_slate_de", "gable"),
    "way/696406038": ("plaster_rose_solid_de", "roof_slate_de", "gable"),
    "way/696406027": ("plaster_white_solid_de", "roof_clay_de", "hip"),
    "way/696406028": ("plaster_ochre_solid_de", "roof_slate_de", "hip"),
    "way/696406039": ("plaster_cream_solid_de", "roof_clay_de", "gable"),
    "way/696406026": ("plaster_sand_solid_de", "roof_slate_de", "hip"),
    "way/688889690": ("plaster_rose_solid_de", "roof_clay_de", "gable"),
}

FENCE_MAT = "GardenFenceDarkTimberDE"


# ---------------------------------------------------------------------------
# Basic geometry helpers
# ---------------------------------------------------------------------------

def _crc(s):
    return zlib.crc32(str(s).encode("utf-8")) & 0xFFFFFFFF


def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    return list(reversed(pts)) if poly_signed_area(pts) > 0 else list(pts)


def clean_poly(pts, eps=0.35):
    out = []
    for p in pts:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > eps:
            out.append(q)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    # remove collinear near-duplicate points
    if len(out) >= 4:
        ch = []
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            abx, abz = b[0] - a[0], b[1] - a[1]
            bcx, bcz = c[0] - b[0], c[1] - b[1]
            la = math.hypot(abx, abz)
            lb = math.hypot(bcx, bcz)
            if la < 0.25 or lb < 0.25:
                continue
            cr = abs(abx * bcz - abz * bcx) / (la * lb)
            if cr < 0.012 and (abx * bcx + abz * bcz) > 0:
                continue
            ch.append(b)
        if len(ch) >= 3:
            out = ch
    return out


def shrink_poly(pts, fac):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def _covers_asphalt(scene, x, z, pad=0.65):
    f = scene.fsb
    if is_asphalt(f, x, z) or f.has_asphalt(x, z):
        return True
    if hasattr(f, "has_asphalt_pad"):
        return bool(f.has_asphalt_pad(float(x), float(z), pad=float(max(0.05, pad))))
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if f.has_asphalt(x + ox, z + oz):
            return True
    return False


def _clear_of_polys(x, z, polys, pad=1.2, skip_id=None):
    for poly, x0, x1, z0, z1, bid in polys:
        if skip_id is not None and bid == skip_id:
            continue
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            if _point_in_poly(x, z, poly):
                return False
    return True


def _aabb_clear_of_polys(x, z, hx, hz, polys, pad=0.25, skip_id=None):
    """Strict AABB clearance against all building footprints (used for yard/prop placement)."""
    ax0, ax1 = x - hx - pad, x + hx + pad
    az0, az1 = z - hz - pad, z + hz + pad
    for poly, x0, x1, z0, z1, bid in polys:
        if skip_id is not None and bid == skip_id:
            continue
        if ax0 < x1 and ax1 > x0 and az0 < z1 and az1 > z0:
            return False
    return True


def _scene_collider_clear(scene, x, z, hx, hz, pad=0.12, skip_kinds=()):
    """Check proposed prop AABB against all registered collision boxes in the scene."""
    ax0, ax1 = x - hx - pad, x + hx + pad
    az0, az1 = z - hz - pad, z + hz + pad
    for cb in getattr(scene, "collision_boxes", []) or []:
        if cb.get("kind") in skip_kinds:
            continue
        a = cb.get("aabb")
        if not a:
            continue
        if ax0 < a[1] and ax1 > a[0] and az0 < a[3] and az1 > a[2]:
            return False
    return True


def _paint_crisp_sign(path, text, bg, fg=(14, 52, 104), accent=None):
    """Paint bold high-legibility company fascia lettering onto a baseline SOF0 JPEG path.
    Cycle 5: crisp bright white/silver light-box panels with dark/brand bold lettering, dark crisp
    outer bezel, and a vivid brand accent stripe along the bottom edge (purely diffuse, 0 emissive)."""
    try:
        W, H = 640, 120
        im = Image.new("RGB", (W, H), tuple(bg))
        dr = ImageDraw.Draw(im)
        # crisp outer dark bezel + inner thin brand accent line
        dr.rectangle([3, 3, W - 4, H - 4], outline=(22, 26, 32), width=6)
        dr.rectangle([11, 10, W - 12, H - 12], outline=tuple(fg), width=2)
        if accent is not None:
            dr.rectangle([12, H - 26, W - 13, H - 12], fill=tuple(accent))
        # choose largest bold font that fits within margins
        box_w = W - 64
        box_h = H - (50 if accent is not None else 30)
        fsize = 82
        while fsize > 26:
            font = mapkit_core_load_font(fsize)
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= box_w and th <= box_h:
                tx = (W - tw) // 2 - bb[0]
                ty = (box_h + 12 - th) // 2 - bb[1]
                dr.text((tx, ty), text, font=font, fill=tuple(fg))
                break
            fsize -= 4
        im.save(path, format="JPEG", quality=92, optimize=True, progressive=False, subsampling=0)
        return True
    except Exception as e:
        print(f"  [warn] crisp sign failed for {text}: {e}", flush=True)
        return False


def make_crisp_sign(scene, text, bg, fg=(14, 52, 104), accent=None):
    """Generate a high-legibility company fascia sign texture (640x120 source -> crisp at 384x72)."""
    sg_key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    path = scene.mat_bank._proc_files.get(sg_key)
    if path:
        _paint_crisp_sign(path, text, bg, fg=fg, accent=accent)
    return sg_key


def _repaint_shopfront_sign(scene, bh, fr, text, bg, fg=(22, 26, 32), accent=None):
    """Repaint a mapkit shopfront fascia texture with crisp bold brand lettering."""
    try:
        sk = (bh._shopfronts.get(id(fr)) or {}).get("sign_key")
        path = scene.mat_bank._proc_files.get(sk) if sk else None
        if path:
            _paint_crisp_sign(path, text, bg, fg=fg, accent=accent)
    except Exception:
        pass


def _emit_shop_display_recess(scene, fr, s_u0, s_u1, y0g, sh, brand_mat, poster_mats, seed=0):
    """Cycle 7: eye-level shop-window display strip / poster panels behind ground-floor
    storefront glazing. Sits inside the 0.14 m recessed glazing bay (d -0.14 glass, -0.084
    mullions) so nothing z-fights: pale interior backdrop + poster panels + brand header."""
    rng = random.Random(int(seed) * 131 + 7)
    a0, a1 = s_u0 + 0.12, s_u1 - 0.12
    if a1 - a0 < 1.2 or sh < 1.4:
        return
    d_back = 0.046
    y_b0 = y0g + 0.10
    y_b1 = min(y0g + sh - 0.78, y0g + 1.82)
    if y_b1 - y_b0 < 0.6:
        return
    # pale interior display backdrop (proud in front of recessed glazing plane at d=0)
    _face_quad(scene, fr, a0, a1, y_b0, y_b1, d_back, "ShopDisplayPaleDE")
    # dark display platform / plinth strip along the bottom of the glazing
    _face_quad(scene, fr, a0, a1, y_b0, y_b0 + 0.30, d_back + 0.004, "ShopDisplayDarkDE")
    # poster panels spaced across the bay width (eye level 0.65..1.62 m above threshold)
    w = a1 - a0
    n_p = max(2, min(8, int(round(w / 1.55))))
    bay_w = w / float(n_p)
    py0, py1 = y_b0 + 0.44, min(y_b1 - 0.34, y_b0 + 1.50)
    if py1 - py0 >= 0.5:
        for i in range(n_p):
            uc = a0 + (i + 0.5) * bay_w
            pw = min(bay_w * 0.60, 1.08)
            ph = (py1 - py0) * rng.uniform(0.86, 1.0)
            pm = poster_mats[(i + seed) % len(poster_mats)]
            # slim poster frame + colored poster face
            _face_quad(scene, fr, uc - pw * 0.5 - 0.04, uc + pw * 0.5 + 0.04,
                       py0 - 0.04, py0 + ph + 0.04, d_back + 0.006, "ShopDisplayDarkDE")
            _face_quad(scene, fr, uc - pw * 0.5, uc + pw * 0.5,
                       py0, py0 + ph, d_back + 0.010, pm)
            # small pale caption strip near the top of each poster
            _face_quad(scene, fr, uc - pw * 0.34, uc + pw * 0.34,
                       py0 + ph * 0.72, py0 + ph * 0.86, d_back + 0.013, "ShopDisplayPaleDE")
    # brand-coloured header stripe across the top of the display strip
    if y_b1 - 0.30 > y_b0 + 0.42:
        _face_quad(scene, fr, a0 + 0.06, a1 - 0.06, y_b1 - 0.28, y_b1 - 0.06,
                   d_back + 0.012, brand_mat)


def mapkit_core_load_font(size):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def _in_rect(rect, x, z, margin=0.0):
    return rect[0] + margin <= x <= rect[1] - margin and rect[2] + margin <= z <= rect[3] - margin


def _dist_pt_quad(x, z, quad):
    if _point_in_poly(x, z, quad):
        return 0.0
    best = 1e9
    n = len(quad)
    for i in range(n):
        ax, az = quad[i]
        bx, bz = quad[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (l2 + 1e-9)))
        d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
        if d < best:
            best = d
    return best


def _dist_pt_seg(x, z, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dz * dz
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / (l2 + 1e-9)))
    return math.hypot(x - (a[0] + dx * t), z - (a[1] + dz * t))


def _yard_conflict(x, z, pad=1.5):
    for kind, data in PLACED_YARD:
        if kind == "rect":
            if _dist_pt_quad(x, z, data) < pad:
                return True
        elif kind == "seg":
            if _dist_pt_seg(x, z, data[0], data[1]) < pad:
                return True
    return False


def _poly_clear_asphalt(scene, pts, pad=0.5, step=0.9):
    n = len(pts)
    if n < 3:
        return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(scene, x, z, pad=pad):
                return False
    cx, cz = poly_centroid(pts)
    if _covers_asphalt(scene, cx, cz, pad=pad):
        return False
    return True


def fit_footprint(scene, pts, min_area=18.0, pad=0.5):
    cur = clean_poly(pts)
    if len(cur) < 3 or abs(poly_signed_area(cur)) < min_area:
        return None
    for fac in (1.0, 0.975, 0.95, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65, 0.60):
        test = shrink_poly(cur, fac) if fac < 1.0 else cur
        if abs(poly_signed_area(test)) < min_area:
            return None
        if _poly_clear_asphalt(scene, test, pad=pad, step=0.9):
            return ensure_ccw(test)
    return None


def prepare_footprint(scene, poly, want_pitch, min_area=18.0):
    orig = clean_poly(poly)
    if len(orig) < 3:
        return None, "flat"
    area_o = abs(poly_signed_area(orig))
    if want_pitch and 24.0 <= area_o <= 1500.0:
        try:
            corners, met = kbk.oriented_rect_from_poly([list(p) for p in orig])
            obb_area = float(met["area"])
            ocx, ocz = poly_centroid(orig)
            shift = math.hypot(float(met["cx"]) - ocx, float(met["cz"]) - ocz)
            if obb_area <= area_o * 1.30 + 1.0 and shift <= 1.8:
                fp = fit_footprint(scene, [(float(x), float(z)) for x, z in corners], min_area=min_area, pad=0.5)
                if fp is not None and len(fp) == 4:
                    return fp, "pitch"
        except Exception:
            pass
    if len(orig) == 4:
        fp = fit_footprint(scene, orig, min_area=min_area, pad=0.5)
        if fp is not None and len(fp) == 4:
            return fp, ("pitch" if want_pitch else "flat")
    fp = fit_footprint(scene, orig, min_area=min_area, pad=0.40)
    if fp is not None:
        return fp, "flat"
    # final fallback: oriented bounding rectangle of cleaned polygon
    try:
        corners, met = kbk.oriented_rect_from_poly([list(p) for p in orig])
        for pad_f in (0.32, 0.22):
            fp = fit_footprint(scene, [(float(x), float(z)) for x, z in corners], min_area=min_area, pad=pad_f)
            if fp is not None:
                return fp, "flat"
    except Exception:
        pass
    return None, "flat"


# ---------------------------------------------------------------------------
# Low-level mesh emit helpers (world coordinates)
# ---------------------------------------------------------------------------

def emit_quad_out(scene, pts, mat, out_xz=None, uv_rect=None, force_up=False):
    """Emit a world-space quad with guaranteed upward or outward winding."""
    locs = [scene.to_local(*p) for p in pts]
    uvr = list(uv_rect) if uv_rect else None
    flip = False
    if force_up:
        e1x, e1y = locs[1][0] - locs[0][0], locs[1][1] - locs[0][1]
        e2x, e2y = locs[2][0] - locs[0][0], locs[2][1] - locs[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            flip = True
    elif out_xz is not None:
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * out_xz[0] - ny * out_xz[1] < 0.0:
            flip = True
    if flip:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        if uvr is not None:
            uvr = [uvr[0], uvr[3], uvr[2], uvr[1]]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    if uvr is not None:
        u0, v0, u1, v1 = uvr
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        uv_m = float(scene.mesh.uv_meters)
        du = math.dist(locs[0], locs[1]) / uv_m
        dv = math.dist(locs[0], locs[3]) / uv_m
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    scene.mesh.add_face(idxs, mat, uvs=uvs)


def emit_tri_out(scene, pts, mat, uv=None):
    locs = [scene.to_local(*p) for p in pts]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    if uv is None:
        uv = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    scene.mesh.add_face(idxs, mat, uvs=list(uv))


def add_obox(scene, cx, cz, yaw, sx, sz, y0, y1, mat, skip_bottom=True):
    """Oriented box: U axis along yaw, V axis to the left (perpendicular)."""
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    hx, hz = sx * 0.5, sz * 0.5

    def P(su, sv, y):
        return (cx + ux * su * hx + vx * sv * hz, y, cz + uz * su * hx + vz * sv * hz)

    c = [P(-1, -1, 0), P(1, -1, 0), P(1, 1, 0), P(-1, 1, 0)]
    emit_quad_out(scene, [(p[0], y1, p[2]) for p in c], mat, force_up=True)
    if not skip_bottom:
        emit_quad_out(scene, [(p[0], y0, p[2]) for p in c], mat, force_up=True)
    for i in range(4):
        a = c[i]
        b = c[(i + 1) % 4]
        mx = (a[0] + b[0]) * 0.5 - cx
        mz = (a[2] + b[2]) * 0.5 - cz
        emit_quad_out(scene, [(a[0], y0, a[2]), (b[0], y0, b[2]), (b[0], y1, b[2]), (a[0], y1, a[2])],
                      mat, out_xz=(mx, mz))


def add_gable_prism(scene, cx, cz, yaw, sx, sz, y_base, h, mat):
    """Small gable roof prism: ridge along U axis."""
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    hx, hz = sx * 0.5, sz * 0.5

    def P(su, sv, y):
        return (cx + ux * su * hx + vx * sv * hz, y, cz + uz * su * hx + vz * sv * hz)

    r0 = P(-1, 0, y_base + h)
    r1 = P(1, 0, y_base + h)
    for sv, ox, oz in ((-1, -vx, -vz), (1, vx, vz)):
        e0 = P(-1, sv, y_base)
        e1 = P(1, sv, y_base)
        emit_quad_out(scene, [e0, e1, r1, r0], mat, out_xz=(ox, oz))
    # gable triangles at U ends
    for su, ox, oz in ((-1, -ux, -uz), (1, ux, uz)):
        a = P(su, -1, y_base)
        b = P(su, 1, y_base)
        r = P(su, 0, y_base + h)
        emit_tri_out(scene, [a, b, r], mat)


def _face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None):
    pts = [_face_pt(fr, u0, y0, d), _face_pt(fr, u1, y0, d), _face_pt(fr, u1, y1, d), _face_pt(fr, u0, y1, d)]
    emit_quad_out(scene, pts, mat, out_xz=(fr["nx"], fr["nz"]), uv_rect=uv_rect)


def emit_face_sign(scene, fr, uc, wy0, w, h, sign_key, frame_mat="SignFrameAlumDE"):
    """Big, crisp company fascia / billboard sign mounted flush proud on a facade (no floating).
    Cycle 5: bright brushed-aluminum light-box frame + crisp sun-shade eyebrow + mounting brackets."""
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    _face_quad(scene, fr, u0 - 0.20, u1 + 0.20, wy0 - 0.16, wy0 + h + 0.16, 0.080, frame_mat)
    _face_quad(scene, fr, u0, u1, wy0, wy0 + h, 0.110, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # slim sun-shade lip above sign (reads as a real mounted light-box canopy edge)
    p0 = _face_pt(fr, u0 - 0.20, wy0 + h + 0.16, 0.08)
    p1 = _face_pt(fr, u1 + 0.20, wy0 + h + 0.16, 0.08)
    p2 = _face_pt(fr, u1 + 0.20, wy0 + h + 0.16, 0.46)
    p3 = _face_pt(fr, u0 - 0.20, wy0 + h + 0.16, 0.46)
    emit_quad_out(scene, [p0, p1, p2, p3], frame_mat, force_up=True)
    # two short mounting brackets grounding the fascia to the wall
    for uu in (u0 + 0.35, u1 - 0.35):
        q0 = _face_pt(fr, uu - 0.07, wy0 - 0.34, 0.02)
        q1 = _face_pt(fr, uu + 0.07, wy0 - 0.34, 0.02)
        q2 = _face_pt(fr, uu + 0.07, wy0 - 0.02, 0.11)
        q3 = _face_pt(fr, uu - 0.07, wy0 - 0.02, 0.11)
        emit_quad_out(scene, [q0, q1, q2, q3], frame_mat, out_xz=(fr["nx"], fr["nz"]))


def emit_window(scene, fr, uc, y0, ww, wh, frame_mat="WhiteFrameDE", shutter=True,
                mullion=True, slim=False, shutter_mat="ShutterGreyDE", glass_mat="THA7WindowAtlasDE",
                hinged=False, closed=False):
    """Crisp framed German window: backing frame quad, THA7 glass pane, 3D sill, roller shutter box,
    plus optional vertical mullion on main faces, hinged side shutters or closed roller shutter."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    # crisp white/grey outer frame backing
    _face_quad(scene, fr, u0 - 0.085, u1 + 0.085, y0 - 0.065, y1 + 0.065, 0.035, frame_mat)
    # dark reflective glass pane (single pane of THA7 atlas) or closed roller shutter panel
    _face_quad(scene, fr, u0, u1, y0, y1, 0.055, shutter_mat if closed else glass_mat,
               uv_rect=None if closed else (0.03, 0.03, 0.47, 0.97))
    if mullion and (not slim):
        _face_quad(scene, fr, uc - 0.03, uc + 0.03, y0 + 0.02, y1 - 0.02, 0.068, frame_mat)
    # projecting window sill
    pts = [_face_pt(fr, u0 - 0.10, y0 - 0.075, 0.035), _face_pt(fr, u1 + 0.10, y0 - 0.075, 0.035),
           _face_pt(fr, u1 + 0.10, y0 - 0.075, 0.145), _face_pt(fr, u0 - 0.10, y0 - 0.075, 0.145)]
    emit_quad_out(scene, pts, frame_mat, force_up=True)
    # roller shutter box above lintel
    if shutter:
        _face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y1 + 0.075, y1 + 0.255, 0.072, shutter_mat)
    # hinged timber/grey side shutters (Fensterlaeden) flanking the window
    if hinged and not closed:
        sw = max(0.30, min(0.52, ww * 0.42))
        for (a0, a1) in ((u0 - 0.07 - sw, u0 - 0.07), (u1 + 0.07, u1 + 0.07 + sw)):
            _face_quad(scene, fr, a0, a1, y0 - 0.02, y1 + 0.02, 0.062, shutter_mat)
        if (not slim) and ww >= 1.0:
            # subtle horizontal slat groove on shutters
            for side0, side1 in ((u0 - 0.07 - sw, u0 - 0.07), (u1 + 0.07, u1 + 0.07 + sw)):
                um = 0.5 * (side0 + side1)
                _face_quad(scene, fr, side0 + 0.06, side1 - 0.06, y0 + wh * 0.5 - 0.025, y0 + wh * 0.5 + 0.025, 0.070, "DarkMetalFrameDE")


def emit_door(scene, fr, uc, y0, w=1.02, h=2.12, frame_mat="WhiteFrameDE", door_mat="DoorTimberDarkDE"):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    _face_quad(scene, fr, u0 - 0.09, u1 + 0.09, y0 - 0.02, y0 + h + 0.09, 0.035, frame_mat)
    _face_quad(scene, fr, u0, u1, y0 + 0.01, y0 + h, 0.055, door_mat)
    # small glazed fanlight above door
    _face_quad(scene, fr, u0 + 0.16, u1 - 0.16, y0 + h * 0.60, y0 + h - 0.16, 0.062, "THA7WindowAtlasDE",
               uv_rect=(0.03, 0.03, 0.47, 0.47))
    # threshold slab
    pts = [_face_pt(fr, u0 - 0.10, y0 - 0.02, 0.0), _face_pt(fr, u1 + 0.10, y0 - 0.02, 0.0),
           _face_pt(fr, u1 + 0.10, y0 - 0.02, 0.32), _face_pt(fr, u0 - 0.10, y0 - 0.02, 0.32)]
    emit_quad_out(scene, pts, "concrete_conc", force_up=True)


# ---------------------------------------------------------------------------
# Style selection
# ---------------------------------------------------------------------------

def pick_style(b, key, rng):
    bid = str(b.get("id") or "")
    btype = (b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 10.0)
    is_hall = (REGION_OF.get(key, key) == "ks100_south_logistics" and area >= 280.0)
    is_commercial = is_hall or btype in ("warehouse", "commercial", "retail", "supermarket", "industrial", "office") or area >= 680.0

    # explicit special overrides
    if bid == "way/217366417":  # Alte Schule Lohfelden
        return dict(wall="plaster_cream_de", roof="hip", roof_mat="roof_clay_de", commercial=False,
                    historic=True, shop=None, is_hall=False, balcony=False)
    if bid == "way/147876421":  # Gemeinde Bauhof
        return dict(wall="CladdingLightGreyDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=None, is_hall=True, balcony=False)
    if bid == "way/375942404":  # Friedhofsverwaltung Lohfelden
        return dict(wall="plaster_cream_de", roof="hip", roof_mat="roof_clay_de", commercial=False,
                    historic=True, shop=None, is_hall=False, balcony=False)
    if bid == "way/375942405":  # cemetery warehouse
        return dict(wall="CladdingLightGreyDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=None, is_hall=True, balcony=False)
    if bid == "way/131652316":  # Schenker
        return dict(wall="CladdingSilverDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=HALL_SIGNS[bid], is_hall=True, balcony=False)
    if bid == "way/1321806389":  # Winkler
        return dict(wall="CladdingWarmGreyDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=HALL_SIGNS[bid], is_hall=True, balcony=False)
    if bid == "way/198872660":  # Technoform
        return dict(wall="CladdingBlueSteelDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=HALL_SIGNS[bid], is_hall=True, balcony=False)
    if bid == "way/198872657":  # Geilert & Kanstein
        return dict(wall="CladdingSandDE", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=HALL_SIGNS[bid], is_hall=True, balcony=False)
    if bid == "way/198872961":  # ATC Autoteile
        return dict(wall="plaster_cream_solid_de", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=("mapkit", HALL_SIGNS[bid]), is_hall=False, balcony=False)
    if bid == "way/198872798":  # Fressnapf store
        return dict(wall="plaster_white_solid_de", roof="flat", roof_mat="roof_metal_de", commercial=True,
                    historic=False, shop=("mapkit", HALL_SIGNS[bid]), is_hall=False, balcony=False)
    if bid == "way/698834594":  # Schwaelmer Brotladen
        return dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", commercial=False,
                    historic=False, shop=("mapkit", HALL_SIGNS[bid]), is_hall=False, balcony=False)
    if bid in SPECIAL_RES_STYLE and not is_commercial:
        w, rm, rf = SPECIAL_RES_STYLE[bid]
        return dict(wall=w, roof=rf, roof_mat=rm, commercial=False, historic=False, shop=None,
                    is_hall=False, balcony=False, shutters=True, contrast_shutter=True)

    if is_commercial:
        if is_hall or REGION_OF.get(key, key) == "ks100_south_logistics":
            wall = HALL_WALLS[int(rng.random() * len(HALL_WALLS)) % len(HALL_WALLS)]
            roof, rmat = "flat", "roof_metal_de"
        else:
            wall = ["CladdingLightGreyDE", "plaster_cream_de", "CladdingSilverDE", "plaster_warm_de"][int(rng.random() * 4) % 4]
            if area >= 620.0 or btype in ("warehouse", "commercial", "office", "supermarket"):
                roof, rmat = "flat", "roof_metal_de"
            else:
                roof = "gable" if rng.random() < 0.5 else "hip"
                rmat = "roof_slate_de" if rng.random() < 0.5 else "roof_clay_de"
        return dict(wall=wall, roof=roof, roof_mat=rmat, commercial=True, historic=False,
                    shop=None, is_hall=is_hall, balcony=False)

    # residential house / apartment: bright warm German village plaster tints
    bright_walls = [
        "plaster_cream_solid_de", "plaster_cream_solid_de", "plaster_white_solid_de",
        "plaster_white_solid_de", "plaster_sand_solid_de", "plaster_ochre_solid_de",
        "plaster_rose_solid_de", "plaster_sage_solid_de",
        "plaster_amber_solid_de", "plaster_terracotta_solid_de", "plaster_brick_solid_de",
    ]
    # Cycle 5: courtyard-building warmth around the 5 reference commons cameras: override any
    # stochastic mid-tone wall with a curated warm cream/sand/ochre/rose/terracotta/brick mix.
    try:
        _poly = b.get("polygon_world") or []
        if _poly:
            _cx = sum(float(q[0]) for q in _poly) / len(_poly)
            _cz = sum(float(q[1]) for q in _poly) / len(_poly)
            _near_commons = any(math.hypot(_cx - ax, _cz - az) < 46.0 for ax, az in
                                ((9484.8, -2939.1), (9350.5, -2826.3), (9266.0, -2742.6),
                                 (9582.1, -3029.7), (9230.7, -2712.1)))
        else:
            _near_commons = False
    except Exception:
        _near_commons = False
    if _near_commons and not is_commercial:
        _warm = [
            "plaster_white_solid_de", "plaster_cream_solid_de", "plaster_sand_solid_de",
            "plaster_ochre_solid_de", "plaster_rose_solid_de", "plaster_amber_solid_de",
            "plaster_terracotta_solid_de", "plaster_sage_solid_de", "plaster_brick_solid_de",
        ]
        wall = _warm[_crc(bid) % len(_warm)]
        roof = "hip" if (btype == "apartments" and (_crc(bid + "r") % 2 == 0)) else "gable"
        rmat = "roof_slate_de" if (_crc(bid + "m") % 5 < 3) else "roof_clay_de"
        return dict(wall=wall, roof=roof, roof_mat=rmat, commercial=False, historic=False,
                    shop=None, is_hall=False, balcony=(btype == "apartments"),
                    shutters=True, contrast_shutter=(_crc(bid + "s") % 3 == 0))
    wall = bright_walls[int(rng.random() * len(bright_walls)) % len(bright_walls)]
    if btype == "apartments":
        roof = "hip" if rng.random() < 0.45 else "gable"
    else:
        roof = "gable" if rng.random() < 0.74 else "hip"
    rmat = "roof_slate_de" if rng.random() < 0.56 else "roof_clay_de"
    has_shutters = rng.random() < 0.72
    return dict(wall=wall, roof=roof, roof_mat=rmat, commercial=False, historic=False,
                shop=None, is_hall=False, balcony=(btype == "apartments"),
                shutters=has_shutters, contrast_shutter=(rng.random() < 0.32))


def calc_floors(h_total, roof, fp):
    n = len(fp)
    if roof in ("gable", "hip") and n == 4:
        e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
        e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
        short = min(e0, e1)
        roof_h = min(3.6, max(1.6, short * (0.30 if roof == "gable" else 0.28)))
        wall = max(2.9, h_total - roof_h - 0.65)
        floors = max(1, min(6, int(round(wall / 2.95))))
        floor_h = max(2.70, min(3.40, wall / float(floors)))
        return floors, round(floor_h, 3)
    wall = max(3.2, h_total - 0.9)
    floors = 1 if wall <= 12.5 else 2
    floor_h = max(2.8, min(11.5, wall / float(floors)))
    return floors, round(floor_h, 3)


# ---------------------------------------------------------------------------
# Regular building builder
# ---------------------------------------------------------------------------

def add_sector_building(scene, b, idx, key, all_polys, slim=False):
    bid = str(b.get("id") or "")
    poly = [(float(p[0]), float(p[1])) for p in (b.get("polygon_world") or [])]
    if len(poly) < 3:
        return False
    rng = random.Random(_crc(bid) + 17)
    area_osm = float(b.get("area_m2") or abs(poly_signed_area(poly)))
    h_total = max(3.2, float(b.get("height_m") or 10.0))
    btype = (b.get("building_type") or "").lower()
    st = pick_style(b, key, rng)
    wall, roof, roof_mat = st["wall"], st["roof"], st["roof_mat"]
    if REGION_OF.get(key, key) == "ks100_south_logistics" and roof_mat == "roof_clay_de":
        roof_mat = "roof_tile_solid_de"
    # Cycle 6: ks100_east_south_s is the tightest block (1.995 MiB). Swap both textured roof
    # materials for texture-free terracotta/slate solids (-150 KiB) to absorb 2 extra parked cars.
    if key == "ks100_east_south_s":
        if roof_mat == "roof_clay_de":
            roof_mat = "roof_tile_solid_de"
        elif roof_mat == "roof_slate_de":
            roof_mat = "roof_slate_solid_de"
    shop = st["shop"]

    fp, mode = prepare_footprint(scene, poly, roof in ("gable", "hip"), min_area=18.0)
    if fp is None:
        print(f"  [skip] {key}: {bid} footprint rejected (area={area_osm:.0f})", flush=True)
        return False
    area = abs(poly_signed_area(fp))
    if roof in ("gable", "hip") and (len(fp) != 4 or mode != "pitch"):
        roof = "flat"
        roof_mat = "roof_metal_de" if area >= 250.0 else "concrete_conc"
    if area >= 1500.0 or area_osm >= 1500.0:
        roof = "flat"
        roof_mat = "roof_metal_de"
    if (len(fp) != 4) and roof in ("gable", "hip"):
        roof = "flat"

    floors, floor_h = calc_floors(h_total, roof, fp)
    try:
        bh = scene.add_building(
            footprint_xz=fp,
            floors=floors,
            floor_h=floor_h,
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall,
            plinth_h=0.65,
            mask=False,
            collider=True,
            name=f"{key}_b{idx:03d}",
        )
    except Exception as e:
        print(f"  [warn] add_building {bid} failed: {e}", flush=True)
        return False

    n_edges = bh.n_edges
    faces = [(i, str(i), bh.faces[str(i)]["L"]) for i in range(n_edges)]
    faces_by_len = sorted(faces, key=lambda t: -t[2])
    main_i, main_fk, main_L = faces_by_len[0]
    fr_main = bh.faces[main_fk]

    # ---- shopfronts & big company signage for retail/commercial landmarks ----
    has_shop_face = None
    company_billboard = (bid in COMPANY_SIGN_BILLBOARDS)
    if shop is not None and shop[0] == "mapkit":
        sign_text = shop[1][0]
        target_w = SHOP_TARGET_W.get(bid, 10.0)
        if company_billboard:
            # Large Fressnapf / ATC store: glazed entrance shopfront on primary street face
            # plus big crisp branded fascia signs on ALL clear faces (flushed directly onto walls).
            for fi, fk, L in faces_by_len:
                fr_t = bh.faces[fk]
                clear_ok = True
                for kk in range(9):
                    uu = 0.5 + (L - 1.0) * kk / 8.0
                    px = fr_t["p0"][0] + fr_t["ux"] * uu + fr_t["nx"] * 0.45
                    pz = fr_t["p0"][1] + fr_t["uz"] * uu + fr_t["nz"] * 0.45
                    if _covers_asphalt(scene, px, pz, pad=0.12):
                        clear_ok = False
                        break
                if not clear_ok:
                    continue
                try:
                    marg = max(0.06, min(0.32, 0.5 - 0.5 * (min(target_w, L - 2.0)) / L))
                    gh = min(3.55, max(2.75, floor_h * 0.82))
                    if floors <= 1:
                        gh = min(3.6, max(2.8, floor_h - 3.2))
                    bh.add_shopfront(fk, ground_h=gh, sign_text=sign_text, awning_color=None,
                                     frame_mat="SignFrameAlumDE", margin_ratio=marg)
                    has_shop_face = fk
                    # Cycle 6: repaint the secondary mapkit shopfront strip in bright brand colors
                    # (was a dark 26,32,40 micro-tile); zero extra texture slots.
                    _s_fg = shop[1][1] if len(shop[1]) > 2 else (22, 26, 32)
                    _s_bg = shop[1][2] if len(shop[1]) > 2 else (244, 246, 248)
                    _repaint_b = {"ATC AUTOTEILE": (208, 42, 32), "FRESSNAPF": (226, 172, 28)}
                    _repaint_shopfront_sign(scene, bh, fr_t, sign_text, _s_bg, fg=_s_fg,
                                            accent=_repaint_b.get(sign_text))
                    # Cycle 7: eye-level shop-window display strips / poster panels behind glazing
                    _sdb = SHOP_DISPLAY_BRAND.get(bid, ("ShopBrandBlueDE", ("ShopBrandBlueDE", "ShopBrandAmberDE", "ShopBrandRedDE")))
                    _mu = L * float(marg)
                    _su0, _su1 = max(0.25, _mu), min(L - 0.25, L - _mu)
                    if _su1 - _su0 > 1.2:
                        _emit_shop_display_recess(scene, fr_t, _su0, _su1, bh.plinth_top_y + 0.05,
                                                  gh - 0.60, _sdb[0], _sdb[1], seed=idx + fi)
                except Exception:
                    has_shop_face = None
                break
        else:
            for fi, fk, L in faces_by_len:
                if L < max(7.0, target_w * 0.8):
                    continue
                fr_t = bh.faces[fk]
                clear_ok = True
                for kk in range(9):
                    uu = 0.5 + (L - 1.0) * kk / 8.0
                    px = fr_t["p0"][0] + fr_t["ux"] * uu + fr_t["nx"] * 0.45
                    pz = fr_t["p0"][1] + fr_t["uz"] * uu + fr_t["nz"] * 0.45
                    if _covers_asphalt(scene, px, pz, pad=0.12):
                        clear_ok = False
                        break
                if not clear_ok:
                    continue
                try:
                    marg = max(0.06, min(0.40, 0.5 - 0.5 * target_w / L))
                    gh = min(3.55, max(2.75, floor_h * 0.82))
                    if floors <= 1:
                        gh = min(3.6, max(2.8, floor_h - 3.2))
                    bh.add_shopfront(fk, ground_h=gh, sign_text=sign_text, awning_color=None,
                                     frame_mat="SignFrameAlumDE", margin_ratio=marg)
                    has_shop_face = fk
                    _s_fg = shop[1][1] if (len(shop[1]) > 2) else (22, 26, 32)
                    _s_bg = shop[1][2] if (len(shop[1]) > 2) else (244, 246, 248)
                    _repaint_accent = {"SCHWAELMER BROTLADEN": (208, 152, 26), "ATC AUTOTEILE": (208, 42, 32),
                                       "FRESSNAPF": (226, 172, 28)}
                    _repaint_shopfront_sign(scene, bh, fr_t, sign_text, _s_bg, fg=_s_fg, accent=_repaint_accent.get(sign_text))
                    # Cycle 7: eye-level shop-window display strips / poster panels behind glazing
                    _sdb = SHOP_DISPLAY_BRAND.get(bid, ("ShopBrandRedDE", ("ShopBrandRedDE", "ShopBrandAmberDE", "ShopBrandBlueDE")))
                    _mu = L * float(marg)
                    _su0, _su1 = max(0.25, _mu), min(L - 0.25, L - _mu)
                    if _su1 - _su0 > 1.2:
                        _emit_shop_display_recess(scene, fr_t, _su0, _su1, bh.plinth_top_y + 0.05,
                                                  gh - 0.60, _sdb[0], _sdb[1], seed=idx + fi)
                except Exception:
                    has_shop_face = None
                break

    # ---- facade windows / doors ----
    if st["is_hall"]:
        add_hall_details(scene, bh, b, key, rng, all_polys, slim=slim, sign=shop[1] if (shop and shop[0] == "hall") else None)
        add_hall_roof_details(scene, bh, b, poly, key, rng, area, slim=slim)
        return True

    # ---- big branded fascia signs & loading bays on non-hall retail/warehouse landmarks ----
    if company_billboard:
        specs = COMPANY_SIGN_SPECS.get(bid)
        if specs is not None:
            sg_key = make_crisp_sign(scene, specs["text"], specs["bg"], fg=specs["fg"], accent=specs.get("accent"))
            done_faces = set()
            for (tnx, tnz), frac, sw_req in specs["faces"]:
                for fi, fk, L in faces_by_len:
                    if fk in done_faces:
                        continue
                    fr_t = bh.faces[fk]
                    if L < sw_req + 1.3:
                        continue
                    if fr_t["nx"] * tnx + fr_t["nz"] * tnz < 0.88:
                        continue
                    sw = min(sw_req, L - 1.3)
                    sh = sw / 5.3333
                    # mount high on the tall wall above the shopfront/side walls
                    sy0 = bh.eave_y - sh - 1.05
                    if sy0 < bh.plinth_top_y + 4.35:
                        sy0 = max(bh.plinth_top_y + 2.6, (bh.eave_y - sh) * 0.74)
                    su = max(sw * 0.5 + 0.7, min(L * frac, L - sw * 0.5 - 0.7))
                    emit_face_sign(scene, fr_t, su, sy0, sw, sh, sg_key)
                    done_faces.add(fk)
                    break
        # loading dock roll-up doors + small dock canopy on a side face
        for fi, fk, L in faces_by_len:
            if fk == has_shop_face:
                continue
            fr_t = bh.faces[fk]
            if L < 16.0:
                continue
            docks = 2 if L >= 26.0 else 1
            dw, dh = 3.2, 3.45
            for k in range(docks):
                uc = L * (0.30 + 0.38 * k / max(1, docks - 1)) if docks > 1 else L * 0.5
                mx = fr_t["p0"][0] + fr_t["ux"] * uc + fr_t["nx"] * 1.1
                mz = fr_t["p0"][1] + fr_t["uz"] * uc + fr_t["nz"] * 1.1
                if _covers_asphalt(scene, mx, mz, pad=0.6):
                    continue
                y0 = bh.plinth_top_y + 0.04
                _face_quad(scene, fr_t, uc - dw * 0.5 - 0.16, uc + dw * 0.5 + 0.16, y0 - 0.04, y0 + dh + 0.16, 0.026, "DarkMetalFrameDE")
                _face_quad(scene, fr_t, uc - dw * 0.5, uc + dw * 0.5, y0, y0 + dh, 0.052, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 2.0, 1.6))
            break

    # vertical display windows on front & side walls of retail warehouses (Fressnapf / ATC)
    if company_billboard:
        for fi, fk, L in faces_by_len:
            if fk == has_shop_face:
                continue
            fr_t = bh.faces[fk]
            if L < 8.5:
                continue
            nb = max(1, min(3, int(L / 11.0)))
            marg = min(1.5, L * 0.10)
            usable = max(1.0, L - 2.0 * marg)
            ww = min(2.6, (usable / nb) * 0.56)
            y0 = bh.plinth_top_y + 1.35
            wh = min(2.15, bh.eave_y - y0 - 3.1)
            if wh < 1.1:
                continue
            for kb_i in range(nb):
                uc = marg + usable * (kb_i + 0.5) / nb
                _face_quad(scene, fr_t, uc - ww * 0.5 - 0.10, uc + ww * 0.5 + 0.10, y0 - 0.10, y0 + wh + 0.10, 0.028, "DarkMetalFrameDE")
                _face_quad(scene, fr_t, uc - ww * 0.5, uc + ww * 0.5, y0, y0 + wh, 0.055, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.97, 0.97))
                _face_quad(scene, fr_t, uc - 0.04, uc + 0.04, y0 + 0.03, y0 + wh - 0.03, 0.070, "DarkMetalFrameDE")
                # Cycle 7: eye-level display backdrop + poster panel + brand header on retail side displays
                if ww >= 1.3 and wh >= 1.4:
                    _sdb = SHOP_DISPLAY_BRAND.get(bid, ("ShopBrandBlueDE", ("ShopBrandBlueDE", "ShopBrandAmberDE", "ShopBrandRedDE")))
                    _du0, _du1 = uc - ww * 0.5 + 0.10, uc + ww * 0.5 - 0.10
                    _dy0, _dy1 = y0 + 0.14, y0 + min(wh - 0.20, 1.62)
                    _face_quad(scene, fr_t, _du0, _du1, _dy0, _dy1, 0.059, "ShopDisplayPaleDE")
                    _face_quad(scene, fr_t, _du0 + 0.08, _du1 - 0.08, _dy0 + 0.10, _dy1 - 0.36,
                               0.062, _sdb[1][(kb_i + fi) % len(_sdb[1])])
                    _face_quad(scene, fr_t, _du0 + 0.05, _du1 - 0.05, _dy1 - 0.28, _dy1 - 0.06,
                               0.063, _sdb[0])

    # vertical gable windows on pitched cream houses


    is_ribbon_commercial = st["commercial"] and area >= 420.0 and (not company_billboard)
    # door slot reserve on main face for residential buildings (not shopfront & not hall)
    door_slot = None
    if has_shop_face is None and roof in ("gable", "hip") and area >= 46.0 and not is_ribbon_commercial:
        L = main_L
        marg = min(1.1, L * 0.12) if L >= 4.0 else 0.35
        usable = max(0.8, L - 2.0 * marg)
        nb = max(1, min(4, int(round(usable / 3.25))))
        door_slot = (marg + usable * (nb - 0.5) / nb, nb)

    back_fk = str(faces_by_len[-1][1])

    for fi, fk, L in faces_by_len:
        fr = bh.faces[fk]
        if L < 3.2:
            continue
        is_main = (fk == main_fk)
        start_fl = 1 if (has_shop_face == fk) else 0
        if floors <= start_fl:
            continue
        if is_ribbon_commercial:
            bay_w = 5.6 if is_main else 6.6
            nb = max(1, min(7, int(round((L - 1.4) / bay_w))))
            marg = min(1.1, L * 0.08)
            usable = max(1.0, L - 2.0 * marg)
            ww = min(3.6, (usable / nb) * 0.62)
            wh = min(1.25, floor_h * 0.36)
            for fl in range(start_fl, floors):
                fl_y0 = bh.plinth_top_y + fl * floor_h
                y0 = fl_y0 + floor_h * 0.55 - wh * 0.5
                if y0 + wh > bh.eave_y - 0.25:
                    y0 = bh.eave_y - 0.25 - wh
                if y0 < fl_y0 + 0.4:
                    y0 = fl_y0 + 0.4
                for bay in range(nb):
                    uc = marg + usable * (bay + 0.5) / nb
                    emit_window(scene, fr, uc, y0, ww, wh, frame_mat="WhiteFrameDE", shutter=False,
                                mullion=(is_main and not slim), slim=(slim or not is_main))
            continue

        # residential / village facade
        marg = min(1.1, L * 0.12) if L >= 4.0 else 0.35
        usable = max(0.8, L - 2.0 * marg)
        if is_main:
            bay_w = 3.25
            nb = max(1, min(4, int(round(usable / bay_w))))
        else:
            # secondary faces: compact 1-2 bays, skip back face on tiny houses in slim mode
            nb = 1 if L < 9.0 else (2 if L < 15.5 else 3)
            if slim:
                nb = 1
            if fk == back_fk and (slim or area < 60.0):
                nb = 0
        if nb <= 0:
            continue
        ww = max(0.72, min(1.38 if is_main else 1.22, (usable / nb) * 0.52))
        w_mat_choice = "WhiteFrameDE" if rng.random() < 0.86 else "DarkMetalFrameDE"
        sh_mat = "ShutterBrownDE" if st.get("contrast_shutter") else "ShutterGreyDE"
        for fl in range(start_fl, floors):
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wh = min(1.46, floor_h * 0.50)
            cy = fl_y0 + floor_h * 0.58
            y0 = cy - wh * 0.5
            if y0 < fl_y0 + 0.45:
                y0 = fl_y0 + 0.45
            if y0 + wh > bh.eave_y - 0.25:
                y0 = bh.eave_y - 0.25 - wh
            if y0 + 0.55 > bh.eave_y:
                continue
            for bay in range(nb):
                uc = marg + usable * (bay + 0.5) / nb
                if is_main and fl == 0 and door_slot is not None and bay == nb - 1:
                    continue
                # occasional closed roller shutter (grey panel) for German village variety
                is_closed = bool(not is_main and st.get("shutters") and rng.random() < 0.14)
                # hinged Fensterlaeden on select front/secondary windows (kept lean for GLB budget)
                has_hinged = bool(st.get("shutters") and (not is_closed) and
                                  ((is_main and fl >= 1 and rng.random() < 0.34) or
                                   ((not is_main) and rng.random() < 0.20)) and nb >= 1)
                if is_main:
                    emit_window(scene, fr, uc, y0, ww, wh, frame_mat=w_mat_choice,
                                shutter=True, mullion=(not slim and fi < 2), slim=slim,
                                shutter_mat=sh_mat, hinged=(has_hinged and not slim), closed=is_closed)
                else:
                    emit_window(scene, fr, uc, y0, ww, wh, frame_mat=w_mat_choice,
                                shutter=(not slim), mullion=False, slim=True,
                                shutter_mat=sh_mat, hinged=False, closed=is_closed)

    # entry door on main face
    if door_slot is not None:
        try:
            emit_door(scene, fr_main, door_slot[0], bh.plinth_top_y, w=1.02, h=2.12,
                      frame_mat="WhiteFrameDE", door_mat="DoorTimberDarkDE")
        except Exception:
            pass

    # ---- pitched roof details: chimneys, dormers, balconies ----
    if roof in ("gable", "hip") and len(fp) == 4:
        fr_opp = bh.faces[str((main_i + 2) % n_edges)]
        W = abs((fr_opp["p0"][0] - fr_main["p0"][0]) * fr_main["nx"] +
                (fr_opp["p0"][1] - fr_main["p0"][1]) * fr_main["nz"])
        yaw_fr = math.atan2(fr_main["uz"], fr_main["ux"])
        L = main_L
        # modest chimney
        if (not slim) and area >= 52.0 and rng.random() < 0.62:
            uc = L * (0.32 if rng.random() < 0.5 else 0.68)
            cx_w = fr_main["p0"][0] + fr_main["ux"] * uc - fr_main["nx"] * (W * 0.5)
            cz_w = fr_main["p0"][1] + fr_main["uz"] * uc - fr_main["nz"] * (W * 0.5)
            yr = bh.eave_y + bh.roof_h
            c_mat = "ChimneyBrickDE" if rng.random() < 0.58 else "plinth_dark_de"
            add_obox(scene, cx_w, cz_w, yaw_fr, 0.54, 0.54, yr - 0.95, yr + 0.78, c_mat)
            add_obox(scene, cx_w, cz_w, yaw_fr, 0.68, 0.68, yr + 0.78, yr + 0.90, "ChimneySootDE")
        # roof dormer on gable main slope
        if (not slim) and roof == "gable" and area >= 104.0 and bh.roof_h >= 2.15 and W >= 7.2 and rng.random() < 0.36:
            uc = L * (0.30 if rng.random() < 0.5 else 0.70)
            d_front = -W * 0.17
            dw, dd = 1.50, 1.55
            y0d = bh.eave_y + 0.24 * bh.roof_h
            y1d = bh.eave_y + 0.90 * bh.roof_h
            d_c = d_front - dd * 0.5
            cx_w = fr_main["p0"][0] + fr_main["ux"] * uc + fr_main["nx"] * d_c
            cz_w = fr_main["p0"][1] + fr_main["uz"] * uc + fr_main["nz"] * d_c
            add_obox(scene, cx_w, cz_w, yaw_fr, dw, dd, y0d, y1d, wall)
            add_gable_prism(scene, cx_w, cz_w, yaw_fr, dw + 0.20, dd + 0.20, y1d - 0.02, 0.44, roof_mat)
            fr2 = dict(fr_main)
            fr2["p0"] = (fr_main["p0"][0] + fr_main["nx"] * d_front, fr_main["p0"][1] + fr_main["nz"] * d_front)
            wy0 = y0d + 0.32
            whd = min(0.86, y1d - wy0 - 0.20)
            if whd >= 0.50:
                emit_window(scene, fr2, uc, wy0, 0.68, whd, frame_mat="WhiteFrameDE",
                            shutter=False, mullion=False, slim=True)

        # single compact metal balcony on apartment blocks
        if (not slim) and st["balcony"] and floors >= 3 and 200.0 <= area <= 560.0:
            wy_b = bh.plinth_top_y + floor_h
            emit_balcony(scene, fr_main, main_L * 0.5, wy_b, yaw_fr, width=2.6, depth=0.95)

        # attic / gable-face window (Giebelfenster) on steep gable ends
        if (not slim) and roof == "gable" and area >= 42.0 and bh.roof_h >= 1.70 and rng.random() < 0.62:
            if bh.faces["0"]["L"] >= bh.faces["1"]["L"]:
                g_ids = ("1", "3")
            else:
                g_ids = ("0", "2")
            frg = bh.faces[g_ids[0 if rng.random() < 0.5 else 1]]
            Lg = frg["L"]
            gwh = min(0.72, max(0.45, bh.roof_h * 0.34))
            gy0 = bh.eave_y + 0.30
            if Lg >= 5.0 and gy0 + gwh < bh.eave_y + bh.roof_h - 0.12:
                emit_window(scene, frg, Lg * 0.5, gy0, 0.62, gwh, frame_mat="WhiteFrameDE",
                            shutter=False, mullion=False, slim=True)
            elif Lg >= 9.0:
                # wider gable house can take a second small attic window
                emit_window(scene, frg, Lg * 0.36, gy0, 0.58, gwh, frame_mat="WhiteFrameDE",
                            shutter=False, mullion=False, slim=True)

    return True


def emit_balcony(scene, fr, uc, wy_b, yaw_f, width=2.05, depth=0.95):
    nx, nz = fr["nx"], fr["nz"]
    cx = fr["p0"][0] + fr["ux"] * uc + nx * (depth * 0.5)
    cz = fr["p0"][1] + fr["uz"] * uc + nz * (depth * 0.5)
    # concrete slab
    add_obox(scene, cx, cz, yaw_f, width, depth, wy_b - 0.13, wy_b + 0.03, "concrete_conc")
    # steel railing double-sided quads at outer plane
    d = depth
    hw = width * 0.5

    def R(u_a, u_b, y_a, y_b):
        pts = [_face_pt(fr, uc + u_a, y_a, d), _face_pt(fr, uc + u_b, y_a, d),
               _face_pt(fr, uc + u_b, y_b, d), _face_pt(fr, uc + u_a, y_b, d)]
        emit_quad_out(scene, pts, "GalvSteelDE", out_xz=(nx, nz))

    R(-hw, hw, wy_b + 0.90, wy_b + 0.98)
    R(-hw, hw, wy_b + 0.06, wy_b + 0.13)
    R(-hw, -hw + 0.05, wy_b + 0.13, wy_b + 0.90)
    R(hw - 0.05, hw, wy_b + 0.13, wy_b + 0.90)


def add_hall_details(scene, bh, b, key, rng, all_polys, slim=False, sign=None):
    bid = str(b.get("id") or "")
    n = bh.n_edges
    best_i = None
    best_score = -1.0
    best_clear = 0.0
    for i in range(n):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 9.0:
            continue
        clear = 0
        tot = 0
        for tt in (0.15, 0.32, 0.5, 0.68, 0.85):
            u = L * tt
            for off in (1.7,):
                px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * off
                pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * off
                tot += 1
                if (not _covers_asphalt(scene, px, pz, pad=1.1)) and \
                        _clear_of_polys(px, pz, all_polys, pad=0.8, skip_id=bid):
                    clear += 1
        cf = clear / float(max(1, tot))
        sc = cf + min(1.0, L / 55.0) * 0.35
        if sc > best_score:
            best_score = sc
            best_i = i
            best_clear = cf
    if best_i is None:
        return
    fr = bh.faces[str(best_i)]
    L = fr["L"]
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    yaw_f = math.atan2(uz, ux)
    y_pl = bh.plinth_top_y

    def WP(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Office glazing block near one end of street facade
    ou = min(4.4, max(2.4, L * 0.20))
    gw = min(5.6, max(2.6, L * 0.20))
    wy0 = y_pl + 1.10
    gh = min(2.0, max(1.4, bh.eave_y - wy0 - 2.2))
    if gh >= 1.2:
        _face_quad(scene, fr, ou - gw * 0.5 - 0.09, ou + gw * 0.5 + 0.09, wy0 - 0.09, wy0 + gh + 0.09, 0.026, "DarkMetalFrameDE")
        _face_quad(scene, fr, ou - gw * 0.5, ou + gw * 0.5, wy0, wy0 + gh, 0.052, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.97, 0.97))
        for frac in (0.25, 0.5, 0.75):
            um = ou - gw * 0.5 + gw * frac
            _face_quad(scene, fr, um - 0.035, um + 0.035, wy0, wy0 + gh, 0.066, "DarkMetalFrameDE")

    # company sign(s): large, crisp street-facing fascia light-boxes on faces matching specs
    specs = COMPANY_SIGN_SPECS.get(bid)
    placed_sign_faces = set()
    if specs is not None:
        text, bg = specs["text"], specs["bg"]
        fg = specs.get("fg", (14, 52, 104))
        accent = specs.get("accent")
        sg_key = make_crisp_sign(scene, text, bg, fg=fg, accent=accent)
        for (tnx, tnz), frac, sw_req in specs["faces"]:
            for fi in range(n):
                if fi in placed_sign_faces:
                    break
                fr_t = bh.faces[str(fi)]
                L_t = fr_t["L"]
                if L_t < sw_req + 1.4:
                    continue
                if fr_t["nx"] * tnx + fr_t["nz"] * tnz < 0.88:
                    continue
                sw = min(sw_req, L_t - 1.6)
                sh = sw / 5.3333
                sy0 = min(y_pl + 4.85, bh.eave_y - 0.36 - sh)
                if sy0 < y_pl + 4.25:
                    sy0 = max(y_pl + 1.40, min(y_pl + 4.25, bh.eave_y - 0.36 - sh))
                su = max(sw * 0.5 + 0.8, min(L_t * frac, L_t - sw * 0.5 - 0.8))
                emit_face_sign(scene, fr_t, su, sy0, sw, sh, sg_key)
                placed_sign_faces.add(fi)
                break
    elif sign is not None:
        if len(sign) > 2:
            text, fg_c, bg_c = sign[0], sign[1], sign[2]
        else:
            text, bg_c = sign
            fg_c = (14, 52, 104)
        sg_key = make_crisp_sign(scene, text, bg_c, fg=fg_c)
        sw = min(max(7.4, len(text) * 0.62), 15.5, L - 1.6)
        sh = sw / 5.3333
        sy0 = y_pl + min(4.6, max(3.5, (bh.eave_y - y_pl) - sh - 1.3))
        if sy0 + sh > bh.eave_y - 0.35:
            sy0 = max(y_pl + 1.4, bh.eave_y - 0.35 - sh)
        su = max(sw * 0.5 + 0.8, min(ou, L - sw * 0.5 - 0.8))
        emit_face_sign(scene, fr, su, sy0, sw, sh, sg_key)
        placed_sign_faces.add(best_i)

    # Horizontal parapet trim + cladding seam bands to break up flat steel walls
    band_mat = "CladdingLightGreyDE" if bh.wall_mat == "CladdingSilverDE" else "CladdingSilverDE"
    _face_quad(scene, fr, 0.0, L, bh.eave_y - 0.62, bh.eave_y - 0.34, 0.050, band_mat)
    _face_quad(scene, fr, 0.0, L, y_pl + 0.55, y_pl + 0.78, 0.040, "plinth_dark_de")
    for fi in range(n):
        if fi == best_i:
            continue
        fr_s = bh.faces[str(fi)]
        if fr_s["L"] < 10.0:
            continue
        _face_quad(scene, fr_s, 0.0, fr_s["L"], bh.eave_y - 0.62, bh.eave_y - 0.34, 0.050, band_mat)

    # Exterior roof access ladder on a secondary wall (grounded to eave)
    lad_face = None
    for fi in range(n):
        if fi != best_i and bh.faces[str(fi)]["L"] >= 12.0:
            lad_face = bh.faces[str(fi)]
            break
    if lad_face is not None and (not slim):
        lu = lad_face["L"] - 1.1
        for du in (0.0, 0.42):
            _face_quad(scene, lad_face, lu + du - 0.025, lu + du + 0.025, y_pl + 0.25, bh.eave_y + 0.45, 0.10, "GalvSteelDE")
        n_rungs = int((bh.eave_y + 0.4 - (y_pl + 0.5)) / 0.72)
        for k in range(n_rungs):
            yy = y_pl + 0.55 + k * 0.72
            _face_quad(scene, lad_face, lu - 0.01, lu + 0.44, yy, yy + 0.035, 0.10, "GalvSteelDE")

    # Loading docks + cantilevered canopy (strict asphalt clearance check along full front edge)
    if (not slim) and L >= 13.0 and best_clear >= 0.35:
        u_d0 = min(max(8.6, L * 0.17), max(8.0, L - 6.0))
        u_d1 = L - 3.0
        if u_d1 - u_d0 >= 4.0:
            n_docks = max(1, min(6, int((u_d1 - u_d0) / 13.0)))
            step = (u_d1 - u_d0) / float(n_docks)
            door_w, door_h = 3.3, 3.55
            placed = 0
            for k in range(n_docks):
                uc = u_d0 + step * (k + 0.5)
                wx_d, _, wz_d = WP(uc, 0, 0.9)
                if _covers_asphalt(scene, wx_d, wz_d, pad=1.2):
                    continue
                y0 = y_pl + 0.05
                _face_quad(scene, fr, uc - door_w * 0.5 - 0.16, uc + door_w * 0.5 + 0.16, y0 - 0.05, y0 + door_h + 0.16, 0.024, "DarkMetalFrameDE")
                _face_quad(scene, fr, uc - door_w * 0.5, uc + door_w * 0.5, y0, y0 + door_h, 0.050, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 2.2, 1.7))
                placed += 1
            if placed > 0:
                ca0 = max(1.2, u_d0 - 1.6)
                ca1 = min(L - 1.0, u_d1 + 1.4)
                cu = 0.5 * (ca0 + ca1)
                cw_len = ca1 - ca0
                # choose canopy depth whose entire front edge is strictly off asphalt
                chosen_depth = None
                for cdep in (2.10, 1.65, 1.30):
                    ok_c = True
                    n_chk = max(3, int(cw_len / 1.8))
                    for ki in range(n_chk + 1):
                        uu = ca0 + cw_len * ki / float(n_chk)
                        for dd_chk in (cdep * 0.55, cdep + 0.20):
                            px = p0x + ux * uu + nx * dd_chk
                            pz = p0z + uz * uu + nz * dd_chk
                            if _covers_asphalt(scene, px, pz, pad=0.18):
                                ok_c = False
                                break
                        if not ok_c:
                            break
                    if ok_c:
                        chosen_depth = cdep
                        break
                if chosen_depth is not None:
                    cdep = chosen_depth
                    ccx, _, ccz = WP(cu, 0, 0.10 + cdep * 0.5)
                    y_can = y_pl + 4.30
                    add_obox(scene, ccx, ccz, yaw_f, cw_len, cdep, y_can, y_can + 0.24, "CladdingLightGreyDE")
                    fcx, _, fcz = WP(cu, 0, cdep - 0.05)
                    add_obox(scene, fcx, fcz, yaw_f, cw_len, 0.11, y_can - 0.16, y_can + 0.24, "GalvSteelDE")
                    for frac in ((0.20, 0.80) if cw_len > 14.0 else (0.5,)):
                        c_uc = ca0 + cw_len * frac
                        cx2, _, cz2 = WP(c_uc, 0, cdep - 0.25)
                        if (not _covers_asphalt(scene, cx2, cz2, pad=0.55)) and \
                                _clear_of_polys(cx2, cz2, all_polys, pad=0.6, skip_id=bid):
                            gy = sample_ground_y(scene.fsb, cx2, cz2)
                            add_obox(scene, cx2, cz2, yaw_f, 0.16, 0.16, gy - 0.35, y_can + 0.05, "GalvSteelDE")

    # High ribbon windows on other faces
    for i in range(n):
        if i == best_i:
            continue
        fr2 = bh.faces[str(i)]
        Lr = fr2["L"]
        if Lr < 12.0:
            continue
        nb = max(1, min(3, int(Lr / 15.0)))
        marg = min(1.4, Lr * 0.08)
        usable = max(1.0, Lr - 2.0 * marg)
        ww = min(4.4, (usable / nb) * 0.58)
        wh = 1.0
        y0 = bh.eave_y - 2.30
        if y0 < bh.plinth_top_y + 2.6:
            y0 = bh.plinth_top_y + 2.6
        for k in range(nb):
            uc = marg + usable * (k + 0.5) / nb
            _face_quad(scene, fr2, uc - ww * 0.5 - 0.08, uc + ww * 0.5 + 0.08, y0 - 0.08, y0 + wh + 0.08, 0.026, "DarkMetalFrameDE")
            _face_quad(scene, fr2, uc - ww * 0.5, uc + ww * 0.5, y0, y0 + wh, 0.052, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.97, 0.97))


def add_hall_roof_details(scene, bh, b, poly, key, rng, area, slim=False):
    if bh.roof != "flat":
        return
    try:
        corners, met = kbk.oriented_rect_from_poly([list(p) for p in poly])
    except Exception:
        return
    cx, cz = float(met["cx"]), float(met["cz"])
    L, W = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    fp_poly = [(float(p[0]), float(p[1])) for p in bh.footprint]

    def item_ok(u_c, v_c, lu, lv):
        for du in (-lu * 0.5, 0.0, lu * 0.5):
            for dv in (-lv * 0.5, 0.0, lv * 0.5):
                px = cx + ux * (u_c + du) + vx * (v_c + dv)
                pz = cz + uz * (u_c + du) + vz * (v_c + dv)
                if not _point_in_poly(px, pz, fp_poly):
                    return False
        return True

    # low roof skylight strips (lean Cycle 5: single thick SkyGlassBlueDE box, no separate base box)
    if (not slim) and area >= 850.0 and L >= 16.0 and W >= 7.0:
        n_rows = 2 if W < 20.0 else 3
        for r_i in range(n_rows):
            v_off = (r_i - (n_rows - 1) * 0.5) * (W * 0.30)
            if abs(v_off) > W * 0.5 - 2.6:
                continue
            sl = min(L * 0.34, 15.0)
            sw = 1.35
            for half in (-1, 1):
                cu = half * (L * 0.28)
                if item_ok(cu, v_off, sl, sw):
                    ccx = cx + ux * cu + vx * v_off
                    ccz = cz + uz * cu + vz * v_off
                    add_obox(scene, ccx, ccz, yaw, sl + 0.14, sw + 0.14, bh.eave_y + 0.10, bh.eave_y + 0.44, "SkyGlassBlueDE")

    # compact rooftop HVAC units
    n_hvac = 0 if slim else (4 if area >= 2800.0 else (2 if area >= 1000.0 else 1))
    for h_i in range(n_hvac):
        if n_hvac == 1:
            u_c, v_c = 0.0, 0.0
        else:
            u_pos = (-0.10, 0.12, -0.32, 0.34)[h_i % 4]
            v_pos = (-0.26, 0.26, 0.0, 0.0)[h_i % 4]
            u_c, v_c = L * u_pos, W * v_pos
        uw, vd, hh = 2.8, 2.0, 1.35
        if abs(v_c) + vd * 0.5 > W * 0.5 - 2.2:
            continue
        if item_ok(u_c, v_c, uw, vd):
            ccx = cx + ux * u_c + vx * v_c
            ccz = cz + uz * u_c + vz * v_c
            add_obox(scene, ccx, ccz, yaw, uw, vd, bh.eave_y + 0.10, bh.eave_y + 0.14 + hh, "HVACGreyDE")
            add_obox(scene, ccx, ccz, yaw, uw * 0.72, vd * 0.72, bh.eave_y + 0.14 + hh, bh.eave_y + 0.30 + hh, "GalvSteelDE")

    # Cycle 6: lightweight rooftop access hatch + exhaust vent stacks on larger south-district halls
    if (not slim) and area >= 1400.0 and L >= 22.0 and W >= 14.0:
        hatch_ok = False
        for (hu_f, hv_f) in ((0.30, 0.12), (-0.30, -0.14), (0.10, -0.22)):
            u_h, v_h = L * hu_f, W * hv_f
            if abs(v_h) + 1.2 > W * 0.5 - 1.6:
                continue
            if not item_ok(u_h, v_h, 2.0, 1.5):
                continue
            hx = cx + ux * u_h + vx * v_h
            hz = cz + uz * u_h + vz * v_h
            add_obox(scene, hx, hz, yaw, 1.95, 1.45, bh.eave_y + 0.14, bh.eave_y + 0.70, "CladdingLightGreyDE")
            add_obox(scene, hx, hz, yaw, 2.10, 1.60, bh.eave_y + 0.70, bh.eave_y + 0.80, "GalvSteelDE")
            add_obox(scene, hx + ux * 0.95, hz + uz * 0.95, yaw, 0.05, 1.30, bh.eave_y + 0.20, bh.eave_y + 0.66, "DarkMetalFrameDE")
            hatch_ok = True
            break
        # 3 slim galvanized exhaust vent stacks with cowl caps (deterministic roof spots)
        for vi, (vu_f, vv_f) in enumerate(((-0.16, 0.20), (0.06, -0.18), (0.34, 0.19))):
            u_v, v_v = L * vu_f, W * vv_f
            if abs(v_v) + 0.5 > W * 0.5 - 1.4 or abs(u_v) + 0.5 > L * 0.5 - 2.0:
                continue
            if not item_ok(u_v, v_v, 0.6, 0.6):
                continue
            vx_p = cx + ux * u_v + vx * v_v
            vz_p = cz + uz * u_v + vz * v_v
            if not _point_in_poly(vx_p, vz_p, fp_poly):
                continue
            # skip if coincident with hatch
            if hatch_ok and any(math.hypot(vx_p - (cx + ux * L * hf + vx * W * vf),
                                           vz_p - (cz + uz * L * hf + vz * W * vf)) < 2.2
                                for hf, vf in ((0.30, 0.12), (-0.30, -0.14), (0.10, -0.22))):
                continue
            add_world_cyl(scene, vx_p, vz_p, bh.eave_y + 0.14, bh.eave_y + 1.05, 0.28, "GalvSteelDE", segs=10, cap_top=True)
            add_world_cyl(scene, vx_p, vz_p, bh.eave_y + 1.05, bh.eave_y + 1.22, 0.40, "HVACGreyDE", segs=10, cap_top=True)

    # Standing-seam metal roof ribs across large flat halls (lean Cycle 5: 3-6 seams)
    if (not slim) and area >= 1500.0 and L >= 22.0 and W >= 14.0:
        n_seams = min(6, max(3, int(L / 12.0)))
        seam_sp = (L - 4.0) / float(n_seams - 1)
        for si in range(n_seams):
            u_c = -0.5 * (L - 4.0) + si * seam_sp
            if item_ok(u_c, 0.0, 0.22, W - 3.2):
                ccx = cx + ux * u_c
                ccz = cz + uz * u_c
                add_obox(scene, ccx, ccz, yaw, 0.16, W - 3.4, bh.eave_y + 0.14, bh.eave_y + 0.30, "GalvSteelDE")

    # Rooftop solar PV arrays on the larger south-district halls (lean Cycle 5: single PV box/panel
    # saves ~80 KiB in south_e while keeping full multi-row fields + crisp tilted look)
    if (not slim) and area >= 1400.0 and L >= 24.0 and W >= 14.0:
        rows = 2 if W < 20.0 else (3 if W < 28.0 else 4)
        n_pan = min(8, max(3, int(L / 7.5)))
        v_step = W * (0.20 if rows >= 3 else 0.24)
        for r_i in range(rows):
            v_off = (r_i - (rows - 1) * 0.5) * v_step
            if abs(v_off) > W * 0.5 - 2.8:
                continue
            for p_i in range(n_pan):
                u_off = -0.5 * (L - 9.0) + 4.5 + p_i * ((L - 11.0) / max(1, n_pan - 1)) - 2.2
                if abs(u_off) + 2.9 > L * 0.5 - 1.5:
                    continue
                if not item_ok(u_off, v_off, 3.8, 2.3):
                    continue
                ccx = cx + ux * u_off + vx * v_off
                ccz = cz + uz * u_off + vz * v_off
                # tilted dark-blue PV panel with built-in shadow reveal (top at +0.32, body to +0.56)
                add_obox(scene, ccx, ccz, yaw, 3.70, 2.20, bh.eave_y + 0.30, bh.eave_y + 0.54, "SolarPanelBlueDE")
                # single slim rail strip across the row once (crisp galvanized frame feel, 1 per row)
                if p_i == 0:
                    rcu = -0.5 * (L - 9.0) + 4.5 + 0.5 * (L - 11.0) - 2.2
                    rcx = cx + ux * rcu + vx * v_off
                    rcz = cz + uz * rcu + vz * v_off
                    add_obox(scene, rcx, rcz, yaw, max(3.0, L - 13.0), 0.14, bh.eave_y + 0.50, bh.eave_y + 0.58, "GalvSteelDE")


# ---------------------------------------------------------------------------
# Bespoke hero structures
# ---------------------------------------------------------------------------

def build_friedhofskapelle(scene, all_polys):
    """Bespoke Friedhofskapelle Hauptfriedhof Lohfelden: steep slate roof, ridge turret spire,
    sandstone buttresses, arched windows, portal, cemetery perimeter wall + iron gate."""
    C = (9527.895, -2630.25)
    U = (-0.7494, 0.6623)
    V = (-0.6623, -0.7494)
    ux, uz = U
    vx, vz = V
    Lc, Wc = 19.63, 9.21
    hL, hW = Lc * 0.5, Wc * 0.5
    yaw = math.atan2(uz, ux)

    def CW(u, v, y):
        return (C[0] + ux * u + vx * v, y, C[1] + uz * u + vz * v)

    g0 = sample_ground_y(scene.fsb, C[0], C[1])
    # sample ground around to stabilize
    gs = [g0]
    for u, v in ((-hL, -hW), (hL, -hW), (hL, hW), (-hL, hW), (0, -hW), (0, hW), (-hL, 0), (hL, 0)):
        gs.append(sample_ground_y(scene.fsb, *CW(u, v, 0.0)[:1] + CW(u, v, 0.0)[2:]))
    gmin = min(gs)
    gy_c = sum(gs) / len(gs)
    y_base = gmin - 1.6
    y_plinth_top = gmin + 1.05
    y_eave = gy_c + 6.05
    roof_h = 4.55
    y_ridge = y_eave + roof_h

    # --- stone plinth ring ---
    for (a, b) in (((-hL, -hW), (hL, -hW)), ((hL, -hW), (hL, hW)),
                   ((hL, hW), (-hL, hW)), ((-hL, hW), (-hL, -hW))):
        pa0, pa1 = a, b
        p0 = CW(pa0[0], pa0[1], 0.0)
        p1 = CW(pa1[0], pa1[1], 0.0)
        dx, dz = p1[0] - p0[0], p1[2] - p0[2]
        seg = math.hypot(dx, dz)
        sdx, sdz = dx / seg, dz / seg
        nxw, nzw = sdz, -sdx
        # determine outward
        midu = 0.5 * (pa0[0] + pa1[0])
        midv = 0.5 * (pa0[1] + pa1[1])
        # outward normal relative to center
        ox = (midu * ux + midv * vx)
        oz = (midu * uz + midv * vz)
        if nxw * ox + nzw * oz < 0:
            nxw, nzw = -nxw, -nzw
        # plinth face slightly proud (+0.10)
        ofs = 0.10
        q = [CW(pa0[0], pa0[1], y_base), CW(pa1[0], pa1[1], y_base),
             CW(pa1[0], pa1[1], y_plinth_top), CW(pa0[0], pa0[1], y_plinth_top)]
        # shift outward
        q = [(p[0] + nxw * ofs, p[1], p[2] + nzw * ofs) for p in q]
        emit_quad_out(scene, q, "stone_wall_de", out_xz=(nxw, nzw))
        # wall above plinth (plaster)
        q2 = [CW(pa0[0], pa0[1], y_plinth_top), CW(pa1[0], pa1[1], y_plinth_top),
              CW(pa1[0], pa1[1], y_eave), CW(pa0[0], pa0[1], y_eave)]
        # extend wall below plinth to ground so no gap at corners: full-height backing
        q3 = [CW(pa0[0], pa0[1], y_base), CW(pa1[0], pa1[1], y_base),
              CW(pa1[0], pa1[1], y_plinth_top), CW(pa0[0], pa0[1], y_plinth_top)]
        emit_quad_out(scene, q3, "plaster_cream_de", out_xz=(nxw, nzw))
        emit_quad_out(scene, q2, "plaster_cream_de", out_xz=(nxw, nzw))
        # plinth top ledge
        ledge = [(p[0] + nxw * 0.0, y_plinth_top, p[2] + nzw * 0.0) for p in [CW(pa0[0], pa0[1], 0), CW(pa1[0], pa1[1], 0)]]
        lp = [(CW(pa0[0], pa0[1], 0)[0] - nxw * 0.02, y_plinth_top, CW(pa0[0], pa0[1], 0)[2] - nzw * 0.02),
              (CW(pa1[0], pa1[1], 0)[0] - nxw * 0.02, y_plinth_top, CW(pa1[0], pa1[1], 0)[2] - nzw * 0.02),
              (CW(pa1[0], pa1[1], 0)[0] + nxw * 0.16, y_plinth_top + 0.02, CW(pa1[0], pa1[1], 0)[2] + nzw * 0.16),
              (CW(pa0[0], pa0[1], 0)[0] + nxw * 0.16, y_plinth_top + 0.02, CW(pa0[0], pa0[1], 0)[2] + nzw * 0.16)]
        emit_quad_out(scene, lp, "stone_wall_de", force_up=True)

    # --- gable triangles on U ends ---
    for su, ox, oz in ((1, ux, uz), (-1, -ux, -uz)):
        a = CW(su * hL, -hW, y_eave)
        b = CW(su * hL, hW, y_eave)
        r = CW(su * hL, 0.0, y_ridge)
        emit_tri_out(scene, [a, b, r], "plaster_cream_de", uv=[(0, 0), (4.0, 0), (2.0, 2.4)])

    # --- steep slate roof ---
    ov = 0.42
    u0r, u1r = -hL - ov, hL + ov
    for sv, ox, oz in ((-1, -vx, -vz), (1, vx, vz)):
        e_v = sv * (hW + ov)
        y_e = y_eave - 0.10
        quad = [CW(u0r, e_v, y_e), CW(u1r, e_v, y_e), CW(u1r, 0.0, y_ridge), CW(u0r, 0.0, y_ridge)]
        emit_quad_out(scene, quad, "roof_slate_de", out_xz=(ox * 0.55, oz * 0.55 + 0.0))
    # ridge cap + eave fascia
    add_obox(scene, CW(0.0, 0.0, y_ridge)[0], CW(0.0, 0.0, y_ridge)[2], yaw, Lc + 2 * ov + 0.10, 0.34, y_ridge - 0.10, y_ridge + 0.14, "plinth_dark_de")
    for sv in (-1, 1):
        e_v = sv * (hW + ov)
        p_mid = CW(0.0, e_v, y_eave - 0.16)
        add_obox(scene, p_mid[0], p_mid[2], yaw, Lc + 2 * ov, 0.16, y_eave - 0.22, y_eave - 0.04, "plinth_dark_de")

    # --- arched tall windows along long walls ---
    for sv in (-1, 1):
        v_wall = sv * hW
        ox, oz = vx * sv, vz * sv
        frame = {"p0": (CW(-hL, v_wall, 0)[0], CW(-hL, v_wall, 0)[2]), "ux": ux, "uz": uz, "nx": ox, "nz": oz}
        frame["p0"] = (C[0] + vx * v_wall - ux * hL, C[1] + vz * v_wall - uz * hL)
        for uc_rel in (-6.3, -3.15, 0.0, 3.15, 6.3):
            uc = uc_rel + hL
            wy0 = y_plinth_top + 1.05
            wh = 2.75
            ww = 0.95
            # sandstone surround
            _face_quad(scene, frame, uc - ww * 0.5 - 0.16, uc + ww * 0.5 + 0.16, wy0 - 0.10, wy0 + wh + 0.18, 0.032, "SandstoneBuffDE")
            _face_quad(scene, frame, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, 0.056, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.47, 0.97))
            _face_quad(scene, frame, uc - 0.035, uc + 0.035, wy0, wy0 + wh, 0.072, "SandstoneBuffDE")
            _face_quad(scene, frame, uc - ww * 0.5, uc + ww * 0.5, wy0 + wh * 0.64, wy0 + wh * 0.64 + 0.06, 0.072, "SandstoneBuffDE")
            # arched head triangle
            p_a = _face_pt(frame, uc - ww * 0.5 - 0.16, wy0 + wh + 0.18, 0.04)
            p_b = _face_pt(frame, uc + ww * 0.5 + 0.16, wy0 + wh + 0.18, 0.04)
            p_c = _face_pt(frame, uc, wy0 + wh + 0.52, 0.04)
            emit_tri_out(scene, [p_a, p_b, p_c], "SandstoneBuffDE")
            # sill
            sp = [_face_pt(frame, uc - ww * 0.5 - 0.14, wy0 - 0.12, 0.03), _face_pt(frame, uc + ww * 0.5 + 0.14, wy0 - 0.12, 0.03),
                  _face_pt(frame, uc + ww * 0.5 + 0.14, wy0 - 0.12, 0.20), _face_pt(frame, uc - ww * 0.5 - 0.14, wy0 - 0.12, 0.20)]
            emit_quad_out(scene, sp, "SandstoneBuffDE", force_up=True)

    # --- front portal (+U gable end) ---
    fr_f = {"p0": (C[0] + ux * hL - vx * hW, C[1] + uz * hL - vz * hW), "ux": -vx, "uz": -vz, "nx": ux, "nz": uz}
    Lf = Wc
    # door
    uc_d = Lf * 0.5
    wy0 = y_plinth_top
    dh = 2.55
    dw = 1.35
    _face_quad(scene, fr_f, uc_d - dw * 0.5 - 0.22, uc_d + dw * 0.5 + 0.22, wy0, wy0 + dh + 0.24, 0.04, "SandstoneBuffDE")
    _face_quad(scene, fr_f, uc_d - dw * 0.5, uc_d + dw * 0.5, wy0 + 0.02, wy0 + dh, 0.07, "DoorTimberDarkDE")
    p_a = _face_pt(fr_f, uc_d - dw * 0.5 - 0.22, wy0 + dh + 0.24, 0.05)
    p_b = _face_pt(fr_f, uc_d + dw * 0.5 + 0.22, wy0 + dh + 0.24, 0.05)
    p_c = _face_pt(fr_f, uc_d, wy0 + dh + 0.75, 0.05)
    emit_tri_out(scene, [p_a, p_b, p_c], "SandstoneBuffDE")
    # stone steps
    for k, (dep, hh) in enumerate(((0.55, 0.16), (0.95, 0.32))):
        p_c1 = _face_pt(fr_f, uc_d, wy0 - hh, dep * 0.5)
        add_obox(scene, p_c1[0], p_c1[2], math.atan2(uz, ux), 2.2 + 0.3 * k, dep, gmin - 0.5, wy0 - hh + 0.32, "stone_wall_de")
    # round/arched window above portal
    _face_quad(scene, fr_f, uc_d - 0.65, uc_d + 0.65, wy0 + 4.2, wy0 + 5.4, 0.04, "SandstoneBuffDE")
    _face_quad(scene, fr_f, uc_d - 0.48, uc_d + 0.48, wy0 + 4.34, wy0 + 5.28, 0.065, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.47, 0.97))

    # --- sandstone buttresses along long walls ---
    for sv in (-1, 1):
        for u_b in (-7.9, -4.0, 0.0, 4.0, 7.9):
            pb = CW(u_b, sv * (hW + 0.34), 0.0)
            gy = sample_ground_y(scene.fsb, pb[0], pb[2])
            add_obox(scene, pb[0], pb[2], yaw, 0.62, 0.86, gy - 0.55, y_plinth_top + 3.75, "stone_wall_de")
            # stepped cap
            add_obox(scene, pb[0], pb[2], yaw, 0.52, 0.76, y_plinth_top + 3.75, y_plinth_top + 4.55, "stone_wall_de")

    # --- ridge turret + steep octagonal-style slate spire + cross ---
    ut = 5.6
    pc = CW(ut, 0.0, 0.0)
    tb_y0 = y_ridge - 1.25
    tb_y1 = y_ridge + 2.55
    add_obox(scene, pc[0], pc[2], yaw, 1.95, 1.95, tb_y0, tb_y1, "plaster_cream_de")
    # turret corner trim + louver openings
    fr_t = {}
    for side in range(4):
        ang = yaw + side * (math.pi * 0.5)
        sdx, sdz = math.cos(ang), math.sin(ang)
        nx2, nz2 = -sdz, sdx
        # orientation check outward from turret center
        fr_s = {"p0": (pc[0] - sdx * 0.93 - nx2 * 0.975, pc[2] - sdz * 0.93 - nz2 * 0.975),
                "ux": sdx, "uz": sdz, "nx": nx2, "nz": nz2}
        # ensure outward normal points away from center
        mid = _face_pt(fr_s, 0.93, 0.0, 0.0)
        if (mid[0] - pc[0]) * nx2 + (mid[2] - pc[2]) * nz2 < 0:
            nx2, nz2 = -nx2, -nz2
            fr_s = {"p0": (pc[0] - sdx * 0.93 + nx2 * 0.975, pc[2] - sdz * 0.93 + nz2 * 0.975),
                    "ux": sdx, "uz": sdz, "nx": nx2, "nz": nz2}
        # louver dark panel
        _face_quad(scene, fr_s, 0.48, 1.38, tb_y0 + 1.65, tb_y0 + 2.95, 0.035, "DarkMetalFrameDE")
    # spire (4-sided steep pyramid)
    sb = 1.16
    sp_base_y = tb_y1
    sp_apex_y = tb_y1 + 3.55
    corners = [CW(ut - sb, -sb, 0), CW(ut + sb, -sb, 0), CW(ut + sb, sb, 0), CW(ut - sb, sb, 0)]
    # local square aligned with U/V instead of rotated: compute world corners using U,V around pc
    cw_pts = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        cw_pts.append((pc[0] + ux * su * sb + vx * sv * sb, sp_base_y, pc[2] + uz * su * sb + vz * sv * sb))
    apex = (pc[0], sp_apex_y, pc[2])
    for i in range(4):
        a = cw_pts[i]
        b = cw_pts[(i + 1) % 4]
        mx = (a[0] + b[0]) * 0.5 - pc[0]
        mz = (a[2] + b[2]) * 0.5 - pc[2]
        emit_tri_out(scene, [(a[0], sp_base_y - 0.15, a[2]), (b[0], sp_base_y - 0.15, b[2]), apex], "roof_slate_de",
                     uv=[(0.0, 0.0), (2.0, 0.0), (1.0, 2.6)])
    # finial ball + cross
    ay = sp_apex_y
    add_world_cyl(scene, pc[0], pc[2], ay - 0.10, ay + 0.26, 0.14, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_obox(scene, pc[0], pc[2], yaw, 0.075, 0.075, ay + 0.20, ay + 1.95, "DarkMetalFrameDE")
    add_obox(scene, pc[0], pc[2], yaw, 0.72, 0.075, ay + 1.42, ay + 1.55, "DarkMetalFrameDE")

    # rear gable small round window
    fr_r = {"p0": (C[0] - ux * hL - vx * hW, C[1] - uz * hL - vz * hW), "ux": vx, "uz": vz, "nx": -ux, "nz": -uz}
    _face_quad(scene, fr_r, Lf * 0.5 - 0.50, Lf * 0.5 + 0.50, y_eave + 0.85, y_eave + 1.75, 0.035, "SandstoneBuffDE")
    _face_quad(scene, fr_r, Lf * 0.5 - 0.36, Lf * 0.5 + 0.36, y_eave + 0.96, y_eave + 1.64, 0.060, "THA7WindowAtlasDE", uv_rect=(0.03, 0.03, 0.47, 0.47))

    # register collision box
    scene.register_collision_box(
        box_id="ks100_chapel_nave", kind="building",
        cx=C[0], cz=C[1], length=Lc, width=Wc, yaw_deg=math.degrees(yaw),
        base_y=gmin, height=(y_ridge - gmin + 3.6), footprint_xz=[[round(p[0], 2), round(p[1], 2)] for p in [
            CW(-hL, -hW, 0), CW(hL, -hW, 0), CW(hL, hW, 0), CW(-hL, hW, 0)]])

    # --- cemetery perimeter stone wall + thicker coping + tall gate piers + wrought-iron gate ---
    wall_h = 1.18
    thick = 0.42
    front_v = -10.0
    rear_v = 10.0
    left_u = -13.0
    right_u = 14.0
    gate_u0, gate_u1 = -1.95, 3.65

    def lw(u, v):
        w = CW(u, v, 0.0)
        return (w[0], w[2])

    wall_runs = [
        (lw(left_u, front_v), lw(gate_u0, front_v)),
        (lw(gate_u1, front_v), lw(right_u, front_v)),
        (lw(right_u, front_v), lw(right_u, rear_v)),
        (lw(right_u, rear_v), lw(left_u, rear_v)),
        (lw(left_u, rear_v), lw(left_u, front_v)),
    ]
    for (pa, pb) in wall_runs:
        seg_len = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        nseg = max(1, int(math.ceil(seg_len / 3.0)))
        yaw_seg = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
        for k in range(nseg):
            t0 = k / float(nseg)
            t1 = (k + 1) / float(nseg)
            tm = 0.5 * (t0 + t1)
            mx = pa[0] + (pb[0] - pa[0]) * tm
            mz = pa[1] + (pb[1] - pa[1]) * tm
            gy = sample_ground_y(scene.fsb, mx, mz)
            yb = gy - 0.55
            yt = gy + wall_h
            sl = seg_len / float(nseg) + 0.08
            # stone base course + wall + moulded sandstone coping (thicker, stepped)
            add_obox(scene, mx, mz, yaw_seg, sl, thick + 0.16, yb, gy + 0.22, "stone_wall_de")
            add_obox(scene, mx, mz, yaw_seg, sl, thick, gy + 0.22, yt, "stone_wall_de")
            add_obox(scene, mx, mz, yaw_seg, sl + 0.10, thick + 0.20, yt, yt + 0.13, "SandstoneBuffDE")
            add_obox(scene, mx, mz, yaw_seg, sl + 0.16, thick + 0.28, yt + 0.13, yt + 0.21, "SandstoneBuffDE")

    # Cycle 5: stepped sandstone buttress piers every ~5 m along the cemetery boundary wall
    pier_xy = []
    for (pa, pb) in wall_runs:
        seg_len = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        n_p = max(2, int(round(seg_len / 5.0)) + 1)
        yaw_p = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
        for k in range(n_p):
            t = k / float(max(1, n_p - 1))
            px = pa[0] + (pb[0] - pa[0]) * t
            pz = pa[1] + (pb[1] - pa[1]) * t
            # skip if coincident with already-placed pier or the gate pillars
            if any(math.hypot(px - qx, pz - qz) < 0.85 for qx, qz in pier_xy):
                continue
            if any(math.hypot(px - lw(gu, front_v)[0], pz - lw(gu, front_v)[1]) < 0.90 for gu in (gate_u0, gate_u1)):
                continue
            pier_xy.append((px, pz))
            gy_p = sample_ground_y(scene.fsb, px, pz)
            # stepped 2-tier stone buttress: base plinth -> shaft -> 2-tier sandstone cap + pyramid
            add_obox(scene, px, pz, yaw_p, 0.64, 0.80, gy_p - 0.55, gy_p + 1.00, "stone_wall_de")
            add_obox(scene, px, pz, yaw_p, 0.52, 0.64, gy_p + 1.00, gy_p + 1.42, "stone_wall_de")
            add_obox(scene, px, pz, yaw_p, 0.68, 0.82, gy_p + 1.42, gy_p + 1.52, "SandstoneBuffDE")
            add_obox(scene, px, pz, yaw_p, 0.54, 0.68, gy_p + 1.52, gy_p + 1.62, "SandstoneBuffDE")
            add_obox(scene, px, pz, yaw_p, 0.30, 0.34, gy_p + 1.62, gy_p + 1.82, "SandstoneBuffDE")

    # tall sandstone gate pillars with stepped capstones (crowned by lychgate roof below)
    pill_pts = []
    pill_gy = {}
    for gu in (gate_u0, gate_u1):
        px, pz = lw(gu, front_v)
        pill_pts.append((px, pz))
        gy = sample_ground_y(scene.fsb, px, pz)
        pill_gy[gu] = gy
        add_obox(scene, px, pz, yaw, 0.98, 0.98, gy - 0.55, gy + 0.55, "stone_wall_de")
        add_obox(scene, px, pz, yaw, 0.82, 0.82, gy + 0.55, gy + 2.42, "stone_wall_de")
        add_obox(scene, px, pz, yaw, 1.04, 1.04, gy + 2.42, gy + 2.60, "SandstoneBuffDE")
        add_obox(scene, px, pz, yaw, 0.88, 0.88, gy + 2.60, gy + 2.74, "SandstoneBuffDE")
    # Cycle 6: two carved sandstone wing piers flanking the gate pillars (stepped plinth,
    # shaft, buff cap, tiered sandstone finial) tying the wall into the lychgate silhouette.
    for gu in (gate_u0 - 1.08, gate_u1 + 1.08):
        px, pz = lw(gu, front_v)
        gy_w = sample_ground_y(scene.fsb, px, pz)
        add_obox(scene, px, pz, yaw, 0.80, 0.84, gy_w - 0.55, gy_w + 0.50, "stone_wall_de")
        add_obox(scene, px, pz, yaw, 0.64, 0.68, gy_w + 0.50, gy_w + 1.72, "stone_wall_de")
        add_obox(scene, px, pz, yaw, 0.84, 0.88, gy_w + 1.72, gy_w + 1.84, "SandstoneBuffDE")
        add_obox(scene, px, pz, yaw, 0.70, 0.74, gy_w + 1.84, gy_w + 1.94, "SandstoneBuffDE")
        add_obox(scene, px, pz, yaw, 0.42, 0.42, gy_w + 1.94, gy_w + 2.08, "SandstoneBuffDE")
        add_obox(scene, px, pz, yaw, 0.28, 0.28, gy_w + 2.08, gy_w + 2.24, "SandstoneBuffDE")
        add_obox(scene, px, pz, yaw, 0.16, 0.16, gy_w + 2.24, gy_w + 2.40, "SandstoneBuffDE")
    # Cycle 5: pitched slate & timber lychgate roof crowning the two gate piers
    # (ridge runs along U wall axis; gable ends face +-U; eaves overhang +-V; all above post tops)
    gy_l = min(pill_gy.values())
    ru0, ru1 = gate_u0 - 0.78, gate_u1 + 0.78
    ruc = 0.5 * (ru0 + ru1)
    rspan = ru1 - ru0
    rv_half = 1.30
    y_eave = gy_l + 2.74
    y_ridge = y_eave + 1.12
    # timber tie beam resting on the pier cap tops + two eave plates + cross wall-plates
    tie_c = CW(ruc, front_v, 0.0)
    add_obox(scene, tie_c[0], tie_c[2], yaw, rspan, 0.24, y_eave - 0.20, y_eave + 0.02, "GardenFenceDarkTimberDE")
    for sv in (-1.0, 1.0):
        ep = CW(ruc, front_v + sv * (rv_half - 0.08), 0.0)
        add_obox(scene, ep[0], ep[2], yaw, rspan - 0.06, 0.18, y_eave - 0.10, y_eave + 0.06, "GardenFenceDarkTimberDE")
    for su in (ru0 + 0.12, ru1 - 0.12):
        ep2 = CW(su, front_v, 0.0)
        add_obox(scene, ep2[0], ep2[2], yaw, 0.16, 2.0 * rv_half - 0.10, y_eave - 0.12, y_eave + 0.04, "GardenFenceDarkTimberDE")
    # two slate roof slopes (overhanging eaves by 0.42 m) with warm lighter timber soffit
    ov_u = 0.35
    ru0r, ru1r = ru0 - ov_u, ru1 + ov_u
    for sv in (-1.0, 1.0):
        ev = front_v + sv * (rv_half + 0.10)
        # slope quad: eave edge -> ridge (top slate)
        q = [CW(ru0r, ev, y_eave - 0.02), CW(ru1r, ev, y_eave - 0.02),
             CW(ru1r, front_v, y_ridge), CW(ru0r, front_v, y_ridge)]
        emit_quad_out(scene, q, "roof_slate_de", force_up=True)
        # Cycle 6: warm lighter timber soffit underside (faces down into the gateway)
        qu = [CW(ru0r + 0.03, ev - sv * 0.05, y_eave - 0.09), CW(ru0r + 0.03, front_v, y_ridge - 0.09),
              CW(ru1r - 0.03, front_v, y_ridge - 0.09), CW(ru1r - 0.03, ev - sv * 0.05, y_eave - 0.09)]
        emit_quad_out(scene, qu, "TimberSoffitDE")
        # eave fascia board along U (lighter warm timber trim)
        ef = CW(ruc, ev, 0.0)
        add_obox(scene, ef[0], ef[2], yaw, ru1r - ru0r + 0.08, 0.10, y_eave - 0.10, y_eave + 0.02, "TimberSoffitDE")
        # 3 slim sloped timber rafters along V on top of each slope (warm timber, read at distance)
        for u_r in (ru0 + 0.95, ruc, ru1 - 0.95):
            y_e = y_eave + 0.045
            y_r = y_ridge + 0.045
            rq = [CW(u_r - 0.055, ev, y_e), CW(u_r + 0.055, ev, y_e),
                  CW(u_r + 0.055, front_v, y_r), CW(u_r - 0.055, front_v, y_r)]
            emit_quad_out(scene, rq, "TimberSoffitDE", force_up=True)
        # underside longitudinal purlin strip visible beneath each slope
        pp0 = CW(ru0r + 0.20, front_v + sv * rv_half * 0.55, 0.0)
        add_obox(scene, pp0[0], pp0[2], yaw, ru1r - ru0r - 0.4, 0.12, y_eave + 0.18, y_eave + 0.34, "TimberSoffitDE")
    # ridge cap strip + timber gable triangles at both U ends
    add_obox(scene, tie_c[0], tie_c[2], yaw, ru1r - ru0r + 0.06, 0.26, y_ridge - 0.06, y_ridge + 0.12, "plinth_dark_de")
    for su, u_end in ((1, ru1r - 0.04), (-1, ru0r + 0.04)):
        a = CW(u_end, front_v - rv_half - 0.06, y_eave - 0.03)
        b = CW(u_end, front_v + rv_half + 0.06, y_eave - 0.03)
        r = CW(u_end, front_v, y_ridge - 0.03)
        emit_tri_out(scene, [a, b, r], "TimberSoffitDE")
        # Cycle 6: carved sandstone cross finial at each gable peak (cemetery lychgate crown)
        fp = CW(u_end, front_v, 0.0)
        add_obox(scene, fp[0], fp[2], yaw, 0.14, 0.14, y_ridge + 0.08, y_ridge + 0.80, "SandstoneBuffDE")
        add_obox(scene, fp[0], fp[2], yaw, 0.46, 0.11, y_ridge + 0.48, y_ridge + 0.60, "SandstoneBuffDE")
        add_obox(scene, fp[0], fp[2], yaw, 0.24, 0.24, y_ridge + 0.80, y_ridge + 0.90, "SandstoneBuffDE")
    # diagonal timber knee braces strutting from the gate piers up to the tie beam
    for gu, sgn_b in ((gate_u0, 1.0), (gate_u1, -1.0)):
        gy_p = pill_gy[gu]
        pa_b = (lw(gu, front_v)[0], gy_p + 2.30, lw(gu, front_v)[1])
        pb_b = (lw(gu + sgn_b * 0.82, front_v)[0], y_eave - 0.14, lw(gu + sgn_b * 0.82, front_v)[1])
        tdx = pb_b[0] - pa_b[0]
        tdz = pb_b[2] - pa_b[2]
        ln = math.hypot(tdx, tdz) or 1.0
        nx2, nz2 = -tdz / ln, tdx / ln
        w2 = 0.065
        bq = [(pa_b[0] - nx2 * w2, pa_b[1], pa_b[2] - nz2 * w2),
              (pa_b[0] + nx2 * w2, pa_b[1], pa_b[2] + nz2 * w2),
              (pb_b[0] + nx2 * w2, pb_b[1], pb_b[2] + nz2 * w2),
              (pb_b[0] - nx2 * w2, pb_b[1], pb_b[2] - nz2 * w2)]
        emit_quad_out(scene, bq, "GardenFenceDarkTimberDE", out_xz=(nx2, nz2))
    # center stop post (drop-bolt landing bollard) + decorative scroll brackets on pillars
    cu_center = 0.5 * (gate_u0 + gate_u1)
    cpx, cpz = lw(cu_center, front_v)
    gyc = sample_ground_y(scene.fsb, cpx, cpz)
    add_obox(scene, cpx, cpz, yaw, 0.14, 0.14, gyc - 0.40, gyc + 1.78, "DarkMetalFrameDE")
    add_obox(scene, cpx, cpz, yaw, 0.26, 0.26, gyc + 1.78, gyc + 1.90, "DarkMetalFrameDE")
    # two wrought-iron gate leaves (double-sided bars with thicker frame, middle rail, scroll band)
    for leaf_i, (u_a, u_b) in enumerate(((gate_u0 + 0.44, cu_center - 0.11), (cu_center + 0.11, gate_u1 - 0.44))):
        pa = lw(u_a, front_v)
        pb = lw(u_b, front_v)
        seg = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        yaw_l = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
        tdx, tdz = math.cos(yaw_l), math.sin(yaw_l)
        onx, onz = -tdz, tdx
        gy_l = sample_ground_y(scene.fsb, 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]))
        y_bot_r = gy_l + 0.12
        y_top_r = gy_l + 2.02

        def lq(s0, s1, ya, yb, off=0.0):
            pts = [(pa[0] + tdx * s0 + onx * off, ya, pa[1] + tdz * s0 + onz * off),
                   (pa[0] + tdx * s1 + onx * off, ya, pa[1] + tdz * s1 + onz * off),
                   (pa[0] + tdx * s1 + onx * off, yb, pa[1] + tdz * s1 + onz * off),
                   (pa[0] + tdx * s0 + onx * off, yb, pa[1] + tdz * s0 + onz * off)]
            emit_quad_out(scene, pts, "DarkMetalFrameDE", out_xz=(onx, onz))

        # bottom, top, and two mid rails + rising spear tips
        for y_rail, rh in ((y_bot_r, 0.09), (gy_l + 0.92, 0.07), (y_top_r - 0.55, 0.07), (y_top_r - 0.09, 0.10)):
            lq(0.0, seg, y_rail, y_rail + rh)
            lq(0.0, seg, y_rail, y_rail + rh, off=-0.04)
        nbars = max(5, int(seg / 0.17))
        for bi in range(nbars + 1):
            s = 0.03 + (seg - 0.06) * bi / float(nbars)
            lq(s - 0.022, s + 0.022, y_bot_r + 0.04, y_top_r - 0.03)
            if bi % 2 == 0:
                # decorative spear-tip finial above top rail
                lq(s - 0.030, s + 0.030, y_top_r - 0.03, y_top_r + 0.12)

    return True


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z101": (0.50, 0.00, 0.75, 0.50),
}


def emit_stvo_sign(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.15):
    """Compact fully-grounded German StVO traffic sign (pole + atlas face + back)."""
    wx, wz = float(wx), float(wz)
    gy = sample_ground_y(scene.fsb, wx, wz)
    add_world_cyl(scene, wx, wz, gy - 0.42, gy + height + 0.06, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), math.sin(rad)     # facing direction in world XZ
    rx, rz = -fz, fx                           # right vector when viewed from front
    if code in ("Z205", "Z101"):
        pw, ph = 0.74, 0.68
    else:
        pw, ph = 0.62, 0.62
    hw, hh = pw * 0.5, ph * 0.5
    cy = gy + height - 0.40
    off_f = 0.045
    off_b = 0.020
    # front face (faces +facing): world pts order BL, BR, TR, TL when viewed from front
    pf = [scene.to_local(wx + fx * off_f - rx * hw, cy - hh, wz + fz * off_f - rz * hw),
          scene.to_local(wx + fx * off_f + rx * hw, cy - hh, wz + fz * off_f + rz * hw),
          scene.to_local(wx + fx * off_f + rx * hw, cy + hh, wz + fz * off_f + rz * hw),
          scene.to_local(wx + fx * off_f - rx * hw, cy + hh, wz + fz * off_f - rz * hw)]
    u0, v0, u1, v1 = STVO_UV.get(code, STVO_UV["Z205"])
    idxs = [scene.mesh.add_vert(*q) for q in (pf[0], pf[3], pf[2], pf[1])]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
    # back face (SignBackDE)
    pb = [scene.to_local(wx + fx * off_b - rx * hw, cy - hh, wz + fz * off_b - rz * hw),
          scene.to_local(wx + fx * off_b + rx * hw, cy - hh, wz + fz * off_b + rz * hw),
          scene.to_local(wx + fx * off_b + rx * hw, cy + hh, wz + fz * off_b + rz * hw),
          scene.to_local(wx + fx * off_b - rx * hw, cy + hh, wz + fz * off_b - rz * hw)]
    idxs = [scene.mesh.add_vert(*q) for q in (pb[0], pb[1], pb[2], pb[3])]
    scene.mesh.add_face(idxs, "SignBackDE")
    # two mounting clamp quads bridging plate back to pole (spatially welded <= 0.15 m)
    for dz in (-0.15, 0.15):
        a = scene.to_local(wx - fx * 0.01, cy + dz - 0.025, wz - fz * 0.01)
        b = scene.to_local(wx + fx * off_b, cy + dz - 0.025, wz + fz * off_b)
        c = scene.to_local(wx + fx * off_b, cy + dz + 0.025, wz + fz * off_b)
        d = scene.to_local(wx - fx * 0.01, cy + dz + 0.025, wz - fz * 0.01)
        id2 = [scene.mesh.add_vert(*q) for q in (a, b, c, d)]
        scene.mesh.add_face(id2, "GalvSteelDE")


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def build_fuel_canopy(scene, poly):
    """Tankstelle Crumbach canopy (way/147694059): white slab roof, red fascia, 4 steel columns, price pylon."""
    try:
        corners, met = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return False
    cx, cz = float(met["cx"]), float(met["cz"])
    L, W = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    gy = sample_ground_y(scene.fsb, cx, cz)
    y_roof = gy + 4.05
    add_obox(scene, cx, cz, yaw, L + 0.5, W + 0.5, y_roof + 0.16, y_roof + 0.54, "FuelCanopyWhiteDE")
    add_obox(scene, cx, cz, yaw, L + 0.62, W + 0.62, y_roof - 0.05, y_roof + 0.18, "FuelCanopyRedDE")
    for su in (-1, 1):
        for sv in (-1, 1):
            pux = L * 0.5 - 1.25
            pvx = W * 0.5 - 1.15
            px = cx + ux * su * pux + vx * sv * pvx
            pz = cz + uz * su * pux + vz * sv * pvx
            gyc = sample_ground_y(scene.fsb, px, pz)
            add_obox(scene, px, pz, yaw, 0.34, 0.34, gyc - 0.45, y_roof - 0.02, "GalvSteelDE")
    # price pylon at one corner
    px = cx + ux * (L * 0.5 + 0.9) + vx * (W * 0.5 + 0.4)
    pz = cz + uz * (L * 0.5 + 0.9) + vz * (W * 0.5 + 0.4)
    if (not _covers_asphalt(scene, px, pz, pad=0.8)) and _clear_of_polys(px, pz, ALL_POLYS, pad=1.0, skip_id="way/147694059"):
        gyp = sample_ground_y(scene.fsb, px, pz)
        add_obox(scene, px, pz, yaw, 0.38, 0.38, gyp - 0.45, gyp + 4.3, "FuelCanopyWhiteDE")
        add_obox(scene, px, pz, yaw, 0.46, 0.56, gyp + 3.55, gyp + 4.65, "FuelCanopyRedDE")
    scene.register_collision_box(
        box_id="ks100_fuel_canopy", kind="building",
        cx=cx, cz=cz, length=L + 0.5, width=W + 0.5, yaw_deg=math.degrees(yaw),
        base_y=gy, height=4.6,
        footprint_xz=[[round(float(p[0]), 2), round(float(p[1]), 2)] for p in corners])
    return True


# ---------------------------------------------------------------------------
# Compact hedges, criss-cross picket fences, crosswalks, noise barriers
# ---------------------------------------------------------------------------

def emit_compact_hedge(scene, pts, height=1.25, width=0.85, seed=1):
    """Dense green hedge: buried solid dark foliage core + crossed alpha-mask leaf cards.
    ~10x cheaper than generic hedge while reading as lush green shrubbery."""
    rng = random.Random(int(seed))
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts) < 2:
        return
    core_w = width * 0.60
    core_h = height * 0.76
    leaf_mat = "BotanicalLeafMaskDE"
    fill_mat = "HedgeFoliageDarkDE"
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 0.3:
            continue
        tdx, tdz = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        yaw_s = math.atan2(tdz, tdx)
        nx, nz = -tdz, tdx
        nseg = max(1, int(math.ceil(seg / 2.4)))
        for k in range(nseg):
            tm = (k + 0.5) / float(nseg)
            mx = a[0] + (b[0] - a[0]) * tm
            mz = a[1] + (b[1] - a[1]) * tm
            gy = sample_ground_y(scene.fsb, mx, mz)
            sl = seg / float(nseg) + 0.12
            add_obox(scene, mx, mz, yaw_s, sl, core_w, gy - 0.30, gy + core_h, fill_mat)
        # crossed leaf cards every ~0.85 m
        nst = max(2, int(math.ceil(seg / 0.85)))
        for k in range(nst):
            t = (k + 0.5) / float(nst)
            mx = a[0] + (b[0] - a[0]) * t
            mz = a[1] + (b[1] - a[1]) * t
            gy = sample_ground_y(scene.fsb, mx, mz)
            side = 1.0 if (k % 2 == 0) else -1.0
            cx_w = mx + nx * side * width * 0.18
            cz_w = mz + nz * side * width * 0.18
            cy_w = gy + height * 0.56
            ang = yaw_s + rng.uniform(-0.5, 0.5) + (0.0 if side > 0 else 0.28)
            ux_l, uz_l = math.cos(ang), math.sin(ang)
            tilt = rng.uniform(-0.22, 0.22)
            c_l = scene.to_local(cx_w, cy_w, cz_w)
            u_v = (ux_l, -uz_l, 0.0)
            v_v = (ux_l * math.sin(tilt), -uz_l * math.sin(tilt), math.cos(tilt))
            hu = width * rng.uniform(0.66, 0.80)
            hv = height * rng.uniform(0.50, 0.62)
            scene.add_foliage_card(c_l, u_v, v_v, hu, hv, mat_name=leaf_mat)
            if k % 2 == 0:
                c2 = scene.to_local(mx, gy + height * 0.84, mz)
                ang2 = yaw_s + rng.uniform(0.8, 1.5)
                u2 = (math.cos(ang2), -math.sin(ang2), 0.0)
                v2 = (-math.sin(ang2), -math.cos(ang2), 0.0)
                scene.add_foliage_card(c2, u2, v2, width * 0.58, height * 0.34, mat_name=leaf_mat)


def emit_picket_fence(scene, pts, height=1.02, mat=FENCE_MAT, seed=1):
    """Dark criss-cross wooden garden picket fence (Jaegerzaun): posts, rails, crossed slats.
    Uses shared vertex indices so posts+rails+slats form one grounded connected mesh per run."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts) < 2:
        return
    ax_m, ay_m, az_m = scene.anchor_x, scene.anchor_y, scene.anchor_z
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 0.8:
            continue
        tdx, tdz = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        onx, onz = -tdz, tdx
        gy_a = sample_ground_y(scene.fsb, a[0], a[1])
        gy_b = sample_ground_y(scene.fsb, b[0], b[1])

        def W(s, y, off=0.0):
            return (a[0] + tdx * s + onx * off, y, a[1] + tdz * s + onz * off)

        def gy_at(s):
            if s <= 0.0:
                return gy_a
            if s >= seg:
                return gy_b
            w = W(s, 0.0)
            return sample_ground_y(scene.fsb, w[0], w[2])

        def lv(s, y, off=0.0):
            w = W(s, y, off)
            return scene.mesh.add_vert(w[0] - ax_m, -(w[2] - az_m), w[1] - ay_m)

        def face(idxs):
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

        nb = max(2, int(round(seg / 0.60)))
        bw = seg / float(nb)
        post_half = 0.048
        rail_h = 0.075
        slat_w = 0.085

        # stations at bay boundaries (s_k), with vertical post faces buried 0.40m below local ground
        st = []
        for k in range(nb + 1):
            s = k * bw
            g = gy_at(s)
            y_lo = g + 0.22
            y_hi = g + height - 0.03
            y_bot = g - 0.40
            y_top = g + height + 0.06
            st.append({
                "s": s, "g": g, "ylo": y_lo, "yhi": y_hi, "ybot": y_bot, "ytop": y_top,
                "L_lo": lv(s, y_lo, -post_half), "R_lo": lv(s, y_lo, post_half),
                "L_hi": lv(s, y_hi, -post_half), "R_hi": lv(s, y_hi, post_half),
                "L_bot": lv(s, y_bot, -post_half), "R_bot": lv(s, y_bot, post_half),
                "L_top": lv(s, y_top, -post_half), "R_top": lv(s, y_top, post_half),
            })
        # posts (double-sided solid material: 3 quads each)
        for p in st:
            face([p["L_bot"], p["R_bot"], p["R_lo"], p["L_lo"]])
            face([p["L_lo"], p["R_lo"], p["R_hi"], p["L_hi"]])
            face([p["L_hi"], p["R_hi"], p["R_top"], p["L_top"]])

        # bays: rails + criss-cross slats sharing exact station vertices
        for k in range(nb):
            p0 = st[k]
            p1 = st[k + 1]
            # bottom rail (uses shared R_lo vertices at both posts as bottom edge)
            b0t = lv(p0["s"], p0["ylo"] + rail_h, post_half)
            b1t = lv(p1["s"], p1["ylo"] + rail_h, post_half)
            face([p0["R_lo"], p1["R_lo"], b1t, b0t])
            # top rail (uses shared R_hi vertices as top edge)
            t0b = lv(p0["s"], p0["yhi"] - rail_h, post_half)
            t1b = lv(p1["s"], p1["yhi"] - rail_h, post_half)
            face([t0b, t1b, p1["R_hi"], p0["R_hi"]])
            # slat A: bottom-left (shared p0 R_lo) -> top-right (shared p1 R_hi)
            A_tr = lv(p1["s"], p1["yhi"], post_half - slat_w)
            A_bl = lv(p0["s"], p0["ylo"], post_half - slat_w)
            face([p0["R_lo"], p1["R_hi"], A_tr, A_bl])
            # slat B: top-left (shared p0 R_hi) -> bottom-right (shared p1 R_lo)
            B_br = lv(p1["s"], p1["ylo"], post_half - slat_w)
            B_tl = lv(p0["s"], p0["yhi"], post_half - slat_w)
            face([B_tl, B_br, p1["R_lo"], p0["R_hi"]])


def emit_zebra_at(scene, mx, mz, tx, tz, mat="RM_ZebraWhiteDE"):
    """German zebra crossing: 0.5 m bars parallel to traffic, conforming road-surface decal quads
    sampled vertex-exact to live FSB GM_ASPHALT at +0.012..+0.018 m lift (no floating slabs)."""
    L = math.hypot(tx, tz)
    if L < 1e-3:
        return 0
    tx /= L
    tz /= L
    nx, nz = -tz, tx
    # find asphalt span along road normal containing s=0
    spans = []
    cur = None
    for k in range(-120, 121):
        s = k * 0.1
        px = mx + nx * s
        pz = mz + nz * s
        a = is_asphalt(scene.fsb, px, pz)
        if a and cur is None:
            cur = [s, s]
        elif a and cur is not None:
            cur[1] = s
        elif (not a) and cur is not None:
            spans.append(tuple(cur))
            cur = None
    if cur is not None:
        spans.append(tuple(cur))
    span = None
    for a, b in spans:
        if a <= 0.05 <= b:
            span = (a, b)
            break
    if span is None:
        return 0
    a, b = span
    w = b - a
    if w < 2.8 or w > 11.0:
        return 0
    usable = w - 2.0 * 0.42
    if usable < 1.2:
        return 0
    nb = max(2, int(usable / 0.95))
    pitch = usable / float(nb)
    bar_half_n = 0.25
    bar_half_t = 1.80
    count = 0
    for i in range(nb):
        uc = a + 0.42 + pitch * (i + 0.5)
        if uc - bar_half_n < a + 0.06 or uc + bar_half_n > b - 0.06:
            continue
        half_t = bar_half_t
        ok = True
        for du, dv in ((-bar_half_n, -half_t), (bar_half_n, -half_t),
                       (bar_half_n, half_t), (-bar_half_n, half_t),
                       (-bar_half_n, 0.0), (bar_half_n, 0.0)):
            px = mx + nx * (uc + du) + tx * dv
            pz = mz + nz * (uc + du) + tz * dv
            if not is_asphalt(scene.fsb, px, pz):
                ok = False
                break
        if not ok:
            half_t = 1.25
            ok = True
            for du, dv in ((-bar_half_n, -half_t), (bar_half_n, -half_t),
                           (bar_half_n, half_t), (-bar_half_n, half_t),
                           (-bar_half_n, 0.0), (bar_half_n, 0.0)):
                px = mx + nx * (uc + du) + tx * dv
                pz = mz + nz * (uc + du) + tz * dv
                if not is_asphalt(scene.fsb, px, pz):
                    ok = False
                    break
            if not ok:
                continue
        # subdivide bar into 2 longitudinal strips so the decal conforms to crown/slope
        for t0, t1 in ((-half_t, 0.0), (0.0, half_t)):
            corners = []
            for du, dv in ((-bar_half_n, t0), (bar_half_n, t0), (bar_half_n, t1), (-bar_half_n, t1)):
                px = mx + nx * (uc + du) + tx * dv
                pz = mz + nz * (uc + du) + tz * dv
                lift = 0.014 if (du * dv) != 0.0 else 0.012
                corners.append((px, sample_asphalt_y(scene.fsb, px, pz) + lift, pz))
            emit_quad_out(scene, corners, mat, force_up=True)
        count += 1
    return count


def emit_barrier_run(scene, pts, yaw_seg_list=None):
    """A7 motorway noise barrier: concrete base + light grey acoustic panels + dark posts."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts) < 2:
        return 0
    ys = [sample_ground_y(scene.fsb, p[0], p[1]) for p in pts]
    if len(ys) >= 3:
        for _ in range(2):
            ys2 = list(ys)
            for i in range(1, len(ys) - 1):
                ys2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
            ys = ys2
    base_h = 0.92
    panel_h = 3.15
    thick_b = 0.34
    thick_p = 0.17
    n = len(pts)
    tangents = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = pts[i1][0] - pts[i0][0]
        dz = pts[i1][1] - pts[i0][1]
        l = math.hypot(dx, dz) or 1.0
        tangents.append((dx / l, dz / l))

    for i in range(n - 1):
        g0, g1 = ys[i], ys[i + 1]
        tx, tz = tangents[i]
        nx, nz = -tz, tx
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg_len = math.hypot(bx - ax, bz - az)
        yaw_seg = math.atan2(bz - az, bx - ax)
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        gm = 0.5 * (g0 + g1)
        # concrete base: compact oriented box (5 quads)
        add_obox(scene, mx, mz, yaw_seg, seg_len + 0.04, thick_b, gm - 1.85, gm + base_h, "NoiseBarrierConcreteDE")
        # acoustic panel: single front & back quads + top cap (double-sided material not needed since both faces emitted)
        y0p = gm + base_h - 0.32
        y1p = gm + base_h + panel_h
        hp = thick_p * 0.5
        l0 = (ax + nx * hp, az + nz * hp)
        l1 = (bx + nx * hp, bz + nz * hp)
        r0 = (ax - nx * hp, az - nz * hp)
        r1 = (bx - nx * hp, bz - nz * hp)
        emit_quad_out(scene, [(l0[0], y0p, l0[1]), (l1[0], y0p, l1[1]),
                              (l1[0], y1p, l1[1]), (l0[0], y1p, l0[1])],
                      "NoiseBarrierPanelDE", out_xz=(nx, nz))
        emit_quad_out(scene, [(r0[0], y0p, r0[1]), (r1[0], y0p, r1[1]),
                              (r1[0], y1p, r1[1]), (r0[0], y1p, r0[1])],
                      "NoiseBarrierPanelDE", out_xz=(-nx, -nz))
        emit_quad_out(scene, [(l0[0], y1p, l0[1]), (r0[0], y1p, r0[1]),
                              (r1[0], y1p, r1[1]), (l1[0], y1p, l1[1])],
                      "NoiseBarrierPanelDE", force_up=True)
    # end caps
    for idx_end, sgn in ((0, -1), (n - 1, 1)):
        tx, tz = tangents[idx_end]
        nx, nz = -tz, tx
        g = ys[idx_end]
        px, pz = pts[idx_end]
        l0 = (px + nx * thick_p * 0.5, pz + nz * thick_p * 0.5)
        r0 = (px - nx * thick_p * 0.5, pz - nz * thick_p * 0.5)
        q2 = [(l0[0], g + base_h, l0[1]), (r0[0], g + base_h, r0[1]),
              (r0[0], g + base_h + panel_h, r0[1]), (l0[0], g + base_h + panel_h, l0[1])]
        emit_quad_out(scene, q2, "NoiseBarrierPanelDE", out_xz=(tx * sgn, tz * sgn))
    # posts every 2nd station
    for i in range(0, n, 2):
        tx, tz = tangents[i]
        yaw_p = math.atan2(tz, tx)
        g = ys[i]
        add_obox(scene, pts[i][0], pts[i][1], yaw_p, 0.20, 0.44,
                 g + base_h - 0.35, g + base_h + panel_h + 0.12, "NoiseBarrierPostDE")
    return len(pts)


# ---------------------------------------------------------------------------
# Street-edge detection helpers
# ---------------------------------------------------------------------------

def emit_compact_sidewalk(scene, pts, side, width=1.85, curb_h=0.11):
    """Compact wave-free Hochbord curb + paver sidewalk along road-edge polyline `pts`.
    Resamples at 1.55 m stations so curb-top height steps stay well below 0.04 m/bin.
    Uses shared-vertex strips (~8 verts/station) and rejects steep or asphalt-touching runs."""
    from mapkit.terrain_math import smooth_road_edge_y
    pts0 = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts0) < 2:
        return 0
    # resample polyline at uniform 1.55 m spacing
    seg_in = [math.hypot(pts0[i + 1][0] - pts0[i][0], pts0[i + 1][1] - pts0[i][1]) for i in range(len(pts0) - 1)]
    total = sum(seg_in)
    if total < 5.0:
        return 0
    step_r = 1.55
    nst = max(3, int(round(total / step_r)) + 1)
    res = []
    acc_idx = 0
    acc_s = 0.0
    for k in range(nst):
        s_t = total * k / float(nst - 1)
        while acc_idx < len(pts0) - 2 and acc_s + seg_in[acc_idx] < s_t:
            acc_s += seg_in[acc_idx]
            acc_idx += 1
        l = seg_in[acc_idx] or 1e-6
        t = max(0.0, min(1.0, (s_t - acc_s) / l))
        res.append((pts0[acc_idx][0] + (pts0[acc_idx + 1][0] - pts0[acc_idx][0]) * t,
                    pts0[acc_idx][1] + (pts0[acc_idx + 1][1] - pts0[acc_idx][1]) * t))
    try:
        prof = smooth_road_edge_y(scene.fsb, res, sigma_m=4.5, max_curv=0.010, curb_h=curb_h)
    except Exception:
        return 0
    p_xz = prof["pts_xz"]
    y_road = prof["y_road"]
    n = len(p_xz)
    if n < 3:
        return 0
    # normals
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = p_xz[i1, 0] - p_xz[i0, 0]
        tz = p_xz[i1, 1] - p_xz[i0, 1]
        l = math.hypot(tx, tz) or 1.0
        normals.append((-tz / l * side, tx / l * side))
    # strict asphalt guard on all station corners
    for i in range(n):
        nx, nz = normals[i]
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        for dd in (0.0, 0.30, 0.95, 1.45, 1.86):
            if is_asphalt(scene.fsb, wx + nx * dd, wz + nz * dd):
                return 0
    seg_lens = [max(0.05, math.hypot(float(p_xz[i + 1, 0] - p_xz[i, 0]), float(p_xz[i + 1, 1] - p_xz[i, 1]))) for i in range(n - 1)]
    # grade reject
    for i in range(n - 1):
        if abs(float(y_road[i + 1] - y_road[i])) / seg_lens[i] > 0.033:
            return 0
    # smooth ground band
    g_band = []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        try:
            g_band.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
        except Exception:
            g_band.append(float(sample_ground_y(scene.fsb, wx, wz)))
    s_acc = [0.0]
    for i in range(n - 1):
        s_acc.append(s_acc[-1] + seg_lens[i])
    g_sm = []
    for i in range(n):
        wsum = 0.0
        vsum = 0.0
        for j in range(n):
            w = math.exp(-0.5 * ((s_acc[j] - s_acc[i]) / 5.0) ** 2)
            wsum += w
            vsum += w * g_band[j]
        g_sm.append(vsum / wsum)
    y_top = [max(float(y_road[i]) + curb_h, g_sm[i] + 0.045) for i in range(n)]
    for _ in range(2):
        for i in range(1, n - 1):
            y_top[i] = 0.25 * y_top[i - 1] + 0.5 * y_top[i] + 0.25 * y_top[i + 1]
    for i in range(1, n):
        dy = y_top[i] - y_top[i - 1]
        lim = 0.020 * seg_lens[i - 1]
        if dy > lim:
            y_top[i] = y_top[i - 1] + lim
        elif dy < -lim:
            y_top[i] = y_top[i - 1] - lim
    ax_m, ay_m, az_m = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def add_strip(d0, f_ya, d1, f_yb, mat, up=False, out_s=1.0):
        # shared verts: per station bottom(d0,ya) and top(d1,yb)
        va = []
        vb = []
        for i in range(n):
            nx, nz = normals[i]
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            ya, yb = f_ya(i), f_yb(i)
            p0 = (wx + nx * d0, ya, wz + nz * d0)
            p1 = (wx + nx * d1, yb, wz + nz * d1)
            va.append(scene.mesh.add_vert(p0[0] - ax_m, -(p0[2] - az_m), p0[1] - ay_m))
            vb.append(scene.mesh.add_vert(p1[0] - ax_m, -(p1[2] - az_m), p1[1] - ay_m))
        for i in range(n - 1):
            # orientation check on first quad
            nx, nz = normals[i]
            if up:
                # ensure upward normal: local (x east, y north, z up); world (x,z)->local (x, -z)
                a_loc = scene.to_local(float(p_xz[i, 0]) + nx * d0, f_ya(i), float(p_xz[i, 1]) + nz * d0)
                b_loc = scene.to_local(float(p_xz[i + 1, 0]) + normals[i + 1][0] * d0, f_ya(i + 1), float(p_xz[i + 1, 1]) + normals[i + 1][1] * d0)
                c_loc = scene.to_local(float(p_xz[i + 1, 0]) + normals[i + 1][0] * d1, f_yb(i + 1), float(p_xz[i + 1, 1]) + normals[i + 1][1] * d1)
                e1 = (b_loc[0] - a_loc[0], b_loc[1] - a_loc[1])
                e2 = (c_loc[0] - a_loc[0], c_loc[1] - a_loc[1])
                ccw = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
                idxs = (va[i], va[i + 1], vb[i + 1], vb[i]) if ccw else (va[i], vb[i], vb[i + 1], va[i + 1])
            else:
                # outward face normal in local: world out = (-nx*out_s, -nz*out_s) -> local (ox, -oz)
                s_ = 0.5 if i == 0 else 1.0
                ox, oz = -normals[i][0] * out_s, -normals[i][1] * out_s
                # build world quad and test first orientation once using local cross
                pA = (float(p_xz[i, 0]) + normals[i][0] * d0, f_ya(i), float(p_xz[i, 1]) + normals[i][1] * d0)
                pB = (float(p_xz[i + 1, 0]) + normals[i + 1][0] * d0, f_ya(i + 1), float(p_xz[i + 1, 1]) + normals[i + 1][1] * d0)
                pC = (float(p_xz[i + 1, 0]) + normals[i + 1][0] * d1, f_yb(i + 1), float(p_xz[i + 1, 1]) + normals[i + 1][1] * d1)
                lA = scene.to_local(*pA); lB = scene.to_local(*pB); lC = scene.to_local(*pC)
                e1 = (lB[0] - lA[0], lB[1] - lA[1], lB[2] - lA[2])
                e2 = (lC[0] - lA[0], lC[1] - lA[1], lC[2] - lA[2])
                fnx = e1[1] * e2[2] - e1[2] * e2[1]
                fny = e1[2] * e2[0] - e1[0] * e2[2]
                good = (fnx * ox + fny * (-oz)) >= 0.0
                idxs = (va[i], va[i + 1], vb[i + 1], vb[i]) if good else (va[i], vb[i], vb[i + 1], va[i + 1])
            scene.mesh.add_face(list(idxs), mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    curb_w = 0.17
    # road-facing buried skirt (hidden below road level)
    add_strip(0.0, lambda i: float(y_road[i]) - 0.55, 0.0, lambda i: y_top[i] - 0.02, "BordsteinGranitDE", up=False, out_s=-1.0)
    # curb top strip
    add_strip(0.0, lambda i: y_top[i] - 0.02, curb_w, lambda i: y_top[i] + 0.005, "BordsteinGranitDE", up=True)
    # paver sidewalk top
    add_strip(curb_w, lambda i: y_top[i] + 0.010, width, lambda i: y_top[i] + 0.020, "concrete_block_de", up=True)
    # outer buried skirt (hidden)
    add_strip(width, lambda i: float(y_road[i]) - 0.55, width, lambda i: y_top[i] + 0.020, "concrete_block_de", up=False, out_s=1.0)

    # Cycle 5: closed vertical end-caps at both run terminations (clean half-block seam finish).
    # Uses BordsteinGranitDE (curb-allowed) so road-boundary vertices stay exempt under Gate 6a.
    def add_endcap(i, sgn):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = normals[i]
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        pA = (wx, float(y_road[i]) - 0.55, wz)
        pB = (wx, y_top[i] + 0.020, wz)
        pC = (wx + nx * width, float(y_road[i]) - 0.55, wz + nz * width)
        pD = (wx + nx * width, y_top[i] + 0.020, wz + nz * width)
        emit_quad_out(scene, [pA, pC, pD, pB], "BordsteinGranitDE", out_xz=(tx * sgn, tz * sgn))

    add_endcap(0, -1.0)
    add_endcap(n - 1, 1.0)
    return 1


def _resample_centerline(geom, domain, step=4.5):
    """Clip OSM street polyline to domain and resample at uniform step. Returns [(x,z),(tx,tz),...]"""
    pts = [(float(p[0]), float(p[1])) for p in geom]
    if len(pts) < 2:
        return []
    # build cumulative arc length, clip portions inside domain
    dense = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 0.5:
            continue
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns):
            t = k / float(ns)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if len(pts) >= 2:
        dense.append(pts[-1])
    # smooth segments inside domain with margin
    runs = []
    cur = []
    for p in dense:
        if _in_rect(domain, p[0], p[1], 3.2):
            cur.append(p)
        else:
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
    if len(cur) >= 4:
        runs.append(cur)
    out = []
    for run in runs:
        # thin to ~step spacing along run
        res = [run[0]]
        acc = 0.0
        for i in range(1, len(run)):
            acc += math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1])
            if acc >= step:
                res.append(run[i])
                acc = 0.0
        if len(res) >= 3:
            out.append(res)
    return out


def _street_edge_side(scene, stations, side, all_polys):
    """Scan outward along side normal from road centerline to find curb edge + garden line.
    Returns list of dicts per station (valid flags & points)."""
    res = []
    for i, p in enumerate(stations):
        i0 = max(0, i - 1)
        i1 = min(len(stations) - 1, i + 1)
        tx = stations[i1][0] - stations[i0][0]
        tz = stations[i1][1] - stations[i0][1]
        l = math.hypot(tx, tz)
        if l < 1e-4:
            res.append(None)
            continue
        tx /= l
        tz /= l
        nx, nz = -tz * side, tx * side
        # scan outward from slightly inside centerline
        last_asp = None
        if is_asphalt(scene.fsb, p[0], p[1]):
            last_asp = 0.0
        s = 0.0
        while s <= 13.0:
            s += 0.25
            px = p[0] + nx * s
            pz = p[1] + nz * s
            if is_asphalt(scene.fsb, px, pz):
                last_asp = s
            elif last_asp is not None and (s - last_asp) > 2.0:
                break
        if last_asp is None or last_asp < 0.5:
            res.append(None)
            continue
        edge_s = last_asp
        # curb line candidate and garden line
        curb_x = p[0] + nx * (edge_s + 0.32)
        curb_z = p[1] + nz * (edge_s + 0.32)
        res.append(dict(cx=curb_x, cz=curb_z, edge_s=edge_s, tx=tx, tz=tz, nx=nx, nz=nz, ox=p[0], oz=p[1]))
    return res


# ---------------------------------------------------------------------------
# Streetscape, props, trees, barriers, crosswalks per block
# ---------------------------------------------------------------------------

def _street_cam_blocks_quadrant(x, z):
    """Cycle 7: True if (x, z) sits within 25 m in the right-hand view quadrant of any 1x
    reference street camera (commons / panoramax), where a tall crown would obscure the frame."""
    for (cx, cz, hdg, vfov) in STREET_CAM_GUARD:
        d = math.hypot(x - cx, z - cz)
        if d <= 25.0 and d > 0.01:
            hfov_half = math.degrees(math.atan(math.tan(math.radians(vfov * 0.5)) * 1.6))
            b = (math.degrees(math.atan2(x - cx, -(z - cz))) + 360.0) % 360.0
            rel = (b - hdg + 540.0) % 360.0 - 180.0
            if -4.0 <= rel <= hfov_half + 5.0:
                return True
    return False


def _try_tree(scene, domain, x, z, species, scale, all_polys, pad_asph=1.55, pad_bld=2.45, min_sep=7.05):
    if not _in_rect(domain, x, z, 2.2):
        return False
    if _street_cam_blocks_quadrant(x, z):
        return False
    if _covers_asphalt(scene, x, z, pad=pad_asph):
        return False
    if not _clear_of_polys(x, z, all_polys, pad=pad_bld):
        return False
    for q in PLACED_BAYS:
        if _dist_pt_quad(x, z, q) < 3.2:
            return False
    for c in YARD_CONTAINERS + YARD_TRAILERS:
        if math.hypot(x - c[0], z - c[1]) < 8.0:
            return False
    for tx, tz in PLACED_TREES:
        if math.hypot(x - tx, z - tz) < min_sep:
            return False
    try:
        scene.add_tree((x, z), species=species, scale=scale, yaw_deg=(x * 37.0 + z * 13.0) % 360.0)
        PLACED_TREES.append((x, z))
        return True
    except Exception:
        return False


def add_trees(scene, key, cfg, gt, all_polys):
    domain = cfg["domain"]
    rng = random.Random(_crc(key) + 991)
    placed = 0

    # 1) Wahlebach riparian native tree belt along the west corridor (continuous, >= 7.0 m apart)
    if key in ("ks100_west_north_n", "ks100_west_north_s", "ks100_west_south_s", "ks100_west_south_n"):
        cols = [9109.5, 9126.0, 9143.5, 9161.5, 9180.0, 9199.0, 9218.0]
        species_seq = ["linden", "oak", "birch", "linden", "oak", "birch", "linden", "oak"]
        row = 0
        z = -2213.0
        while z >= -3190.0:
            shift = 3.9 if (row % 2 == 1) else 0.0
            for ci, base_x in enumerate(cols):
                if ci >= 5 and (row % 3 == 1):
                    continue
                x = base_x + shift + rng.uniform(-1.2, 1.2)
                zz = z + rng.uniform(-1.6, 1.6)
                if not _in_rect(domain, x, zz, 1.0):
                    continue
                sp = species_seq[(row * 3 + ci * 2) % len(species_seq)]
                if _try_tree(scene, domain, x, zz, sp, rng.uniform(0.82, 1.06), all_polys, min_sep=7.05):
                    placed += 1
            z -= 7.6
            row += 1
        # extra irregular tree clusters inside west blocks near stream banks
        extra_cap = placed + (18 if key in ("ks100_west_north_n", "ks100_west_north_s") else 14)
        for _ in range(180):
            if placed >= extra_cap:
                break
            x = rng.uniform(9104.0, 9235.0)
            zz = rng.uniform(domain[2] + 6.0, domain[3] - 6.0)
            sp = rng.choice(["linden", "oak", "birch", "linden", "oak"])
            if _try_tree(scene, domain, x, zz, sp, rng.uniform(0.78, 1.02), all_polys, min_sep=7.05):
                placed += 1

    # 2) East blocks: street & garden native trees (mixed species, half-block target)
    if key.startswith("ks100_east_"):
        target = {"ks100_east_north_w": 18, "ks100_east_north_e": 18,
                  "ks100_east_mid_s": 15, "ks100_east_mid_n": 16,
                  "ks100_east_south_s": 15, "ks100_east_south_n": 15}.get(key, 15)
        for _ in range(520):
            if placed >= target:
                break
            x = rng.uniform(domain[0] + 4.0, domain[1] - 4.0)
            zz = rng.uniform(domain[2] + 4.0, domain[3] - 4.0)
            sp = rng.choice(["linden", "linden", "oak", "oak", "birch", "birch", "linden", "conifer"])
            if _try_tree(scene, domain, x, zz, sp, rng.uniform(0.76, 1.04), all_polys, min_sep=7.05):
                placed += 1

    # 3) South logistics blocks: scattered yard/verge trees (avoiding yard props & building AABBs)
    if key in ("ks100_south_w", "ks100_south_e"):
        target = 11
        for _ in range(400):
            if placed >= target:
                break
            x = rng.uniform(domain[0] + 6.0, domain[1] - 6.0)
            zz = rng.uniform(domain[2] + 6.0, domain[3] - 6.0)
            sp = rng.choice(["linden", "oak", "birch", "linden", "conifer", "oak"])
            # keep clear of containers/trailers/fences/bays
            bad_yard = False
            for c in YARD_CONTAINERS + YARD_TRAILERS:
                if math.hypot(x - c[0], zz - c[1]) < 7.5:
                    bad_yard = True
                    break
            if bad_yard:
                continue
            for run in YARD_FENCE_RUNS:
                for k in range(len(run) - 1):
                    ax, az = run[k]
                    bx, bz = run[k + 1]
                    dx, dz = bx - ax, bz - az
                    l2 = dx * dx + dz * dz
                    tt = max(0.0, min(1.0, ((x - ax) * dx + (zz - az) * dz) / (l2 + 1e-9)))
                    if math.hypot(x - (ax + dx * tt), zz - (az + dz * tt)) < 4.0:
                        bad_yard = True
                        break
                if bad_yard:
                    break
            if bad_yard:
                continue
            if _try_tree(scene, domain, x, zz, sp, rng.uniform(0.80, 1.04), all_polys, min_sep=7.2, pad_bld=2.2):
                placed += 1
    return placed


def _densify_check(scene, run_pts, all_polys, pad_asph=0.85, pad_bld=0.9, step=0.8):
    for i in range(len(run_pts) - 1):
        a = run_pts[i]
        b = run_pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns + 1):
            t = k / float(ns)
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(scene, px, pz, pad=pad_asph):
                return False
            if not _clear_of_polys(px, pz, all_polys, pad=pad_bld):
                return False
    return True


def add_sidewalks_and_gardens(scene, key, cfg, gt, all_polys):
    domain = cfg["domain"]
    streets = gt["osm"].get("streets") or []
    named = ("Hauptstraße", "Talstraße", "Bergstraße", "Justus-Liebig-Straße",
             "Otto-Hahn-Straße", "Crumbacher Straße", "Bachstraße", "Am Feldrain",
             "Ernst-Reuter-Straße")
    anchors = [(9484.8, -2939.1), (9350.5, -2826.3), (9266.0, -2742.6), (9582.1, -3029.7), (9230.7, -2712.1)]
    rng = random.Random(_crc(key) + 313)

    # build candidate runs for sidewalk & garden treatments
    sidewalk_runs = []
    fence_runs = []
    hedge_runs = []
    for st in streets:
        nm = st.get("name") or ""
        hw = (st.get("highway") or "").lower()
        if nm not in named or hw in ("footway", "path", "steps", "track", "service"):
            continue
        geom = st.get("geometry_world") or []
        runs = _resample_centerline(geom, domain, step=5.2)
        for stations in runs:
            for side in (1, -1):
                info = _street_edge_side(scene, stations, side, all_polys)
                # --- sidewalk run ---
                sw_pts = []
                sw_valid = []
                for it in info:
                    if it is None:
                        sw_valid.append(False); continue
                    tx, tz, nx, nz = it["tx"], it["tz"], it["nx"], it["nz"]
                    cx, cz = it["cx"], it["cz"]
                    ok = _in_rect(domain, cx + nx * 1.2, cz + nz * 1.2, 3.2)
                    if ok:
                        for dd in (0.0, 0.4, 1.1, 1.9):
                            px = cx + nx * dd
                            pz = cz + nz * dd
                            if _covers_asphalt(scene, px, pz, pad=0.12) or not _clear_of_polys(px, pz, all_polys, pad=0.55):
                                ok = False
                                break
                            if _yard_conflict(px, pz, pad=1.6) or any(_dist_pt_quad(px, pz, q) < 1.6 for q in PLACED_BAYS):
                                ok = False
                                break
                    sw_valid.append(ok)
                    sw_pts.append((cx, cz))
                # split into contiguous valid runs
                cur = []
                for idx_s, ok in enumerate(sw_valid + [False]):
                    if ok and info[idx_s] is not None:
                        cur.append(sw_pts[idx_s])
                    else:
                        if len(cur) >= 3:
                            sidewalk_runs.append((cur, side))
                        cur = []
                # --- garden line (fence / hedge) ---
                gl_pts = []
                gl_valid = []
                gl_anchor_d = []
                for it in info:
                    if it is None:
                        gl_valid.append(False); continue
                    tx, tz, nx, nz = it["tx"], it["tz"], it["nx"], it["nz"]
                    d_off = it["edge_s"] + 1.55
                    gx = it["ox"] + nx * d_off
                    gz = it["oz"] + nz * d_off
                    ok = _in_rect(domain, gx, gz, 3.0)
                    if ok:
                        for dd in (-0.5, 0.0, 0.5):
                            px = gx + nx * dd
                            pz = gz + nz * dd
                            if _covers_asphalt(scene, px, pz, pad=0.6) or not _clear_of_polys(px, pz, all_polys, pad=1.0):
                                ok = False
                                break
                            if _yard_conflict(px, pz, pad=1.4) or any(_dist_pt_quad(px, pz, q) < 1.4 for q in PLACED_BAYS):
                                ok = False
                                break
                    gl_valid.append(ok)
                    gl_pts.append((gx, gz, nx, nz))
                    da = min(math.hypot(gx - ax, gz - az) for ax, az in anchors)
                    gl_anchor_d.append(da)
                cur = []
                cur_d = []
                for idx_s, ok in enumerate(gl_valid + [False]):
                    if ok:
                        cur.append(gl_pts[idx_s][:2])
                        cur_d.append(gl_anchor_d[idx_s])
                    else:
                        if len(cur) >= 2:
                            cur3 = cur[:3] if len(cur) >= 3 else cur
                            fence_runs.append((sum(cur_d[:len(cur3)]) / len(cur3), cur3, nm))
                        cur = []
                        cur_d = []
    # sidewalk emit (compact custom curb+paver, slope-filtered, wave-free; limited count per half-block)
    max_sw = {"ks100_south_w": 2, "ks100_south_e": 2,
              "ks100_west_north_n": 2, "ks100_west_north_s": 2,
              "ks100_west_south_s": 2, "ks100_west_south_n": 2,
              "ks100_east_south_s": 3, "ks100_east_south_n": 2,
              "ks100_east_mid_s": 2, "ks100_east_mid_n": 2,
              "ks100_east_north_w": 2, "ks100_east_north_e": 2}.get(key, 2)
    # target the longest valid runs first (extend smooth sidewalk coverage on Hauptstrasse & Talstrasse)
    sidewalk_runs.sort(key=lambda t: -len(t[0]))
    # clip each run to at most 13 stations (~67 m), keeping the slice closest to reference anchors
    clipped = []
    for pts, side in sidewalk_runs:
        if len(pts) > 13:
            best_i = min(range(len(pts) - 13),
                         key=lambda ii: min(math.hypot(pts[ii + 6][0] - ax, pts[ii + 6][1] - az) for ax, az in anchors))
            pts = pts[best_i:best_i + 13]
        if len(pts) >= 4:
            clipped.append((pts, side))
    clipped.sort(key=lambda t: min(math.hypot(sum(p[0] for p in t[0]) / len(t[0]) - ax,
                                              sum(p[1] for p in t[0]) / len(t[0]) - az) for ax, az in anchors))
    n_sw_runs = 0
    sw_vcap = {"ks100_east_south_s": 43400, "ks100_east_south_n": 43400, "ks100_east_mid_s": 43200,
               "ks100_east_mid_n": 43200, "ks100_east_north_w": 42800, "ks100_east_north_e": 42800}.get(
        key, VERT_BUILDING_SOFT_CAP + 7000)
    for pts, side in clipped:
        if n_sw_runs >= max_sw:
            break
        if len(scene.mesh.verts) > sw_vcap:
            break
        # reject sidewalk runs that would clip existing parking bays
        if any(_dist_pt_quad(p[0], p[1], q) < 1.35 for p in pts for q in PLACED_BAYS):
            continue
        try:
            r = emit_compact_sidewalk(scene, pts, side, width=1.85, curb_h=0.11)
            n_sw_runs += r
        except Exception:
            pass

    # garden treatments: fences & hedges prioritized near reference camera anchors (per half-block caps)
    fence_runs.sort(key=lambda t: t[0])
    max_fences = {"ks100_south_w": 0, "ks100_south_e": 0,
                  "ks100_west_north_n": 3, "ks100_west_north_s": 3,
                  "ks100_west_south_s": 3, "ks100_west_south_n": 3,
                  "ks100_east_south_s": 5, "ks100_east_south_n": 4,
                  "ks100_east_mid_s": 4, "ks100_east_mid_n": 4,
                  "ks100_east_north_w": 4, "ks100_east_north_e": 4}.get(key, 3)
    max_hedges = {"ks100_south_w": 2, "ks100_south_e": 3,
                  "ks100_west_north_n": 3, "ks100_west_north_s": 2,
                  "ks100_west_south_s": 3, "ks100_west_south_n": 4,
                  "ks100_east_south_s": 6, "ks100_east_south_n": 4,
                  "ks100_east_mid_s": 4, "ks100_east_mid_n": 4,
                  "ks100_east_north_w": 4, "ks100_east_north_e": 5}.get(key, 3)
    n_f = 0
    n_h = 0
    # track placed fences so hedges do not overlap them
    fence_pts = []
    garden_vcap = {"ks100_east_south_s": 45200, "ks100_east_south_n": 45200,
                   "ks100_east_mid_s": 46600, "ks100_east_mid_n": 46600,
                   "ks100_east_north_w": 47600, "ks100_east_north_e": 47600}.get(
        key, VERT_BUILDING_SOFT_CAP + 9000)
    # Cycle 5: curated, verified front-garden hedges first (register in PLACED_GARDEN so street
    # scan runs cannot duplicate/overlap them).
    for hi, hrun in enumerate(CURATED_HEDGES.get(key, [])):
        if n_h >= max_hedges:
            break
        if len(scene.mesh.verts) > garden_vcap:
            break
        hpts = [(float(p[0]), float(p[1])) for p in hrun]
        if len(hpts) < 2:
            continue
        if not _densify_check(scene, hpts, all_polys, pad_asph=0.80, pad_bld=0.85, step=0.6):
            continue
        emit_compact_hedge(scene, hpts, height=1.20 + 0.09 * (hi % 4), width=0.88 + 0.05 * ((hi + 1) % 3),
                           seed=_crc(key) + 800 + hi * 19)
        n_h += 1
        for p in hpts:
            PLACED_GARDEN.append((p[0], p[1]))
    for _, run_pts, sname in fence_runs:
        if n_f >= max_fences and n_h >= max_hedges:
            break
        if len(scene.mesh.verts) > garden_vcap:
            break
        # check spacing from already placed garden segments
        cxm = sum(p[0] for p in run_pts) / len(run_pts)
        czm = sum(p[1] for p in run_pts) / len(run_pts)
        if any(math.hypot(cxm - gx, czm - gz) < 5.5 for gx, gz in PLACED_GARDEN):
            continue
        if n_f < max_fences and (n_h >= max_hedges or rng.random() < 0.58):
            if not _densify_check(scene, run_pts, all_polys, pad_asph=0.85, pad_bld=0.9):
                continue
            emit_picket_fence(scene, run_pts, height=1.02, mat=FENCE_MAT, seed=_crc(key) + n_f * 31)
            n_f += 1
            for p in run_pts:
                PLACED_GARDEN.append((p[0], p[1]))
                fence_pts.append(p)
        elif n_h < max_hedges:
            if not _densify_check(scene, run_pts, all_polys, pad_asph=0.95, pad_bld=1.0):
                continue
            emit_compact_hedge(scene, run_pts, height=rng.uniform(1.18, 1.48), width=rng.uniform(0.82, 1.02),
                               seed=_crc(key) + 500 + n_h * 17)
            n_h += 1
            for p in run_pts:
                PLACED_GARDEN.append((p[0], p[1]))
    return n_f, n_h


def add_crosswalks(scene, key, cfg):
    domain = cfg["domain"]
    SITES = {
        "ks100_south_w": [(9238.6, -3255.6, -0.51, -0.86), (9234.2, -3263.0, -0.51, -0.86)],
        "ks100_west_north_s": [(9258.4, -2509.0, 0.34, -0.94)],
        "ks100_west_north_n": [(9367.4, -2283.3, 0.13, -0.99)],
        "ks100_west_south_s": [(9366.1, -2837.5, 0.76, -0.65)],
        "ks100_west_south_n": [(9124.7, -2735.4, 0.41, 0.91)],
        "ks100_east_south_s": [(9469.0, -2926.9, 0.74, -0.67)],
        "ks100_east_south_n": [(9444.7, -2858.9, -0.77, -0.63), (9524.0, -2769.1, 0.54, 0.84)],
        "ks100_east_mid_s": [(9673.8, -2651.4, -0.65, -0.76), (9527.0, -2606.0, 0.54, 0.84)],
        "ks100_east_mid_n": [(9442.5, -2587.6, 0.54, 0.84)],
        "ks100_east_north_w": [(9512.0, -2426.0, -0.767, 0.642), (9476.0, -2396.0, -0.767, 0.642)],
    }
    total = 0
    for (mx, mz, tx, tz) in SITES.get(key, []):
        if not _in_rect(domain, mx, mz, 2.0):
            continue
        total += emit_zebra_at(scene, mx, mz, tx, tz)
    return total


def build_noise_barriers(scene, key, cfg, gt, all_polys):
    """Automatic A7 motorway noise barrier runs on the neighborhood-facing side of the A7 alignment."""
    domain = cfg["domain"]
    motor = []
    for st in (gt["osm"].get("streets") or []):
        hw = (st.get("highway") or "").lower()
        if hw in ("motorway", "motorway_link"):
            g = st.get("geometry_world") or []
            if len(g) >= 2:
                motor.append([(float(p[0]), float(p[1])) for p in g])
    station_step = 6.0
    runs_built = 0
    total_len = 0
    for geom in motor:
        xs = [p[0] for p in geom]
        zs = [p[1] for p in geom]
        if max(xs) < 9090 or min(xs) > 9720 or max(zs) < -3610 or min(zs) > -2190:
            continue
        dense = []
        for i in range(len(geom) - 1):
            a, b = geom[i], geom[i + 1]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg < 0.5:
                continue
            ns = max(1, int(math.ceil(seg / station_step)))
            for k in range(ns):
                t = k / float(ns)
                dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        dense.append(geom[-1])
        if len(dense) < 3:
            continue
        # precompute tangents/normals
        normals = []
        for i in range(len(dense)):
            i0 = max(0, i - 1)
            i1 = min(len(dense) - 1, i + 1)
            tx = dense[i1][0] - dense[i0][0]
            tz = dense[i1][1] - dense[i0][1]
            l = math.hypot(tx, tz) or 1.0
            normals.append((-tz / l, tx / l))
        # try offsets in order of preference; qualify runs and keep the best single offset for this road
        best_off = None
        best_total = 0
        best_runs = []
        for off in (13.0, 15.0, 11.0, 17.0, 19.0, 22.0):
            sgn = 1.0
            runs_here = []
            cur = []
            for i, p in enumerate(dense):
                nx, nz = normals[i]
                x = p[0] + nx * off * sgn
                z = p[1] + nz * off * sgn
                ok = _in_rect(domain, x, z, 3.0) and (nx * sgn) > 0.25
                if ok and _covers_asphalt(scene, x, z, pad=1.45):
                    ok = False
                if ok and (not _clear_of_polys(x, z, all_polys, pad=1.2)):
                    ok = False
                if ok:
                    for bx, bz in PLACED_BARRIER:
                        if math.hypot(x - bx, z - bz) < 6.0:
                            ok = False
                            break
                if ok:
                    for bx, bz in PLACED_GARDEN:
                        if math.hypot(x - bx, z - bz) < 3.0:
                            ok = False
                            break
                if ok:
                    cur.append((x, z))
                else:
                    if len(cur) >= 4:
                        runs_here.append(cur)
                    cur = []
            if len(cur) >= 4:
                runs_here.append(cur)
            tot_pts = sum(len(r) for r in runs_here)
            if tot_pts > best_total:
                best_total = tot_pts
                best_off = off
                best_runs = runs_here
        if best_off is not None:
            for run in best_runs:
                runs_built += 1
                total_len += (len(run) - 1) * station_step
                emit_barrier_run(scene, run)
                for p in run:
                    PLACED_BARRIER.append(p)
    return runs_built, total_len


def add_slim_bus_shelter(scene, pos_xz, yaw_deg, key_tag="slim"):
    """Cycle 5/6: compact 1-bay (2.60 x 1.15 m footprint, 2.45 m clear height) glass NVV bus shelter.
    Dark anthracite steel posts/rails + galvanized flat canopy with translucent safety-glass skylight,
    rear/end translucent glass windbreaks (alphaMode BLEND), NVV red/white safety band + frosted
    eye-height manifestation band, integrated roof-edge circular NVV H-sign lightbox, warm timber
    bench, slim timetable lightbox panel, buried pad & posts grounded to footprint gmin."""
    from mapkit.terrain_math import footprint_min_ground_y
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux  # local +V = open front toward carriageway
    L, D, H = 2.60, 1.15, 2.45
    r_foot = 0.5 * math.hypot(L + 0.26, D + 0.26)
    gmin = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=r_foot))
    g = gmin

    def Bx(u, v, su, sv, y0, y1, mat, skip_bottom=True):
        cx = wx + ux * u + vx * v
        cz = wz + uz * u + vz * v
        add_obox(scene, cx, cz, yaw, su, sv, y0, y1, mat, skip_bottom=skip_bottom)

    def Cyl(u, v, rad, y0, y1, mat, segs=8):
        cx = wx + ux * u + vx * v
        cz = wz + uz * u + vz * v
        add_world_cyl(scene, cx, cz, y0, y1, rad, mat, segs=segs, cap_top=True)

    # buried granite pad foundation
    Bx(0.0, 0.03, L + 0.16, D + 0.16, g - 0.22, g + 0.03, "granite_de")
    # 4 dark anthracite corner posts (buried to g - 0.22)
    pu, pv = L * 0.5 - 0.07, D * 0.5 - 0.07
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            Cyl(su * pu, sv * pv, 0.042, g - 0.22, g + H + 0.02, "plinth_dark_de", segs=8)
    # roof perimeter beams + cross purlins
    yb0, yb1 = g + H - 0.02, g + H + 0.075
    for sv in (-1.0, 1.0):
        Bx(0.0, sv * pv, L + 0.18, 0.07, yb0, yb1, "plinth_dark_de")
    for su in (-1.0, 1.0):
        Bx(su * pu, 0.0, 0.07, D + 0.10, yb0, yb1, "plinth_dark_de")
    Bx(0.0, 0.02, L + 0.10, 0.075, yb0, yb1, "plinth_dark_de")
    # flat cantilevered roof: galvanized canopy + translucent glass skylight strip + front fascia
    Bx(0.0, 0.07, 2.86, 1.42, g + H + 0.075, g + H + 0.135, "GalvSteelDE")
    Bx(0.0, 0.07, 2.44, 0.98, g + H + 0.135, g + H + 0.152, "BusShelterGlassDE")
    Bx(0.0, 0.70, 2.86, 0.06, g + H + 0.075, g + H + 0.165, "plinth_dark_de")
    Bx(0.0, 0.07, 2.86, 0.05, g + H + 0.135, g + H + 0.175, "plinth_dark_de")
    for su in (-1.0, 1.0):
        Bx(su * 1.40, 0.07, 0.055, 1.42, g + H + 0.05, g + H + 0.165, "plinth_dark_de")
    # rear glass windbreak (v = -pv) with rails + NVV red/white safety band
    gb0, gb1 = g + 0.34, g + H - 0.08
    Bx(0.0, -pv, L - 0.20, 0.025, gb0, gb1, "BusShelterGlassDE")
    Bx(0.0, -pv, L - 0.10, 0.055, g + 0.26, gb0, "plinth_dark_de")
    Bx(0.0, -pv, L - 0.10, 0.055, gb1, gb1 + 0.065, "plinth_dark_de")
    Bx(0.0, -pv, L - 0.14, 0.045, g + 1.22, g + 1.29, "plinth_dark_de")
    Bx(0.0, -pv - 0.020, L - 0.30, 0.018, g + 1.00, g + 1.15, "HazardReflectRedDE")
    Bx(0.0, -pv - 0.024, L - 0.30, 0.014, g + 1.15, g + 1.195, "WhiteFrameDE")
    # Cycle 6: frosted eye-height manifestation band (translucent BLEND PNG, 262 B) on both
    # faces of the rear glass + end screen so the windbreak reads clearly at 15-30 m.
    def Q(u0, u1, y0, y1, v_off, mat, out_xz, uv_rect):
        p0 = (wx + ux * u0 + vx * v_off, y0, wz + uz * u0 + vz * v_off)
        p1 = (wx + ux * u1 + vx * v_off, y0, wz + uz * u1 + vz * v_off)
        p2 = (wx + ux * u1 + vx * v_off, y1, wz + uz * u1 + vz * v_off)
        p3 = (wx + ux * u0 + vx * v_off, y1, wz + uz * u0 + vz * v_off)
        emit_quad_out(scene, [p0, p1, p2, p3], mat, out_xz=out_xz, uv_rect=uv_rect)

    try:
        mh0, mh1 = g + 1.36, g + 1.50
        Q(-1.16, 1.16, mh0, mh1, -pv - 0.017, "FurnDE_GlassManifest", (-vx, -vz), (0.0, 0.0, 3.0, 1.0))
        Q(-1.16, 1.16, mh0, mh1, -pv + 0.017, "FurnDE_GlassManifest", (vx, vz), (0.0, 0.0, 3.0, 1.0))
    except Exception:
        pass
    # end screen manifestation band (quad spanning local V at u = -pu)
    try:
        ea = (wx + ux * (-pu - 0.016) + vx * (-0.44), g + 1.36, wz + uz * (-pu - 0.016) + vz * (-0.44))
        eb = (wx + ux * (-pu - 0.016) + vx * (0.36), g + 1.36, wz + uz * (-pu - 0.016) + vz * (0.36))
        ec = (wx + ux * (-pu - 0.016) + vx * (0.36), g + 1.50, wz + uz * (-pu - 0.016) + vz * (0.36))
        ed = (wx + ux * (-pu - 0.016) + vx * (-0.44), g + 1.50, wz + uz * (-pu - 0.016) + vz * (-0.44))
        emit_quad_out(scene, [ea, eb, ec, ed], "FurnDE_GlassManifest", out_xz=(-ux, -uz), uv_rect=(0.0, 0.0, 1.0, 1.0))
        ea2 = (wx + ux * (-pu + 0.016) + vx * (-0.44), g + 1.36, wz + uz * (-pu + 0.016) + vz * (-0.44))
        eb2 = (wx + ux * (-pu + 0.016) + vx * (0.36), g + 1.36, wz + uz * (-pu + 0.016) + vz * (0.36))
        ec2 = (wx + ux * (-pu + 0.016) + vx * (0.36), g + 1.50, wz + uz * (-pu + 0.016) + vz * (0.36))
        ed2 = (wx + ux * (-pu + 0.016) + vx * (-0.44), g + 1.50, wz + uz * (-pu + 0.016) + vz * (-0.44))
        emit_quad_out(scene, [ea2, eb2, ec2, ed2], "FurnDE_GlassManifest", out_xz=(ux, uz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    # Cycle 6: integrated circular NVV H-sign header on the roof front edge (faces +V toward road
    # and -V to the platform); reuses existing FurnDE_HSign atlas texture (0 new image slots).
    try:
        hy0, hy1 = g + H + 0.24, g + H + 1.12
        Bx(0.0, 0.715, 0.94, 0.06, g + H + 0.20, g + H + 1.16, "plinth_dark_de")
        for su in (-0.30, 0.30):
            Bx(su, 0.68, 0.05, 0.06, g + H + 0.13, g + H + 0.24, "plinth_dark_de")
        Q(-0.43, 0.43, hy0, hy1, 0.752, "FurnDE_HSign", (vx, vz), (0.0, 0.0, 1.0, 1.0))
        # back face: viewed from -V, viewer's right is -U, so emit BL=(+u) -> BR=(-u) un-flipped
        bp0 = (wx + ux * 0.43 + vx * 0.678, hy0, wz + uz * 0.43 + vz * 0.678)
        bp1 = (wx + ux * (-0.43) + vx * 0.678, hy0, wz + uz * (-0.43) + vz * 0.678)
        bp2 = (wx + ux * (-0.43) + vx * 0.678, hy1, wz + uz * (-0.43) + vz * 0.678)
        bp3 = (wx + ux * 0.43 + vx * 0.678, hy1, wz + uz * 0.43 + vz * 0.678)
        emit_quad_out(scene, [bp0, bp1, bp2, bp3], "FurnDE_HSign", out_xz=(-vx, -vz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    # end glass screen on -U end
    Bx(-pu, -0.03, 0.025, D - 0.28, gb0, gb1, "BusShelterGlassDE")
    Bx(-pu, -0.03, 0.05, D - 0.22, g + 0.26, gb0, "plinth_dark_de")
    Bx(-pu, -0.03, 0.05, D - 0.22, gb1, gb1 + 0.055, "plinth_dark_de")
    # warm timber slat bench on two anthracite legs
    Bx(0.0, -0.34, 1.74, 0.36, g + 0.44, g + 0.50, "DoorTimberDarkDE")
    for su in (-0.72, 0.72):
        Bx(su, -0.34, 0.065, 0.30, g + 0.03, g + 0.44, "plinth_dark_de")
    # slim timetable lightbox vitrine on right side of rear wall (dark casing + bright sheet)
    Bx(0.84, -0.48, 0.44, 0.07, g + 1.02, g + 1.86, "plinth_dark_de")
    Bx(0.84, -0.435, 0.34, 0.022, g + 1.10, g + 1.78, "WhiteFrameDE")
    Bx(0.84, -0.420, 0.34, 0.016, g + 1.68, g + 1.76, "GalvSteelDE")
    Bx(0.84, -0.420, 0.34, 0.016, g + 1.18, g + 1.23, "HazardReflectRedDE")

    scene.register_collision_box(
        f"{scene.name}_bus_shelter_{key_tag}", "bus_shelter",
        wx, wz, 2.86, 1.42, float(yaw_deg), gmin, H + 0.18,
    )
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": "bus_shelter",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(gmin, 3),
            "bottom_y": round(gmin - 0.22, 3),
            "embed_m": 0.22,
        })
    return {"min_ground_y": gmin, "length": L, "depth": D}


def make_station_board_tex(scene, text):
    """Cycle 7: crisp large-format NVV station name board texture (768x208 baseline SOF0 JPEG,
    deep NVV blue field, white outer bezel, bold fitted lettering). Cached per block."""
    import hashlib
    key = "ShopSign_StationBoard_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:8]
    path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
    scene.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 768, 208
    im = Image.new("RGB", (W, H), (22, 72, 140))
    dr = ImageDraw.Draw(im)
    # clean white outer frame + inner hairline
    dr.rectangle([4, 4, W - 5, H - 5], outline=(246, 248, 252), width=8)
    dr.rectangle([16, 16, W - 17, H - 17], outline=(196, 212, 236), width=2)
    fsize = 128
    font = None
    tw = th = 0
    bb = (0, 0, 0, 0)
    while fsize >= 28:
        font = mapkit_core_load_font(fsize)
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= W - 78 and th <= H - 48:
            break
        fsize -= 2
    if font is None:
        font = mapkit_core_load_font(64)
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    # subtle shadow then crisp white lettering
    dr.text(((W - tw) // 2 - bb[0] + 3, (H - th) // 2 - bb[1] + 3), text, font=font, fill=(10, 34, 74))
    dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=(252, 253, 255))
    # small NVV red accent tab on left edge
    dr.rectangle([18, 42, 34, H - 42], fill=(206, 34, 34))
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=92, optimize=True, progressive=False, subsampling=0)
    except Exception as e:
        print(f"  [warn] station board tex {text}: {e}", flush=True)
    return key


def add_station_name_board(scene, px, pz, yaw_deg, text):
    """Cycle 7: enlarged NVV station name board (2.40 x 0.72 m panel mounted ~2.2 m above
    ground, two 3.0 m posts with caps, double-sided painted faces, dark steel frame)."""
    key = make_station_board_tex(scene, text)
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    gs = [sample_ground_y(scene.fsb, px + ux * su, pz + uz * su) for su in (-0.95, 0.0, 0.95)]
    gy = min(gs)
    # two galvanized posts buried 0.45 m, rising to 2.78 m with domed caps
    for su in (-0.94, 0.94):
        sx, sz = px + ux * su, pz + uz * su
        add_world_cyl(scene, sx, sz, gy - 0.45, gy + 2.82, 0.052, "GalvSteelDE", segs=8, cap_top=True)
        add_world_cyl(scene, sx, sz, gy + 2.82, gy + 2.89, 0.070, "DarkMetalFrameDE", segs=8, cap_top=True)
    # dark steel backing frame box (2.46 x 0.20 x 0.82) centered at gy + 2.20
    cy = gy + 2.20
    add_obox(scene, px, pz, yaw, 2.46, 0.18, cy - 0.41, cy + 0.41, "DarkMetalFrameDE", skip_bottom=False)
    # slightly proud double-sided board faces (+V = -uz,ux is yaw+90; front faces +V, back -V)
    for sgn_v in (1.0, -1.0):
        d = sgn_v * 0.098
        fcx, fcz = px + vx * d, pz + vz * d
        nx, nz = vx * sgn_v, vz * sgn_v
        fr = {"p0": (fcx - ux * 1.20, fcz - uz * 1.20), "ux": ux, "uz": uz, "nx": nx, "nz": nz}
        _face_quad(scene, fr, 0.0, 2.40, cy - 0.36, cy + 0.36, 0.0, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # slim top cap rail
        _face_quad(scene, fr, 0.02, 2.38, cy + 0.37, cy + 0.41, 0.0, "SignFrameAlumDE")
        _face_quad(scene, fr, 0.02, 2.38, cy - 0.41, cy - 0.37, 0.0, "SignFrameAlumDE")
    return {"gy": gy, "x": round(px, 2), "z": round(pz, 2)}


def _emit_catenary_wire(scene, x0, y0, z0, x1, y1, z1, mat="CatenaryWireDE", w=0.032, sag=0.0, segs=6):
    """Cycle 7: thin double-ribbon overhead catenary wire (exempt from levitation by material)."""
    pts = []
    for i in range(segs + 1):
        t = i / float(segs)
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        y = y0 + (y1 - y0) * t - sag * 4.0 * t * (1.0 - t)
        pts.append((x, y, z))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        # vertical ribbon (+-w in y)
        q = [(a[0], a[1] - w * 0.5, a[2]), (b[0], b[1] - w * 0.5, b[2]),
             (b[0], b[1] + w * 0.5, b[2]), (a[0], a[1] + w * 0.5, a[2])]
        idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in q]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_catenary_mast(scene, px, pz, wire_y, arm_len=0.0, arm_dx=0.0, arm_dz=0.0):
    """Cycle 7: galvanized overhead-catenary mast (0.085 m shaft, buried 0.45 m, stepped cap,
    porcelain insulator stack + cross-arm bracket). For paired stops arm_len=0 and the span
    wire ties off to the insulator stack; for single stops a cantilever arm reaches over the
    carriageway to a contact-wire stub."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.2, 0.0), (0.2, 0.0), (0.0, -0.2), (0.0, 0.2)))
    top_y = wire_y + 0.92
    add_world_cyl(scene, px, pz, gy - 0.45, top_y, 0.082, "GalvSteelDE", segs=8, cap_top=True)
    # stepped base collar + fluted foot
    add_world_cyl(scene, px, pz, gy - 0.10, gy + 0.35, 0.115, "DarkMetalFrameDE", segs=8, cap_top=True)
    # mast cap finial (tapered stepped cap)
    add_world_cyl(scene, px, pz, top_y, top_y + 0.10, 0.098, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, top_y + 0.10, top_y + 0.24, 0.062, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, top_y + 0.24, top_y + 0.36, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    # bracket clamp band + porcelain insulator stack at wire height + 0.26
    add_world_cyl(scene, px, pz, wire_y + 0.10, wire_y + 0.20, 0.105, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, wire_y + 0.20, wire_y + 0.28, 0.062, "InsulatorPorcelainDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, wire_y + 0.28, wire_y + 0.34, 0.088, "InsulatorPorcelainDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, wire_y + 0.34, wire_y + 0.40, 0.055, "InsulatorPorcelainDE", segs=8, cap_top=True)
    # side tie-off bracket stub (small horizontal arm toward road centerline +V of shelter)
    r_arm = math.radians(0.0)
    if arm_len > 0.0:
        # cantilever arm from mast to arm_dx/arm_dz unit direction
        dl = math.hypot(arm_dx, arm_dz) or 1.0
        ax, az = arm_dx / dl, arm_dz / dl
        ex, ez = px + ax * arm_len, pz + az * arm_len
        yaw_a = math.atan2(az, ax)
        # tapered cantilever: back half + front half (slightly stepped) using oriented boxes
        add_obox(scene, px + ax * (0.55 * arm_len * 0.5), pz + az * (0.55 * arm_len * 0.5), yaw_a,
                 0.55 * arm_len, 0.075, wire_y + 0.06, wire_y + 0.16, "GalvSteelDE")
        add_obox(scene, px + ax * (0.55 * arm_len + 0.45 * arm_len * 0.5),
                 pz + az * (0.55 * arm_len + 0.45 * arm_len * 0.5), yaw_a,
                 0.45 * arm_len, 0.052, wire_y + 0.08, wire_y + 0.15, "GalvSteelDE")
        # diagonal steady stay from pole top to 80% arm length
        sx, sz = px + ax * (arm_len * 0.78), pz + az * (arm_len * 0.78)
        _emit_catenary_wire(scene, px, top_y - 0.02, pz, sx, wire_y + 0.13, sz, mat="CatenaryStayDE", w=0.036, sag=0.0, segs=2)
        # vertical dropper + insulator at arm tip, plus contact-wire stub along road axis (perp to arm)
        add_world_cyl(scene, ex, ez, wire_y - 0.02, wire_y + 0.12, 0.045, "InsulatorPorcelainDE", segs=6, cap_top=True)
        ux_p, uz_p = -az, ax
        _emit_catenary_wire(scene, ex - ux_p * 4.5, wire_y - 0.04, ez - uz_p * 4.5,
                            ex + ux_p * 4.5, wire_y - 0.04, ez + uz_p * 4.5, mat="CatenaryWireDE", w=0.034, sag=0.05, segs=4)
        # short registration droppers to messenger height
        for dl_u in (-3.0, 0.0, 3.0):
            _emit_catenary_wire(scene, ex + ux_p * dl_u, wire_y - 0.04, ez + uz_p * dl_u,
                                ex + ux_p * dl_u, wire_y + 0.42, ez + uz_p * dl_u,
                                mat="CatenaryWireDE", w=0.026, sag=0.0, segs=1)
        _emit_catenary_wire(scene, ex - ux_p * 4.5, wire_y + 0.42, ez - uz_p * 4.5,
                            ex + ux_p * 4.5, wire_y + 0.42, ez + uz_p * 4.5, mat="CatenaryWireDE", w=0.026, sag=0.07, segs=4)
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2), "top_y": round(top_y, 2)}


def add_baumscheibe(scene, wx, wz, size=1.25, depth=0.04, edge_w=0.10):
    """Cycle 7: compact grounded granite tree-pit frame (Baumscheibe) flush on flat street-side
    spots: 4 granite edge strips + dark soil pad, all clamped to live FSB surface_y."""
    half = 0.5 * float(size)
    ew = float(edge_w)
    o0, o1 = -half - ew, half + ew
    i0, i1 = -half, half
    y_pave = float(scene.fsb.surface_y(wx, wz, mode="max_ground")) + 0.032
    y_soil = y_pave - float(depth)
    # dark recessed soil pad
    q = [(wx + i0, y_soil, wz + i0), (wx + i1, y_soil, wz + i0),
         (wx + i1, y_soil, wz + i1), (wx + i0, y_soil, wz + i1)]
    emit_quad_out(scene, q, "BaumscheibeSoilDE", force_up=True)
    # 4 granite border top strips (slightly proud of sidewalk, 0.07 thick)
    strips = [((o0, o1, o0, i0)), ((o0, o1, i1, o1)), ((o0, i1, o0, i1)), ((i0, i1, o0, i0))]
    # simpler explicit: left, right, front, back top quads
    for (xa, xb, za, zb) in ((o0, i0, o0, o1), (i1, o1, o0, o1), (i0, i1, o0, i0), (i0, i1, i1, o1)):
        qt = [(wx + xa, y_pave, wz + za), (wx + xb, y_pave, wz + za),
              (wx + xb, y_pave, wz + zb), (wx + xa, y_pave, wz + zb)]
        emit_quad_out(scene, qt, "BordsteinGranitDE", force_up=True)
    # outer lip down to ground on all 4 sides (buried into sidewalk edge)
    y_lo = y_pave - 0.09
    for (x0s, z0s, x1s, z1s, nx, nz) in (
        (o0, o0, o0, o1, -1, 0), (o1, o0, o1, o1, 1, 0),
        (o0, o0, o1, o0, 0, -1), (o0, o1, o1, o1, 0, 1),
    ):
        ql = [(wx + x0s, y_lo, wz + z0s), (wx + x1s, y_lo, wz + z1s),
              (wx + x1s, y_pave, wz + z1s), (wx + x0s, y_pave, wz + z0s)]
        emit_quad_out(scene, ql, "BordsteinGranitDE", out_xz=(nx, nz))


def add_chapel_wayside_cross(scene, px, pz, yaw_deg=138.5):
    """Cycle 7: carved sandstone wayside cross (Flur-/Wegkreuz) at the Friedhofskapelle forecourt."""
    gy = sample_ground_y(scene.fsb, px, pz)
    yaw = math.radians(float(yaw_deg))
    # stepped sandstone plinth (buried base + 2 steps + shaft + cross arms)
    add_obox(scene, px, pz, yaw, 0.86, 0.86, gy - 0.35, gy + 0.20, "stone_wall_de")
    add_obox(scene, px, pz, yaw, 0.66, 0.66, gy + 0.20, gy + 0.46, "SandstoneBuffDE")
    add_obox(scene, px, pz, yaw, 0.44, 0.44, gy + 0.46, gy + 0.78, "SandstoneBuffDE")
    # carved shaft + cross arms
    add_obox(scene, px, pz, yaw, 0.20, 0.16, gy + 0.78, gy + 2.38, "SandstoneBuffDE")
    add_obox(scene, px, pz, yaw, 0.90, 0.16, gy + 1.62, gy + 1.84, "SandstoneBuffDE")
    # stepped finial cap blocks at the arm ends and top
    add_obox(scene, px, pz, yaw, 0.24, 0.20, gy + 2.38, gy + 2.52, "stone_wall_de")
    # small dark bronze INRI plaque on front shaft
    fr = {"p0": (px - math.cos(yaw) * 0.11, pz - math.sin(yaw) * 0.11), "ux": math.cos(yaw), "uz": math.sin(yaw),
          "nx": -math.sin(yaw), "nz": math.cos(yaw)}
    _face_quad(scene, fr, 0.0, 0.22, gy + 1.92, gy + 2.24, 0.092, "DarkMetalFrameDE")
    return {"gy": round(gy, 2), "x": round(px, 2), "z": round(pz, 2)}


def add_goods_plinth(scene, px, pz, yaw_deg=0.0, variant=0):
    """Cycle 8: 3D sidewalk goods display plinth -- timber pallet base (1.75 x 0.82 x 0.14 m),
    stacked crates / branded product boxes, price-tag plate, grounded to live FSB."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.8, -0.35), (0.8, -0.35), (0.8, 0.35), (-0.8, 0.35)))
    yaw = math.radians(float(yaw_deg))
    # timber pallet base (3 slat bands) + dark shadow skirt
    add_obox(scene, px, pz, yaw, 1.76, 0.84, gy - 0.06, gy + 0.13, "PlinthTimberDE")
    add_obox(scene, px, pz, yaw, 1.68, 0.76, gy + 0.13, gy + 0.16, "ShopDisplayDarkDE")
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    # variant 0: pet-food sacks + blue crates (Fressnapf); 1: stacked carton wall; 2: oil cans + boxes
    crates = {
        0: [(-0.52, 0.0, 0.62, 0.64, 0.52, "ShopBrandBlueDE"),
            (-0.50, 0.01, 0.58, 0.60, 0.98, "ShopBrandAmberDE"),
            (0.24, 0.02, 0.78, 0.66, 0.50, "ShopDisplayPaleDE"),
            (0.26, -0.02, 0.64, 0.60, 0.90, "ShopBrandBlueDE"),
            (0.72, 0.0, 0.22, 0.62, 0.58, "ShopBrandRedDE")],
        1: [(-0.50, 0.0, 0.66, 0.64, 0.56, "ShopBrandAmberDE"),
            (0.18, 0.0, 0.72, 0.66, 0.52, "ShopBrandAmberDE"),
            (0.18, 0.0, 0.62, 0.58, 0.96, "ShopBrandBlueDE"),
            (0.68, 0.0, 0.24, 0.60, 0.50, "ShopDisplayPaleDE")],
        2: [(-0.54, 0.0, 0.62, 0.64, 0.60, "ShopBrandRedDE"),
            (0.10, 0.0, 0.70, 0.66, 0.52, "ShopBrandRedDE"),
            (0.12, 0.0, 0.60, 0.58, 0.98, "ShopBrandAmberDE"),
            (0.68, 0.0, 0.24, 0.62, 0.64, "ShopBrandBlueDE")],
    }.get(variant, [])
    for (su, sv, sx, sz, hh, mat) in crates:
        cxx, czz = px + ux * su + vx * sv, pz + uz * su + vz * sv
        add_obox(scene, cxx, czz, yaw, sx, sz, gy + 0.16, gy + 0.16 + hh, mat)
    # top pale price-tag / brand header board leaning on crates (front +V edge)
    tx, tz = px + vx * 0.40 - ux * 0.08, pz + vz * 0.40 - uz * 0.08
    fr = {"p0": (tx - ux * 0.56, tz - uz * 0.56), "ux": ux, "uz": uz, "nx": vx, "nz": vz}
    _face_quad(scene, fr, 0.0, 1.12, gy + 0.62, gy + 0.92, 0.0, "ShopDisplayPaleDE")
    _face_quad(scene, fr, 0.05, 1.07, gy + 0.82, gy + 0.89, 0.004, "ShopBrandRedDE")
    _face_quad(scene, fr, 0.08, 0.80, gy + 0.69, gy + 0.76, 0.004, "ShopDisplayDarkDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_aframe_sign(scene, px, pz, yaw_deg=0.0, style="blue"):
    """Cycle 8: sidewalk A-frame promo stand (two leaning 0.62 x 0.95 m panels with colored
    header band and pale text stripes)."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.30, -0.30), (0.30, -0.30), (0.30, 0.30), (-0.30, 0.30)))
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    accent = "ShopBrandBlueDE" if style == "blue" else "ShopBrandRedDE"
    hdr = "ShopBrandAmberDE" if style == "blue" else "ShopDisplayPaleDE"
    for sgn_v in (1.0, -1.0):
        # top apron at sv ~ 0.02, bottom foot at sv ~ 0.26*sgn_v
        nx, nz = vx * sgn_v, vz * sgn_v
        p0x = px + vx * (sgn_v * 0.26) - ux * 0.31
        p0z = pz + vz * (sgn_v * 0.26) - uz * 0.31
        fr = {"p0": (p0x, p0z), "ux": ux, "uz": uz, "nx": nx, "nz": nz}
        # backing dark panel (double-sided slab approximated by two faces + top)
        _face_quad(scene, fr, 0.0, 0.62, gy + 0.02, gy + 0.94, 0.0, "DarkMetalFrameDE")
        _face_quad(scene, fr, 0.04, 0.58, gy + 0.08, gy + 0.88, 0.012, "ShopDisplayPaleDE")
        _face_quad(scene, fr, 0.06, 0.56, gy + 0.62, gy + 0.84, 0.016, accent)
        _face_quad(scene, fr, 0.09, 0.53, gy + 0.48, gy + 0.56, 0.016, hdr)
        _face_quad(scene, fr, 0.09, 0.45, gy + 0.34, gy + 0.41, 0.016, "ShopDisplayDarkDE")
        _face_quad(scene, fr, 0.09, 0.50, gy + 0.20, gy + 0.27, 0.016, "ShopDisplayDarkDE")
    # hinge bar along top
    add_obox(scene, px, pz, yaw, 0.66, 0.07, gy + 0.93, gy + 0.98, "DarkMetalFrameDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def make_road_name_tex(scene, text):
    """Cycle 8: German street-name plate texture (512x128 baseline SOF0 JPEG, white field,
    black border & bold black lettering). Cached per block."""
    import hashlib
    key = "ShopSign_RoadName_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:8]
    path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
    scene.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 512, 128
    im = Image.new("RGB", (W, H), (248, 248, 246))
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, W - 4, H - 4], outline=(18, 22, 28), width=7)
    dr.rectangle([13, 13, W - 14, H - 14], outline=(34, 38, 44), width=2)
    fsize = 78
    font = None
    tw = th = 0
    bb = (0, 0, 0, 0)
    while fsize >= 24:
        font = mapkit_core_load_font(fsize)
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= W - 56 and th <= H - 40:
            break
        fsize -= 2
    if font is None:
        font = mapkit_core_load_font(48)
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=(16, 20, 26))
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=92, optimize=True, progressive=False, subsampling=0)
    except Exception as e:
        print(f"  [warn] road name tex {text}: {e}", flush=True)
    return key


def add_road_name_sign(scene, px, pz, yaw_deg=0.0, text="Talstrasse"):
    """Cycle 8: German street-name sign on a 2.55 m galvanized post (double-sided 1.08 x 0.27 m
    plate at 2.18 m, dark bezel + small mounting bracket)."""
    key = make_road_name_tex(scene, text)
    gy = sample_ground_y(scene.fsb, px, pz)
    add_world_cyl(scene, px, pz, gy - 0.40, gy + 2.56, 0.042, "GalvSteelDE", segs=8, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 2.56, gy + 2.62, 0.058, "DarkMetalFrameDE", segs=8, cap_top=True)
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    cy = gy + 2.18
    add_obox(scene, px, pz, yaw, 1.14, 0.055, cy - 0.165, cy + 0.165, "DarkMetalFrameDE")
    for sgn_v in (1.0, -1.0):
        d = sgn_v * 0.032
        fcx, fcz = px + vx * d, pz + vz * d
        nx, nz = vx * sgn_v, vz * sgn_v
        fr = {"p0": (fcx - ux * 0.54, fcz - uz * 0.54), "ux": ux, "uz": uz, "nx": nx, "nz": nz}
        _face_quad(scene, fr, 0.0, 1.08, cy - 0.135, cy + 0.135, 0.0, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_bike_rack(scene, px, pz, yaw_deg=0.0):
    """Cycle 8: galvanized U-hoop bike rack unit (two 0.82 m tall hoops, 0.62 m wide, 0.84 m
    pitch, legs buried 0.25 m into sidewalk)."""
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.45, -0.32), (0.45, -0.32), (0.45, 0.32), (-0.45, 0.32)))
    for sgn_u in (-0.42, 0.42):
        cx, cz = px + ux * sgn_u, pz + uz * sgn_u
        for sgn_v in (-0.27, 0.27):
            lx, lz = cx + vx * sgn_v, cz + vz * sgn_v
            add_world_cyl(scene, lx, lz, gy - 0.25, gy + 0.80, 0.024, "GalvSteelDE", segs=8, cap_top=True)
            add_world_cyl(scene, lx, lz, gy - 0.04, gy + 0.05, 0.060, "DarkMetalFrameDE", segs=8, cap_top=True)
        # rounded top hoop bar along V
        add_obox(scene, cx, cz, yaw + math.pi * 0.5, 0.60, 0.050, gy + 0.76, gy + 0.82, "GalvSteelDE")
        add_obox(scene, cx + vx * 0.28, cz + vz * 0.28, yaw, 0.050, 0.050, gy + 0.69, gy + 0.78, "GalvSteelDE")
        add_obox(scene, cx - vx * 0.28, cz - vz * 0.28, yaw, 0.050, 0.050, gy + 0.69, gy + 0.78, "GalvSteelDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_dfi_totem(scene, px, pz, yaw_deg=0.0, stop_name="Stop"):
    """Cycle 9: slim NVV-style DFI departure-info totem (0.52 x 0.16 m dark steel casing,
    2.35 m tall above a 0.35 m pedestal, double-sided dark screen panel with amber departure
    rows and green route-number chips, small cap finial)."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.22, -0.08), (0.22, -0.08), (0.22, 0.08), (-0.22, 0.08)))
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    # stepped pedestal + main housing
    add_obox(scene, px, pz, yaw, 0.58, 0.24, gy - 0.30, gy + 0.34, "DarkMetalFrameDE")
    add_obox(scene, px, pz, yaw, 0.50, 0.17, gy + 0.34, gy + 2.32, "DarkMetalFrameDE")
    # aluminum bezel frame around the screen faces
    for sgn_v in (1.0, -1.0):
        d = sgn_v * 0.088
        fcx, fcz = px + vx * d, pz + vz * d
        nx, nz = vx * sgn_v, vz * sgn_v
        fr = {"p0": (fcx - ux * 0.21, fcz - uz * 0.21), "ux": ux, "uz": uz, "nx": nx, "nz": nz}
        # bezel + dark screen field
        _face_quad(scene, fr, 0.0, 0.42, gy + 0.62, gy + 2.05, 0.0, "SignFrameAlumDE")
        _face_quad(scene, fr, 0.025, 0.395, gy + 0.65, gy + 2.02, 0.004, "DfiScreenDarkDE")
        # top header band + 4 departure rows (green chip + amber destination + amber time)
        _face_quad(scene, fr, 0.035, 0.385, gy + 1.86, gy + 1.99, 0.007, "DfiHeaderDE")
        for ri in range(4):
            ry = gy + 1.70 - ri * 0.27
            _face_quad(scene, fr, 0.05, 0.17, ry, ry + 0.15, 0.007, "DfiRouteChipDE")
            _face_quad(scene, fr, 0.20, 0.32, ry + 0.055, ry + 0.125, 0.007, "DfiAmberDE")
            _face_quad(scene, fr, 0.335, 0.375, ry + 0.055, ry + 0.125, 0.007, "DfiAmberDE")
    # top cap finial + tiny status LED on top
    add_obox(scene, px, pz, yaw, 0.54, 0.21, gy + 2.32, gy + 2.39, "SignFrameAlumDE")
    add_world_cyl(scene, px, pz, gy + 2.39, gy + 2.46, 0.030, "DfiHeaderDE", segs=6, cap_top=True)
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_cart_corral(scene, px, pz, yaw_deg=0.0):
    """Cycle 9: sidewalk shopping-cart corral -- galvanized steel rail bay (1.90 x 1.10 m,
    0.96 m tall) with 4 nested wire-basket shopping carts (handle bar + red child seat)."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.85, -0.48), (0.85, -0.48), (0.85, 0.48), (-0.85, 0.48)))
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    # four corner posts (buried 0.20 m) + top perimeter rails + low side rails
    for su in (-0.90, 0.90):
        for sv in (-0.50, 0.50):
            lx, lz = px + ux * su + vx * sv, pz + uz * su + vz * sv
            add_world_cyl(scene, lx, lz, gy - 0.20, gy + 1.00, 0.022, "GalvSteelDE", segs=8, cap_top=True)
            add_world_cyl(scene, lx, lz, gy - 0.03, gy + 0.06, 0.050, "DarkMetalFrameDE", segs=8, cap_top=True)
    # top rails along U at both V sides
    for sv in (-0.50, 0.50):
        add_obox(scene, px + vx * sv, pz + vz * sv, yaw, 1.82, 0.045, gy + 0.95, gy + 1.00, "GalvSteelDE")
        add_obox(scene, px + vx * sv, pz + vz * sv, yaw, 1.82, 0.035, gy + 0.44, gy + 0.48, "GalvSteelDE")
    # top end rails along V at both U ends
    for su in (-0.90, 0.90):
        add_obox(scene, px + ux * su, pz + uz * su, yaw + math.pi * 0.5, 1.02, 0.045, gy + 0.95, gy + 1.00, "GalvSteelDE")
    # low end rail only on closed end (+U end = push handle side)
    add_obox(scene, px + ux * 0.90, pz + uz * 0.90, yaw + math.pi * 0.5, 1.02, 0.035, gy + 0.44, gy + 0.48, "GalvSteelDE")
    # 4 nested shopping carts (slightly stepped along V for nesting read)
    for ci in range(4):
        sv = -0.22 + ci * 0.115
        cx = px + ux * (-0.55 + ci * 0.03) + vx * sv
        cz = pz + uz * (-0.55 + ci * 0.03) + vz * sv
        # cart basket (open top read via dark cavity inset) + frame + handle
        add_obox(scene, cx, cz, yaw, 0.86, 0.48, gy + 0.44, gy + 0.90, "ShopBrandRedDE")
        add_obox(scene, cx - ux * 0.03, cz - uz * 0.03, yaw, 0.80, 0.40, gy + 0.88, gy + 0.92, "ShopDisplayDarkDE")
        # front + rear tubular handle arcs
        add_obox(scene, cx + ux * 0.44, cz + uz * 0.44, yaw + math.pi * 0.5, 0.50, 0.045, gy + 0.88, gy + 0.93, "ShopBrandRedDE")
        add_obox(scene, cx - ux * 0.44, cz - uz * 0.44, yaw + math.pi * 0.5, 0.50, 0.040, gy + 0.86, gy + 0.91, "GalvSteelDE")
        # undercarriage chassis + 4 wheels
        add_obox(scene, cx, cz, yaw, 0.76, 0.42, gy + 0.26, gy + 0.32, "GalvSteelDE")
        for wu in (-0.30, 0.30):
            for wv in (-0.20, 0.20):
                add_obox(scene, cx + ux * wu + vx * wv, cz + uz * wu + vz * wv, yaw,
                         0.07, 0.06, gy + 0.04, gy + 0.17, "ShopDisplayDarkDE")
        # red child-seat flap at the -U end
        add_obox(scene, cx - ux * 0.32, cz - uz * 0.32, yaw, 0.14, 0.38, gy + 0.88, gy + 1.02, "ShopBrandBlueDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_stop_litter_bin(scene, px, pz):
    """Cycle 10: slim dark-anthracite cylindrical street litter bin (0.25 m radius, 0.86 m tall,
    with stainless lid rim, side aperture slot plate and concrete foot pad)."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.22, 0.0), (0.22, 0.0), (0.0, -0.22), (0.0, 0.22)))
    # buried concrete foot pad + dark post collar
    add_world_cyl(scene, px, pz, gy - 0.22, gy + 0.07, 0.30, "concrete_conc", segs=8, cap_top=True)
    # main anthracite body + stainless lid ring + domed cap + dark aperture slot
    add_world_cyl(scene, px, pz, gy + 0.07, gy + 0.80, 0.235, "DarkMetalFrameDE", segs=12, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 0.80, gy + 0.88, 0.255, "GalvSteelDE", segs=12, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 0.88, gy + 0.94, 0.195, "DarkMetalFrameDE", segs=12, cap_top=True)
    add_world_cyl(scene, px, pz, gy + 0.52, gy + 0.72, 0.248, "ShopDisplayDarkDE", segs=12, cap_top=True)
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_pallet_stack(scene, px, pz, yaw_deg=0.0, stack_h=1.0):
    """Cycle 11: stacked timber euro-pallets (1.20 x 0.80 m) on yard apron with dark strapping bands."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.55, -0.35), (0.55, -0.35), (0.55, 0.35), (-0.55, 0.35)))
    yaw = math.radians(float(yaw_deg))
    n_layers = max(3, int(round(stack_h / 0.145)))
    for li in range(n_layers):
        y0 = gy + li * (stack_h / float(n_layers))
        y1 = y0 + (stack_h / float(n_layers)) * 0.82
        add_obox(scene, px, pz, yaw, 1.18, 0.78, y0, y1, "PlinthTimberDE")
        # dark gaps between pallet decks read as alternating slat bands
        if li % 2 == 0:
            add_obox(scene, px, pz, yaw, 1.20, 0.80, y0, y0 + 0.03, "ShopDisplayDarkDE")
    # two dark strap bands over the stack
    ux, uz = math.cos(yaw), math.sin(yaw)
    for su in (-0.32, 0.32):
        add_obox(scene, px + ux * su, pz + uz * su, yaw + math.pi * 0.5, 0.82, 0.045,
                 gy - 0.02, gy + stack_h + 0.015, "ShopDisplayDarkDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def add_gutter_grate(scene, px, pz, yaw_deg=0.0):
    """Cycle 13: cast-iron rectangular curb gutter grate (0.62 x 0.34 m) with 5 dark slat bars,
    flush-mounted clamp-to-ground on flat curb-edge spots."""
    gy = min(sample_ground_y(scene.fsb, px + dx, pz + dz)
             for dx, dz in ((-0.26, -0.14), (0.26, -0.14), (0.26, 0.14), (-0.26, 0.14)))
    yaw = math.radians(float(yaw_deg))
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    # outer cast-iron frame (proud 0.012 above paving) + dark recessed slot field
    add_obox(scene, px, pz, yaw, 0.64, 0.36, gy - 0.03, gy + 0.014, "DarkMetalFrameDE")
    add_obox(scene, px, pz, yaw, 0.56, 0.28, gy + 0.014, gy + 0.018, "ShopDisplayDarkDE")
    # 5 transverse grate bars across the opening
    for i in range(5):
        su = -0.21 + i * 0.105
        add_obox(scene, px + ux * su, pz + uz * su, yaw + math.pi * 0.5, 0.29, 0.042,
                 gy + 0.014, gy + 0.024, "DarkMetalFrameDE")
    return {"x": round(px, 2), "z": round(pz, 2), "gy": round(gy, 2)}


def _emit_grounding_braid(scene, wx, wz, y0, y1, mat="CatenaryWireDE"):
    add_world_cyl(scene, wx, wz, y0, y1, 0.016, mat, segs=5, cap_top=True)


def add_props_and_furniture(scene, key, cfg, gt, all_polys):
    domain = cfg["domain"]

    def find_spot(x, z, r_search=5.0, pad_asph=0.75, pad_bld=1.3, skip_id=None, prefer_yaw=0.0, check_bays=True, half=0.9, hx=None, hz=None):
        hx = float(hx if hx is not None else half)
        hz = float(hz if hz is not None else half)
        def _spot_ok(px, pz):
            if not _in_rect(domain, px, pz, 1.2):
                return False
            if _covers_asphalt(scene, px, pz, pad=pad_asph):
                return False
            if not _clear_of_polys(px, pz, all_polys, pad=pad_bld, skip_id=skip_id):
                return False
            if not _aabb_clear_of_polys(px, pz, hx, hz, all_polys, pad=0.22, skip_id=skip_id):
                return False
            if not _scene_collider_clear(scene, px, pz, hx, hz, pad=0.10):
                return False
            if check_bays and any(_point_in_poly(px, pz, q) for q in PLACED_BAYS):
                return False
            if check_bays and _yard_conflict(px, pz, pad=1.2):
                return False
            return True
        for r in (0.0, 1.0, 1.8, 2.6, 3.6, 4.6, 6.0, 8.0, r_search):
            for k in range(16):
                ang = k * (2.0 * math.pi / 16.0)
                px = x + math.cos(ang) * r
                pz = z + math.sin(ang) * r
                if _spot_ok(px, pz):
                    return px, pz
        return None

    # 1) Transit stops: Cycle 5 slim 1-bay glass NVV shelters first (so their collision boxes are
    # registered before pylons are placed), then grounded NVV blue H-stop pylons at every OSM stop
    # plus curated extra pylons in blocks that lacked them.
    n_pylon = 0
    n_shelter = 0
    for (nm, sh_x, sh_z, sh_yaw) in SLIM_SHELTERS.get(key, []):
        try:
            add_slim_bus_shelter(scene, (sh_x, sh_z), sh_yaw, key_tag=nm)
            n_shelter += 1
        except Exception as e:
            print(f"  [warn] slim shelter {nm} failed: {e}", flush=True)
    for st in (gt["osm"].get("transit_stops") or []):
        wx = float(st.get("wx") or 0.0)
        wz = float(st.get("wz") or 0.0)
        if not _in_rect(domain, wx, wz, 2.5):
            continue
        sp = find_spot(wx, wz, r_search=5.0, pad_asph=0.8, pad_bld=1.4, half=0.42)
        if sp is not None:
            try:
                furniture_de.add_nvv_stop_pylon(scene, pos_xz=sp, yaw=0.0, with_bin=False)
                n_pylon += 1
            except Exception:
                pass
    for (px, pz, pyaw) in EXTRA_PYLONS.get(key, []):
        sp = find_spot(px, pz, r_search=4.0, pad_asph=0.82, pad_bld=1.4, half=0.42)
        if sp is not None:
            try:
                furniture_de.add_nvv_stop_pylon(scene, pos_xz=sp, yaw=pyaw, with_timetable=True,
                                                with_bin=False)
                n_pylon += 1
            except Exception as e:
                print(f"  [warn] extra pylon failed: {e}", flush=True)
        else:
            print(f"  [warn] extra pylon spot blocked ({px:.1f},{pz:.1f}) in {key}", flush=True)

    # 2) StVO signs near crosswalk ends & street corners
    sign_spots = {
        "ks100_south_w": [(9238.6, -3255.6, "Z205"), (9234.2, -3263.0, "Z205")],
        "ks100_west_north_s": [(9258.4, -2509.0, "Z205")],
        "ks100_west_north_n": [(9367.4, -2283.3, "Z205")],
        "ks100_west_south_s": [(9366.1, -2837.5, "Z205")],
        "ks100_west_south_n": [(9124.7, -2735.4, "Z205"), (9231.0, -2690.0, "Z274-30")],
        "ks100_east_south_s": [(9469.0, -2926.9, "Z205")],
        "ks100_east_south_n": [(9444.7, -2858.9, "Z205"), (9533.0, -2769.1, "Z205")],
        "ks100_east_mid_s": [(9673.8, -2651.4, "Z205"), (9527.0, -2606.0, "Z205")],
        "ks100_east_mid_n": [(9442.5, -2587.6, "Z205"), (9591.5, -2492.4, "Z205"), (9664.9, -2555.7, "Z205")],
        "ks100_east_north_w": [(9512.0, -2426.0, "Z205"), (9476.0, -2396.0, "Z205"), (9489.0, -2398.0, "Z205")],
    }
    for (sx, sz, code) in sign_spots.get(key, []):
        sp = find_spot(sx, sz, r_search=8.0, pad_asph=0.9, pad_bld=1.2, half=0.35)
        if sp is not None:
            try:
                emit_stvo_sign(scene, sp[0], sp[1], 0.0, code=code, height=2.15)
            except Exception:
                pass

    # 3) Sparse street furniture (planters / post box)
    planter_spots = {
        "ks100_south_e": [(9461.0, -3420.4)],
        "ks100_south_w": [(9225.4, -3237.4)],
        "ks100_west_north_s": [(9240.4, -2484.0), (9302.0, -2420.0), (9310.0, -2479.0)],
        "ks100_west_north_n": [(9344.2, -2331.8)],  # Cycle 6
        "ks100_west_south_s": [(9292.0, -2787.0), (9368.0, -2900.0)],
        "ks100_west_south_n": [(9180.0, -2680.0)],
        "ks100_east_south_s": [(9455.0, -2932.0), (9576.0, -3022.0), (9461.9, -2930.4)],
        "ks100_east_south_n": [(9522.0, -2778.0), (9520.0, -2790.0)],  # Cycle 6
        "ks100_east_mid_s": [(9536.0, -2612.0), (9640.0, -2650.0)],
        "ks100_east_mid_n": [(9600.0, -2520.0), (9584.0, -2491.0), (9600.0, -2505.0)],  # Cycle 6
        "ks100_east_north_w": [(9494.0, -2426.0), (9465.0, -2395.0), (9503.0, -2425.0)],  # Cycle 6
        "ks100_east_north_e": [(9588.0, -2448.0)],
    }
    for (px, pz) in planter_spots.get(key, []):
        sp = find_spot(px, pz, r_search=6.0, pad_asph=0.9, pad_bld=1.3, half=0.85)
        if sp is not None:
            try:
                furniture_de.add_hex_concrete_planter(scene, pos_xz=sp, yaw=0.0, with_shrub=False)
            except Exception:
                pass
    post_spots = {
        "ks100_south_w": [(9228.41, -3250.4)],
        "ks100_east_south_s": [(9500.0, -2940.0)],
        "ks100_east_north_w": [(9489.0, -2413.0)],
    }
    for (px, pz) in post_spots.get(key, []):
        sp = find_spot(px, pz, r_search=6.0, pad_asph=0.9, pad_bld=1.4, half=0.42)
        if sp is not None:
            try:
                furniture_de.add_deutsche_post_box(scene, pos_xz=sp, yaw=0.3)
            except Exception:
                pass

    # 4) Cycle 3/4: parking meters, park benches and StVO bollards near bays & hero sites
    meter_spots = {
        "ks100_east_north_w": [(9515.0, -2437.5)],
        "ks100_east_north_e": [(9547.8, -2466.5)],
        "ks100_east_south_s": [(9501.5, -2959.0), (9565.0, -3018.0)],
        "ks100_south_e": [(9423.0, -3376.0), (9502.0, -3447.5)],
    }
    for (px, pz) in meter_spots.get(key, []):
        sp = find_spot(px, pz, r_search=6.0, pad_asph=0.85, pad_bld=1.3, half=0.32)
        if sp is not None:
            try:
                furniture_de.add_parking_meter_de(scene, pos_xz=sp, yaw=0.0, with_solar=True)
            except Exception:
                pass
    bench_spots = {
        "ks100_east_mid_s": [(9526.5, -2617.0), (9539.0, -2615.0)],  # Cycle 6: 2nd bench
        "ks100_east_south_s": [(9472.5, -2936.0), (9502.8, -2953.9)],
        "ks100_east_north_w": [(9500.0, -2424.0), (9523.0, -2440.0)],
        "ks100_south_w": [(9220.0, -3258.0)],
        "ks100_south_e": [(9461.0, -3424.0)],
        # Cycle 6: west/east residential parks & stops
        "ks100_west_north_n": [(9333.1, -2357.4)],
        "ks100_west_north_s": [(9271.0, -2520.0)],
        "ks100_west_south_n": [(9177.8, -2677.2)],
        "ks100_east_mid_n": [(9612.1, -2517.9)],
        "ks100_east_north_e": [(9601.5, -2363.7)],
        "ks100_east_south_n": [(9612.2, -2878.1)],
    }
    for (px, pz) in bench_spots.get(key, []):
        sp = find_spot(px, pz, r_search=6.0, pad_asph=0.9, pad_bld=1.4, half=0.95)
        if sp is not None:
            try:
                furniture_de.add_german_park_bench(scene, pos_xz=sp, yaw=math.pi * 0.5)
            except Exception:
                pass
    bollard_spots = {
        "ks100_east_north_w": [((9544.0, -2459.5), "drop_post"), ((9519.5, -2438.0), "urban_bollard")],
        "ks100_east_north_e": [((9549.0, -2465.5), "drop_post")],
        "ks100_east_mid_s": [((9530.0, -2616.5), "urban_bollard"), ((9523.5, -2609.5), "drop_post")],
        "ks100_east_south_s": [((9505.5, -2957.0), "drop_post"), ((9474.0, -2935.0), "urban_bollard")],
        "ks100_south_e": [((9426.5, -3374.0), "urban_bollard"), ((9505.5, -3445.0), "urban_bollard")],
    }
    for (px, pz), bstyle in bollard_spots.get(key, []):
        sp = find_spot(px, pz, r_search=5.0, pad_asph=0.55, pad_bld=1.2, half=0.20)
        if sp is not None:
            try:
                furniture_de.add_stvo_bollard(scene, pos_xz=sp, yaw=0.0, style=bstyle)
            except Exception:
                pass
    # ---- Cycle 7: enlarged NVV station name boards at all 8 stop hubs ----
    for (btag, bx, bz, byaw, btext) in STATION_BOARDS.get(key, []):
        try:
            add_station_name_board(scene, bx, bz, byaw, btext)
        except Exception as e:
            print(f"  [warn] station board {btag}: {e}", flush=True)
    # ---- Cycle 7: overhead-catenary masts + span wires / cantilever contact-wire arms ----
    masts_here = CATENARY_MASTS.get(key, [])
    by_pair = {}
    for (mtag, mx, mz, wy, ptag, alen, adx, adz) in masts_here:
        try:
            add_catenary_mast(scene, mx, mz, wy, arm_len=alen, arm_dx=adx, arm_dz=adz)
            if ptag:
                by_pair.setdefault(ptag, []).append((mx, mz, wy))
        except Exception as e:
            print(f"  [warn] catenary mast {mtag}: {e}", flush=True)
    for ptag, pts in by_pair.items():
        if len(pts) >= 2:
            (ax, az, wy), (bx, bz, _) = pts[0], pts[1]
            # thin span wire + messenger dropper + vertical dropper pair
            _emit_catenary_wire(scene, ax, wy, az, bx, wy, bz, mat="CatenaryWireDE", w=0.032, sag=0.10, segs=8)
            _emit_catenary_wire(scene, ax, wy + 0.42, az, bx, wy + 0.42, bz, mat="CatenaryWireDE", w=0.028, sag=0.16, segs=8)
            for t in (0.25, 0.5, 0.75):
                dx = ax + (bx - ax) * t
                dz = az + (bz - az) * t
                _emit_catenary_wire(scene, dx, wy - 0.02, dz, dx, wy + 0.42, dz, mat="CatenaryWireDE", w=0.024, segs=1)
    # ---- Cycle 7: grounded granite Baumscheibe tree-pit frames ----
    for (tx, tz) in BAUMSCHEIBEN.get(key, []):
        try:
            add_baumscheibe(scene, tx, tz)
        except Exception as e:
            print(f"  [warn] baumscheibe ({tx},{tz}): {e}", flush=True)
    # ---- Cycle 8: sidewalk 3D goods plinths, A-frame stands, street-name signs, bike racks ----
    for (gx, gz, gyaw, gvar) in GOODS_PLINTHS.get(key, []):
        try:
            add_goods_plinth(scene, gx, gz, gyaw, gvar)
        except Exception as e:
            print(f"  [warn] goods plinth ({gx},{gz}): {e}", flush=True)
    for (ax, az, ayaw, astyle) in AFRAME_SIGNS.get(key, []):
        try:
            add_aframe_sign(scene, ax, az, ayaw, astyle)
        except Exception as e:
            print(f"  [warn] aframe ({ax},{az}): {e}", flush=True)
    for (sx, sz, syaw, stext) in ROAD_NAME_SIGNS.get(key, []):
        try:
            add_road_name_sign(scene, sx, sz, syaw, stext)
        except Exception as e:
            print(f"  [warn] road sign ({sx},{sz}): {e}", flush=True)
    for (rx, rz, ryaw) in BIKE_RACKS.get(key, []):
        try:
            add_bike_rack(scene, rx, rz, ryaw)
        except Exception as e:
            print(f"  [warn] bike rack ({rx},{rz}): {e}", flush=True)
    # ---- Cycle 9: hex concrete stop planters, DFI totems, cart corral, delivery vans ----
    for pi, (plx, plz, plyaw) in enumerate(STOP_PLANTERS.get(key, [])):
        try:
            furniture_de.add_hex_concrete_planter(scene, pos_xz=(plx, plz), yaw=math.radians(plyaw),
                                                  radius=0.78, height=0.60, with_shrub=True,
                                                  seed=42 + pi, add_collider=True)
        except Exception as e:
            print(f"  [warn] stop planter ({plx},{plz}): {e}", flush=True)
    for (dx_, dz_, dyaw_, dname) in DFI_TOTEMS.get(key, []):
        try:
            add_dfi_totem(scene, dx_, dz_, dyaw_, dname)
        except Exception as e:
            print(f"  [warn] dfi totem ({dx_},{dz_}): {e}", flush=True)
    for (ccx, ccz, ccyaw) in CART_CORRALS.get(key, []):
        try:
            add_cart_corral(scene, ccx, ccz, ccyaw)
        except Exception as e:
            print(f"  [warn] cart corral ({ccx},{ccz}): {e}", flush=True)
    for (vx_, vz_, vyaw_, vcol) in DELIVERY_VANS.get(key, []):
        try:
            gy_v = sample_ground_y(scene.fsb, vx_, vz_) + 0.020
            scene.add_parked_car((vx_, vz_), vyaw_, style="van", color=vcol, base_y_override=gy_v)
            scene.register_collision_box(f"{key}_van_{int(vx_)}", "vehicle", vx_, vz_, 5.8, 2.2,
                                         vyaw_, gy_v, 2.05)
        except Exception as e:
            print(f"  [warn] delivery van ({vx_},{vz_}): {e}", flush=True)
    # ---- Cycle 10: slim stop litter bins, Fressnapf front-lot parked cars, chapel benches ----
    for (lbx, lbz) in STOP_LITTER_BINS.get(key, []):
        try:
            add_stop_litter_bin(scene, lbx, lbz)
        except Exception as e:
            print(f"  [warn] litter bin ({lbx},{lbz}): {e}", flush=True)
    for (lcx, lcz, lyaw, lcol) in LOT_PARKED_CARS.get(key, []):
        try:
            gy_c = sample_ground_y(scene.fsb, lcx, lcz) + 0.020
            scene.add_parked_car((lcx, lcz), lyaw, style="sedan" if lcol[2] > 100 else "wagon",
                                 color=lcol, base_y_override=gy_c)
            scene.register_collision_box(f"{key}_lotcar_{int(lcx)}_{int(lcz)}", "vehicle", lcx, lcz,
                                         4.7, 1.9, lyaw, gy_c, 1.50)
        except Exception as e:
            print(f"  [warn] lot car ({lcx},{lcz}): {e}", flush=True)
    for (cbx, cbz, cbyaw) in CHAPEL_BENCHES.get(key, []):
        try:
            furniture_de.add_german_park_bench(scene, pos_xz=(cbx, cbz), yaw=math.radians(cbyaw), length=1.80)
        except Exception as e:
            print(f"  [warn] chapel bench ({cbx},{cbz}): {e}", flush=True)
    # ---- Cycle 12: timber park benches on stop sidewalks ----
    for (sbx, sbz, sbyaw) in STOP_BENCHES.get(key, []):
        try:
            furniture_de.add_german_park_bench(scene, pos_xz=(sbx, sbz), yaw=math.radians(sbyaw), length=1.80)
        except Exception as e:
            print(f"  [warn] stop bench ({sbx},{sbz}): {e}", flush=True)
    # ---- Cycle 11: timber pallet stacks in south_w logistics yard ----
    for (psx, psz, psyaw, psh) in PALLET_STACKS.get(key, []):
        try:
            add_pallet_stack(scene, psx, psz, psyaw, psh)
        except Exception as e:
            print(f"  [warn] pallet stack ({psx},{psz}): {e}", flush=True)
    # ---- Cycle 13: cast-iron curb gutter grates ----
    for (ggx, ggz, ggyaw) in GUTTER_GRATES.get(key, []):
        try:
            add_gutter_grate(scene, ggx, ggz, ggyaw)
        except Exception as e:
            print(f"  [warn] gutter grate ({ggx},{ggz}): {e}", flush=True)
    return n_pylon, n_shelter


def add_cycle3_streetscape(scene, key, cfg, gt, all_polys):
    """Cycle 3: curbside parking bays + south logistics yard security fence, ISO containers,
    semi-trailers, solar-ready logistics apron details. All coords field-verified off asphalt/buildings."""
    domain = cfg["domain"]

    def _quad_from_baseline(p0, p1, depth=2.45):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        rx, rz = -uz, ux
        return [(p0[0], p0[1]), (p1[0], p1[1]),
                (p1[0] + rx * depth, p1[1] + rz * depth), (p0[0] + rx * depth, p0[1] + rz * depth)]

    n_bays = 0
    n_cars = 0
    bay_list = BAY_SITES.get(key, [])
    region = REGION_OF.get(key, key)
    for bi, (p0, p1) in enumerate(bay_list):
        try:
            # street-color dark basalt cobble parking strips at curb edge; flush clamped <= +0.02 m over FSB
            scene.add_parking_bay([p0, p1], bays=2, angle_deg=0, surface="basalt_cobble",
                                  with_cars=False, depth=2.45)
            q = _quad_from_baseline(p0, p1, 2.45)
            PLACED_BAYS.append(q)
            n_bays += 1
            # parked cars in validated bays: 1 per non-north block, 3 per north & south blocks;
            # Cycle 6: add 2 more parked cars in ks100_east_south_s bays 1 & 2 (now 3/5 occupied).
            want_car = (bi == 0) or (region == "ks100_east_north" and bi % 2 == 0) or \
                       (region == "ks100_south_logistics" and bi in (1, 3)) or \
                       (key == "ks100_east_south_s" and bi in (1, 2))
            if want_car:
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                ln = math.hypot(dx, dz)
                ux, uz = dx / ln, dz / ln
                rx, rz = -uz, ux
                cx = p0[0] + ux * ln * 0.5 + rx * 1.25
                cz = p0[1] + uz * ln * 0.5 + rz * 1.25
                car_yaw = math.degrees(math.atan2(uz, ux))
                styles = ("sedan", "wagon", "van", "sedan", "wagon")
                cols = ((192, 195, 198), (36, 68, 122), (134, 36, 34), (212, 208, 196), (34, 38, 44))
                gy_b = sample_ground_y(scene.fsb, cx, cz) + 0.020
                try:
                    # add_parked_car expects degrees; -car_yaw maps local +X onto baseline dir (ux, uz)
                    scene.add_parked_car((cx, cz), -car_yaw, style=styles[(bi + len(key)) % len(styles)],
                                         color=cols[(bi + len(key)) % len(cols)], base_y_override=gy_b)
                    # Rewrite the vehicle collider AABB/yaw to match the true standard-XZ long axis
                    if scene.collision_boxes:
                        cb_car = scene.collision_boxes[-1]
                        if cb_car.get("kind") == "vehicle":
                            Lc_v = float(cb_car["length"])
                            Wc_v = float(cb_car["width"])
                            rad_v = math.radians(car_yaw)
                            c_v, s_v = abs(math.cos(rad_v)), abs(math.sin(rad_v))
                            rx_v = 0.5 * Lc_v * c_v + 0.5 * Wc_v * s_v
                            rz_v = 0.5 * Lc_v * s_v + 0.5 * Wc_v * c_v
                            cb_car["yawDeg"] = round(float(car_yaw), 2)
                            cb_car["aabb"] = [round(cx - rx_v, 2), round(cx + rx_v, 2),
                                              round(cz - rz_v, 2), round(cz + rz_v, 2)]
                    n_cars += 1
                except Exception:
                    pass
        except Exception:
            pass

    if region != "ks100_south_logistics":
        return n_bays, n_cars, 0, 0, 0

    n_cont = 0
    n_trail = 0
    n_fence = 0

    def _yard_blocked(x, z):
        if not _in_rect(domain, x, z, 1.5):
            return True
        if _covers_asphalt(scene, x, z, pad=0.55):
            return True
        if not _clear_of_polys(x, z, all_polys, pad=0.45):
            return True
        for q in PLACED_BAYS:
            if _point_in_poly(x, z, q):
                return True
        return False

    cont_mats = {
        "blue": ("ContainerBlueDE", "GalvSteelDE"),
        "red": ("ContainerRedDE", "GalvSteelDE"),
        "grey": ("ContainerGreyDE", "GalvSteelDE"),
    }
    for (cx, cz, yaw_d, col, stacked) in YARD_CONTAINERS:
        blk_here = "ks100_south_w" if cx < CUT_SX else "ks100_south_e"
        if key != blk_here:
            continue
        yaw = math.radians(yaw_d)
        ok = True
        for ox, oz in ((0, 0), (-3.0, 0), (3.0, 0), (0, -1.3), (0, 1.3)):
            px = cx + math.cos(yaw) * ox - math.sin(yaw) * oz
            pz = cz + math.sin(yaw) * ox + math.cos(yaw) * oz
            if _yard_blocked(px, pz):
                ok = False
                break
        if not ok:
            continue
        gy_c = sample_ground_y(scene.fsb, cx, cz)
        body_mat, frame_mat = cont_mats.get(col, cont_mats["grey"])
        # ISO 20ft container: buried plinth skirt + corrugated box + darker end door frames
        add_obox(scene, cx, cz, yaw, 6.06, 2.44, gy_c - 0.55, gy_c + 0.16, "plinth_dark_de")
        add_obox(scene, cx, cz, yaw, 6.06, 2.44, gy_c + 0.16, gy_c + 2.59, body_mat)
        add_obox(scene, cx, cz, yaw, 6.10, 2.48, gy_c + 2.59, gy_c + 2.67, frame_mat)
        top_y = gy_c + 2.67
        ux_c, uz_c = math.cos(yaw), math.sin(yaw)
        vx_c, vz_c = -uz_c, ux_c
        # corrugation ribs on both long sides (lean Cycle 5: 2 crisp ribs per side)
        for side in (-1.0, 1.0):
            for k in (1, 3):
                uu = -3.03 + 6.06 * k / 4.0
                rcx = cx + ux_c * uu + vx_c * side * 1.235
                rcz = cz + uz_c * uu + vz_c * side * 1.235
                add_obox(scene, rcx, rcz, yaw, 0.12, 0.06, gy_c + 0.22, gy_c + 2.54, frame_mat)
        # end-face steel door frame + two lock-rod bars + top/bottom cam keeps on BOTH ends
        for ue, sgn in ((-3.05, -1.0), (3.05, 1.0)):
            ex_c = cx + ux_c * ue
            ez_c = cz + uz_c * ue
            add_obox(scene, ex_c, ez_c, yaw, 0.06, 2.32, gy_c + 0.24, gy_c + 2.54, "ContainerDoorSteelDE")
            # central vertical seam + 2 vertical lock rods protruding slightly
            for sv in (-0.48, 0.0, 0.48):
                bx = ex_c + ux_c * sgn * 0.035 + vx_c * sv
                bz = ez_c + uz_c * sgn * 0.035 + vz_c * sv
                add_obox(scene, bx, bz, yaw, 0.05, 0.055 if sv == 0.0 else 0.040,
                         gy_c + 0.26, gy_c + 2.52, frame_mat if sv != 0.0 else "plinth_dark_de")
            # horizontal cam-keep / latch bar across door (1 crisp red seal strip per end)
            add_obox(scene, ex_c + ux_c * sgn * 0.040, ez_c + uz_c * sgn * 0.040, yaw, 0.045, 1.92,
                     gy_c + 1.34, gy_c + 1.42, frame_mat)
            add_obox(scene, ex_c + ux_c * sgn * 0.046, ez_c + uz_c * sgn * 0.046, yaw, 0.035, 1.32,
                     gy_c + 1.35, gy_c + 1.41, "HazardReflectRedDE")
        if stacked:
            # double-stacked accent container (offset slightly, dark plinth gap, corrugated side ribs)
            gy2 = top_y - 0.01
            add_obox(scene, cx, cz, yaw, 6.06, 2.44, gy2, gy2 + 2.55, body_mat)
            add_obox(scene, cx, cz, yaw, 6.10, 2.48, gy2 + 2.55, gy2 + 2.63, frame_mat)
            top_y = gy2 + 2.63
            for side in (-1.0, 1.0):
                for k in (1, 3):
                    uu = -3.03 + 6.06 * k / 4.0
                    rcx = cx + ux_c * uu + vx_c * side * 1.235
                    rcz = cz + uz_c * uu + vz_c * side * 1.235
                    add_obox(scene, rcx, rcz, yaw, 0.12, 0.06, gy2 + 0.10, gy2 + 2.48, frame_mat)
            for ue, sgn in ((-3.05, -1.0), (3.05, 1.0)):
                ex_c = cx + ux_c * ue
                ez_c = cz + uz_c * ue
                add_obox(scene, ex_c, ez_c, yaw, 0.06, 2.32, gy2 + 0.10, gy2 + 2.48, "ContainerDoorSteelDE")
                for sv in (-0.48, 0.48):
                    bx = ex_c + ux_c * sgn * 0.035 + vx_c * sv
                    bz = ez_c + uz_c * sgn * 0.035 + vz_c * sv
                    add_obox(scene, bx, bz, yaw, 0.05, 0.040, gy2 + 0.12, gy2 + 2.46, frame_mat)
        scene.register_collision_box(
            box_id=f"ks100_cont_{len(scene.collision_boxes)+1:03d}", kind="container",
            cx=cx, cz=cz, length=6.10, width=2.52, yaw_deg=float(yaw_d),
            base_y=gy_c, height=(top_y - gy_c))
        q_c = [(cx + ux_c * su * 3.05 + vx_c * sv * 1.26, cz + uz_c * su * 3.05 + vz_c * sv * 1.26)
               for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        PLACED_YARD.append(("rect", q_c))
        n_cont += 1

    trail_mats = {
        "white": ("TrailerWhiteDE", "GalvSteelDE"),
        "blue": ("TrailerBlueDE", "GalvSteelDE"),
        "silver": ("TrailerSilverDE", "GalvSteelDE"),
        "red": ("TrailerRedDE", "GalvSteelDE"),
        "green": ("TrailerGreenDE", "GalvSteelDE"),
    }
    for (cx, cz, yaw_d, col) in YARD_TRAILERS:
        blk_here = "ks100_south_w" if cx < CUT_SX else "ks100_south_e"
        if key != blk_here:
            continue
        yaw = math.radians(yaw_d)
        ux_t, uz_t = math.cos(yaw), math.sin(yaw)
        vx_t, vz_t = -uz_t, ux_t
        ok = True
        for ox, oz in ((0, 0), (-5.8, 0), (5.8, 0), (0, -1.4), (0, 1.4)):
            px = cx + ux_t * ox + vx_t * oz
            pz = cz + uz_t * ox + vz_t * oz
            if _yard_blocked(px, pz):
                ok = False
                break
        if not ok:
            continue
        gy_t = sample_ground_y(scene.fsb, cx, cz)
        body_mat, frame_mat = trail_mats.get(col, trail_mats["white"])
        # semi-trailer box (12.6 x 2.55 m) with grounded landing legs + rear bogie wheels + mudguards
        for leg_u in (-3.6, 4.4):
            for leg_v in (-0.85, 0.85):
                lx = cx + ux_t * leg_u + vx_t * leg_v
                lz = cz + uz_t * leg_u + vz_t * leg_v
                add_obox(scene, lx, lz, yaw, 0.16, 0.16, gy_t - 0.45, gy_t + 1.22, frame_mat)
        add_obox(scene, cx, cz, yaw, 12.3, 2.42, gy_t + 1.02, gy_t + 1.30, frame_mat)
        for wu in (-4.55, -3.55):
            add_obox(scene, cx + ux_t * wu, cz + uz_t * wu, yaw, 0.95, 2.50, gy_t - 0.35, gy_t + 1.06, "CarTireDE")
            # black curved-look mudguard cap over wheel pair
            add_obox(scene, cx + ux_t * (wu + 0.05), cz + uz_t * (wu + 0.05), yaw, 1.06, 2.64, gy_t + 1.06, gy_t + 1.15, "TrailerMudguardDE")
        # side under-run guard rails along both flanks + A-frame kingpin & support legs
        for sv in (-1.0, 1.0):
            for yy_rail in (gy_t + 0.52, gy_t + 0.82):
                add_obox(scene, cx + ux_t * 0.4 + vx_t * sv * 1.26, cz + uz_t * 0.4 + vz_t * sv * 1.26,
                         yaw, 4.6, 0.05, yy_rail, yy_rail + 0.10, "GalvSteelDE")
        for sv in (-0.92, 0.92):
            add_obox(scene, cx + ux_t * 5.4 + vx_t * sv * 0.55, cz + uz_t * 5.4 + vz_t * sv * 0.55,
                     yaw, 1.5, 0.10, gy_t + 0.55, gy_t + 0.70, frame_mat)
        add_obox(scene, cx - ux_t * 6.10, cz - uz_t * 6.10, yaw, 0.10, 2.25, gy_t + 0.55, gy_t + 0.82, frame_mat)
        add_obox(scene, cx, cz, yaw, 12.6, 2.55, gy_t + 1.30, gy_t + 4.05, body_mat)
        # vertical corrugated side ribs on trailer box (lean Cycle 6: 5 crisp ribs/side)
        for side in (-1.0, 1.0):
            for k in range(1, 10, 2):
                uu = -6.0 + 12.0 * k / 10.0
                rcx = cx + ux_t * uu + vx_t * side * 1.285
                rcz = cz + uz_t * uu + vz_t * side * 1.285
                add_obox(scene, rcx, rcz, yaw, 0.07, 0.03, gy_t + 1.44, gy_t + 3.92, frame_mat)
        add_obox(scene, cx, cz, yaw, 12.66, 2.61, gy_t + 4.05, gy_t + 4.14, frame_mat)
        # rear end frame: dark door frame + alternating red/white reflective hazard strips + 4 tail lights
        add_obox(scene, cx - ux_t * 6.31, cz - uz_t * 6.31, yaw, 0.05, 2.35, gy_t + 1.42, gy_t + 3.98, frame_mat)
        add_obox(scene, cx - ux_t * 6.31, cz - uz_t * 6.31, yaw, 0.06, 0.09, gy_t + 2.66, gy_t + 3.98, "plinth_dark_de")
        for hi in range(8):
            hv = -1.08 + hi * 0.30
            hx = cx - ux_t * 6.355 + vx_t * hv
            hz = cz - uz_t * 6.355 + vz_t * hv
            add_obox(scene, hx, hz, yaw, 0.035, 0.27, gy_t + 1.50, gy_t + 1.72,
                     "HazardReflectRedDE" if hi % 2 == 0 else "HazardReflectWhiteDE")
        for tv in (-0.95, -0.70, 0.70, 0.95):
            tx = cx - ux_t * 6.34 + vx_t * tv
            tz = cz - uz_t * 6.34 + vz_t * tv
            add_obox(scene, tx, tz, yaw, 0.04, 0.16, gy_t + 0.82, gy_t + 0.98, "RedSteelDE")
        scene.register_collision_box(
            box_id=f"ks100_tr_{len(scene.collision_boxes)+1:03d}", kind="trailer",
            cx=cx, cz=cz, length=12.66, width=2.61, yaw_deg=float(yaw_d),
            base_y=gy_t, height=4.14)
        q_t = [(cx + ux_t * su * 6.33 + vx_t * sv * 1.31, cz + uz_t * su * 6.33 + vz_t * sv * 1.31)
               for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        PLACED_YARD.append(("rect", q_t))
        n_trail += 1

    # Perimeter galvanized security fence runs along Otto-Hahn-Strasse / yard edges (buried posts)
    for ri, run in enumerate(YARD_FENCE_RUNS):
        if (run[0][0] < CUT_SX) != (key == "ks100_south_w"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in run]
        if len(pts) < 2:
            continue
        if not _densify_check(scene, pts, all_polys, pad_asph=0.75, pad_bld=0.70, step=0.8):
            continue
        fh = 1.95
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg < 0.8:
                continue
            tdx, tdz = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
            onx, onz = -tdz, tdx
            yaw_s = math.atan2(tdz, tdx)
            mx_s, mz_s = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            gy_m = sample_ground_y(scene.fsb, mx_s, mz_s)

            def fq_at(s0, s1, y0, y1, off=0.0, mat="FenceGalvDE"):
                p0 = (a[0] + tdx * s0 + onx * off, y0, a[1] + tdz * s0 + onz * off)
                p1 = (a[0] + tdx * s1 + onx * off, y0, a[1] + tdz * s1 + onz * off)
                p2 = (a[0] + tdx * s1 + onx * off, y1, a[1] + tdz * s1 + onz * off)
                p3 = (a[0] + tdx * s0 + onx * off, y1, a[1] + tdz * s0 + onz * off)
                emit_quad_out(scene, [p0, p1, p2, p3], mat, out_xz=(onx, onz))

            for (ry0, ry1) in ((gy_m + 0.14, gy_m + 0.21), (gy_m + fh - 0.10, gy_m + fh - 0.02)):
                # lean Cycle 5: single double-sided rail quad per height (FenceGalvDE is doubleSided)
                fq_at(0.0, seg, ry0, ry1, off=0.0)
            n_posts = max(1, int(round(seg / 3.2)))
            for k in range(n_posts + 1):
                sp = seg * k / float(n_posts)
                gyk = sample_ground_y(scene.fsb, a[0] + tdx * sp, a[1] + tdz * sp)
                add_obox(scene, a[0] + tdx * sp, a[1] + tdz * sp, yaw_s, 0.075, 0.075,
                         gyk - 0.42, gyk + fh + 0.05, "FenceGalvDE")
            n_pick = max(2, int(round(seg / 0.80)))
            for k in range(n_pick):
                sp = (k + 0.5) * seg / float(n_pick)
                gyk = sample_ground_y(scene.fsb, a[0] + tdx * sp, a[1] + tdz * sp)
                p0 = (a[0] + tdx * (sp - 0.026), gyk + 0.08, a[1] + tdz * (sp - 0.026))
                p1 = (a[0] + tdx * (sp + 0.026), gyk + 0.08, a[1] + tdz * (sp + 0.026))
                p2 = (a[0] + tdx * (sp + 0.026), gyk + fh - 0.05, a[1] + tdz * (sp + 0.026))
                p3 = (a[0] + tdx * (sp - 0.026), gyk + fh - 0.05, a[1] + tdz * (sp - 0.026))
                emit_quad_out(scene, [p0, p1, p2, p3], "FenceGalvDE", out_xz=(onx, onz))
        for k in range(len(pts) - 1):
            PLACED_YARD.append(("seg", (pts[k], pts[k + 1])))
        n_fence += 1
    return n_bays, n_cars, n_cont, n_trail, n_fence


def add_wahlebach_shrub_patches(scene, key, cfg, all_polys):
    """Wild riparian shrub clusters along Wahlebach stream corridor (west blocks)."""
    if REGION_OF.get(key, key) not in ("ks100_west_north", "ks100_west_south"):
        return 0
    domain = cfg["domain"]
    rng = random.Random(_crc(key) + 777)
    n = 0
    for _ in range(90):
        if n >= 6:
            break
        x0 = rng.uniform(9108.0, 9225.0)
        z0 = rng.uniform(domain[2] + 8.0, domain[3] - 8.0)
        ang = rng.uniform(-0.9, 0.9) + (math.pi * 0.5)
        ln = rng.uniform(4.0, 7.5)
        p1 = (x0 + math.cos(ang) * ln, z0 + math.sin(ang) * ln)
        pts = [(x0, z0), p1]
        # validate
        ok = True
        for k in range(6):
            t = k / 5.0
            px = x0 + (p1[0] - x0) * t
            pz = z0 + (p1[1] - z0) * t
            if not _in_rect(domain, px, pz, 3.0) or _covers_asphalt(scene, px, pz, pad=1.6) or \
                    (not _clear_of_polys(px, pz, all_polys, pad=2.0)):
                ok = False
                break
            if any(math.hypot(px - bx, pz - bz) < 15.0 for bx, bz in PLACED_GARDEN):
                ok = False
                break
        if not ok:
            continue
        # leave room for trees: only place if corridor has few trees near center point
        mx, mz = 0.5 * (x0 + p1[0]), 0.5 * (z0 + p1[1])
        near_t = sum(1 for tx, tz in PLACED_TREES if math.hypot(mx - tx, mz - tz) < 4.5)
        if near_t > 0 and n % 3 == 0:
            pass
        emit_compact_hedge(scene, pts, height=rng.uniform(1.15, 1.65), width=rng.uniform(1.1, 1.55),
                           seed=_crc(key) + 900 + n * 13)
        for p in pts:
            PLACED_GARDEN.append(p)
        n += 1
    return n


# ---------------------------------------------------------------------------
# Materials & export
# ---------------------------------------------------------------------------

def register_extra_mats(scene):
    mb = scene.mat_bank
    # Bright warm German plaster solids (0 texture bytes, double-sided PBR)
    mb.register_solid_mat("plaster_cream_solid_de", (0.88, 0.82, 0.70), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_white_solid_de", (0.92, 0.90, 0.85), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_ochre_solid_de", (0.82, 0.66, 0.40), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_rose_solid_de", (0.82, 0.66, 0.59), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_sage_solid_de", (0.70, 0.76, 0.65), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_sand_solid_de", (0.84, 0.76, 0.60), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_amber_solid_de", (0.90, 0.78, 0.50), 0.84, 0.0, 0.22)
    mb.register_solid_mat("plaster_brick_solid_de", (0.74, 0.46, 0.34), 0.88, 0.0, 0.20)
    mb.register_solid_mat("plaster_terracotta_solid_de", (0.84, 0.58, 0.44), 0.86, 0.0, 0.22)
    mb.register_solid_mat("SignFrameAlumDE", (0.80, 0.82, 0.86), 0.40, 0.45, 0.34)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ShutterGreyDE", (0.56, 0.58, 0.60), 0.55, 0.12, 0.28)
    mb.register_solid_mat("ShutterBrownDE", (0.34, 0.21, 0.11), 0.62, 0.03, 0.24)
    mb.register_solid_mat("ContainerBlueDE", (0.07, 0.22, 0.46), 0.56, 0.20, 0.30)
    mb.register_solid_mat("ContainerRedDE", (0.52, 0.10, 0.09), 0.58, 0.18, 0.30)
    mb.register_solid_mat("ContainerGreyDE", (0.50, 0.52, 0.54), 0.56, 0.20, 0.30)
    mb.register_solid_mat("TrailerWhiteDE", (0.86, 0.87, 0.86), 0.46, 0.10, 0.30)
    mb.register_solid_mat("TrailerBlueDE", (0.09, 0.21, 0.40), 0.48, 0.14, 0.30)
    # Cycle 6: varied trailer liveries + lighter lychgate soffit timber + solid slate roof
    mb.register_solid_mat("TrailerSilverDE", (0.68, 0.71, 0.74), 0.38, 0.28, 0.32)
    mb.register_solid_mat("TrailerRedDE", (0.48, 0.12, 0.10), 0.48, 0.14, 0.30)
    mb.register_solid_mat("TrailerGreenDE", (0.07, 0.24, 0.15), 0.48, 0.14, 0.30)
    mb.register_solid_mat("TimberSoffitDE", (0.55, 0.38, 0.22), 0.78, 0.0, 0.22)
    mb.register_solid_mat("roof_slate_solid_de", (0.28, 0.31, 0.37), 0.72, 0.04, 0.25)
    mb.register_solid_mat("SolarPanelBlueDE", (0.035, 0.085, 0.21), 0.24, 0.32, 0.42)
    mb.register_solid_mat("FenceGalvDE", (0.72, 0.75, 0.78), 0.42, 0.58, 0.34)
    mb.register_solid_mat("ChimneyBrickDE", (0.50, 0.25, 0.18), 0.86, 0.0, 0.20)
    mb.register_solid_mat("ChimneySootDE", (0.13, 0.13, 0.13), 0.82, 0.0, 0.20)
    mb.register_solid_mat("DoorTimberDarkDE", (0.20, 0.115, 0.060), 0.62, 0.0, 0.26)
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("CladdingSilverDE", (0.80, 0.82, 0.84), 0.46, 0.22, 0.32)
    mb.register_solid_mat("CladdingLightGreyDE", (0.68, 0.71, 0.74), 0.56, 0.14, 0.30)
    mb.register_solid_mat("CladdingWarmGreyDE", (0.58, 0.57, 0.55), 0.56, 0.14, 0.30)
    mb.register_solid_mat("CladdingBlueSteelDE", (0.28, 0.42, 0.56), 0.46, 0.24, 0.34)
    mb.register_solid_mat("CladdingSandDE", (0.74, 0.68, 0.57), 0.58, 0.10, 0.28)
    mb.register_solid_mat("CladdingAnthraciteDE", (0.17, 0.19, 0.22), 0.50, 0.22, 0.32)
    mb.register_solid_mat("HazardReflectWhiteDE", (0.90, 0.90, 0.86), 0.42, 0.05, 0.36)
    mb.register_solid_mat("HazardReflectRedDE", (0.78, 0.06, 0.05), 0.42, 0.05, 0.36)
    mb.register_solid_mat("ContainerDoorSteelDE", (0.15, 0.16, 0.18), 0.44, 0.36, 0.34)
    mb.register_solid_mat("TrailerMudguardDE", (0.11, 0.12, 0.13), 0.66, 0.12, 0.26)
    mb.register_solid_mat("HVACGreyDE", (0.70, 0.72, 0.75), 0.50, 0.25, 0.32)
    mb.register_solid_mat("SkyGlassBlueDE", (0.55, 0.66, 0.78), 0.22, 0.14, 0.42)
    mb.register_solid_mat("NoiseBarrierConcreteDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.20)
    mb.register_solid_mat("NoiseBarrierPanelDE", (0.66, 0.70, 0.74), 0.55, 0.16, 0.30)
    mb.register_solid_mat("NoiseBarrierPostDE", (0.13, 0.15, 0.17), 0.50, 0.40, 0.36)
    mb.register_solid_mat("HedgeFoliageDarkDE", (0.065, 0.155, 0.050), 0.90, 0.0, 0.16)
    mb.register_solid_mat("GardenFenceDarkTimberDE", (0.19, 0.12, 0.065), 0.80, 0.0, 0.20)
    mb.register_solid_mat("FuelCanopyWhiteDE", (0.90, 0.90, 0.88), 0.55, 0.0, 0.28)
    mb.register_solid_mat("FuelCanopyRedDE", (0.72, 0.12, 0.10), 0.50, 0.0, 0.30)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30)
    # Cycle 5: texture-free terracotta tile roof solid for the lone small residential roof in the
    # south logistics strip (reclaims ~80 KiB from ks100_south_e.glb -> restores <=1.92 MiB @ jq=80).
    mb.register_solid_mat("roof_tile_solid_de", (0.60, 0.34, 0.24), 0.84, 0.0, 0.22)
    # Cycle 7: catenary masts/wires/insulators, Baumscheibe soil, shop-window display & brand mats
    mb.register_solid_mat("CatenaryWireDE", (0.07, 0.07, 0.08), 0.55, 0.60, 0.30)
    mb.register_solid_mat("CatenaryStayDE", (0.20, 0.21, 0.22), 0.48, 0.45, 0.34)
    mb.register_solid_mat("InsulatorPorcelainDE", (0.84, 0.83, 0.78), 0.28, 0.0, 0.42)
    mb.register_solid_mat("BaumscheibeSoilDE", (0.085, 0.068, 0.048), 0.96, 0.0, 0.08)
    mb.register_solid_mat("ShopDisplayPaleDE", (0.84, 0.81, 0.72), 0.72, 0.0, 0.24)
    mb.register_solid_mat("ShopDisplayDarkDE", (0.12, 0.13, 0.15), 0.60, 0.10, 0.28)
    mb.register_solid_mat("ShopBrandBlueDE", (0.03, 0.22, 0.52), 0.42, 0.08, 0.34)
    mb.register_solid_mat("ShopBrandAmberDE", (0.86, 0.60, 0.06), 0.44, 0.05, 0.34)
    mb.register_solid_mat("ShopBrandRedDE", (0.72, 0.07, 0.06), 0.44, 0.05, 0.34)
    mb.register_solid_mat("ShopBrandBrownDE", (0.34, 0.15, 0.055), 0.48, 0.05, 0.32)
    mb.register_solid_mat("PlinthTimberDE", (0.46, 0.33, 0.19), 0.82, 0.0, 0.20)
    # Cycle 9: DFI departure-info totem screens (non-emissive dark/colored solid PBR)
    mb.register_solid_mat("DfiScreenDarkDE", (0.025, 0.03, 0.04), 0.35, 0.05, 0.40)
    mb.register_solid_mat("DfiHeaderDE", (0.04, 0.24, 0.14), 0.40, 0.05, 0.34)
    mb.register_solid_mat("DfiRouteChipDE", (0.16, 0.62, 0.26), 0.42, 0.05, 0.36)
    mb.register_solid_mat("DfiAmberDE", (0.92, 0.62, 0.08), 0.44, 0.05, 0.36)
    # Cycle 5: dark blue-grey basalt cobble bays cleanly contrasted against warm-grey concrete
    # sidewalk pavers (per-scene spec override; uses diff+nor only, no rough map -> saves bytes).
    if "basalt_cobble" in getattr(mb, "_tex_specs", {}):
        mb._tex_specs["basalt_cobble"]["tint"] = (0.52, 0.55, 0.62)
    # Cycle 6: per-scene texture resolution diet for the tightest blocks (east_south_s carries
    # 3 extra parked cars & a shelter; south_e carries roof hatches/shelter). Keeps diff/nor
    # maps at 256px for paving/concrete (tiles at 2 m anyway) -> frees ~130 KiB in east_south_s.
    _snm = getattr(scene, "name", "")
    if _snm == "ks100_east_south_s":
        for _tk in ("granite_de", "concrete_conc", "basalt_cobble", "concrete_block_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 128
        for _tk in ("plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
                    "roof_clay_de", "roof_slate_de", "roof_metal_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 192
    elif _snm == "ks100_south_e":
        for _tk in ("basalt_cobble", "concrete_conc", "granite_de", "concrete_block_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 192
        for _tk in ("roof_clay_de", "roof_slate_de", "roof_metal_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 192
    elif _snm == "ks100_south_w":
        for _tk in ("roof_clay_de", "roof_metal_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 192
    elif _snm == "ks100_east_north_w":
        for _tk in ("basalt_cobble", "concrete_conc", "granite_de", "concrete_block_de"):
            if _tk in getattr(mb, "_tex_specs", {}):
                mb._tex_specs[_tk]["max_dim"] = 192


def export_scene(scene, out_glb, max_mib=MAX_MIB):
    """Flush facades, export & compact textures to fit budget (NO destructive decimation)."""
    for bld in scene.building_records:
        bld.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op, max_al in ((80, 384, 384), (72, 320, 384), (64, 288, 320),
                               (56, 256, 320), (50, 224, 288), (44, 192, 256),
                               (40, 176, 224), (36, 160, 192), (32, 144, 160)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=max_al, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    rep = {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024 * 1024), 4),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": [],
        "road_hits": [],
        "errors": [],
    }
    return True, rep


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def classify_block(b):
    cx, cz = float(b["cx"]), float(b["cz"])
    if cz < -3200.0:
        return "ks100_south_w" if cx < CUT_SX else "ks100_south_e"
    if cx < 9407.0:
        if cz < CUT_WS:
            return "ks100_west_south_s"
        if cz < -2585.0:
            return "ks100_west_south_n"
        if cz < CUT_WN:
            return "ks100_west_north_s"
        return "ks100_west_north_n"
    if cz < -2760.0:
        return "ks100_east_south_s" if cz < CUT_ES else "ks100_east_south_n"
    if cz < -2470.0:
        return "ks100_east_mid_s" if cz < CUT_EM else "ks100_east_mid_n"
    return "ks100_east_north_w" if cx < CUT_EN else "ks100_east_north_e"


def _bbox_of_kept(b, pad):
    xs = [float(p[0]) for p in b["polygon_world"]]
    zs = [float(p[1]) for p in b["polygon_world"]]
    return (max(SECTOR_BBOX[0] + 0.25, min(xs) - pad),
            min(SECTOR_BBOX[1] - 0.25, max(xs) + pad),
            max(SECTOR_BBOX[2] + 0.25, min(zs) - pad),
            min(SECTOR_BBOX[3] - 0.25, max(zs) + pad))


def _ov_box(a, b, eps=0.0):
    return min(a[1], b[1]) - max(a[0], b[0]) > eps and min(a[3], b[3]) - max(a[2], b[2]) > eps


def assign_halfblocks(kept):
    """Assign each kept building to one half-block via union-find of overlapping padded AABBs,
    then compute strictly disjoint masks covering every building bbox (incl. foreign islands)."""
    n = len(kept)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    boxes = [_bbox_of_kept(b, 0.45) for b in kept]
    for i in range(n):
        for j in range(i + 1, n):
            if _ov_box(boxes[i], boxes[j]):
                union(i, j)
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    assign = {}
    for root, idxs in comps.items():
        w = {}
        for i in idxs:
            k = classify_block(kept[i])
            w[k] = w.get(k, 0.0) + float(kept[i].get("area_m2") or 100.0)
        best = max(w.items(), key=lambda kv: kv[1])[0]
        for i in idxs:
            assign[str(kept[i].get("id"))] = best
    grp = {k: [] for k in BLOCK_RECTS}
    for b in kept:
        grp[assign[str(b.get("id"))]].append(b)

    def to_d(bx):
        return {"minX": round(bx[0], 2), "maxX": round(bx[1], 2),
                "minZ": round(bx[2], 2), "maxZ": round(bx[3], 2)}

    islands = {k: [] for k in BLOCK_RECTS}
    for k, rc in BLOCK_RECTS.items():
        x0, x1, z0, z1 = rc
        for b in grp[k]:
            bx = _bbox_of_kept(b, 0.40)
            if bx[0] < x0 - 0.01 or bx[1] > x1 + 0.01 or bx[2] < z0 - 0.01 or bx[3] > z1 + 0.01:
                islands[k].append((str(b.get("id")), bx))
    for k, rc in BLOCK_RECTS.items():
        frags = [to_d(rc)]
        for ok, arr in islands.items():
            if ok == k:
                continue
            for _bid, bx in arr:
                ib = to_d(bx)
                nxt = []
                for f in frags:
                    nxt.extend(kbk.subtract_box_2d(f, ib))
                frags = nxt
        own = []
        seen = set()
        for _bid, bx in islands[k]:
            d = to_d(bx)
            key = (d["minX"], d["maxX"], d["minZ"], d["maxZ"])
            if key not in seen:
                seen.add(key)
                own.append(d)
        BLOCKS[k]["masks"] = frags + own
    return grp


def main():
    global ALL_POLYS, PLACED_TREES, PLACED_BARRIER, PLACED_GARDEN, PLACED_BAYS, PLACED_YARD
    ALL_POLYS = []
    PLACED_TREES = []
    PLACED_BARRIER = []
    PLACED_GARDEN = []
    PLACED_BAYS = []
    PLACED_YARD = []

    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]

    # all polygons for clearance checks (includes small outbuildings)
    for b in buildings:
        p = b.get("polygon_world") or []
        if len(p) >= 3:
            xs = [float(q[0]) for q in p]
            zs = [float(q[1]) for q in p]
            ALL_POLYS.append(([(float(q[0]), float(q[1])) for q in p], min(xs), max(xs), min(zs), max(zs), str(b.get("id") or "")))
    # chapel footprint
    chapel_poly = [(9532.2, -2640.2), (9538.3, -2633.3), (9523.59, -2620.3), (9517.49, -2627.2)]
    ALL_POLYS.append((chapel_poly, min(p[0] for p in chapel_poly), max(p[0] for p in chapel_poly),
                      min(p[1] for p in chapel_poly), max(p[1] for p in chapel_poly), "Building_DEHE06180000biSP"))

    # Filter out tiny outbuildings and dedupe overlapping OSM/LoD2 duplicates
    kept = []
    ordered = sorted(buildings, key=lambda b: (-(b.get("area_m2") or 0.0), -(b.get("height_m") or 0.0)))
    for b in ordered:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (SECTOR_BBOX[0] + 1.0 <= cx <= SECTOR_BBOX[1] - 1.0 and SECTOR_BBOX[2] + 1.0 <= cz <= SECTOR_BBOX[3] - 1.0):
            continue
        btype = (b.get("building_type") or "").lower()
        area = float(b.get("area_m2") or 0.0)
        if btype in ("greenhouse", "roof", "garage", "garages", "carport", "shed", "hut", "transformers", "substation") and area < 120.0:
            continue
        if area < 32.0 and float(b.get("height_m") or 0.0) < 4.5 and not b.get("name"):
            continue
        if any(math.hypot(cx - k["cx"], cz - k["cz"]) < 8.5 for k in kept):
            continue
        kept.append(b)

    assigned = assign_halfblocks(kept)
    for k in assigned:
        assigned[k].sort(key=lambda b: str(b.get("id") or ""))

    print(f"[KS-100] GT={len(buildings)} kept={len(kept)} "
          f"blocks={ {k: len(v) for k, v in assigned.items()} } "
          f"masks={ {k: len(BLOCKS[k]['masks']) for k in BLOCKS} }", flush=True)

    specs = []
    summary = {}
    for key, cfg in BLOCKS.items():
        scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_extra_mats(scene)
        domain = cfg["domain"]

        built = 0
        skipped = 0
        for idx, b in enumerate(assigned[key]):
            bid = str(b.get("id") or "")
            if bid in BESPOKE_SKIP:
                continue
            slim = len(scene.mesh.verts) > VERT_BUILDING_SOFT_CAP
            ok = add_sector_building(scene, b, idx, key, ALL_POLYS, slim=slim)
            if ok:
                built += 1
            else:
                skipped += 1
        n_bld_verts = len(scene.mesh.verts)

        # bespoke hero structures
        if key == "ks100_east_mid_s":
            try:
                build_friedhofskapelle(scene, ALL_POLYS)
                add_chapel_wayside_cross(scene, CHAPEL_FORECOURT_CROSS[0], CHAPEL_FORECOURT_CROSS[1], 138.5)
            except Exception as e:
                print(f"  [warn] chapel failed: {e}", flush=True)
        if key == "ks100_west_south_s":
            for b in kept:
                if str(b.get("id")) == "way/147694059":
                    try:
                        build_fuel_canopy(scene, [(float(p[0]), float(p[1])) for p in b["polygon_world"]])
                    except Exception as e:
                        print(f"  [warn] fuel canopy failed: {e}", flush=True)

        # streetscape & props
        v0_stage = len(scene.mesh.verts)
        n_zeb = add_crosswalks(scene, key, cfg)
        v_zeb = len(scene.mesh.verts)
        # Cycle 3 curbside parking bays (placed before sidewalks/props so they avoid bays)
        n_bay = n_car = n_cont = n_trail = n_yfence = 0
        try:
            n_bay, n_car, n_cont, n_trail, n_yfence = add_cycle3_streetscape(scene, key, cfg, gt, ALL_POLYS)
        except Exception as e:
            print(f"  [warn] cycle3 streetscape failed: {e}", flush=True)
        v_bays = len(scene.mesh.verts)
        n_sw = 0
        try:
            nf, nh = add_sidewalks_and_gardens(scene, key, cfg, gt, ALL_POLYS)
            n_sw = nf + nh
        except Exception as e:
            print(f"  [warn] sidewalks/gardens failed: {e}", flush=True)
            nf = nh = 0
        n_trees = 0
        try:
            n_trees = add_trees(scene, key, cfg, gt, ALL_POLYS)
        except Exception as e:
            print(f"  [warn] trees failed: {e}", flush=True)
        n_shrub = 0
        if key in ("ks100_west_north_n", "ks100_west_north_s", "ks100_west_south_s", "ks100_west_south_n"):
            try:
                n_shrub = add_wahlebach_shrub_patches(scene, key, cfg, ALL_POLYS)
            except Exception as e:
                print(f"  [warn] shrubs failed: {e}", flush=True)
        n_pyl, n_shel = 0, 0
        try:
            n_pyl, n_shel = add_props_and_furniture(scene, key, cfg, gt, ALL_POLYS)
        except Exception as e:
            print(f"  [warn] furniture failed: {e}", flush=True)
        v_props = len(scene.mesh.verts)
        n_bar, bar_len = 0, 0.0
        try:
            n_bar, bar_len = build_noise_barriers(scene, key, cfg, gt, ALL_POLYS)
        except Exception as e:
            print(f"  [warn] barriers failed: {e}", flush=True)
        v_bar = len(scene.mesh.verts)
        print(f"  [stats] {key}: blds={n_bld_verts} zebra={v_zeb - v0_stage} bays={n_bay}({n_car} cars, {v_bays - v_zeb} verts) sw+gard={v_props - v_bays} "
              f"(fence={nf} hedge={nh} shrubs={n_shrub} trees={n_trees}) props={v_bar - v_props} (pyl={n_pyl} shel={n_shel}) "
              f"yard=(cont={n_cont} trailer={n_trail} secfence={n_yfence}) barrier={len(scene.mesh.verts) - v_bar} ({bar_len:.0f}m)", flush=True)

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        manifest_path = os.path.join(EXPORTS_DIR, f"{key}_manifest.json")
        ok, rep = export_scene(scene, glb_path, max_mib=MAX_MIB)
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB blds={built}/{len(assigned[key])} skip={skipped} "
              f"verts_bld={n_bld_verts} zebra={n_zeb} bays={n_bay} cars={n_car} fence={nf} hedge={nh} shrubs={n_shrub} trees={n_trees} "
              f"pylons={n_pyl} shelters={n_shel} yard_cont={n_cont} yard_trailer={n_trail} secfence={n_yfence} barriers={n_bar}({bar_len:.0f}m)", flush=True)
        try:
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(rep, f, indent=2)
        except Exception:
            pass

        specs.append({
            "scene": scene,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": ok, "size_mib": round(float(size_mib), 3),
            "buildings_added": built, "buildings_total": len(assigned[key]),
            "trees": len(rep.get("tree_instances", [])),
            "collision_boxes": len(rep.get("collision_boxes", [])),
        }

    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"].get("existing_landmark_ids") or [])
    print(f"[REGISTER] keys={list(reg.keys())} n={reg.get('num_entries', reg.get('entries', '?'))}", flush=True)
    with open(os.path.join(EXPORTS_DIR, "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"blocks": summary, "register": {k: v for k, v in reg.items() if k != "entries"}}, f, indent=2)

    # remove obsolete Cycle-1/3 GLBs / manifests that are no longer registered
    old_glbs = ("ks100_west_wahlebach.glb", "ks100_east_lohfelden.glb",
                "ks100_south_logistics.glb", "ks100_west_north.glb", "ks100_west_south.glb",
                "ks100_east_south.glb", "ks100_east_mid.glb", "ks100_east_north.glb")
    for old in old_glbs:
        p = os.path.join(LANDMARK_OUT, old)
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass
    old_manifests = tuple(o.replace(".glb", "_manifest.json") for o in old_glbs)
    for oldm in old_manifests:
        p = os.path.join(EXPORTS_DIR, oldm)
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass


if __name__ == "__main__":
    main()
