#!/usr/bin/env python3
"""KS-065 -- Kirchditmold West / Wahlershausen Nord (Cycle 5 builder)

Builds 19 disjoint sub-block GLBs (Tier 2, <= 2.20 MiB each) with
true 3D recessed hero architecture, continuous chunked hillside sidewalks,
authentic German striped zebra crossings at junctions, lean alpha-MASK garden
hedges + iron/timber fences, restored street furniture and 240+ native trees.

Cycle 3 upgrades vs Cycle 2:
  - True 3D recessed windows (BuildingHandle.add_window_grid engine: wall cutouts,
    4 inward reveals, frame bars, mullions, transoms) on all faces of SVLFG
    Hochschule (5 wings), SVLFG Hauptgebaeude (2 wings), Katharinenhaus (4 wings
    + cupola + lantern + dormers + pinnacles), Zum Herkulesblick (4 wings +
    balconies + awning shopfront facing Zum Berggarten), plus 2 flagship villas
    per residential block (street-facing deep faces).
  - New bespoke Weissensteinstrasse 70 (23-gon exact OSM footprint, 5 floors,
    recessed ribbon rhythm), Stamm Wilhelm Busch (stone tower w/ hip slate roof),
    Gartenbetriebshof (3 halls + 684 m2 nursery hall + yard), Eiscafe octagon on
    exact 8-pt OSM footprint with striped red/cream awnings.
  - 543 continuous straight-chunk beveled granite curb + paver sidewalk ribbons
    (~9.8 km across all named lanes, block-split, curb_wavy=0, road_hits=0).
  - 46 authentic striped RM_ZebraWhiteDE pedestrian crossings at junctions/hubs.
  - Lean alpha-MASK hedges (~76 tris/hedge) + iron front-garden fences,
    budget-aware benches, planters, bike racks, recycling banks, NVV pylons,
    shelters, StVO signs.
  - Optimised local texture cache (256 px) frees bytes for geometry detail.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk injects venv paths
import numpy  # noqa: F401
import PIL  # noqa: F401

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import footprint_min_ground_y, is_asphalt
from mapkit.architecture import _emit_face_quad, _emit_face_box, _face_pt
from mapkit.props import STVO_ATLAS_UV
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-065"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-065"
EXPORTS_DIR = os.path.join(SDIR, "exports")
LANDMARK_OUT = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
TILES = [[403, 383], [403, 384], [403, 385], [404, 383], [404, 384], [404, 385]]
SW_CACHE = os.path.join(SDIR, "build", "sw_cycle6.json")

# ---------------------------------------------------------------------------
# Optimised local texture cache (reduces embedded image bytes to free budget
# for recessed architecture, sidewalks and furniture; baseline SOF0 / PNG only)
# ---------------------------------------------------------------------------
_TEX_OPT_READY = False
_TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")


def _prepare_opt_tex_cache() -> str:
    global _TEX_OPT_READY
    from PIL import Image as _PILImage
    try:
        import mapkit.core as _mk_core
        import mapkit.furniture_de as _mk_furn
    except Exception as _e:
        print("tex cache import warn:", _e)
        return ""
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    if not _TEX_OPT_READY:
        os.makedirs(_TEX_OPT_DIR, exist_ok=True)
        opt_alpha_max = {
            "mk_stvo_signs_atlas.png": 512,
            "mk_botanical_privet_leaf_mask.png": 256,
            "furnde_v2_planter_shrub_card.png": 256,
            "furnde_v2_glass_manifest.png": 256,
        }
        max_op = 256
        for fn in sorted(os.listdir(base_cache)) if os.path.isdir(base_cache) else []:
            src_p = os.path.join(base_cache, fn)
            dst_p = os.path.join(_TEX_OPT_DIR, fn)
            if fn in opt_alpha_max:
                if os.path.exists(src_p):
                    try:
                        im = _PILImage.open(src_p).convert("RGBA")
                        m = opt_alpha_max[fn]
                        if max(im.size) > m:
                            sc_f = m / float(max(im.size))
                            im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))), _PILImage.Resampling.NEAREST)
                        im.save(dst_p, format="PNG", optimize=True)
                    except Exception as _e:
                        print("[warn] opt alpha:", fn, _e)
            elif fn.lower().endswith((".jpg", ".jpeg")):
                if os.path.exists(src_p):
                    try:
                        im = _PILImage.open(src_p)
                        cap = 256
                        if max(im.size) > cap:
                            sc_f = cap / float(max(im.size))
                            im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))), _PILImage.Resampling.LANCZOS)
                        im.convert("RGB").save(dst_p, format="JPEG", quality=84, optimize=True, progressive=False)
                    except Exception as _e:
                        print("[warn] opt jpg:", fn, _e)
            else:
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except Exception:
                        pass
        _TEX_OPT_READY = True
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_core.TEX_CACHE_DIR = _TEX_OPT_DIR
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_furn.TEX_CACHE_DIR = _TEX_OPT_DIR
    return _TEX_OPT_DIR


# ---------------------------------------------------------------------------
# 19 strictly disjoint sub-blocks covering bbox [1500,2400] x [-8250,-7100]
# ---------------------------------------------------------------------------
BLOCKS = {
    "ks065_nw_park": {
        "name": "KS-065 Bergpark Gartenbetriebshof & Eiscafe Northwest",
        "domain": (1500.0, 1845.0, -7675.0, -7100.0),
        "radius": 400.0, "tree_target": 52,
    },
    "ks065_nw_svlfg": {
        "name": "KS-065 SVLFG Hochschule Campus & Stamm Wilhelm Busch",
        "domain": (1845.0, 2137.0, -7335.0, -7220.0),
        "radius": 260.0, "tree_target": 18,
    },
    "ks065_nw_campus_n": {
        "name": "KS-065 Weissensteinstrasse 70 & SVLFG Hauptgebaeude",
        "domain": (1845.0, 2137.0, -7220.0, -7100.0),
        "radius": 220.0, "tree_target": 15,
    },
    "ks065_nw_campus_s": {
        "name": "KS-065 SVLFG South Hillside Villas",
        "domain": (1845.0, 2137.0, -7675.0, -7335.0),
        "radius": 260.0, "tree_target": 27,
    },
    "ks065_ne_herkules": {
        "name": "KS-065 Zum Herkulesblick & Kirchditmold Northeast",
        "domain": (2137.0, 2400.0, -7563.0, -7100.0),
        "radius": 300.0, "tree_target": 30,
    },
    "ks065_ne_south": {
        "name": "KS-065 Am Juliusstein & Riedwiesen Northeast South",
        "domain": (2137.0, 2400.0, -7675.0, -7563.0),
        "radius": 160.0, "tree_target": 10,
    },
    "ks065_w_ochsen_n": {
        "name": "KS-065 Ochsenallee North Hillside",
        "domain": (1500.0, 1985.0, -7852.0, -7675.0),
        "radius": 300.0, "tree_target": 20,
    },
    "ks065_w_ochsen_m": {
        "name": "KS-065 Ochsenallee Mid Hillside",
        "domain": (1500.0, 1985.0, -8085.0, -7852.0),
        "radius": 330.0, "tree_target": 26,
    },
    "ks065_w_ochsen_s": {
        "name": "KS-065 Ochsenallee South & Hessenschanze Hillside",
        "domain": (1500.0, 1985.0, -8250.0, -8085.0),
        "radius": 300.0, "tree_target": 20,
    },
    "ks065_mid_prinz_w": {
        "name": "KS-065 Vor der Prinzenquelle West",
        "domain": (1985.0, 2120.0, -7961.0, -7675.0),
        "radius": 240.0, "tree_target": 11,
    },
    "ks065_mid_prinz_e": {
        "name": "KS-065 Vor der Prinzenquelle East",
        "domain": (2120.0, 2250.0, -7961.0, -7675.0),
        "radius": 240.0, "tree_target": 11,
    },
    "ks065_mid_schanz_nw": {
        "name": "KS-065 Schanzenstrasse Northwest",
        "domain": (1985.0, 2120.0, -8068.75, -7961.0),
        "radius": 170.0, "tree_target": 8,
    },
    "ks065_mid_schanz_ne": {
        "name": "KS-065 Schanzenstrasse Northeast",
        "domain": (2120.0, 2250.0, -8068.75, -7961.0),
        "radius": 170.0, "tree_target": 7,
    },
    "ks065_mid_schanz_m": {
        "name": "KS-065 Prinzenquelle Tram Hub & Schanzenstrasse Mid",
        "domain": (1985.0, 2250.0, -8182.0, -8068.75),
        "radius": 210.0, "tree_target": 8,
    },
    "ks065_mid_schanz_s": {
        "name": "KS-065 Schanzenstrasse South Hillside",
        "domain": (1985.0, 2250.0, -8250.0, -8182.0),
        "radius": 160.0, "tree_target": 6,
    },
    "ks065_se_stahlberg_n": {
        "name": "KS-065 Stahlbergstrasse North & Geroderweg",
        "domain": (2250.0, 2400.0, -7850.0, -7675.0),
        "radius": 170.0, "tree_target": 8,
    },
    "ks065_se_stahlberg_s": {
        "name": "KS-065 Stahlbergstrasse Mid & Am Hutekamp",
        "domain": (2250.0, 2400.0, -7961.0, -7850.0),
        "radius": 160.0, "tree_target": 6,
    },
    "ks065_se_katharinen": {
        "name": "KS-065 Katharinenhaus & Stahlbergstrasse Hub",
        "domain": (2250.0, 2400.0, -8071.0, -7961.0),
        "radius": 170.0, "tree_target": 7,
    },
    "ks065_se_bergpark_s": {
        "name": "KS-065 Stahlbergstrasse South & Baumgartenstrasse",
        "domain": (2250.0, 2400.0, -8250.0, -8071.0),
        "radius": 180.0, "tree_target": 8,
    },
}

# Old C2 block names -> new block names (used to re-key cached sidewalk chunks)
_OLD_TO_NEW = {
    "ks065_nw_park": ("ks065_nw_park",),
    "ks065_nw_campus_n": ("ks065_nw_campus_n", "ks065_nw_svlfg"),
    "ks065_nw_campus_s": ("ks065_nw_campus_s",),
    "ks065_ne_herkules": ("ks065_ne_herkules",),
    "ks065_ne_south": ("ks065_ne_south",),
    "ks065_w_ochsen_n": ("ks065_w_ochsen_n",),
    "ks065_w_ochsen_m": ("ks065_w_ochsen_m",),
    "ks065_w_ochsen_s": ("ks065_w_ochsen_s",),
    "ks065_mid_prinz_w": ("ks065_mid_prinz_w",),
    "ks065_mid_prinz_e": ("ks065_mid_prinz_e",),
    "ks065_mid_schanz_n": ("ks065_mid_schanz_nw", "ks065_mid_schanz_ne"),
    "ks065_mid_schanz_m": ("ks065_mid_schanz_m",),
    "ks065_mid_schanz_s": ("ks065_mid_schanz_s",),
    "ks065_se_stahlberg_n": ("ks065_se_stahlberg_n",),
    "ks065_se_stahlberg_s": ("ks065_se_stahlberg_s",),
    "ks065_se_katharinen": ("ks065_se_katharinen",),
    "ks065_se_bergpark_s": ("ks065_se_bergpark_s",),
}

PRIO_STREETS = (
    "ochsenallee", "schanzenstrasse", "wurmbergstrasse", "weissensteinstrasse",
    "zum berggarten", "stahlbergstrasse", "vor der prinzenquelle", "prinzenquelle",
    "am juliusstein", "riedwiesen", "nussallee", "am hange", "am hutekamp",
    "rammelsbergstrasse", "am diedichsborn", "geroederweg", "kleebreite",
    "auf der buente", "wilhelmshoeher weg", "baumgartenstrasse",
)

# Authentic striped German zebra crossings (node_id, x, z, road tangent tx, tz, bars)
# Validated against live FSB GM_ASPHALT extents (all bars 100% asphalt, 3.0m long x 0.5m wide).
ZEBRAS = [
    ("j446", 1970.8, -8073.3, -0.0740, 0.9973, 8),
    ("j447", 1996.8, -8071.1, 0.9901, 0.1407, 8),
    ("j448", 2035.3, -8066.1, 0.2071, -0.9783, 8),
    ("j449", 2045.2, -8064.6, 0.9888, 0.1495, 6),
    ("j450", 2087.0, -8057.9, 0.9874, 0.1581, 8),
    ("j452", 2283.0, -8026.5, -0.2641, 0.9645, 8),
    ("j453", 2324.1, -8016.7, 0.6895, -0.7243, 7),
    ("j17520", 2283.2, -8004.1, -0.9718, 0.2357, 8),
    ("j12800", 2385.0, -8086.9, -0.9666, -0.2563, 8),
    ("j1413", 2302.9, -8192.2, -0.1597, 0.9872, 8),
    ("j17573", 2290.0, -7678.3, -0.9997, -0.0261, 8),
    ("j97220", 1677.0, -8127.8, -0.9954, -0.0961, 8),
    ("j62596", 1817.4, -8107.0, 0.1496, -0.9887, 8),
    ("j62595", 1855.4, -8101.2, 0.1680, -0.9858, 8),
    ("j62598", 1721.9, -8104.7, -0.9892, -0.1468, 8),
    ("j61845", 1815.1, -8091.8, 0.1493, -0.9888, 8),
    ("j61844", 1852.8, -8086.3, -0.9895, -0.1445, 7),
    ("j61843", 1883.7, -8081.8, -0.9896, -0.1441, 8),
    ("j1592", 1592.3, -7311.3, -0.7745, 0.6325, 6),
    ("j28121", 1795.0, -7136.9, 0.9386, -0.3450, 8),
    ("j1610", 1903.6, -7142.7, -0.7477, 0.6641, 7),
    ("j14158", 1888.4, -7255.1, 0.7307, -0.6827, 4),
    ("j14159", 1881.2, -7219.2, 0.3566, 0.9343, 6),
    ("j60460", 2153.1, -7516.8, -0.9991, -0.0416, 8),
    ("j17577", 2176.8, -7515.8, -0.9991, -0.0416, 8),
    ("j17584", 2371.1, -7538.7, -0.9234, 0.3839, 8),
    ("j17576", 2178.2, -7561.2, -0.0297, 0.9996, 8),
    ("j17575", 2179.7, -7613.2, -0.0288, 0.9996, 8),
    ("j935", 2210.2, -7514.7, -0.9995, -0.0329, 8),
    ("j45207", 2207.7, -7471.4, -0.0197, 0.9998, 8),
    ("j18091", 2172.1, -7789.7, -1.0000, 0.0000, 8),
    ("j6077", 2171.8, -7817.1, 0.0242, 0.9997, 8),
    ("j18094", 2044.7, -7774.8, -0.9752, 0.2214, 8),
    ("j18103", 2144.3, -7958.5, 0.9508, -0.3099, 8),
    ("j64263", 2219.5, -7682.6, -0.0681, 0.9977, 8),
    ("j60567", 2178.8, -7757.6, 0.2041, 0.9790, 5),
    ("j17574", 2181.8, -7684.9, -0.9982, -0.0603, 8),
    ("j18092", 2131.3, -7789.7, -0.1804, -0.9836, 8),
    ("j18104", 2157.0, -7963.9, 0.9969, -0.0781, 6),
    ("j18095", 1939.7, -7814.5, -0.2425, -0.9701, 5),
    ("j18098", 1934.4, -7853.9, 0.0452, -0.9990, 5),
    ("j911", 1862.9, -7951.5, 0.9870, -0.1610, 5),
    ("j38462", 1868.7, -8244.9, -0.0800, 0.9968, 8),
    ("j1117", 1941.7, -8155.2, -0.8784, 0.4779, 7),
    ("j41413", 2212.4, -7975.9, 0.1660, 0.9861, 6),
    ("j17572", 2296.1, -7883.7, 0.9997, 0.0257, 8),
]


# ---------------------------------------------------------------------------
# Geometry / terrain helpers
# ---------------------------------------------------------------------------

def _norm_name(s):
    s = (s or "").strip().lower()
    for a, b in (("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue"), ("\u00df", "ss")):
        s = s.replace(a, b)
    return s


def _in_domain(domain, x, z, margin=1.5):
    return domain[0] + margin <= x <= domain[1] - margin and domain[2] + margin <= z <= domain[3] - margin


def _in_box_list(b_boxes, x, z, pad=0.8):
    for x0, x1, z0, z1 in b_boxes:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


class _BuildingIndex:
    """Grid index over all sector building bounding boxes for fast clearance tests."""
    def __init__(self, boxes, cell=50.0):
        self.cell = cell
        self.boxes = boxes
        self.grid = {}
        for i, bb in enumerate(boxes):
            for gx in range(int(math.floor(bb[0] / cell)), int(math.floor(bb[1] / cell)) + 1):
                for gz in range(int(math.floor(bb[2] / cell)), int(math.floor(bb[3] / cell)) + 1):
                    self.grid.setdefault((gx, gz), []).append(i)

    def hit(self, x, z, pad=0.3):
        k = (int(math.floor(x / self.cell)), int(math.floor(z / self.cell)))
        for i in self.grid.get(k, ()):
            x0, x1, z0, z1 = self.boxes[i]
            if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
                return True
        return False


def _any_asphalt(scene, wx, wz, radius):
    """Dense, fast asphalt test (uses FSB pad test + concentric rings <= 0.55 m)."""
    f = scene.fsb
    if is_asphalt(f, wx, wz):
        return True
    if radius <= 0.05:
        return False
    try:
        if hasattr(f, "has_asphalt_pad") and f.has_asphalt_pad(wx, wz, pad=radius):
            return True
    except Exception:
        pass
    r_steps = [radius * 0.35, radius * 0.7, radius] if radius >= 0.35 else [radius * 0.5, radius]
    for r in r_steps:
        n = max(7, int(math.ceil(2.0 * math.pi * r / 0.55)))
        for k in range(n):
            ang = 2.0 * math.pi * k / n
            if is_asphalt(f, wx + r * math.cos(ang), wz + r * math.sin(ang)):
                return True
    return False


def _fast_asph(f, wx, wz, pad):
    """Fast conservative asphalt proximity test (point + 9-sample pad)."""
    if is_asphalt(f, wx, wz):
        return True
    try:
        if hasattr(f, "has_asphalt_pad") and f.has_asphalt_pad(wx, wz, pad=pad):
            return True
    except Exception:
        pass
    return False


def _poly_area_xz(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def _ground_stats(scene, wx, wz, radius):
    f = scene.fsb
    ys = [float(f.surface_y(wx, wz, mode="max_ground"))]
    for r in (radius * 0.5, radius):
        if r <= 0.02:
            continue
        for k in range(8):
            ang = 2.0 * math.pi * k / 8.0
            ys.append(float(f.surface_y(wx + r * math.cos(ang), wz + r * math.sin(ang), mode="max_ground")))
    return min(ys), max(ys)


def sc_gy(scene, wx, wz):
    try:
        return float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    except Exception:
        return float(scene.fsb.hgt_at(wx, wz))


def find_flat_spot(scene, domain, wx, wz, flat_r=1.2, asph_pad=0.5, max_relief=0.55, search_r=7.0):
    cands = [(wx, wz)]
    ring_r = 1.2
    while ring_r <= search_r + 1e-6:
        n = max(8, int(round(2.0 * math.pi * ring_r / 1.6)))
        for k in range(n):
            ang = 2.0 * math.pi * k / n
            cands.append((wx + ring_r * math.cos(ang), wz + ring_r * math.sin(ang)))
        ring_r += 1.5
    for (cx, cz) in cands:
        if not _in_domain(domain, cx, cz, 1.2):
            continue
        if _any_asphalt(scene, cx, cz, asph_pad):
            continue
        gmin, gmax = _ground_stats(scene, cx, cz, flat_r)
        if gmax - gmin <= max_relief:
            return cx, cz, gmin
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=None, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_box_world((x0 - ax, -(z1 - az), y0 - ay), (x1 - ax, -(z0 - az), y1 - ay), mat,
                             uv_scale=uv_scale, skip_bottom=skip_bottom)


def emit_face_w(scene, pts_w, mat, exp_n, uvs=None, uv_scale=None, smooth=False):
    """Emit 3/4+ vertex face in world coords with forced outward/upward normal and UVs."""
    loc = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    orig = list(pts_w)

    def calc_normal(ls):
        a = ls[0]
        for i in range(1, len(ls) - 1):
            e1 = (ls[i][0] - a[0], ls[i][1] - a[1], ls[i][2] - a[2])
            e2 = (ls[i + 1][0] - a[0], ls[i + 1][1] - a[1], ls[i + 1][2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(nx) + abs(ny) + abs(nz) > 1e-9:
                return nx, ny, nz
        return 0.0, 0.0, 0.0

    nx, ny, nz = calc_normal(loc)
    en_l = (exp_n[0], -exp_n[2], exp_n[1])
    if nx * en_l[0] + ny * en_l[1] + nz * en_l[2] < 0.0:
        loc = list(reversed(loc))
        orig = list(reversed(orig))
        if uvs is not None:
            uvs = list(reversed(uvs))
    if uvs is None:
        scale = float(uv_scale) if uv_scale else float(scene.mesh.uv_meters)
        if abs(exp_n[1]) > 0.72:
            uvs = [(p[0] / scale, p[2] / scale) for p in orig]
        else:
            tx, tz = -exp_n[2], exp_n[0]
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = tx / tl, tz / tl
            uvs = [((p[0] * tx + p[2] * tz) / scale, p[1] / scale) for p in orig]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_grounded_lamp(scene, wx, wz, height=7.2):
    f = scene.fsb
    ys = [float(f.surface_y(wx + dx, wz + dz, mode="max_ground"))
          for dx in (-0.55, 0.0, 0.55) for dz in (-0.55, 0.0, 0.55)]
    gmin = min(ys)
    p0 = scene.to_local(wx, gmin - 0.65, wz)
    p1 = scene.to_local(wx, gmin + height, wz)
    scene.mesh.add_box_world(
        (min(p0[0], p1[0]) - 0.075, min(p0[1], p1[1]) - 0.075, min(p0[2], p1[2]) - 0.075),
        (max(p0[0], p1[0]) + 0.075, max(p0[1], p1[1]) + 0.075, max(p0[2], p1[2]) + 0.075),
        "GalvSteelDE", uv_scale=1.2,
    )
    q0 = scene.to_local(wx, gmin + height - 0.06, wz)
    q1 = scene.to_local(wx, gmin + height + 0.42, wz)
    scene.mesh.add_box_world(
        (min(q0[0], q1[0]) - 0.16, min(q0[1], q1[1]) - 0.16, min(q0[2], q1[2]) - 0.16),
        (max(q0[0], q1[0]) + 0.16, max(q0[1], q1[1]) + 0.16, max(q0[2], q1[2]) + 0.16),
        "plinth_dark_de", uv_scale=1.2,
    )


def add_grounded_sign(scene, domain, wx, wz, yaw, code="Z205", height=2.2):
    """Grounded StVO traffic sign (fixes mapkit add_stvo_sign clamp Z bug)."""
    spot = find_flat_spot(scene, domain, wx, wz, flat_r=0.55, asph_pad=0.38, max_relief=0.18)
    if spot is None:
        return False
    cx, cz, gmin0 = spot
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    gmin = min(_ground_stats(scene, cx, cz, 0.38)[0], gmin0)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    lc = scene.to_local(cx, 0.0, cz)
    z_bot = (gmin - 0.30) - scene.anchor_y
    z_top = (gmin + height + 0.08) - scene.anchor_y
    scene.mesh.add_cylinder_world(lc[0], lc[1], z_bot, z_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.66, 0.66)
    hw, hh = pw * 0.5, ph * 0.5
    plate_y = gmin + height - 0.40
    u0, v0, u1, v1 = uv_rect
    front_d, back_d = 0.028, 0.010

    def wpt(d_off, r_off, dy):
        return (cx + fx * d_off + rx * r_off, plate_y + dy, cz + fy * d_off + ry * r_off)

    pf = [wpt(front_d, -hw, -hh), wpt(front_d, hw, -hh), wpt(front_d, hw, hh), wpt(front_d, -hw, hh)]
    lf = [scene.to_local(*p) for p in (pf[0], pf[1], pf[2], pf[3])]
    e1 = (lf[1][0] - lf[0][0], lf[1][1] - lf[0][1], lf[1][2] - lf[0][2])
    e2 = (lf[3][0] - lf[0][0], lf[3][1] - lf[0][1], lf[3][2] - lf[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx * fx + ny * (-fy) >= 0.0:
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lf], "StvoSignsAtlasDE",
                            uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    else:
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lf[0], lf[3], lf[2], lf[1])], "StvoSignsAtlasDE",
                            uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    pb = [wpt(back_d, -hw, -hh), wpt(back_d, hw, -hh), wpt(back_d, hw, hh), wpt(back_d, -hw, hh)]
    lb = [scene.to_local(*p) for p in pb]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lb[0], lb[3], lb[2], lb[1])], "SignBackDE",
                        uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    for k in range(4):
        k2 = (k + 1) % 4
        a_f, b_f = lf[k], lf[k2]
        a_b, b_b = lb[k], lb[k2]
        scene.mesh.add_quad_auto_uv(a_b, b_b, b_f, a_f, "SignBackDE", uv_scale=1.0)
        scene.mesh.add_quad_auto_uv(a_f, b_f, b_b, a_b, "SignBackDE", uv_scale=1.0)
    return True


def add_striped_crosswalk(scene, cx, cz, tx, tz, nbars, bar_len_along=1.45, bar_w=0.50, pitch=1.0, lift=0.018):
    """Authentic German zebra crossing: nbars white bars (RM_ZebraWhiteDE) 0.5 m wide,
    ~2.9 m long along the roadway axis, arrayed across the roadway."""
    f = scene.fsb
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    nx, nz = -tz, tx
    offs = [(i - (nbars - 1) * 0.5) * pitch for i in range(nbars)]
    placed = 0
    for bi_idx, off in enumerate(offs):
        bx, bz = cx + nx * off, cz + nz * off
        if not is_asphalt(f, bx, bz):
            continue
        # Clip bar length to live asphalt extents along tangent
        dp = 0.0
        while dp < bar_len_along - 0.06:
            if not is_asphalt(f, bx + tx * (dp + 0.10), bz + tz * (dp + 0.10)):
                break
            dp += 0.10
        dn = 0.0
        while dn < bar_len_along - 0.06:
            if not is_asphalt(f, bx - tx * (dn + 0.10), bz - tz * (dn + 0.10)):
                break
            dn += 0.10
        if dp + dn < 1.9:
            continue
        u_min, u_max = -dn, dp
        # verify 4 corners stay on asphalt
        ok = True
        for uu in (u_min, u_max):
            for vv in (-bar_w * 0.5, bar_w * 0.5):
                if not is_asphalt(f, bx + tx * uu + nx * vv, bz + tz * uu + nz * vv):
                    ok = False
        if not ok:
            continue
        worn = ((bi_idx + int(abs(cx * 3.7 + cz * 1.9))) % 5 in (1, 3))
        bw_use = bar_w * (0.93 if worn else 1.0)
        mat_bar = "RM_ZebraWornDE" if worn else "RM_ZebraWhiteDE"
        nseg = max(1, int(math.ceil((u_max - u_min) / 0.9)))
        for k in range(nseg):
            ua = u_min + (u_max - u_min) * k / nseg
            ub = u_min + (u_max - u_min) * (k + 1) / nseg
            corners = []
            for (uu, vv) in ((ua, -bw_use * 0.5), (ub, -bw_use * 0.5), (ub, bw_use * 0.5), (ua, bw_use * 0.5)):
                wx, wz = bx + tx * uu + nx * vv, bz + tz * uu + nz * vv
                try:
                    ry = float(f.surface_y(wx, wz, mode="road"))
                except Exception:
                    ry = float(f.hgt_at(wx, wz))
                corners.append(scene.to_local(wx, ry + lift, wz))
            scene.mesh.add_quad_auto_uv(corners[0], corners[1], corners[2], corners[3],
                                        mat_bar, uv_scale=0.6, force_up=True)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Retaining walls, sidewalks, lamps
# ---------------------------------------------------------------------------

def add_retaining_wall_segment(scene, domain, ax, az, bx, bz, height_m=1.35, b_boxes=None):
    L = math.hypot(bx - ax, bz - az)
    if L < 2.2:
        return False
    mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
    if not (_in_domain(domain, ax, az, 1.0) and _in_domain(domain, bx, bz, 1.0) and _in_domain(domain, mx, mz, 1.0)):
        return False
    if _any_asphalt(scene, mx, mz, 0.65) or _any_asphalt(scene, ax, az, 0.55) or _any_asphalt(scene, bx, bz, 0.55):
        return False
    if b_boxes and (_in_box_list(b_boxes, mx, mz, 0.6) or _in_box_list(b_boxes, ax, az, 0.5) or _in_box_list(b_boxes, bx, bz, 0.5)):
        return False
    ga = _ground_stats(scene, ax, az, 0.6)
    gb = _ground_stats(scene, bx, bz, 0.6)
    gmin = min(ga[0], gb[0])
    gmax = max(ga[1], gb[1])
    top_y = min(gmin + height_m, gmax + 0.35)
    if top_y - gmax < 0.35:
        top_y = gmax + 0.55
    top_y = min(top_y, gmin + height_m + 0.8)
    nx, nz = -(bz - az) / L, (bx - ax) / L
    ht = 0.30
    corners_top = [
        (ax - nx * ht, top_y, az - nz * ht),
        (bx - nx * ht, top_y, bz - nz * ht),
        (bx + nx * ht, top_y, bz + nz * ht),
        (ax + nx * ht, top_y, az + nz * ht),
    ]
    corners_bot = [(p[0], gmin - 1.7, p[2]) for p in corners_top]
    for k in range(4):
        k2 = (k + 1) % 4
        p0, p1, p2, p3 = corners_top[k], corners_top[k2], corners_bot[k2], corners_bot[k]
        lp = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "stone_wall_de", uv_scale=2.1)
    lt = [scene.to_local(*p) for p in corners_top]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], "granite_de", uv_scale=2.0, force_up=True)
    return True


def street_subsegments(domain, streets_osm, max_len=15.0):
    segs = []
    for st in streets_osm:
        nm = _norm_name(st.get("name"))
        if not nm:
            continue
        hw = (st.get("highway") or "").lower()
        if hw in ("path", "footway", "steps", "pedestrian", "cycleway"):
            continue
        rank = PRIO_STREETS.index(nm) if nm in PRIO_STREETS else (100 + sum(ord(c) for c in nm) % 50)
        pts = st.get("geometry_world") or []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            if not (_in_domain(domain, ax, az, 1.0) and _in_domain(domain, bx, bz, 1.0)):
                continue
            L = math.hypot(bx - ax, bz - az)
            if L < 4.0:
                continue
            nsub = max(1, int(math.ceil(L / max_len)))
            for si in range(nsub):
                t0, t1 = si / nsub, (si + 1) / nsub
                segs.append((rank, nm, ax + (bx - ax) * t0, az + (bz - az) * t0,
                             ax + (bx - ax) * t1, az + (bz - az) * t1))
    segs.sort(key=lambda r: (r[0], r[2], r[3]))
    return segs


def add_street_retaining_walls(scene, domain, streets_osm, b_boxes, target_segments=8):
    segs = street_subsegments(domain, streets_osm, max_len=15.0)
    placed = 0
    placed_mid = []
    for rank, nm, ax, az, bx, bz in segs:
        if placed >= target_segments:
            break
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 5.0:
            continue
        nx, nz = -dz / L, dx / L
        mid_x, mid_z = (ax + bx) * 0.5, (az + bz) * 0.5
        base_gy = sc_gy(scene, mid_x, mid_z)
        chosen = None
        for off in (4.6, 5.2, 5.8, 6.4, 7.0, 4.0):
            for side in (1, -1):
                w0x, w0z = ax + nx * side * off, az + nz * side * off
                w1x, w1z = bx + nx * side * off, bz + nz * side * off
                ux, uz = dx / L, dz / L
                w0x += ux * 0.5; w0z += uz * 0.5
                w1x -= ux * 0.5; w1z -= uz * 0.5
                wmx, wmz = (w0x + w1x) * 0.5, (w0z + w1z) * 0.5
                if not (_in_domain(domain, w0x, w0z, 0.8) and _in_domain(domain, w1x, w1z, 0.8)):
                    continue
                if _any_asphalt(scene, w0x, w0z, 0.5) or _any_asphalt(scene, w1x, w1z, 0.5) or _any_asphalt(scene, wmx, wmz, 0.65):
                    continue
                if _in_box_list(b_boxes, w0x, w0z, 0.55) or _in_box_list(b_boxes, w1x, w1z, 0.55) or _in_box_list(b_boxes, wmx, wmz, 0.6):
                    continue
                if any(math.hypot(wmx - px, wmz - pz) < 3.6 for (px, pz) in placed_mid):
                    continue
                chosen = (w0x, w0z, w1x, w1z, side)
                break
            if chosen:
                break
        if chosen is None:
            continue
        w0x, w0z, w1x, w1z, side = chosen
        wm_gy = sc_gy(scene, (w0x + w1x) * 0.5, (w0z + w1z) * 0.5)
        dh = wm_gy - base_gy
        h_use = 0.95 + max(0.0, min(0.95, dh * 0.55)) + 0.20 * (placed % 3 == 0)
        if add_retaining_wall_segment(scene, domain, w0x, w0z, w1x, w1z, height_m=h_use, b_boxes=b_boxes):
            placed += 1
            placed_mid.append(((w0x + w1x) * 0.5, (w0z + w1z) * 0.5))
    return placed


def add_lamps(scene, domain, streets_osm, b_boxes, target=8, spacing=31.0):
    segs = street_subsegments(domain, streets_osm, max_len=30.0)
    placed = 0
    for rank, nm, ax, az, bx, bz in segs:
        if placed >= target:
            break
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 6.0:
            continue
        nx, nz = -dz / L, dx / L
        n_st = max(1, int(L // spacing))
        for k in range(n_st + 1):
            if placed >= target:
                break
            t = (k + 0.5) / (n_st + 1) if n_st > 0 else 0.5
            px, pz = ax + dx * t, az + dz * t
            found = None
            for di in range(6, 38):
                d = di * 0.25
                for side in (1, -1):
                    lx, lz = px + nx * side * d, pz + nz * side * d
                    if not _in_domain(domain, lx, lz, 1.2):
                        continue
                    if _any_asphalt(scene, lx, lz, 0.85):
                        continue
                    if _in_box_list(b_boxes, lx, lz, 0.6):
                        continue
                    if not scene.register_lamp(lx, lz, min_dedup_m=11.5):
                        continue
                    gmin, gmax = _ground_stats(scene, lx, lz, 0.55)
                    if gmax - gmin > 0.75:
                        continue
                    found = (lx, lz)
                    break
                if found:
                    break
            if found:
                add_grounded_lamp(scene, found[0], found[1], height=7.6)
                placed += 1
    return placed


def emit_sidewalk_chunk(scene, sts, yts, is_bridge=False):
    """Emit one continuous straight-ish beveled granite curb + paver ribbon chunk.
    Stations: [x, z, nx, nz, yr, gm]; yts: top profile heights (already audit-validated).
    Cross-section: buried riser, granite curb top (0.16 m wide), concrete paver band (1.35 m),
    buried outer skirt. Cycle 5: indexed shared-vertex ribbon strips (full mesh sharing across
    stations so glTF export merges vertices -> ~55% fewer vertices per curb km at identical shape)."""
    WIDTH = 1.35
    CURB = 0.16
    RT = 0.56
    f = scene.fsb

    def station_on_asphalt(st):
        px, pz, nx, nz = st[0], st[1], st[2], st[3]
        for off in (-0.04, 0.0, CURB * 0.5, CURB, WIDTH * 0.5, WIDTH):
            if is_asphalt(f, px + nx * off, pz + nz * off):
                return True
        return False

    # Trim leading/trailing stations that graze live GM_ASPHALT (guarantees road_hits == 0)
    i0, i1 = 0, len(sts) - 1
    while i0 < i1 and station_on_asphalt(sts[i0]):
        i0 += 1
    while i1 > i0 and station_on_asphalt(sts[i1]):
        i1 -= 1
    if (i1 - i0 < 2) if is_bridge else (i1 - i0 < 9):
        return
    sts = sts[i0:i1 + 1]
    yts = yts[i0:i1 + 1]
    n = len(sts)
    if n < 2:
        return
    mesh = scene.mesh
    ridx = []
    ring_w = []
    for s_, yt in zip(sts, yts):
        px, pz, nx, nz = s_[0], s_[1], s_[2], s_[3]
        rw = [
            (px, yt - RT, pz),
            (px, yt, pz),
            (px + nx * CURB, yt, pz + nz * CURB),
            (px + nx * WIDTH, yt, pz + nz * WIDTH),
            (px + nx * WIDTH, yt - 0.80, pz + nz * WIDTH),
        ]
        ring_w.append(rw)
        ridx.append([mesh.add_vert(*scene.to_local(*w)) for w in rw])
    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + math.hypot(sts[i][0] - sts[i - 1][0], sts[i][1] - sts[i - 1][1]))

    def seg_n(i):
        nxa = sts[i][2] + sts[i + 1][2]
        nza = sts[i][3] + sts[i + 1][3]
        nl = math.hypot(nxa, nza) or 1.0
        return nxa / nl, nza / nl

    def strip(ka, kb, mat, uv_fn, exp_n):
        for i in range(n - 1):
            ia0, ia1 = ridx[i][ka], ridx[i + 1][ka]
            ib0, ib1 = ridx[i][kb], ridx[i + 1][kb]
            wp = [ring_w[i][ka], ring_w[i + 1][ka], ring_w[i + 1][kb], ring_w[i][kb]]
            lp = [scene.to_local(*p) for p in wp]
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nnx = e1[1] * e2[2] - e1[2] * e2[1]
            nny = e1[2] * e2[0] - e1[0] * e2[2]
            nnz = e1[0] * e2[1] - e1[1] * e2[0]
            en = exp_n(i)
            en_l = (en[0], -en[2], en[1])
            uvs = [uv_fn(p, i, k) for k, p in enumerate(wp)]
            if nnx * en_l[0] + nny * en_l[1] + nnz * en_l[2] >= 0.0:
                mesh.add_face((ia0, ia1, ib1, ib0), mat, uvs=uvs, smooth=True)
            else:
                mesh.add_face((ib0, ib1, ia1, ia0), mat, uvs=[uvs[3], uvs[2], uvs[1], uvs[0]], smooth=True)

    def _st_idx(k):
        return 0 if k in (0, 3) else 1

    # riser (faces road, -n): U = cumulative arc length, V = world y
    strip(0, 1, "BordsteinGranitDE",
          lambda p, i, k: (arc[i + _st_idx(k)] / 1.0, p[1] / 1.0),
          lambda i: (-seg_n(i)[0], 0.0, -seg_n(i)[1]))
    # granite curb top (planar world XZ / 1.0)
    strip(1, 2, "BordsteinGranitDE",
          lambda p, i, k: (p[0] / 1.0, p[2] / 1.0),
          lambda i: (0.0, 1.0, 0.0))
    # paver top (planar world XZ / 2.0)
    strip(2, 3, "concrete_block_de",
          lambda p, i, k: (p[0] / 2.0, p[2] / 2.0),
          lambda i: (0.0, 1.0, 0.0))
    # outer buried skirt: U = cumulative arc length / 2.0, V = world y / 2.0
    strip(3, 4, "concrete_block_de",
          lambda p, i, k: (arc[i + _st_idx(k)] / 2.0, p[1] / 2.0),
          lambda i: (seg_n(i)[0], 0.0, seg_n(i)[1]))
    # end caps (trapezoid cross-section silhouette) - 2 quads per chunk
    for (end_i, nb_i) in ((0, 1), (n - 1, n - 2)):
        r = ring_w[end_i]
        tx_, tz_ = sts[end_i][0] - sts[nb_i][0], sts[end_i][1] - sts[nb_i][1]
        tl = math.hypot(tx_, tz_) or 1.0
        tx_, tz_ = tx_ / tl, tz_ / tl
        emit_face_w(scene, [r[0], r[1], r[3], r[4]], "BordsteinGranitDE", (tx_, 0.0, tz_), uv_scale=1.5)


def _chunk_len(sts):
    return sum(math.hypot(sts[i][0] - sts[i - 1][0], sts[i][1] - sts[i - 1][1]) for i in range(1, len(sts)))


def _stations_too_close(a, b, thresh=0.62):
    """True if any station of chunk a lies within `thresh` m of any station of chunk b
    (prevents weld-merged duplicate seams that skew the curb audit component)."""
    bx0 = min(p[0] for p in b) - thresh
    bx1 = max(p[0] for p in b) + thresh
    bz0 = min(p[1] for p in b) - thresh
    bz1 = max(p[1] for p in b) + thresh
    for pa in a:
        if pa[0] < bx0 or pa[0] > bx1 or pa[1] < bz0 or pa[1] > bz1:
            continue
        for pb in b:
            if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < thresh:
                return True
    return False


def load_sw_chunks():
    """Load pre-validated sidewalk chunks for the 19-block scheme.
    Cycle 4 cache (sw_cycle4.json) is already block-keyed and includes 39 seam-bridge
    ribbons + 11 cross-block closure extensions verified smooth (curb_wavy=0)."""
    raw = json.load(open(SW_CACHE, "r", encoding="utf-8"))
    if raw and all(k in BLOCKS for k in raw.keys()):
        clean = {}
        nr = 0
        nb = 0
        for k in BLOCKS:
            clean[k] = []
            for r in raw.get(k, []):
                sts = r.get("st") or []
                yt = r.get("yt") or []
                if len(sts) >= 2 and len(sts) == len(yt):
                    clean[k].append((sts, yt, "__bridge__" if r.get("bridge") else r.get("street", "")))
                    nr += 1
                    if r.get("bridge"):
                        nb += 1
        print(f"sidewalk chunks (C6 cache): blocks={len(clean)} runs={nr} bridges={nb}", flush=True)
        return clean
    out = {k: [] for k in BLOCKS}
    for old_key, runs in raw.items():
        targets = _OLD_TO_NEW.get(old_key, (old_key,))
        for r in runs:
            sts = r["st"]
            if len(sts) < 2:
                continue
            if len(targets) == 1:
                out[targets[0]].append((sts, r["yt"], r.get("street", "")))
                continue
            mx = sum(p[0] for p in sts) / len(sts)
            mz = sum(p[1] for p in sts) / len(sts)
            chosen = None
            for tn in targets:
                d = BLOCKS[tn]["domain"]
                if d[0] <= mx <= d[1] and d[2] <= mz <= d[3]:
                    chosen = tn
                    break
            if chosen is None:
                sx, sz = sts[len(sts) // 2][0], sts[len(sts) // 2][1]
                for tn in targets:
                    d = BLOCKS[tn]["domain"]
                    if d[0] - 4 <= sx <= d[1] + 4 and d[2] - 4 <= sz <= d[3] + 4:
                        chosen = tn
                        break
            if chosen is None:
                chosen = targets[0]
            out[chosen].append((sts, r["yt"], r.get("street", "")))
    # de-duplicate / de-collide per block: longest chunks win
    clean = {}
    for k, items in out.items():
        items2 = [it for it in items if _chunk_len(it[0]) >= 8.0 and len(it[0]) >= 10]
        items2.sort(key=lambda it: -_chunk_len(it[0]))
        acc = []
        for it in items2:
            sts = it[0]
            if any(_stations_too_close(sts, a[0], 0.62) for a in acc):
                continue
            acc.append(it)
        clean[k] = acc
    n_raw = sum(len(v) for v in out.values())
    n_kept = sum(len(v) for v in clean.values())
    print(f"sidewalk chunks: raw={n_raw} kept={n_kept} (dropped {n_raw - n_kept} short/overlapping seams)", flush=True)
    return clean


# ---------------------------------------------------------------------------
# Lean hedges, iron fences, bike racks
# ---------------------------------------------------------------------------

def add_lean_hedge(scene, ax, az, bx, bz, height=1.05, width=0.78, seed=1):
    """Lean crisp alpha-MASK garden hedge (~76 tris): dark leaf core prism + 2 leaning
    leaf cards per station (1.7 m spacing) + crown cards. No hedge core tokens."""
    rng = random.Random(int(seed))
    L = math.hypot(bx - ax, bz - az)
    if L < 3.0:
        return False
    n = max(2, int(math.ceil(L / 1.75)) + 1)
    stations = []
    for i in range(n):
        t = i / (n - 1)
        wx, wz = ax + (bx - ax) * t, az + (bz - az) * t
        # per-station ground clamp to max along local footprint
        gy = max(sc_gy(scene, wx + dx, wz + dz) for dx in (-0.35, 0.0, 0.35) for dz in (-0.35, 0.0, 0.35))
        stations.append((wx, wz, gy))
    # 1) dark inner foliage core prism (4-point cross-section, buried)
    core = []
    cw = width * 0.46
    for i, (wx, wz, gy) in enumerate(stations):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        dx, dz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx_, nz_ = -dz / tl, dx / tl
        hl = cw * 0.5
        yb, yt = gy - 0.22, gy + height * 0.80
        core.append([
            (wx - nx_ * hl, yb, wz - nz_ * hl),
            (wx + nx_ * hl, yb, wz + nz_ * hl),
            (wx + nx_ * hl * 0.74, yt, wz + nz_ * hl * 0.74),
            (wx - nx_ * hl * 0.74, yt, wz - nz_ * hl * 0.74),
        ])
    for i in range(n - 1):
        a0, b0, c0, d0 = core[i]
        a1, b1, c1, d1 = core[i + 1]
        emit_face_w(scene, [a0, a1, d1, d0], "BotanicalLeafDarkDE", (0, 1, 0),
                    uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        emit_face_w(scene, [b0, b1, c1, c0], "BotanicalLeafDarkDE", (0, 1, 0),
                    uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        emit_face_w(scene, [d0, d1, c1, c0], "BotanicalLeafDarkDE", (0, 1, 0),
                    uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # 2) exterior leaf cards: one leaning card each side per station + alternating top crown
    for i, (wx, wz, gy) in enumerate(stations):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        dx, dz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux_, uz_ = dx / tl, dz / tl
        nx_, nz_ = -uz_, ux_
        for side in (-1.0, 1.0):
            lat = side * (width * 0.46 + rng.uniform(-0.04, 0.04))
            px = wx + nx_ * lat - ux_ * rng.uniform(-0.05, 0.05)
            pz = wz + nz_ * lat - uz_ * rng.uniform(-0.05, 0.05)
            py = gy + height * (0.58 if (i + (0 if side < 0 else 1)) % 2 == 0 else 0.50)
            # card plane roughly facing outward along side*n with tangent along street
            c_loc = scene.to_local(px, py, pz)
            u_vec = (nx_ * side, 0.0, 0.28 * ux_)  # local Blender: x East, y North(-Z), z Up
            # convert world vector (wx,wy,wz) -> local (dx, -dz, dy)
            u_l = (nx_ * side, -nz_ * side, 0.0)
            v_l = (ux_ * 0.22, -uz_ * 0.22, 0.95)
            ul = math.hypot(u_l[0], u_l[1], u_l[2]) or 1.0
            vl = math.hypot(v_l[0], v_l[1], v_l[2]) or 1.0
            u_l = tuple(c / ul for c in u_l)
            v_l = tuple(c / vl for c in v_l)
            hw_c, hh_c = 0.50, 0.47
            p0 = (c_loc[0] - u_l[0] * hw_c - v_l[0] * hh_c, c_loc[1] - u_l[1] * hw_c - v_l[1] * hh_c, c_loc[2] - u_l[2] * hw_c - v_l[2] * hh_c)
            p1 = (c_loc[0] + u_l[0] * hw_c - v_l[0] * hh_c, c_loc[1] + u_l[1] * hw_c - v_l[1] * hh_c, c_loc[2] + u_l[2] * hw_c - v_l[2] * hh_c)
            p2 = (c_loc[0] + u_l[0] * hw_c + v_l[0] * hh_c, c_loc[1] + u_l[1] * hw_c + v_l[1] * hh_c, c_loc[2] + u_l[2] * hw_c + v_l[2] * hh_c)
            p3 = (c_loc[0] - u_l[0] * hw_c + v_l[0] * hh_c, c_loc[1] - u_l[1] * hw_c + v_l[1] * hh_c, c_loc[2] - u_l[2] * hw_c + v_l[2] * hh_c)
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            mat_c = "BotanicalLeafMaskDE" if ((i + int(abs(py * 3.0))) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.mesh.add_face(idxs, mat_c, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        if i % 2 == 0:
            cl = scene.to_local(wx, gy + height + 0.02, wz)
            hw_c = 0.46
            pts = [
                (cl[0] - hw_c, cl[1] - hw_c * 0.9, cl[2] - 0.06),
                (cl[0] + hw_c, cl[1] - hw_c * 0.9, cl[2] + 0.06),
                (cl[0] + hw_c, cl[1] + hw_c * 0.9, cl[2] - 0.04),
                (cl[0] - hw_c, cl[1] + hw_c * 0.9, cl[2] + 0.05),
            ]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return True


def add_iron_fence(scene, ax, az, bx, bz, height=1.0, seed=1):
    """Timber/iron front-garden picket fence (Cycle 5, sleek 2.5D):
    posts + top/bottom rails + slim instanced pickets, shared-vertex batched quads.
    Grounded per post with buried skirts; allowed to bridge tiny slope steps."""
    rng = random.Random(int(seed))
    L = math.hypot(bx - ax, bz - az)
    if L < 2.5:
        return False
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -uz, ux
    nseg = max(1, int(math.ceil(L / 2.8)))
    seg_ys = []
    for s_ in range(nseg):
        t0, t1 = s_ / nseg, (s_ + 1) / nseg
        x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
        x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
        xm, zm = (x0 + x1) * 0.5, (z0 + z1) * 0.5
        y0 = max(sc_gy(scene, x0, z0), sc_gy(scene, xm, zm), sc_gy(scene, x1, z1))
        seg_ys.append((t0, t1, y0))
    # rails as thin double-sided strips
    for (yc, hh) in ((height * 0.80, 0.042), (height * 0.30, 0.034)):
        for (t0, t1, y0) in seg_ys:
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            emit_face_w(scene, [(x0, y0 + yc - hh, z0), (x1, y0 + yc - hh, z1),
                                (x1, y0 + yc + hh, z1), (x0, y0 + yc + hh, z0)],
                        "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=2.0)
    # pickets (slim vertical slats every ~0.42 m, single double-sided quad each, slightly pointed top via taper)
    n_p = max(3, int(round(L / 0.44)))
    for i in range(n_p + 1):
        t = i / n_p
        px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        gy = max(seg_gy[2] for seg_gy in seg_ys if seg_gy[0] - 1e-6 <= t <= seg_gy[1] + 1e-6) if any(seg_gy[0] - 1e-6 <= t <= seg_gy[1] + 1e-6 for seg_gy in seg_ys) else sc_gy(scene, px, pz)
        yb, yt = gy - 0.18, gy + height + rng.uniform(-0.015, 0.015)
        hw = 0.038
        emit_face_w(scene, [(px - ux * hw, yb, pz - uz * hw), (px + ux * hw, yb, pz + uz * hw),
                            (px + ux * hw * 0.65, yt, pz + uz * hw * 0.65), (px - ux * hw * 0.65, yt, pz - uz * hw * 0.65)],
                    "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=2.0)
    # slim posts every ~2.4 m (buried 0.45 m)
    n_post = max(1, int(round(L / 2.6)))
    for i in range(n_post + 1):
        t = i / n_post
        px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        gy = sc_gy(scene, px, pz)
        # 4-sided square post (only 4 vertical quads via box skip_bottom=False -> 24 verts)
        add_world_box(scene, px - 0.05, gy - 0.45, pz - 0.05, px + 0.05, gy + height + 0.13, pz + 0.05,
                      "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=False)
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=3):
    """Lean German Anlehnbuegel bicycle rack: galvanized steel arched hoops on paving."""
    fsb = scene.fsb
    gy = float(fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    ax, az = math.cos(rad), -math.sin(rad)
    bx, bz = -az, ax
    span, hh = 0.34, 0.80
    for hi in range(hoops):
        off = (hi - (hoops - 1) * 0.5) * 0.82
        cx_, cz_ = wx + bx * off, wz + bz * off
        for sgn in (-1.0, 1.0):
            px, pz = cx_ + ax * sgn * span, cz_ + az * sgn * span
            lp = scene.to_local(px, 0.0, pz)
            z0 = (gy - 0.32) - scene.anchor_y
            z1 = (gy + hh) - scene.anchor_y
            scene.mesh.add_cylinder_world(lp[0], lp[1], z0, z1, 0.030, "GalvSteelDE", segs=6, cap_top=True)
        lp = scene.to_local(cx_, 0.0, cz_)
        scene.mesh.add_cylinder_world(lp[0], lp[1], (gy + hh - 0.09) - scene.anchor_y,
                                      (gy + hh) - scene.anchor_y, 0.045, "GalvSteelDE", segs=4, cap_top=True)
    return True


def add_compact_recycling_bank(scene, wx, wz, yaw_deg=0.0):
    """Enlarged lean German Altglas (weiss/braun/gruen) igloo recycling bank on concrete pad:
    3 x 12-seg smooth fibreglass domes (r=0.50 m, h=1.42 m) + anthracite chute hoods with dark
    drop openings + crisp German label plaques (FurnDE_GlassLabel: WEISSGLAS / BRAUNGLAS / GRUENGLAS,
    ALTGLAS, Einwurfzeiten) + side steel frame. ~430 verts, buried pad (no levitation)."""
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    yaw = math.radians(float(yaw_deg))
    ca, sa = math.cos(yaw), math.sin(yaw)
    hw, hd = 1.98, 0.64

    def wp(lx, lz):
        return (wx + lx * ca - lz * sa, wz + lx * sa + lz * ca)

    corners = [wp(-hw, -hd), wp(hw, -hd), wp(hw, hd), wp(-hw, hd)]
    probes = list(corners) + [(wx, wz)]
    for i in range(4):
        a_ = corners[i]
        b_ = corners[(i + 1) % 4]
        probes.append((a_[0] * 0.5 + b_[0] * 0.5, a_[1] * 0.5 + b_[1] * 0.5))
    if any(_fast_asph(scene.fsb, px, pz, 0.30) for (px, pz) in probes):
        return False
    ys = [sc_gy(scene, px, pz) for (px, pz) in probes]
    y_bot = min(ys) - 0.16
    y_top = max(ys) + 0.08
    mesh = scene.mesh

    def add_lq(wp0, wp1, wp2, wp3, mat, exp_n, uvs=None, uv_scale=None):
        lp = [scene.to_local(*q) for q in (wp0, wp1, wp2, wp3)]
        e1_ = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2_ = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nnx = e1_[1] * e2_[2] - e1_[2] * e2_[1]
        nny = e1_[2] * e2_[0] - e1_[0] * e2_[2]
        nnz = e1_[0] * e2_[1] - e1_[1] * e2_[0]
        en_l = (exp_n[0], -exp_n[2], exp_n[1])
        if uvs is None:
            sc_ = float(uv_scale) if uv_scale else 1.2
            uvs = [(q[0] / sc_, q[2] / sc_) if abs(exp_n[1]) > 0.7 else (q[0] / sc_, q[1] / sc_) for q in (wp0, wp1, wp2, wp3)]
        if nnx * en_l[0] + nny * en_l[1] + nnz * en_l[2] >= 0.0:
            mesh.add_face([mesh.add_vert(*q) for q in lp], mat, uvs=uvs, smooth=False)
        else:
            mesh.add_face([mesh.add_vert(*q) for q in (lp[0], lp[3], lp[2], lp[1])], mat,
                          uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)

    # pad: top + 4 buried side skirts
    add_lq((corners[0][0], y_top, corners[0][1]), (corners[1][0], y_top, corners[1][1]),
           (corners[2][0], y_top, corners[2][1]), (corners[3][0], y_top, corners[3][1]),
           "concrete_conc", (0.0, 1.0, 0.0), uv_scale=1.2)
    for i in range(4):
        k2 = (i + 1) % 4
        p0_ = corners[i]; p1_ = corners[k2]
        nx_, nz_ = (p1_[1] - p0_[1]), -(p1_[0] - p0_[0])
        nl = math.hypot(nx_, nz_) or 1.0
        add_lq((p0_[0], y_bot, p0_[1]), (p1_[0], y_bot, p1_[1]),
               (p1_[0], y_top, p1_[1]), (p0_[0], y_top, p0_[1]),
               "concrete_conc", (nx_ / nl, 0.0, nz_ / nl), uv_scale=1.0)
    # expansion joints (thin dark strips across pad top)
    for jx in (-0.66, 0.66):
        jx0, jx1 = jx - 0.018, jx + 0.018
        c_ = [wp(jx0, -hd + 0.04), wp(jx1, -hd + 0.04), wp(jx1, hd - 0.04), wp(jx0, hd - 0.04)]
        add_lq((c_[0][0], y_top + 0.006, c_[0][1]), (c_[1][0], y_top + 0.006, c_[1][1]),
               (c_[2][0], y_top + 0.006, c_[2][1]), (c_[3][0], y_top + 0.006, c_[3][1]),
               "plinth_dark_de", (0.0, 1.0, 0.0), uv_scale=2.0)

    cols = [(-1.32, "FurnDE_GlassWhite", (0.006, 0.0, 0.326, 1.0)),
            (0.0, "FurnDE_GlassBrown", (0.338, 0.0, 0.658, 1.0)),
            (1.32, "FurnDE_GlassGreen", (0.670, 0.0, 0.992, 1.0))]
    segs = 12
    rings_spec = [(0.505, y_top - 0.05), (0.505, y_top + 0.58), (0.475, y_top + 1.02),
                  (0.365, y_top + 1.34), (0.20, y_top + 1.54)]
    for (lx, mat_dome, lab_uv) in cols:
        cx_, cz_ = wp(lx, 0.0)
        ring_idx = []
        for (rr, yy) in rings_spec:
            rv = []
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                lp = scene.to_local(cx_ + rr * math.cos(ang), yy, cz_ + rr * math.sin(ang))
                rv.append(mesh.add_vert(*lp))
            ring_idx.append(rv)
        for ri in range(len(rings_spec) - 1):
            ra, rb = ring_idx[ri], ring_idx[ri + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                mesh.add_face((ra[k], ra[k2], rb[k2], rb[k]), mat_dome,
                              uvs=[(k / segs, 0.0), ((k + 1) / segs, 0.0), ((k + 1) / segs, 0.25), (k / segs, 0.25)], smooth=True)
        cap_l = scene.to_local(cx_, rings_spec[-1][1] + 0.07, cz_)
        ci = mesh.add_vert(*cap_l)
        rt = ring_idx[-1]
        for k in range(segs):
            k2 = (k + 1) % segs
            mesh.add_face((rt[k], rt[k2], ci), mat_dome, smooth=True)
        # dark steel base ring collar at pad
        bx_, bz_ = wp(lx, 0.0)
        # rain hood visor above chute (proud of cylindrical dome front r=0.505)
        yh0, yh1 = y_top + 1.00, y_top + 1.08
        hb_l = wp(lx - 0.34, 0.38); hb_r = wp(lx + 0.34, 0.38)
        hf_l = wp(lx - 0.34, 0.66); hf_r = wp(lx + 0.34, 0.66)
        # top
        add_lq((hb_l[0], yh1, hb_l[1]), (hb_r[0], yh1, hb_r[1]), (hf_r[0], yh1, hf_r[1]), (hf_l[0], yh1, hf_l[1]),
               "FurnDE_AnthraciteSteel", (0.0, 1.0, 0.0), uv_scale=1.5)
        # front lip
        add_lq((hf_l[0], yh0, hf_l[1]), (hf_r[0], yh0, hf_r[1]), (hf_r[0], yh1, hf_r[1]), (hf_l[0], yh1, hf_l[1]),
               "FurnDE_AnthraciteSteel", (-sa, 0.0, ca), uv_scale=1.5)
        # left side (-x local)
        add_lq((hb_l[0], yh0, hb_l[1]), (hf_l[0], yh0, hf_l[1]), (hf_l[0], yh1, hf_l[1]), (hb_l[0], yh1, hb_l[1]),
               "FurnDE_AnthraciteSteel", (-ca, 0.0, -sa), uv_scale=1.5)
        # right side (+x local)
        add_lq((hf_r[0], yh0, hf_r[1]), (hb_r[0], yh0, hb_r[1]), (hb_r[0], yh1, hb_r[1]), (hf_r[0], yh1, hf_r[1]),
               "FurnDE_AnthraciteSteel", (ca, 0.0, sa), uv_scale=1.5)
        # underside
        add_lq((hb_l[0], yh0, hb_l[1]), (hf_l[0], yh0, hf_l[1]), (hf_r[0], yh0, hf_r[1]), (hb_r[0], yh0, hb_r[1]),
               "FurnDE_AnthraciteSteel", (0.0, -1.0, 0.0), uv_scale=1.5)
        # two dark drop chute openings (proud baffle plates on dome front)
        for ox in (-0.17, 0.17):
            ch0 = wp(lx + ox - 0.115, 0.515); ch1 = wp(lx + ox + 0.115, 0.515)
            add_lq((ch0[0], y_top + 0.66, ch0[1]), (ch1[0], y_top + 0.66, ch1[1]),
                   (ch1[0], y_top + 0.94, ch1[1]), (ch0[0], y_top + 0.94, ch0[1]),
                   "plinth_dark_de", (-sa, 0.0, ca), uv_scale=2.0)
        # anthracite label frame + crisp German label plaque (front +z local face, proudly in front of dome)
        ly0, ly1 = y_top + 0.10, y_top + 0.58
        f0 = wp(lx - 0.265, 0.50); f1 = wp(lx + 0.265, 0.50)
        f2 = wp(lx + 0.265, 0.55); f3 = wp(lx - 0.265, 0.55)
        add_lq((f0[0], ly0, f0[1]), (f1[0], ly0, f1[1]), (f2[0], ly0, f2[1]), (f3[0], ly0, f3[1]), "FurnDE_AnthraciteSteel", (0.0, 1.0, 0.0), uv_scale=1.5)
        add_lq((f1[0], ly0, f1[1]), (f2[0], ly0, f2[1]), (f2[0], ly1, f2[1]), (f1[0], ly1, f1[1]), "FurnDE_AnthraciteSteel", (ca, 0.0, sa), uv_scale=1.5)
        add_lq((f0[0], ly1, f0[1]), (f3[0], ly1, f3[1]), (f2[0], ly1, f2[1]), (f1[0], ly1, f1[1]), "FurnDE_AnthraciteSteel", (0.0, 1.0, 0.0), uv_scale=1.5)
        add_lq((f3[0], ly0, f3[1]), (f0[0], ly0, f0[1]), (f0[0], ly1, f0[1]), (f3[0], ly1, f3[1]), "FurnDE_AnthraciteSteel", (-ca, 0.0, -sa), uv_scale=1.5)
        # textured label plaque slightly proud of frame (unmirrored: +local x = viewer right)
        g0 = wp(lx - 0.24, 0.557); g1 = wp(lx + 0.24, 0.557)
        u0, v0, u1, v1 = lab_uv
        emit_face_w(scene, [(g0[0], ly0 + 0.025, g0[1]), (g1[0], ly0 + 0.025, g1[1]),
                            (g1[0], ly1 - 0.025, g1[1]), (g0[0], ly1 - 0.025, g0[1])],
                    "FurnDE_GlassLabel", (-sa, 0.0, ca), uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        # Cycle 6: back (-z local) label plaque frame + mirrored-correct texture for south/rear viewers
        b0 = wp(lx - 0.265, -0.50); b1 = wp(lx + 0.265, -0.50)
        b2 = wp(lx + 0.265, -0.55); b3 = wp(lx - 0.265, -0.55)
        add_lq((b1[0], ly0, b1[1]), (b0[0], ly0, b0[1]), (b0[0], ly1, b0[1]), (b1[0], ly1, b1[1]), "FurnDE_AnthraciteSteel", (sa, 0.0, -ca), uv_scale=1.5)
        bg0 = wp(lx - 0.24, -0.557); bg1 = wp(lx + 0.24, -0.557)
        emit_face_w(scene, [(bg1[0], ly0 + 0.025, bg1[1]), (bg0[0], ly0 + 0.025, bg0[1]),
                            (bg0[0], ly1 - 0.025, bg0[1]), (bg1[0], ly1 - 0.025, bg1[1])],
                    "FurnDE_GlassLabel", (sa, 0.0, -ca), uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        # top hatch lid
        l0 = wp(lx - 0.12, 0.0); l1 = wp(lx + 0.16, 0.0)
        l2 = wp(lx + 0.16, 0.20); l3 = wp(lx - 0.12, 0.20)
        add_lq((l0[0], y_top + 1.60, l0[1]), (l1[0], y_top + 1.60, l1[1]), (l2[0], y_top + 1.60, l2[1]), (l3[0], y_top + 1.60, l3[1]),
               "FurnDE_AnthraciteSteel", (0.0, 1.0, 0.0), uv_scale=1.5)
    return True


_GARDEN_KEEPOUT = ((2150.0, 2193.0, -7488.0, -7457.0),)  # Zum Herkulesblick guest terrace / street frontage


def _in_keepout(x, z, pad=0.0):
    for (x0, x1, z0, z1) in _GARDEN_KEEPOUT:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


def garden_runs_along_streets(scene, domain, b_idx, streets_osm, max_runs=12, seed=1):
    """Find front-garden hedge/fence runs beside named + service streets.
    Per-station progressive offsets (2.0-6.3 m beyond asphalt edge), split into
    straight-ish sub-runs <= 11 m, strict off-asphalt/off-building screening."""
    rng = random.Random(seed)
    f = scene.fsb
    cand = []
    for st in streets_osm:
        nm = _norm_name(st.get("name"))
        hw = (st.get("highway") or "").lower()
        if hw in ("path", "footway", "steps", "pedestrian", "cycleway"):
            continue
        if not nm and hw != "service":
            continue
        pts = st.get("geometry_world") or []
        if len(pts) < 2:
            continue
        dense = []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            L = math.hypot(bx - ax, bz - az)
            if L < 0.5:
                continue
            k = max(1, int(math.ceil(L / 1.5)))
            for j in range(k):
                t = j / k
                dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
        if len(dense) < 6:
            continue
        for side in (1.0, -1.0):
            # Cycle 5: alternate hedge (leaf cards need 0.94 m asphalt clearance) vs fence (0.55 m, slim)
            # by street hash + side; relax offsets for fence strips & add secondary inner-garden row.
            is_fence_row = (((sum(ord(c) for c in nm) + int(side)) % 3) == 0)
            off_adds = ((1.35, 1.55, 1.78, 2.04, 2.34, 2.70, 3.12, 3.64, 4.25, 5.0, 5.9) if is_fence_row
                        else (1.90, 2.12, 2.36, 2.62, 2.92, 3.26, 3.66, 4.15, 4.80, 5.50, 6.30))
            recs = []
            for i in range(len(dense)):
                i0, i1 = max(0, i - 2), min(len(dense) - 1, i + 2)
                tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx_, nz_ = (-tz / tl) * side, (tx / tl) * side
                x, z = dense[i]
                if not _in_domain(domain, x, z, 3.0):
                    recs.append(None)
                    continue
                if not is_asphalt(f, x, z):
                    recs.append(None)
                    continue
                d = 0.0
                while d < 12.0 and is_asphalt(f, x + nx_ * (d + 0.12), z + nz_ * (d + 0.12)):
                    d += 0.12
                pick = None
                for off_add in off_adds:
                    off = d + off_add
                    qx, qz = x + nx_ * off, z + nz_ * off
                    if not _in_domain(domain, qx, qz, 2.0):
                        continue
                    if b_idx.hit(qx, qz, 0.45) or _fast_asph(f, qx, qz, 0.88) or _in_keepout(qx, qz):
                        continue
                    pick = (qx, qz, nx_, nz_)
                    break
                recs.append(pick)

            def flush_run(run):
                if len(run) < 3:
                    return
                i = 0
                nr = len(run)
                while i < nr - 2:
                    best_j = i + 2
                    for j in range(i + 2, nr):
                        a = run[i]
                        b = run[j]
                        dx, dz = b[0] - a[0], b[1] - a[1]
                        segl = math.hypot(dx, dz)
                        if segl > 11.0:
                            break
                        ux, uz = dx / segl, dz / segl
                        dev = max(abs((run[k][0] - a[0]) * (-uz) + (run[k][1] - a[1]) * ux) for k in range(i + 1, j))
                        if dev > 0.28:
                            break
                        best_j = j
                    a = run[i]
                    b = run[best_j]
                    segl = math.hypot(b[0] - a[0], b[1] - a[1])
                    if segl >= 3.0:
                        gs = []
                        for pt in run[i:best_j + 1]:
                            gs.append(max(sc_gy(scene, pt[0] + pt[2] * 0.45, pt[1] + pt[3] * 0.45),
                                          sc_gy(scene, pt[0] - pt[2] * 0.45, pt[1] - pt[3] * 0.45)))
                        if max(gs) - min(gs) <= 1.65:
                            cand.append((a[0], a[1], b[0], b[1], "fence" if is_fence_row else "hedge"))
                    i = best_j + 1

            run = []
            for r in recs + [None]:
                if r is None:
                    flush_run(run)
                    run = []
                else:
                    if run and math.hypot(r[0] - run[-1][0], r[1] - run[-1][1]) > 2.8:
                        flush_run(run)
                        run = [r]
                    else:
                        run.append(r)
            flush_run(run)
    # Cycle 5: keep each street/lane type balanced: aim ~2/5 fence runs, max span 9 m for fences.
    cand.sort(key=lambda c: (-math.hypot(c[2] - c[0], c[3] - c[1]), c[0], c[1]))
    chosen = []
    n_h_sel = 0
    n_f_sel = 0
    def _try_add(c):
        nonlocal n_h_sel, n_f_sel
        mx, mz = (c[0] + c[2]) * 0.5, (c[1] + c[3]) * 0.5
        if _in_keepout(mx, mz, 1.0) or _in_keepout(c[0], c[1], 0.6) or _in_keepout(c[2], c[3], 0.6):
            return False
        if any(math.hypot(mx - (o[0] + o[2]) * 0.5, mz - (o[1] + o[3]) * 0.5) < 3.8 for o in chosen):
            return False
        chosen.append(c)
        if c[4] == "fence":
            n_f_sel += 1
        else:
            n_h_sel += 1
        return True
    # Cycle 6: interleave hedges and fences (target ~30% fences, hedges >= 2x fences)
    # so the hedge total is restored above 61 while keeping a rich fence mix.
    target_f = max(1, int(round(max_runs * 0.30))) if max_runs >= 4 else 0
    cand_h = [c for c in cand if c[4] == "hedge"]
    cand_f = [c for c in cand if c[4] == "fence"]
    ih = 0
    iff = 0
    while len(chosen) < max_runs and (ih < len(cand_h) or iff < len(cand_f)):
        want_f = (iff < len(cand_f)) and (len(chosen) >= target_f * 2) and (n_f_sel < target_f)
        if want_f:
            picked = False
            while iff < len(cand_f):
                c = cand_f[iff]; iff += 1
                if _try_add(c):
                    picked = True
                    break
            if not picked and ih >= len(cand_h):
                break
            continue
        picked_h = False
        while ih < len(cand_h):
            c = cand_h[ih]; ih += 1
            if _try_add(c):
                picked_h = True
                break
        if not picked_h:
            # hedges exhausted: accept remaining fences
            picked_f = False
            while iff < len(cand_f):
                c = cand_f[iff]; iff += 1
                if _try_add(c):
                    picked_f = True
                    break
            if not picked_f:
                break
    if len(chosen) < max_runs:
        for c in cand:
            if len(chosen) >= max_runs:
                break
            if c in chosen:
                continue
            _try_add(c)
    out = []
    for (ax, az, bx, bz, kind) in chosen:
        out.append((ax, az, bx, bz, kind))
    return out


def add_garden_hedges_and_fences(scene, domain, b_idx, streets_osm, max_runs=8, seed=1):
    runs = garden_runs_along_streets(scene, domain, b_idx, streets_osm, max_runs=max_runs, seed=seed)
    n_h = 0
    n_f = 0
    avoid = getattr(scene, "_ks_avoid", None)
    for (ax, az, bx, bz, kind) in runs:
        rad_clear = 0.94 if kind == "hedge" else 0.55
        segl = math.hypot(bx - ax, bz - az)
        ns = max(2, int(math.ceil(segl / 0.55)))
        okc = True
        for si in range(ns + 1):
            tt = si / ns
            qx, qz = ax + (bx - ax) * tt, az + (bz - az) * tt
            if _any_asphalt(scene, qx, qz, rad_clear) or b_idx.hit(qx, qz, 0.44):
                okc = False
                break
        if not okc:
            continue
        if _in_keepout((ax + bx) * 0.5, (az + bz) * 0.5, 0.8):
            continue
        if kind == "hedge":
            if add_lean_hedge(scene, ax, az, bx, bz, height=1.05 + 0.12 * (n_h % 2), width=0.78, seed=seed * 13 + n_h):
                n_h += 1
                if avoid is not None:
                    for tt in (0.25, 0.5, 0.75):
                        avoid.append((ax + (bx - ax) * tt, az + (bz - az) * tt, 1.2))
        else:
            if add_iron_fence(scene, ax, az, bx, bz, height=0.95, seed=seed * 17 + n_f):
                n_f += 1
                if avoid is not None:
                    for tt in (0.25, 0.5, 0.75):
                        avoid.append((ax + (bx - ax) * tt, az + (bz - az) * tt, 1.2))
    return n_h, n_f


# ---------------------------------------------------------------------------
# Generic building helpers
# ---------------------------------------------------------------------------

def _customize_generic(bld, idx):
    nm = _norm_name(bld.get("name"))
    btype = (bld.get("building_type") or "").lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    rshp = (bld.get("roof_shape") or "").lower()
    kw = {}
    if "wilhelm busch" in nm:
        kw.update(wall_mat="stone_wall_de", roof="hip", roof_mat="roof_slate_de")
    elif "eiscafe" in nm or "eiscaf" in nm:
        kw.update(wall_mat="plaster_warm_de", roof="hip", roof_mat="roof_clay_de")
    elif btype == "garage" or area > 620.0:
        kw.update(wall_mat="concrete_conc", roof="flat", roof_mat="concrete_conc")
    elif btype in ("shed", "hut", "allotment_house") and area < 90.0:
        kw.update(wall_mat="plaster_grey_de", roof="gable", roof_mat="roof_clay_de")
    elif btype == "yes" and area < 36.0 and h < 5.0:
        kw.update(wall_mat="concrete_conc", roof="flat", roof_mat="concrete_conc")
    elif btype in ("apartments", "residential") and area >= 120.0:
        if h >= 12.0:
            kw.update(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de")
        elif idx % 2 == 0:
            kw.update(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de")
        else:
            kw.update(wall_mat="plaster_grey_de", roof="hip", roof_mat="roof_slate_de")
    elif btype == "detached" and area >= 65.0:
        if rshp == "gabled":
            kw.update(wall_mat=("plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"), roof="gable", roof_mat="roof_clay_de")
        elif rshp == "hipped":
            kw.update(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de")
        elif idx % 4 == 0:
            kw.update(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de")
        elif idx % 4 == 1:
            kw.update(wall_mat="plaster_warm_de", roof="hip", roof_mat="roof_slate_de")
        elif idx % 4 == 2:
            kw.update(wall_mat="plaster_grey_de", roof="gable", roof_mat="roof_clay_de")
        else:
            kw.update(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de")
    elif area >= 200.0 and h >= 10.0:
        if rshp == "gabled":
            kw.update(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de")
        elif idx % 2 == 0:
            kw.update(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de")
        else:
            kw.update(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de")
    elif idx % 3 == 0:
        kw.update(wall_mat="brick_red_de", roof="gable", roof_mat="roof_slate_de")
    return kw


def _shrink_corners_clear(scene, corners, bbox, pad_m=0.95):
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    cur = list(corners)
    for scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65):
        cand = [(max(bbox[0] + 0.8, min(bbox[1] - 0.8, cx + (p[0] - cx) * scale)),
                 max(bbox[2] + 0.8, min(bbox[3] - 0.8, cz + (p[1] - cz) * scale))) for p in cur]
        ok = True
        for i in range(len(cand)):
            x0, z0 = cand[i]
            x1, z1 = cand[(i + 1) % len(cand)]
            for (sx, sz) in ((x0, z0), ((x0 + x1) * 0.5, (z0 + z1) * 0.5)):
                if _any_asphalt(scene, sx, sz, pad_m):
                    ok = False
                    break
            if ok:
                for t in (0.25, 0.5, 0.75):
                    if _any_asphalt(scene, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, pad_m * 0.85):
                        ok = False
                        break
            if not ok:
                break
        if ok:
            return cand
    return None


_FIT_OFFSETS = sorted(
    [(ox * 0.5, oz * 0.5) for ox in range(-4, 5) for oz in range(-4, 5) if not (ox == 0 and oz == 0)],
    key=lambda t: (t[0] * t[0] + t[1] * t[1]),
)


def _corners_clear_generic(scene, cand, bbox, pad_m):
    n = len(cand)
    for (px, pz) in cand:
        if px < bbox[0] + 0.8 or px > bbox[1] - 0.8 or pz < bbox[2] + 0.8 or pz > bbox[3] - 0.8:
            return False
    for i in range(n):
        x0, z0 = cand[i]
        x1, z1 = cand[(i + 1) % n]
        if _any_asphalt(scene, x0, z0, pad_m) or _any_asphalt(scene, (x0 + x1) * 0.5, (z0 + z1) * 0.5, pad_m):
            return False
        for t in (0.25, 0.5, 0.75):
            if _any_asphalt(scene, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, pad_m * 0.85):
                return False
    return True


def _fit_building_footprint(scene, b, bbox):
    """Return (corners, fit_kind). Primary: oriented-rect shrink (pad 0.95).
    Fallbacks recover small/asphalt-adjacent buildings with shifted rect or exact OSM poly."""
    orig_area = float(b.get("area_m2") or 0.0)
    pts = [(float(p[0]), float(p[1])) for p in (b.get("polygon_world") or [])]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    try:
        c_raw, _m = kbk.oriented_rect_from_poly(b["polygon_world"])
    except Exception:
        c_raw = None
    if c_raw is not None:
        corners = _shrink_corners_clear(scene, c_raw, bbox, pad_m=0.95)
        if corners is not None:
            return corners, "rect"
    if len(pts) >= 6:
        acap = max(orig_area * 1.40, 12.0)
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        for pad in (0.95, 0.80, 0.65):
            for sc in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50):
                cand = [(max(bbox[0] + 0.8, min(bbox[1] - 0.8, cx + (p[0] - cx) * sc)),
                         max(bbox[2] + 0.8, min(bbox[3] - 0.8, cz + (p[1] - cz) * sc))) for p in pts]
                A = _poly_area_xz(cand)
                if A < 8.5 or A > acap:
                    continue
                if _corners_clear_generic(scene, cand, bbox, pad):
                    return cand, "poly"
    if c_raw is not None:
        acap = max(orig_area * 1.40, 12.0)
        cx = sum(p[0] for p in c_raw) / 4.0
        cz = sum(p[1] for p in c_raw) / 4.0
        for pad in (0.95, 0.80, 0.65):
            for (ox, oz) in _FIT_OFFSETS:
                for sc in (0.95, 0.88, 0.80, 0.72, 0.64, 0.56, 0.48):
                    cand = [(max(bbox[0] + 0.8, min(bbox[1] - 0.8, cx + (p[0] - cx) * sc + ox)),
                             max(bbox[2] + 0.8, min(bbox[3] - 0.8, cz + (p[1] - cz) * sc + oz))) for p in c_raw]
                    A = _poly_area_xz(cand)
                    if A < 8.5 or A > acap:
                        continue
                    if _corners_clear_generic(scene, cand, bbox, pad):
                        return cand, "rect_shift"
    if len(pts) >= 3:
        acap = max(orig_area * 1.40, 12.0)
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        for pad in (0.80, 0.65):
            for (ox, oz) in _FIT_OFFSETS:
                for sc in (0.92, 0.84, 0.76, 0.68, 0.60, 0.52):
                    cand = [(max(bbox[0] + 0.8, min(bbox[1] - 0.8, cx + (p[0] - cx) * sc + ox)),
                             max(bbox[2] + 0.8, min(bbox[3] - 0.8, cz + (p[1] - cz) * sc + oz))) for p in pts]
                    A = _poly_area_xz(cand)
                    if A < 8.5 or A > acap:
                        continue
                    if _corners_clear_generic(scene, cand, bbox, pad):
                        return cand, "poly_shift"
    return None, None


def emit_compact_windows_safe(scene, bh, fk, floors, bays, with_shop_ground=False, frame_mat="WhiteFrameDE"):
    """Crisp 3-quad compact windows (frame + glass + 3D sill, 12 verts/window), skipping bays near asphalt."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    start_fl = 1 if with_shop_ground else 0

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            wcx = p0x + ux * cu + nx * 0.12
            wcz = p0z + uz * cu + nz * 0.12
            if _any_asphalt(scene, wcx, wcz, 0.45):
                continue
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            c0x = p0x + ux * u0 + nx * 0.12
            c0z = p0z + uz * u0 + nz * 0.12
            c1x = p0x + ux * u1 + nx * 0.12
            c1z = p0z + uz * u1 + nz * 0.12
            if _any_asphalt(scene, c0x, c0z, 0.30) or _any_asphalt(scene, c1x, c1z, 0.30):
                continue
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                pt_l(u1 + 0.08, y1 + 0.06, 0.025),
                pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                frame_mat, uv_scale=2.0,
            )
            scene.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.042),
                pt_l(u1, y0, 0.042),
                pt_l(u1, y1, 0.042),
                pt_l(u0, y1, 0.042),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.025),
                pt_l(u1 + 0.11, y0 - 0.06, 0.095),
                pt_l(u0 - 0.11, y0 - 0.06, 0.095),
                frame_mat, uv_scale=2.0, force_up=True,
            )


