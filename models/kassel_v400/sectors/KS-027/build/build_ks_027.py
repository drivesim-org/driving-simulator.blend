#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-027 -- Schillerviertel / Kurt-Schumacher-Strasse (Vorderer Westen, Tier 2)
Cycle 3 Builder (v4):
  * 8 strictly disjoint, balanced sub-block GLBs (<= 2.15 MiB target, ZERO decimation!):
      1. ks027_n1_paulus         : Pauluskirche (dark basalt Gothic nave/choir/tower + clocks),
                                   Karthaeuserstrasse west tram platform (tactile + windscreens + totem),
                                   Friedrich-Ebert / Friedrich-Engels sidewalks, Gruenderzeit blocks.
      2. ks027_n2_karth_ebert    : Karthaeuserstrasse east tram platform + bus stop cluster, NVV totem,
                                   Haus der Arbeitgeberverbaende, Friedrich-Ebert blocks + catenary.
      3. ks027_n3_altpost        : Alte Hauptpost (ONE 39-vertex monumental concave sandstone landmark),
                                   Friedrich-Ebert sidewalks, catenary masts, crosswalks.
      4. ks027_n4_staende        : Staendeplatz twin tram platforms (tactile + windscreens + totems),
                                   school/retail blocks, multi-wing dry rect clusters, catenary.
      5. ks027_s1_schiller_west  : Schillerviertel west (Koelnische/Friedrich-Engels), Unitarier church,
                                   beveled granite sidewalks, parked cars, hedges.
      6. ks027_s2_familia        : St. Familia (dark basalt cruciform Gothic church, rose windows,
                                   clock tower), Kirche Sankt Familia bus stop, Karthaeuserstrasse sidewalks.
      7. ks027_s3_sparkassen     : SparkassenVersicherung AG (cantilevered upper setbacks, full-height
                                   concrete fins, louvred penthouses), Landesbetrieb Landwirtschaft Hessen.
      8. ks027_s4_tower          : 52.6m sculptural high-rise tower with vertical concrete piers & mast,
                                   Kunst Akademie Deventer, OSM zebra crossing, southern sidewalks.
  * ALL 243 unique LoD2/OSM buildings modeled (5 bespoke heroes + 4 dry-rect clusters + 234 standard/micro),
    zero decimation; lean 2-quad windows on upper/rear faces, detailed casement/shutter windows on
    street-level main faces; ribbon bands on offices/schools; asphalt-safe shopfronts & awnings.
  * Continuous beveled granite curb/paver sidewalks via mapkit add_sidewalk (curb_wavy=0, road_hits=0),
    RM_ZebraWhiteDE flush crosswalks, TactileYellowDE platform strips, KVG/NVV departure totems,
    glass windscreens, parked cars, expanded hedges & 190+ native tree_*_lod1.glb instances (never baked).
Strictly ASCII / English (zero Cyrillic). Never uses forbidden hedge core token names.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import unicodedata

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
except Exception:
    pass

import bpy
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y
import mapkit.architecture as mk_arch
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-027"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-027"
BUILD_DIR = SDIR + "/build"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
LAYOUT_JSON = BUILD_DIR + "/ks027_layout.json"
FSB_JSON = BUILD_DIR + "/fsb_sector.json"
os.makedirs(EXPORTS_DIR, exist_ok=True)
TILES = [(411, 385), (411, 386), (412, 385), (412, 386)]
SECTOR_BBOX = (5600.0, 6080.0, -7280.0, -6840.0)

# ---------------------------------------------------------------------------
# 8 strictly disjoint sub-blocks with row-dependent vertical split lines:
#   N row (z >= -7080): cuts at X = 5712.9, 5819.8, 5955.1
#   S row (z <  -7080): cuts at X = 5780.9, 5920.0, 6005.0
# Every building is assigned WHOLE by footprint centroid -> zero clip seams.
# Masks are inset 0.5 m inside each block domain (1.0 m gaps at cuts, strictly disjoint).
# ---------------------------------------------------------------------------
Z_SPLIT = -7080.0
CUTS_N = [5712.9, 5819.8, 5955.1]
CUTS_S = [5780.9, 5920.0, 6005.0]