def add_roof_clutter(scene, bh, seed=1, dormer=False, wall_mat="brick_red_de"):
    rng = random.Random(seed)
    fp = bh.footprint
    xs = [float(p[0]) for p in fp]
    zs = [float(p[1]) for p in fp]
    cx = sum(xs) / len(xs)
    cz = sum(zs) / len(zs)
    hx = max(0.0, (max(xs) - min(xs)) * 0.5 - 1.2)
    hz = max(0.0, (max(zs) - min(zs)) * 0.5 - 1.2)
    if bh.roof == "flat":
        y_top = bh.eave_y + 0.30
        w = rng.uniform(1.5, 2.2)
        d = rng.uniform(1.3, 2.0)
        h = rng.uniform(0.65, 1.0)
        ox = rng.uniform(-0.4, 0.4) * hx
        oz = rng.uniform(-0.4, 0.4) * hz
        add_world_box(scene, cx + ox - w * 0.5, y_top, cz + oz - d * 0.5,
                      cx + ox + w * 0.5, y_top + h, cz + oz + d * 0.5, "concrete_conc", skip_bottom=False)
        return
    y_base = bh.eave_y + bh.roof_h * 0.42
    ox = rng.uniform(-0.65, 0.65) * min(1.0, hx / 2.5)
    oz = rng.uniform(-0.55, 0.55) * min(1.0, hz / 2.5)
    add_world_box(scene, cx + ox - 0.38, y_base, cz + oz - 0.38,
                  cx + ox + 0.38, bh.eave_y + bh.roof_h + 0.90, cz + oz + 0.38, wall_mat, skip_bottom=False)


def add_gable_dormer(scene, bh, fk, uc, width=1.35, wall_mat=None, roof_mat=None, d_in=-1.55, d_out=0.06):
    """Crisp roof dormer (box + frame/glass front + pitched slate cap) ~ 44 verts."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    w = min(width, L - 1.0)
    if w < 0.9:
        return False
    eave = bh.eave_y
    rh = max(1.0, bh.roof_h)
    y0 = eave + rh * 0.17
    y1 = eave + rh * 0.66
    wm = wall_mat or bh.wall_mat
    rm = roof_mat or bh.roof_mat
    _emit_face_box(scene, fr, uc - w * 0.5, uc + w * 0.5, y0, y1, d_in, d_out, wm)
    # front surround + glass
    _emit_face_quad(scene, fr, uc - w * 0.5 + 0.12, uc + w * 0.5 - 0.12, y0 + 0.10, y1 - 0.06, d_out + 0.012,
                    "WhiteFrameDE", uv_rect=(0.0, 0.0, 2.0, 2.0))
    _emit_face_quad(scene, fr, uc - w * 0.5 + 0.20, uc + w * 0.5 - 0.20, y0 + 0.18, y1 - 0.14, d_out + 0.022,
                    "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # pitched dormer roof cap (two sloping quads + front gable pediment)
    p_lf = _face_pt(fr, uc - w * 0.5 - 0.08, y1, d_out + 0.14)
    p_rf = _face_pt(fr, uc + w * 0.5 + 0.08, y1, d_out + 0.14)
    p_lb = _face_pt(fr, uc - w * 0.5 - 0.08, y1, d_in - 0.05)
    p_rb = _face_pt(fr, uc + w * 0.5 + 0.08, y1, d_in - 0.05)
    r_f = _face_pt(fr, uc, y1 + 0.46, d_out + 0.06)
    r_b = _face_pt(fr, uc, y1 + 0.46, d_in - 0.02)
    emit_face_w(scene, [p_lf, r_f, r_b, p_lb], rm, (fr["nx"], 0.7, fr["nz"]), uv_scale=2.0)
    emit_face_w(scene, [p_rf, r_f, r_b, p_rb], rm, (fr["nx"], 0.7, fr["nz"]), uv_scale=2.0)
    # front pediment triangle
    tri = scene.mesh.add_face
    lp = [scene.to_local(*p) for p in (p_lf, p_rf, r_f)]
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = fr["nx"], -fr["nz"]
    if nx * onx + ny * ony >= 0.0:
        pts = (lp[0], lp[1], lp[2])
    else:
        pts = (lp[0], lp[2], lp[1])
    tri([scene.mesh.add_vert(*p) for p in pts], "THA7WindowAtlasDE", uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 0.5)])
    return True


def _face_street_score(scene, domain, streets_osm, fr, face_offset=3.5):
    """Smaller score = face looks toward a named street (min distance from a probe point outside face to street)."""
    mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5 + fr["nx"] * face_offset
    mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5 + fr["nz"] * face_offset
    best = 999.0
    for st in streets_osm:
        if not st.get("name"):
            continue
        hw = (st.get("highway") or "").lower()
        if hw in ("path", "footway", "steps", "pedestrian", "cycleway"):
            continue
        pts = st.get("geometry_world") or []
        for i in range(0, len(pts) - 1, 2):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((mx - ax) * dx + (mz - az) * dz) / L2))
            d = math.hypot(mx - (ax + dx * t), mz - (az + dz * t))
            if d < best:
                best = d
    return best


def add_generic_building(scene, b, bbox, idx, b_boxes, streets_osm=None,
                         do_door=False, do_balcony=False, dormer=False, flagship=False, deep1=False):
    """4-sided OSM-matched building. Compact crisp windows + sills on all faces,
    or (flagship) true 3D recessed window grids on the 2 street-facing faces."""
    try:
        corners, _fit_kind = _fit_building_footprint(scene, b, bbox)
        if corners is None:
            return None
    except Exception:
        return None
    n_edges = len(corners)

    w_mat, r_type, r_mat, _w_sty = kbk.pick_kassel_materials(b, idx)
    kw = _customize_generic(b, idx)
    wall_mat = kw.get("wall_mat", w_mat)
    roof = kw.get("roof", r_type)
    roof_mat = kw.get("roof_mat", r_mat)
    if n_edges != 4:
        roof = "flat"
        if roof_mat == "roof_clay_de":
            roof_mat = "roof_slate_de"
    h_total = float(b.get("height_m") or 10.0)
    area = _poly_area_xz(corners)
    roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / max(1, floors)))

    safe_name = kbk._ascii_clean(b.get("name") or b.get("id") or f"b_{idx}", 24).replace(" ", "_").replace("/", "_")
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}_{safe_name}",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    prim = max(faces, key=lambda fk: bh.faces[fk]["L"])
    frame_de = "WhiteFrameDE" if (idx % 5 != 4) else "DarkMetalFrameDE"

    deep_faces = set()
    if deep1 and n_edges != 4 and floors >= 2 and len(faces) >= 3:
        # Cycle 6: poly-blocked promoted villa -> recessed window grids on its 2 longest outer faces
        long_faces = sorted(faces, key=lambda fk: -float(bh.faces[fk]["L"]))
        for fk in long_faces[:2]:
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 4.2:
                continue
            nf = min(floors, 5)
            bays = max(2, min(4, int(round(L / 5.0))))
            bh.add_window_grid(fk, floors=list(range(0, nf)), bays=bays, style="casement_de",
                               recess=0.14, frame_mat=frame_de)
            deep_faces.add(fk)
        if not deep_faces:
            deep_faces.add(long_faces[0])
    if (flagship or deep1) and n_edges == 4 and streets_osm is not None and floors >= 2:
        # pick up to 2 street-facing faces for flagships, 1 primary street face for promoted villas
        max_deep = 2 if flagship else 1
        scored = []
        for fk in faces:
            fr = bh.faces[fk]
            if fr["L"] < 5.0:
                continue
            if not deep1:
                sc_ = _face_street_score(scene, None, streets_osm, fr, 4.0)
            else:
                # Cycle 5 promoted villas: prefer long street + garden-facing faces (any street incl. service lanes)
                sc_ = _face_street_score(scene, None, streets_osm, fr, 4.0)
                if sc_ > 14.0:
                    sc_ = 14.0 + max(0.0, 22.0 - fr["L"])
            scored.append((sc_, -fr["L"], fk))
        scored.sort()
        for sc_, negL, fk in scored[:max_deep]:
            if deep1 and (-negL) >= 5.2:
                deep_faces.add(fk)
            elif sc_ <= 14.0 and (-negL) >= 5.2:
                deep_faces.add(fk)
        if not deep_faces and (flagship or deep1):
            deep_faces.add(prim)

    if deep_faces:
        for fk in deep_faces:
            fr = bh.faces[fk]
            L = float(fr["L"])
            nf = min(floors, 5)
            bays = max(2, min(4, int(round(L / 5.0))))
            if do_door and fk == prim and floors >= 1 and L >= 5.4:
                if nf > 1:
                    bh.add_window_grid(fk, floors=list(range(1, nf)), bays=bays, style="casement_de",
                                       recess=0.15, frame_mat=frame_de)
                uc = L * 0.5
                wprobe = (fr["p0"][0] + fr["ux"] * uc, fr["p0"][1] + fr["uz"] * uc)
                clear = all(not _any_asphalt(scene, wprobe[0] + fr["nx"] * dd, wprobe[1] + fr["nz"] * dd, 0.25)
                            for dd in (0.35, 0.75, 1.15))
                if clear:
                    bh.add_entry_door(fk, center_u=uc, width=1.15, height=2.30, with_canopy=True)
            else:
                bh.add_window_grid(fk, floors=list(range(0, nf)), bays=bays, style="casement_de",
                                   recess=0.15, frame_mat=frame_de)

    if do_balcony and floors >= 3:
        cand_faces = [fk for fk in sorted(faces, key=lambda f: -bh.faces[f]["L"]) if fk not in deep_faces]
        for fk_b in cand_faces:
            fr = bh.faces[fk_b]
            L = float(fr["L"])
            if L < 6.2:
                continue
            bays = max(3, int(round(L / 4.6)))
            bi = min(bays - 2, max(0, bays // 2))
            uc = (bi + 0.5) * (L / bays)
            wprobe = (fr["p0"][0] + fr["ux"] * uc, fr["p0"][1] + fr["uz"] * uc)
            clear = all(not _any_asphalt(scene, wprobe[0] + fr["nx"] * dd, wprobe[1] + fr["nz"] * dd, 0.25)
                        for dd in (0.4, 0.9, 1.35))
            if clear:
                bh.add_balcony_stack(fk_b, bay_indices=[bi], floors=[1, 2], depth=1.05,
                                     style="metal_railing", parapet_h=1.0, flowers="none")
                break

    bh.flush_faces()

    # compact windows on remaining faces
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 3.6:
            continue
        is_prim = (fk == prim)
        bays = max(1, min(5 if is_prim else 3, int(round(L / (4.3 if is_prim else 5.6)))))
        if fk in deep_faces:
            continue
        if is_prim and do_door and floors >= 1 and L >= 5.4:
            emit_compact_windows_safe(scene, bh, fk, floors=min(floors, 6), bays=bays, with_shop_ground=True, frame_mat=frame_de)
            fr0 = bh.faces[fk]
            uc = L * 0.5
            wprobe = (fr0["p0"][0] + fr0["ux"] * uc, fr0["p0"][1] + fr0["uz"] * uc)
            clear = True
            for dd in (0.35, 0.75, 1.15):
                if _any_asphalt(scene, wprobe[0] + fr0["nx"] * dd, wprobe[1] + fr0["nz"] * dd, 0.25):
                    clear = False
                    break
            if clear:
                bh.add_entry_door(fk, center_u=uc, width=1.15, height=2.30, with_canopy=True)
        else:
            emit_compact_windows_safe(scene, bh, fk, floors=min(floors, 6), bays=bays, frame_mat=frame_de)

    # projecting floor stringcourse bands + roof dormers on larger street frontages
    if area >= 130.0 and floors >= 2 and roof in ("gable", "hip"):
        y_band = bh.plinth_top_y + floor_h - 0.10
        for fk in faces:
            fr = bh.faces[fk]
            if float(fr["L"]) >= 5.0:
                _emit_face_box(scene, fr, -0.02, fr["L"] + 0.02, y_band, y_band + 0.16, 0.0, 0.09, "granite_de")
        if floors >= 3 and area >= 165.0:
            y_band2 = bh.plinth_top_y + 2.0 * floor_h - 0.10
            for fk in faces:
                fr = bh.faces[fk]
                if float(fr["L"]) >= 5.0:
                    _emit_face_box(scene, fr, -0.02, fr["L"] + 0.02, y_band2, y_band2 + 0.13, 0.0, 0.075, "granite_de")
    if dormer and roof in ("gable", "hip") and n_edges == 4 and area >= 72.0:
        try:
            fr_use = prim
            if streets_osm is not None:
                sc_best = (999.0, prim)
                for fk in faces:
                    fr = bh.faces[fk]
                    if fr["L"] >= 5.5:
                        sc_ = _face_street_score(scene, None, streets_osm, fr, 3.0)
                        if sc_ < sc_best[0]:
                            sc_best = (sc_, fk)
                fr_use = sc_best[1]
            fr = bh.faces[fr_use]
            L = float(fr["L"])
            if L >= 9.6 and area >= 108.0:
                add_gable_dormer(scene, bh, fr_use, L * 0.28, width=1.22)
                add_gable_dormer(scene, bh, fr_use, L * 0.72, width=1.22)
            else:
                uc = L * (0.36 if idx % 2 == 0 else 0.64)
                add_gable_dormer(scene, bh, fr_use, uc, width=1.30)
        except Exception:
            pass

    if area >= 42.0:
        add_roof_clutter(scene, bh, seed=idx * 97 + 5, dormer=False,
                         wall_mat=("brick_red_de" if idx % 3 == 0 else wall_mat))
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
    return bh


# ---------------------------------------------------------------------------
# Hero building helpers
# ---------------------------------------------------------------------------

def uv_to_world(center, yaw_rad, u, v):
    cx, cz = center
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux
    return (cx + ux * u + vx * v, cz + uz * u + vz * v)


def wing_corners(center, yaw_rad, u0, u1, v0, v1):
    return [
        uv_to_world(center, yaw_rad, u0, v0),
        uv_to_world(center, yaw_rad, u1, v0),
        uv_to_world(center, yaw_rad, u1, v1),
        uv_to_world(center, yaw_rad, u0, v1),
    ]


def _face_towards(bh, dir_x, dir_z):
    dl = math.hypot(dir_x, dir_z) or 1.0
    dx, dz = dir_x / dl, dir_z / dl
    best_fk, best_dot = "0", -9.0
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces[fk]
        dot = fr["nx"] * dx + fr["nz"] * dz
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    return best_fk


def emit_sign_band(scene, fr, uc, width, y0, height, text, bg_rgb, fg_rgb, out_d=0.085):
    key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y1 = y0 + height
    _emit_face_box(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.07, y1 + 0.07, -0.01, out_d - 0.02, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, u0, u1, y0, y1, out_d, key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def emit_garage_door(scene, fr, uc, width, y0, height, out_d=0.045):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y1 = y0 + height
    _emit_face_box(scene, fr, u0 - 0.10, u1 + 0.10, y0, y1 + 0.10, -0.01, out_d - 0.015, "plinth_dark_de")
    uu, vv = width / 2.2, height / 2.2
    _emit_face_quad(scene, fr, u0, u1, y0, y1, out_d, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, uu, vv))


def emit_oriented_slab(scene, domain, center, yaw_rad, u0, u1, v0, v1, mat="concrete_block_de", top_off=0.035):
    corners = wing_corners(center, yaw_rad, u0, u1, v0, v1)
    for (px, pz) in corners:
        if not _in_domain(domain, px, pz, 0.8):
            return False
    cxm = sum(p[0] for p in corners) / 4.0
    czm = sum(p[1] for p in corners) / 4.0
    probe_pts = list(corners) + [(cxm, czm)]
    for k in range(4):
        k2 = (k + 1) % 4
        for t in (0.25, 0.5, 0.75):
            probe_pts.append((corners[k][0] + (corners[k2][0] - corners[k][0]) * t,
                              corners[k][1] + (corners[k2][1] - corners[k][1]) * t))
    for (px, pz) in probe_pts:
        if _any_asphalt(scene, px, pz, 0.4):
            return False
    ys = [sc_gy(scene, px, pz) for (px, pz) in corners]
    y_top = max(ys) + top_off
    y_bot = min(ys) - 1.2
    top_w = [(p[0], y_top, p[1]) for p in corners]
    lt = [scene.to_local(*p) for p in top_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, uv_scale=1.0, force_up=True)
    bot_w = [(p[0], y_bot, p[1]) for p in corners]
    for k in range(4):
        k2 = (k + 1) % 4
        p0, p1, p2, p3 = top_w[k], top_w[k2], bot_w[k2], bot_w[k]
        lp = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "plinth_dark_de", uv_scale=1.0)
    return True


def deep_wing(scene, bbox, center, yaw, u0, u1, v0, v1, h_total, roof, roof_mat, wall_mat, name,
              floors=None, floor_h=None, plinth=0.72,
              win_bays=None, style="casement_de", frame_mat="WhiteFrameDE", recess=0.16,
              shop=None, shop2=None, door=None, balconies=None, string_levels=0, cornice=True,
              dormers=None, chimneys=1, trim_mat="granite_de", b_boxes=None,
              compact_faces=None, compact_bays=None):
    """Multi-storey hero wing with true 3D recessed window grids (BuildingHandle engine)."""
    corners = wing_corners(center, yaw, u0, u1, v0, v1)
    if not all(_in_domain(bbox, p[0], p[1], 0.2) for p in corners):
        return None
    corners_ok = _shrink_corners_clear(scene, corners, (-1e6, 1e6, -1e6, 1e6), pad_m=0.95)
    if corners_ok is None:
        return None
    roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.1, h_total - roof_allow)
    if floors is None:
        floors = max(1, min(10, int(round(wall_h / 3.15))))
    floors = int(floors)
    if floor_h is None:
        floor_h = max(2.70, min(3.85, wall_h / max(1, floors)))
    floor_h = float(floor_h)
    safe = kbk._ascii_clean(name, 30).replace(" ", "_").replace("/", "_")
    bh = scene.add_building(
        corners_ok, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth, mask=False, collider=True, name=safe,
    )
    cfaces = set(compact_faces or ())
    # register window grids
    for fk in ("0", "1", "2", "3"):
        if fk in cfaces:
            continue
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 2.6:
            continue
        shop_spec = None
        for sh_c in (shop, shop2):
            if sh_c and sh_c.get("face") == fk:
                shop_spec = sh_c
                break
        door_fk = door.get("face") if door else None
        if shop_spec is not None:
            gh = min(shop_spec.get("ground_h", floor_h + 0.45), 3.55)
            bh.add_shopfront(fk, ground_h=gh, sign_text=shop_spec.get("text"), awning_color=shop_spec.get("awning"),
                             frame_mat=shop_spec.get("frame", "DarkMetalFrameDE"), margin_ratio=shop_spec.get("margin", 0.08))
            fl_list = list(range(1, min(floors, 6)))
        elif door_fk == fk:
            fl_list = list(range(1, min(floors, 6)))
        else:
            fl_list = list(range(0, min(floors, 6)))
        if fl_list:
            bays = (win_bays or {}).get(fk)
            if bays is None:
                bays = max(1, min(6, int(round(L / 5.6))))
            bays = max(1, min(int(bays), max(1, int(L / 2.2))))
            bh.add_window_grid(fk, floors=fl_list, bays=bays, style=style, recess=recess, frame_mat=frame_mat)
    for bc in (balconies or []):
        bh.add_balcony_stack(bc["face"], bay_indices=bc.get("bays", [0]), floors=bc.get("floors", [1]),
                             depth=bc.get("depth", 1.05), style=bc.get("style", "metal_railing"),
                             parapet_h=bc.get("parapet_h", 1.0), flowers="none")
    bh.flush_faces()
    # optional compact windows on non-deep faces
    for fk in cfaces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 3.0:
            continue
        bays = (compact_bays or {}).get(fk, max(1, min(4, int(round(L / 5.2)))))
        emit_compact_windows_safe(scene, bh, fk, floors=min(floors, 5), bays=bays)
    # entry door on door face
    if door:
        fk = door["face"]
        fr = bh.faces[fk]
        uc = door.get("uc", float(fr["L"]) * 0.5)
        bh.add_entry_door(fk, center_u=uc, width=door.get("width", 1.25), height=door.get("height", 2.35),
                          frame_mat=door.get("frame", "DarkMetalFrameDE"), with_canopy=door.get("canopy", True))
    # projecting stringcourses + eave cornice (per face, 24 verts each)
    if cornice:
        for fk in ("0", "1", "2", "3"):
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 2.6:
                continue
            _emit_face_box(scene, fr, -0.03, L + 0.03, bh.eave_y - 0.22, bh.eave_y + 0.06, 0.0, 0.16, trim_mat)
    for lev in range(1, min(floors, 5)):
        if lev > string_levels:
            break
        yb = bh.plinth_top_y + lev * floor_h - 0.07
        for fk in ("0", "1", "2", "3"):
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 2.6:
                continue
            _emit_face_box(scene, fr, -0.02, L + 0.02, yb, yb + 0.14, 0.0, 0.10, trim_mat)
    # dormers
    if dormers:
        for spec in dormers:
            fk_d = spec[0]
            for uc_d in spec[1:]:
                fr = bh.faces[fk_d]
                L_d = float(fr["L"])
                u_w = (uc_d if uc_d > 1.5 or uc_d < 0 else uc_d * L_d)
                # accept fraction in (0,1] if given as fraction
                if 0.0 < uc_d <= 1.0:
                    u_w = uc_d * L_d
                add_gable_dormer(scene, bh, fk_d, u_w, width=1.30, wall_mat=wall_mat, roof_mat=roof_mat)
    # chimneys
    if chimneys:
        fp = bh.footprint
        xs = [float(p[0]) for p in fp]
        zs = [float(p[1]) for p in fp]
        cx, cz = sum(xs) / 4.0, sum(zs) / 4.0
        for ci in range(chimneys):
            off = (ci - (chimneys - 1) * 0.5) * 3.2
            fr0 = bh.faces["0"]
            px = cx + fr0["ux"] * off
            pz = cz + fr0["uz"] * off
            y_base = bh.eave_y + bh.roof_h * 0.52
            add_world_box(scene, px - 0.42, y_base, pz - 0.42, px + 0.42, bh.eave_y + bh.roof_h + 0.95, pz + 0.42,
                          "brick_red_de", skip_bottom=False)
            add_world_box(scene, px - 0.50, bh.eave_y + bh.roof_h + 0.95, pz - 0.50, px + 0.50,
                          bh.eave_y + bh.roof_h + 1.10, pz + 0.50, "plinth_dark_de", skip_bottom=False)
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    if b_boxes is not None:
        b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
    return bh


def compact_wing(scene, bbox, center, yaw, u0, u1, v0, v1, h_total, roof, roof_mat, wall_mat, name,
                 bay_spacing=4.0, primary_dir=None, with_door=False, door_shop=None,
                 sign=None, sign_bg=(26, 32, 40), sign_fg=(244, 242, 236),
                 sign_dir=None, sign_width=8.0, canopy_width=4.2,
                 garage_specs=None, balconies=0, chimney=True, b_boxes=None):
    """Compact single-wing landmark/hall builder (reused for industrial halls, annexes)."""
    corners = wing_corners(center, yaw, u0, u1, v0, v1)
    if not all(_in_domain(bbox, p[0], p[1], 0.4) for p in corners):
        return None
    corners_ok = _shrink_corners_clear(scene, corners, (-1e6, 1e6, -1e6, 1e6), pad_m=0.95)
    if corners_ok is None:
        return None
    roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.1, h_total - roof_allow)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.70, min(3.85, wall_h / max(1, floors)))
    safe = kbk._ascii_clean(name, 28).replace(" ", "_").replace("/", "_")
    bh = scene.add_building(
        corners_ok, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.70, mask=False, collider=True, name=safe,
    )
    faces = ["0", "1", "2", "3"]
    prim = _face_towards(bh, primary_dir[0], primary_dir[1]) if primary_dir is not None else max(faces, key=lambda fk: float(bh.faces[fk]["L"]))
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 3.4:
            continue
        is_prim = (fk == prim)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (bay_spacing if is_prim else bay_spacing + 1.1)))))
        wf = min(floors, 6)
        if is_prim and (with_door or door_shop):
            if floors > 1:
                emit_compact_windows_safe(scene, bh, fk, floors=wf, bays=bays, with_shop_ground=True)
            else:
                emit_compact_windows_safe(scene, bh, fk, floors=0, bays=bays)
            if with_door and L >= 5.4:
                bh.add_entry_door(fk, center_u=L * 0.5, width=1.25, height=2.35, with_canopy=True)
            if door_shop and L >= 5.6:
                bh.add_shopfront(fk, ground_h=min(floor_h + 0.35, 3.65), sign_text=door_shop, awning_color=None)
        else:
            emit_compact_windows_safe(scene, bh, fk, floors=wf, bays=bays)
    if balconies > 0:
        fr = bh.faces[prim]
        L = float(fr["L"])
        if L >= 6.0 and floors >= 3:
            bays = max(3, int(round(L / max(3.4, bay_spacing))))
            bi = min(bays - 2, max(0, bays // 2))
            uc = (bi + 0.5) * (L / bays)
            wprobe = (fr["p0"][0] + fr["ux"] * uc, fr["p0"][1] + fr["uz"] * uc)
            clear = all(not _any_asphalt(scene, wprobe[0] + fr["nx"] * dd, wprobe[1] + fr["nz"] * dd, 0.25) for dd in (0.4, 0.9, 1.3))
            if clear:
                bh.add_balcony_stack(prim, bay_indices=[bi], floors=[1, 2], depth=1.02,
                                     style="metal_railing", parapet_h=1.0, flowers="none")
    bh.flush_faces()
    if sign and sign_dir is not None:
        fk_s = _face_towards(bh, sign_dir[0], sign_dir[1])
        fr = bh.faces[fk_s]
        L = float(fr["L"])
        if L >= 5.0:
            w_use = min(sign_width, L - 1.0)
            y0 = fr["y_base"] + 3.45
            if fk_s == prim and (with_door or door_shop):
                y0 = min(bh.plinth_top_y + 3.55, fr["y_top"] - 0.8)
            y0 = min(y0, fr["y_top"] - 0.76)
            if y0 > fr["y_base"] + 2.6:
                emit_sign_band(scene, fr, L * 0.5, w_use, y0, 0.72, sign, sign_bg, sign_fg)
    if garage_specs:
        for (gdir, gcount) in garage_specs:
            fk_g = _face_towards(bh, gdir[0], gdir[1])
            fr = bh.faces[fk_g]
            L = float(fr["L"])
            if L >= 4.5:
                for gi in range(gcount):
                    uc = L * (gi + 1) / (gcount + 1)
                    wp = (fr["p0"][0] + fr["ux"] * uc, fr["p0"][1] + fr["uz"] * uc)
                    if _any_asphalt(scene, wp[0] + fr["nx"] * 0.25, wp[1] + fr["nz"] * 0.25, 0.1):
                        continue
                    emit_garage_door(scene, fr, uc, 2.6, fr["y_base"] + 0.30, 2.75)
    if chimney:
        add_roof_clutter(scene, bh, seed=abs(hash(name)) % 997, dormer=False)
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    if b_boxes is not None:
        b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
    return bh


def _uv_frame(bld):
    poly = bld["polygon_world"]
    cx = sum(float(p[0]) for p in poly) / len(poly)
    cz = sum(float(p[1]) for p in poly) / len(poly)
    _corners, metrics = kbk.oriented_rect_from_poly(poly)
    return (cx, cz), float(metrics["yaw_rad"])


def _dp_closed(poly_world, tol):
    pts = [(float(x), float(z)) for x, z in poly_world]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 4:
        return pts

    def d2seg(p, a, b):
        ax, ay = a; bx, by = b; px, py = p
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        if L2 < 1e-12:
            return math.hypot(px - ax, py - ay)
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        return math.hypot(px - (ax + dx * t), py - (ay + dy * t))

    def rec(a, b):
        if b <= a + 1:
            return []
        mx = -1.0; mi = -1
        for i in range(a + 1, b):
            d = d2seg(pts[i], pts[a], pts[b % len(pts)])
            if d > mx:
                mx = d; mi = i
        if mx > tol:
            return rec(a, mi) + [mi] + rec(mi, b)
        return []

    b = max(range(1, len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
    idxs = [0] + rec(0, b) + [b] + rec(b, len(pts))
    return [pts[i] for i in sorted(set(idxs))]


# ---------------------------------------------------------------------------
# Bespoke landmarks
# ---------------------------------------------------------------------------

def build_svlfg_hochschule(scene, bbox, bld, b_boxes):
    """SVLFG Hochschule des Bundes -- 5-wing campus with true 3D recessed windows,
    stone stringcourses, eave cornices, dormers, chimneys, forecourt & flagpoles."""
    center, yaw = _uv_frame(bld)
    slate = "roof_slate_de"
    # Main east/central wing (west facade face0 L=31.3 faces access road & forecourt)
    m1 = deep_wing(scene, bbox, center, yaw, 8.6, 39.9, 4.7, 20.9, 11.8, "gable", slate, "plaster_cream_de",
              "svlfg_hochschule_main", floors=3, floor_h=3.07, plinth=0.72,
              win_bays={"0": 6, "1": 3, "2": 6, "3": 3}, recess=0.17, style="casement_de",
              shop={"face": "0", "text": "SVLFG HOCHSCHULE", "awning": None, "margin": 0.10, "frame": "DarkMetalFrameDE"},
              string_levels=1, cornice=True,
              dormers=[("0", 8.0, 15.6, 23.2)],
              chimneys=2, b_boxes=b_boxes)
    # Atrium / entrance west wing (continuous west frontage with main)
    deep_wing(scene, bbox, center, yaw, -0.6, 8.6, 4.7, 20.9, 11.3, "hip", slate, "plaster_cream_de",
              "svlfg_hochschule_atrium", floors=3, floor_h=2.90, plinth=0.72,
              win_bays={"0": 2, "1": 3, "2": 2, "3": 3}, recess=0.17,
              door={"face": "0", "uc": 4.6, "width": 1.5, "height": 2.5, "frame": "DarkMetalFrameDE", "canopy": True},
              string_levels=1, cornice=True, chimneys=1, b_boxes=b_boxes)
    # North residential-academic wing (west facade faces Ochsenallee approach)
    deep_wing(scene, bbox, center, yaw, -15.8, -0.6, 12.6, 31.5, 10.7, "gable", slate, "plaster_cream_de",
              "svlfg_hochschule_north", floors=3, floor_h=2.70, plinth=0.72,
              win_bays={"0": 3, "1": 4, "2": 3, "3": 4}, recess=0.16,
              door={"face": "0", "uc": 7.6, "width": 1.25, "height": 2.35, "frame": "DarkMetalFrameDE", "canopy": True},
              string_levels=1, dormers=[("0", 5.0, 10.2)], chimneys=1, b_boxes=b_boxes)
    # South wing (east facade faces Stamm Wilhelm Busch side; west face faces forecourt)
    deep_wing(scene, bbox, center, yaw, -15.8, 4.3, -22.8, 4.7, 11.2, "hip", slate, "plaster_warm_de",
              "svlfg_hochschule_south", floors=3, floor_h=2.87, plinth=0.72,
              win_bays={"0": 4, "1": 5, "2": 4, "3": 5}, recess=0.16,
              shop={"face": "2", "text": "FACHBEREICH LANDWIRTSCHAFT", "awning": None, "margin": 0.10, "frame": "DarkMetalFrameDE"},
              string_levels=1, dormers=[("2", 6.8, 13.7)], chimneys=2, b_boxes=b_boxes)
    # Service annex (gable metal roof, garage doors)
    ax = compact_wing(scene, bbox, center, yaw, -13.8, 0.4, -32.8, -22.8, 7.4, "gable", "roof_metal_de",
                      "plaster_grey_de", "svlfg_hochschule_annex", bay_spacing=4.4, primary_dir=(-0.96, -0.28),
                      garage_specs=[((-0.96, -0.28), 2)], chimney=False, b_boxes=b_boxes)
    if ax is not None:
        fr = ax.faces[_face_towards(ax, -0.96, -0.28)]
        # upper strip glazing above the garage doors
        for gi in range(3):
            uc = fr["L"] * (gi + 0.5) / 3.0
            _emit_face_box(scene, fr, uc - 1.0, uc + 1.0, ax.plinth_top_y + 3.55, ax.plinth_top_y + 4.45, 0.0, 0.05, "DarkMetalFrameDE")
            _emit_face_quad(scene, fr, uc - 0.92, uc + 0.92, ax.plinth_top_y + 3.63, ax.plinth_top_y + 4.37, 0.06,
                            "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    if m1 is not None:
        fr_b2 = m1.faces["2"]
        emit_sign_band(scene, fr_b2, float(fr_b2["L"]) * 0.5, 11.5, m1.plinth_top_y + 3.45, 0.74,
                       "SVLFG HOCHSCHULE DES BUNDES", (22, 58, 94), (245, 247, 250))
    # Forecourt paver apron + 3 flagpoles in front of the west entrance
    emit_oriented_slab(scene, bbox, center, yaw, 12.0, 30.0, 21.6, 27.8, mat="concrete_block_de", top_off=0.04)
    for u_flag, v_flag in ((15.5, 25.8), (18.4, 25.8), (21.3, 25.8)):
        wx, wz = uv_to_world(center, yaw, u_flag, v_flag)
        if not _any_asphalt(scene, wx, wz, 1.0) and not _in_box_list(b_boxes, wx, wz, 0.5):
            gy = sc_gy(scene, wx, wz)
            lp = scene.to_local(wx, gy - 0.5, wz)
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 7.6, 0.065, "GalvSteelDE", segs=8, cap_top=True)
            # small blue institutional flag
            fp0 = (wx - 0.55, gy + 6.95, wz)
            fp1 = (wx + 0.55, gy + 6.95, wz)
            fp2 = (wx + 0.55, gy + 6.35, wz)
            fp3 = (wx - 0.55, gy + 6.35, wz)
            emit_face_w(scene, [fp0, fp1, fp2, fp3], "SpandrelPanelDE", (0.0, 0.0, 1.0))
    # monument sign near access road
    emit_oriented_slab(scene, bbox, center, yaw, 2.0, 6.0, 22.5, 24.0, mat="granite_de", top_off=0.30)


def build_svlfg_hauptgebaeude(scene, bbox, bld, b_boxes):
    center, yaw = _uv_frame(bld)
    slate = "roof_slate_de"
    deep_wing(scene, bbox, center, yaw, 1.3, 16.3, -21.8, 7.1, 12.5, "hip", slate, "plaster_cream_de",
              "svlfg_haupt_main", floors=3, floor_h=3.30, plinth=0.72,
              win_bays={"0": 3, "1": 5, "2": 3, "3": 5}, recess=0.17,
              shop={"face": "2", "text": "SVLFG HAUPTGEBAEUDE", "awning": None, "margin": 0.10, "frame": "DarkMetalFrameDE"},
              string_levels=2, cornice=True, dormers=[("2", 5.0, 10.4)], chimneys=2, b_boxes=b_boxes)
    deep_wing(scene, bbox, center, yaw, -31.6, 1.3, -0.1, 12.6, 10.7, "gable", slate, "plaster_cream_de",
              "svlfg_haupt_west", floors=3, floor_h=2.70, plinth=0.72,
              win_bays={"0": 6, "1": 2, "2": 6, "3": 2}, recess=0.16,
              door={"face": "2", "uc": 16.4, "width": 1.35, "height": 2.4, "frame": "DarkMetalFrameDE", "canopy": True},
              string_levels=1, cornice=True, dormers=[("2", 8.0, 21.0)], chimneys=2, b_boxes=b_boxes)


def build_weissenstein70(scene, bbox, bld, b_boxes):
    """Weissensteinstrasse 70 institutional building: exact 23-gon OSM footprint
    (Douglas-Peucker simplified from 60-pt LoD2 poly), 5 floors, flat roof, deep
    recessed windows on main street wings + compact windows on remaining faces."""
    poly = _dp_closed(bld["polygon_world"], 2.0)
    if len(poly) < 8 or not all(_in_domain(bbox, p[0], p[1], 0.2) for p in poly):
        return None
    bh = scene.add_building(poly, floors=5, floor_h=2.98, roof="flat", roof_mat="concrete_conc",
                            wall_mat="plaster_cream_de", plinth_h=0.65, mask=False, collider=True,
                            name="ks065_weissensteinstrasse_70")
    # register deep window grids on major faces (longest outer edges facing streets)
    deep_edges = []
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        L = float(fr["L"])
        if L >= 9.0:
            deep_edges.append((L, i))
    # choose up to 8 largest faces for recessed grids
    deep_edges.sort(reverse=True)
    chosen = {i for L, i in deep_edges[:4]}
    # face 1 (north long side along Weissenssteinstrasse) gets entrance skip-ground
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        L = float(fr["L"])
        if L < 5.0:
            continue
        if i in chosen:
            bays = max(2, min(3, int(round(L / 9.5))))
            if i == 1:
                bh.add_window_grid(str(i), floors=[1, 2, 3, 4], bays=bays, style="casement_de",
                                   recess=0.15, frame_mat="DarkMetalFrameDE")
            else:
                bh.add_window_grid(str(i), floors=[0, 1, 2, 3, 4], bays=bays, style="casement_de",
                                   recess=0.15, frame_mat="DarkMetalFrameDE")
    bh.flush_faces()
    # entrance on face 1 (north, along street)
    fr1 = bh.faces["1"]
    bh.add_entry_door("1", center_u=float(fr1["L"]) * 0.42, width=1.6, height=2.45,
                      frame_mat="DarkMetalFrameDE", with_canopy=True)
    # sign band above entrance
    emit_sign_band(scene, fr1, float(fr1["L"]) * 0.42, min(11.5, float(fr1["L"]) - 2.5),
                   bh.plinth_top_y + 3.25, 0.80, "SVLFG BILDUNGSZENTRUM", (22, 58, 94), (245, 247, 250))
    # compact windows on small remaining outer faces
    for i in range(bh.n_edges):
        if i in chosen:
            continue
        fr = bh.faces[str(i)]
        L = float(fr["L"])
        if L < 6.0 or L >= 9.0:
            continue
        emit_compact_windows_safe(scene, bh, str(i), floors=5, bays=1, frame_mat="DarkMetalFrameDE")
    # flat-roof penthouse / HVAC
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    cxm, czm = sum(xs) / len(xs), sum(zs) / len(zs)
    y_top = bh.eave_y + 0.45
    add_world_box(scene, cxm - 3.0, y_top - 0.2, czm - 2.2, cxm + 3.0, y_top + 2.4, czm + 2.2,
                  "plaster_grey_de", skip_bottom=False)
    add_world_box(scene, cxm - 2.4, y_top + 2.4, czm - 1.6, cxm + 2.4, y_top + 2.62, czm + 1.6,
                  "roof_metal_de", skip_bottom=False)
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
    return bh


def build_stamm_wilhelm_busch(scene, bbox, bld, b_boxes):
    """Stamm Wilhelm Busch stone tower/pavilion on exact oriented footprint w/ hip slate roof."""
    poly = bld["polygon_world"]
    _c, m = kbk.oriented_rect_from_poly(poly)
    center = (float(m["cx"]), float(m["cz"]))
    yaw = float(m["yaw_rad"])
    L, W = float(m["length"]), float(m["width"])
    bh = compact_wing(scene, bbox, center, yaw, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, 10.65, "hip",
                      "roof_slate_de", "stone_wall_de", "stamm_wilhelm_busch", bay_spacing=2.8,
                      primary_dir=(-0.26, 0.96), with_door=True, chimney=False, b_boxes=b_boxes)
    if bh is not None:
        add_roof_clutter(scene, bh, seed=65, wall_mat="stone_wall_de")
        # small fascia sign on door face
        fk = _face_towards(bh, -0.26, 0.96)
        fr = bh.faces[fk]
        if float(fr["L"]) >= 3.4:
            emit_sign_band(scene, fr, float(fr["L"]) * 0.5, min(3.2, float(fr["L"]) - 0.7),
                           bh.plinth_top_y + 2.95, 0.52, "STAMM WILHELM BUSCH", (40, 44, 50), (245, 243, 236))


def build_gartenbetriebshof(scene, bbox, bld, b_boxes):
    """Gartenbetriebshof Bergpark Wilhelmshoehe: 3 pitched metal halls + yard apron +
    ribbed steel garage doors + crates + depot signage (compact wings, upgraded trim)."""
    center, yaw = _uv_frame(bld)
    g1 = compact_wing(scene, bbox, center, yaw, -25.5, 13.5, -38.5, -14.0, 9.8, "gable", "roof_metal_de",
                       "plaster_grey_de", "gartenhof_south_hall", bay_spacing=4.8, primary_dir=(0.95, 0.30),
                       with_door=True, sign="GARTENBETRIEBSHOF BERG PARK", sign_bg=(24, 74, 44),
                       sign_dir=(0.95, 0.30), sign_width=13.0, canopy_width=4.0,
                       garage_specs=[((0.95, 0.30), 4)], chimney=False, b_boxes=b_boxes)
    compact_wing(scene, bbox, center, yaw, -25.5, -4.8, -14.0, 11.0, 8.6, "gable", "roof_metal_de",
                 "plaster_grey_de", "gartenhof_mid_hall", bay_spacing=4.6, primary_dir=(0.95, 0.30),
                 garage_specs=[((0.95, 0.30), 2)], chimney=False, b_boxes=b_boxes)
    compact_wing(scene, bbox, center, yaw, -3.5, 12.5, 12.0, 26.0, 7.8, "gable", "roof_metal_de",
                 "plaster_warm_de", "gartenhof_north_hall", bay_spacing=4.4, primary_dir=(0.95, 0.30),
                 with_door=True, garage_specs=[((0.95, 0.30), 1)], chimney=False, b_boxes=b_boxes)
    emit_oriented_slab(scene, bbox, center, yaw, -3.0, 12.3, -12.5, 10.5, mat="concrete_conc", top_off=0.035)
    # stacked plant crates / compost bins in yard
    for (u_c, v_c) in ((2.0, -9.0), (4.2, -9.0), (7.5, 4.5), (9.8, 4.5)):
        wx, wz = uv_to_world(center, yaw, u_c, v_c)
        if _any_asphalt(scene, wx, wz, 1.2) or _in_box_list(b_boxes, wx, wz, 0.8):
            continue
        gy = sc_gy(scene, wx, wz)
        add_world_box(scene, wx - 0.85, gy - 0.3, wz - 0.85, wx + 0.85, gy + 1.15, wz + 0.85, "plaster_warm_de")
    if g1 is not None:
        fr_e = g1.faces[_face_towards(g1, 0.95, 0.30)]
        emit_sign_band(scene, fr_e, float(fr_e["L"]) * 0.5, 10.5, g1.plinth_top_y + 3.55, 0.78,
                       "GARTENBETRIEBSHOF BERG PARK", (24, 74, 44), (246, 245, 236))


def build_nursery_hall(scene, bbox, bld, b_boxes):
    """684 m2 nursery depot hall (Ochsenallee 91 annex): long gabled metal hall with
    ribbed garage doors, strip glazing, and fresh green fascia signage."""
    poly = bld["polygon_world"]
    _c, m = kbk.oriented_rect_from_poly(poly)
    center = (float(m["cx"]), float(m["cz"]))
    yaw = float(m["yaw_rad"])
    L, W = float(m["length"]), float(m["width"])
    bh = compact_wing(scene, bbox, center, yaw, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5, 9.6, "gable",
                      "roof_metal_de", "plaster_grey_de", "gartenhof_nursery_hall", bay_spacing=5.2,
                      primary_dir=(0.36, 0.93), with_door=True, sign="BERGPARK GAERTNEREI",
                      sign_bg=(24, 74, 44), sign_dir=(0.36, 0.93), sign_width=11.0,
                      garage_specs=[((0.36, 0.93), 3)], chimney=False, b_boxes=b_boxes)
    if bh is not None:
        # ridge ventilation monitors (2 roof vents)
        cx, cz = center
        ux, uz = math.cos(yaw), math.sin(yaw)
        for u in (-14.0, 12.0):
            wx, wz = cx + ux * u, cz + uz * u
            gy = bh.eave_y + bh.roof_h * 0.55
            add_world_box(scene, wx - 1.8, gy, wz - 0.7, wx + 1.8, gy + 0.75, wz + 0.7, "GalvSteelDE", skip_bottom=False)
        emit_oriented_slab(scene, bbox, center, yaw, -L * 0.35, L * 0.35, W * 0.5 + 0.4, W * 0.5 + 4.6,
                           mat="concrete_conc", top_off=0.03)


def build_eiscafe(scene, bbox, bld, b_boxes):
    """Eiscafe im Bergpark: octagonal glazed kiosk pavilion on exact 8-pt OSM footprint,
    full curtain glazing band, wrap eave canopy, striped red/cream awnings, fascia signs."""
    poly = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    if len(poly) > 1 and poly[0] == poly[-1]:
        poly = poly[:-1]
    if len(poly) < 6:
        return None
    if not all(_in_domain(bbox, p[0], p[1], 0.5) for p in poly):
        return None
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    if any(_any_asphalt(scene, x, z, 0.45) for x, z in poly):
        return None
    bh = scene.add_building(poly, floors=1, floor_h=3.75, roof="flat", roof_mat="roof_metal_de",
                            wall_mat="plaster_cream_de", plinth_h=0.45, mask=False, collider=True,
                            name="eiscafe_im_bergpark_pavilion")
    cx = sum(xs) / len(xs)
    cz = sum(zs) / len(zs)
    n_e = bh.n_edges
    for i in range(n_e):
        fk = str(i)
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 2.2:
            continue
        uc = L * 0.5
        y0 = bh.plinth_top_y + 0.28
        y1 = bh.plinth_top_y + 2.62
        # dark frame surround + glazing band
        _emit_face_box(scene, fr, uc - 1.24, uc + 1.24, y0 - 0.14, y1 + 0.14, 0.0, 0.075, "DarkMetalFrameDE")
        _emit_face_quad(scene, fr, uc - 1.12, uc + 1.12, y0, y1, 0.085, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.46, 0.96))
        # vertical mullion
        _emit_face_box(scene, fr, uc - 0.04, uc + 0.04, y0, y1, 0.07, 0.105, "DarkMetalFrameDE")
        # wrap eave canopy (shallow, 0.55 m)
        _emit_face_box(scene, fr, 0.02, L - 0.02, bh.eave_y - 0.10, bh.eave_y + 0.08, 0.0, 0.58, "roof_metal_de")
        # striped red/cream fabric awning on 4 alternating faces
        if i % 2 == 0 and L >= 2.5:
            aw_top = y1 + 0.14
            aw_d = 0.78
            n_st = 5
            for s in range(n_st):
                ua = uc - 1.12 + (2.24 * s / n_st)
                ub = uc - 1.12 + (2.24 * (s + 1) / n_st)
                mat = "RedSteelDE" if s % 2 == 0 else "WhiteFrameDE"
                p_t0 = _face_pt(fr, ua, aw_top, 0.09)
                p_t1 = _face_pt(fr, ub, aw_top, 0.09)
                p_b0 = _face_pt(fr, ua, aw_top - 0.36, 0.09 + aw_d)
                p_b1 = _face_pt(fr, ub, aw_top - 0.36, 0.09 + aw_d)
                emit_face_w(scene, [p_t0, p_t1, p_b1, p_b0], mat, (0.0, 1.0, 0.0), uv_scale=2.0)
                _emit_face_quad(scene, fr, ua, ub, aw_top - 0.36 - 0.14, aw_top - 0.36, 0.09 + aw_d, mat)
        # fascia sign band on alternate faces
        if i % 2 == 0:
            emit_sign_band(scene, fr, uc, min(2.25, L - 0.55), bh.eave_y - 0.80, 0.46,
                           "EISCAFE IM BERG PARK", (140, 30, 32), (250, 246, 236), out_d=0.070)
        elif i % 2 == 1 and L >= 2.4:
            emit_sign_band(scene, fr, uc, min(1.9, L - 0.6), bh.eave_y - 0.78, 0.42,
                           "EIS & KAFFEE", (250, 244, 228), (120, 26, 28), out_d=0.070)
    # roof terrace mast + small extractor
    lip = scene.to_local(cx, 0.0, cz)
    zb = (bh.eave_y + 0.50) - scene.anchor_y
    scene.mesh.add_cylinder_world(lip[0], lip[1], zb, zb + 1.25, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)
    xs = [float(p[0]) for p in bh.footprint]
    zs = [float(p[1]) for p in bh.footprint]
    b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
    return bh


def build_katharinenhaus(scene, bbox, bld, b_boxes):
    """Historic 19.3 m Katharinenhaus (Schanzenstr. 71): 4 wings with true 3D recessed
    windows, projecting stringcourses, eave cornices, slate dormers, corner turret,
    verdigris copper cupola with ribbed drum, slate collar, lantern windows & 4 corner
    pinnacles; Cycle 5 adds copper downspouts, entrance pilasters/sign band & ribbed cupola."""
    center, yaw = _uv_frame(bld)
    slate = "roof_slate_de"
    # Main tall wing (5 floors; west face0 + north face3 face street/camera)
    k1 = deep_wing(scene, bbox, center, yaw, -3.9, 11.6, -6.5, 4.0, 19.27, "hip", slate, "plaster_warm_de",
                   "katharinenhaus_main", floors=5, floor_h=3.33, plinth=0.78,
                   win_bays={"0": 3, "1": 2, "2": 3, "3": 2}, recess=0.19, style="casement_de",
                   frame_mat="WhiteFrameDE",
                   shop={"face": "3", "text": "KATHARINENHAUS", "awning": None, "margin": 0.08, "frame": "DarkMetalFrameDE"},
                   door={"face": "0", "uc": 7.75, "width": 1.45, "height": 2.55, "frame": "DarkMetalFrameDE", "canopy": True},
                   string_levels=2, cornice=True,
                   dormers=[("3", 0.36, 0.64), ("0", 0.27, 0.50, 0.73)],
                   chimneys=2, trim_mat="granite_de", b_boxes=b_boxes)
    # North wing
    deep_wing(scene, bbox, center, yaw, -0.3, 11.6, 4.0, 7.0, 16.6, "hip", slate, "plaster_warm_de",
              "katharinenhaus_north_wing", floors=4, floor_h=3.50, plinth=0.78,
              win_bays={"0": 3, "1": 1, "2": 3, "3": 1}, recess=0.18,
              string_levels=2, cornice=True, chimneys=1, trim_mat="granite_de", b_boxes=b_boxes)
    # Corner turret bay (NW corner)
    deep_wing(scene, bbox, center, yaw, 1.6, 5.4, 7.0, 8.8, 17.4, "hip", slate, "plaster_warm_de",
              "katharinenhaus_turret_bay", floors=5, floor_h=2.96, plinth=0.78,
              win_bays={"0": 1, "1": 1, "2": 1, "3": 1}, recess=0.17,
              cornice=True, chimneys=0, trim_mat="granite_de", b_boxes=b_boxes)
    # South wing (lower)
    deep_wing(scene, bbox, center, yaw, -5.2, 11.6, -13.1, -6.5, 12.4, "hip", slate, "plaster_warm_de",
              "katharinenhaus_south_wing", floors=3, floor_h=3.27, plinth=0.78,
              win_bays={"0": 4, "1": 2, "2": 4, "3": 2}, recess=0.17,
              string_levels=1, cornice=True, chimneys=1, trim_mat="granite_de", b_boxes=b_boxes)
    if k1 is None:
        return
    mesh = scene.mesh
    fp = k1.footprint
    cx = sum(float(p[0]) for p in fp) / len(fp)
    cz = sum(float(p[1]) for p in fp) / len(fp)
    # ---- Verdigris copper cupola (lifted to clear the hip-roof ridge so drum + lantern windows show) ----
    top_y = k1.eave_y + k1.roof_h * 0.78
    r_drum = 2.28
    drum_h = 2.55
    lc = scene.to_local(cx, 0.0, cz)
    z0 = (top_y - 0.7) - scene.anchor_y
    dseg = 16
    mesh.add_cylinder_world(lc[0], lc[1], z0, z0 + 0.7 + drum_h, r_drum, "CupolaCopperDE", segs=dseg, cap_top=True, cap_bottom=False)
    mesh.add_cylinder_world(lc[0], lc[1], z0 + 0.55 + drum_h, z0 + 0.75 + drum_h, r_drum + 0.18, "DarkMetalFrameDE", segs=dseg, cap_top=True, cap_bottom=True)
    # slate weathering collar / skirt where copper drum emerges from hip roof
    sk_bot_y = top_y - 1.15
    sk_top_y = top_y + 0.42
    ring_b, ring_t = [], []
    for k in range(dseg):
        ang = 2.0 * math.tau * k / dseg
        ring_b.append(scene.to_local(cx + 3.35 * math.cos(ang), sk_bot_y, cz + 3.35 * math.sin(ang)))
        ring_t.append(scene.to_local(cx + (r_drum + 0.10) * math.cos(ang), sk_top_y, cz + (r_drum + 0.10) * math.sin(ang)))
    for k in range(dseg):
        k2 = (k + 1) % dseg
        mesh.add_face([mesh.add_vert(*ring_b[k]), mesh.add_vert(*ring_b[k2]), mesh.add_vert(*ring_t[k2]), mesh.add_vert(*ring_t[k])],
                      slate, uvs=[(k * 0.35, 0.0), ((k + 1) * 0.35, 0.0), ((k + 1) * 0.35, 0.55), (k * 0.35, 0.55)], smooth=True)
    # 8 lantern windows with copper surrounds + 8 vertical standing-seam ribs on drum
    for k in range(8):
        ang = 2.0 * math.tau * k / 8.0
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        wx = cx + (r_drum + 0.05) * nx_
        wz = cz + (r_drum + 0.05) * nz_
        hw = 0.27
        y_lo, y_hi = top_y + 0.72, top_y + 1.98
        pts_w = [
            (wx - tx_ * hw, y_lo, wz - tz_ * hw),
            (wx + tx_ * hw, y_lo, wz + tz_ * hw),
            (wx + tx_ * hw, y_hi, wz + tz_ * hw),
            (wx - tx_ * hw, y_hi, wz - tz_ * hw),
        ]
        lp4 = [scene.to_local(*p_) for p_ in pts_w]
        e1 = (lp4[1][0] - lp4[0][0], lp4[1][1] - lp4[0][1], lp4[1][2] - lp4[0][2])
        e2 = (lp4[3][0] - lp4[0][0], lp4[3][1] - lp4[0][1], lp4[3][2] - lp4[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * nx_ + fny * (-nz_) >= 0.0:
            mesh.add_face([mesh.add_vert(*p_) for p_ in lp4], "THA7WindowAtlasDE", uvs=[(0.0, 0.0), (0.6, 0.0), (0.6, 1.0), (0.0, 1.0)])
        else:
            mesh.add_face([mesh.add_vert(*p_) for p_ in (lp4[0], lp4[3], lp4[2], lp4[1])], "THA7WindowAtlasDE", uvs=[(0.0, 0.0), (0.0, 1.0), (0.6, 1.0), (0.6, 0.0)])
        # slim copper mullion + projecting sill/lintel (adds depth to lantern)
        add_world_box(scene, wx - tx_ * 0.03 + nx_ * 0.02, y_lo, wz - tz_ * 0.03 + nz_ * 0.02,
                      wx + tx_ * 0.03 + nx_ * 0.09, y_hi, wz + tz_ * 0.03 + nz_ * 0.09, "DarkMetalFrameDE", uv_scale=1.5)
        add_world_box(scene, wx - tx_ * 0.36 - nx_ * 0.03, y_lo - 0.10, wz - tz_ * 0.36 - nz_ * 0.03,
                      wx + tx_ * 0.36 + nx_ * 0.14, y_lo + 0.01, wz + tz_ * 0.36 + nz_ * 0.14, "granite_de", uv_scale=1.5)
        # rib between windows (22.5 deg offset)
        ang2 = ang + math.tau / 16.0
        rx_, rz_ = math.cos(ang2), math.sin(ang2)
        rbx, rbz = cx + rx_ * (r_drum + 0.015), cz + rz_ * (r_drum + 0.015)
        rtx_, rtz_ = -rz_, rx_
        add_world_box(scene, rbx - rtx_ * 0.055, top_y + 0.50, rbz - rtz_ * 0.055,
                      rbx + rtx_ * 0.055 + rx_ * 0.09, top_y + 2.42, rbz + rtz_ * 0.055 + rz_ * 0.09,
                      "CupolaCopperDE", uv_scale=1.5)
    dome_base_l = z0 + 0.72 + drum_h
    add_hemispherical_dome_ring(scene, lc[0], lc[1], dome_base_l, r_drum + 0.24, "CupolaCopperDE", segs=dseg)
    # standing-seam dome ribs radiating from lantern base (8 ribs)
    for k in range(8):
        ang = 2.0 * math.tau * k / 8.0
        a0x, a0z = cx + (r_drum + 0.26) * math.cos(ang), cz + (r_drum + 0.26) * math.sin(ang)
        a1x, a1z = cx + 0.82 * math.cos(ang), cz + 0.82 * math.sin(ang)
        y_a = dome_base_l + scene.anchor_y + 0.04
        y_b = dome_base_l + scene.anchor_y + r_drum * 0.78
        emit_face_w(scene, [(a0x, y_a, a0z), (a1x, y_b, a1z), (a1x, y_b + 0.10, a1z), (a0x, y_a + 0.10, a0z)],
                    "CupolaCopperDE", (math.cos(ang), 0.55, math.sin(ang)), uv_scale=1.2)
    lan_base = dome_base_l + r_drum * 0.95
    lan_h = 1.05
    mesh.add_cylinder_world(lc[0], lc[1], lan_base - 0.05, lan_base + lan_h, 0.74, "CupolaCopperDE", segs=12, cap_top=True)
    # lantern glazing panes between 8 copper mullions
    for k in range(8):
        ang = 2.0 * math.tau * (k + 0.5) / 8.0
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        wx = cx + 0.755 * nx_
        wz = cz + 0.755 * nz_
        hw = 0.19
        y_lo = lan_base + scene.anchor_y + 0.16
        y_hi = lan_base + scene.anchor_y + lan_h - 0.16
        pts_w = [(wx - tx_ * hw, y_lo, wz - tz_ * hw), (wx + tx_ * hw, y_lo, wz + tz_ * hw),
                 (wx + tx_ * hw, y_hi, wz + tz_ * hw), (wx - tx_ * hw, y_hi, wz - tz_ * hw)]
        lp4 = [scene.to_local(*p_) for p_ in pts_w]
        e1 = (lp4[1][0] - lp4[0][0], lp4[1][1] - lp4[0][1], lp4[1][2] - lp4[0][2])
        e2 = (lp4[3][0] - lp4[0][0], lp4[3][1] - lp4[0][1], lp4[3][2] - lp4[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * nx_ + fny * (-nz_) >= 0.0:
            mesh.add_face([mesh.add_vert(*p_) for p_ in lp4], "THA7WindowAtlasDE", uvs=[(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)])
        else:
            mesh.add_face([mesh.add_vert(*p_) for p_ in (lp4[0], lp4[3], lp4[2], lp4[1])], "THA7WindowAtlasDE", uvs=[(0.0, 0.0), (0.0, 1.0), (0.5, 1.0), (0.5, 0.0)])
    add_hemispherical_dome_ring(scene, lc[0], lc[1], lan_base + lan_h, 0.86, "CupolaCopperDE", segs=10)
    mast_base = lan_base + lan_h + 0.80
    mesh.add_cylinder_world(lc[0], lc[1], mast_base - 0.30, mast_base + 2.3, 0.060, "DarkMetalFrameDE", segs=6, cap_top=True)
    # copper finial ball + weathervane cross-bar (mast_base is local z; world y = mast_base + anchor_y)
    m_wy = mast_base + scene.anchor_y
    add_world_box(scene, cx - 0.14, m_wy + 2.30, cz - 0.14, cx + 0.14, m_wy + 2.58, cz + 0.14, "CupolaCopperDE", uv_scale=1.0)
    add_world_box(scene, cx - 0.55, m_wy + 1.72, cz - 0.035, cx + 0.55, m_wy + 1.80, cz + 0.035, "DarkMetalFrameDE", uv_scale=1.2)
    # 4 corner pinnacles on main roof corners
    for (pfx, pfz) in ((float(p[0]), float(p[1])) for p in fp):
        px = pfx + (cx - pfx) * 0.07
        pz = pfz + (cz - pfz) * 0.07
        lp = scene.to_local(px, 0.0, pz)
        zb = (k1.eave_y - 0.15) - scene.anchor_y
        mesh.add_cylinder_world(lp[0], lp[1], zb, zb + 2.6, 0.42, "CupolaCopperDE", segs=8, cap_top=True)
        add_hemispherical_dome_ring(scene, lp[0], lp[1], zb + 2.55, 0.48, "CupolaCopperDE", segs=8)
        mesh.add_cylinder_world(lp[0], lp[1], zb + 3.1, zb + 4.4, 0.04, "DarkMetalFrameDE", segs=5, cap_top=True)
    # ---- Cycle 5: copper rain downspouts at main wing outer corners ----
    for fk_c in ("0", "1", "2", "3"):
        frc = k1.faces[fk_c]
        Lc = float(frc["L"])
        for uc in (0.35, Lc - 0.35):
            wx = frc["p0"][0] + frc["ux"] * uc + frc["nx"] * 0.11
            wz = frc["p0"][1] + frc["uz"] * uc + frc["nz"] * 0.11
            y_bot = (k1.plinth_top_y - 0.55)
            y_top_d = k1.eave_y - 0.10
            lp = scene.to_local(wx, 0.0, wz)
            mesh.add_cylinder_world(lp[0], lp[1], y_bot - scene.anchor_y, y_top_d - scene.anchor_y, 0.052, "CupolaCopperDE", segs=6, cap_top=True)
            # upper gutter funnel + two wall brackets
            add_world_box(scene, wx - 0.10, y_top_d - 0.12, wz - 0.10, wx + 0.10, y_top_d + 0.10, wz + 0.10, "CupolaCopperDE", uv_scale=1.2)
            for yb_ in (k1.plinth_top_y + 1.2, k1.plinth_top_y + 4.9, k1.plinth_top_y + 8.6):
                add_world_box(scene, wx - 0.08, yb_, wz - 0.08, wx + 0.08, yb_ + 0.07, wz + 0.08, "DarkMetalFrameDE", uv_scale=1.5)
    # ---- Cycle 5: entrance pilasters, granite hood, name sign, landing & cheek walls on west face0 (uc 7.75) ----
    fr_w = k1.faces["0"]
    Lw = float(fr_w["L"])
    uc_d = 7.75
    y_d0 = k1.plinth_top_y
    _emit_face_box(scene, fr_w, uc_d - 1.04, uc_d - 0.86, y_d0, y_d0 + 2.92, 0.0, 0.17, "granite_de")
    _emit_face_box(scene, fr_w, uc_d + 0.86, uc_d + 1.04, y_d0, y_d0 + 2.92, 0.0, 0.17, "granite_de")
    _emit_face_box(scene, fr_w, uc_d - 1.14, uc_d + 1.14, y_d0 + 2.88, y_d0 + 3.14, 0.0, 0.24, "granite_de")
    _emit_face_box(scene, fr_w, uc_d - 1.22, uc_d + 1.22, y_d0 + 3.14, y_d0 + 3.24, 0.0, 0.30, "granite_de")
    key_kh = scene.mat_bank.make_shop_sign_tex("KATHARINENHAUS", bg_rgb=(36, 42, 38), fg_rgb=(244, 234, 206))
    # name band above the door hood / belt stringcourse (clear of floor-1 sills)
    _emit_face_box(scene, fr_w, uc_d - 1.66, uc_d + 1.66, y_d0 + 3.44, y_d0 + 3.94, -0.01, 0.075, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr_w, uc_d - 1.58, uc_d + 1.58, y_d0 + 3.50, y_d0 + 3.88, 0.085, key_kh, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # bronze house plaque near west entrance
    _emit_face_box(scene, fr_w, uc_d + 1.42, uc_d + 2.14, y_d0 + 1.55, y_d0 + 1.95, 0.0, 0.06, "DarkMetalFrameDE")
    # stone landing slab + two stepped cheek blocks (grounded/buried)
    land_y = sc_gy(scene, fr_w["p0"][0] + fr_w["ux"] * uc_d + fr_w["nx"] * 1.0, fr_w["p0"][1] + fr_w["uz"] * uc_d + fr_w["nz"] * 1.0) + 0.03
    def _fr_world(u_, y_, d_):
        return (fr_w["p0"][0] + fr_w["ux"] * u_ + fr_w["nx"] * d_, y_, fr_w["p0"][1] + fr_w["uz"] * u_ + fr_w["nz"] * d_)
    # landing slab top quad (u uc±1.25, d 0..1.35)
    lp0 = scene.to_local(*_fr_world(uc_d - 1.25, land_y, 0.0))
    lp1 = scene.to_local(*_fr_world(uc_d + 1.25, land_y, 0.0))
    lp2 = scene.to_local(*_fr_world(uc_d + 1.25, land_y, 1.35))
    lp3 = scene.to_local(*_fr_world(uc_d - 1.25, land_y, 1.35))
    mesh.add_quad_auto_uv(lp0, lp1, lp2, lp3, "granite_de", uv_scale=1.4, force_up=True)
    # landing sides buried
    for (ua, da, ub, db, nn) in ((uc_d - 1.25, 0.0, uc_d - 1.25, 1.35, -1.0), (uc_d + 1.25, 0.0, uc_d + 1.25, 1.35, 1.0),
                                 (uc_d - 1.25, 1.35, uc_d + 1.25, 1.35, 0.0)):
        wa = _fr_world(ua, land_y, da); wb = _fr_world(ub, land_y, db)
        wa_b = (wa[0], land_y - 0.85, wa[2]); wb_b = (wb[0], land_y - 0.85, wb[2])
        if nn == 0.0:
            en = (fr_w["nx"], 0.0, fr_w["nz"])
        else:
            en = (fr_w["ux"] * nn, 0.0, fr_w["uz"] * nn)
        emit_face_w(scene, [wa_b, wb_b, wb, wa], "granite_de", en, uv_scale=1.4)
    # cheek walls flanking door (granite)
    for sgn in (-1.0, 1.0):
        u_c = uc_d + sgn * 0.98
        c0 = _fr_world(u_c - 0.14, 0.0, 0.05); c1 = _fr_world(u_c + 0.14, 0.0, 0.05)
        c2 = _fr_world(u_c + 0.14, 0.0, 1.28); c3 = _fr_world(u_c - 0.14, 0.0, 1.28)
        y_h = land_y + 0.46
        y_b = land_y - 0.75
        add_world_box(scene, min(c0[0], c1[0], c2[0], c3[0]), y_b, min(c0[2], c1[2], c2[2], c3[2]),
                      max(c0[0], c1[0], c2[0], c3[0]), y_h, max(c0[2], c1[2], c2[2], c3[2]), "granite_de", uv_scale=1.4, skip_bottom=False)
        # stone ball on cheek post
        mx_, mz_ = (c0[0] + c2[0]) * 0.5, (c0[2] + c2[2]) * 0.5
        lpb = scene.to_local(mx_, y_h + 0.16, mz_)
        # simple 8-seg sphere-ish via two cylinders
        mesh.add_cylinder_world(lpb[0], lpb[1], y_h - scene.anchor_y + 0.14, y_h - scene.anchor_y + 0.34, 0.17, "granite_de", segs=8, cap_top=True)
    # gravel forecourt apron (small paver pad in front of landing)
    ap_w = 8.6
    p0 = _fr_world(uc_d - ap_w * 0.5, 0.0, 2.0); p1 = _fr_world(uc_d + ap_w * 0.5, 0.0, 2.0)
    p2 = _fr_world(uc_d + ap_w * 0.5, 0.0, 4.2); p3 = _fr_world(uc_d - ap_w * 0.5, 0.0, 4.2)
    if not any(_any_asphalt(scene, q[0], q[2], 0.45) for q in (p0, p1, p2, p3)):
        ys_a = [sc_gy(scene, q[0], q[2]) for q in (p0, p1, p2, p3, _fr_world(uc_d, 0.0, 3.1))]
        yt_a = max(ys_a) + 0.035
        yb_a = min(ys_a) - 0.55
        cps = [p0, p1, p2, p3]
        lps = [scene.to_local(q[0], yt_a, q[2]) for q in cps]
        mesh.add_quad_auto_uv(lps[0], lps[1], lps[2], lps[3], "block_warm_de", uv_scale=1.6, force_up=True)
        for k_ in range(4):
            k2_ = (k_ + 1) % 4
            qa, qb = cps[k_], cps[k2_]
            nxa_, nza_ = (qb[2] - qa[2]), -(qb[0] - qa[0])
            nl_ = math.hypot(nxa_, nza_) or 1.0
            emit_face_w(scene, [(qa[0], yb_a, qa[2]), (qb[0], yb_a, qb[2]), (qb[0], yt_a, qb[2]), (qa[0], yt_a, qa[2])],
                        "granite_de", (nxa_ / nl_, 0.0, nza_ / nl_), uv_scale=1.4)


def build_herkulesblick(scene, bbox, bld, b_boxes):
    """Zum Herkulesblick hotel/gausthaus: 4 wings with true 3D recessed windows,
    balconies on north street facade, glazed restaurant shopfront + red awning &
    'ZUM HERKULESBLICK' fascia on south street face0 and on the visible east bay of
    north face2 of the west wing (clear of the street-tree canopy), slate/clay roofs, dormers."""
    center, yaw = _uv_frame(bld)
    clay = "roof_clay_de"
    # Main wing (north face2 L=12 faces Zum Berggarten; south face0 L=12; bays 3)
    deep_wing(scene, bbox, center, yaw, 3.3, 15.3, -6.0, 2.4, 10.65, "hip", clay, "plaster_warm_de",
              "herkulesblick_main", floors=3, floor_h=2.68, plinth=0.72,
              win_bays={"0": 3, "1": 2, "2": 3, "3": 2}, recess=0.16, style="casement_de",
              frame_mat="WhiteFrameDE",
              balconies=[{"face": "2", "bays": [1], "floors": [1, 2], "depth": 1.05, "style": "chamfered_concrete", "parapet_h": 0.95}],
              shop={"face": "0", "text": "ZUM HERKULESBLICK", "awning": (156, 34, 26), "margin": 0.07, "ground_h": 2.30, "frame": "DarkMetalFrameDE"},
              string_levels=1, cornice=True, dormers=[("2", 0.36, 0.64), ("0", 0.5)], chimneys=2, b_boxes=b_boxes)
    # West wing: full-width glazed restaurant front on north face2; custom Cycle 5 shifted
    # red awning + 'ZUM HERKULESBLICK' cream-on-garnet fascia placed on visible east bay u 0.55..5.55
    # (clear of street-tree canopy), plus south face0 shopfront.
    w2 = deep_wing(scene, bbox, center, yaw, -8.8, 3.3, -4.2, 2.4, 9.6, "gable", clay, "plaster_warm_de",
                   "herkulesblick_west", floors=2, floor_h=3.50, plinth=0.72,
                   win_bays={"0": 3, "1": 2, "2": 3, "3": 2}, recess=0.15,
                   shop={"face": "2", "text": None, "awning": None, "margin": 0.035, "ground_h": 2.85, "frame": "DarkMetalFrameDE"},
                   shop2={"face": "0", "text": "ZUM HERKULESBLICK", "awning": (156, 34, 26), "margin": 0.07, "ground_h": 2.85, "frame": "DarkMetalFrameDE"},
                   string_levels=1, cornice=True, dormers=[("2", 0.30, 0.70)], chimneys=1, b_boxes=b_boxes)
    if w2 is not None:
        fr = w2.faces["2"]
        u0_s, u1_s = 0.55, 5.55
        y_gl_top = w2.plinth_top_y + 0.05 + (2.85 - 0.60)
        # fascia band box (anthracite) + warm cream/garnet sign texture
        f_y0 = y_gl_top + 0.02
        f_y1 = f_y0 + 0.76
        _emit_face_box(scene, fr, u0_s - 0.06, u1_s + 0.06, f_y0 - 0.05, f_y1 + 0.05, -0.02, 0.085, "DarkMetalFrameDE")
        key_hb = scene.mat_bank.make_shop_sign_tex("ZUM HERKULESBLICK", bg_rgb=(176, 44, 30), fg_rgb=(255, 248, 230))
        _emit_face_quad(scene, fr, u0_s, u1_s, f_y0, f_y1, 0.095, key_hb, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # projecting sloped red fabric awning below fascia (clear of canopy), with underside + valance
        aw_d = 1.02
        aw_h = 0.36
        aw_y = f_y0 - 0.02
        p0_t = scene.to_local(*_face_pt(fr, u0_s + 0.08, aw_y, 0.07))
        p1_t = scene.to_local(*_face_pt(fr, u1_s - 0.08, aw_y, 0.07))
        p2_b = scene.to_local(*_face_pt(fr, u1_s - 0.08, aw_y - aw_h, 0.07 + aw_d))
        p3_b = scene.to_local(*_face_pt(fr, u0_s + 0.08, aw_y - aw_h, 0.07 + aw_d))
        e1 = (p1_t[0] - p0_t[0], p1_t[1] - p0_t[1], p1_t[2] - p0_t[2])
        e2 = (p3_b[0] - p0_t[0], p3_b[1] - p0_t[1], p3_b[2] - p0_t[2])
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        top_pts = (p0_t, p1_t, p2_b, p3_b) if nz_ >= 0.0 else (p0_t, p3_b, p2_b, p1_t)
        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in top_pts], "RedSteelDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (p0_t, p1_t, p2_b, p3_b)[::-1]], "RedSteelDE", smooth=False)
        p2_v = scene.to_local(*_face_pt(fr, u1_s - 0.08, aw_y - aw_h - 0.15, 0.07 + aw_d))
        p3_v = scene.to_local(*_face_pt(fr, u0_s + 0.08, aw_y - aw_h - 0.15, 0.07 + aw_d))
        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (p3_b, p2_b, p2_v, p3_v)], "RedSteelDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (p3_b, p2_b, p2_v, p3_v)][::-1], "RedSteelDE", smooth=False)
        # side triangular gussets of awning (red)
        for (ut_, sg_) in ((u0_s + 0.08, -1.0), (u1_s - 0.08, 1.0)):
            t_top = scene.to_local(*_face_pt(fr, ut_, aw_y, 0.07))
            t_bot = scene.to_local(*_face_pt(fr, ut_, aw_y - aw_h, 0.07 + aw_d))
            t_wl = scene.to_local(*_face_pt(fr, ut_, aw_y, 0.0))
            ps = [t_top, t_bot, t_wl]
            scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in ps], "RedSteelDE", uvs=[(0, 0), (1, 0), (0, 1)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in ps[::-1]], "RedSteelDE", uvs=[(0, 0), (0, 1), (1, 0)], smooth=False)
        # projecting wrought-iron bracket signboard on east corner (readable both north & south)
        bx_ = fr["p0"][0] + fr["nx"] * 0.82
        bz_ = fr["p0"][1] + fr["nz"] * 0.82
        by_ = f_y1 + 0.48
        add_world_box(scene, bx_ - 0.62, by_ + 0.54, bz_ - 0.03, bx_ + 0.62, by_ + 0.60, bz_ + 0.03, "DarkMetalFrameDE", uv_scale=1.5)
        add_world_box(scene, bx_ - 0.60, by_ + 0.10, bz_ - 0.035, bx_ + 0.60, by_ + 0.56, bz_ + 0.035, "DarkMetalFrameDE", uv_scale=1.5)
        for dz_s in (-0.042, 0.042):
            # north face: viewer looking +z has right = -x; south face: right = +x
            xa, xb_ = (bx_ + 0.56, bx_ - 0.56) if dz_s < 0 else (bx_ - 0.56, bx_ + 0.56)
            q_pts = [(xa, by_ + 0.14, bz_ + dz_s), (xb_, by_ + 0.14, bz_ + dz_s),
                     (xb_, by_ + 0.52, bz_ + dz_s), (xa, by_ + 0.52, bz_ + dz_s)]
            emit_face_w(scene, q_pts, key_hb, (0.0, 0.0, 1.0 if dz_s > 0 else -1.0),
                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # NW rear wing
    deep_wing(scene, bbox, center, yaw, -6.8, 2.1, 2.4, 5.0, 8.7, "hip", clay, "plaster_cream_de",
              "herkulesblick_nw", floors=2, floor_h=3.05, plinth=0.72,
              win_bays={"0": 2, "1": 1, "2": 2, "3": 1}, recess=0.14,
              cornice=True, chimneys=1, b_boxes=b_boxes)
    # NE wing
    deep_wing(scene, bbox, center, yaw, 2.1, 6.1, 2.4, 7.5, 9.3, "gable", clay, "plaster_warm_de",
              "herkulesblick_ne", floors=2, floor_h=3.35, plinth=0.72,
              win_bays={"0": 1, "1": 1, "2": 1, "3": 1}, recess=0.14,
              cornice=True, chimneys=1, b_boxes=b_boxes)


def add_hemispherical_dome_ring(scene, c_lx, c_ly, base_z, radius, mat, segs=12):
    rings = [(radius, 0.0), (radius * 0.92, radius * 0.38), (radius * 0.68, radius * 0.72),
             (radius * 0.35, radius * 0.94)]
    ring_verts = []
    for r, dz in rings:
        rv = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            rv.append(scene.mesh.add_vert(c_lx + r * math.cos(ang), c_ly + r * math.sin(ang), base_z + dz))
        ring_verts.append(rv)
    for ri in range(len(rings) - 1):
        ra, rb = ring_verts[ri], ring_verts[ri + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            scene.mesh.add_face((ra[k], ra[k2], rb[k2], rb[k]), mat, smooth=True)
    apex = scene.mesh.add_vert(c_lx, c_ly, base_z + radius * 1.02)
    top = ring_verts[-1]
    for k in range(segs):
        k2 = (k + 1) % segs
        scene.mesh.add_face((top[k], top[k2], apex), mat)


# ---------------------------------------------------------------------------
# Details (props, hubs, signs, crosswalks)
# ---------------------------------------------------------------------------

# Cycle 4 per-block hedge/fence run targets (total ~66 runs; 3:1 hedge:fence)
# Cycle 5: number of additional villas per block promoted to 1 deep-recessed street facade
DEEP_N = {
    "ks065_nw_campus_s": 4, "ks065_ne_herkules": 3, "ks065_ne_south": 4,
    "ks065_w_ochsen_n": 4, "ks065_w_ochsen_m": 4, "ks065_w_ochsen_s": 3,
    "ks065_mid_prinz_w": 4, "ks065_mid_prinz_e": 3, "ks065_mid_schanz_nw": 4,
    "ks065_mid_schanz_ne": 3, "ks065_mid_schanz_m": 3, "ks065_mid_schanz_s": 4,
    "ks065_se_stahlberg_n": 4, "ks065_se_katharinen": 1, "ks065_se_bergpark_s": 4,
}

HEDGE_RUNS = {
    "ks065_nw_park": 4, "ks065_nw_svlfg": 3, "ks065_nw_campus_n": 5, "ks065_nw_campus_s": 5,
    "ks065_ne_herkules": 5, "ks065_ne_south": 5, "ks065_w_ochsen_n": 5, "ks065_w_ochsen_m": 9,
    "ks065_w_ochsen_s": 9, "ks065_mid_prinz_w": 4, "ks065_mid_prinz_e": 8,
    "ks065_mid_schanz_nw": 4, "ks065_mid_schanz_ne": 5, "ks065_mid_schanz_m": 8,
    "ks065_mid_schanz_s": 6, "ks065_se_stahlberg_n": 6, "ks065_se_stahlberg_s": 5,
    "ks065_se_katharinen": 3, "ks065_se_bergpark_s": 6,
}

# Cycle 4 extra street furniture sites per block (benches get flat-graded; planters/bikes)
EXTRA_PROPS = {
    "ks065_nw_park": {
        "benches": [(1545.0, -7138.0, 0.3), (1533.0, -7130.0, 1.5), (1775.0, -7150.0, 0.6), (1700.0, -7292.0, 0.0)],
        "planters": [(1542.0, -7126.0, 0.2), (1600.0, -7200.0, 0.0)],
        "bikes": [(1568.0, -7220.0, 20.0, 3), (1700.0, -7280.0, 60.0, 3)],
    },
    "ks065_nw_svlfg": {
        "benches": [(1926.0, -7242.0, 1.5), (1922.0, -7230.0, 1.5), (1958.0, -7234.0, 0.0)],
        "planters": [(1929.0, -7249.0, 0.0), (1916.0, -7230.0, 0.3), (1940.0, -7290.0, 0.1)],
        "bikes": [(1920.0, -7249.0, 15.0, 4), (1962.0, -7230.0, 90.0, 3)],
    },
    "ks065_nw_campus_n": {
        "benches": [(1967.0, -7226.0, 0.0), (1990.0, -7206.0, 1.2), (1985.0, -7170.0, 0.0)],
        "planters": [(1960.0, -7225.0, 0.0), (1998.0, -7143.0, 0.4)],
        "bikes": [(1935.0, -7142.0, 0.0, 3), (1992.0, -7175.0, 20.0, 3)],
    },
    "ks065_nw_campus_s": {
        "benches": [(2008.0, -7482.0, 1.5), (2042.0, -7522.0, 0.4), (2070.0, -7560.0, 0.2), (1900.0, -7452.0, 0.0)],
        "planters": [(2010.0, -7486.0, 0.0), (2046.0, -7526.0, 0.3)],
        "bikes": [(2014.0, -7458.0, 10.0, 3), (2066.0, -7566.0, 40.0, 3)],
    },
    "ks065_ne_herkules": {
        "benches": [(2166.0, -7512.0, 3.14)],
        "planters": [],
        "bikes": [(2154.0, -7510.0, 5.0, 3)],
    },
    "ks065_ne_south": {
        "benches": [(2226.0, -7582.0, 1.5), (2318.0, -7602.0, 0.0), (2260.0, -7625.0, 0.5)],
        "planters": [(2230.0, -7586.0, 0.0), (2312.0, -7606.0, 0.3)],
        "bikes": [(2240.0, -7602.0, 90.0, 3)],
    },
    "ks065_w_ochsen_n": {
        "benches": [(1866.0, -7722.0, 1.2), (1878.0, -7812.0, 0.5), (1660.0, -7758.0, 0.3)],
        "planters": [(1862.0, -7718.0, 0.3), (1876.0, -7808.0, 0.5)],
        "bikes": [(1878.0, -7784.0, 80.0, 3)],
    },
    "ks065_w_ochsen_m": {
        "benches": [(1844.0, -7896.0, 1.2), (1894.0, -7958.0, 1.57), (1682.0, -7932.0, 0.3), (1760.0, -7990.0, 0.0)],
        "planters": [(1838.0, -7892.0, 0.3), (1890.0, -7962.0, 0.5), (1888.0, -7912.0, 0.2)],
        "bikes": [(1892.0, -7946.0, 80.0, 3), (1684.0, -7938.0, 30.0, 3)],
    },
    "ks065_w_ochsen_s": {
        "benches": [(1676.0, -8116.0, 0.5), (1704.0, -8140.0, 0.3), (1864.0, -8166.0, 0.0)],
        "hub_benches": [(1682.0, -8122.0, 10.0), (1662.0, -8120.0, 10.0), (1674.0, -8108.0, 5.0), (1658.0, -8126.0, 80.0)],
        "planters": [(1682.0, -8116.0, 0.0), (1686.0, -8134.0, 0.5)],
        "bikes": [(1680.0, -8122.0, 80.0, 3), (1706.0, -8148.0, 20.0, 3)],
    },
    "ks065_mid_prinz_w": {
        "benches": [(2046.0, -7788.0, 1.5), (2092.0, -7906.0, 0.4), (2032.0, -7818.0, 0.0), (2074.0, -7872.0, 0.3)],
        "planters": [(2050.0, -7792.0, 0.0), (2096.0, -7910.0, 0.3), (2028.0, -7904.0, 0.5)],
        "bikes": [(2040.0, -7778.0, 160.0, 3), (2078.0, -7860.0, 20.0, 3)],
    },
    "ks065_mid_prinz_e": {
        "benches": [(2148.0, -7790.0, 1.5), (2208.0, -7828.0, 0.4), (2182.0, -7808.0, 0.0), (2156.0, -7850.0, 0.2)],
        "planters": [(2152.0, -7794.0, 0.0), (2212.0, -7832.0, 0.3)],
        "bikes": [(2158.0, -7804.0, 160.0, 3), (2216.0, -7852.0, 20.0, 3)],
    },
    "ks065_mid_schanz_nw": {
        "benches": [(2003.0, -7998.0, 0.4), (2052.0, -7988.0, 1.5), (2052.0, -8032.0, 0.2)],
        "planters": [(2007.0, -8002.0, 0.0), (2056.0, -7992.0, 0.3)],
        "bikes": [(2012.0, -8006.0, 90.0, 3)],
    },
    "ks065_mid_schanz_ne": {
        "benches": [(2158.0, -8003.0, 1.5), (2212.0, -7993.0, 0.4), (2170.0, -8005.0, 0.2)],
        "planters": [(2162.0, -8007.0, 0.0), (2216.0, -7997.0, 0.3)],
        "bikes": [(2188.0, -8002.0, 95.0, 3)],
    },
    "ks065_mid_schanz_m": {
        "benches": [(1978.0, -8066.0, 0.5), (2006.0, -8084.0, 3.6), (2092.0, -8083.0, 0.2), (2120.0, -8108.0, 0.0)],
        "hub_benches": [(2000.0, -8088.0, 5.0), (1984.0, -8066.0, 5.0), (2008.0, -8078.0, 5.0), (1994.0, -8084.0, 175.0)],
        "planters": [(1974.0, -8062.0, 0.0), (1992.0, -8060.0, 0.3), (2006.0, -8088.0, 0.5), (2014.0, -8112.0, 0.2)],
        "bikes": [(2010.0, -8072.0, 80.0, 3), (2016.0, -8114.0, 60.0, 3)],
    },
    "ks065_mid_schanz_s": {
        "benches": [(2008.0, -8198.0, 1.5), (2077.0, -8208.0, 0.4), (2024.0, -8206.0, 0.0)],
        "planters": [(2012.0, -8202.0, 0.0), (2081.0, -8212.0, 0.3)],
        "bikes": [(2026.0, -8208.0, 90.0, 3)],
    },
    "ks065_se_stahlberg_n": {
        "benches": [(2308.0, -7728.0, 1.57), (2364.0, -7758.0, 0.0), (2282.0, -7706.0, 0.0)],
        "planters": [(2312.0, -7732.0, 0.2), (2368.0, -7762.0, 0.4)],
        "bikes": [(2302.0, -7714.0, 90.0, 3)],
    },
    "ks065_se_stahlberg_s": {
        "benches": [(2303.0, -7888.0, 0.4), (2358.0, -7928.0, 1.5), (2280.0, -7876.0, 0.0)],
        "planters": [(2307.0, -7892.0, 0.2), (2362.0, -7932.0, 0.4)],
        "bikes": [(2298.0, -7898.0, 150.0, 3)],
    },
    "ks065_se_katharinen": {
        "benches": [(2332.0, -8002.0, 1.5), (2334.0, -8000.0, 1.5)],
        "hub_benches": [(2318.0, -8028.0, 77.0), (2315.0, -8034.0, 77.0), (2324.0, -8024.0, 77.0)],
        "planters": [(2336.0, -7996.0, 0.0)],
        "bikes": [(2326.0, -8010.0, 80.0, 3)],
    },
    "ks065_se_bergpark_s": {
        "benches": [(2298.0, -8174.0, 1.5), (2352.0, -8142.0, 0.4), (2316.0, -8160.0, 0.0)],
        "planters": [(2302.0, -8178.0, 0.0), (2356.0, -8146.0, 0.3)],
        "bikes": [(2320.0, -8162.0, 150.0, 3)],
    },
}

# Glass recycling bank sites verified clear of asphalt / buildings / sidewalks (relief <= 0.22 m)
BANK_SITES = {
    "ks065_nw_park": (1700.0, -7300.0, 0.0),
    "ks065_nw_svlfg": (1871.5, -7260.0, 120.0),
    "ks065_nw_campus_n": (1911.5, -7150.0, 0.0),
    "ks065_nw_campus_s": (1900.0, -7450.0, 0.0),
    "ks065_ne_herkules": (2270.0, -7331.0, 0.0),
    "ks065_ne_south": (2220.0, -7620.0, 45.0),
    "ks065_w_ochsen_n": (1660.0, -7760.0, 15.0),
    "ks065_w_ochsen_m": (1680.0, -7930.0, 0.0),
    "ks065_w_ochsen_s": (1700.0, -8140.0, 0.0),
    "ks065_mid_prinz_w": (2040.0, -7820.0, 60.0),
    "ks065_mid_prinz_e": (2184.0, -7819.0, 0.0),
    "ks065_mid_schanz_nw": (2050.0, -8030.0, 0.0),
    "ks065_mid_schanz_ne": (2220.0, -8030.0, 0.0),
    "ks065_mid_schanz_m": (2010.0, -8110.0, 0.0),
    "ks065_mid_schanz_s": (2021.5, -8208.5, 30.0),
    "ks065_se_stahlberg_n": (2280.0, -7708.5, 0.0),
    "ks065_se_stahlberg_s": (2329.0, -7912.0, 0.0),
    "ks065_se_katharinen": (2323.0, -8022.0, 30.0),
    "ks065_se_bergpark_s": (2280.0, -8101.5, 0.0),
}

# Per-block vertex ceilings (mid-export size guard: size ~= imgs + verts * 35 B)
V_LIMITS = {
    "ks065_nw_park": 50500, "ks065_nw_svlfg": 51000, "ks065_nw_campus_n": 49500,
    "ks065_nw_campus_s": 50500, "ks065_ne_herkules": 52000, "ks065_ne_south": 49500,
    "ks065_w_ochsen_n": 50000, "ks065_w_ochsen_m": 49500, "ks065_w_ochsen_s": 52500,
    "ks065_mid_prinz_w": 50500, "ks065_mid_prinz_e": 51200, "ks065_mid_schanz_nw": 49500,
    "ks065_mid_schanz_ne": 49500, "ks065_mid_schanz_m": 50500, "ks065_mid_schanz_s": 49000,
    "ks065_se_stahlberg_n": 49500, "ks065_se_stahlberg_s": 49500, "ks065_se_katharinen": 54900,
    "ks065_se_bergpark_s": 49500,
}


def add_lean_hub_bench(scene, wx, wz, yaw_deg=0.0, length=1.70):
    """Lean NVV-platform bench (timber slats + galvanized steel legs, ~180 verts).
    Local x = length (yaw deg compass Blender-Z: 0=+X East, 90=North), local y = seat depth."""
    rad = math.radians(float(yaw_deg))
    c_, s_ = math.cos(rad), math.sin(rad)
    probes = []
    for lx in (-length * 0.5, 0.0, length * 0.5):
        for ly in (-0.20, 0.0, 0.20):
            probes.append((wx + lx * c_ - ly * s_, wz + lx * s_ + ly * c_))
    if any(_fast_asph(scene.fsb, px, pz, 0.25) for (px, pz) in probes):
        return False
    gy = max(sc_gy(scene, px, pz) for (px, pz) in probes)
    gy_lo = min(sc_gy(scene, px, pz) for (px, pz) in probes)
    yb = gy_lo - 0.30
    hl = length * 0.5

    def wbox(x0, x1, y0, y1, z0, z1, mat, uvs_scale=1.6):
        # oriented box: local x -> length, local y -> depth, z up
        pts = []
        for yy, zz in ((y0, z0), (y1, z0), (y1, z1), (y0, z1)):
            for xx in (x0, x1):
                pts.append((wx + xx * c_ - yy * s_, zz, wz + xx * s_ + yy * c_))
        # faces: bottom, top, 4 sides
        def fq(idxs, n):
            wp = [pts[i] for i in idxs]
            emit_face_w(scene, wp, mat, n, uv_scale=uvs_scale)
        fq([0, 1, 3, 2], (0, -1, 0))
        fq([4, 6, 7, 5], (0, 1, 0))
        fq([0, 2, 6, 4], (-s_, 0, c_))  # -local y face
        fq([1, 5, 7, 3], (s_, 0, -c_))  # +local y face
        fq([0, 4, 5, 1], (-c_, 0, -s_))  # -x end
        fq([2, 3, 7, 6], (c_, 0, s_))  # +x end
    seat_z = gy + 0.45
    # two steel leg frames
    for lx in (-hl + 0.18, hl - 0.18):
        wbox(lx - 0.03, lx + 0.03, -0.22, -0.17, yb, seat_z, "GalvSteelDE")
        wbox(lx - 0.03, lx + 0.03, 0.17, 0.22, yb, seat_z, "GalvSteelDE")
        wbox(lx - 0.03, lx + 0.03, -0.22, 0.22, seat_z - 0.05, seat_z - 0.005, "GalvSteelDE")
        # back support upright
        wbox(lx - 0.03, lx + 0.03, -0.26, -0.20, seat_z, seat_z + 0.42, "GalvSteelDE")
    # 4 seat slats (timber)
    for k in range(4):
        y0 = -0.20 + k * 0.115
        wbox(-hl, hl, y0, y0 + 0.095, seat_z, seat_z + 0.036, "FurnDE_Timber")
    # 2 backrest slats (timber, slightly behind seat)
    for k in range(2):
        zz0 = seat_z + 0.15 + k * 0.13
        wbox(-hl, hl, -0.275, -0.24, zz0, zz0 + 0.095, "FurnDE_Timber")
    return True


def build_details(scene, key, domain, b_idx, b_boxes, streets_osm, sw_chunks):
    stats = {"props": 0, "shelters": 0, "crosswalks": 0, "signs": 0, "bike_racks": 0, "recycling": 0}
    domain_full = domain

    def vcount():
        return len(scene.mesh.verts)

    vlimit = V_LIMITS.get(key, 50000)

    def place_bench(wx, wz, yaw=0.0, length=1.8, max_verts=None):
        """Flat-graded park bench: flat terrain placement else concrete grade pad on slope."""
        if vcount() > min(vlimit - 1500, max_verts if max_verts else 10 ** 9):
            return False
        spot = find_flat_spot(scene, domain_full, wx, wz, flat_r=1.0, asph_pad=0.95, max_relief=0.30, search_r=9.0)
        if spot is not None:
            cx, cz, gmin = spot
            if _in_box_list(b_boxes, cx, cz, pad=0.9):
                return False
            try:
                furniture_de.add_german_park_bench(scene, (cx, cz), yaw=yaw, base_y=gmin - 0.02,
                                                   length=length, add_collider=False)
                stats["props"] += 1
                return True
            except Exception:
                return False
        # Graded pad fallback so benches place cleanly on steep hillside terrain
        spot = find_flat_spot(scene, domain_full, wx, wz, flat_r=0.95, asph_pad=0.95, max_relief=0.95, search_r=12.0)
        if spot is None:
            return False
        cx, cz, _g = spot
        if _in_box_list(b_boxes, cx, cz, pad=0.95):
            return False
        rad = math.radians(float(yaw))
        ca, sa = math.cos(rad), math.sin(rad)
        hw, hd = 1.08, 0.52
        corners = [(cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
                   for (lx, lz) in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        probes = list(corners) + [(cx, cz)]
        for i in range(4):
            a = corners[i]
            b = corners[(i + 1) % 4]
            probes.append((a[0] * 0.5 + b[0] * 0.5, a[1] * 0.5 + b[1] * 0.5))
        if any(_any_asphalt(scene, px, pz, 0.35) for (px, pz) in probes):
            return False
        if any(_in_box_list(b_boxes, px, pz, 0.55) for (px, pz) in probes):
            return False
        ys = [sc_gy(scene, px, pz) for (px, pz) in probes]
        y_bot = min(ys) - 0.55
        y_top = max(ys) + 0.045
        top_w = [(p[0], y_top, p[1]) for p in corners]
        emit_face_w(scene, top_w, "concrete_block_de", (0.0, 1.0, 0.0), uv_scale=1.0)
        for i in range(4):
            k2 = (i + 1) % 4
            p0 = corners[i]
            p1 = corners[k2]
            nx_, nz_ = (p1[1] - p0[1]), -(p1[0] - p0[0])
            nl = math.hypot(nx_, nz_) or 1.0
            emit_face_w(scene, [(p0[0], y_bot, p0[1]), (p1[0], y_bot, p1[1]),
                                (p1[0], y_top, p1[1]), (p0[0], y_top, p0[1])],
                        "concrete_block_de", (nx_ / nl, 0.0, nz_ / nl), uv_scale=1.0)
        try:
            furniture_de.add_german_park_bench(scene, (cx, cz), yaw=yaw, base_y=y_top + 0.004,
                                               length=length, add_collider=False)
            stats["props"] += 1
            return True
        except Exception:
            return False

    def place_prop(wx, wz, fn, flat_r=0.9, asph_pad=0.85, max_relief=0.48, max_verts=10**9, **kwargs):
        if fn is furniture_de.add_german_park_bench:
            return place_bench(wx, wz, yaw=kwargs.get("yaw", 0.0), length=kwargs.get("length", 1.8), max_verts=max_verts)
        if vcount() > min(vlimit, max_verts):
            return False
        spot = find_flat_spot(scene, domain_full, wx, wz, flat_r=max(0.45, flat_r * 0.86), asph_pad=asph_pad, max_relief=max(max_relief, 0.62), search_r=10.0)
        if spot is None:
            return False
        cx, cz, gmin = spot
        if _in_box_list(b_boxes, cx, cz, pad=0.9):
            return False
        kwargs["base_y"] = gmin - 0.04
        try:
            if getattr(fn, "__self__", None) is scene:
                fn((cx, cz), **kwargs)
            else:
                fn(scene, (cx, cz), **kwargs)
            stats["props"] += 1
            return True
        except Exception:
            return False

    def place_bank(wx, wz, yaw):
        if vcount() > vlimit:
            return False
        if _in_box_list(b_boxes, wx, wz, pad=1.9):
            return False
        try:
            if add_compact_recycling_bank(scene, wx, wz, yaw_deg=yaw):
                stats["recycling"] += 1
                return True
        except Exception as exc:
            print(f"  [ks065] bank fail {key}: {exc}", flush=True)
        return False

    def place_sign(wx, wz, yaw, code="Z205", height=2.2):
        if add_grounded_sign(scene, domain_full, wx, wz, yaw, code=code, height=height):
            stats["signs"] += 1
            return True
        return False

    def place_shelter(wx, wz, yaw_deg):
        spot = find_flat_spot(scene, domain_full, wx, wz, flat_r=2.6, asph_pad=2.7, max_relief=0.60, search_r=11.0)
        if spot is None:
            return False
        cx, cz, _gmin = spot
        if _in_box_list(b_boxes, cx, cz, pad=2.6):
            return False
        try:
            scene.add_bus_shelter((cx, cz), yaw=yaw_deg, bays=2, style="de_glass_dark")
            stats["shelters"] += 1
            return True
        except Exception:
            return False

    def place_bike(wx, wz, yaw_deg=0.0, hoops=3):
        if vcount() > min(vlimit - 900, 52000):
            return False
        spot = find_flat_spot(scene, domain_full, wx, wz, flat_r=0.92, asph_pad=0.98, max_relief=0.68, search_r=9.0)
        if spot is None:
            return False
        cx, cz, _g = spot
        if _in_box_list(b_boxes, cx, cz, 0.8):
            return False
        add_bike_rack(scene, cx, cz, yaw_deg=yaw_deg, hoops=hoops)
        stats["bike_racks"] += 1
        return True

    # ---- Crosswalks (authentic striped RM_ZebraWhiteDE) ----
    for (zid, zx, zz, tx, tz, nb) in ZEBRAS:
        if not _in_domain(domain_full, zx, zz, 0.3):
            continue
        placed = add_striped_crosswalk(scene, zx, zz, tx, tz, nb)
        if placed >= 3:
            stats["crosswalks"] += 1

    # ---- Retaining walls / lamps ----
    stats["walls"] = add_street_retaining_walls(scene, domain_full, streets_osm, b_boxes, target_segments=9)
    stats["lamps"] = add_lamps(scene, domain_full, streets_osm, b_boxes, target=8, spacing=31.0)

    # ---- Lean hedges + iron fences (front gardens along named streets) ----
    nh, nf = add_garden_hedges_and_fences(scene, domain_full, b_idx, streets_osm, max_runs=HEDGE_RUNS.get(key, 4),
                                          seed=650 + sum(ord(c) for c in key))
    stats["hedges"] = nh
    stats["fences"] = nf
    if key in BANK_SITES:
        bx, bz, byaw = BANK_SITES[key]
        place_bank(bx, bz, byaw)

    VPROP = 48000   # heavy props only while the block stays comfortably under budget
    VLIGHT = 52000

    if key == "ks065_nw_park":
        # Eiscafe terrace + Berpark forecourt furniture
        for wx, wz, yaw in [(1534.0, -7132.0, 0.4), (1530.0, -7144.0, 1.6), (1540.0, -7136.0, 0.2)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1537.0, -7128.0, 0.0), (1528.0, -7146.0, 0.4), (1585.0, -7228.0, 0.2)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 79, max_verts=VLIGHT)
        place_prop(1780.0, -7140.0, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=0.6, length=1.8, max_verts=VPROP)
        place_bike(1572.0, -7218.0, yaw_deg=20.0, hoops=3)
        for wx, wz, yaw, code in [(1568.0, -7234.0, 90.0, "Z283"), (1596.0, -7318.0, 0.0, "Z205")]:
            place_sign(wx, wz, yaw, code)
        place_prop(1582.0, -7240.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.2, max_verts=VPROP)

    elif key == "ks065_nw_svlfg":
        # SVLFG Hochschule campus forecourt furniture
        for wx, wz, yaw in [(1924.0, -7244.0, 1.5), (1921.0, -7236.0, 1.5)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1928.0, -7248.0, 0.0), (1918.0, -7232.0, 0.4), (1938.0, -7288.0, 0.2)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_bike(1920.0, -7249.0, yaw_deg=15.0, hoops=4)
        for wx, wz in [(1926.0, -7234.0), (1930.0, -7234.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        for wx, wz, yaw, code in [(1919.0, -7241.5, 90.0, "Z274-30"), (1898.0, -7256.0, 0.0, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_nw_campus_n":
        for wx, wz, yaw in [(1965.0, -7228.0, 0.0), (1988.0, -7208.0, 1.2)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1961.0, -7226.0, 0.0), (1996.0, -7142.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_prop(1995.0, -7134.0, furniture_de.add_parking_meter_de, flat_r=0.5, asph_pad=0.55, yaw=1.57, with_solar=True, max_verts=VPROP)
        place_prop(2005.0, -7130.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.2, max_verts=VPROP)
        for wx, wz in [(1940.0, -7138.0), (1956.0, -7140.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        for wx, wz, yaw, code in [(1998.0, -7146.0, 90.0, "Z274-30"), (1901.0, -7146.0, 0.0, "Z205"),
                                  (1885.0, -7216.0, 90.0, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_nw_campus_s":
        for wx, wz, yaw in [(2005.0, -7480.0, 1.5), (2040.0, -7520.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2008.0, -7484.0, 0.0), (2044.0, -7524.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_bike(2012.0, -7456.0, yaw_deg=10.0, hoops=3)
        for wx, wz, yaw, code in [(2004.0, -7510.0, 0.0, "Z205"), (2050.0, -7462.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_ne_herkules":
        # Zum Herkulesblick forecourt (north side at Zum Berggarten)
        for wx, wz, yaw in [(2178.0, -7512.0, 3.14)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2183.0, -7510.0, 0.0), (2235.0, -7517.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        for wx, wz in [(2174.0, -7514.0), (2170.0, -7514.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        place_prop(2188.0, -7514.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.0, max_verts=VPROP)
        place_bike(2154.0, -7510.0, yaw_deg=5.0, hoops=3)
        for wx, wz, yaw, code in [(2170.0, -7518.0, 0.0, "Z205"), (2372.0, -7544.0, 90.0, "Z205"),
                                  (2150.0, -7512.0, 0.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_ne_south":
        for wx, wz, yaw in [(2225.0, -7580.0, 1.5), (2320.0, -7600.0, 0.0)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2229.0, -7584.0, 0.0), (2316.0, -7604.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        for wx, wz, yaw, code in [(2240.0, -7600.0, 0.0, "Z205"), (2350.0, -7620.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_w_ochsen_n":
        for wx, wz, yaw in [(1868.0, -7720.0, 1.2), (1875.0, -7810.0, 0.5)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1864.0, -7716.0, 0.3), (1872.0, -7806.0, 0.5)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 89, max_verts=VLIGHT)
        place_prop(1880.0, -7780.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.0, max_verts=VPROP)
        for wx, wz, yaw, code in [(1874.0, -7760.0, 1.57, "Z205"), (1880.0, -7800.0, 1.57, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_w_ochsen_m":
        for wx, wz, yaw in [(1846.0, -7898.0, 1.2), (1892.0, -7960.0, 1.57)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1840.0, -7894.0, 0.3), (1888.0, -7964.0, 0.5), (1900.0, -7902.0, 0.2)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 89, max_verts=VLIGHT)
        place_bike(1894.0, -7948.0, yaw_deg=80.0, hoops=3)
        for wx, wz, yaw, code in [(1860.0, -7900.0, 1.57, "Z205"), (1902.0, -7958.0, 1.57, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_w_ochsen_s":
        # Hessenschanze NVV stop hub (x~1675, z~-8122) -- Cycle 6 trimmed legacy benches/planters
        # (hub benches remain via EXTRA_PROPS hub_benches; frees ~5k verts from heavy block)
        for wx, wz, yaw in [(1674.0, -8118.0, 0.5), (1675.0, -8128.0, 3.5)]:
            place_prop(wx, wz, furniture_de.add_nvv_stop_pylon, flat_r=0.6, asph_pad=0.75, max_relief=0.30, yaw=yaw, max_verts=VLIGHT)
        place_shelter(1670.0, -8117.0, 173.0)
        for wx, wz, yaw in [(1664.0, -8128.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 97, max_verts=VLIGHT)
        for wx, wz in [(1672.0, -8122.0), (1678.0, -8122.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        place_prop(1690.0, -8126.0, furniture_de.add_glass_recycling_bank, flat_r=1.25, asph_pad=1.35, max_relief=0.95, yaw=0.1, max_verts=VPROP)
        place_bike(1682.0, -8120.0, yaw_deg=80.0, hoops=3)
        for wx, wz, yaw, code in [(1672.0, -8122.0, 1.57, "Z205"), (1680.0, -8124.0, -1.57, "Z205"),
                                  (1662.0, -8126.0, 1.57, "Z274-30"), (1710.0, -8118.0, 1.57, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_prinz_w":
        for wx, wz, yaw in [(2048.0, -7790.0, 1.5), (2090.0, -7908.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2052.0, -7794.0, 0.0), (2094.0, -7912.0, 0.3), (2030.0, -7906.0, 0.5)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_bike(2040.0, -7780.0, yaw_deg=160.0, hoops=3)
        for wx, wz, yaw, code in [(2048.0, -7790.0, 90.0, "Z274-30"), (2116.0, -7868.0, 0.0, "Z205"),
                                  (2012.0, -7930.0, 90.0, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_prinz_e":
        for wx, wz, yaw in [(2150.0, -7792.0, 1.5), (2205.0, -7825.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2154.0, -7796.0, 0.0), (2208.0, -7829.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_prop(2158.0, -7802.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.0, max_verts=VPROP)
        for wx, wz, yaw, code in [(2180.0, -7812.0, 90.0, "Z205"), (2175.0, -7792.0, 90.0, "Z274-30"),
                                  (2180.0, -7878.0, 0.0, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_schanz_nw":
        for wx, wz, yaw in [(2005.0, -8000.0, 0.4), (2050.0, -7990.0, 1.5)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2009.0, -8004.0, 0.0), (2054.0, -7994.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        for wx, wz, yaw, code in [(2010.0, -8008.0, 90.0, "Z205"), (2064.0, -8060.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_schanz_ne":
        for wx, wz, yaw in [(2160.0, -8005.0, 1.5), (2210.0, -7995.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2164.0, -8009.0, 0.0), (2214.0, -7999.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_bike(2186.0, -8000.0, yaw_deg=95.0, hoops=3)
        place_prop(2222.0, -8048.0, furniture_de.add_glass_recycling_bank, flat_r=1.25, asph_pad=1.35, max_relief=0.95, yaw=1.4, max_verts=VPROP)
        for wx, wz, yaw, code in [(2162.0, -8000.0, 90.0, "Z205"), (2205.0, -8058.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_schanz_m":
        # Prinzenquelle NVV Tram/Bus hub
        for wx, wz, yaw in [(1988.0, -8070.5, 0.5), (1996.0, -8081.0, 3.6)]:
            place_prop(wx, wz, furniture_de.add_nvv_stop_pylon, flat_r=0.6, asph_pad=0.75, max_relief=0.30, yaw=yaw, max_verts=VLIGHT)
        place_shelter(1986.0, -8072.0, -8.0)
        place_shelter(1998.0, -8079.5, 172.0)
        for wx, wz, yaw in [(1980.0, -8068.0, 0.5), (2004.0, -8082.0, 3.6)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(1976.0, -8064.0, 0.0), (1994.0, -8062.0, 0.3), (2008.0, -8086.0, 0.5), (2090.0, -8085.0, 0.2)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 97, max_verts=VLIGHT)
        for wx, wz in [(1972.0, -8070.0), (1978.0, -8070.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        place_prop(2012.0, -8082.0, furniture_de.add_parking_meter_de, flat_r=0.5, asph_pad=0.55, yaw=1.57, with_solar=True, max_verts=VPROP)
        place_prop(2052.0, -8082.0, furniture_de.add_deutsche_post_box, flat_r=0.5, asph_pad=0.55, yaw=0.0, max_verts=VPROP)
        place_bike(2008.0, -8070.0, yaw_deg=80.0, hoops=3)
        for wx, wz, yaw, code in [(1974.0, -8066.0, 1.57, "Z205"), (2004.0, -8078.0, -1.57, "Z205"),
                                  (1968.0, -8068.0, 1.57, "Z274-30"), (2070.0, -8078.0, 1.57, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_mid_schanz_s":
        for wx, wz, yaw in [(2010.0, -8200.0, 1.5), (2075.0, -8210.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2014.0, -8204.0, 0.0), (2079.0, -8214.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_prop(2044.0, -8224.0, furniture_de.add_glass_recycling_bank, flat_r=1.25, asph_pad=1.35, max_relief=0.95, yaw=0.2, max_verts=VPROP)
        for wx, wz, yaw, code in [(2018.0, -8200.0, 90.0, "Z205"), (2060.0, -8240.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_se_stahlberg_n":
        for wx, wz, yaw in [(2310.0, -7730.0, 1.57), (2362.0, -7760.0, 0.0)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2314.0, -7734.0, 0.2), (2366.0, -7764.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_prop(2298.0, -7710.0, furniture_de.add_parking_meter_de, flat_r=0.5, asph_pad=0.55, yaw=1.57, with_solar=True, max_verts=VPROP)
        for wx, wz, yaw, code in [(2310.0, -7724.0, 90.0, "Z205"), (2368.0, -7752.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_se_stahlberg_s":
        for wx, wz, yaw in [(2305.0, -7890.0, 0.4), (2356.0, -7930.0, 1.5)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2309.0, -7894.0, 0.2), (2360.0, -7934.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_prop(2320.0, -7948.0, furniture_de.add_glass_recycling_bank, flat_r=1.25, asph_pad=1.35, max_relief=0.95, yaw=0.3, max_verts=VPROP)
        place_bike(2296.0, -7896.0, yaw_deg=150.0, hoops=3)
        for wx, wz, yaw, code in [(2320.0, -7916.0, 0.0, "Z205"), (2340.0, -7952.0, 90.0, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_se_katharinen":
        # Katharinenhaus entrance forecourt + Stahlbergstrasse NVV Tram Stop
        for wx, wz, yaw in [(2334.0, -8000.0, 1.5)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2330.0, -8004.0, 0.0), (2340.0, -7990.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 97, max_verts=VLIGHT)
        for wx, wz, yaw in [(2314.0, -8020.0, 0.5), (2306.0, -8028.0, 3.5)]:
            place_prop(wx, wz, furniture_de.add_nvv_stop_pylon, flat_r=0.6, asph_pad=0.75, max_relief=0.30, yaw=yaw, max_verts=VLIGHT)
        place_shelter(2316.0, -8022.0, -13.0)
        place_shelter(2306.0, -8027.0, 167.0)
        for wx, wz, yaw in [(2298.0, -8034.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 97, max_verts=VLIGHT)
        for wx, wz in [(2328.0, -8022.0), (2332.0, -8022.0)]:
            place_prop(wx, wz, furniture_de.add_stvo_bollard, flat_r=0.35, asph_pad=0.4, style="drop_post", max_verts=VLIGHT)
        place_bike(2324.0, -8008.0, yaw_deg=80.0, hoops=3)
        for wx, wz, yaw, code in [(2290.0, -8034.0, 1.57, "Z205"), (2328.0, -8018.0, -1.57, "Z205"),
                                  (2366.0, -8046.0, 1.57, "Z274-30"), (2334.0, -8010.0, 1.57, "Z205")]:
            place_sign(wx, wz, yaw, code)

    elif key == "ks065_se_bergpark_s":
        for wx, wz, yaw in [(2296.0, -8172.0, 1.5), (2350.0, -8140.0, 0.4)]:
            place_prop(wx, wz, furniture_de.add_german_park_bench, flat_r=1.1, asph_pad=1.1, yaw=yaw, length=1.8, max_verts=VPROP)
        for wx, wz, yaw in [(2300.0, -8176.0, 0.0), (2354.0, -8144.0, 0.3)]:
            place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.9, asph_pad=0.8, yaw=yaw, with_shrub=True, seed=int(wx) % 83, max_verts=VLIGHT)
        place_bike(2318.0, -8160.0, yaw_deg=150.0, hoops=3)
        for wx, wz, yaw, code in [(2300.0, -8178.0, 1.57, "Z205"), (2360.0, -8148.0, 1.57, "Z274-30")]:
            place_sign(wx, wz, yaw, code)

    # ---- Cycle 4: extra benches (flat-graded), planters, bike racks + compact recycling bank ----
    ex = EXTRA_PROPS.get(key, {})
    for (wx, wz, yaw) in ex.get("benches", []):
        place_bench(wx, wz, yaw=yaw, length=1.8)
    for (wx, wz, yaw) in ex.get("planters", []):
        place_prop(wx, wz, furniture_de.add_hex_concrete_planter, flat_r=0.85, asph_pad=0.75,
                   yaw=yaw, with_shrub=True, seed=int(abs(wx)) % 97, max_verts=vlimit)
    for (wx, wz, yaw) in ex.get("hub_benches", []):
        if vcount() <= vlimit - 700:
            if add_lean_hub_bench(scene, wx, wz, yaw_deg=yaw):
                stats["props"] += 1
    for (wx, wz, yaw, hoops) in ex.get("bikes", []):
        place_bike(wx, wz, yaw_deg=yaw, hoops=hoops)

    return stats


# ---------------------------------------------------------------------------
# Trees, materials & export
# ---------------------------------------------------------------------------

def scatter_trees(scene, domain, b_idx, target_count, seed, cell=19.0, min_sep=7.0):
    x0, x1, z0, z1 = domain
    rng = random.Random(seed)
    nx = max(1, int((x1 - x0) // cell))
    nz = max(1, int((z1 - z0) // cell))
    cands = []
    for gx in range(nx):
        for gz in range(nz):
            for _att in range(4):
                cx = x0 + (gx + 0.5) * cell + rng.uniform(-cell * 0.38, cell * 0.38)
                cz = z0 + (gz + 0.5) * cell + rng.uniform(-cell * 0.38, cell * 0.38)
                if not _in_domain(domain, cx, cz, 2.5):
                    continue
                if b_idx.hit(cx, cz, pad=2.1):
                    continue
                if _any_asphalt(scene, cx, cz, 1.15):
                    continue
                cands.append((cx, cz))
                break
    rng.shuffle(cands)
    species_cycle = ["linden", "oak", "birch", "linden", "conifer", "oak", "linden", "birch", "oak", "linden", "conifer", "linden"]
    base_scale = {"linden": 0.86, "oak": 0.90, "birch": 0.90, "conifer": 0.88}
    placed = []
    for (cx, cz) in cands:
        if len(placed) >= target_count:
            break
        if any(math.hypot(cx - px, cz - pz) < min_sep for (px, pz) in placed):
            continue
        sp = species_cycle[len(placed) % len(species_cycle)]
        sc_v = round(base_scale[sp] * rng.uniform(0.95, 1.08), 3)
        try:
            scene.add_tree((cx, cz), species=sp, scale=sc_v, yaw_deg=rng.uniform(0.0, 360.0))
            placed.append((cx, cz))
        except Exception:
            pass
    return placed


def register_extra_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("CupolaCopperDE", (0.18, 0.42, 0.34), 0.58, 0.30, 0.28)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.84, 0.84, 0.82), 0.76, 0.0, 0.18)
    mb.register_solid_mat("RM_ZebraWornDE", (0.74, 0.74, 0.71), 0.84, 0.0, 0.12)
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception as _e:
        print("furniture mat bind warn:", _e)


def export_scene(scene, out_glb, max_mib=2.13):
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    nverts = len(scene.mesh.verts)
    print(f"  [build] {scene.name}: {nverts} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = out_glb + ".raw.glb"
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )

    def try_compact(raw_p, max_mb):
        last_err = None
        for jq, max_op in ((80, 320), (74, 300), (68, 288), (62, 272), (56, 256), (50, 240), (44, 224)):
            try:
                _o, f = fsu.compact_and_validate_glb(
                    raw_p, out_glb, max_mb=max_mb,
                    max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
                )
                print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
                return True, None
            except AssertionError as e:
                last_err = e
                continue
        return False, last_err

    ok, err = try_compact(raw_glb, max_mib)
    if not ok:
        # Emergency fallback only: mild decimation to fit budget
        target_tris = 26000.0
        mod = obj.modifiers.new(name="EmergencyDecimate", type="DECIMATE")
        mod.ratio = min(0.92, max(0.5, target_tris / max(1.0, tris_est)))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] EMERGENCY decimated {tris_est} -> {len(obj.data.polygons)} polys", flush=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(
            filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
            export_texcoords=True, export_normals=True, export_materials="EXPORT",
            export_image_format="AUTO", export_apply=True,
        )
        ok, err = try_compact(raw_glb, max_mib)
        if not ok:
            raise err if err is not None else RuntimeError("compact failed")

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


def block_of(cx, cz):
    for k, cfg in BLOCKS.items():
        d = cfg["domain"]
        if d[0] <= cx < d[1] and d[2] <= cz < d[3]:
            return k
    raise RuntimeError(f"point outside KS-065 blocks: {cx},{cz}")


def main():
    _prepare_opt_tex_cache()
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    streets_osm = (gt.get("osm") or {}).get("streets") or []
    buildings_all = gt["buildings"]
    buildings = [b for b in buildings_all if float(b.get("area_m2") or 0) >= 12.0 and float(b.get("height_m") or 0) >= 2.2]
    # Fix OSM-only default height sentinel (levels*3.15+1.2 = 10.65 m) on garages / sheds / tiny outbuildings
    n_fixed = 0
    fixed_buildings = []
    for b in buildings:
        h = float(b.get("height_m") or 0.0)
        bt = (b.get("building_type") or "").lower()
        ar = float(b.get("area_m2") or 0.0)
        new_h = None
        if abs(h - 10.65) < 0.03 and not str(b.get("name") or ""):
            if bt in ("garage", "garages", "carport"):
                new_h = 2.95
            elif bt in ("shed", "hut", "allotment_house") and ar < 90.0:
                new_h = 3.40
            elif bt == "yes" and ar < 36.0:
                new_h = 3.55
        if new_h is not None:
            b = dict(b)
            b["height_m"] = new_h
            n_fixed += 1
        fixed_buildings.append(b)
    buildings = fixed_buildings
    print(f"KS-065 buildings: total={len(buildings_all)}, substantial={len(buildings)}, low-outbuilding heights fixed={n_fixed}", flush=True)

    all_boxes_idx = []
    for b in buildings:
        xs = [float(p[0]) for p in b["polygon_world"]]
        zs = [float(p[1]) for p in b["polygon_world"]]
        all_boxes_idx.append((min(xs), max(xs), min(zs), max(zs)))
    b_idx_global = _BuildingIndex(all_boxes_idx)

    assigned = {k: [] for k in BLOCKS}
    for b in buildings:
        assigned[block_of(float(b["cx"]), float(b["cz"]))].append(b)

    sw_chunks = load_sw_chunks()

    specs = []
    total_blds = 0
    for key, cfg in BLOCKS.items():
        domain = cfg["domain"]
        ax = round((domain[0] + domain[1]) * 0.5, 1)
        az = round((domain[2] + domain[3]) * 0.5, 1)
        scene = MapScene(name=key, tiles=TILES, anchor_xz=(ax, az), radius=cfg["radius"])
        register_extra_mats(scene)

        blds = assigned[key]
        blds_sorted = sorted(blds, key=lambda b: (-float(b.get("area_m2") or 0), 0 if b.get("name") else 1))
        b_boxes = []
        done_bespoke = set()
        for b in blds_sorted:
            nm = _norm_name(b.get("name"))
            bkey = id(b)
            if "svlfg" in nm and "hochschule" in nm:
                build_svlfg_hochschule(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)
            elif "svlfg" in nm and ("hauptgeb" in nm or "hauptgebaeude" in nm):
                build_svlfg_hauptgebaeude(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)
            elif "gartenbetriebshof" in nm:
                build_gartenbetriebshof(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)
            elif "katharinenhaus" in nm:
                build_katharinenhaus(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)
            elif "herkulesblick" in nm:
                build_herkulesblick(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)
            elif ("eiscafe" in nm or "eiscaf" in nm) and float(b.get("area_m2") or 0) >= 40.0:
                bh = build_eiscafe(scene, bbox, b, b_boxes)
                if bh is not None:
                    done_bespoke.add(bkey)
            elif "wilhelm busch" in nm:
                bh = build_stamm_wilhelm_busch(scene, bbox, b, b_boxes)
                if bh is not None:
                    done_bespoke.add(bkey)
            elif key == "ks065_nw_campus_n" and len(b.get("polygon_world") or []) >= 30 and float(b.get("area_m2") or 0) >= 900:
                bh = build_weissenstein70(scene, bbox, b, b_boxes)
                if bh is not None:
                    done_bespoke.add(bkey)
            elif key == "ks065_nw_park" and float(b.get("area_m2") or 0) >= 500:
                build_nursery_hall(scene, bbox, b, b_boxes)
                done_bespoke.add(bkey)

        gen_list = [b for b in blds_sorted if id(b) not in done_bespoke]
        area_sorted = sorted(gen_list, key=lambda b: -float(b.get("area_m2") or 0))
        door_ids = {id(b) for b in area_sorted[:3] if float(b.get("area_m2") or 0) >= 70.0}
        balcony_ids = set()
        tall_cands = [b for b in gen_list if float(b.get("height_m") or 0) >= 12.5 and float(b.get("area_m2") or 0) >= 85.0]
        tall_cands.sort(key=lambda b: -float(b.get("height_m") or 0))
        for b in tall_cands[:1]:
            balcony_ids.add(id(b))

        # flagship villas: top 3 big detached/apartments candidates (2 deep recessed street faces)
        flag_cands = sorted([b for b in gen_list if float(b.get("area_m2") or 0) >= 115.0 and float(b.get("height_m") or 0) >= 6.5],
                            key=lambda b: (-float(b.get("area_m2") or 0), 0 if b.get("name") else 1))
        flag_ids = {id(b) for b in flag_cands[:3]}
        # Cycle 5: promote next DEEP_N villas per block to 1 true-recessed street facade (deep recessed window grid)
        deep1_ids = set()
        want_deep = DEEP_N.get(key, 0)
        if want_deep > 0:
            rest_cands = [b for b in flag_cands[3:] if float(b.get("area_m2") or 0) >= 55.0 and float(b.get("height_m") or 0) >= 6.0]
            deep1_ids = {id(b) for b in rest_cands[:want_deep]}

        added_gen = 0
        for idx, b in enumerate(gen_list):
            do_door = id(b) in door_ids
            do_balc = id(b) in balcony_ids
            bh = add_generic_building(scene, b, bbox, idx, b_boxes, streets_osm=streets_osm,
                                      do_door=do_door, do_balcony=do_balc, dormer=(idx % 2 == 0),
                                      flagship=(id(b) in flag_ids), deep1=(id(b) in deep1_ids))
            if bh is not None:
                added_gen += 1

        # ---- Sidewalks: emit pre-validated continuous chunks for this block ----
        sw_added = 0
        for sts, yts, sname in sw_chunks.get(key, []):
            emit_sidewalk_chunk(scene, sts, yts, is_bridge=(sname == "__bridge__"))
            sw_added += 1

        # ---- Details (crosswalks, walls, lamps, hedges/fences, furniture, signs) ----
        detail_stats = build_details(scene, key, domain, b_idx_global, b_boxes, streets_osm, sw_chunks.get(key, []))

        # ---- Native trees ----
        trees_placed = scatter_trees(scene, domain, b_idx_global, target_count=cfg["tree_target"],
                                     seed=6500 + sum(ord(c) for c in key))

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        ok, rep = export_scene(scene, glb_path, max_mib=2.13)
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        total_blds += added_gen + len(done_bespoke)
        inset = 1.2
        masks = [{"minX": round(domain[0] + inset, 2), "maxX": round(domain[1] - inset, 2),
                  "minZ": round(domain[2] + inset, 2), "maxZ": round(domain[3] - inset, 2)}]
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB verts={len(scene.mesh.verts)} blds={added_gen} bespoke={len(done_bespoke)} "
              f"sw={sw_added} trees={len(trees_placed)} details={detail_stats}", flush=True)
        specs.append({
            "scene": scene,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": masks,
        })

    print(f"KS-065 total buildings built: {total_blds} (expected {len(buildings)})", flush=True)
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=[])
    print("register_sector_scenes result:", {k: v for k, v in reg.items() if k in ("ok", "n_entries", "n_trees", "n_masks", "overlaps", "total_masks", "num_entries")}, flush=True)
    print("DONE KS-065 Cycle 6 build.", flush=True)


if __name__ == "__main__":
    main()