BLOCKS = {
    "ks027_n1_paulus": {
        "name": "KS-027 N1 Pauluskirche & Karthaeuserstrasse West",
        "tag": "n1",
        "anchor": (5656.45, -6960.0),
        "domain": (5600.0, 5712.9, -7080.0, -6840.0),
        "mask": {"minX": 5600.5, "maxX": 5712.4, "minZ": -7079.5, "maxZ": -6840.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_n2_karth_ebert": {
        "name": "KS-027 N2 Karthaeuserstrasse & Friedrich-Ebert",
        "tag": "n2",
        "anchor": (5766.35, -6960.0),
        "domain": (5712.9, 5819.8, -7080.0, -6840.0),
        "mask": {"minX": 5713.4, "maxX": 5819.3, "minZ": -7079.5, "maxZ": -6840.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_n3_altpost": {
        "name": "KS-027 N3 Alte Hauptpost & Friedrich-Ebert",
        "tag": "n3",
        "anchor": (5887.45, -6960.0),
        "domain": (5819.8, 5955.1, -7080.0, -6840.0),
        "mask": {"minX": 5820.3, "maxX": 5954.6, "minZ": -7079.5, "maxZ": -6840.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_n4_staende": {
        "name": "KS-027 N4 Staendeplatz & Friedrich-Ebert East",
        "tag": "n4",
        "anchor": (6017.55, -6960.0),
        "domain": (5955.1, 6080.0, -7080.0, -6840.0),
        "mask": {"minX": 5955.6, "maxX": 6079.5, "minZ": -7079.5, "maxZ": -6840.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_s1_schiller_west": {
        "name": "KS-027 S1 Schillerviertel West & Unitarier",
        "tag": "s1",
        "anchor": (5690.45, -7180.0),
        "domain": (5600.0, 5780.9, -7280.0, -7080.0),
        "mask": {"minX": 5600.5, "maxX": 5780.4, "minZ": -7279.5, "maxZ": -7080.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_s2_familia": {
        "name": "KS-027 S2 St. Familia & Schillerviertel Mitte",
        "tag": "s2",
        "anchor": (5850.45, -7180.0),
        "domain": (5780.9, 5920.0, -7280.0, -7080.0),
        "mask": {"minX": 5781.4, "maxX": 5919.5, "minZ": -7279.5, "maxZ": -7080.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_s3_sparkassen": {
        "name": "KS-027 S3 SparkassenVersicherung & Landwirtschaft",
        "tag": "s3",
        "anchor": (5962.5, -7180.0),
        "domain": (5920.0, 6005.0, -7280.0, -7080.0),
        "mask": {"minX": 5920.5, "maxX": 6004.5, "minZ": -7279.5, "maxZ": -7080.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
    "ks027_s4_tower": {
        "name": "KS-027 S4 High-Rise Tower & Kunstakademie",
        "tag": "s4",
        "anchor": (6042.5, -7180.0),
        "domain": (6005.0, 6080.0, -7280.0, -7080.0),
        "mask": {"minX": 6005.5, "maxX": 6079.5, "minZ": -7279.5, "maxZ": -7080.5},
        "radius": 250.0,
        "win_budget": 9999,
    },
}
OLD_GLBS = [
    "ks027_nw_paulus.glb", "ks027_n_altpost.glb", "ks027_ne_staende.glb",
    "ks027_sw_schiller.glb", "ks027_s_familia.glb", "ks027_se_tower.glb",
]
# Recovered asphalt-clear polygons for buildings whose raw LoD2 footprint clipped live FSB asphalt.
C3_RECOVERED = {
    "Building_DEHE061800018IV7": [
        [6044.67, -6923.61], [6044.77, -6924.44], [6045.01, -6926.10], [6032.10, -6927.65],
        [6030.86, -6914.77], [6043.94, -6915.68], [6044.01, -6916.52],
    ],
    "Building_DEHE06180000xcdF": [
        [5893.19, -6959.19], [5893.19, -6958.97], [5893.34, -6957.97], [5893.97, -6957.31],
        [5894.53, -6956.75], [5895.02, -6957.20], [5897.02, -6959.22], [5897.99, -6960.22],
        [5898.34, -6960.67], [5897.99, -6961.00], [5897.43, -6961.44], [5897.01, -6961.77],
        [5896.03, -6961.88], [5895.61, -6961.88], [5895.06, -6961.08], [5894.02, -6960.31],
        [5893.19, -6959.41],
    ],
    "way/106606728": [
        [5659.77, -7101.89], [5659.66, -7100.49], [5658.80, -7089.91], [5641.36, -7091.69],
        [5639.04, -7091.93], [5640.14, -7103.84], [5642.45, -7103.62], [5648.87, -7103.01],
        [5648.80, -7102.17], [5651.28, -7101.97], [5651.34, -7102.68],
    ],
}
# Multi-wing / sprawling low buildings whose single raw polygon encloses live asphalt alleys:
# modeled as clusters of verified dry rectangular wings [x0, x1, z0, z1].
C3_CLUSTERS = {
    "Building_DEHE06180000xcNV": {
        "height": 9.0, "wall": "PlasterOchreDE", "roof": "concrete_conc", "plinth": "plinth_dark_de",
        "rects": [
            [5995.6, 6034.6, -7042.6, -7034.6],
            [6012.6, 6019.6, -7024.6, -7018.6],
            [6013.6, 6033.6, -7026.6, -7025.6],
            [6038.0, 6054.0, -7044.5, -7043.6],
            [6021.6, 6024.6, -7060.6, -7056.6],
            [6017.6, 6020.4, -7062.0, -7056.8],
        ],
    },
    "Building_DEHE06180000xc75": {
        "height": 3.2, "wall": "ConcreteLightDE", "roof": "concrete_conc", "plinth": "plinth_dark_de",
        "rects": [
            [5966.6, 5971.4, -6949.1, -6941.5],
            [5966.6, 5984.1, -6942.2, -6941.0],
            [5978.9, 5982.9, -6953.6, -6949.6],
        ],
    },
    "way/365347539": {
        "height": 10.65, "wall": "plaster_grey_de", "roof": "roof_metal_de", "plinth": "plinth_dark_de",
        "rects": [
            [5751.8, 5753.6, -7236.4, -7232.5],
            [5751.75, 5753.55, -7234.0, -7230.1],
        ],
    },
    "way/1316998210": {
        "height": 7.0, "wall": "plaster_grey_de", "roof": "concrete_conc", "plinth": "plinth_dark_de",
        "rects": [
            [6017.5, 6018.5, -7180.8, -7178.0],
        ],
    },
    "Building_DEHE061800018IUS": {
        "height": 9.19, "wall": "stone_wall_de", "roof": "roof_slate_de", "plinth": "SandstoneTrimDE",
        "rects": [
            [5905.05, 5905.65, -6929.85, -6929.25],
        ],
    },
}

# Clean asphalt-free concave polygon of Alte Hauptpost (39 vertices, from Loesung30 raster trace)
ALTE_HAUPT_POST_POLY = [
    [5908.5, -7014.0], [5900.5, -7005.5], [5899.0, -7007.0], [5896.5, -7006.5],
    [5888.0, -7015.5], [5870.0, -6997.5], [5864.5, -6996.0], [5859.0, -6998.0],
    [5857.5, -6999.5], [5856.0, -7003.5], [5855.0, -7014.5], [5858.5, -7015.0],
    [5859.5, -7014.0], [5861.0, -7002.5], [5863.0, -7001.0], [5866.5, -7000.5],
    [5885.0, -7018.5], [5874.5, -7031.0], [5828.0, -7023.5], [5833.5, -6992.0],
    [5835.0, -6978.0], [5837.0, -6970.0], [5841.5, -6964.0], [5841.0, -6960.0],
    [5845.0, -6956.5], [5852.5, -6954.0], [5857.5, -6954.5], [5859.0, -6956.0],
    [5859.0, -6958.0], [5864.0, -6959.0], [5870.0, -6962.5], [5898.0, -6990.5],
    [5902.5, -6993.5], [5912.5, -7004.0], [5916.0, -7006.5],
]
# Note: the 39-vertex trace from the raster pass (with extra notch detail) follows the
# DOP20 roof outline and keeps every wall >= 0.30 m away from live FSB GM_ASPHALT.
ALTE_HAUPT_POST_POLY = [
    [5908.5, -7014.0], [5900.5, -7005.5], [5899.0, -7007.0], [5896.5, -7006.5],
    [5888.0, -7015.5], [5870.0, -6997.5], [5864.5, -6996.0], [5859.0, -6998.0],
    [5857.5, -6999.5], [5856.0, -7003.5], [5855.0, -7014.5], [5858.5, -7015.0],
    [5859.5, -7014.0], [5861.0, -7002.5], [5863.0, -7001.0], [5866.5, -7000.5],
    [5885.0, -7018.5], [5876.0, -7028.0], [5876.0, -7029.5], [5874.5, -7031.0],
    [5872.0, -7031.5], [5869.0, -7029.5], [5828.0, -7023.5], [5833.5, -6992.0],
    [5835.0, -6978.0], [5837.0, -6970.0], [5841.5, -6964.0], [5841.0, -6960.0],
    [5845.0, -6956.5], [5852.5, -6954.0], [5857.5, -6954.5], [5859.0, -6956.0],
    [5859.0, -6958.0], [5864.0, -6959.0], [5870.0, -6962.5], [5898.0, -6990.5],
    [5902.5, -6993.5], [5912.5, -7004.0], [5916.0, -7006.5],
]
SPARKASSEN_POLY = [
    [5991.2, -7239.9], [5988.2, -7225.5], [5998.4, -7221.9], [5991.2, -7219.5],
    [5988.2, -7189.5], [5981.6, -7190.1], [5981.6, -7193.7], [5973.8, -7194.3],
    [5973.2, -7191.3], [5967.2, -7191.9], [5966.6, -7209.3], [5959.4, -7209.9],
    [5961.8, -7178.1], [6007.4, -7173.3], [6008.6, -7187.1], [6002.0, -7187.7],
    [6005.6, -7218.9], [5999.6, -7221.3], [6003.2, -7223.1], [6005.6, -7236.9],
]
TOWER_POLY = [
    [6065.6, -7188.3], [6053.2, -7189.5], [6053.2, -7191.9], [6050.0, -7192.3],
    [6050.4, -7194.7], [6020.0, -7196.7], [6018.0, -7173.5], [6046.0, -7170.7],
    [6046.0, -7167.5], [6048.8, -7167.1], [6050.4, -7167.1], [6050.8, -7170.3],
    [6063.6, -7168.7],
]

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
WALL_PALETTE = [
    "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE",
    "PlasterSageDE", "brick_sand_de", "brick_red_de", "plaster_grey_de",
    "PlasterSlateBlueDE", "stone_wall_de",
]
SHOP_NAMES = [
    "TEGUT", "APOTHEKE", "BUCHHANDLUNG", "BAECKEREI", "OPTIK",
    "FRISEUR", "REISEBUERO", "FOTOSTUDIO", "BLUMENHAUS", "KONDITOREI",
    "MODEHAUS", "SCHUHE", "DROGERIE", "GALERIE", "JUWELIER",
    "BANK", "RESTAURANT", "BISTRO", "SPORT", "TEEHAUS",
]
SIGN_COLORS = [
    ((16, 94, 56), (248, 246, 236)),     # TEGUT forest green
    ((150, 24, 28), (252, 244, 232)),    # pharmacy / bakery deep red
    ((26, 52, 98), (246, 246, 240)),     # bank / office navy
    ((8, 8, 10), (250, 250, 248)),       # black / white
    ((120, 22, 44), (250, 240, 238)),    # burgundy retail
    ((214, 162, 28), (24, 22, 18)),      # ochre yellow
    ((22, 96, 98), (246, 248, 244)),     # teal
    ((66, 44, 28), (248, 240, 224)),     # timber brown
]
AWNING_KEYS = [
    "ShopSign_AwningRedCreamDE", "ShopSign_AwningForestDE",
    "ShopSign_AwningBurgundyDE", "ShopSign_AwningNavyDE", "ShopSign_AwningOchreDE",
]
AWNING_COLORS = [
    ((168, 34, 30), (236, 220, 188)),   # red/cream
    ((26, 92, 52), (222, 214, 182)),    # forest green/cream
    ((122, 20, 34), (228, 202, 182)),   # burgundy/cream
    ((26, 48, 94), (222, 220, 206)),    # navy/stone
    ((196, 146, 38), (238, 226, 192)),  # ochre/cream
]
TERRAIN_TREES: list[tuple[float, float]] = []
GLOBAL_LAMPS: list[tuple[float, float]] = []


# ---------------------------------------------------------------------------
# Text & polygon helpers
# ---------------------------------------------------------------------------

def ascii_german(text: str, max_len: int = 24) -> str:
    txt = str(text or "")
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"),
                 ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue")):
        txt = txt.replace(a, b)
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode("ascii")
    txt = "".join(ch for ch in txt if 32 <= ord(ch) < 127)
    return txt.strip()[:max_len]


def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_area(pts):
    return abs(poly_signed_area(pts)) if len(pts) >= 3 else 0.0


def poly_centroid(pts):
    a = poly_signed_area(pts)
    if abs(a) < 1e-6:
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    cx = cz = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        cr = x0 * z1 - x1 * z0
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    return (cx / (6.0 * a), cz / (6.0 * a))


def ensure_ccw_phys(pts):
    """Physical CCW in world (X East, Z South): shoelace area2 < 0 so outward normal = (-uz, ux)."""
    return list(pts) if poly_signed_area(pts) < 0 else list(reversed(pts))


def clean_poly(pts, min_seg=0.25):
    out = []
    for p in pts:
        p = (float(p[0]), float(p[1]))
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > min_seg:
            out.append(p)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_seg:
        out.pop()
    return out


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            xin = x0 + (z - z0) * (x1 - x0) / (z1 - z0)
            if x < xin:
                inside = not inside
    return inside


def seg_point_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def poly_clear_of_buildings(fps, x, z, margin=1.0):
    for fp in fps:
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        if x < min(xs) - margin or x > max(xs) + margin or z < min(zs) - margin or z > max(zs) + margin:
            continue
        if point_in_poly(x, z, fp):
            return False
        n = len(fp)
        for i in range(n):
            a = fp[i]
            b = fp[(i + 1) % n]
            if seg_point_dist(x, z, a[0], a[1], b[0], b[1]) < margin:
                return False
    return True


def _covers_asphalt(scene, x, z, pad=0.6):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.707, pad * 0.707), (-pad * 0.707, pad * 0.707),
                   (pad * 0.707, -pad * 0.707), (-pad * 0.707, -pad * 0.707)):
        if is_asphalt(f, x + ox, z + oz):
            return True
    return False


def poly_clear_of_asphalt(scene, fp, pad=0.45):
    n = len(fp)
    cx, cz = poly_centroid(fp)
    if _covers_asphalt(scene, cx, cz, pad=pad):
        return False
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(L / 0.75)))
        for q in range(ns + 1):
            t = q / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(scene, x, z, pad=pad):
                return False
    return True


def safe_polygon_footprint(scene, raw_poly, min_area=15.0, max_pts=12, pad=0.45):
    """Clean, cap to max_pts, and shrink toward centroid until clear of asphalt & buildings."""
    pts = ensure_ccw_phys(clean_poly(raw_poly, 0.3))
    if len(pts) < 3:
        return None
    if len(pts) > max_pts:
        step = len(pts) / float(max_pts)
        pts = [pts[int(i * step)] for i in range(max_pts)]
        pts = ensure_ccw_phys(clean_poly(pts, 0.3))
    if len(pts) < 3 or poly_area(pts) < min_area:
        return None
    cx, cz = poly_centroid(pts)
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.58):
        cand = ensure_ccw_phys([(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts])
        if poly_area(cand) < min_area:
            break
        if poly_clear_of_asphalt(scene, cand, pad=pad):
            return cand
    return None


def safe_quad_footprint(scene, raw_poly, raw_area, pad=0.50):
    """Try OBB quad decomposition for nearly-rectangular footprints (clear of asphalt)."""
    try:
        corners, m = kbk.oriented_rect_from_poly(raw_poly)
    except Exception:
        return None
    if m["area"] <= 1e-3:
        return None
    fit = raw_area / m["area"]
    if fit < 0.78:
        return None
    c = [(float(p[0]), float(p[1])) for p in corners]
    cx, cz = m["cx"], m["cz"]
    for s in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.78):
        cand = ensure_ccw_phys(clean_poly([(cx + (p[0] - cx) * s, cz + (p[1] - cz) * s) for p in c], 0.2))
        if len(cand) != 4:
            continue
        a = poly_area(cand)
        if a < max(16.0, raw_area * 0.66):
            continue
        if poly_clear_of_asphalt(scene, cand, pad=pad):
            return cand, fit
    return None


def ear_clip_triangulate(poly):
    """Triangulate a simple polygon (possibly concave). Returns list of world (x,z) triples."""
    pts = clean_poly(poly, 0.25)
    if len(pts) < 3:
        return []
    if poly_signed_area(pts) < 0:
        pts = list(reversed(pts))
    idx = list(range(len(pts)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 6000:
        guard += 1
        ear = False
        m = len(idx)
        for i in range(m):
            a = pts[idx[(i - 1) % m]]
            b = pts[idx[i]]
            c = pts[idx[(i + 1) % m]]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if cross <= 1e-9:
                continue
            ok = True
            for j in idx:
                p = pts[j]
                if p == a or p == b or p == c:
                    continue
                d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
                d2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
                d3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
                if d1 > 1e-9 and d2 > 1e-9 and d3 > 1e-9:
                    ok = False
                    break
            if ok:
                tris.append((a, b, c))
                idx.pop(i)
                ear = True
                break
        if not ear:
            break
    if len(idx) == 3:
        tris.append((pts[idx[0]], pts[idx[1]], pts[idx[2]]))
    return tris


# ---------------------------------------------------------------------------
# Low-level geometry emitters
# ---------------------------------------------------------------------------

def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_box_world((x0 - ax, -(z1 - az), y0 - ay), (x1 - ax, -(z0 - az), y1 - ay), mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def edge_frame(p0, p1, y_base=0.0, y_top=10.0):
    x0, z0 = float(p0[0]), float(p0[1])
    dx, dz = float(p1[0]) - x0, float(p1[1]) - z0
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    return {
        "p0": (x0, z0), "ux": ux, "uz": uz, "nx": -uz, "nz": ux, "L": L,
        "y_base": float(y_base), "y_top": float(y_top),
    }


def edge_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, float(y), fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def emit_edge_quad(scene, fr, u0, u1, y0, y1, out_d, mat, uv_rect=None, smooth=False):
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    p_bl = edge_pt(fr, u0, y0, out_d)
    p_br = edge_pt(fr, u1, y0, out_d)
    p_tr = edge_pt(fr, u1, y1, out_d)
    p_tl = edge_pt(fr, u0, y1, out_d)
    bl = scene.to_local(*p_bl)
    br = scene.to_local(*p_br)
    tr = scene.to_local(*p_tr)
    tl = scene.to_local(*p_tl)
    onx, ony = fr["nx"], -fr["nz"]
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    uv_m = float(scene.mesh.uv_meters)
    du = (u1 - u0) / uv_m
    dv = (y1 - y0) / uv_m
    if uv_rect is None:
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    else:
        uu0, vv0, uu1, vv1 = uv_rect
        uvs = [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)]
    if fnx * onx + fny * ony >= 0.0:
        pts = (bl, br, tr, tl)
    else:
        pts = (bl, tl, tr, br)
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_edge_box_strip(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Three-face horizontal moulding strip: front (d1), top (y1), bottom (y0)."""
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    emit_edge_quad(scene, fr, u0, u1, y0, y1, d1, mat)
    # top strip (face up)
    a = scene.to_local(*edge_pt(fr, u0, y1, d0))
    b = scene.to_local(*edge_pt(fr, u1, y1, d0))
    c = scene.to_local(*edge_pt(fr, u1, y1, d1))
    d = scene.to_local(*edge_pt(fr, u0, y1, d1))
    scene.mesh.add_quad_auto_uv(a, b, c, d, mat, force_up=True)
    # bottom strip
    a2 = scene.to_local(*edge_pt(fr, u0, y0, d0))
    b2 = scene.to_local(*edge_pt(fr, u1, y0, d0))
    c2 = scene.to_local(*edge_pt(fr, u1, y0, d1))
    d2 = scene.to_local(*edge_pt(fr, u0, y0, d1))
    scene.mesh.add_quad_auto_uv(a2, d2, c2, b2, mat, force_up=True)


def emit_reveal_jambs(scene, fr, u0, u1, y0, y1, mat, d_out=0.114, d_in=0.050, w=0.060):
    """Cycle 11: sloped recessed jamb cheeks (left & right) returning from proud sill/frame into the glass plane."""
    c_w = edge_pt(fr, 0.5 * (u0 + u1), 0.5 * (y0 + y1), 0.0)
    cen = scene.to_local(*c_w)
    for sgn, u_edge in ((-1.0, u0), (1.0, u1)):
        u_o = u_edge + sgn * 0.004
        u_i = u_edge - sgn * w
        pts = (
            scene.to_local(*edge_pt(fr, u_o, y0, d_out)),
            scene.to_local(*edge_pt(fr, u_i, y0, d_in)),
            scene.to_local(*edge_pt(fr, u_i, y1, d_in)),
            scene.to_local(*edge_pt(fr, u_o, y1, d_out)),
        )
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (cen[0] - pts[0][0]) + ny * (cen[1] - pts[0][1]) + nz * (cen[2] - pts[0][2]) < 0.0:
            pts = (pts[0], pts[3], pts[2], pts[1])
        scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat)


def emit_up_tri(scene, pa, pb, pc, mat, uv_scale=0.5):
    la = scene.to_local(*pa)
    lb = scene.to_local(*pb)
    lc = scene.to_local(*pc)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        lb, lc = lc, lb
        e1, e2 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]), (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    u1 = math.hypot(e1[0], e1[1]) * uv_scale
    u2 = math.hypot(e2[0], e2[1]) * uv_scale
    idxs = [scene.mesh.add_vert(*la), scene.mesh.add_vert(*lb), scene.mesh.add_vert(*lc)]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (u1, 0.0), (0.0, u2)], smooth=False)


# ---------------------------------------------------------------------------
# Custom polygonal (concave) building shell: walls + plinth + parapet + ear-clipped roof
# ---------------------------------------------------------------------------

def handle_gmin(scene, fp):
    cx, cz = poly_centroid(fp)
    gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
    samp = [(float(p[0]), float(p[1])) for p in fp] + [(cx, cz)]
    for i in range(len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        samp.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    for px, pz in samp:
        gy = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8))
        if gy < gmin:
            gmin = gy
    return gmin


def build_custom_poly_shell(scene, fp, eave_y, wall_mat, roof_mat, plinth_h=0.65,
                            plinth_mat="SandstoneTrimDE", parapet_h=0.55,
                            cornice_mat="SandstoneTrimDE", name="polybld", lean_parapet=False):
    fp = ensure_ccw_phys(clean_poly(fp, 0.25))
    n = len(fp)
    gmin = handle_gmin(scene, fp)
    plinth_top = gmin + plinth_h
    y_base = gmin - 1.9
    frames = []
    for i in range(n):
        fr = edge_frame(fp[i], fp[(i + 1) % n], plinth_top, eave_y)
        frames.append(fr)
        L = fr["L"]
        # buried skirt + plinth
        emit_edge_quad(scene, fr, -0.02, L + 0.02, y_base, plinth_top, 0.035, plinth_mat)
        # wall
        emit_edge_quad(scene, fr, 0.0, L, plinth_top, eave_y, 0.0, wall_mat)
        # cornice band
        if cornice_mat and L >= 1.6:
            emit_edge_box_strip(scene, fr, -0.05, L + 0.05, eave_y - 0.38, eave_y, 0.0, 0.24, cornice_mat)
        # parapet outer + coping + inner
        top_y = eave_y + parapet_h
        emit_edge_quad(scene, fr, 0.0, L, eave_y, top_y, 0.10, wall_mat)
        # coping top strip
        a = scene.to_local(*edge_pt(fr, 0.0, top_y, 0.10))
        b = scene.to_local(*edge_pt(fr, L, top_y, 0.10))
        c = scene.to_local(*edge_pt(fr, L, top_y, -0.30))
        d = scene.to_local(*edge_pt(fr, 0.0, top_y, -0.30))
        scene.mesh.add_quad_auto_uv(a, b, c, d, "granite_de", force_up=True)
        # inner parapet face (kept strictly inside footprint to avoid corner overhang onto asphalt)
        if not lean_parapet:
            emit_edge_quad(scene, fr, 0.0, L, eave_y + 0.16, top_y, -0.30, wall_mat)
    # roof deck (ear-clipped triangles, up-facing)
    deck_y = eave_y + 0.16
    tris = ear_clip_triangulate(fp)
    if tris:
        for a, b, c in tris:
            emit_up_tri(scene, (a[0], deck_y, a[1]), (b[0], deck_y, b[1]), (c[0], deck_y, c[1]), roof_mat, 0.5)
    else:
        cx, cz = poly_centroid(fp)
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            emit_up_tri(scene, (cx, deck_y, cz), (a[0], deck_y, a[1]), (b[0], deck_y, b[1]), roof_mat, 0.5)
    # collision box
    try:
        corners, m = kbk.oriented_rect_from_poly(fp)
        scene.register_collision_box(
            box_id=name, kind="building", cx=m["cx"], cz=m["cz"],
            length=m["length"], width=m["width"], yaw_deg=math.degrees(m["yaw_rad"]),
            base_y=gmin, height=(top_y - gmin), footprint_xz=[[round(p[0], 2), round(p[1], 2)] for p in fp],
        )
    except Exception:
        pass
    return {"frames": frames, "gmin": gmin, "plinth_top": plinth_top,
            "eave_y": eave_y, "top_y": top_y, "fp": fp, "name": name}


# ---------------------------------------------------------------------------
# Window, ribbon, shopfront, portal, buttress, lancet emitters
# ---------------------------------------------------------------------------

def _win_hash(idx, fl, b, ei, salt=0):
    """Deterministic integer hash in [0,1) for per-window blind/curtain/reveal variation."""
    h = (int(idx) * 374761393 + int(fl) * 668265263 + int(b) * 2147483647
         + int(ei) * 2246822519 + int(salt) * 3266489917) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= (h >> 16)
    return (h & 0xFFFF) / 65536.0


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat="WhiteFrameDE",
                style="casement", wall_mat=None, blind_mat=None, blind_frac=0.0,
                blind_side=None, add_sill=False, add_lintel=False, glass_uv=0):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    if style == "lean":
        # Ultra-lean 2-quad window: slightly proud painted frame plate + inset glass quad (8 verts),
        # plus optional 1-quad roller-blind / curtain card and thin reveal sill/lintel on street faces.
        emit_edge_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.12, y1 + 0.10, 0.035, frame_mat)
        # varied panes across the 2x2 dark-glass atlas (bright sheen / medium / dark charcoal quadrants)
        uv_glass = ((0.03, 0.03, 0.47, 0.97), (0.53, 0.03, 0.97, 0.97),
                    (0.03, 0.53, 0.47, 0.97), (0.53, 0.53, 0.97, 0.97))[glass_uv % 4]
        emit_edge_quad(scene, fr, u0, u1, y0, y1, 0.055, "THA7WindowAtlasDE", uv_rect=uv_glass)
        if add_sill:
            # Cycle 11: deep 3-face sill ledge (front + top return + soffit) + sloped recessed jamb cheeks
            emit_edge_box_strip(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.17, y0 - 0.09, 0.020, 0.115, frame_mat)
        if add_lintel:
            emit_edge_box_strip(scene, fr, u0 - 0.12, u1 + 0.12, y1 + 0.11, y1 + 0.19, 0.020, 0.105, frame_mat)
        if add_sill or add_lintel:
            emit_reveal_jambs(scene, fr, u0, u1, y0, y1, frame_mat)
        if blind_mat and blind_frac > 0.0:
            bh = max(0.16, min(wh * 0.78, wh * blind_frac))
            emit_edge_quad(scene, fr, u0 + 0.025, u1 - 0.025, y1 - bh, y1 - 0.012, 0.064, blind_mat)
        if blind_side is not None:
            side_tag, sw_frac, smat = blind_side
            sw = max(0.12, min(ww * 0.34, ww * sw_frac))
            if side_tag == "L":
                emit_edge_quad(scene, fr, u0 + 0.02, u0 + 0.02 + sw, y0 + 0.025, y1 - 0.02, 0.063, smat)
            else:
                emit_edge_quad(scene, fr, u1 - 0.02 - sw, u1 - 0.02, y0 + 0.025, y1 - 0.02, 0.063, smat)
        return
    emit_edge_quad(scene, fr, u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE",
                   uv_rect=((0.03, 0.03, 0.47, 0.97), (0.53, 0.03, 0.97, 0.97),
                            (0.03, 0.53, 0.47, 0.97), (0.53, 0.53, 0.97, 0.97))[glass_uv % 4])
    fw, fd = 0.085, 0.085
    emit_edge_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_edge_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_edge_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_edge_quad(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        emit_edge_quad(scene, fr, um - 0.032, um + 0.032, y0 + fw, y1 - fw, 0.07, frame_mat)
    # sill + lintel
    emit_edge_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.11, y0 - 0.04, 0.14, frame_mat)
    emit_edge_quad(scene, fr, u0 - 0.05, u1 + 0.05, y1, y1 + 0.08, 0.11, frame_mat)
    if style == "shutter":
        # timber/steel roller shutter panels flanking the window (German Raffstore)
        emit_edge_quad(scene, fr, u0 - 0.42, u0 - 0.09, y0, y1, 0.075, "ShutterGreenDE")
        emit_edge_quad(scene, fr, u1 + 0.09, u1 + 0.42, y0, y1, 0.075, "ShutterGreenDE")
    # Cycle 9: full 3D casements also carry recessed roller-blind / curtain cards inside the frame
    if blind_mat and blind_frac > 0.0:
        bh = max(0.16, min(wh * 0.78, wh * blind_frac))
        emit_edge_quad(scene, fr, u0 + 0.055, u1 - 0.055, y1 - 0.055 - bh, y1 - 0.055, 0.060, blind_mat)
    if blind_side is not None:
        side_tag, sw_frac, smat = blind_side
        sw = max(0.12, min(ww * 0.34, ww * sw_frac))
        if side_tag == "L":
            emit_edge_quad(scene, fr, u0 + 0.055, u0 + 0.055 + sw, y0 + 0.055, y1 - 0.055, 0.059, smat)
        else:
            emit_edge_quad(scene, fr, u1 - 0.055 - sw, u1 - 0.055, y0 + 0.055, y1 - 0.055, 0.059, smat)


def emit_ribbon_band(scene, fr, u0, u1, y0, h, frame_mat="DarkMetalFrameDE", bay_m=2.6, sill=True,
                     skip_end_mullions=False, uv_rect=None, mullions=True):
    """Continuous modern ribbon window band with vertical mullions (energy-efficient)."""
    if u1 - u0 < 1.2:
        return
    y1 = y0 + h
    if uv_rect is None:
        uv_rect = (0.06, 0.06, 0.94, 0.94)
    emit_edge_quad(scene, fr, u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv_rect=uv_rect)
    fw = 0.11
    emit_edge_quad(scene, fr, u0, u1, y1 - fw, y1, 0.09, frame_mat)
    emit_edge_quad(scene, fr, u0, u1, y0, y0 + fw, 0.09, frame_mat)
    nm = max(1, int(round((u1 - u0) / bay_m)))
    k_start = 1 if (skip_end_mullions and nm >= 2) else 0
    k_end = nm if skip_end_mullions else nm + 1
    n_mull = 0
    if mullions:
        for k in range(k_start, k_end):
            um = u0 + (u1 - u0) * k / nm
            um = max(u0 + 0.03, min(u1 - 0.03, um))
            emit_edge_quad(scene, fr, um - 0.045, um + 0.045, y0, y1, 0.075, frame_mat)
            n_mull += 1
    if sill:
        emit_edge_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.13, y0 - 0.045, 0.16, frame_mat)
    return n_mull


def emit_shopfront(scene, fr, u0, u1, y_base, gh, sign_key, frame_mat="DarkMetalFrameDE",
                   awning_mat=None, awning_depth=0.0, awning_strip=0.10):
    """Proud 3D ground-floor storefront: stallriser, glass, mullions, sign fascia, optional awning."""
    if u1 - u0 < 1.2:
        return
    y0 = y_base + 0.04
    y_glass0 = y0 + 0.52
    y_glass1 = y_base + gh - 0.52
    # stallriser plinth band
    emit_edge_quad(scene, fr, u0, u1, y0, y_glass0, 0.065, "plinth_dark_de")
    # glazed band
    emit_edge_quad(scene, fr, u0 + 0.05, u1 - 0.05, y_glass0, y_glass1, 0.035,
                   "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # frame rails
    emit_edge_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0, y0 + 0.09, 0.095, frame_mat)
    emit_edge_quad(scene, fr, u0 - 0.04, u1 + 0.04, y_glass0 - 0.04, y_glass0 + 0.05, 0.095, frame_mat)
    emit_edge_quad(scene, fr, u0 - 0.04, u1 + 0.04, y_glass1 - 0.05, y_glass1 + 0.04, 0.095, frame_mat)
    # jambs
    emit_edge_quad(scene, fr, u0 - 0.04, u0 + 0.05, y0, y_glass1 + 0.04, 0.095, frame_mat)
    emit_edge_quad(scene, fr, u1 - 0.05, u1 + 0.04, y0, y_glass1 + 0.04, 0.095, frame_mat)
    # vertical mullions
    nm = max(2, int(round((u1 - u0) / 2.1)))
    door_k = max(1, nm // 6)
    for k in range(1, nm):
        um = u0 + (u1 - u0) * k / nm
        emit_edge_quad(scene, fr, um - 0.04, um + 0.04, y_glass0, y_glass1, 0.075, frame_mat)
    # dark entrance door panel in one bay
    du0 = u0 + (u1 - u0) * door_k / nm + 0.07
    du1 = u0 + (u1 - u0) * (door_k + 1) / nm - 0.07
    if du1 - du0 > 0.6:
        emit_edge_quad(scene, fr, du0, du1, y0 + 0.06, y_glass1, 0.06, "plinth_dark_de")
        emit_edge_quad(scene, fr, du0 + 0.16, du1 - 0.16, y_glass0 + 0.35, y_glass1 - 0.25, 0.075,
                       "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # sign fascia band + crisp PIL sign plate
    fy0 = y_base + gh - 0.44
    fy1 = y_base + gh + 0.14
    emit_edge_quad(scene, fr, u0 - 0.07, u1 + 0.07, fy0, fy1 + 0.05, 0.095, frame_mat)
    emit_edge_box_strip(scene, fr, u0 - 0.09, u1 + 0.09, fy1 + 0.05, fy1 + 0.12, 0.0, 0.16, frame_mat)
    if sign_key:
        emit_edge_quad(scene, fr, u0 + 0.18, u1 - 0.18, fy0 + 0.05, fy1 - 0.02, 0.108,
                       sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # fabric awning sloping outward (only when strip verified clear of asphalt)
    if awning_mat and awning_depth >= 0.35:
        y_att = y_base + gh - 0.50
        y_out = y_att - 0.26
        au0, au1 = u0 + 0.12, u1 - 0.12
        d_in = 0.10
        d_out = d_in + awning_depth
        # top slope
        p0 = scene.to_local(*edge_pt(fr, au0, y_att, d_in))
        p1 = scene.to_local(*edge_pt(fr, au1, y_att, d_in))
        p2 = scene.to_local(*edge_pt(fr, au1, y_out, d_out))
        p3 = scene.to_local(*edge_pt(fr, au0, y_out, d_out))
        # ensure up-facing
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz >= 0.0:
            idxs = [scene.mesh.add_vert(*q) for q in (p0, p1, p2, p3)]
            scene.mesh.add_face(idxs, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            idxs_u = [scene.mesh.add_vert(*q) for q in (p3, p2, p1, p0)]
            scene.mesh.add_face(idxs_u, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        else:
            idxs = [scene.mesh.add_vert(*q) for q in (p0, p3, p2, p1)]
            scene.mesh.add_face(idxs, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            idxs_u = [scene.mesh.add_vert(*q) for q in (p1, p2, p3, p0)]
            scene.mesh.add_face(idxs_u, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # front valance
        v_bot = y_out - 0.14
        v0 = scene.to_local(*edge_pt(fr, au0, v_bot, d_out))
        v1 = scene.to_local(*edge_pt(fr, au1, v_bot, d_out))
        v2 = scene.to_local(*edge_pt(fr, au1, y_out, d_out))
        v3 = scene.to_local(*edge_pt(fr, au0, y_out, d_out))
        idxs_v = [scene.mesh.add_vert(*q) for q in (v0, v1, v2, v3)]
        scene.mesh.add_face(idxs_v, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        idxs_vb = [scene.mesh.add_vert(*q) for q in (v3, v2, v1, v0)]
        scene.mesh.add_face(idxs_vb, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def emit_entry_portal(scene, fr, uc, y0, frame_mat="DarkMetalFrameDE",
                      door_mat="plinth_dark_de", trim_mat="SandstoneTrimDE", with_canopy=True):
    w = 1.15
    h = 2.15
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    # stone surround jambs + lintel
    emit_edge_quad(scene, fr, u0 - 0.20, u0, y0 - 0.05, y0 + h + 0.20, 0.12, trim_mat)
    emit_edge_quad(scene, fr, u1, u1 + 0.20, y0 - 0.05, y0 + h + 0.20, 0.12, trim_mat)
    emit_edge_quad(scene, fr, u0 - 0.22, u1 + 0.22, y0 + h, y0 + h + 0.22, 0.14, trim_mat)
    # door panel
    emit_edge_quad(scene, fr, u0, u1, y0, y0 + h, 0.055, door_mat)
    emit_edge_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.10, y0 + h - 0.06, 0.068, frame_mat)
    # door glazing strip
    emit_edge_quad(scene, fr, u0 + 0.22, u1 - 0.22, y0 + 0.85, y0 + h - 0.25, 0.078,
                   "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # canopy slab
    if with_canopy:
        emit_edge_box_strip(scene, fr, u0 - 0.38, u1 + 0.38, y0 + h + 0.20, y0 + h + 0.32, 0.0, 0.62, frame_mat)


def emit_buttress(scene, fr, uc, gy, top_y, mat="BasaltAshlarDE", trim_mat="SandstoneTrimDE", pinnacle=True):
    L = fr["L"]
    uc = max(0.5, min(L - 0.5, uc))
    yaw = math.atan2(fr["uz"], fr["ux"])
    h_total = max(1.0, top_y - (gy - 0.5))
    mid_y = gy + 0.35 + h_total * 0.55
    # lower heavier pier
    cx1 = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.22
    cz1 = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.22
    add_oriented_bar(scene, cx1, (gy - 0.5 + mid_y) * 0.5, cz1, yaw, 0.86, 0.66, (mid_y - (gy - 0.5)), mat)
    # pale sandstone base plinth block + sloped weathering cap at set-off
    add_oriented_bar(scene, cx1, gy + 0.26, cz1, yaw, 1.00, 0.78, 0.62, trim_mat)
    add_oriented_bar(scene, cx1, mid_y + 0.10, cz1, yaw, 0.94, 0.72, 0.20, trim_mat)
    # upper slimmer pier
    cx2 = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.14
    cz2 = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.14
    add_oriented_bar(scene, cx2, (mid_y + top_y) * 0.5, cz2, yaw, 0.64, 0.44, max(0.4, top_y - mid_y), mat)
    # stone cap + smaller upper pinnacle cap
    add_oriented_bar(scene, cx2, top_y + 0.10, cz2, yaw, 0.76, 0.50, 0.22, trim_mat)
    if pinnacle:
        add_oriented_bar(scene, cx2, top_y + 0.30, cz2, yaw, 0.50, 0.34, 0.18, trim_mat)


def emit_lancet_window(scene, fr, uc, y0, w=1.05, h_rect=3.0, arch_h=0.85,
                       frame_mat="SandstoneTrimDE"):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y1 = y0 + h_rect
    ua = uc
    ya = y1 + arch_h
    # glass rectangle
    emit_edge_quad(scene, fr, u0, u1, y0, y1, 0.035, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
    # triangular pointed-arch glass top
    g0 = scene.to_local(*edge_pt(fr, u0, y1, 0.035))
    g1 = scene.to_local(*edge_pt(fr, u1, y1, 0.035))
    g2 = scene.to_local(*edge_pt(fr, ua, ya, 0.035))
    onx, ony = fr["nx"], -fr["nz"]
    e1 = (g1[0] - g0[0], g1[1] - g0[1], g1[2] - g0[2])
    e2 = (g2[0] - g0[0], g2[1] - g0[1], g2[2] - g0[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * onx + fny * ony >= 0.0:
        pts_g = (g0, g1, g2)
    else:
        pts_g = (g0, g2, g1)
    scene.mesh.add_face([scene.mesh.add_vert(*q) for q in pts_g], "THA7WindowAtlasDE", smooth=False)
    # stone jambs
    fw = 0.16
    fd = 0.11
    emit_edge_quad(scene, fr, u0 - fw, u0, y0 - 0.1, y1, fd, frame_mat)
    emit_edge_quad(scene, fr, u1, u1 + fw, y0 - 0.1, y1, fd, frame_mat)
    # sill
    emit_edge_quad(scene, fr, u0 - fw - 0.10, u1 + fw + 0.10, y0 - 0.18, y0 - 0.02, 0.17, frame_mat)
    # two sloped arch trim strips following pointed arch
    for (a_u, a_y, b_u, b_y) in ((u0, y1, ua, ya), (u1, y1, ua, ya)):
        # inner & outer edge of stone rib
        dx, dy = b_u - a_u, b_y - a_y
        # perpendicular outward/up in facade plane
        nl = math.hypot(dx, dy) or 1.0
        px, py = -dy / nl, dx / nl
        # ensure px points outward away from glass center (for left rib negative? handle sign)
        sgn = 1.0 if abs(px) > 1e-5 else 1.0
        # choose direction upward (+y)
        if py < 0:
            px, py = -px, -py
        rib = fw
        pa_in = scene.to_local(*edge_pt(fr, a_u, a_y, 0.04))
        pb_in = scene.to_local(*edge_pt(fr, b_u, b_y, 0.04))
        pa_out = scene.to_local(*edge_pt(fr, a_u + px * rib, a_y + py * rib, 0.04))
        pb_out = scene.to_local(*edge_pt(fr, b_u + px * rib, b_y + py * rib, 0.04))
        e1 = (pb_in[0] - pa_in[0], pb_in[1] - pa_in[1], pb_in[2] - pa_in[2])
        e2 = (pa_out[0] - pa_in[0], pa_out[1] - pa_in[1], pa_out[2] - pa_in[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * onx + fny * ony >= 0.0:
            q = (pa_in, pb_in, pb_out, pa_out)
        else:
            q = (pa_in, pa_out, pb_out, pb_in)
        scene.mesh.add_face([scene.mesh.add_vert(*v) for v in q], frame_mat, smooth=False)


# ---------------------------------------------------------------------------
# Generic building (quad pitched roofs via mapkit BuildingHandle; irregular custom polys)
# ---------------------------------------------------------------------------

def pick_wall_roof(scene, bld, idx, is_quad, m_quad):
    nm = (bld.get("name") or "").strip()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    if nm == "Unitarier":
        return "BasaltAshlarDE", ("gable" if is_quad else "flat"), "roof_slate_de"
    if btype == "church":
        return "BasaltAshlarDE", ("gable" if is_quad else "flat"), "roof_slate_de"
    if h >= 18.0 or btype in ("office", "commercial", "retail", "supermarket", "parking", "school", "sports_hall", "garage", "garages"):
        wall = "plaster_grey_de" if h >= 18 else ("brick_sand_de" if btype == "school" else "ConcreteLightDE")
        if btype == "garages" or btype == "garage":
            wall = "concrete_conc"
        return wall, "flat", ("roof_slate_de" if h > 12 else "concrete_conc")

    if "brick" in mat or "red" in wall_col:
        wall = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "stone" in mat:
        wall = "stone_wall_de"
    else:
        wall = WALL_PALETTE[(idx * 7 + 3) % len(WALL_PALETTE)]

    if not is_quad:
        roof, roof_mat = "flat", ("roof_slate_de" if h >= 9.0 else "concrete_conc")
        return wall, roof, roof_mat

    if "flat" in rshp or btype in ("apartments", "residential", "detached"):
        if "flat" in rshp:
            return wall, "flat", "roof_slate_de"
    if "hip" in rshp or "hipped" in rshp or "pyramidal" in rshp:
        roof = "hip"
    elif idx % 5 == 3:
        roof = "hip"
    else:
        roof = "gable"
    if roof == "hip" and m_quad is not None and min(m_quad["length"], m_quad["width"]) < 9.0:
        roof = "gable"
    roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 4 == 0) else "roof_clay_de"
    # Keep pitched roofs on low-to-mid residential blocks: cap total height near LoD2 height
    return wall, roof, roof_mat


def choose_shop_color(idx, shop_name):
    nm = shop_name.upper()
    if "TEGUT" in nm or "BLUMEN" in nm or "TEE" in nm:
        return SIGN_COLORS[0]
    if "APOTHEKE" in nm or "BAECK" in nm or "KONDIT" in nm:
        return SIGN_COLORS[1]
    if "BANK" in nm or "SPARKASSE" in nm or "REISEB" in nm:
        return SIGN_COLORS[2]
    if "FRISEUR" in nm or "OPTIK" in nm or "FOTO" in nm:
        return SIGN_COLORS[3]
    if "MODE" in nm or "SCHUHE" in nm or "JUWEL" in nm:
        return SIGN_COLORS[4]
    if "SPORT" in nm or "GALERIE" in nm:
        return SIGN_COLORS[6]
    return SIGN_COLORS[idx % len(SIGN_COLORS)]


def awning_clear(scene, fr, u0, u1, depth):
    """Sample the whole awning footprint on the ground to ensure NO GM_ASPHALT below."""
    if depth < 0.35 or not fr:
        return False
    n = max(2, int(math.ceil((u1 - u0) / 0.55)))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        for d in (0.35, 0.65, depth + 0.12):
            wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * d
            wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * d
            if _covers_asphalt(scene, wx, wz, pad=0.12):
                return False
    return True


class BlockState:
    def __init__(self, scene, key, cfg):
        self.scene = scene
        self.key = key
        self.anchor = cfg["anchor"]
        self.domain = cfg["domain"]
        self.tag = cfg["tag"]
        self.win_budget = int(cfg["win_budget"])
        self.win_used = 0
        self.full_used = 0
        self.full_budget = 150
        self.shop_used = 0
        self.door_used = 0
        self.blinds_used = 0
        self.curtains_used = 0
        self.reveals_used = 0
        self.ribbon_bands = 0
        self.ribbon_mullions = 0
        self.lean_main = 0
        self.lean_other = 0
        self.fps = []
        self.bld_count = 0
        self.micro_count = 0
        self.rng = random.Random(2700 + ord(key[-1]) * 31 + len(key))


def _edge_street_score(fr, fps):
    """Heuristic street-facing score: longer edge + outward strip free of neighboring buildings."""
    L = fr["L"]
    score = L
    for t in (0.25, 0.5, 0.75):
        for d in (1.4, 3.5, 6.0):
            wx = fr["p0"][0] + fr["ux"] * L * t + fr["nx"] * d
            wz = fr["p0"][1] + fr["uz"] * L * t + fr["nz"] * d
            blocked = False
            for fp in fps:
                xs = [p[0] for p in fp]
                zs = [p[1] for p in fp]
                if wx < min(xs) or wx > max(xs) or wz < min(zs) or wz > max(zs):
                    continue
                if point_in_poly(wx, wz, fp):
                    blocked = True
                    break
            if blocked:
                score -= (6.0 - d) * 4.5
    return score


def build_micro_building(scene, bld, idx, st: BlockState, fp, h_total, wall_mat, roof_mat, plinth_mat="plinth_dark_de"):
    """Ultra-lean shed/garage/shaft shell (4 walls + buried skirt + roof deck + collision) ~40-90 verts."""
    fp = ensure_ccw_phys(clean_poly(fp, 0.2))
    n = len(fp)
    if n < 3:
        return False
    gmin = handle_gmin(scene, fp)
    y_base = gmin - 1.5
    eave_y = gmin + max(2.3, h_total)
    for i in range(n):
        fr = edge_frame(fp[i], fp[(i + 1) % n], gmin, eave_y)
        L = fr["L"]
        emit_edge_quad(scene, fr, -0.02, L + 0.02, y_base, gmin + 0.35, 0.03, plinth_mat)
        emit_edge_quad(scene, fr, 0.0, L, gmin + 0.35, eave_y, 0.0, wall_mat)
    tris = ear_clip_triangulate(fp)
    if tris:
        for a, b, c in tris:
            emit_up_tri(scene, (a[0], eave_y, a[1]), (b[0], eave_y, b[1]), (c[0], eave_y, c[1]), roof_mat, 0.5)
    else:
        cx, cz = poly_centroid(fp)
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            emit_up_tri(scene, (cx, eave_y, cz), (a[0], eave_y, a[1]), (b[0], eave_y, b[1]), roof_mat, 0.5)
    # optional simple steel garage door on longest wall when dry
    if h_total <= 5.2:
        fr = edge_frame(fp[0], fp[1], gmin + 0.35, eave_y)
        L = fr["L"]
        if L >= 2.2:
            uc = L * 0.5
            wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.6
            wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.6
            if not _covers_asphalt(scene, wx, wz, pad=0.20):
                emit_edge_quad(scene, fr, max(0.25, uc - min(1.15, L * 0.32)), min(L - 0.25, uc + min(1.15, L * 0.32)),
                               gmin + 0.42, min(eave_y - 0.25, gmin + 2.45), 0.055, "GarageDoorSteelDE")
    try:
        corners, m = kbk.oriented_rect_from_poly(fp)
        scene.register_collision_box(
            box_id=f"{st.key}_m{idx:03d}", kind="building", cx=m["cx"], cz=m["cz"],
            length=max(1.0, m["length"]), width=max(1.0, m["width"]), yaw_deg=math.degrees(m["yaw_rad"]),
            base_y=gmin, height=(eave_y - gmin),
            footprint_xz=[[round(p[0], 2), round(p[1], 2)] for p in fp],
        )
    except Exception:
        pass
    st.fps.append([[float(p[0]), float(p[1])] for p in fp])
    st.bld_count += 1
    st.micro_count += 1
    return True


def build_rect_cluster(scene, bld, cfg, st: BlockState):
    """Model a sprawling/multi-wing low building as welded dry rectangular wings (flat roof + lean ribbon bands)."""
    rects = cfg.get("rects") or []
    if not rects:
        return 0
    wall_mat = cfg.get("wall", "plaster_grey_de")
    roof_mat = cfg.get("roof", "concrete_conc")
    plinth_mat = cfg.get("plinth", "plinth_dark_de")
    h_total = float(cfg.get("height", 8.0))
    n_ok = 0
    for ri, r in enumerate(rects):
        # inset 0.12 m so shell parapet (+0.10) / plinth reveal (+0.035) stay strictly off live asphalt
        if (r[1] - r[0]) > 1.2 and (r[3] - r[2]) > 1.2:
            r = [r[0] + 0.12, r[1] - 0.12, r[2] + 0.12, r[3] - 0.12]
        fp = ensure_ccw_phys([[r[0], r[2]], [r[1], r[2]], [r[1], r[3]], [r[0], r[3]]])
        if poly_area(fp) < 1.0:
            continue
        gmin = handle_gmin(scene, fp)
        eave_y = gmin + max(2.5, h_total)
        sh = build_custom_poly_shell(
            scene, fp, eave_y=eave_y, wall_mat=wall_mat, roof_mat=roof_mat,
            plinth_h=0.55, plinth_mat=plinth_mat, parapet_h=0.45, cornice_mat=None,
            name=f"{st.key}_cl{ri:02d}",
        )
        frames = sh["frames"]
        g_top = sh["plinth_top"]
        # ribbon windows on long edges only when wing is tall enough
        if h_total >= 6.5:
            for fr in frames:
                L = fr["L"]
                if L < 5.0:
                    continue
                u0, u1 = 0.55, L - 0.55
                wy = g_top + 1.15
                if wy + 1.15 < eave_y - 0.5:
                    emit_ribbon_band(scene, fr, u0, u1, wy, 1.15, frame_mat="DarkMetalFrameDE", bay_m=3.2, sill=True)
                if h_total >= 8.0 and wy + 3.4 + 1.1 < eave_y - 0.45:
                    emit_ribbon_band(scene, fr, u0, u1, wy + 3.05, 1.05, frame_mat="DarkMetalFrameDE", bay_m=3.4, sill=False)
        st.fps.append([[float(p[0]), float(p[1])] for p in fp])
        n_ok += 1
    st.bld_count += 1
    return n_ok


def build_standard_building(scene, bld, idx, st: BlockState):
    raw_poly_in = bld.get("polygon_world") or []
    if len(raw_poly_in) < 3:
        return None
    bid = str(bld.get("id") or "")
    if bid in C3_CLUSTERS:
        build_rect_cluster(scene, bld, C3_CLUSTERS[bid], st)
        return None
    raw_poly = C3_RECOVERED.get(bid, raw_poly_in)
    raw_area = poly_area(raw_poly)
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    nm = (bld.get("name") or "").strip()
    btype = (bld.get("building_type") or "").lower()

    # Tiny shed / garage / shaft footprints (area < 14 m2): lean micro shell, no windows.
    if raw_area < 14.0:
        wall_mat, roof, roof_mat = pick_wall_roof(scene, bld, idx, False, None)
        plinth_mat = "SandstoneTrimDE" if wall_mat == "stone_wall_de" else "plinth_dark_de"
        fp = None
        cx0, cz0 = poly_centroid(raw_poly)
        for fac in (1.0, 0.95, 0.90, 0.85, 0.80, 0.72, 0.62, 0.52, 0.42):
            cand = ensure_ccw_phys(clean_poly([(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in raw_poly], 0.15))
            if len(cand) < 3:
                cand = ensure_ccw_phys([(cx0 - 0.45, cz0 - 0.45), (cx0 + 0.45, cz0 - 0.45),
                                        (cx0 + 0.45, cz0 + 0.45), (cx0 - 0.45, cz0 + 0.45)])
            if poly_area(cand) < 0.22:
                continue
            if poly_clear_of_asphalt(scene, cand, pad=0.06):
                fp = cand
                break
        if fp is not None:
            if len(fp) > 10:
                step = len(fp) / 10.0
                fp = ensure_ccw_phys(clean_poly([fp[int(i * step)] for i in range(10)], 0.15))
            if len(fp) >= 3:
                ok = build_micro_building(scene, bld, idx, st, fp, min(h_total, 12.0),
                                          wall_mat if wall_mat != "concrete_conc" else "ConcreteLightDE",
                                          roof_mat, plinth_mat=plinth_mat)
                if ok:
                    return None

    pad_try = (0.50, 0.34, 0.20, 0.10)
    quad_res = None
    for pad in pad_try:
        quad_res = safe_quad_footprint(scene, raw_poly, raw_area, pad=pad)
        if quad_res is not None:
            break
    fp = None
    is_quad = False
    m_quad = None
    if quad_res is not None:
        fp, _fit = quad_res
        try:
            _, m_quad = kbk.oriented_rect_from_poly(fp)
        except Exception:
            m_quad = None
        is_quad = True
        raw_area = poly_area(fp)
    else:
        min_a = min(15.0, max(1.8, raw_area * 0.55))
        for pad in pad_try:
            fp = safe_polygon_footprint(scene, raw_poly, min_area=min_a, max_pts=12, pad=pad)
            if fp is not None:
                break
        if fp is None:
            return None
        raw_area = poly_area(fp)

    wall_mat, roof, roof_mat = pick_wall_roof(scene, bld, idx, is_quad, m_quad)
    plinth_h = 0.55 if wall_mat.startswith("plaster") or wall_mat.startswith("Plaster") else 0.65
    gmin = handle_gmin(scene, fp)

    if is_quad:
        # Mapkit BuildingHandle for real gable/hip/flat shell
        if roof == "flat":
            par_h = 0.55
            floors = max(1, min(12, int(round(max(1.0, (h_total - plinth_h - par_h) / 3.2)))))
            floor_h = max(2.6, (max(2.8, h_total - plinth_h - par_h)) / floors)
            if floors == 1 and h_total < 4.5:
                floor_h = max(2.2, h_total - plinth_h - 0.3)
        else:
            L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(L0, L1)
            roof_h = min(3.6, max(1.6, short_span * (0.30 if roof == "gable" else 0.28)))
            if roof_h > max(1.2, h_total - plinth_h - 2.5):
                roof_h = max(1.2, h_total - plinth_h - 2.5)
            rem = max(2.2, h_total - plinth_h - roof_h)
            floors = max(1, min(8, int(round(rem / 3.05))))
            floor_h = max(2.55, rem / floors)
        try:
            bh = scene.add_building(
                footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
                roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h, mask=False,
                collider=True, name=f"{st.key}_b{idx:03d}",
            )
            bh.flush_faces()
        except Exception:
            return None
        frames = [bh.faces[str(i)] for i in range(4)]
        gmin_b = bh.ground_y_min
        plinth_top = bh.plinth_top_y
        eave_y = bh.eave_y
        top_y = eave_y + (0.55 if roof == "flat" else bh.roof_h)
    else:
        par_h = 0.50
        floors = max(1, min(10, int(round(max(1.0, (h_total - plinth_h - par_h) / 3.1)))))
        floor_h = max(2.6, (max(2.8, h_total - plinth_h - par_h)) / floors)
        eave_y = gmin + plinth_h + floors * floor_h
        sh = build_custom_poly_shell(
            scene, fp, eave_y=eave_y, wall_mat=wall_mat, roof_mat=roof_mat,
            plinth_h=plinth_h, plinth_mat="SandstoneTrimDE" if wall_mat == "stone_wall_de" else "plinth_dark_de",
            parapet_h=par_h, cornice_mat="SandstoneTrimDE" if wall_mat == "stone_wall_de" else None,
            name=f"{st.key}_b{idx:03d}", lean_parapet=(h_total < 18.0 and wall_mat != "stone_wall_de"),
        )
        frames = sh["frames"]
        gmin_b = sh["gmin"]
        plinth_top = sh["plinth_top"]
        top_y = sh["top_y"]

    st.fps.append([[float(p[0]), float(p[1])] for p in fp])
    st.bld_count += 1

    # ---------------- Architectural articulation ----------------
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    n_edges = len(frames)
    # Rank edges by street-facing openness (longest edges facing real street space first)
    edge_scored = sorted(
        [(i, fr["L"], _edge_street_score(fr, st.fps)) for i, fr in enumerate(frames)],
        key=lambda t: -t[2],
    )
    edge_lens = [(i, L) for i, L, _sc in edge_scored]
    main_e = edge_lens[0][0]
    is_office = (h_total >= 18.0) or btype in ("office", "commercial", "retail", "supermarket", "school", "parking", "sports_hall")

    # 1) Shopfront on the most street-facing edge (limited per block to budget vertices/textures)
    shop_name = ascii_german(bld.get("shop_name") or "", 20)
    has_shop = False
    if (st.shop_used < 4 and floors >= 2 and edge_lens[0][1] >= 9.0 and 7.5 <= h_total <= 22.0
            and btype not in ("church", "garage", "garages", "parking", "school")):
        if not shop_name:
            if quad_res is not None and (idx % 3 == 0 or bld.get("shop_name")):
                shop_name = SHOP_NAMES[(idx * 5 + st.shop_used * 3 + len(st.key)) % len(SHOP_NAMES)]
        if shop_name or (idx % 5 == 1):
            if not shop_name:
                shop_name = SHOP_NAMES[(idx * 3 + st.shop_used) % len(SHOP_NAMES)]
            fr_m = frames[main_e]
            Lm = fr_m["L"]
            u0 = max(0.35, Lm * 0.08)
            u1 = min(Lm - 0.35, Lm * 0.92)
            gh = min(3.35, floor_h * 1.02)
            bg, fg = choose_shop_color(idx, shop_name)
            skey = scene.mat_bank.make_shop_sign_tex(shop_name, bg_rgb=bg, fg_rgb=fg)
            emit_shopfront(scene, fr_m, u0, u1, plinth_top, gh, skey,
                           frame_mat="DarkMetalFrameDE", awning_mat=None, awning_depth=0.0)
            # Try asphalt-safe fabric awning
            aw_depth = 0.92
            if idx % 3 == 0:
                aw_depth = 0.72
            if awning_clear(scene, fr_m, u0 + 0.15, u1 - 0.15, aw_depth):
                az0 = u0 + 0.15
                az1 = u1 - 0.15
                y_att = plinth_top + gh - 0.50
                y_out = y_att - 0.26
                d_in = 0.10
                d_out = d_in + aw_depth
                p0 = scene.to_local(*edge_pt(fr_m, az0, y_att, d_in))
                p1 = scene.to_local(*edge_pt(fr_m, az1, y_att, d_in))
                p2 = scene.to_local(*edge_pt(fr_m, az1, y_out, d_out))
                p3 = scene.to_local(*edge_pt(fr_m, az0, y_out, d_out))
                amat = AWNING_KEYS[(idx + st.shop_used) % len(AWNING_KEYS)]
                e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
                e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
                nz = e1[0] * e2[1] - e1[1] * e2[0]
                quads = [(p0, p1, p2, p3), (p3, p2, p1, p0)] if nz >= 0 else [(p0, p3, p2, p1), (p1, p2, p3, p0)]
                for q in quads:
                    scene.mesh.add_face([scene.mesh.add_vert(*v) for v in q], amat,
                                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                v_bot = y_out - 0.14
                v0 = scene.to_local(*edge_pt(fr_m, az0, v_bot, d_out))
                v1 = scene.to_local(*edge_pt(fr_m, az1, v_bot, d_out))
                v2 = scene.to_local(*edge_pt(fr_m, az1, y_out, d_out))
                v3 = scene.to_local(*edge_pt(fr_m, az0, y_out, d_out))
                for q in ((v0, v1, v2, v3), (v3, v2, v1, v0)):
                    scene.mesh.add_face([scene.mesh.add_vert(*v) for v in q], amat,
                                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            has_shop = True
            st.shop_used += 1

    # 2) Windows on all faces: detailed casement/shutter windows on street-level lower floors,
    #    ultra-lean 2-quad windows on upper/rear faces so ALL buildings fit within 2.15 MiB!
    face_list = edge_lens
    shop_face = main_e if has_shop else -1
    for fi, (ei, Lf) in enumerate(face_list):
        if Lf < 3.2:
            continue
        fr = frames[ei]
        is_main = (ei == main_e)
        gs = []
        for t in (0.15, 0.5, 0.85):
            wx = fr["p0"][0] + fr["ux"] * Lf * t + fr["nx"] * 0.2
            wz = fr["p0"][1] + fr["uz"] * Lf * t + fr["nz"] * 0.2
            gs.append(float(sample_ground_y(scene.fsb, wx, wz)))
        g_edge = max(gs)
        u_off = min(1.1, Lf * 0.11)
        usable = max(0.9, Lf - 2.0 * u_off)
        if is_office and h_total >= 15.0:
            # office/commercial ribbon bands: one wide band per face on smaller faces, two on wide faces;
            # reduces mullion/rail vertex clutter in the dense NE block (N4) while keeping full glazing.
            nb = 1
            bw = usable / nb
            start_y = max(plinth_top + 0.9, g_edge + 1.35)
            if has_shop and ei == shop_face:
                start_y = max(start_y, plinth_top + min(3.35, floor_h * 1.02) + 0.55)
            nfl = max(0, int((eave_y - 0.55 - start_y) / floor_h) + 1)
            for fl in range(nfl):
                wy = start_y + fl * floor_h
                bh_r = min(1.42, floor_h * 0.42)
                if wy + bh_r > eave_y - 0.40:
                    continue
                if wy - g_edge < 4.8:
                    uc0 = u_off + bw * 0.5
                    wx = fr["p0"][0] + fr["ux"] * uc0 + fr["nx"] * 0.45
                    wz = fr["p0"][1] + fr["uz"] * uc0 + fr["nz"] * 0.45
                    if _covers_asphalt(scene, wx, wz, pad=0.15):
                        continue
                for b in range(nb):
                    uc0 = u_off + (b + 0.5) * bw
                    ua = max(u_off, uc0 - bw * 0.44)
                    ub = min(Lf - u_off, uc0 + bw * 0.44)
                    # standard commercial ribbon bands: wider mullion pitch (5.8 m) with butt-joint ends
                    # to keep the dense NE block (N4) within the 2.15 MiB budget at crisp 384px+ textures.
                    guv_r = int(_win_hash(idx, fl, b, ei, 83) * 100.0) % 4
                    uv_rib = ((0.03, 0.03, 0.47, 0.97), (0.53, 0.03, 0.97, 0.97),
                              (0.03, 0.53, 0.47, 0.97), (0.53, 0.53, 0.97, 0.97))[guv_r]
                    bay_pitch = 9.2 if st.key == "ks027_n4_staende" else 5.6
                    nm_used = emit_ribbon_band(scene, fr, ua, ub, wy, bh_r, frame_mat="DarkMetalFrameDE",
                                               bay_m=bay_pitch, sill=(is_main and fl == 0),
                                               skip_end_mullions=True, uv_rect=uv_rib,
                                               mullions=(fl == 0 or st.key not in ("ks027_n4_staende", "ks027_s2_familia")))
                    st.ribbon_bands += 1
                    st.ribbon_mullions += int(nm_used or 0)
                    st.win_used += 1
        else:
            bay_w = 6.0 if is_main else 6.9
            if len(frames) > 4:
                bay_w = 6.5
            nb = max(1, min(4 if is_main else 3, int(round(usable / bay_w))))
            bw = usable / nb
            ww = min(1.52 if is_main else 1.38, bw * 0.52)
            wh = min(1.74, floor_h - 1.15)
            if wh < 0.75:
                continue
            start_y = max(plinth_top + 0.95, g_edge + 1.15)
            if has_shop and ei == shop_face:
                start_y = max(start_y, plinth_top + min(3.35, floor_h * 1.02) + 0.55)
            nfl = max(0, int((eave_y - 0.45 - wh - start_y) / floor_h) + 1)
            for fl in range(nfl):
                wy = start_y + fl * floor_h
                if wy + wh > eave_y - 0.35:
                    continue
                for b in range(nb):
                    uc0 = u_off + (b + 0.5) * bw
                    if wy - g_edge < 4.8:
                        wx = fr["p0"][0] + fr["ux"] * uc0 + fr["nx"] * 0.45
                        wz = fr["p0"][1] + fr["uz"] * uc0 + fr["nz"] * 0.45
                        if _covers_asphalt(scene, wx, wz, pad=0.15):
                            continue
                    # Full 3D casement/shutter on main street face: lower 2 floors sector-wide plus
                    # 3rd upper floor on generously budgeted street blocks (upper-floor polish, Cycle 9)
                    full_fl_max = 2 if st.key in ("ks027_n1_paulus", "ks027_n2_karth_ebert",
                                                  "ks027_s1_schiller_west", "ks027_n4_staende",
                                                  "ks027_s2_familia") else 1
                    want_full = (is_main and fl <= full_fl_max and ww >= 0.72 and st.full_used < st.full_budget)
                    if want_full:
                        wstyle = "shutter" if (idx % 5 == 2 or idx % 7 == 3) else "casement"
                        st.full_used += 1
                    else:
                        wstyle = "lean"
                    blind_mat = None
                    blind_frac = 0.0
                    blind_side = None
                    add_sill = False
                    add_lintel = False
                    hb = _win_hash(idx, fl, b, ei, 11)
                    hs = _win_hash(idx, fl, b, ei, 29)
                    hl = _win_hash(idx, fl, b, ei, 47)
                    hg = _win_hash(idx, fl, b, ei, 71)
                    guv = int(hg * 100.0) % 4
                    if is_main and fl >= 1:
                        # brighter varied roller-blind / curtain cards + reveal sills/lintels on upper street floors
                        if hb < 0.62:
                            palette = ("BlindCreamDE", "BlindIvoryDE", "BlindLinenDE",
                                       "BlindPaleGreyDE", "BlindSilverDE", "BlindSkyDE",
                                       "CurtainRoseDE", "BlindWarmDE")
                            blind_mat = palette[int(hb * 100.0) % len(palette)]
                            blind_frac = 0.28 + 0.46 * _win_hash(idx, fl, b, ei, 53)
                            st.blinds_used += 1
                        if hs < 0.22:
                            smat = "CurtainRoseDE" if hs < 0.09 else (
                                "BlindCreamDE" if hs < 0.16 else "BlindIvoryDE")
                            side_lr = "L" if _win_hash(idx, fl, b, ei, 61) < 0.5 else "R"
                            blind_side = (side_lr, 0.17 + 0.13 * _win_hash(idx, fl, b, ei, 67), smat)
                            st.curtains_used += 1
                        if wstyle == "lean":
                            if hl < 0.58:
                                add_sill = True
                                st.reveals_used += 1
                            elif hl < 0.84:
                                add_lintel = True
                                st.reveals_used += 1
                    elif fl >= 1 and hb < 0.50:
                        # Cycle 11: brighter varied blind accents on courtyard/secondary upper windows (50%)
                        palette = ("BlindCreamDE", "BlindIvoryDE", "BlindLinenDE",
                                   "BlindPaleGreyDE", "BlindSilverDE", "BlindSkyDE",
                                   "BlindWarmDE")
                        blind_mat = palette[int(hb * 100.0) % len(palette)]
                        blind_frac = 0.24 + 0.36 * _win_hash(idx, fl, b, ei, 53)
                        st.blinds_used += 1
                    # Cycle 11: occasional side curtains on courtyard upper lean windows
                    if (not is_main) and fl >= 1 and wstyle == "lean" and blind_side is None and hs < 0.13:
                        smat = "CurtainRoseDE" if hs < 0.05 else ("BlindCreamDE" if hs < 0.09 else "BlindIvoryDE")
                        side_lr = "L" if _win_hash(idx, fl, b, ei, 61) < 0.5 else "R"
                        blind_side = (side_lr, 0.15 + 0.11 * _win_hash(idx, fl, b, ei, 67), smat)
                        st.curtains_used += 1
                    # Cycle 10: restore lean reveal sills/lintels on courtyard/secondary upper floors
                    if (not is_main) and fl >= 1 and wstyle == "lean" and not add_sill and not add_lintel:
                        if hl < 0.40:
                            add_sill = True
                            st.reveals_used += 1
                        elif hl < 0.62:
                            add_lintel = True
                            st.reveals_used += 1
                    elif fl == 0 and (not is_main) and hb < 0.08:
                        blind_mat = "BlindCreamDE" if hs < 0.5 else "BlindPaleGreyDE"
                        blind_frac = 0.24 + 0.30 * _win_hash(idx, fl, b, ei, 53)
                        st.blinds_used += 1
                    emit_window(scene, fr, uc0, wy, ww, wh, frame_mat=frame_mat, style=wstyle,
                                blind_mat=blind_mat, blind_frac=blind_frac, blind_side=blind_side,
                                add_sill=add_sill, add_lintel=add_lintel, glass_uv=guv)
                    st.win_used += 1

    # 3) Entry door portal on a secondary street edge (when no shopfront)
    if (not has_shop) and st.door_used < 3 and floors >= 2 and btype not in ("church", "garage", "garages", "parking"):
        for ei, Lf in edge_lens[1:4]:
            if Lf < 6.5:
                continue
            fr = frames[ei]
            uc = Lf * 0.5
            wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.55
            wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.55
            if _covers_asphalt(scene, wx, wz, pad=0.35):
                continue
            gy = float(sample_ground_y(scene.fsb, wx, wz))
            if gy > eave_y - 2.6:
                continue
            emit_entry_portal(scene, fr, uc, gy + 0.05, frame_mat="DarkMetalFrameDE",
                              door_mat="plinth_dark_de",
                              trim_mat="SandstoneTrimDE" if wall_mat == "stone_wall_de" else "granite_de",
                              with_canopy=True)
            st.door_used += 1
            break

    # 4) Sparse balconies on select residential blocks (asphalt-safe)
    if (is_quad and floors >= 3 and floors <= 6 and raw_area >= 160 and idx % 7 == 1
            and not has_shop and btype not in ("church", "school", "office")):
        fr_m = frames[main_e]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for uc in (L_m * 0.34, L_m * 0.66):
            wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.55
            wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.55
            if _covers_asphalt(scene, wx_b, wz_b, pad=0.9):
                continue
            wy_b = plinth_top + floor_h * 1.0
            add_oriented_bar(scene, wx_b, wy_b - 0.05, wz_b, yaw_f, 2.0, 0.95, 0.12, "concrete_conc")
            wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.96
            wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.96
            add_oriented_bar(scene, wx_r, wy_b + 0.82, wz_r, yaw_f, 2.0, 0.06, 0.84, "GalvSteelDE")

    # 5) Rooftop clutter: chimneys on pitched roofs, HVAC boxes on flat roofs
    if raw_area >= 120 and btype not in ("church", "garage", "garages"):
        cx, cz = poly_centroid(fp)
        if roof == "flat":
            w = 2.6 + (idx % 3) * 0.5
            hh = 1.1 + (idx % 2) * 0.4
            add_world_box(scene, cx - w * 0.5, top_y - 0.25, cz - w * 0.42,
                          cx + w * 0.5, top_y + hh, cz + w * 0.42, "concrete_conc")
            if idx % 2 == 0:
                add_world_box(scene, cx + w * 0.6, top_y - 0.20, cz - 0.8,
                              cx + w * 0.6 + 1.4, top_y + 0.85, cz + 0.8, "GalvSteelDE")
        else:
            nch = 1 if raw_area < 380 else 2
            for k in range(nch):
                ox = (-3.2 if k == 0 else 3.0) if nch == 2 else 0.0
                add_world_box(scene, cx + ox - 0.42, eave_y + 0.55, cz - 0.42,
                              cx + ox + 0.42, top_y + 0.75, cz + 0.42, "brick_red_de")

    # 6) Eave cornice on larger residential / heritage blocks (extra facade depth)
    if (not is_office) and h_total >= 11.0 and len(frames) <= 4 and raw_area >= 260 and idx % 2 == 0:
        cin_mat = "SandstoneTrimDE" if wall_mat in ("stone_wall_de", "SandstoneBuffDE") else "ConcreteLightDE"
        for fr in frames:
            Lf = fr["L"]
            if Lf >= 4.0:
                emit_edge_box_strip(scene, fr, -0.04, Lf + 0.04, eave_y - 0.22, eave_y - 0.02, 0.0, 0.14, cin_mat)

    return bh if is_quad else None


# ---------------------------------------------------------------------------
# Bespoke Hero Landmarks
# ---------------------------------------------------------------------------

def find_interior_point(fp, pref_x, pref_z, min_margin=2.5):
    """Find nearest point inside polygon with distance >= min_margin to boundary."""
    best = None
    for r in range(0, 40):
        for deg in range(0, 360, 15):
            ang = math.radians(deg)
            x = pref_x + r * 0.5 * math.cos(ang)
            z = pref_z + r * 0.5 * math.sin(ang)
            if not point_in_poly(x, z, fp):
                continue
            dmin = 99.0
            n = len(fp)
            for i in range(n):
                a = fp[i]
                b = fp[(i + 1) % n]
                d = seg_point_dist(x, z, a[0], a[1], b[0], b[1])
                if d < dmin:
                    dmin = d
            if dmin >= min_margin:
                best = (x, z)
                return best
    return best or (pref_x, pref_z)


def build_alte_hauptpost(scene, st: BlockState):
    """ONE unified monumental concave sandstone building (39-vertex true footprint)."""
    fp = ensure_ccw_phys(clean_poly(ALTE_HAUPT_POST_POLY, 0.2))
    gmin = handle_gmin(scene, fp)
    plinth_h = 0.75
    plinth_top = gmin + plinth_h
    target_eave_abs = gmin + 25.0  # -> parapet top ~ 25.55 m above lowest terrain (LoD2 roof_z 210.36)
    eave_y = target_eave_abs
    floors = 7
    floor_h = (eave_y - plinth_top) / floors
    sh = build_custom_poly_shell(
        scene, fp, eave_y=eave_y, wall_mat="stone_wall_de", roof_mat="roof_slate_de",
        plinth_h=plinth_h, plinth_mat="SandstoneTrimDE", parapet_h=0.55,
        cornice_mat=None, name="alte_hauptpost",
    )
    frames = sh["frames"]
    n = len(frames)
    trim_mat = "SandstoneTrimDE"
    # 1) Strong projecting cornice under parapet + mid stringcourses following all long edges
    for i, fr in enumerate(frames):
        L = fr["L"]
        if L < 1.8:
            continue
        emit_edge_box_strip(scene, fr, -0.06, L + 0.06, eave_y - 0.52, eave_y + 0.02, 0.0, 0.30, trim_mat)
        # plinth belt
        emit_edge_box_strip(scene, fr, -0.04, L + 0.04, plinth_top - 0.10, plinth_top + 0.22, 0.0, 0.22, trim_mat)
        # mid stringcourse between floor 2/3
        ym = plinth_top + 2.5 * floor_h
        emit_edge_box_strip(scene, fr, -0.03, L + 0.03, ym - 0.16, ym + 0.16, 0.0, 0.17, trim_mat)

    # 2) Sort edges by length; pick main street edges
    edge_lens = sorted([(i, fr["L"]) for i, fr in enumerate(frames)], key=lambda t: -t[1])
    long_edges = [i for i, L in edge_lens if L >= 7.0]
    main_e = edge_lens[0][0]

    # 3) Vertical sandstone pilasters + ribbon window bands between piers
    sign_key = scene.mat_bank.make_shop_sign_tex(
        "ALTE HAUPTPOST", bg_rgb=(34, 42, 52), fg_rgb=(242, 232, 204))
    for rank, (ei, L) in enumerate(edge_lens):
        if L < 4.2:
            continue
        fr = frames[ei]
        is_main = ei in long_edges[:6]
        nb = max(1, min(6, int(round(L / 6.6))))
        if L < 8.5:
            nb = 1
        bay_w = L / nb
        # local terrain height under this edge
        gs = []
        for t in (0.15, 0.5, 0.85):
            wx = fr["p0"][0] + fr["ux"] * L * t + fr["nx"] * 0.25
            wz = fr["p0"][1] + fr["uz"] * L * t + fr["nz"] * 0.25
            gs.append(float(sample_ground_y(scene.fsb, wx, wz)))
        g_edge = max(gs)
        # vertical pilasters at bay boundaries (only on long edges)
        if L >= 9.5:
            yaw = math.atan2(fr["uz"], fr["ux"])
            for b in range(nb + 1):
                ub = max(0.35, min(L - 0.35, bay_w * b))
                wx = fr["p0"][0] + fr["ux"] * ub + fr["nx"] * 0.08
                wz = fr["p0"][1] + fr["uz"] * ub + fr["nz"] * 0.08
                y_bot_p = max(plinth_top, g_edge + 0.6)
                y_top_p = eave_y - 0.45
                if y_top_p - y_bot_p < 2.0:
                    continue
                add_oriented_bar(scene, wx, (y_bot_p + y_top_p) * 0.5, wz, yaw,
                                 0.66, 0.22, y_top_p - y_bot_p, trim_mat)
        # ribbon window bands between piers for each upper floor
        for fl in range(floors):
            y_fl = plinth_top + fl * floor_h
            win_h = min(2.05, floor_h - 1.18)
            wy = y_fl + (floor_h - win_h) * 0.48
            if wy + win_h > eave_y - 0.68:
                continue
            if wy + win_h * 0.5 < g_edge + 1.1:
                continue
            # ground floor: larger glazed portals / storefront band on a couple of main street edges
            if fl == 0 and ei in long_edges[:3] and g_edge + 0.4 <= y_fl + 1.1:
                # verify outward strip is asphalt-clear
                u0_s = max(0.7, bay_w * 0.14)
                u1_s = min(L - 0.7, L - bay_w * 0.14)
                emit_shopfront(scene, fr, u0_s, u1_s, max(plinth_top - 0.1, g_edge + 0.35), 3.25,
                               sign_key, frame_mat="DarkMetalFrameDE", awning_mat=None, awning_depth=0.0)
                continue
            for b in range(nb):
                ua = b * bay_w + 0.55
                ub = (b + 1) * bay_w - 0.55
                if ub - ua < 1.1:
                    continue
                emit_ribbon_band(scene, fr, ua, ub, wy, win_h, frame_mat="DarkMetalFrameDE",
                                 bay_m=2.7, sill=True)

    # 4) Entry portals on street-facing edges (clear of asphalt)
    for rank, (ei, L) in enumerate(edge_lens):
        if rank >= 6 or L < 6.5:
            continue
        fr = frames[ei]
        uc = L * 0.5
        wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.75
        wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.75
        if _covers_asphalt(scene, wx, wz, pad=0.30):
            continue
        gy = float(sample_ground_y(scene.fsb, wx, wz))
        if gy > eave_y - 3.0:
            continue
        emit_entry_portal(scene, fr, uc, gy + 0.05, frame_mat="DarkMetalFrameDE",
                          door_mat="plinth_dark_de", trim_mat="SandstoneTrimDE", with_canopy=True)

    # 5) Rooftop mechanical penthouses, flagpoles, roof stair bulkhead
    top_y = eave_y + 0.55
    p1 = find_interior_point(fp, 5847.0, -7002.0, 3.0)
    p2 = find_interior_point(fp, 5920.0, -7021.0, 2.6)
    for (px, pz, sx, sy, hh) in ((p1[0], p1[1], 11.0, 8.0, 2.4), (p2[0], p2[1], 7.5, 5.5, 1.9)):
        add_world_box(scene, px - sx * 0.5, eave_y + 0.16, pz - sy * 0.5,
                      px + sx * 0.5, eave_y + 0.16 + hh, pz + sy * 0.5, "concrete_conc")
        add_world_box(scene, px - sx * 0.35, eave_y + 0.16 + hh * 0.45, pz - sy * 0.35,
                      px + sx * 0.35, eave_y + 0.16 + hh * 0.80, pz + sy * 0.35, "GalvSteelDE")
    # 3 tall rooftop flagpoles with red-white-flag quads
    fpoints = []
    for k, pref in enumerate(((5856.0, -6974.0), (5864.0, -6979.0), (5872.0, -6985.0))):
        fx, fz = find_interior_point(fp, pref[0], pref[1], 1.8)
        fpoints.append((fx, fz))
        add_world_cyl(scene, fx, fz, eave_y + 0.16, eave_y + 8.6, 0.075, "GalvSteelDE", segs=6, cap_top=True)
        # flag
        add_world_box(scene, fx, eave_y + 7.4, fz, fx + 1.5, eave_y + 8.3, fz + 0.05, AWNING_KEYS[0])
    return sh


def emit_clock_face(scene, fr, uc, yc, radius=0.78):
    """Simple projecting clock dial: dark bezel, cream face, hour & minute hands on a church tower."""
    # cream circular-ish 8-gon face slightly proud of dark bezel plate (double-sided so visible on all views)
    emit_edge_quad(scene, fr, uc - radius, uc + radius, yc - radius, yc + radius, 0.14, "DarkMetalFrameDE")
    emit_edge_quad(scene, fr, uc - radius + 0.11, uc + radius - 0.11, yc - radius + 0.11, yc + radius - 0.11, 0.17, "ClockFaceDE")
    # vertical minute hand & horizontal hour hand (thin dark bars slightly proud)
    emit_edge_quad(scene, fr, uc - 0.045, uc + 0.045, yc, yc + radius * 0.78, 0.20, "DarkMetalFrameDE")
    emit_edge_quad(scene, fr, uc, uc + radius * 0.58, yc - 0.045, yc + 0.045, 0.20, "DarkMetalFrameDE")
    # reverse-facing backing plates (so dial never vanishes if viewed through glass/backside)
    emit_edge_quad(scene, fr, uc - radius, uc + radius, yc - radius, yc + radius, 0.12, "SignBackDE")


def emit_rose_window(scene, fr, uc, yc, radius=0.95):
    """Simple gable rose window: sandstone surround + dark glazed centre + 4 mullion bars."""
    import math as _m
    n = 8
    pts_o = []
    pts_i = []
    for k in range(n):
        ang = 2.0 * _m.pi * k / n
        pts_o.append(edge_pt(fr, uc + _m.cos(ang) * (radius + 0.20), yc + _m.sin(ang) * (radius + 0.20), 0.05))
        pts_i.append(edge_pt(fr, uc + _m.cos(ang) * radius, yc + _m.sin(ang) * radius, 0.08))
    # dark glass disc
    onx, ony = fr["nx"], -fr["nz"]
    lpts = [scene.to_local(*p) for p in pts_i]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * onx + fny * ony < 0.0:
        pts_i = list(reversed(pts_i))
    scene.mesh.add_face([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_i], "THA7WindowAtlasDE", smooth=False)
    # 4 spokes / mullions
    emit_edge_quad(scene, fr, uc - 0.05, uc + 0.05, yc - radius, yc + radius, 0.11, "SandstoneTrimDE")
    emit_edge_quad(scene, fr, uc - radius, uc + radius, yc - 0.05, yc + 0.05, 0.11, "SandstoneTrimDE")
    # surround ring segments
    for k in range(n):
        a, b = pts_o[k], pts_o[(k + 1) % n]
        c, d = pts_i[(k + 1) % n], pts_i[k]
        q = [scene.to_local(*p) for p in (a, b, c, d)]
        scene.mesh.add_face([scene.mesh.add_vert(*v) for v in q], "SandstoneTrimDE", smooth=False)


def emit_gable_cross(scene, fr, uc, y_top, h=1.15):
    scene_w = 0.11
    emit_edge_quad(scene, fr, uc - scene_w * 0.5, uc + scene_w * 0.5, y_top, y_top + h, 0.08, "GoldCrossDE")
    emit_edge_quad(scene, fr, uc - h * 0.34, uc + h * 0.34, y_top + h * 0.62, y_top + h * 0.62 + scene_w, 0.08, "GoldCrossDE")


def build_sparkassen(scene, st: BlockState):
    """Bespoke stepped 1970s concrete/glass office complex (20-vertex concave footprint)."""
    fp = ensure_ccw_phys(clean_poly(SPARKASSEN_POLY, 0.2))
    gmin = handle_gmin(scene, fp)
    plinth_h = 0.80
    plinth_top = gmin + plinth_h
    eave_y = gmin + 25.25
    floors = 7
    floor_h = (eave_y - plinth_top) / floors
    sh = build_custom_poly_shell(
        scene, fp, eave_y=eave_y, wall_mat="plaster_grey_de", roof_mat="roof_metal_de",
        plinth_h=plinth_h, plinth_mat="plinth_dark_de", parapet_h=0.55,
        cornice_mat=None, name="sparkassen",
    )
    frames = sh["frames"]
    trim_mat = "ConcreteLightDE"
    for i, fr in enumerate(frames):
        L = fr["L"]
        if L < 1.6:
            continue
        emit_edge_box_strip(scene, fr, -0.04, L + 0.04, eave_y - 0.35, eave_y, 0.0, 0.22, trim_mat)
        emit_edge_box_strip(scene, fr, -0.03, L + 0.03, plinth_top - 0.05, plinth_top + 0.15, 0.0, 0.16, trim_mat)
    edge_lens = sorted([(i, fr["L"]) for i, fr in enumerate(frames)], key=lambda t: -t[1])
    # Ribbon windows on the 12 longest faces, concrete spandrel bands between floors
    sign_key = scene.mat_bank.make_shop_sign_tex("SV SPARKASSEN", bg_rgb=(16, 42, 86), fg_rgb=(246, 246, 244))
    for rank, (ei, L) in enumerate(edge_lens):
        if rank >= 12 or L < 5.0:
            continue
        fr = frames[ei]
        gs = []
        for t in (0.15, 0.5, 0.85):
            wx = fr["p0"][0] + fr["ux"] * L * t + fr["nx"] * 0.2
            wz = fr["p0"][1] + fr["uz"] * L * t + fr["nz"] * 0.2
            gs.append(float(sample_ground_y(scene.fsb, wx, wz)))
        g_edge = max(gs)
        u0 = max(0.45, L * 0.06)
        u1 = min(L - 0.45, L * 0.94)
        nb = max(1, min(3, int(round((u1 - u0) / 7.5))))
        bw = (u1 - u0) / nb
        for fl in range(floors):
            y_fl = plinth_top + fl * floor_h
            wy = y_fl + 1.02
            wh = min(1.85, floor_h - 1.35)
            if wy + wh > eave_y - 0.45:
                continue
            if wy + wh * 0.5 < g_edge + 1.1:
                continue
            if rank < 2 and fl == 0:
                # main entrance/storefront band with sign
                emit_shopfront(scene, fr, u0, u1, max(plinth_top - 0.1, g_edge + 0.35), 3.25,
                               sign_key, frame_mat="DarkMetalFrameDE", awning_mat=None, awning_depth=0.0)
                continue
            for b in range(nb):
                ua = u0 + b * bw + 0.25
                ub = u0 + (b + 1) * bw - 0.25
                if ub - ua < 1.4:
                    continue
                emit_ribbon_band(scene, fr, ua, ub, wy, wh, frame_mat="DarkMetalFrameDE",
                                 bay_m=2.9, sill=True)
            # horizontal concrete spandrel band above each floor ribbon
            if fl < floors - 1:
                emit_edge_box_strip(scene, fr, 0.0, L, y_fl + floor_h - 0.55, y_fl + floor_h - 0.32,
                                    0.0, 0.12, trim_mat)
        # Full-height vertical concrete fins at bay divisions (sculptural 1970s facade rhythm)
        yaw_f = math.atan2(fr["uz"], fr["ux"])
        n_fin = max(1, min(5, int(round(L / 4.6))))
        for b in range(n_fin + 1):
            ub = max(0.35, min(L - 0.35, L * b / n_fin))
            wx = fr["p0"][0] + fr["ux"] * ub + fr["nx"] * 0.17
            wz = fr["p0"][1] + fr["uz"] * ub + fr["nz"] * 0.17
            yb = max(plinth_top + 4.0, g_edge + 4.6)
            add_oriented_bar(scene, wx, (yb + eave_y) * 0.5, wz, yaw_f, 0.54, 0.34,
                             max(1.0, eave_y - yb), trim_mat)
        # Cantilevered upper-floor setback bays (projecting 1.90 m concrete tray + dark soffit + glass balustrade + steel rail)
        if rank < 6 and L >= 10.0:
            for fl in (floors - 2, floors - 1):
                y_fl = plinth_top + fl * floor_h
                y_slab0 = y_fl - 0.16
                y_slab1 = y_fl + 0.22
                bay_list = [L * 0.30, L * 0.70]
                if rank < 2 and L >= 18.0:
                    bay_list = [L * 0.22, L * 0.50, L * 0.78]
                for uc_b in bay_list:
                    # only project when clear of live asphalt at that height (always > 12 m up)
                    wxc = fr["p0"][0] + fr["ux"] * uc_b + fr["nx"] * 0.95
                    wzc = fr["p0"][1] + fr["uz"] * uc_b + fr["nz"] * 0.95
                    if fl <= 1 and _covers_asphalt(scene, wxc, wzc, pad=0.25):
                        continue
                    tray_len = min(4.4, L * 0.34)
                    add_oriented_bar(scene, wxc, (y_slab0 + y_slab1) * 0.5, wzc, yaw_f,
                                     tray_len, 1.90, (y_slab1 - y_slab0), trim_mat)
                    # dark recessed soffit plate under tray (deeper shadow line)
                    add_oriented_bar(scene, wxc, y_slab0 - 0.045, wzc, yaw_f,
                                     tray_len - 0.12, 1.82, 0.09, "DarkMetalFrameDE")
                    # dark underside/glazing balustrade around tray
                    wxc2 = fr["p0"][0] + fr["ux"] * uc_b + fr["nx"] * 1.82
                    wzc2 = fr["p0"][1] + fr["uz"] * uc_b + fr["nz"] * 1.82
                    add_oriented_bar(scene, wxc2, y_fl + 0.72, wzc2, yaw_f,
                                     tray_len - 0.2, 0.10, 1.92, "SpandrelPanelDE")
                    # steel handrail + three vertical rail posts on the outer balustrade edge
                    add_oriented_bar(scene, wxc2, y_fl + 1.72, wzc2, yaw_f,
                                     tray_len - 0.14, 0.07, 0.07, "GalvSteelDE")
                    for up in (-0.42, 0.0, 0.42):
                        post_x = fr["p0"][0] + fr["ux"] * (uc_b + up * tray_len) + fr["nx"] * 1.82
                        post_z = fr["p0"][1] + fr["uz"] * (uc_b + up * tray_len) + fr["nz"] * 1.82
                        add_oriented_bar(scene, post_x, y_fl + 0.36, post_z, yaw_f,
                                         0.06, 0.06, 2.72, "GalvSteelDE")
    # Rooftop stepped mechanical penthouses, louvred plant boxes & antenna masts
    top_y = eave_y + 0.55
    p1 = find_interior_point(fp, 5984.0, -7205.0, 2.5)
    p2 = find_interior_point(fp, 6000.0, -7224.0, 2.0)
    p3 = find_interior_point(fp, 5978.0, -7192.0, 2.0)
    for (px, pz, sx, sy, hh) in ((p1[0], p1[1], 12.0, 8.5, 2.6), (p2[0], p2[1], 8.0, 6.0, 2.1), (p3[0], p3[1], 5.5, 4.2, 1.5)):
        add_world_box(scene, px - sx * 0.5, eave_y + 0.16, pz - sy * 0.5,
                      px + sx * 0.5, eave_y + 0.16 + hh, pz + sy * 0.5, "ConcreteLightDE")
        add_world_box(scene, px - sx * 0.34, eave_y + 0.16 + hh * 0.42, pz - sy * 0.34,
                      px + sx * 0.34, eave_y + 0.16 + hh * 0.86, pz + sy * 0.34, "GalvSteelDE")
        # dark mechanical louvre slats on south/east faces
        add_world_box(scene, px - sx * 0.40, eave_y + 0.16 + hh * 0.18, pz + sy * 0.50 - 0.08,
                      px + sx * 0.40, eave_y + 0.16 + hh * 0.92, pz + sy * 0.50 + 0.06, "DarkMetalFrameDE")
    add_world_cyl(scene, p1[0], p1[1], top_y + 2.4, top_y + 9.2, 0.09, "GalvSteelDE", segs=6)
    add_world_cyl(scene, p2[0] + 1.2, p2[1], top_y + 2.0, top_y + 6.8, 0.07, "GalvSteelDE", segs=6)
    return sh


def build_tower(scene, st: BlockState):
    """Bespoke 52.6 m sculptural office tower: vertical concrete piers + dark glass ribbons + crown mast."""
    fp = ensure_ccw_phys(clean_poly(TOWER_POLY, 0.2))
    gmin = handle_gmin(scene, fp)
    plinth_h = 0.90
    plinth_top = gmin + plinth_h
    eave_y = gmin + 51.5  # main parapet ~ gmin+52.05 matches LoD2 52.58
    floors = 14
    floor_h = (eave_y - plinth_top) / floors
    sh = build_custom_poly_shell(
        scene, fp, eave_y=eave_y, wall_mat="ConcreteLightDE", roof_mat="roof_metal_de",
        plinth_h=plinth_h, plinth_mat="plinth_dark_de", parapet_h=0.55,
        cornice_mat="ConcreteLightDE", name="ks027_highrise", lean_parapet=True,
    )
    frames = sh["frames"]
    edge_lens = sorted([(i, fr["L"]) for i, fr in enumerate(frames)], key=lambda t: -t[1])
    for rank, (ei, L) in enumerate(edge_lens):
        if L < 4.0:
            continue
        fr = frames[ei]
        yaw = math.atan2(fr["uz"], fr["ux"])
        # Full-height vertical concrete fins at bays every ~4.2m (sculptural skyline)
        nb = max(1, min(5, int(round(L / 6.2))))
        for b in range(nb + 1):
            ub = max(0.3, min(L - 0.3, L * b / nb))
            wx = fr["p0"][0] + fr["ux"] * ub + fr["nx"] * 0.16
            wz = fr["p0"][1] + fr["uz"] * ub + fr["nz"] * 0.16
            gh_local = float(sample_ground_y(scene.fsb, wx, wz))
            yb = max(plinth_top, gh_local + 0.5)
            add_oriented_bar(scene, wx, (yb + eave_y) * 0.5, wz, yaw, 0.58, 0.34,
                             max(1.0, eave_y - yb), "ConcreteLightDE")
        # glass ribbon bands between fins on all 14 floors
        for fl in range(floors):
            y_fl = plinth_top + fl * floor_h
            wy = y_fl + 1.02
            wh = min(1.95, floor_h - 1.40)
            if wy + wh > eave_y - 0.5:
                continue
            for b in range(nb):
                ua = L * b / nb + 0.42
                ub = L * (b + 1) / nb - 0.42
                if ub - ua < 0.9:
                    continue
                emit_ribbon_band(scene, fr, ua, ub, wy, wh, frame_mat="DarkMetalFrameDE",
                                 bay_m=3.6, sill=(fl == 0), skip_end_mullions=True, mullions=(fl == 0))
    # Crown penthouse + twin antenna masts
    p1 = find_interior_point(fp, 6040.0, -7182.0, 3.0)
    top_y = eave_y + 0.55
    add_world_box(scene, p1[0] - 5.5, eave_y + 0.16, p1[1] - 4.2,
                  p1[0] + 5.5, eave_y + 0.16 + 2.8, p1[1] + 4.2, "plaster_grey_de")
    add_world_box(scene, p1[0] - 3.6, eave_y + 0.16 + 2.8, p1[1] - 2.8,
                  p1[0] + 3.6, eave_y + 0.16 + 4.4, p1[1] + 2.8, "ConcreteLightDE")
    add_world_cyl(scene, p1[0], p1[1], top_y + 4.2, top_y + 9.5, 0.12, "GalvSteelDE", segs=6)
    add_world_cyl(scene, p1[0] + 2.4, p1[1] - 1.6, top_y + 2.8, top_y + 6.4, 0.08, "GalvSteelDE", segs=6)
    return sh


def build_st_familia(scene, st: BlockState):
    """Bespoke cruciform Gothic Catholic church + landmark bell tower (5918,-7109)."""
    # 1) Nave: gabled N-S block
    nave_fp = ensure_ccw_phys(clean_poly([(5899.6, -7108.4), (5916.6, -7108.4), (5916.6, -7143.6), (5899.6, -7143.6)], 0.2))
    # 2) Crossing / transept: gabled E-W block
    trans_fp = ensure_ccw_phys(clean_poly([(5895.4, -7119.0), (5920.2, -7119.0), (5920.2, -7134.4), (5895.4, -7134.4)], 0.2))
    # 3) Choir / apse: gabled N-S block (lower)
    choir_fp = ensure_ccw_phys(clean_poly([(5897.4, -7134.4), (5915.0, -7134.4), (5915.0, -7151.8), (5897.4, -7151.8)], 0.2))
    # 4) South portal porch
    porch_fp = ensure_ccw_phys(clean_poly([(5905.0, -7151.8), (5911.8, -7151.8), (5911.8, -7155.4), (5905.0, -7155.4)], 0.2))

    parts = []
    for nm, fp, fl, fh, roof_h_target in (
        ("st_familia_nave", nave_fp, 2, 3.15, 3.3),
        ("st_familia_transept", trans_fp, 2, 3.15, 3.3),
        ("st_familia_choir", choir_fp, 2, 2.85, 2.6),
        ("st_familia_porch", porch_fp, 1, 3.1, 1.8),
    ):
        try:
            bh = scene.add_building(
                footprint_xz=fp, floors=fl, floor_h=fh, roof="gable",
                roof_mat="roof_slate_de", wall_mat="BasaltAshlarDE", plinth_h=0.72,
                mask=False, collider=True, name=nm,
            )
            bh.flush_faces()
            parts.append((bh, nm))
            st.fps.append([[float(p[0]), float(p[1])] for p in fp])
        except Exception as e:
            print(f"  [st_familia] {nm} failed: {e}", flush=True)

    trim = "SandstoneTrimDE"
    trim_hi = "SandstoneLightDE"
    # 0) Sill bands, plinth plinth-top stringcourse, corner quoins & gable cornice in crisp pale sandstone
    for bh, nm in parts:
        for ei in range(4):
            fr = bh.faces[str(ei)]
            L = fr["L"]
            if L < 3.0:
                continue
            emit_edge_box_strip(scene, fr, -0.04, L + 0.04, bh.plinth_top_y - 0.08, bh.plinth_top_y + 0.20, 0.0, 0.20, trim)
            if nm != "st_familia_porch":
                emit_edge_box_strip(scene, fr, -0.06, L + 0.06, bh.eave_y - 0.30, bh.eave_y + 0.02, 0.0, 0.30, trim_hi)
    # Buttresses + lancets on nave east/west walls, transept ends, choir sides
    for bh, nm in parts:
        if nm == "st_familia_porch":
            # arched portal on south face
            for i in range(4):
                fr = bh.faces[str(i)]
                # south-facing face has nz>0
                if fr["nz"] > 0.6:
                    gy = float(sample_ground_y(scene.fsb, fr["p0"][0] + fr["ux"] * fr["L"] * 0.5,
                                               fr["p0"][1] + fr["uz"] * fr["L"] * 0.5))
                    emit_lancet_window(scene, fr, fr["L"] * 0.5, gy + 0.35, w=2.2, h_rect=2.8, arch_h=1.15, frame_mat=trim_hi)
            continue
        n_bay = 5 if nm in ("st_familia_nave", "st_familia_transept") else 3
        for ei in range(4):
            fr = bh.faces[str(ei)]
            L = fr["L"]
            if L < 8.0:
                continue
            # skip interior crossing faces (east/west of nave inside transept): still fine visually
            for b in range(n_bay + 1):
                uc = (b / float(n_bay)) * L
                uc = max(0.55, min(L - 0.55, uc))
                wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.35
                wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.35
                if _covers_asphalt(scene, wx, wz, pad=0.25):
                    continue
                gy = float(sample_ground_y(scene.fsb, wx, wz))
                emit_buttress(scene, fr, uc, gy, bh.eave_y - 0.35, mat="BasaltAshlarDE", trim_mat=trim_hi,
                              pinnacle=False)
            # lancet windows between buttresses
            for b in range(n_bay):
                uc = ((b + 0.5) / float(n_bay)) * L
                wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.2
                wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.2
                gy = float(sample_ground_y(scene.fsb, wx, wz))
                h_avail = bh.eave_y - (gy + 1.2) - 0.8
                if h_avail < 1.9:
                    continue
                h_rect = min(3.3, h_avail - 0.55)
                arch_h = min(0.95, h_rect * 0.34)
                emit_lancet_window(scene, fr, uc, gy + 1.15, w=1.02, h_rect=h_rect, arch_h=arch_h, frame_mat=trim_hi)

    # 5) Landmark bell tower at NE corner (5918.2, -7109.2)
    tx, tz, thw = 5918.2, -7109.2, 2.65
    tower_fp = ensure_ccw_phys([(tx - thw, tz - thw), (tx + thw, tz - thw), (tx + thw, tz + thw), (tx - thw, tz + thw)])
    sc_t = None
    try:
        sc_t = scene.add_building(
            footprint_xz=tower_fp, floors=4, floor_h=3.55, roof="flat",
            roof_mat="roof_slate_de", wall_mat="BasaltAshlarDE", plinth_h=0.80,
            mask=False, collider=True, name="st_familia_belltower",
        )
        sc_t.flush_faces()
        st.fps.append([[float(p[0]), float(p[1])] for p in tower_fp])
    except Exception as e:
        print(f"  [st_familia] tower failed: {e}", flush=True)

    if sc_t is not None:
        tyaw = 0.0
        for ox, oz in ((-thw + 0.25, -thw + 0.25), (thw - 0.25, -thw + 0.25),
                       (thw - 0.25, thw - 0.25), (-thw + 0.25, thw - 0.25)):
            add_oriented_bar(scene, tx + ox, (sc_t.plinth_top_y + sc_t.eave_y) * 0.5, tz + oz,
                             tyaw, 0.62, 0.62, sc_t.eave_y - sc_t.plinth_top_y + 0.2, trim)
        for ei in range(4):
            fr = sc_t.faces[str(ei)]
            L = fr["L"]
            # belfry louvered openings near top floor + narrow lancets below + clock face
            for fl in (1, 2, 3):
                if fl == 3:
                    emit_ribbon_band(scene, fr, L * 0.24, L * 0.76,
                                     sc_t.plinth_top_y + fl * 3.55 + 0.55, 1.9,
                                     frame_mat="DarkMetalFrameDE", bay_m=1.2, sill=True)
                else:
                    if fl == 2:
                        emit_clock_face(scene, fr, L * 0.5, sc_t.plinth_top_y + fl * 3.55 + 1.32, radius=0.82)
                    else:
                        emit_lancet_window(scene, fr, L * 0.5,
                                           sc_t.plinth_top_y + fl * 3.55 + 0.45,
                                           w=0.95, h_rect=1.75, arch_h=0.55, frame_mat=trim_hi)
        top_y = sc_t.eave_y
        # Cornice ring + octagonal-style slate spire
        for ei in range(4):
            fr = sc_t.faces[str(ei)]
            emit_edge_box_strip(scene, fr, -0.25, fr["L"] + 0.25, top_y - 0.35, top_y + 0.05, 0.0, 0.32, trim)
        spire_h = 7.2
        hw = 2.15
        b0 = scene.to_local(tx - hw, top_y + 0.35, tz + hw)
        b1 = scene.to_local(tx + hw, top_y + 0.35, tz + hw)
        b2 = scene.to_local(tx + hw, top_y + 0.35, tz - hw)
        b3 = scene.to_local(tx - hw, top_y + 0.35, tz - hw)
        apex = scene.to_local(tx, top_y + 0.35 + spire_h, tz)
        for q in ((b0, b1, apex), (b1, b2, apex), (b2, b3, apex), (b3, b0, apex)):
            scene.mesh.add_tri_world(*q, "roof_slate_de")
        add_world_box(scene, tx - 0.11, top_y + 0.35 + spire_h - 0.1, tz - 0.11,
                      tx + 0.11, top_y + 0.35 + spire_h + 2.4, tz + 0.11, "GoldCrossDE")
        add_world_box(scene, tx - 0.70, top_y + 0.35 + spire_h + 1.35, tz - 0.09,
                      tx + 0.70, top_y + 0.35 + spire_h + 1.60, tz + 0.09, "GoldCrossDE")
    # Rose windows + gable crosses on gable-end faces of nave/transept
    for bh_p, nm_p in parts:
        if nm_p in ("st_familia_nave", "st_familia_transept"):
            Ls = min(bh_p.faces[str(j)]["L"] for j in range(4))
            for ei in range(4):
                fr = bh_p.faces[str(ei)]
                L = fr["L"]
                if L <= Ls + 0.5 and L >= 8.0:
                    emit_rose_window(scene, fr, L * 0.5, bh_p.eave_y + bh_p.roof_h * 0.42, radius=0.85)
                    emit_gable_cross(scene, fr, L * 0.5, bh_p.eave_y + bh_p.roof_h - 0.05, h=1.25)


def build_pauluskirche(scene, st: BlockState):
    """Bespoke Gothic Revival Pauluskirche: E-W gabled nave + south choir + corner bell tower."""
    nave_fp = ensure_ccw_phys(clean_poly([(5691.4, -7049.2), (5709.2, -7049.2), (5709.2, -7059.4), (5691.4, -7059.4)], 0.2))
    choir_fp = ensure_ccw_phys(clean_poly([(5693.8, -7059.2), (5701.4, -7059.2), (5701.4, -7067.0), (5693.8, -7067.0)], 0.2))
    parts = []
    for nm, fp, fl, fh in (
        ("pauluskirche_nave", nave_fp, 2, 3.16),
        ("pauluskirche_choir", choir_fp, 2, 2.88),
    ):
        try:
            bh = scene.add_building(
                footprint_xz=fp, floors=fl, floor_h=fh, roof="gable",
                roof_mat="roof_slate_de", wall_mat="BasaltAshlarDE", plinth_h=0.70,
                mask=False, collider=True, name=nm,
            )
            bh.flush_faces()
            parts.append((bh, nm))
            st.fps.append([[float(p[0]), float(p[1])] for p in fp])
        except Exception as e:
            print(f"  [pauluskirche] {nm} failed: {e}", flush=True)

    trim = "SandstoneTrimDE"
    trim_hi = "SandstoneLightDE"
    for bh, nm in parts:
        for ei in range(4):
            fr = bh.faces[str(ei)]
            L = fr["L"]
            if L < 2.8:
                continue
            emit_edge_box_strip(scene, fr, -0.04, L + 0.04, bh.plinth_top_y - 0.08, bh.plinth_top_y + 0.18, 0.0, 0.18, trim)
            emit_edge_box_strip(scene, fr, -0.06, L + 0.06, bh.eave_y - 0.28, bh.eave_y + 0.02, 0.0, 0.28, trim_hi)
    for bh, nm in parts:
        n_bay = 4 if nm == "pauluskirche_nave" else 2
        for ei in range(4):
            fr = bh.faces[str(ei)]
            L = fr["L"]
            if L < 4.5:
                continue
            for b in range(n_bay + 1):
                uc = max(0.45, min(L - 0.45, (b / float(n_bay)) * L))
                wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.35
                wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.35
                if _covers_asphalt(scene, wx, wz, pad=0.18):
                    continue
                gy = float(sample_ground_y(scene.fsb, wx, wz))
                emit_buttress(scene, fr, uc, gy, bh.eave_y - 0.32, mat="BasaltAshlarDE", trim_mat=trim_hi)
            for b in range(n_bay):
                uc = ((b + 0.5) / float(n_bay)) * L
                wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.2
                wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.2
                gy = float(sample_ground_y(scene.fsb, wx, wz))
                h_avail = bh.eave_y - (gy + 1.15) - 0.75
                if h_avail < 1.8:
                    continue
                h_rect = min(2.9, h_avail - 0.5)
                emit_lancet_window(scene, fr, uc, gy + 1.10, w=0.95, h_rect=h_rect,
                                   arch_h=min(0.85, h_rect * 0.34), frame_mat=trim_hi)

    # Corner bell tower at SW choir corner (5694.8, -7062.8)
    tx, tz, thw = 5694.8, -7062.8, 2.25
    tower_fp = ensure_ccw_phys([(tx - thw, tz - thw), (tx + thw, tz - thw), (tx + thw, tz + thw), (tx - thw, tz + thw)])
    sc_t = None
    try:
        sc_t = scene.add_building(
            footprint_xz=tower_fp, floors=4, floor_h=3.55, roof="flat",
            roof_mat="roof_slate_de", wall_mat="BasaltAshlarDE", plinth_h=0.80,
            mask=False, collider=True, name="pauluskirche_tower",
        )
        sc_t.flush_faces()
        st.fps.append([[float(p[0]), float(p[1])] for p in tower_fp])
    except Exception as e:
        print(f"  [pauluskirche] tower failed: {e}", flush=True)
    if sc_t is not None:
        for ox, oz in ((-thw + 0.22, -thw + 0.22), (thw - 0.22, -thw + 0.22),
                       (thw - 0.22, thw - 0.22), (-thw + 0.22, thw - 0.22)):
            add_oriented_bar(scene, tx + ox, (sc_t.plinth_top_y + sc_t.eave_y) * 0.5, tz + oz,
                             0.0, 0.56, 0.56, sc_t.eave_y - sc_t.plinth_top_y + 0.2, trim)
        for ei in range(4):
            fr = sc_t.faces[str(ei)]
            L = fr["L"]
            for fl in (1, 2, 3):
                if fl == 3:
                    emit_ribbon_band(scene, fr, L * 0.24, L * 0.76,
                                     sc_t.plinth_top_y + fl * 3.55 + 0.5, 1.85,
                                     frame_mat="DarkMetalFrameDE", bay_m=1.1, sill=True)
                else:
                    if fl == 2:
                        emit_clock_face(scene, fr, L * 0.5, sc_t.plinth_top_y + fl * 3.55 + 1.28, radius=0.74)
                    else:
                        emit_lancet_window(scene, fr, L * 0.5,
                                           sc_t.plinth_top_y + fl * 3.55 + 0.42,
                                           w=0.86, h_rect=1.65, arch_h=0.5, frame_mat=trim_hi)
        top_y = sc_t.eave_y
        for ei in range(4):
            fr = sc_t.faces[str(ei)]
            emit_edge_box_strip(scene, fr, -0.22, fr["L"] + 0.22, top_y - 0.32, top_y + 0.05, 0.0, 0.28, trim)
        spire_h = 6.1
        hw = 1.85
        b0 = scene.to_local(tx - hw, top_y + 0.3, tz + hw)
        b1 = scene.to_local(tx + hw, top_y + 0.3, tz + hw)
        b2 = scene.to_local(tx + hw, top_y + 0.3, tz - hw)
        b3 = scene.to_local(tx - hw, top_y + 0.3, tz - hw)
        apex = scene.to_local(tx, top_y + 0.3 + spire_h, tz)
        for q in ((b0, b1, apex), (b1, b2, apex), (b2, b3, apex), (b3, b0, apex)):
            scene.mesh.add_tri_world(*q, "roof_slate_de")
        add_world_box(scene, tx - 0.10, top_y + 0.3 + spire_h - 0.1, tz - 0.10,
                      tx + 0.10, top_y + 0.3 + spire_h + 2.1, tz + 0.10, "GoldCrossDE")
        add_world_box(scene, tx - 0.58, top_y + 0.3 + spire_h + 1.25, tz - 0.08,
                      tx + 0.58, top_y + 0.3 + spire_h + 1.47, tz + 0.08, "GoldCrossDE")
    # Rose window + gable cross on nave gable-end faces
    for bh_p, nm_p in parts:
        if nm_p == "pauluskirche_nave":
            Ls = min(bh_p.faces[str(j)]["L"] for j in range(4))
            for ei in range(4):
                fr = bh_p.faces[str(ei)]
                L = fr["L"]
                if L <= Ls + 0.5 and L >= 8.0:
                    emit_rose_window(scene, fr, L * 0.5, bh_p.eave_y + bh_p.roof_h * 0.40, radius=0.80)
                    emit_gable_cross(scene, fr, L * 0.5, bh_p.eave_y + bh_p.roof_h - 0.05, h=1.15)


# ---------------------------------------------------------------------------
# Tram platforms, catenary masts, wires, lamps, furniture, hedges, trees
# ---------------------------------------------------------------------------

def surf_y_at(scene, x, z):
    f = scene.fsb
    if is_asphalt(f, x, z):
        hits = f.hits_at(x, z)
        ys = [y for m, y, _ in hits if m == 0]
        if ys:
            return max(ys)
    return float(sample_ground_y(f, x, z))


ROAD_EDGES: dict[int, list[tuple[float, float]]] = {}
GLOBAL_FPS: list[list[list[float]]] = []
GLOBAL_SW_LINES: list[tuple[list[tuple[float, float]], float]] = []
GLOBAL_PLAT_LINES: list[tuple[list[tuple[float, float]], float]] = []
GLOBAL_PROPS: list[tuple[float, float, float]] = []
GLOBAL_CARS: list[tuple[float, float, float]] = []
PLATFORM_CFG = {
    0: ("ks027_n1_paulus", -1, 5.2, 2.2, "Karthaeuserstrasse"),
    1: ("ks027_n2_karth_ebert", 1, 4.4, 2.2, "Karthaeuserstrasse"),
    2: ("ks027_n4_staende", 1, 2.4, 2.0, "Staendeplatz"),
    3: ("ks027_n4_staende", -1, 2.4, 2.0, "Staendeplatz"),
}
SIDEWALK_RUNS = {
    "ks027_n1_paulus": [
        (28107, 1, 3.0, 1.65, 0), (44360, 1, 2.6, 1.65, 0), (113613, 1, 1.8, 1.65, 0),
    ],
    "ks027_n2_karth_ebert": [
        (28105, 1, 3.0, 1.65, 0), (113481, 1, 2.2, 1.50, 1),
    ],
    "ks027_n3_altpost": [
        (77654, 1, 2.8, 1.65, 0),
    ],
    "ks027_n4_staende": [
        (4194, 1, 0.45, 1.65, 0), (107762, 1, 3.0, 1.65, 0),
        (4106, 1, 1.8, 1.65, 1),
    ],
    "ks027_s1_schiller_west": [
        (96647, -1, 0.45, 1.65, 0), (112971, 1, 2.6, 1.65, 0), (113489, -1, 2.6, 1.65, 0),
    ],
    "ks027_s2_familia": [
        (106363, 1, 4.8, 1.65, 2), (106363, -1, 4.6, 1.65, 0), (113510, -1, 3.0, 1.65, 0),
    ],
    "ks027_s3_sparkassen": [
        (113455, 1, 2.4, 1.65, 0), (84867, -1, 3.0, 1.65, 0), (92036, 1, 0.45, 1.65, 0),
    ],
    "ks027_s4_tower": [
        (99529, 1, 3.0, 1.65, 0), (49679, 1, 3.0, 1.65, 0),
        (80308, -1, 3.0, 1.65, 0), (99527, 1, 2.2, 1.65, 0),
    ],
}
ZEBRA_SPOTS = {
    "ks027_n1_paulus": [(5674.2, -6964.8)],
    "ks027_n2_karth_ebert": [(5720.3, -6942.3), (5760.0, -6942.0)],
    "ks027_n3_altpost": [(5859.1, -6932.6), (5854.2, -6910.6), (5843.2, -6923.9)],
    "ks027_n4_staende": [(6053.8, -6882.4), (6042.3, -6867.7)],
    "ks027_s1_schiller_west": [(5700.0, -7192.0), (5740.0, -7188.0)],
    "ks027_s2_familia": [(5902.0, -7169.5), (5885.0, -7172.5)],
    "ks027_s3_sparkassen": [(5943.0, -7165.0), (5978.0, -7162.0)],
    "ks027_s4_tower": [(6068.6, -7134.1), (6058.9, -7154.0)],
}
CAR_SPOTS = {
    "ks027_n1_paulus": [
        (5691.7, -6941.2, 350.0, "sedan"), (5653.7, -6968.0, 170.0, "wagon"),
        (5679.7, -6945.6, -10.3, "sedan"), (5689.6, -6874.4, -4.4, "wagon"),
    ],
    "ks027_n2_karth_ebert": [
        (5716.8, -6935.0, 350.0, "van"), (5767.5, -6925.8, 350.0, "sedan"),
        (5753.9, -6880.5, -4.6, "sedan"), (5740.7, -6950.2, 170.1, "wagon"),
    ],
    "ks027_n3_altpost": [
        (5885.8, -6906.4, 352.0, "sedan"), (5906.3, -6903.5, 352.0, "wagon"),
        (5863.2, -6911.6, -8.1, "sedan"), (5911.1, -7065.0, -177.6, "wagon"),
    ],
    "ks027_n4_staende": [
        (6009.2, -6910.7, 168.0, "wagon"),
        (6013.7, -6849.1, 176.8, "sedan"), (5997.6, -6884.9, -22.2, "van"),
        (5980.7, -6959.8, 91.5, "wagon"),
        (6021.8, -6848.7, 176.8, "sedan"),
    ],
    "ks027_s1_schiller_west": [
        (5688.9, -7258.2, 264.0, "sedan"), (5697.3, -7242.1, 264.0, "wagon"),
        (5686.0, -7214.8, -96.2, "sedan"), (5684.8, -7203.0, -96.2, "wagon"),
        (5609.7, -7248.6, 92.9, "sedan"),
    ],
    "ks027_s2_familia": [
        (5918.7, -7094.8, 167.1, "sedan"),
        (5854.7, -7255.0, 3.5, "wagon"), (5862.6, -7253.0, 3.5, "van"),
        (5791.3, -7275.5, 0.7, "sedan"), (5830.7, -7210.3, 92.8, "wagon"),
        (5849.7, -7262.5, 3.5, "sedan"),
    ],
    "ks027_s3_sparkassen": [
        (6003.0, -7252.2, 346.0, "sedan"), (5982.9, -7237.9, 253.0, "wagon"),
        (5991.9, -7246.7, 179.2, "wagon"), (5947.4, -7195.3, -4.7, "sedan"),
        (5960.1, -7105.4, 91.4, "wagon"), (5969.5, -7215.5, 5.0, "sedan"),
    ],
    "ks027_s4_tower": [
        (6034.5, -7253.6, 346.0, "van"), (6041.7, -7267.3, 345.0, "sedan"),
        (6049.8, -7248.4, -14.4, "sedan"), (6014.3, -7209.7, 95.9, "wagon"),
        (6065.4, -7244.4, -14.4, "wagon"), (6048.7, -7219.4, 103.1, "sedan"),
    ],
}
CAR_COLORS = [
    (168, 174, 182), (52, 60, 72), (198, 196, 188), (112, 30, 32),
    (206, 208, 212), (38, 68, 108), (86, 94, 98), (224, 220, 210),
]


def _dist_polyline(x, z, pts):
    best = 1e9
    for i in range(len(pts) - 1):
        d = seg_point_dist(x, z, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        if d < best:
            best = d
    return best


def _dry_at(scene, x, z, pad=0.03):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return False
    if pad > 0:
        for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
            if is_asphalt(f, x + ox, z + oz):
                return False
    return True


def _resample_pt_list(pts, step=2.0):
    if len(pts) < 2:
        return []
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1.0:
        return list(pts)
    n = max(1, int(round(total / step)))
    out = []
    for k in range(n + 1):
        s = total * k / n
        for i in range(len(pts) - 1):
            if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s - cum[i]) / seg))
                out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                break
    return out


def _offset_pt_list(pts, side, off):
    out = []
    for k, (x, z) in enumerate(pts):
        k0 = max(0, k - 1)
        k1 = min(len(pts) - 1, k + 1)
        dx = pts[k1][0] - pts[k0][0]
        dz = pts[k1][1] - pts[k0][1]
        L = math.hypot(dx, dz) or 1.0
        tx, tz = dx / L, dz / L
        nx, nz = -tz * side, tx * side
        out.append((x + nx * off, z + nz * off))
    return out


def _longest_valid_run(pts, flags, min_pts=5):
    runs = []
    cur = []
    for i, ok in enumerate(flags):
        if ok:
            cur.append(pts[i])
        else:
            if len(cur) >= min_pts:
                runs.append(cur)
            cur = []
    if len(cur) >= min_pts:
        runs.append(cur)
    if not runs:
        return []
    runs.sort(key=lambda r: -sum(math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]) for i in range(len(r) - 1)))
    return runs[0]


def _poly_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def emit_wquad(scene, pa, pb, pc, pd, mat, expect_n=None, force_up=False, uv_scale=None):
    """Emit world-space quad (world x,y,z) with correct outward winding and auto UVs."""
    pts = [scene.to_local(*p) for p in (pa, pb, pc, pd)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if expect_n is not None and (nx * expect_n[0] + ny * expect_n[1] + nz * expect_n[2]) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    elif force_up and ny < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat, uv_scale=uv_scale, force_up=force_up)


def platform_centerline(pts):
    if len(pts) == 4:
        return [(float(p[0]), float(p[1])) for p in pts]
    side_a = [(float(p[0]), float(p[1])) for p in pts[:9]]
    side_b = [(float(p[0]), float(p[1])) for p in pts[10:19]][::-1]
    if len(side_a) == len(side_b):
        return [(0.5 * (side_a[i][0] + side_b[i][0]), 0.5 * (side_a[i][1] + side_b[i][1]))
                for i in range(len(side_a))]
    return []


def add_platform_deck(scene, st: BlockState, center_pts, side, off, width, lift=0.18, step=1.5):
    """Dry-side welded tram platform deck with granite paver top, KerbSlab sides & tactile edge strip."""
    if len(center_pts) < 2:
        return None
    st_raw = _resample_pt_list(center_pts, step)
    if len(st_raw) < 4:
        return None
    # outward normals away from road centerline
    ext = []
    for k, (x, z) in enumerate(st_raw):
        k0 = max(0, k - 1)
        k1 = min(len(st_raw) - 1, k + 1)
        dx = st_raw[k1][0] - st_raw[k0][0]
        dz = st_raw[k1][1] - st_raw[k0][1]
        L = math.hypot(dx, dz) or 1.0
        tx, tz = dx / L, dz / L
        nx, nz = -tz * side, tx * side  # away from road
        ext.append((x, z, tx, tz, nx, nz))
    flags = []
    v_checks = (-width * 0.5 + 0.03, -width * 0.25, 0.0, width * 0.25, width * 0.5 - 0.03)
    for (x, z, tx, tz, nx, nz) in ext:
        ok = True
        for v in v_checks:
            px = x + nx * (off + v)
            pz = z + nz * (off + v)
            if not _dry_at(scene, px, pz, 0.04):
                ok = False
                break
            if not poly_clear_of_buildings(GLOBAL_FPS, px, pz, 0.20):
                ok = False
                break
        flags.append(ok)
    valid = _longest_valid_run(ext, flags, min_pts=4)
    if len(valid) < 4:
        return None
    n = len(valid)
    gmax = []
    for (x, z, tx, tz, nx, nz) in valid:
        vals = []
        for v in v_checks:
            px = x + nx * (off + v)
            pz = z + nz * (off + v)
            try:
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
            except Exception:
                vals.append(float(sample_ground_y(scene.fsb, px, pz)))
        gmax.append(max(vals))
    # smooth longitudinal ground profile (no wave)
    y_sm = [g + lift for g in gmax]
    for _pass in range(4):
        y_new = list(y_sm)
        for i in range(1, n - 1):
            y_new[i] = 0.25 * y_sm[i - 1] + 0.5 * y_sm[i] + 0.25 * y_sm[i + 1]
        y_sm = y_new
    y_top = [max(y_sm[i], gmax[i] + 0.05) for i in range(n)]
    top_mat = "PlatformDeckGraniteDE"
    side_mat = "KerbSlabGraniteDE"
    strip_w = 0.60          # yellow tactile guidance strip outer edge (width ~0.46 m)
    edge_band_w = 0.13      # white safety edge band flush along road edge
    stations = []
    edge_a = []  # road-facing edge
    edge_b = []  # outer edge
    edge_ta = []
    edge_tb = []
    edge_wa = []
    edge_wb = []
    for i, (x, z, tx, tz, nx, nz) in enumerate(valid):
        yt = y_top[i]
        ax_ = x + nx * (off - width * 0.5)
        az_ = z + nz * (off - width * 0.5)
        bx_ = x + nx * (off + width * 0.5)
        bz_ = z + nz * (off + width * 0.5)
        edge_a.append((ax_, az_))
        edge_b.append((bx_, bz_))
        edge_ta.append((x + nx * (off - width * 0.5 + strip_w), z + nz * (off - width * 0.5 + strip_w)))
        edge_tb.append((x + nx * (off - width * 0.5 + 0.17), z + nz * (off - width * 0.5 + 0.17)))
        edge_wa.append((x + nx * (off - width * 0.5 + edge_band_w), z + nz * (off - width * 0.5 + edge_band_w)))
        edge_wb.append((ax_, az_))
        stations.append({
            "cx": x, "cz": z, "tx": tx, "tz": tz, "nx": nx, "nz": nz,
            "off": off, "w": width, "y_top": yt, "gy": gmax[i],
        })
    for i in range(n - 1):
        ax0, az0 = edge_a[i]
        ax1, az1 = edge_a[i + 1]
        bx0, bz0 = edge_b[i]
        bx1, bz1 = edge_b[i + 1]
        ya0, ya1 = y_top[i], y_top[i + 1]
        # top deck quad
        emit_wquad(scene, (ax0, ya0, az0), (bx0, ya0, bz0), (bx1, ya1, bz1), (ax1, ya1, az1),
                   top_mat, force_up=True)
        # flush white safety edge band along road-facing edge (+0.012)
        wa0, wza0 = edge_wa[i]
        wa1, wza1 = edge_wa[i + 1]
        wb0, wzb0 = edge_wb[i]
        wb1, wzb1 = edge_wb[i + 1]
        emit_wquad(scene, (wb0, ya0 + 0.012, wzb0), (wa0, ya0 + 0.012, wza0),
                   (wa1, ya1 + 0.012, wza1), (wb1, ya1 + 0.012, wzb1), "PlatformEdgeWhiteDE", force_up=True)
        # widened tactile guidance strip along road-facing edge (flush +0.015)
        tx0, tz0 = edge_tb[i]
        tx1, tz1 = edge_tb[i + 1]
        ta0, tza0 = edge_ta[i]
        ta1, tza1 = edge_ta[i + 1]
        emit_wquad(scene, (tx0, ya0 + 0.015, tz0), (ta0, ya0 + 0.015, tza0),
                   (ta1, ya1 + 0.015, tza1), (tx1, ya1 + 0.015, tz1), "TactileYellowDE", force_up=True)
        # road-facing vertical riser (faces -n_out)
        n_in0 = -valid[i][4]
        n_in1 = -valid[i][5]
        emit_wquad(scene, (ax0, ya0, az0), (ax1, ya1, az1), (ax1, ya1 - 0.55, az1), (ax0, ya0 - 0.55, az0),
                   side_mat, expect_n=(n_in0 + n_in1, 0.0, -valid[i][5] - valid[i + 1][5]))
        # outer vertical riser (faces +n_out)
        emit_wquad(scene, (bx0, ya0, bz0), (bx1, ya1, bz1), (bx1, ya1 - 0.55, bz1), (bx0, ya0 - 0.55, bz0),
                   side_mat, expect_n=(valid[i][4] + valid[i + 1][4], 0.0, valid[i][5] + valid[i + 1][5]))
    # end caps
    for idx_c, sgn in ((0, -1.0), (n - 1, 1.0)):
        s = valid[idx_c]
        ax_, az_ = edge_a[idx_c]
        bx_, bz_ = edge_b[idx_c]
        yt = y_top[idx_c]
        emit_wquad(scene, (ax_, yt, az_), (bx_, yt, bz_), (bx_, yt - 0.55, bz_), (ax_, yt - 0.55, az_),
                   side_mat, expect_n=(s[2] * sgn, 0.0, s[3] * sgn))
    center_pts_out = [(s["cx"] + s["nx"] * off, s["cz"] + s["nz"] * off) for s in stations]
    GLOBAL_PLAT_LINES.append((center_pts_out, width))
    return {"stations": stations, "center_pts": center_pts_out, "width": width, "off": off}


def add_windscreen(scene, cx, cz, tx, tz, y_base, length=2.45, height=2.25):
    """Glazed tram-platform windbreak: 3 galvanized posts + top rail + translucent glass panel."""
    if any(not _dry_at(scene, cx + tx * u, cz + tz * u, 0.05) for u in (-length * 0.5, 0.0, length * 0.5)):
        return False
    yaw = math.atan2(tz, tx)
    for u in (-length * 0.5, 0.0, length * 0.5):
        add_oriented_bar(scene, cx + tx * u, y_base + height * 0.5 - 0.05, cz + tz * u, yaw,
                         0.075, 0.075, height + 0.10, "GalvSteelDE")
    add_oriented_bar(scene, cx, y_base + height, cz, yaw, length + 0.12, 0.11, 0.085, "GalvSteelDE")
    add_oriented_bar(scene, cx, y_base + height * 0.55 + 0.08, cz, yaw, length - 0.22, 0.045, height * 0.76, "BusShelterGlassDE")
    return True


def emit_thin_plate(scene, wx, yc, wz, nx, nz, w, h, mat, thick=0.022):
    """Thin double-sided readable sign/emblem plate pair (4 verts per side, left-to-right tangent)."""
    L = math.hypot(nx, nz) or 1.0
    nx, nz = nx / L, nz / L
    tx_, tz_ = nz, -nx
    for sgn in (1.0, -1.0):
        ox, oz = wx + nx * sgn * thick, wz + nz * sgn * thick
        p_bl = scene.to_local(ox - tx_ * w * 0.5, yc - h * 0.5, oz - tz_ * w * 0.5)
        p_br = scene.to_local(ox + tx_ * w * 0.5, yc - h * 0.5, oz + tz_ * w * 0.5)
        p_tr = scene.to_local(ox + tx_ * w * 0.5, yc + h * 0.5, oz + tz_ * w * 0.5)
        p_tl = scene.to_local(ox - tx_ * w * 0.5, yc + h * 0.5, oz - tz_ * w * 0.5)
        e1 = (p_br[0] - p_bl[0], p_br[1] - p_bl[1], p_br[2] - p_bl[2])
        e2 = (p_tl[0] - p_bl[0], p_tl[1] - p_bl[1], p_tl[2] - p_bl[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (p_bl, p_br, p_tr, p_tl)
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if fnx * nx * sgn + fnz * nz * sgn < 0.0:
            pts = (p_bl, p_tl, p_tr, p_br)
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=False)


def emit_sign_plate(scene, wx, yc, wz, nx, nz, w, h, mat):
    """UV-mapped sign face (both sides) with outward normal (nx,nz) in world XZ."""
    L = math.hypot(nx, nz) or 1.0
    nx, nz = nx / L, nz / L
    tx_, tz_ = -nz, nx  # width tangent
    for sgn in (1.0, -1.0):
        ox, oz = wx + nx * sgn * 0.095, wz + nz * sgn * 0.095
        p_bl = scene.to_local(ox - tx_ * w * 0.5, yc - h * 0.5, oz - tz_ * w * 0.5)
        p_br = scene.to_local(ox + tx_ * w * 0.5, yc - h * 0.5, oz + tz_ * w * 0.5)
        p_tr = scene.to_local(ox + tx_ * w * 0.5, yc + h * 0.5, oz + tz_ * w * 0.5)
        p_tl = scene.to_local(ox - tx_ * w * 0.5, yc + h * 0.5, oz - tz_ * w * 0.5)
        e1 = (p_br[0] - p_bl[0], p_br[1] - p_bl[1], p_br[2] - p_bl[2])
        e2 = (p_tl[0] - p_bl[0], p_tl[1] - p_bl[1], p_tl[2] - p_bl[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (p_bl, p_br, p_tr, p_tl)
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if fnx * nx * sgn + fnz * nz * sgn < 0.0:
            pts = (p_bl, p_tl, p_tr, p_br)
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=False)


def add_kvg_totem(scene, wx, y_base, wz, nx, nz):
    """KVG / NVV dynamic departure totem: dark monolith + blue/yellow route header + yellow accent band."""
    if not _dry_at(scene, wx, wz, 0.14):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 0.35):
        return False
    yaw_body = math.atan2(-nz, nx)  # body local X perpendicular to normal
    # check orientation: local X maps to (cos yaw, sin yaw) = (-nz, nx) tangent; local Z maps to (-nx, -nz)? ok symmetrical
    yaw_body = math.atan2(nz, nx) + math.pi * 0.5
    add_oriented_bar(scene, wx, y_base + 0.09, wz, yaw_body, 0.74, 0.30, 0.20, "concrete_conc")
    add_oriented_bar(scene, wx, y_base + 1.36, wz, yaw_body, 0.60, 0.16, 2.55, "DarkMetalFrameDE")
    skey = scene.mat_bank.make_shop_sign_tex("NVV KVG", bg_rgb=(18, 56, 136), fg_rgb=(250, 214, 40))
    emit_sign_plate(scene, wx, y_base + 1.62, wz, nx, nz, 0.52, 0.78, skey)
    emit_sign_plate(scene, wx, y_base + 2.13, wz, nx, nz, 0.52, 0.18, "TactileYellowDE")
    return True


def build_sidewalks(scene, st: BlockState):
    """Emit beveled granite curb/paver sidewalks via mapkit add_sidewalk from pre-verified dry runs."""
    x0, x1, z0, z1 = st.domain
    n_runs = 0
    total_len = 0.0
    for (eid, side, off, width, trim) in SIDEWALK_RUNS.get(st.key, []):
        road_pts = ROAD_EDGES.get(int(eid))
        if not road_pts or len(road_pts) < 2:
            continue
        rs = _resample_pt_list(road_pts, 2.0)
        pl = _offset_pt_list(rs, side, off)
        pl = [p for p in pl if x0 + 0.5 <= p[0] <= x1 - 0.5 and z0 + 0.5 <= p[1] <= z1 - 0.5]
        if len(pl) < 5:
            continue
        flags = []
        for k, (x, z) in enumerate(pl):
            k0 = max(0, k - 1)
            k1 = min(len(pl) - 1, k + 1)
            dx = pl[k1][0] - pl[k0][0]
            dz = pl[k1][1] - pl[k0][1]
            L = math.hypot(dx, dz) or 1.0
            tx, tz = dx / L, dz / L
            # outward normal away from road (left normal for side=+1, right normal for side=-1)
            nx, nz = -tz * side, tx * side
            ok = True
            for d in (0.0, 0.12, 0.25, width * 0.5, width - 0.10, width):
                px = x + nx * d
                pz = z + nz * d
                if not (5601.0 <= px <= 6079.0 and -7279.0 <= pz <= -6841.0):
                    ok = False
                    break
                if not _dry_at(scene, px, pz, 0.04):
                    ok = False
                    break
                if d > 0.15 and not poly_clear_of_buildings(GLOBAL_FPS, px, pz, 0.10):
                    ok = False
                    break
            flags.append(ok)
        best = _longest_valid_run(pl, flags, min_pts=5)
        if not best:
            continue
        if trim > 0 and len(best) > 2 * trim + 3:
            best = best[trim:len(best) - trim]
        Lrun = _poly_len(best)
        if Lrun < 12.0:
            continue
        # keep outer sidewalk strip strictly inside sector bbox inset (avoids crossing adjacent boundary asphalt)
        if any(p[0] < 5601.0 or p[0] > 6079.0 or p[1] < -7279.0 or p[1] > -6841.0 for p in best):
            best = [p for p in best if 5601.0 <= p[0] <= 6079.0 and -7279.0 <= p[1] <= -6841.0]
            if len(best) < 5:
                continue
            Lrun = _poly_len(best)
            if Lrun < 12.0:
                continue
        try:
            scene.add_sidewalk(best, side=(1 if side > 0 else -1), width=width, curb_h=0.12, paver="concrete_block_de",
                               sett_gutter=0.16, curb_style="granite_de", guard_asphalt=True)
            GLOBAL_SW_LINES.append(([(float(p[0]), float(p[1])) for p in best], width))
            n_runs += 1
            total_len += Lrun
        except Exception as e:
            print(f"  [{st.key}] sidewalk e{eid} warn: {e}", flush=True)
    return n_runs, total_len


def _nearest_road_tangent(cx, cz):
    best = None
    for eid, pts in ROAD_EDGES.items():
        for i in range(len(pts) - 1):
            ax_, az_ = pts[i]
            bx_, bz_ = pts[i + 1]
            dx, dz = bx_ - ax_, bz_ - az_
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((cx - ax_) * dx + (cz - az_) * dz) / L2))
            px = ax_ + dx * t
            pz = az_ + dz * t
            d = math.hypot(cx - px, cz - pz)
            if best is None or d < best[0]:
                L = math.sqrt(L2)
                best = (d, dx / L, dz / L)
    return best


def emit_rm_zebra(scene, cx, cz, tx, tz, width=3.2, maxhalf=8.0, lift=0.016):
    """Flush RM_ZebraWhiteDE pedestrian crossing at +0.016 m over live GM_ASPHALT.

    Each zebra bar is validated against the audit gate: footprint corners + AABB
    sample points must lie on asphalt and the local FSB max_ground across the bar
    AABB must stay within ~2.8 cm of the bar's lowest corner so isolated RM decal
    components never trigger the >0.05 m levitation gate on sloped/cambered roads.
    Bars that would clip a curb edge are trimmed in length (width) until clean.
    """
    f = scene.fsb
    nx, nz = -tz, tx
    if not f.has_asphalt(cx, cz):
        found = None
        for k in range(1, 16):
            for sgn in (-1.0, 1.0):
                qx = cx + tx * sgn * k * 0.45
                qz = cz + tz * sgn * k * 0.45
                if f.has_asphalt(qx, qz):
                    found = (qx, qz)
                    break
            if found:
                break
        if not found:
            return 0
        cx, cz = found

    def scan(sign):
        d = 0.0
        last = 0.0
        while d < maxhalf:
            if f.has_asphalt(cx + nx * sign * d, cz + nz * sign * d):
                last = d
            elif d - last > 0.80:
                break
            d += 0.25
        return last

    a = scan(1.0)
    b = scan(-1.0)
    L = a + b
    if L < 3.2:
        return 0
    p0 = (cx + nx * b, cz + nz * b)
    p1 = (cx - nx * a, cz - nz * a)
    ux, uz = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.35, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    nbars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / nbars
    drawn = 0
    for k in range(nbars):
        uc = margin + (k + 0.5) * pitch
        ua = max(0.02, uc - bar_w * 0.5)
        ub = min(L - 0.02, uc + bar_w * 0.5)
        accepted = None
        for vs in (1.0, 0.86, 0.74, 0.62):
            va, vb = -width * 0.5 * vs, width * 0.5 * vs
            corners = []
            ok = True
            for (uu, vv) in ((ua, va), (ub, va), (ub, vb), (ua, vb)):
                wx = p0[0] + ux * uu + vx * vv
                wz = p0[1] + uz * uu + vz * vv
                if not f.has_asphalt(wx, wz):
                    ok = False
                    break
                try:
                    ry = float(f.surface_y(wx, wz, mode="road"))
                except Exception:
                    ok = False
                    break
                corners.append((wx, ry + lift, wz))
            if not ok:
                continue
            ys = [c[1] for c in corners]
            if max(ys) - min(ys) > 0.35:
                continue
            # Validate audit AABB samples (corners, edge midpoints, center)
            xs = [c[0] for c in corners]
            zs = [c[2] for c in corners]
            lo_x, hi_x = min(xs), max(xs)
            lo_z, hi_z = min(zs), max(zs)
            mxs = 0.5 * (lo_x + hi_x)
            mzs = 0.5 * (lo_z + hi_z)
            probe = [
                (lo_x, lo_z), (hi_x, lo_z), (lo_x, hi_z), (hi_x, hi_z),
                (mxs, lo_z), (mxs, hi_z), (lo_x, mzs), (hi_x, mzs), (mxs, mzs),
            ]
            min_road = min(c[1] - lift for c in corners)
            ok2 = True
            for (qx, qz) in probe:
                if not f.has_asphalt(qx, qz):
                    ok2 = False
                    break
                try:
                    my = float(f.surface_y(qx, qz, mode="max_ground"))
                except Exception:
                    ok2 = False
                    break
                if my < min_road - 0.028:
                    ok2 = False
                    break
            if ok2:
                accepted = corners
                break
        if accepted is None:
            continue
        lpts = [scene.to_local(*c) for c in accepted]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
        if e1[2] * e2[0] - e1[0] * e2[2] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "RM_ZebraWhiteDE", uv_scale=0.6, force_up=True)
        drawn += 1
    return drawn


def add_simple_bench(scene, wx, wz, yaw_deg, base_y, tx, tz, nx, nz, length=1.80):
    """Lightweight platform bench (~80 verts): 2 concrete/steel legs + timber seat slab + timber backrest."""
    if not _dry_at(scene, wx, wz, 0.25):
        return False
    if any(math.hypot(wx - px_, wz - pz_) < 1.5 for px_, pz_, _r in GLOBAL_PROPS):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 0.25):
        return False
    yaw = math.radians(yaw_deg)
    L = float(length)
    hl = L * 0.5
    # seat slab
    add_oriented_bar(scene, wx, base_y + 0.46, wz, yaw, L, 0.48, 0.085, "BenchWoodDE")
    # backrest slab, offset toward outer side (+n)
    bx = wx + nx * 0.20
    bz = wz + nz * 0.20
    add_oriented_bar(scene, bx, base_y + 0.80, bz, yaw, L, 0.075, 0.38, "BenchWoodDE")
    # two side leg frames + backposts
    for sgn in (-1.0, 1.0):
        lx = wx + tx * sgn * (hl - 0.22)
        lz = wz + tz * sgn * (hl - 0.22)
        add_oriented_bar(scene, lx, base_y + 0.23, lz, yaw, 0.085, 0.44, 0.46, "GalvSteelDE")
        add_oriented_bar(scene, lx + nx * 0.19, base_y + 0.62, lz + nz * 0.19, yaw, 0.065, 0.065, 0.80, "GalvSteelDE")
    GLOBAL_PROPS.append((wx, wz, 1.1))
    return True


def add_lean_stop_pylon(scene, wx, wz, yaw=0.0, base_y=None):
    """Compact NVV H-stop pylon (~100 verts, replaces 894-vert detailed prop): foot, pole, H disc, timetable."""
    if not _dry_at(scene, wx, wz, 0.16):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 0.45):
        return False
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    gy = float(sample_ground_y(scene.fsb, wx, wz)) if base_y is None else float(base_y)
    add_world_cyl(scene, wx, wz, gy - 0.08, gy + 0.10, 0.11, "concrete_conc", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.06, gy + 3.42, 0.042, "GalvSteelDE", segs=6, cap_top=True)
    nx_, nz_ = math.cos(yaw), math.sin(yaw)
    # H sign disc plate both sides
    emit_thin_plate(scene, wx, gy + 2.96, wz, nx_, nz_, 0.58, 0.58, "FurnDE_HSign", thick=0.014)
    # timetable casing + readable panel
    add_oriented_bar(scene, wx, gy + 1.52, wz, yaw, 0.065, 0.50, 0.82, "FurnDE_AnthraciteSteel")
    emit_thin_plate(scene, wx, gy + 1.52, wz, nx_, nz_, 0.44, 0.76, "FurnDE_NVV_Timetable", thick=0.036)
    return True


def add_lean_post_box(scene, wx, wz, yaw=0.0):
    """Compact yellow German Briefkasten (~104 verts, replaces 810-vert detailed prop)."""
    if not _dry_at(scene, wx, wz, 0.28):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 0.40):
        return False
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    gy = float(sample_ground_y(scene.fsb, wx, wz))
    add_world_box(scene, wx - 0.09, gy - 0.10, wz - 0.09, wx + 0.09, gy + 0.62, wz + 0.09, "FurnDE_AnthraciteSteel")
    add_world_box(scene, wx - 0.27, gy + 0.60, wz - 0.19, wx + 0.27, gy + 1.24, wz + 0.19, "FurnDE_PostYellow")
    add_world_box(scene, wx - 0.29, gy + 1.24, wz - 0.21, wx + 0.29, gy + 1.32, wz + 0.16, "FurnDE_PostYellow")
    add_world_box(scene, wx - 0.17, gy + 1.15, wz + 0.16, wx + 0.17, gy + 1.23, wz + 0.20, "FurnDE_AnthraciteSteel")
    emit_thin_plate(scene, wx, gy + 0.96, wz, 1.0, 0.0, 0.36, 0.42, "FurnDE_PostHorn", thick=0.276)
    return True


def add_lean_bollard(scene, wx, wz):
    """Compact white/red reflective drop-post (~37 verts, replaces 456-vert detailed prop)."""
    if not _dry_at(scene, wx, wz, 0.14):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 0.35):
        return False
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    gy = float(sample_ground_y(scene.fsb, wx, wz))
    add_world_cyl(scene, wx, wz, gy - 0.10, gy + 0.88, 0.058, "FurnDE_WhiteReflective", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.64, gy + 0.80, 0.061, "FurnDE_RedReflective", segs=6, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 0.34, gy + 0.44, 0.061, "FurnDE_RedReflective", segs=6, cap_top=False)
    return True


def add_bike_rack(scene, wx, wz, yaw_deg, slots=3):
    """Galvanized inverted-U bicycle stand rack (base rail + per-slot hoops)."""
    yaw_rad = math.radians(yaw_deg)
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux
    # footprint validation: dry + building clear
    half_len = 0.33 * slots + 0.15
    for iu in (-1.0, 0.0, 1.0):
        for iv in (-1, 1):
            qx = wx + ux * iu * half_len + vx * iv * 0.36
            qz = wz + uz * iu * half_len + vz * iv * 0.36
            if not _dry_at(scene, qx, qz, 0.04):
                return False
            if not poly_clear_of_buildings(GLOBAL_FPS, qx, qz, 0.22):
                return False
    gy = float(sample_ground_y(scene.fsb, wx, wz))
    if abs(float(sample_ground_y(scene.fsb, wx + ux * 1.0, wz + uz * 1.0)) - gy) > 0.16:
        return False
    length = 0.66 * slots + 0.30
    # low base rail (buried 0.04 m for clean grounding)
    add_oriented_bar(scene, wx, gy + 0.04, wz, yaw_rad, length, 0.10, 0.14, "GalvSteelDE")
    for k in range(slots):
        u_k = (k - (slots - 1) * 0.5) * 0.66
        sx = wx + ux * u_k
        sz = wz + uz * u_k
        # two uprights + arched top bar (inverted U hoop)
        for sgn in (-1.0, 1.0):
            px = sx + vx * sgn * 0.31
            pz = sz + vz * sgn * 0.31
            add_oriented_bar(scene, px, gy + 0.46, pz, yaw_rad, 0.055, 0.055, 0.92, "GalvSteelDE")
        add_oriented_bar(scene, sx, gy + 0.90, sz, yaw_rad + math.pi * 0.5, 0.64, 0.06, 0.06, "GalvSteelDE")
    GLOBAL_PROPS.append((wx, wz, 1.3))
    return True


AD_POSTER_DESIGNS = [
    ("KASSEL", "KULTUR", (132, 30, 36), (238, 226, 204), (250, 246, 236), (196, 52, 44), "sans"),
    ("STAATSTHEATER", "SPIELZEIT", (24, 28, 36), (214, 176, 82), (244, 232, 198), (210, 170, 70), "serif"),
    ("MUSEUM", "NORDHESSEN", (18, 48, 96), (228, 234, 240), (246, 246, 244), (80, 140, 200), "sans"),
    ("DOCUMENTA", "KASSEL 2027", (232, 188, 36), (20, 20, 22), (20, 20, 22), (232, 60, 44), "sans"),
    ("NVV", "KASSEL", (16, 86, 96), (244, 244, 238), (250, 248, 240), (250, 214, 40), "sans"),
    ("SOMMER", "IN KASSEL", (24, 104, 62), (240, 222, 160), (250, 248, 238), (230, 150, 50), "serif"),
    ("KONZERT", "KASSEL", (64, 32, 92), (232, 212, 240), (248, 244, 252), (220, 110, 180), "serif"),
    ("FESTIVAL", "NORDHESSEN", (150, 60, 24), (250, 230, 180), (252, 246, 236), (240, 200, 70), "sans"),
]


def _ad_poster_font(size, serif=False):
    from PIL import ImageFont
    paths = (["/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"]
             if serif else
             ["/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf"])
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def get_ad_poster_key(mb, design_idx, fallback_variant=0):
    """Tall Litfasssaeulen collage poster (96x256, baseline SOF0 JPEG) as a ShopSign_* proc texture."""
    from PIL import Image, ImageDraw
    di = int(design_idx) % len(AD_POSTER_DESIGNS)
    key = f"ShopSign_AdPoster{di:02d}DE"
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    if key in mb._proc_files and os.path.exists(path):
        return key
    t1, t2, bg, band, fg, acc, face = AD_POSTER_DESIGNS[di]
    W, H = 96, 256
    im = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(im)
    # collage layout: top accent block, geometric shapes, title stack, band with secondary text
    dr.rectangle([0, 0, W, 12], fill=acc)
    # large accent disc / bar motif
    dr.ellipse([W - 46, 18, W + 12, 76], fill=acc)
    dr.rectangle([0, 86, 38, 98], fill=acc)
    dr.rectangle([0, 104, 24, 112], fill=band)
    # title lines (auto-fit; centre on true ink bbox so no glyph clips at the poster edge)
    def draw_fit(txt, y0, y1, color, serif=(face == "serif"), max_sz=26):
        sz = max_sz
        while sz > 5:
            f = _ad_poster_font(sz, serif)
            bb = dr.textbbox((0, 0), txt, font=f)
            if (bb[2] - bb[0]) <= W - 14:
                break
            sz -= 1
        f = _ad_poster_font(sz, serif)
        bb = dr.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 - bb[0], y0 + (y1 - y0 - th) // 2 - bb[1]), txt, font=f, fill=color)
    draw_fit(t1, 26, 60, fg, max_sz=22)
    draw_fit(t2, 60, 88, fg, max_sz=19)
    # photo-like collage block (two-tone gradient bars)
    c0 = tuple(int(bg[k] * 0.55 + acc[k] * 0.45) for k in range(3))
    dr.rectangle([8, 124, W - 8, 176], fill=c0)
    dr.rectangle([8, 152, W - 8, 176], fill=tuple(int(c0[k] * 0.62) for k in range(3)))
    dr.rectangle([8, 124, 40, 176], fill=acc)
    # lower colour band with subtitle & date line (short strings so nothing clips at 96 px width)
    dr.rectangle([0, 188, W, H], fill=band)
    draw_fit(t1, 194, 220, bg, max_sz=15)
    dr.rectangle([14, 226, W - 14, 231], fill=acc)
    draw_fit("WWW.KASSEL.DE", 234, 250, bg, max_sz=9)
    # crisp dark printed poster frame border (hides wrap seams between adjacent collage posters)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(18, 18, 20), width=3)
    dr.rectangle([4, 4, W - 5, H - 5], outline=tuple(min(255, c + 26) for c in bg), width=1)
    os.makedirs(mb.cache_dir, exist_ok=True)
    im.save(path, format="JPEG", quality=82, optimize=True, progressive=False)
    mb._proc_files[key] = path
    return key


def add_ad_column(scene, wx, wz, variant=0):
    """Klassische Kasseler Litfasssaeule: granite plinth + green steel drum + 6 poster panels + slate cap."""
    if not _dry_at(scene, wx, wz, 0.80):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, wx, wz, 1.0):
        return False
    gy = float(sample_ground_y(scene.fsb, wx, wz))
    # plinth + drum (Cycle 10: 24-facet shared-vertex smooth cylinder matching the 24-col poster ring)
    add_world_cyl(scene, wx, wz, gy - 0.20, gy + 0.24, 0.80, "KerbSlabGraniteDE", segs=24, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.22, gy + 2.96, 0.66, "ColumnGreenDE", segs=24, cap_top=True)
    # eaves ring + conical slate roof
    add_world_cyl(scene, wx, wz, gy + 2.90, gy + 3.06, 0.84, "roof_slate_de", segs=24, cap_top=False)
    n_roof = 24
    r_roof = 0.82
    apex = scene.to_local(wx, gy + 3.74, wz)
    ring = []
    for k in range(n_roof):
        a = 2.0 * math.pi * k / n_roof
        ring.append(scene.to_local(wx + math.cos(a) * r_roof, gy + 3.04, wz + math.sin(a) * r_roof))
    for k in range(n_roof):
        scene.mesh.add_tri_world(ring[k], ring[(k + 1) % n_roof], apex, "roof_slate_de")
    # finial
    add_world_cyl(scene, wx, wz, gy + 3.70, gy + 4.02, 0.045, "GoldCrossDE", segs=5, cap_top=True)
    # 6 tall collage posters wrapped as a smooth 24-column shared-vertex cylinder (4 facets per poster):
    # vertices are shared around the ring so smooth shading gives genuinely round normals,
    # while each face corner keeps its own poster-local UVs (text reads left-to-right from outside).
    n_pan = 6
    n_sub = 4
    n_col = n_pan * n_sub
    r_pan = 0.676
    pan_h = 1.82
    yc = gy + 1.66
    n_designs = len(AD_POSTER_DESIGNS)
    # slim dark frame rings top & bottom of poster cylinder
    add_world_cyl(scene, wx, wz, gy + 0.68, gy + 0.76, 0.684, "plinth_dark_de", segs=48, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 2.56, gy + 2.64, 0.684, "plinth_dark_de", segs=48, cap_top=False)
    # column angle runs left->right (decreasing angle) around the drum, starting at poster 0 left edge
    a_top = math.pi / float(n_pan)
    col_bot, col_top = [], []
    for j in range(n_col + 1):
        a = a_top - (2.0 * math.pi / float(n_col)) * j
        pxj, pzj = wx + math.cos(a) * r_pan, wz + math.sin(a) * r_pan
        col_bot.append(scene.mesh.add_vert(*scene.to_local(pxj, yc - pan_h * 0.5, pzj)))
        col_top.append(scene.mesh.add_vert(*scene.to_local(pxj, yc + pan_h * 0.5, pzj)))
    poster_keys = [get_ad_poster_key(scene.mat_bank, (k * 3 + variant) % n_designs, fallback_variant=variant)
                   for k in range(n_pan)]
    for j in range(n_col):
        k_pan = j // n_sub
        sq = j % n_sub
        a_left = a_top - (2.0 * math.pi / float(n_col)) * j
        a_right = a_top - (2.0 * math.pi / float(n_col)) * (j + 1)
        a_mid = 0.5 * (a_left + a_right)
        # outward local normal at a_mid: world (cos a, 0, sin a) -> local (cos a, -sin a, 0)
        onx, ony = math.cos(a_mid), -math.sin(a_mid)
        vl = scene.mesh.verts[col_bot[j]]; vr = scene.mesh.verts[col_bot[j + 1]]
        tr = scene.mesh.verts[col_top[j + 1]]; tl = scene.mesh.verts[col_top[j]]
        e1 = (vr[0] - vl[0], vr[1] - vl[1], vr[2] - vl[2])
        e2 = (tl[0] - vl[0], tl[1] - vl[1], tl[2] - vl[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        u0_sub, u1_sub = sq / float(n_sub), (sq + 1) / float(n_sub)
        if fnx * onx + fny * ony >= 0.0:
            idxs = (col_bot[j], col_bot[j + 1], col_top[j + 1], col_top[j])
            uvs = [(u0_sub, 0.0), (u1_sub, 0.0), (u1_sub, 1.0), (u0_sub, 1.0)]
        else:
            idxs = (col_bot[j], col_top[j], col_top[j + 1], col_bot[j + 1])
            uvs = [(u0_sub, 0.0), (u0_sub, 1.0), (u1_sub, 1.0), (u1_sub, 0.0)]
        scene.mesh.add_face(idxs, poster_keys[k_pan], uvs=uvs, smooth=True)
    # 6 slim dark vertical corner ribs: each rib hugs the 24-facet poster prism as two half-strips
    # lying on the adjacent facet planes and mitered at the ridge -> zero chord divergence.
    step_c = 2.0 * math.pi / float(n_col)
    rib_w = 0.032
    rib_off = 0.009
    for k in range(n_pan):
        a_div = a_top - (2.0 * math.pi / float(n_pan)) * k
        pvx, pvz = wx + math.cos(a_div) * r_pan, wz + math.sin(a_div) * r_pan
        for sgn in (-1.0, 1.0):
            a_nb = a_div + sgn * step_c
            nb_x, nb_z = wx + math.cos(a_nb) * r_pan, wz + math.sin(a_nb) * r_pan
            ux_r, uz_r = nb_x - pvx, nb_z - pvz
            Lu = math.hypot(ux_r, uz_r) or 1.0
            ux_r, uz_r = ux_r / Lu, uz_r / Lu
            a_mid = a_div + sgn * step_c * 0.5
            nx_f, nz_f = math.cos(a_mid), math.sin(a_mid)
            rcx = pvx + ux_r * (rib_w * 0.5) + nx_f * rib_off
            rcz = pvz + uz_r * (rib_w * 0.5) + nz_f * rib_off
            add_oriented_bar(scene, rcx, yc, rcz, math.atan2(uz_r, ux_r),
                             rib_w + 0.006, 0.020, pan_h + 0.02, "plinth_dark_de")
    GLOBAL_PROPS.append((wx, wz, 1.2))
    return True


def build_crosswalks(scene, st: BlockState):
    n_bars = 0
    n_cross = 0
    for (cx, cz) in ZEBRA_SPOTS.get(st.key, []):
        b = _nearest_road_tangent(cx, cz)
        if not b:
            continue
        d, tx, tz = b
        if d > 12.0:
            continue
        bars = emit_rm_zebra(scene, cx, cz, tx, tz, width=3.2, maxhalf=8.0)
        if bars > 0:
            n_bars += bars
            n_cross += 1
    return n_cross, n_bars


def _rect_clear_fps(scene, x, z, yaw_rad, L, D, pad=0.10, bld_margin=0.30):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    for iu in range(6):
        lx = -L * 0.5 + L * iu / 5.0
        for iv in range(4):
            ly = -D * 0.5 + D * iv / 3.0
            dx = lx * ca - ly * sa
            dz = -(lx * sa + ly * ca)
            px, pz = x + dx, z + dz
            if _covers_asphalt(scene, px, pz, pad=pad):
                return False
            if pad > 0.0:
                for a in range(4):
                    ang = a * math.pi * 0.5
                    if is_asphalt(scene.fsb, px + 0.12 * math.cos(ang), pz + 0.12 * math.sin(ang)):
                        return False
            if not poly_clear_of_buildings(GLOBAL_FPS, px, pz, bld_margin):
                return False
    return True


def place_parked_cars(scene, st: BlockState):
    n_cars = 0
    car_cap = 6 if st.key == "ks027_s2_familia" else 12
    for ci, (x, z, yaw_deg, style) in enumerate(CAR_SPOTS.get(st.key, [])):
        if n_cars >= car_cap:
            break
        yaw_rad = math.radians(yaw_deg)
        if not _rect_clear_fps(scene, x, z, yaw_rad, 4.95, 2.30, pad=0.10, bld_margin=0.32):
            continue
        # avoid overlapping sidewalks / platforms / props
        ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
        ok = True
        for iu in (-2, 0, 2):
            for iv in (-1, 0, 1):
                dx = iu * 1.1 * ca - iv * 0.95 * sa
                dz = -(iu * 1.1 * sa + iv * 0.95 * ca)
                px, pz = x + dx, z + dz
                if any(_dist_polyline(px, pz, pts) < w + 0.65 for pts, w in GLOBAL_SW_LINES):
                    ok = False
                    break
                if any(_dist_polyline(px, pz, pts) < w + 0.55 for pts, w in GLOBAL_PLAT_LINES):
                    ok = False
                    break
                if any(math.hypot(px - qx, pz - qz) < 1.35 for qx, qz, _r in GLOBAL_PROPS):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if any(math.hypot(x - cx, z - cz) < 6.0 for cx, cz, _y in GLOBAL_CARS):
            continue
        gy = []
        for u in (-1.6, 0.0, 1.6):
            for v in (-0.7, 0.0, 0.7):
                gy.append(float(scene.fsb.hgt_at(x + u * ca - v * sa, z - (u * sa + v * ca))))
        if max(gy) - min(gy) > 0.065:
            continue
        try:
            scene.add_parked_car((x, z), yaw_deg, style=style,
                                 color=CAR_COLORS[(ci + len(st.tag)) % len(CAR_COLORS)],
                                 base_y_override=None)
            GLOBAL_CARS.append((x, z, yaw_deg))
            GLOBAL_PROPS.append((x, z, 2.4))
            n_cars += 1
        except Exception as e:
            print(f"  [{st.key}] car warn: {e}", flush=True)
    return n_cars


def load_stop_data():
    if not os.path.exists(FSB_JSON):
        return []
    try:
        raw = json.load(open(FSB_JSON, "r", encoding="utf-8"))
        return raw.get("stops", {}).get("places", []) or []
    except Exception:
        return []


CATENARY_MASTS = [
    ("M0", 5682.10, -6964.22, 5680.50, -6955.16),
    ("M1", 5702.00, -6942.51, 5703.54, -6951.07),
    ("M2", 5726.00, -6938.26, 5727.46, -6946.84),
    ("M3", 5749.69, -6933.72, 5751.23, -6942.79),
    ("M4", 5774.53, -6935.99, 5775.00, -6938.75),
    ("M5", 5797.12, -6925.04, 5798.76, -6934.70),
    ("M6", 5820.99, -6921.58, 5822.53, -6930.65),
    ("M7", 5843.97, -6918.21, 5845.38, -6926.80),
    ("M8", 5867.04, -6913.64, 5868.46, -6923.34),
    ("M9", 5890.94, -6910.41, 5892.26, -6920.12),
    ("M10", 5914.82, -6907.78, 5916.06, -6916.90),
    ("M11", 5939.15, -6904.06, 5940.30, -6913.79),
    ("M12", 5963.60, -6906.33, 5964.34, -6909.34),
    ("M13", 5986.55, -6901.69, 5987.06, -6903.83),
    ("M14", 6007.06, -6891.80, 6009.04, -6897.04),
    ("M15", 6028.15, -6881.79, 6030.81, -6887.17),
    ("M16", 6049.33, -6873.37, 6050.54, -6875.20),
    ("M17", 5669.25, -6947.05, 5670.08, -6951.57),
    ("M18", 5693.18, -6944.22, 5693.74, -6947.26),
    ("M19", 5719.54, -6954.76, 5717.39, -6942.96),
    ("M20", 5739.71, -6935.72, 5740.27, -6938.77),
    ("M21", 5766.19, -6945.51, 5764.24, -6934.48),
    ("M22", 5788.49, -6933.65, 5787.90, -6930.31),
    ("M23", 5813.26, -6935.78, 5811.55, -6926.13),
    ("M24", 5836.91, -6931.61, 5835.21, -6921.95),
    ("M25", 5857.49, -6913.08, 5858.29, -6918.22),
    ("M26", 5882.30, -6924.20, 5881.15, -6915.07),
    ("M27", 5906.22, -6921.20, 5905.07, -6912.07),
    ("M28", 5930.13, -6918.19, 5928.99, -6909.06),
    ("M29", 5953.15, -6915.99, 5952.05, -6906.25),
    ("M30", 5975.61, -6905.51, 5975.22, -6903.34),
    ("M31", 6001.45, -6902.53, 6000.04, -6897.52),
    ("M32", 6023.74, -6893.96, 6021.37, -6888.89),
    ("M33", 6044.97, -6881.66, 6042.11, -6877.31),
    ("M34", 6056.64, -6871.08, 6056.10, -6868.95),
    ("M35", 6066.18, -6877.26, 6064.15, -6867.06),
    ("M36", 6073.43, -6876.22, 6073.62, -6869.82),
    ("M37", 6070.94, -6849.63, 6075.09, -6852.77),
]

CATENARY_SPANS = [
    ("M0", "M1"),
    ("M1", "M2"),
    ("M2", "M3"),
    ("M3", "M4"),
    ("M4", "M5"),
    ("M5", "M6"),
    ("M6", "M7"),
    ("M7", "M8"),
    ("M8", "M9"),
    ("M9", "M10"),
    ("M10", "M11"),
    ("M11", "M12"),
    ("M12", "M13"),
    ("M13", "M14"),
    ("M14", "M15"),
    ("M15", "M16"),
    ("M17", "M18"),
    ("M18", "M19"),
    ("M19", "M20"),
    ("M20", "M21"),
    ("M21", "M22"),
    ("M22", "M23"),
    ("M23", "M24"),
    ("M24", "M25"),
    ("M25", "M26"),
    ("M26", "M27"),
    ("M27", "M28"),
    ("M28", "M29"),
    ("M29", "M30"),
    ("M30", "M31"),
    ("M31", "M32"),
    ("M32", "M33"),
    ("M37", "M36"),
    ("M36", "M35"),
    ("M35", "M34"),
    ("M16", "M34"),
    ("M33", "M34"),
]

CATENARY_CROSS_TIES = [
    ("M0", "M17"),
    ("M1", "M18"),
    ("M2", "M19"),
    ("M3", "M20"),
    ("M4", "M21"),
    ("M5", "M22"),
    ("M6", "M23"),
    ("M7", "M24"),
    ("M8", "M25"),
    ("M9", "M26"),
    ("M10", "M27"),
    ("M11", "M28"),
    ("M12", "M30"),
    ("M13", "M30"),
    ("M14", "M31"),
    ("M15", "M32"),
    ("M16", "M33"),
]


CATENARY_MAST_BY_ID = {m[0]: m for m in CATENARY_MASTS}


def add_catenary_system(scene, domain, fps, tram_lines, corner_pts):
    """Cycle 6 continuous tram catenary: 36 dry-verified masts along both Karthaeuserstrasse tracks,
    contact + messenger wires with droppers, brighter/thicker span crossties between twin-track masts.
    Geometry is scheduled globally and split across the 4 northern blocks by domain/midpoint so
    wires & cross-portals connect seamlessly across block seams."""
    f = scene.fsb
    f_x0, f_x1, f_z0, f_z1 = domain
    placed = []
    for mid, mx, mz, tx, tz in CATENARY_MASTS:
        if not (f_x0 + 0.65 <= mx <= f_x1 - 0.65 and f_z0 + 0.65 <= mz <= f_z1 - 0.65):
            continue
        # exact cylinder-vertex asphalt clearance (base r=0.22, pole r=0.085, segs=8)
        _bad = False
        for _rr in (0.085, 0.22):
            for _i in range(8):
                _a = 2.0 * math.pi * _i / 8.0
                _qx, _qz = mx + _rr * math.cos(_a), mz - _rr * math.sin(_a)
                try:
                    if any(_m == 0 for _m, _y, _t in f.hits_at(_qx, _qz)):
                        _bad = True
                        break
                except Exception:
                    if is_asphalt(f, _qx, _qz):
                        _bad = True
                        break
            if _bad:
                break
        if _bad:
            continue
        gy = float(sample_ground_y(f, mx, mz))
        road_tr = float(sample_ground_y(f, tx, tz))
        arm_y = max(gy + 6.25, road_tr + 5.75)
        # concrete caisson base + galvanized pole
        add_world_cyl(scene, mx, mz, gy - 0.35, gy + 0.42, 0.22, "concrete_conc", segs=8, cap_top=True)
        add_world_cyl(scene, mx, mz, gy + 0.30, arm_y + 0.45, 0.085, "GalvSteelDE", segs=8, cap_top=True)
        dx_a, dz_a = tx - mx, tz - mz
        La = math.hypot(dx_a, dz_a) or 1.0
        yaw_a = math.atan2(dz_a, dx_a)
        add_oriented_bar(scene, mx + dx_a * 0.5, arm_y + 0.15, mz + dz_a * 0.5, yaw_a, La, 0.09, 0.09, "GalvSteelDE")
        # dropper / insulator stack below arm tip
        add_world_cyl(scene, tx, tz, arm_y - 0.42, arm_y + 0.16, 0.055, "plinth_dark_de", segs=6, cap_top=True)
        placed.append((tx, arm_y - 0.35, tz))
        GLOBAL_PROPS.append((mx, mz, 0.9))

    def _quad(pts_w):
        scene.mesh.add_quad_auto_uv(*[scene.to_local(*p) for p in pts_w], "CatenaryWireDE")

    def span_wire(pa, pb, hw=0.14):
        """Cross-span crosstie: twin perpendicular ribbons (vertical + horizontal) for 3D legibility."""
        dx, dz = pb[0] - pa[0], pb[2] - pa[2]
        Lw = math.hypot(dx, dz)
        if Lw < 1.5 or Lw > 20.0:
            return
        nx_, nz_ = -dz / Lw, dx / Lw
        hv = hw
        hh = hw * 0.62
        # vertical ribbon (spanning along the tie)
        _quad(((pa[0], pa[1] - hv, pa[2]), (pb[0], pb[1] - hv, pb[2]),
               (pb[0], pb[1] + hv, pb[2]), (pa[0], pa[1] + hv, pa[2])))
        # horizontal ribbon across the tie axis
        _quad(((pa[0] - nx_ * hh, pa[1], pa[2] - nz_ * hh), (pb[0] - nx_ * hh, pb[1], pb[2] - nz_ * hh),
               (pb[0] + nx_ * hh, pb[1], pb[2] + nz_ * hh), (pa[0] + nx_ * hh, pa[1], pa[2] + nz_ * hh)))

    def draw_track_span(a_tip, b_tip):
        ax_, ay_, az_ = a_tip
        bx_, by_, bz_ = b_tip
        Lw = math.hypot(bx_ - ax_, bz_ - az_)
        if Lw < 2.0 or Lw > 65.0:
            return
        ux_w, uz_w = (bx_ - ax_) / Lw, (bz_ - az_) / Lw
        nx_w, nz_w = -uz_w, ux_w
        nseg = max(2, int(round(Lw / 6.0)))
        prev = None
        prev_m = None
        for k in range(nseg + 1):
            t = k / float(nseg)
            wx = ax_ + (bx_ - ax_) * t
            wz = az_ + (bz_ - az_) * t
            wy = ay_ + (by_ - ay_) * t - 0.16 * math.sin(math.pi * t)
            cur = (wx, wy, wz)
            my = wy + 0.44 - 0.10 * math.sin(math.pi * t)
            cur_m = (wx, my, wz)
            if prev is not None:
                px0, py0, pz0 = prev
                hw_v, hw_h = 0.150, 0.105
                # contact wire: vertical double-sided ribbon + horizontal cross ribbon
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(px0, py0 - hw_v, pz0), scene.to_local(cur[0], cur[1] - hw_v, cur[2]),
                    scene.to_local(cur[0], cur[1] + hw_v, cur[2]), scene.to_local(px0, py0 + hw_v, pz0),
                    "CatenaryWireDE")
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(px0 - nx_w * hw_h, py0, pz0 - nz_w * hw_h),
                    scene.to_local(cur[0] - nx_w * hw_h, cur[1], cur[2] - nz_w * hw_h),
                    scene.to_local(cur[0] + nx_w * hw_h, cur[1], cur[2] + nz_w * hw_h),
                    scene.to_local(px0 + nx_w * hw_h, py0, pz0 + nz_w * hw_h), "CatenaryWireDE")
            if prev_m is not None:
                mx0, my0, mz0 = prev_m
                # messenger cable ribbon
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(mx0, my0 - 0.072, mz0), scene.to_local(cur_m[0], cur_m[1] - 0.072, cur_m[2]),
                    scene.to_local(cur_m[0], cur_m[1] + 0.072, cur_m[2]), scene.to_local(mx0, my0 + 0.072, mz0),
                    "CatenaryWireDE")
                # dropper linking messenger to contact at interior nodes
                if 0 < k < nseg:
                    scene.mesh.add_quad_auto_uv(
                        scene.to_local(wx - nx_w * 0.050, wy, wz - nz_w * 0.050),
                        scene.to_local(wx + nx_w * 0.050, wy, wz + nz_w * 0.050),
                        scene.to_local(wx + nx_w * 0.050, my, wz + nz_w * 0.050),
                        scene.to_local(wx - nx_w * 0.050, my, wz - nz_w * 0.050), "CatenaryWireDE")
            prev = cur
            prev_m = cur_m

    def _mast_tip(mid):
        rec = CATENARY_MAST_BY_ID[mid]
        mx, mz, tx, tz = rec[1], rec[2], rec[3], rec[4]
        gy = float(sample_ground_y(f, mx, mz))
        road_tr = float(sample_ground_y(f, tx, tz))
        arm_y = max(gy + 6.25, road_tr + 5.75)
        return (tx, arm_y - 0.35, tz)

    # 1) Track contact/messenger spans assigned to the block containing their midpoint
    n_spans = 0
    for ida, idb in CATENARY_SPANS:
        ta = _mast_tip(ida)
        tb = _mast_tip(idb)
        cx_ = 0.5 * (ta[0] + tb[0])
        cz_ = 0.5 * (ta[2] + tb[2])
        if f_x0 <= cx_ <= f_x1 and f_z0 <= cz_ <= f_z1:
            draw_track_span(ta, tb)
            n_spans += 1
    def _mast_base_top(mid):
        rec = CATENARY_MAST_BY_ID[mid]
        mx, mz, tx, tz = rec[1], rec[2], rec[3], rec[4]
        gy = float(sample_ground_y(f, mx, mz))
        road_tr = float(sample_ground_y(f, tx, tz))
        arm_y = max(gy + 6.25, road_tr + 5.75)
        return (mx, arm_y + 0.45, mz)

    # 2) Twin-track portal gantries: solid steel crossarm beam between opposite mast poles
    #    + bowed cross-span tie wires and vertical hanger rods down to the track contact wires.
    n_cross = 0
    for ida, idb in CATENARY_CROSS_TIES:
        ta = _mast_tip(ida)
        tb = _mast_tip(idb)
        cx_ = 0.5 * (ta[0] + tb[0])
        cz_ = 0.5 * (ta[2] + tb[2])
        if f_x0 <= cx_ <= f_x1 and f_z0 <= cz_ <= f_z1:
            # bold solid portal crossarm beam spanning between the two mast heads (road clearance >= 6.0 m)
            ba = _mast_base_top(ida)
            bb = _mast_base_top(idb)
            bdx, bdz = bb[0] - ba[0], bb[2] - ba[2]
            bL = math.hypot(bdx, bdz)
            if 3.0 <= bL <= 24.0:
                b_yaw = math.atan2(bdz, bdx)
                b_mx = 0.5 * (ba[0] + bb[0])
                b_mz = 0.5 * (ba[2] + bb[2])
                # Cycle 9: 0.40 m deep x 0.24 m wide bright steel girder sitting on the mast heads
                # (bottom stays at arm_y + 0.43, same contact with bow apex & knee braces) so portals
                # read boldly even at full-frame 45-deg overview scale.
                b_y = 0.5 * (ba[1] + bb[1]) + 0.18
                add_oriented_bar(scene, b_mx, b_y, b_mz, b_yaw, bL + 0.40, 0.24, 0.40, "PortalSteelDE")
                # slim lower stiffening flange + gusset cheeks under each mast connection
                add_oriented_bar(scene, b_mx, b_y - 0.25, b_mz, b_yaw, max(1.2, bL - 0.90), 0.30, 0.10, "PortalSteelDE")
                # Cycle 10: solid junction gusset collars at both mast heads (boxed node plates wrapping
                # the mast head / crossarm intersection) + thicker diagonal knee braces
                for (bmx, bmy, bmz) in ((ba[0], ba[1], ba[2]), (bb[0], bb[1], bb[2])):
                    sgn_k = 1.0 if (bmx - b_mx) * bdx + (bmz - b_mz) * bdz >= 0.0 else -1.0
                    gx = bmx - sgn_k * math.cos(b_yaw) * 0.18
                    gz = bmz - sgn_k * math.sin(b_yaw) * 0.18
                    add_oriented_bar(scene, gx, b_y - 0.12, gz, b_yaw, 0.58, 0.36, 0.46, "PortalSteelDE")
                    gx2 = bmx - sgn_k * math.cos(b_yaw) * 0.78
                    gz2 = bmz - sgn_k * math.sin(b_yaw) * 0.78
                    add_oriented_bar(scene, gx2, bmy - 0.14, gz2, b_yaw, 0.16, 0.30, 0.34, "PortalSteelDE")
                    kx = bmx - sgn_k * math.cos(b_yaw) * 0.62
                    kz = bmz - sgn_k * math.sin(b_yaw) * 0.62
                    kdx, kdz = bmx - kx, bmz - kz
                    kL = math.hypot(kdx, kdz) or 1.0
                    add_oriented_bar(scene, 0.5 * (kx + bmx), bmy - 0.42, 0.5 * (kz + bmz),
                                     math.atan2(kdz, kdx), kL, 0.17, 0.20, "PortalSteelDE")
            # bowed portal cross-span wire linking opposite mast arm tips (slight 0.22 m rise at mid-span)
            mx_ = 0.5 * (ta[0] + tb[0])
            mz_ = 0.5 * (ta[2] + tb[2])
            top_y_ = max(ta[1], tb[1]) + 0.62
            span_wire((ta[0], ta[1] + 0.42, ta[2]), (mx_, top_y_, mz_), hw=0.165)
            span_wire((mx_, top_y_, mz_), (tb[0], tb[1] + 0.42, tb[2]), hw=0.165)
            # twin vertical hanger rods from portal bow apex to track contact wires
            span_wire((mx_ - 2.9, top_y_, mz_ - 2.9), (mx_ - 2.9, ta[1] - 0.30, mz_ - 2.9), hw=0.075)
            span_wire((mx_ + 2.9, top_y_, mz_ + 2.9), (mx_ + 2.9, ta[1] - 0.30, mz_ + 2.9), hw=0.075)
            n_cross += 1
    return len(placed)


def _clear_circle(scene, x, z, r):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return False
    for rr in (0.55 * r, r):
        for i in range(12):
            a = 2.0 * math.pi * i / 12.0
            if is_asphalt(f, x + rr * math.cos(a), z + rr * math.sin(a)):
                return False
    return True


def _rect_clear(scene, x, z, yaw, L, D, pad=0.20):
    ca, sa = math.cos(yaw), math.sin(yaw)
    nu = max(2, int(L / 0.55)) + 1
    nv = max(2, int(D / 0.45)) + 1
    for iu in range(nu):
        u = -L * 0.5 + L * iu / (nu - 1.0)
        for iv in range(nv):
            v = -D * 0.5 + D * iv / (nv - 1.0)
            wx = x + u * ca - v * sa
            wz = z + u * sa + v * ca
            if is_asphalt(scene.fsb, wx, wz):
                return False
            if pad > 0:
                for a in range(4):
                    ang = a * math.pi * 0.5
                    if is_asphalt(scene.fsb, wx + pad * math.cos(ang), wz + pad * math.sin(ang)):
                        return False
    return True


def find_clear_spot(scene, domain, fps, cx, cz, radius=0.7, max_r=24.0, bld_margin=1.1, step=0.7):
    f_x0, f_x1, f_z0, f_z1 = domain
    for r in [i * step for i in range(0, int(max_r / step) + 1)]:
        n_ang = 1 if r == 0 else max(8, int(2.0 * math.pi * r / 1.1))
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            x = cx + r * math.cos(ang)
            z = cz + r * math.sin(ang)
            if not (f_x0 + 1.8 <= x <= f_x1 - 1.8 and f_z0 + 1.8 <= z <= f_z1 - 1.8):
                continue
            if not _clear_circle(scene, x, z, radius):
                continue
            if not poly_clear_of_buildings(fps, x, z, bld_margin):
                continue
            return (x, z)
    return None


def find_clear_shelter(scene, domain, fps, cx, cz, max_r=28.0):
    f_x0, f_x1, f_z0, f_z1 = domain
    for r in [i * 1.2 for i in range(0, int(max_r / 1.2) + 1)]:
        n_ang = 1 if r == 0 else max(8, int(2.0 * math.pi * r / 2.2))
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            x = cx + r * math.cos(ang)
            z = cz + r * math.sin(ang)
            if not (f_x0 + 3.4 <= x <= f_x1 - 3.4 and f_z0 + 2.4 <= z <= f_z1 - 2.4):
                continue
            if not poly_clear_of_buildings(fps, x, z, 2.6):
                continue
            for yaw in (0.0, 0.35, 0.8, 1.25, 1.57, 1.9, 2.3, 2.8, 3.14, -0.4, -0.8, -1.2, -1.6):
                if _rect_clear(scene, x, z, yaw, 5.3, 1.65, pad=0.22):
                    return (x, z, yaw)
    return None


def add_lamp_point(scene, domain, fps, x, z, height=7.8):
    f_x0, f_x1, f_z0, f_z1 = domain
    if not (f_x0 + 1.5 <= x <= f_x1 - 1.5 and f_z0 + 1.5 <= z <= f_z1 - 1.5):
        return False
    if not _clear_circle(scene, x, z, 0.75):
        return False
    if not poly_clear_of_buildings(fps, x, z, 1.0):
        return False
    if any(math.hypot(x - lx, z - lz) < 12.0 for lx, lz in GLOBAL_LAMPS):
        return False
    try:
        n = scene.add_lamp_row([(x, z)], spacing=50.0, style="de_galv_led", min_dedup_m=11.5, height=height)
        if n:
            GLOBAL_LAMPS.append((x, z))
            return True
    except Exception:
        pass
    return False


def add_organic_hedge(scene, pts_xz, height=1.08, width=0.86, seed=42):
    """Grounded organic alpha-MASK foliage ribbon: buried dark foliage box + 1 double-sided leaf card/sample."""
    if len(pts_xz) < 2:
        return 0
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 0.62)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    # share buried dark foliage core boxes across 3 samples (8 verts each, buried <= 0)
    for k, (wx, wz) in enumerate(samples):
        gy = float(sample_ground_y(scene.fsb, wx, wz))
        if k % 3 == 0:
            nx_, nz_ = samples[min(len(samples) - 1, k + 2)]
            mx, mz = 0.5 * (wx + nx_), 0.5 * (wz + nz_)
            hx = max(width * 0.40, abs(nx_ - wx) * 0.58 + width * 0.22)
            hz = max(width * 0.40, abs(nz_ - wz) * 0.58 + width * 0.22)
            add_world_box(scene, mx - hx, gy - 0.48, mz - hz, mx + hx, gy + height * 0.58, mz + hz,
                          "BotanicalLeafDarkDE")
        ang = rng.uniform(0, math.pi)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        hw = width * rng.uniform(0.62, 0.78)
        ht_bot = gy - 0.24
        ht_top = gy + height * rng.uniform(0.92, 1.08)
        cx_ = wx + rng.uniform(-0.05, 0.05)
        cz_ = wz + rng.uniform(-0.05, 0.05)
        p0 = scene.to_local(cx_ - dx_ * hw, ht_bot, cz_ - dz_ * hw)
        p1 = scene.to_local(cx_ + dx_ * hw, ht_bot, cz_ + dz_ * hw)
        p2 = scene.to_local(cx_ + dx_ * hw * 0.90, ht_top, cz_ + dz_ * hw * 0.90)
        p3 = scene.to_local(cx_ - dx_ * hw * 0.90, ht_top, cz_ - dz_ * hw * 0.90)
        idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return len(samples)


def _hedge_clear(scene, x, z):
    if not _clear_circle(scene, x, z, 0.98):
        return False
    if not poly_clear_of_buildings(GLOBAL_FPS, x, z, 0.98):
        return False
    if any(_dist_polyline(x, z, pts) < w + 0.72 for pts, w in GLOBAL_SW_LINES):
        return False
    if any(_dist_polyline(x, z, pts) < w + 0.60 for pts, w in GLOBAL_PLAT_LINES):
        return False
    if any(math.hypot(x - px, z - pz) < 1.3 for px, pz, _r in GLOBAL_PROPS):
        return False
    return True


def find_hedge_polylines(scene, domain, fps, max_hedges=3, target_len=10.0):
    """Search deterministic grid for dry, building-free straight strips 7-12 m long."""
    f_x0, f_x1, f_z0, f_z1 = domain
    found = []
    dirs = [(1.0, 0.0), (0.0, 1.0), (0.707, 0.707), (0.707, -0.707), (-0.707, 0.707), (-0.707, -0.707)]
    step = 4.0
    z = f_z0 + 3.5
    while z < f_z1 - 3.5 and len(found) < max_hedges:
        x = f_x0 + 3.5
        while x < f_x1 - 3.5 and len(found) < max_hedges:
            if any(math.hypot(x - hx, z - hz) < 8.5 for hx, hz in found):
                x += step
                continue
            for dx, dz in dirs:
                ok = True
                length = 0.0
                for k in range(0, int(target_len / 0.62) + 1):
                    nx_ = x + dx * k * 0.62
                    nz_ = z + dz * k * 0.62
                    if not (f_x0 + 2.2 <= nx_ <= f_x1 - 2.2 and f_z0 + 2.2 <= nz_ <= f_z1 - 2.2):
                        ok = False
                        break
                    if not _hedge_clear(scene, nx_, nz_):
                        ok = False
                        break
                    if k > 0:
                        length += 0.62
                if ok and length >= 7.2:
                    pts = [(x + dx * k * 0.62, z + dz * k * 0.62) for k in range(0, int(length / 0.62) + 1)]
                    found.append((x, z))
                    yield pts, length
                    break
            x += step
        z += step


def place_stop_streetscape(scene, st: BlockState, stop_places, block_tag):
    """NVV/KVG stop street furniture for the stops owned by this block (platform decks built separately)."""
    f_x0, f_x1, f_z0, f_z1 = st.domain
    n_made = 0
    for sp in stop_places:
        sx, sz = float(sp.get("x", 0.0)), float(sp.get("z", 0.0))
        if not (f_x0 + 2.0 <= sx <= f_x1 - 2.0 and f_z0 + 2.0 <= sz <= f_z1 - 2.0):
            continue
        nm = sp.get("name", "")
        spot = find_clear_spot(scene, st.domain, st.fps, sx, sz, radius=0.68, max_r=22.0, bld_margin=1.2)
        if spot:
            try:
                if block_tag == "n2":
                    # hero Karthaeuserstrasse stop keeps the fully detailed NVV pylon
                    furniture_de.add_nvv_stop_pylon(scene, spot, yaw=0.0)
                else:
                    add_lean_stop_pylon(scene, spot[0], spot[1], yaw=0.0)
                GLOBAL_PROPS.append((spot[0], spot[1], 0.8))
                bspot = find_clear_spot(scene, st.domain, st.fps, sx + 3.2, sz + 1.0, radius=1.05, max_r=18.0, bld_margin=1.3)
                if bspot:
                    gy_b = float(sample_ground_y(scene.fsb, bspot[0], bspot[1])) - 0.03
                    if add_simple_bench(scene, bspot[0], bspot[1], 0.0, gy_b, 1.0, 0.0, 0.0, 1.0, length=1.8):
                        GLOBAL_PROPS.append((bspot[0], bspot[1], 1.4))
                shel = find_clear_shelter(scene, st.domain, st.fps, sx + 1.0, sz - 1.0)
                if shel:
                    scene.add_bus_shelter((shel[0], shel[1]), yaw=shel[2], bays=2, style="de_glass_dark")
                    GLOBAL_PROPS.append((shel[0], shel[1], 3.6))
                sspot = find_clear_spot(scene, st.domain, st.fps, sx - 2.2, sz + 1.5, radius=0.45, max_r=16.0, bld_margin=1.0)
                if sspot:
                    scene.add_stvo_sign(sspot, yaw=0.0, code="H", height=2.2)
                n_made += 1
            except Exception as e:
                print(f"  [{st.key}] stop prop warn {nm}: {e}", flush=True)
    return n_made


def add_furniture_and_hedges(scene, st: BlockState, layout):
    tag = st.tag
    legacy_map = {
        "n1": "nw", "n2": "nw", "n3": "n", "n4": "ne",
        "s1": "sw", "s2": "se", "s3": "se", "s4": "se",
    }
    d = layout.get("props", {}).get(legacy_map.get(tag, "nw"), {}) if layout else {}
    # post box: only in shop-heavy northern blocks
    if tag in ("n2", "n4", "s2"):
        p = d.get("post")
        if p:
            spot = find_clear_spot(scene, st.domain, st.fps, float(p[0]), float(p[1]), radius=0.50, max_r=14.0, bld_margin=1.1)
            if spot and _dry_at(scene, spot[0], spot[1], 0.45) and not any(_dist_polyline(spot[0], spot[1], pts) < w + 0.5 for pts, w in GLOBAL_SW_LINES):
                try:
                    if add_lean_post_box(scene, spot[0], spot[1], yaw=0.0):
                        GLOBAL_PROPS.append((spot[0], spot[1], 0.7))
                except Exception:
                    pass
    # hex planters: 2 per block at legacy positions + 1-2 dynamic extra courtyard/plaza planters
    n_planters = 0
    for p in (list(d.get("planters", []) or []) + list(d.get("extra_planters", []) or []))[:2]:
        spot = find_clear_spot(scene, st.domain, st.fps, float(p[0]), float(p[1]), radius=0.95, max_r=12.0, bld_margin=1.2)
        if spot and _dry_at(scene, spot[0], spot[1], 0.70) and not any(_dist_polyline(spot[0], spot[1], pts) < w + 0.7 for pts, w in GLOBAL_SW_LINES) and not any(_dist_polyline(spot[0], spot[1], pts) < w + 0.7 for pts, w in GLOBAL_PLAT_LINES):
            try:
                furniture_de.add_hex_concrete_planter(scene, spot, with_shrub=True, seed=int(abs(spot[0] * 7 + spot[1] * 3)))
                GLOBAL_PROPS.append((spot[0], spot[1], 1.1))
                n_planters += 1
            except Exception:
                pass
    extra_pl_cands = {
        "n1": [(5678.0, -7008.0), (5640.0, -6992.0), (5658.4, -6964.0), (5668.0, -6970.4)],
        "n2": [(5742.0, -6966.0), (5782.0, -7005.0), (5768.1, -6967.2), (5752.1, -6951.2)],
        "n3": [(5862.0, -6952.0), (5898.0, -6944.0), (5871.8, -6957.6), (5897.4, -6980.0)],
        "n4": [(6018.0, -6942.0), (6004.0, -6972.0), (6039.1, -6948.0), (6016.7, -6964.0)],
        "s1": [(5704.0, -7169.0), (5712.0, -7216.0), (5703.2, -7173.6), (5690.4, -7199.2)],
        "s2": [(5872.0, -7166.0), (5850.0, -7238.0), (5852.1, -7183.2), (5845.7, -7192.8)],
        "s3": [(5942.0, -7157.0), (5946.0, -7184.0), (5959.2, -7176.8), (5946.4, -7176.8)],
        "s4": [(6034.0, -7188.0), (6030.0, -7160.0), (6041.0, -7167.2), (6053.8, -7167.2)],
    }
    n_xpl = 0
    xpl_cap = 4 if tag == "s4" else 3
    for (ex, ez) in extra_pl_cands.get(tag, []):
        if n_xpl >= xpl_cap:
            break
        spot = find_clear_spot(scene, st.domain, st.fps, ex, ez, radius=0.95, max_r=10.0, bld_margin=1.1)
        if not spot or not _dry_at(scene, spot[0], spot[1], 0.70):
            continue
        if any(_dist_polyline(spot[0], spot[1], pts) < w + 0.65 for pts, w in GLOBAL_SW_LINES):
            continue
        if any(_dist_polyline(spot[0], spot[1], pts) < w + 0.65 for pts, w in GLOBAL_PLAT_LINES):
            continue
        if any(math.hypot(spot[0] - px_, spot[1] - pz_) < 2.0 for px_, pz_, _r in GLOBAL_PROPS):
            continue
        try:
            furniture_de.add_hex_concrete_planter(scene, spot, with_shrub=True,
                                                   seed=int(abs(spot[0] * 11 + spot[1] * 5)) + 7)
            GLOBAL_PROPS.append((spot[0], spot[1], 1.1))
            n_xpl += 1
            n_planters += 1
        except Exception:
            pass
    # Litfasssaeule advertising columns near commercial plazas / stop nodes
    ad_cands = {
        "n1": [(5688.0, -6992.0), (5660.0, -7004.0)],
        "n2": [(5758.0, -6960.0), (5772.0, -6964.0)],
        "n3": [(5868.0, -6956.0), (5896.0, -6948.0)],
        "n4": [(6008.0, -6974.0), (6018.0, -6946.0)],
        "s1": [(5684.0, -7216.0), (5706.0, -7170.0)],
        "s2": [(5874.0, -7168.0), (5884.0, -7248.0)],
        "s3": [(5938.0, -7158.0), (5948.0, -7188.0)],
        "s4": [(6038.0, -7190.0), (6032.0, -7162.0)],
    }
    n_adcols = 0
    ad_cap = 2 if tag == "s4" else 1
    for vi, (ex, ez) in enumerate(ad_cands.get(tag, [])[:2]):
        if n_adcols >= ad_cap:
            break
        spot = find_clear_spot(scene, st.domain, st.fps, ex, ez, radius=1.0, max_r=11.0, bld_margin=1.25)
        if not spot:
            continue
        if any(_dist_polyline(spot[0], spot[1], pts) < w + 0.35 for pts, w in GLOBAL_SW_LINES):
            continue
        if any(_dist_polyline(spot[0], spot[1], pts) < w + 0.55 for pts, w in GLOBAL_PLAT_LINES):
            continue
        if any(math.hypot(spot[0] - px_, spot[1] - pz_) < 2.1 for px_, pz_, _r in GLOBAL_PROPS):
            continue
        if add_ad_column(scene, spot[0], spot[1], variant=vi + ord(tag[1])):
            n_adcols += 1
    # Galvanized bicycle racks near shop frontages / stop forecourts (multi-yaw fallback per seed)
    rack_cands = {
        "n1": [(5686.0, -6990.0), (5672.0, -6930.0), (5668.8, -7004.0), (5670.0, -6970.0), (5666.0, -6940.0)],
        "n2": [(5744.0, -6964.0), (5776.0, -6952.0), (5771.6, -6964.7), (5740.8, -6953.7), (5780.0, -6980.0)],
        "n3": [(5864.0, -6952.0), (5881.4, -6964.0), (5892.9, -6948.7), (5887.8, -6951.2),
               (5894.0, -6946.0), (5868.0, -6956.0), (5871.8, -6957.6)],
        "n4": [(6006.0, -6972.0), (6014.0, -6944.0), (6016.7, -6964.0), (6003.9, -6964.0)],
        "s1": [(5702.0, -7168.0), (5710.0, -7212.0), (5703.2, -7173.6), (5690.4, -7186.4)],
        "s2": [(5870.0, -7164.0), (5852.0, -7236.0), (5852.1, -7183.2), (5848.9, -7167.2)],
        "s3": [(5940.0, -7156.0), (5944.0, -7182.0), (5945.4, -7179.1), (5959.2, -7176.8)],
        "s4": [(6036.0, -7186.0), (6030.0, -7158.0), (6028.9, -7162.7), (6040.0, -7197.0),
               (6020.0, -7170.0), (6050.0, -7172.0), (6058.0, -7188.0), (6020.0, -7200.0),
               (6045.0, -7155.0), (6068.0, -7172.0)],
    }
    n_racks = 0
    rack_seeds = rack_cands.get(tag, [])
    rack_cap = 3 if tag == "s4" else 2
    for ri, (ex, ez) in enumerate(rack_seeds):
        if n_racks >= rack_cap:
            break
        placed_rk = False
        for yaw_off in (0, 30, 60, 90, 120, 150, 45, 135):
            # search near the seed in a small spiral, widening max radius each seed
            spot = find_clear_spot(scene, st.domain, st.fps, ex, ez, radius=0.55, max_r=9.0, bld_margin=0.55)
            if not spot or not _dry_at(scene, spot[0], spot[1], 0.38):
                continue
            if any(_dist_polyline(spot[0], spot[1], pts) < w + 0.45 for pts, w in GLOBAL_PLAT_LINES):
                continue
            if any(math.hypot(spot[0] - px_, spot[1] - pz_) < 1.7 for px_, pz_, _r in GLOBAL_PROPS):
                continue
            yaw_rk = (12.0 + 37.0 * ri + 11.0 * ord(tag[1]) + yaw_off) % 180.0
            if add_bike_rack(scene, spot[0], spot[1], yaw_rk, slots=3):
                n_racks += 1
                placed_rk = True
                break
        if placed_rk:
            continue
    st.planters_n = n_planters
    st.adcols_n = n_adcols
    st.racks_n = n_racks
    # drop-post bollards near stops (2 per stop block)
    if tag in ("n1", "n2", "n4", "s2"):
        for p in (d.get("bollards", []) or [])[:2]:
            spot = find_clear_spot(scene, st.domain, st.fps, float(p[0]), float(p[1]), radius=0.28, max_r=10.0, bld_margin=0.8)
            if spot and _dry_at(scene, spot[0], spot[1], 0.25) and not any(_dist_polyline(spot[0], spot[1], pts) < w + 0.25 for pts, w in GLOBAL_SW_LINES):
                try:
                    if add_lean_bollard(scene, spot[0], spot[1]):
                        GLOBAL_PROPS.append((spot[0], spot[1], 0.5))
                except Exception:
                    pass
    # Dynamic hedges (up to 5 per block where budget allows, 7-12 m)
    hidx = {"n1": 0, "n2": 1, "n3": 2, "n4": 3, "s1": 4, "s2": 5, "s3": 6, "s4": 7}.get(tag, 0)
    n_h = 0
    hedge_cap = 5 if hidx in (0, 1, 4, 6) else (4 if hidx in (2, 5) else 3)
    if tag == "s4":
        hedge_cap = 5
    for pts, length in find_hedge_polylines(scene, st.domain, st.fps, max_hedges=hedge_cap, target_len=10.5):
        add_organic_hedge(scene, pts, height=1.05 + 0.06 * n_h, width=0.84,
                          seed=101 + n_h * 17 + ord(tag[0]))
        GLOBAL_PROPS.append((pts[0][0], pts[0][1], 1.2))
        GLOBAL_PROPS.append((pts[-1][0], pts[-1][1], 1.2))
        n_h += 1
        if n_h >= hedge_cap:
            break
    st.hedges_n = n_h
    # Streetlamps along broad grid near streets (dry clear spots)
    lamp_candidates = [
        (st.anchor[0] - 18, st.anchor[1] - 12), (st.anchor[0] - 12, st.anchor[1] + 16),
        (st.anchor[0] + 14, st.anchor[1] - 18), (st.anchor[0] + 20, st.anchor[1] + 12),
        (st.anchor[0] - 2, st.anchor[1] + 28), (st.anchor[0] + 6, st.anchor[1] - 30),
        (st.anchor[0] - 28, st.anchor[1] + 4), (st.anchor[0] + 30, st.anchor[1] - 2),
    ]
    n_l = 0
    for lx, lz in lamp_candidates:
        spot = find_clear_spot(scene, st.domain, st.fps, lx, lz, radius=0.80, max_r=12.0, bld_margin=1.2)
        if spot and not any(_dist_polyline(spot[0], spot[1], pts) < w + 0.25 for pts, w in GLOBAL_SW_LINES) and add_lamp_point(scene, st.domain, st.fps, spot[0], spot[1], height=7.8):
            GLOBAL_PROPS.append((spot[0], spot[1], 0.7))
            n_l += 1
        if n_l >= 5:
            break


def place_trees_dynamic(scene, st: BlockState, target=24):
    """Place native tree_*_lod1.glb instances on dry, building-free spots, >=6.9m global spacing."""
    f_x0, f_x1, f_z0, f_z1 = st.domain
    cands = []
    step = 5.0
    z = f_z0 + 4.0
    while z < f_z1 - 4.0:
        x = f_x0 + 4.0
        while x < f_x1 - 4.0:
            hsh = math.sin(x * 12.9898 + z * 78.233) * 43758.5453
            cands.append((abs(hsh - math.floor(hsh)), x, z))
            x += step
        z += step
    cands.sort(key=lambda t: t[0])
    placed = 0
    rng = random.Random(9200 + ord(st.tag[0]) * 19 + ord(st.tag[1]) * 7)
    species_pool = ["linden", "linden", "oak", "birch", "linden", "oak"]
    for _h, x, z in cands:
        if placed >= target:
            break
        if not _clear_circle(scene, x, z, 1.9):
            continue
        if not poly_clear_of_buildings(GLOBAL_FPS, x, z, 2.5):
            continue
        if any(math.hypot(x - tx, z - tz) < 6.9 for tx, tz in TERRAIN_TREES):
            continue
        if any(_dist_polyline(x, z, pts) < w + 0.45 for pts, w in GLOBAL_SW_LINES):
            continue
        if any(_dist_polyline(x, z, pts) < w + 0.55 for pts, w in GLOBAL_PLAT_LINES):
            continue
        if any(math.hypot(x - px, z - pz) < 1.9 for px, pz, _r in GLOBAL_PROPS):
            continue
        sp = species_pool[placed % len(species_pool)]
        try:
            scene.add_tree((x, z), species=sp, scale=rng.uniform(0.86, 1.10),
                           yaw_deg=float((placed * 73 + 17) % 360))
            TERRAIN_TREES.append((x, z))
            placed += 1
        except Exception:
            continue
    return placed


# ---------------------------------------------------------------------------
# Materials & export
# ---------------------------------------------------------------------------

def register_extra_mats(scene):
    mb = scene.mat_bank
    solids = [
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("SandstoneTrimDE", (0.62, 0.55, 0.44), 0.85, 0.0, 0.20),
        ("SandstoneLightDE", (0.76, 0.70, 0.58), 0.84, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.50),
        ("ShutterGreenDE", (0.18, 0.30, 0.22), 0.62, 0.05, 0.25),
        ("KerbSlabGraniteDE", (0.46, 0.46, 0.45), 0.86, 0.0, 0.20),
        ("KerbSlabTopDE", (0.58, 0.58, 0.56), 0.84, 0.0, 0.20),
        ("CatenaryWireDE", (0.62, 0.66, 0.70), 0.32, 0.30, 0.45),
        ("PortalSteelDE", (0.70, 0.74, 0.78), 0.30, 0.38, 0.46),
        ("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.00, 0.20),
        ("RM_ZebraWhiteDE", (0.90, 0.90, 0.87), 0.72, 0.00, 0.18),
        ("ClockFaceDE", (0.88, 0.85, 0.76), 0.68, 0.00, 0.22),
        ("PlatformDeckGraniteDE", (0.57, 0.57, 0.55), 0.84, 0.00, 0.20),
        ("BlindLinenDE", (0.80, 0.77, 0.68), 0.86, 0.00, 0.16),
        ("BlindPaleGreyDE", (0.66, 0.67, 0.68), 0.86, 0.00, 0.16),
        ("BlindSlateDE", (0.40, 0.45, 0.52), 0.86, 0.00, 0.16),
        ("CurtainRoseDE", (0.68, 0.55, 0.49), 0.88, 0.00, 0.14),
        ("BlindCreamDE", (0.90, 0.87, 0.77), 0.84, 0.00, 0.18),
        ("BlindIvoryDE", (0.84, 0.81, 0.70), 0.86, 0.00, 0.16),
        ("BlindSilverDE", (0.76, 0.77, 0.78), 0.84, 0.00, 0.18),
        ("BlindSkyDE", (0.53, 0.64, 0.75), 0.84, 0.00, 0.18),
        ("BlindWarmDE", (0.80, 0.69, 0.52), 0.86, 0.00, 0.16),
        ("PlatformEdgeWhiteDE", (0.88, 0.88, 0.85), 0.74, 0.00, 0.20),
        ("ColumnGreenDE", (0.16, 0.30, 0.24), 0.66, 0.05, 0.24),
        ("BenchWoodDE", (0.50, 0.33, 0.19), 0.66, 0.00, 0.24),
    ]
    for nm, rgb, rough, metal, spec in solids:
        mb.register_solid_mat(nm, rgb, rough, metal, spec)
    # Dark weathered Kasseler basalt-ashlar masonry (tinted sandstone blocks PBR) for St. Familia & Pauluskirche
    if "BasaltAshlarDE" not in mb._tex_specs:
        mb._tex_specs["BasaltAshlarDE"] = {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (0.40, 0.40, 0.42),
            "roughness": 0.88,
            "metallic": 0.0,
            "nor_strength": 0.82,
            "max_dim": 512,
        }
    # Cycle 9/10: reclaim texture bytes on all 8 blocks by switching the 7 rare accent
    # masonry/roof/paving materials (all <650 verts each; none are hero churches or glazing) to
    # 384 px diffuse-only recipes (~250-350 KB/block saved). This keeps every GLB compact at 512 px
    # with higher JPEG quality and zero decimation; hero BasaltAshlarDE, plaster, concrete, granite,
    # ShopSign and all window/glass materials stay fully PBR at 512 px.
    blk_name = getattr(scene, "name", "")
    accent_list = ["brick_sand_de", "roof_clay_de", "cobble_cool_de", "block_warm_de",
                   "roof_slate_de", "brick_red_de", "stone_wall_de"]
    if blk_name == "ks027_s4_tower":
        # Cycle 11: spend S4's spare budget restoring full PBR 512 px on S4's visible roof-slate & cobble gutters
        accent_list = ["brick_sand_de", "roof_clay_de", "block_warm_de", "brick_red_de", "stone_wall_de"]
    for nm in accent_list:
        sp = mb._tex_specs.get(nm)
        if not isinstance(sp, dict):
            continue
        sp2 = {
            "diff": sp["diff"],
            "roughness": float(sp.get("roughness", 0.84)),
            "metallic": float(sp.get("metallic", 0.0)),
            "max_dim": 384,
        }
        if sp.get("tint") is not None:
            sp2["tint"] = sp["tint"]
        mb._tex_specs[nm] = sp2

    def _diff_only(spec, max_dim=512):
        sp2 = {
            "diff": spec["diff"],
            "roughness": float(spec.get("roughness", 0.84)),
            "metallic": float(spec.get("metallic", 0.0)),
            "max_dim": max_dim,
        }
        if spec.get("tint") is not None:
            sp2["tint"] = spec["tint"]
        return sp2

    # Cycle 11: concrete_wall normal/rough maps are subtle at street scale -> keep crisp 512 px albedo only on all blocks
    sp_c = mb._tex_specs.get("concrete_conc")
    if isinstance(sp_c, dict):
        mb._tex_specs["concrete_conc"] = _diff_only(sp_c, 512)
    # Cycle 11 headroom relief for the two blocks that were within <6 KB of the 2.15 MiB cap (N1 2.1345, S3 2.1396):
    if blk_name == "ks027_s3_sparkassen":
        for nm in ("BasaltAshlarDE", "plaster_grey_de"):
            sp = mb._tex_specs.get(nm)
            if isinstance(sp, dict):
                mb._tex_specs[nm] = _diff_only(sp, 512)
        sp = mb._tex_specs.get("plaster_cream_de")
        if isinstance(sp, dict):
            mb._tex_specs["plaster_cream_de"] = _diff_only(sp, 384)
    if blk_name == "ks027_n1_paulus":
        for nm in ("plaster_cream_de", "plaster_grey_de", "plaster_warm_de"):
            sp = mb._tex_specs.get(nm)
            if isinstance(sp, dict):
                mb._tex_specs[nm] = _diff_only(sp, 512)
    for nm, (c1, c2) in zip(AWNING_KEYS, AWNING_COLORS):
        # Generate striped canvas texture (baseline SOF0 JPEG) and register as proc mat
        try:
            from PIL import Image, ImageDraw
            path = os.path.join(mb.cache_dir, f"mk_{nm}.jpg")
            if not os.path.exists(path):
                W, H = 128, 64
                im = Image.new("RGB", (W, H), c1)
                dr = ImageDraw.Draw(im)
                stripe_w = 16
                for sx in range(0, W, stripe_w * 2):
                    dr.rectangle([sx + stripe_w, 0, sx + stripe_w * 2 - 1, H], fill=c2)
                dr.line([(0, 4), (W, 4)], fill=(int(c1[0] * 0.7), int(c1[1] * 0.7), int(c1[2] * 0.7)), width=2)
                dr.line([(0, H - 4), (W, H - 4)], fill=(int(c1[0] * 0.7), int(c1[1] * 0.7), int(c1[2] * 0.7)), width=2)
                im.save(path, format="JPEG", quality=84, progressive=False)
            mb._proc_files[nm] = path
        except Exception:
            mb.register_solid_mat(nm, (c1[0] / 255.0, c1[1] / 255.0, c1[2] / 255.0), 0.78, 0.0, 0.18)


def export_scene(scene, out_glb, max_mib=2.14):
    """Flush facades, export WITHOUT any decimation modifier, compact textures & validate size."""
    for bld in scene.building_records:
        try:
            bld.flush_faces()
        except Exception:
            pass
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
    for jq, max_op in ((82, 512), (80, 512), (78, 512), (76, 512), (74, 512), (72, 512), (70, 512),
                       (68, 512), (66, 512), (64, 512), (62, 512), (60, 512), (58, 512), (56, 512),
                       (54, 512), (52, 512), (50, 512), (48, 512), (46, 512),
                       (78, 448), (76, 448), (74, 448), (72, 448), (70, 448), (68, 448), (66, 448),
                       (64, 448), (62, 448), (60, 448), (56, 448),
                       (66, 384), (60, 384), (54, 320), (48, 288), (42, 256), (36, 224)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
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


def _dedupe_buildings(buildings):
    seen = {}
    for b in buildings:
        poly = b.get("polygon_world") or []
        if len(poly) < 3:
            continue
        key = tuple(sorted((round(p[0], 1), round(p[1], 1)) for p in poly))
        if key not in seen or (b.get("area_m2", 0.0), b.get("height_m", 0.0)) > (
                seen[key].get("area_m2", 0.0), seen[key].get("height_m", 0.0)):
            seen[key] = b
    return list(seen.values())


def block_for_point(cx, cz):
    if cz >= Z_SPLIT:
        cuts = CUTS_N
        names = ["ks027_n1_paulus", "ks027_n2_karth_ebert", "ks027_n3_altpost", "ks027_n4_staende"]
    else:
        cuts = CUTS_S
        names = ["ks027_s1_schiller_west", "ks027_s2_familia", "ks027_s3_sparkassen", "ks027_s4_tower"]
    idx = 0
    for c in cuts:
        if cx >= c:
            idx += 1
    return names[idx]


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = _dedupe_buildings(gt["buildings"])
    with open(LAYOUT_JSON, "r", encoding="utf-8") as f:
        layout = json.load(f)
    fsb_raw = json.load(open(FSB_JSON, "r", encoding="utf-8"))
    ROAD_EDGES.clear()
    for r in fsb_raw.get("roads", []) or []:
        eid = r.get("edge_id")
        pts = r.get("pts") or []
        if eid is not None and len(pts) >= 2:
            ROAD_EDGES[int(eid)] = [(float(p[0]), float(p[2])) for p in pts]
    all_platforms = fsb_raw.get("stops", {}).get("platforms", []) or []
    stop_places = load_stop_data()
    # tram lines (OSM way geometry_world inside sector)
    tram_lines = []
    for t in gt["osm"].get("tramways", []) or []:
        if t.get("railway") == "tram":
            g = t.get("geometry_world") or []
            pts = [(float(p[0]), float(p[1])) for p in g if 5600 <= p[0] <= 6080 and -7280 <= p[1] <= -6840]
            if len(pts) >= 2:
                tram_lines.append(pts)
    print(f"[KS-027] unique LoD2 buildings={len(buildings)} tram_lines={len(tram_lines)} stops={len(stop_places)} platforms={len(all_platforms)}", flush=True)

    # Group whole buildings per block by centroid (no clipping!)
    block_blds = {k: [] for k in BLOCKS}
    special_names = {"Alte Hauptpost", "St. Familia", "Pauluskirche", "SparkassenVersicherung AG"}
    for b in buildings:
        nm = (b.get("name") or "").strip()
        cx, cz = float(b.get("cx") or 0.0), float(b.get("cz") or 0.0)
        if nm in special_names:
            continue
        if float(b.get("height_m") or 0.0) > 45.0:
            continue  # bespoke 52.6 m tower
        key = block_for_point(cx, cz)
        block_blds[key].append(b)
    for k in block_blds:
        block_blds[k].sort(key=lambda b: (-float(b.get("area_m2") or 0.0), str(b.get("id"))))

    TERRAIN_TREES.clear()
    GLOBAL_LAMPS.clear()
    GLOBAL_SW_LINES.clear()
    GLOBAL_PLAT_LINES.clear()
    GLOBAL_PROPS.clear()
    GLOBAL_CARS.clear()
    GLOBAL_FPS.clear()
    specs = []
    summary = {}
    built_keys = []
    for key, cfg in BLOCKS.items():
        scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_extra_mats(scene)
        st = BlockState(scene, key, cfg)
        added = 0
        # Tune full-detail (3D casement/shutter) window budget per block to stay <= 2.15 MiB
        full_budget_map = {
            "ks027_n1_paulus": 120, "ks027_n2_karth_ebert": 120, "ks027_n3_altpost": 95,
            "ks027_n4_staende": 70, "ks027_s1_schiller_west": 145, "ks027_s2_familia": 88,
            "ks027_s3_sparkassen": 115, "ks027_s4_tower": 125,
        }
        st.full_budget = full_budget_map.get(key, 100)
        for idx, b in enumerate(block_blds[key]):
            try:
                bh = build_standard_building(scene, b, idx, st)
                if bh is not None:
                    added += 1
            except Exception as e:
                print(f"  [{key}] bld {b.get('id')} failed: {e}", flush=True)
        # Bespoke hero landmarks inside their blocks
        if key == "ks027_n3_altpost":
            sh = build_alte_hauptpost(scene, st)
            st.fps.append([[float(p[0]), float(p[1])] for p in sh["fp"]])
        elif key == "ks027_n1_paulus":
            build_pauluskirche(scene, st)
        elif key == "ks027_s2_familia":
            build_st_familia(scene, st)
        elif key == "ks027_s3_sparkassen":
            sh_sp = build_sparkassen(scene, st)
            st.fps.append([[float(p[0]), float(p[1])] for p in sh_sp["fp"]])
        elif key == "ks027_s4_tower":
            sh_tw = build_tower(scene, st)
            st.fps.append([[float(p[0]), float(p[1])] for p in sh_tw["fp"]])
        # Snapshot all building footprints (including heroes) for prop/tree/sidewalk clearance
        for fp in st.fps:
            GLOBAL_FPS.append([[float(p[0]), float(p[1])] for p in fp])
        built_keys.append(key)

        # 1) Dry-side tram platform decks owned by this block + tactile strips + windscreens + KVG totems
        n_plat = 0
        n_windscreens = 0
        n_totems = 0
        for pi, pf in enumerate(all_platforms):
            pcfg = PLATFORM_CFG.get(pi)
            if not pcfg or pcfg[0] != key:
                continue
            center = platform_centerline(pf.get("pts") or [])
            deck = add_platform_deck(scene, st, center, pcfg[1], pcfg[2], pcfg[3], lift=0.18, step=1.5)
            if not deck:
                continue
            n_plat += 1
            stations = deck["stations"]
            wd = deck["width"]
            off = deck["off"]
            # windscreens + totem along the platform (4 windbreaks per platform, alternating segments)
            k_mid = len(stations) // 2
            if len(stations) >= 16:
                w_indices = [max(2, k_mid - 7), max(2, k_mid - 2),
                             min(len(stations) - 3, k_mid + 2), min(len(stations) - 3, k_mid + 7)]
            else:
                w_indices = [max(2, k_mid - 4), min(len(stations) - 3, k_mid + 3)]
            seen_wi = set()
            ws_placed = []
            for wi_idx in w_indices:
                if wi_idx in seen_wi:
                    continue
                seen_wi.add(wi_idx)
                s = stations[wi_idx]
                # place windbreak on outer edge (+0.35 m from outer side), par
                v_side = wd * 0.5 - 0.22
                wx = s["cx"] + s["nx"] * (off + v_side)
                wz = s["cz"] + s["nz"] * (off + v_side)
                # verify footprint dry & clear
                if not _dry_at(scene, wx, wz, 0.30):
                    continue
                ok_w = True
                for u in (-1.25, 0.0, 1.25):
                    for dd in (-0.25, 0.25):
                        qx = wx + s["tx"] * u + s["nx"] * dd
                        qz = wz + s["tz"] * u + s["nz"] * dd
                        if not _dry_at(scene, qx, qz, 0.04) or not poly_clear_of_buildings(GLOBAL_FPS, qx, qz, 0.18):
                            ok_w = False
                            break
                    if not ok_w:
                        break
                if not ok_w:
                    continue
                gy_w = []
                for u in (-1.25, 0.0, 1.25):
                    gy_w.append(float(sample_ground_y(scene.fsb, wx + s["tx"] * u, wz + s["tz"] * u)))
                yb_w = max(min(gy_w), s["y_top"] - 0.10)
                if add_windscreen(scene, wx, wz, s["tx"], s["tz"], yb_w, length=2.45, height=2.20):
                    n_windscreens += 1
                    ws_placed.append((wx, wz))
                    GLOBAL_PROPS.append((wx, wz, 1.6))
            # lightweight timber/steel park benches on the platform deck between windbreaks
            b_idx = max(2, k_mid - 5)
            b_alt = min(len(stations) - 3, k_mid + 5)
            n_bench = 0
            for bi_idx in (b_idx, b_alt):
                if n_bench >= 2:
                    break
                if bi_idx < 1 or bi_idx >= len(stations) - 1:
                    continue
                s = stations[bi_idx]
                v_bench = 0.28
                qx = s["cx"] + s["nx"] * (off + v_bench)
                qz = s["cz"] + s["nz"] * (off + v_bench)
                if any(math.hypot(qx - wx_, qz - wz_) < 2.6 for wx_, wz_ in ws_placed):
                    continue
                yaw_bench = math.degrees(math.atan2(s["tz"], s["tx"]))
                if add_simple_bench(scene, qx, qz, yaw_bench, s["y_top"] - 0.015,
                                    s["tx"], s["tz"], s["nx"], s["nz"], length=1.8):
                    n_bench += 1
            # KVG/NVV departure totem near one platform end (oriented facing road centerline)
            for t_idx in (min(len(stations) - 2, 3),):
                s = stations[t_idx]
                wx = s["cx"] + s["nx"] * (off - wd * 0.5 + 0.35)
                wz = s["cz"] + s["nz"] * (off - wd * 0.5 + 0.35)
                # stand just off the platform on inner dry edge if platform spot blocked; nudge 0.5 inward
                placed_t = False
                for shift in (0.0, -0.45, 0.45):
                    qx = wx + s["tx"] * shift
                    qz = wz + s["tz"] * shift
                    if add_kvg_totem(scene, qx, s["y_top"] - 0.02, qz, -s["nx"], -s["nz"]):
                        GLOBAL_PROPS.append((qx, qz, 0.8))
                        placed_t = True
                        break
                if placed_t:
                    n_totems += 1
        # 2) Continuous beveled granite curb/paver sidewalks along Karthaeuserstrasse / Friedrich-Ebert / Koelnische / Friedrich-Engels
        n_sw, sw_len = build_sidewalks(scene, st)
        # 3) Flush RM_ZebraWhiteDE crosswalks verified over live GM_ASPHALT
        n_zcross, n_zbars = build_crosswalks(scene, st)
        # 4) NVV stop street furniture (pylon, bench, glass shelter, H sign) nearest stop anchor in this block
        n_stop_furn = place_stop_streetscape(scene, st, stop_places, cfg["tag"])
        # 5) Curbside parked cars (dry, flat, clear of sidewalks/platforms)
        n_cars = place_parked_cars(scene, st)
        # 6) Catenary masts + overhead contact wires along tram tracks (northern blocks)
        n_masts = 0
        if key in ("ks027_n1_paulus", "ks027_n2_karth_ebert", "ks027_n3_altpost", "ks027_n4_staende"):
            n_masts = add_catenary_system(scene, st.domain, st.fps, tram_lines, cfg["anchor"])
        # 7) Furniture, extra block anchor totem (non-stop blocks), planters, bollards, hedges, lamps
        add_furniture_and_hedges(scene, st, layout)
        # 8) Native trees (never baked)
        tcount = place_trees_dynamic(scene, st, target=(30 if key == "ks027_s4_tower" else 24))

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        ok, rep = export_scene(scene, glb_path, max_mib=2.14)
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB blds={st.bld_count}/{len(block_blds[key])} add={added} "
              f"win={st.win_used} full={st.full_used} blinds={st.blinds_used} curtains={st.curtains_used} "
              f"reveals={st.reveals_used} shops={st.shop_used} trees={tcount} "
              f"platforms={n_plat} windscreens={n_windscreens} totems={n_totems} sw={n_sw}({sw_len:.0f}m) "
              f"zebra={n_zcross}/{n_zbars} cars={n_cars} masts={n_masts} "
              f"planters={getattr(st, 'planters_n', 0)} hedges={getattr(st, 'hedges_n', 0)} "
              f"racks={getattr(st, 'racks_n', 0)} adcols={getattr(st, 'adcols_n', 0)} "
              f"verts={len(scene.mesh.verts)}", flush=True)
        specs.append({
            "scene": scene,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": [cfg["mask"]],
        })
        summary[key] = {
            "ok": ok, "size_mib": round(float(size_mib), 3),
            "building_pieces": len(block_blds[key]), "buildings_modeled": st.bld_count,
            "buildings_added_quad": added, "micro_buildings": st.micro_count,
            "trees": tcount, "verts": len(scene.mesh.verts),
            "win_used": st.win_used, "full_windows": st.full_used, "shops": st.shop_used,
            "blinds": st.blinds_used, "curtains": st.curtains_used, "reveals": st.reveals_used,
            "platforms": n_plat, "windscreens": n_windscreens, "totems": n_totems,
            "sidewalk_runs": n_sw, "sidewalk_m": round(sw_len, 1),
            "zebra_crossings": n_zcross, "zebra_bars": n_zbars,
            "cars": n_cars, "masts": n_masts,
            "planters": getattr(st, "planters_n", 0), "hedges": getattr(st, "hedges_n", 0),
            "bike_racks": getattr(st, "racks_n", 0), "ad_columns": getattr(st, "adcols_n", 0),
            "errors": rep.get("errors", [])[:5],
        }

    total_modeled = sum(v["buildings_modeled"] for v in summary.values()) + 4  # +4 bespoke named heroes (Paulus, HP, Familia, Sparkassen) & tower counted? tower adds separately
    # Actually heroes counted: Paulus/HP/Familia/Sparkassen + 52.6m tower = 5
    total_modeled += 1
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=[])
    print(f"[REGISTER] keys={list(reg.keys())} n={reg.get('num_entries', reg.get('entries', '?'))} total_modeled={total_modeled}", flush=True)
    # Remove stale Cycle-2 GLB files (unregistered, owned by this sector)
    for fn in OLD_GLBS:
        p = os.path.join(LANDMARK_OUT, fn)
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass
    with open(os.path.join(BUILD_DIR, "build_summary.json"), "w") as f:
        json.dump({"blocks": summary, "total_modeled": total_modeled,
                   "register": {k: v for k, v in reg.items() if k != "entries"}}, f, indent=2)


if __name__ == "__main__":
    main()
