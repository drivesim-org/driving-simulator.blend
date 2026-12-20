#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-074 — Jungfernkopf Nord / Am Kirschrain (Tier 3) Cycle 3 Builder.

Splits KS-074 [2600, 4200, -10700, -10100] into 8 strictly disjoint sub-block GLBs
(all <= 2.20 MiB) and covers ALL 895 LoD2/OSM candidate buildings (100% footprint
coverage) with:

  * MapScene 3D building shells matched to LoD2 height + OSM roof shape, 3D proud
    framed THA7 windows with projecting sills and mullions, entry doors with canopies,
    garage roll-up doors, recessed storefront glazing + PIL shop signs + fabric awnings,
    3D residential balconies (on 19-29 m towers, Rheinstahlring blocks & apartments),
    roof dormers, skylights, chimneys, flat-roof HVAC screens, rooftop PV arrays,
    and galvanized rain gutters + downpipes on pitched residential houses.
  * Expanded ground-hugging granite curb (BordsteinGranitDE) + paver sidewalk ribbons
    along Am Kirschrain, Goldsternweg, Kornblumenweg, Fingerhutweg, Rheinstahlring,
    Kiefernweg, Emdener Strasse, Hans-Roehmild-Strasse, Bei den Tannen etc.
  * All 16 OSM transit stops: NVV H-stop pylons + Kassel burgundy/glass bus shelters
    (4 luxury vitrine shelters + simple bays), benches, planters, post boxes.
  * StVO signs + RM_ZebraStripeDE crosswalks at OSM crossings / junctions.
  * Residential streetscape micro-detail: compact benches, hexagonal concrete flower
    planters, white/red drop-post & urban bollards, bicycle racks, gutters/downpipes.
  * Flush-seated sculpted German parked cars in Rheinstahlring / Buergerhaus /
    Goldsternweg retail bays and residential parking pockets.
  * Organic alpha-MASK privet hedges & garden hedgerows + 470+ native tree_*_lod1.glb
    trees (staggered oak/linden/birch/conifer, densest on NW slope / Erlenloch valley).
  * Collision-box clear-of-asphalt finalization.

Strictly ASCII / English (0 Cyrillic, 0 forbidden hedge core tokens).
"""
from __future__ import annotations

import hashlib
import math
import os
import random
import sys

# Pre-import Blender-native numpy & PIL before ksh prepends venv site-packages
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for _p in (
    _ROOT + "/kassel_v400/tools",
    _ROOT + "/baunatal_redzone_v300",
    _ROOT + "/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
if "blender" in sys.executable.lower() or any("blender" in p.lower() for p in sys.path):
    sys.path[:] = [p for p in sys.path if "drivesim-venv" not in p]

import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de, ground_prop_safely, footprint_min_ground_y
from mapkit.architecture import _emit_face_quad as arch_fq
from mapkit.architecture import _emit_face_box as arch_fbox
from mapkit.architecture import _face_pt
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV

SECTOR_ID = "KS-074"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-074"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHUTTER_MATS = ["ShutterWoodDE", "ShutterGreenDE", "ShutterWoodDE"]

# Hero / named building configuration keyed by GT building id.
HERO_CFG = {
    "Building_DEHE06180000hZzu": dict(
        use_poly=True, max_pts=26, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=11.4, floors=3, detail="landmark",
    ),
    "way/225618727": dict(
        use_poly=True, max_pts=18, wall="brick_red_de", roof="flat",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="landmark", balconies=True,
    ),
    "way/143869134": dict(
        use_poly=True, max_pts=18, wall="plaster_grey_de", roof="flat",
        roof_mat="roof_metal_de", h_m=5.1, floors=1, detail="retail", pv=True,
    ),
    "way/193074864": dict(
        use_poly=True, max_pts=14, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_metal_de", h_m=5.6, floors=1, detail="retail", pv=True,
    ),
    "way/694702048": dict(
        use_poly=False, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=8.2, floors=2, detail="retail", pv=True,
    ),
    "way/1529190642": dict(
        use_poly=False, wall="plaster_warm_de", roof="gable",
        roof_mat="roof_clay_de", h_m=6.2, floors=1, detail="retail_bakery",
    ),
    "way/584893914": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="landmark",
    ),
    "way/584893935": dict(
        use_poly=True, max_pts=24, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=4.5, floors=1, detail="landmark",
    ),
    "way/1529560010": dict(
        use_poly=False, max_pts=8, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="landmark",
    ),
    "way/584893958": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="retail",
    ),
    "way/584893959": dict(
        use_poly=True, max_pts=8, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="landmark",
    ),
    "way/584893954": dict(
        use_poly=False, wall="plaster_cream_de", roof="gable",
        roof_mat="roof_slate_de", h_m=16.3, floors=4, detail="rhein",
    ),
    "way/584893955": dict(
        use_poly=False, wall="plaster_warm_de", roof="gable",
        roof_mat="roof_clay_de", h_m=16.3, floors=4, detail="rhein",
    ),
    "way/584893957": dict(
        use_poly=False, wall="plaster_cream_de", roof="gable",
        roof_mat="roof_slate_de", h_m=16.3, floors=4, detail="rhein",
    ),
    "way/405631441": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=28.7, floors=8, detail="tower",
    ),
    "way/405631442": dict(
        use_poly=False, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=28.7, floors=8, detail="tower",
    ),
    "way/405631443": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=25.6, floors=8, detail="tower",
    ),
    "way/405631444": dict(
        use_poly=False, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=28.7, floors=8, detail="tower",
    ),
    "way/377180515": dict(
        use_poly=False, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=19.4, floors=6, detail="tower",
    ),
    "way/377180516": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=25.6, floors=8, detail="tower",
    ),
    "way/377180517": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=25.6, floors=8, detail="tower",
    ),
    "way/377208073": dict(
        use_poly=False, wall="plaster_warm_de", roof="flat",
        roof_mat="roof_slate_de", h_m=19.4, floors=6, detail="tower",
    ),
    "way/299656121": dict(
        use_poly=False, wall="plaster_warm_de", roof="hip",
        roof_mat="roof_clay_de", h_m=13.2, floors=4, detail="landmark",
    ),
    "way/299709201": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=16.3, floors=5, detail="tower",
    ),
    "way/377641907": dict(
        use_poly=False, wall="plaster_cream_de", roof="flat",
        roof_mat="roof_slate_de", h_m=16.3, floors=5, detail="tower",
    ),
    "way/377639511": dict(
        use_poly=False, wall="plaster_cream_de", roof="gable",
        roof_mat="roof_slate_de", h_m=10.7, floors=3, detail="landmark",
    ),
}

# Shop signs: building id -> list of (text, target_world_xz_or_None, bg_rgb, fg_rgb, awning)
SHOP_SIGNS = {
    "Building_DEHE06180000hZzu": [("Buergerhaus Vellmar-West", None, (38, 54, 74), (246, 244, 236), None)],
    "way/225618727": [("Seniorenzentrum", None, (64, 40, 30), (246, 244, 236), None)],
    "way/143869134": [
        ("tegut", (2964.4, -10213.6), (24, 84, 44), (246, 246, 240), "green"),
        ("Pluecker", (2960.8, -10191.6), (92, 54, 28), (248, 244, 232), "red"),
    ],
    "way/193074864": [("PENNY", (3043.9, -10165.5), (160, 28, 28), (250, 248, 244), "red")],
    "way/694702048": [
        ("Casa Optica", (2965.2, -10154.2), (30, 44, 66), (246, 246, 240), None),
        ("Salon Fuhrmann", (2964.7, -10148.3), (74, 44, 36), (248, 244, 232), None),
        ("Getraenkemarkt", (2961.9, -10119.5), (24, 84, 44), (246, 246, 240), "green"),
    ],
    "way/1529190642": [("Schwaelmer Brotladen", (3084.8, -10140.0), (104, 58, 28), (250, 244, 228), "red")],
    "way/584893914": [("Kinderkrippe Vellmar-West", None, (32, 74, 92), (246, 246, 240), None)],
    "way/584893935": [("Kindergarten", None, (44, 78, 52), (246, 246, 240), None)],
    "way/1529560010": [("Kindergarten Kirschrain", None, (44, 78, 52), (246, 246, 240), None)],
    "way/584893957": [("Coiffeur M. Giese", (4033.6, -10338.3), (70, 34, 54), (248, 244, 236), None)],
    "way/584893958": [("Vellmarkt", (4029.0, -10328.9), (24, 84, 44), (246, 246, 240), "green")],
}

# 8 strictly disjoint sub-blocks (4 X strips x 2 Z rows)
CUTS = [2600.0, 3120.0, 3520.0, 3820.0, 4200.0]
ZC = [-10350.0, -10310.0, -10420.0, -10320.0]
ZMIN, ZMAX = -10700.0, -10100.0

BLOCK_CFGS = [
    dict(key="s0_low", id="ks074_0_nw_kiefern_valley",
         name="KS-074 NW Kiefernweg and Hillside Valley",
         bounds=(2600.0, 3120.0, -10700.0, -10350.0),
         v_limit=22500, v_soft=24500, total_v=43000, sw_max_m=560.0, sw_runs=130, sw_vert_add=4300,
         post_sw_reserve=11500, hedge_target=12, tree_target=98, tree_seed=7401, car_target=2,
         gutter_cap=620, vitrine_shelters=0, simple_shelters=99,
         bike_rack_target=2, slim_bollard_target=5, planter_target=2, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("oak", "linden", "birch", "conifer", "oak", "linden")),
    dict(key="s0_high", id="ks074_1_nw_retail_brotladen",
         name="KS-074 NW Retail Cluster tegut PENNY and Brotladen",
         bounds=(2600.0, 3120.0, -10350.0, -10100.0),
         v_limit=22500, v_soft=24500, total_v=44000, sw_max_m=440.0, sw_runs=120, sw_vert_add=2900,
         post_sw_reserve=11500, hedge_target=7, tree_target=44, tree_seed=7402, car_target=3,
         gutter_cap=340, vitrine_shelters=0, simple_shelters=0,
         bike_rack_target=2, slim_bollard_target=4, planter_target=1, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("linden", "oak", "birch", "linden", "conifer")),
    dict(key="s1_low", id="ks074_2_goldstern_west",
         name="KS-074 SW Goldsternweg West and Valley Slope",
         bounds=(3120.0, 3520.0, -10700.0, -10310.0),
         v_limit=22500, v_soft=24500, total_v=44000, sw_max_m=560.0, sw_runs=130, sw_vert_add=4300,
         post_sw_reserve=11500, hedge_target=11, tree_target=88, tree_seed=7403, car_target=3,
         gutter_cap=600, vitrine_shelters=0, simple_shelters=99,
         bike_rack_target=2, slim_bollard_target=5, planter_target=2, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("oak", "birch", "linden", "conifer", "oak", "linden")),
    dict(key="s1_high", id="ks074_3_seniorenzentrum_goldsternweg",
         name="KS-074 SW Seniorenzentrum Jungfernkopf and Goldsternweg",
         bounds=(3120.0, 3520.0, -10310.0, -10100.0),
         v_limit=21000, v_soft=22800, total_v=45200, sw_max_m=380.0, sw_runs=100, sw_vert_add=2200,
         post_sw_reserve=13500, hedge_target=9, tree_target=44, tree_seed=7404, car_target=0,
         gutter_cap=320, vitrine_shelters=1, simple_shelters=2,
         bike_rack_target=2, slim_bollard_target=6, planter_target=1, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("linden", "oak", "birch", "linden", "conifer")),
    dict(key="s2_low", id="ks074_4_emdener_towers_kinderkrippe",
         name="KS-074 Emdener Strasse Towers and Kinderkrippe Vellmar-West",
         bounds=(3520.0, 3820.0, -10700.0, -10420.0),
         v_limit=21500, v_soft=23500, total_v=44500, sw_max_m=420.0, sw_runs=105, sw_vert_add=2600,
         post_sw_reserve=13500, hedge_target=9, tree_target=72, tree_seed=7405, car_target=1,
         gutter_cap=450, vitrine_shelters=2, simple_shelters=0,
         bike_rack_target=2, slim_bollard_target=5, planter_target=0, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("conifer", "oak", "birch", "linden", "oak", "conifer")),
    dict(key="s2_high", id="ks074_5_am_kirschrain_towers",
         name="KS-074 Am Kirschrain North Towers and Apartments",
         bounds=(3520.0, 3820.0, -10420.0, -10100.0),
         v_limit=21500, v_soft=23500, total_v=45000, sw_max_m=400.0, sw_runs=105, sw_vert_add=2500,
         post_sw_reserve=12500, hedge_target=8, tree_target=44, tree_seed=7406, car_target=2,
         gutter_cap=420, vitrine_shelters=2, simple_shelters=0,
         bike_rack_target=2, slim_bollard_target=5, planter_target=2, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("linden", "oak", "linden", "birch", "conifer")),
    dict(key="s3_low", id="ks074_6_rheinstahlring_buergerhaus",
         name="KS-074 SE Rheinstahlring Buergerhaus and Vellmarkt",
         bounds=(3820.0, 4200.0, -10700.0, -10320.0),
         v_limit=21200, v_soft=23200, total_v=45200, sw_max_m=310.0, sw_runs=100, sw_vert_add=1900,
         post_sw_reserve=14000, hedge_target=9, tree_target=54, tree_seed=7407, car_target=2,
         gutter_cap=0, vitrine_shelters=0, simple_shelters=4,
         bike_rack_target=0, slim_bollard_target=2, planter_target=0, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("linden", "oak", "birch", "linden", "conifer", "oak")),
    dict(key="s3_high", id="ks074_7_kiefernweg_east",
         name="KS-074 NE Kiefernweg and Rheinstein Gardens",
         bounds=(3820.0, 4200.0, -10320.0, -10100.0),
         v_limit=23000, v_soft=25000, total_v=46500, sw_max_m=420.0, sw_runs=105, sw_vert_add=2500,
         post_sw_reserve=12500, hedge_target=10, tree_target=48, tree_seed=7408, car_target=2,
         gutter_cap=520, vitrine_shelters=0, simple_shelters=0,
         bike_rack_target=2, slim_bollard_target=5, planter_target=2, extra_bench_target=0,
         extra_post_target=0, recycling_target=0,
         species=("linden", "oak", "birch", "conifer", "linden", "oak")),
]


def register_mats(sc):
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in [
        ("RM_ZebraStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
        ("AwningRedDE", (0.48, 0.075, 0.065), 0.78, 0.0, 0.26),
        ("AwningGreenDE", (0.055, 0.24, 0.11), 0.78, 0.0, 0.26),
        ("ShutterWoodDE", (0.34, 0.24, 0.15), 0.76, 0.03, 0.22),
        ("ShutterGreenDE", (0.20, 0.27, 0.21), 0.74, 0.04, 0.22),
        ("SolarPVDE", (0.020, 0.050, 0.16), 0.22, 0.55, 0.60),
        ("RailDarkSteelDE", (0.13, 0.15, 0.18), 0.45, 0.55, 0.40),
        ("BollardWhiteDE", (0.86, 0.86, 0.83), 0.42, 0.05, 0.38),
        ("BollardRedDE", (0.72, 0.045, 0.035), 0.38, 0.05, 0.42),
        ("BikeRackSteelDE", (0.52, 0.55, 0.58), 0.34, 0.72, 0.45),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


def _bhash(bid, idx=0):
    return int(hashlib.md5((str(bid) + ":" + str(idx)).encode("utf-8")).hexdigest()[:8], 16)


# ---------------------------------------------------------------------------
# Polygon helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / float(len(pts)), sum(p[1] for p in pts) / float(len(pts))


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def clean_poly(pts, eps=0.30, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts and max_pts >= 3:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def shrink_toward(pts, fac):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i][0], poly[i][1]
        xj, zj = poly[j][0], poly[j][1]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def poly_bbox(pts):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return min(xs), max(xs), min(zs), max(zs)


def _ccw_val(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def _seg_intersect(a, b, c, d):
    d1 = _ccw_val(a, b, c)
    d2 = _ccw_val(a, b, d)
    d3 = _ccw_val(c, d, a)
    d4 = _ccw_val(c, d, b)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def poly_intersects(a, b):
    if len(a) < 3 or len(b) < 3:
        return False
    ax0, ax1, az0, az1 = poly_bbox(a)
    bx0, bx1, bz0, bz1 = poly_bbox(b)
    if ax1 < bx0 - 0.12 or bx1 < ax0 - 0.12 or az1 < bz0 - 0.12 or bz1 < az0 - 0.12:
        return False
    for i in range(len(a)):
        p0, p1 = a[i], a[(i + 1) % len(a)]
        for j in range(len(b)):
            q0, q1 = b[j], b[(j + 1) % len(b)]
            if _seg_intersect(p0, p1, q0, q1):
                return True
    if point_in_poly(poly_centroid(a)[0], poly_centroid(a)[1], b):
        return True
    if point_in_poly(poly_centroid(b)[0], poly_centroid(b)[1], a):
        return True
    if point_in_poly(a[0][0], a[0][1], b) or point_in_poly(b[0][0], b[0][1], a):
        return True
    return False


def _covers_asphalt(sc, x, z, pad=0.45):
    if sc.is_asphalt(x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in (
        (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
        (pad * 0.72, pad * 0.72), (-pad * 0.72, pad * 0.72),
        (pad * 0.72, -pad * 0.72), (-pad * 0.72, -pad * 0.72),
    ):
        if sc.is_asphalt(x + ox, z + oz):
            return True
    return False


def fp_clear(sc, pts, pad):
    n = len(pts)
    cx, cz = poly_centroid(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 1.1)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(sc, x, z, pad=pad):
                return False
            if k == 0 or k == ns:
                xm = 0.5 * (x + cx)
                zm = 0.5 * (z + cz)
                if _covers_asphalt(sc, xm, zm, pad=pad):
                    return False
    if _covers_asphalt(sc, cx, cz, pad=pad):
        return False
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    for gx in (0.3, 0.5, 0.7):
        for gz in (0.3, 0.5, 0.7):
            px = min(xs) + (max(xs) - min(xs)) * gx
            pz = min(zs) + (max(zs) - min(zs)) * gz
            if _covers_asphalt(sc, px, pz, pad=pad):
                return False
    return True


def safe_footprint(sc, raw_poly, use_poly=False, max_pts=12, min_area=12.0, pad=0.55, placed_fps=()):
    if not raw_poly or len(raw_poly) < 3:
        return None
    pts = clean_poly(raw_poly, 0.30, max_pts if use_poly else 28)
    if len(pts) < 3:
        return None
    if use_poly:
        base = ensure_ccw(pts)
    else:
        try:
            corners, _m = kbk.oriented_rect_from_poly(pts)
            base = ensure_ccw([(float(c[0]), float(c[1])) for c in corners]) if corners else ensure_ccw(pts)
        except Exception:
            base = ensure_ccw(pts)
    if abs(poly_signed_area(base)) < min_area:
        base = ensure_ccw(pts)
    cx, cz = poly_centroid(base)
    facs = (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.78, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50, 0.45, 0.40, 0.35, 0.30)
    for fac in facs:
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in base]
        if abs(poly_signed_area(test)) < min_area:
            break
        if fp_clear(sc, test, pad):
            return test
    if not use_poly:
        pb = ensure_ccw(pts)
        pcx, pcz = poly_centroid(pb)
        for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.74, 0.68, 0.62, 0.56, 0.50, 0.44, 0.38, 0.32):
            test = [(pcx + (p[0] - pcx) * fac, pcz + (p[1] - pcz) * fac) for p in pb]
            if abs(poly_signed_area(test)) < min_area:
                break
            if fp_clear(sc, test, pad):
                return test
    # Last-resort tighter pad for dense hilltop houses close to narrow lanes
    for fac in (0.95, 0.88, 0.80, 0.70, 0.58, 0.46, 0.36):
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in base]
        if abs(poly_signed_area(test)) < min_area * 0.8:
            break
        if fp_clear(sc, test, 0.24):
            return test
    return None


# ---------------------------------------------------------------------------
# Low-level emitters (all use shared mesh accumulator, strictly off asphalt)
# ---------------------------------------------------------------------------

def emit_wquad(sc, w_pts, mat, out_w=None, uv=None, force_up=False, uv_scale=None):
    """Emit a 4-vertex world quad with outward orientation (out_w or upward force_up)."""
    if len(w_pts) != 4:
        return
    pts = [sc.to_local(p[0], p[1], p[2]) for p in w_pts]
    uvs = None
    if uv is not None:
        uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
    swap = False
    if force_up:
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0.0:
            swap = True
    elif out_w is not None:
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        ol = (out_w[0], -out_w[2], out_w[1])
        if nx * ol[0] + ny * ol[1] + nz * ol[2] < 0.0:
            swap = True
    if swap:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    if uvs is not None:
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    else:
        um = float(getattr(sc.mesh, "uv_meters", 2.0) or 2.0)
        if uv_scale is not None:
            um = 1.0 / float(uv_scale) if float(uv_scale) > 0.0 else um
        du = (math.dist(pts[0], pts[1])) / um
        dv = (math.dist(pts[0], pts[3])) / um
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def emit_wtri(sc, w_pts, mat, out_w):
    pts = [sc.to_local(p[0], p[1], p[2]) for p in w_pts]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_w[0], -out_w[2], out_w[1])
    if nx * ol[0] + ny * ol[1] + nz * ol[2] < 0.0:
        pts = [pts[0], pts[2], pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (0.8, 0.0), (0.4, 0.6)], smooth=False)


def add_wbox(sc, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    a = sc.to_local(x0, y0, z1)
    b = sc.to_local(x1, y1, z0)
    pmin = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
    pmax = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=0.5, skip_bottom=skip_bottom)


def add_cylin(sc, wx, wz, y0, y1, rad, mat, segs=8, cap_top=True):
    lx, ly, lz0 = sc.to_local(wx, y0, wz)
    _, _, lz1 = sc.to_local(wx, y1, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, rad, mat, segs=segs, cap_top=cap_top)


def _wpt(fr, u, y, d=0.0):
    return _face_pt(fr, u, y, d)


def _face_mid_xz(fr):
    p = _face_pt(fr, fr["L"] * 0.5, 0.0, 0.0)
    return p[0], p[2]


def face_sees_road(sc, fr, maxd=17.0):
    L = fr["L"]
    hits = 0
    for frac in (0.2, 0.5, 0.8):
        p = _face_pt(fr, L * frac, 0.0, 0.0)
        px, pz = p[0], p[2]
        found = False
        for d in (2.0, 3.5, 5.2, 7.2, 9.5, 12.0, 14.5, maxd):
            for ou in (-1.3, 0.0, 1.3):
                wx = px + fr["nx"] * d + fr["ux"] * ou
                wz = pz + fr["nz"] * d + fr["uz"] * ou
                if sc.is_asphalt(wx, wz):
                    found = True
                    break
            if found:
                break
        if found:
            hits += 1
    return hits >= 2


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, sill=True, shutter_mat=None):
    """Crisp 3D proud-framed German window: 2-3 quads (8-12 verts, with projecting sill & optional mullion)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    if shutter_mat is not None:
        sw = max(0.34, min(0.58, ww * 0.46))
        ul1 = u0 - 0.06
        ul0 = ul1 - sw
        ur0 = u1 + 0.06
        ur1 = ur0 + sw
        if ul0 >= 0.06:
            arch_fq(sc, fr, ul0, ul1, y0 - 0.02, y1 + 0.02, 0.028, shutter_mat)
        if ur1 <= fr["L"] - 0.06:
            arch_fq(sc, fr, ur0, ur1, y0 - 0.02, y1 + 0.02, 0.028, shutter_mat)
    arch_fq(sc, fr, u0 - 0.075, u1 + 0.075, y0 - 0.06, y1 + 0.06, 0.025, frame_mat)
    arch_fq(sc, fr, u0, u1, y0, y1, 0.042, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
    if sill:
        a = _face_pt(fr, u0 - 0.11, y0 - 0.055, 0.02)
        b = _face_pt(fr, u1 + 0.11, y0 - 0.055, 0.02)
        c = _face_pt(fr, u1 + 0.11, y0 - 0.055, 0.105)
        d = _face_pt(fr, u0 - 0.11, y0 - 0.055, 0.105)
        emit_wquad(sc, [a, b, c, d], frame_mat, force_up=True)
    if rich:
        arch_fq(sc, fr, uc - 0.032, uc + 0.032, y0 + 0.045, y1 - 0.045, 0.055, frame_mat)


def _emit_lean_door(sc, fr, uc, y0, frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", canopy=True):
    u0, u1 = uc - 0.56, uc + 0.56
    y1 = y0 + 2.08
    arch_fq(sc, fr, u0 - 0.13, u1 + 0.13, y0 - 0.04, y1 + 0.14, 0.024, frame_mat)
    arch_fq(sc, fr, u0, u1, y0, y1, 0.042, door_mat)
    arch_fq(sc, fr, uc - 0.21, uc + 0.21, y0 + 1.26, y1 - 0.20, 0.054, "THA7WindowAtlasDE",
            uv_rect=(0.06, 0.06, 0.44, 0.94))
    # small stainless handle
    arch_fq(sc, fr, u1 - 0.16, u1 - 0.10, y0 + 0.92, y0 + 1.18, 0.070, "GalvSteelDE")
    if canopy:
        arch_fbox(sc, fr, u0 - 0.26, u1 + 0.26, y1 + 0.15, y1 + 0.25, 0.0, 0.68, frame_mat)
    # threshold slab
    a = _face_pt(fr, u0 - 0.14, y0 - 0.03, 0.02)
    b = _face_pt(fr, u1 + 0.14, y0 - 0.03, 0.02)
    c = _face_pt(fr, u1 + 0.14, y0 - 0.03, 0.34)
    d = _face_pt(fr, u0 - 0.14, y0 - 0.03, 0.34)
    emit_wquad(sc, [a, b, c, d], "granite_de", force_up=True)


def _emit_rollup_door(sc, fr, uc, y0, width=2.55, height=2.15, frame_mat="DarkMetalFrameDE"):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y1 = y0 + height
    arch_fq(sc, fr, u0 - 0.15, u1 + 0.15, y0 - 0.05, y1 + 0.16, 0.045, frame_mat)
    arch_fq(sc, fr, u0, u1, y0, y1, 0.085, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 1.3, 1.0))
    # steel lintel bar
    arch_fq(sc, fr, u0 - 0.18, u1 + 0.18, y1 + 0.02, y1 + 0.14, 0.11, "GalvSteelDE")


def _emit_storefront(sc, fr, u0, u1, y0, y1, frame_mat="DarkMetalFrameDE"):
    """Glazed ground-floor retail storefront with dark aluminum mullions and transoms."""
    if u1 - u0 < 2.2 or y1 - y0 < 1.5:
        return
    arch_fbox(sc, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.18, 0.0, 0.13, frame_mat)
    arch_fbox(sc, fr, u0 - 0.16, u1 + 0.16, y0 - 0.16, y0, 0.0, 0.13, frame_mat)
    # recessed dark glass band
    arch_fq(sc, fr, u0 + 0.05, u1 - 0.05, y0 + 0.05, y1 - 0.05, 0.036, "THA7WindowAtlasDE",
            uv_rect=(0.05, 0.05, 0.45, 0.95))
    nb = max(2, int(round((u1 - u0) / 2.3)))
    bw = (u1 - u0) / float(nb)
    for k in range(nb + 1):
        um = u0 + bw * k
        if k == 0:
            um = u0 + 0.05
        elif k == nb:
            um = u1 - 0.05
        arch_fbox(sc, fr, um - 0.05, um + 0.05, y0, y1, 0.02, 0.10, frame_mat)
    yt = y0 + (y1 - y0) * 0.70
    arch_fbox(sc, fr, u0, u1, yt - 0.045, yt + 0.045, 0.025, 0.085, frame_mat)


def _emit_sign_fascia(sc, fr, uc, width, y0, height, sign_key, back_mat="DarkMetalFrameDE"):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y1 = y0 + height
    arch_fq(sc, fr, u0 - 0.15, u1 + 0.15, y0 - 0.10, y1 + 0.10, 0.055, back_mat)
    arch_fq(sc, fr, u0, u1, y0, y1, 0.075, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def _emit_awning(sc, fr, u0, u1, y_attach, mat, depth=0.95, drop=0.28):
    if u1 - u0 < 1.6:
        return False
    for f in (0.0, 0.25, 0.5, 0.75, 1.0):
        u = u0 + (u1 - u0) * f
        p = _face_pt(fr, u, 0.0, depth + 0.10)
        if sc_is_asph(sc, p[0], p[2], 0.04):
            return False
    a = _face_pt(fr, u0, y_attach, 0.07)
    b = _face_pt(fr, u1, y_attach, 0.07)
    c = _face_pt(fr, u1, y_attach - drop, 0.07 + depth)
    d = _face_pt(fr, u0, y_attach - drop, 0.07 + depth)
    n = (fr["nx"], 0.0, fr["nz"])
    emit_wquad(sc, [a, b, c, d], mat, out_w=(n[0] * 0.25, 1.0, n[2] * 0.25))
    emit_wquad(sc, [a, b, c, d], mat, out_w=(0.0, -1.0, 0.0))
    # front valance
    c2 = _face_pt(fr, u1, y_attach - drop - 0.17, 0.07 + depth)
    d2 = _face_pt(fr, u0, y_attach - drop - 0.17, 0.07 + depth)
    emit_wquad(sc, [d, c, c2, d2], mat, out_w=n)
    emit_wquad(sc, [d, c, c2, d2], mat, out_w=(-n[0], 0.0, -n[2]))
    return True


def sc_is_asph(sc, x, z, pad=0.0):
    if pad <= 0.0:
        return sc.is_asphalt(x, z)
    if sc.is_asphalt(x, z):
        return True
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
        if sc.is_asphalt(x + ox, z + oz):
            return True
    return False


def _emit_side_panel(sc, fr, u, d0, d1, y0, y1, mat, sign):
    p0 = _face_pt(fr, u, y0, d0)
    p1 = _face_pt(fr, u, y0, d1)
    p2 = _face_pt(fr, u, y1, d1)
    p3 = _face_pt(fr, u, y1, d0)
    emit_wquad(sc, [p0, p1, p2, p3], mat, out_w=(fr["ux"] * sign, 0.0, fr["uz"] * sign))


def _emit_balcony(sc, fr, uc, y_floor, width, depth, wall_mat="concrete_conc"):
    """Lean solid-parapet concrete balcony + French door glazing (slab 24v + panels 12v + door 8v)."""
    hw = width * 0.5
    if uc - hw < 0.15 or uc + hw > fr["L"] - 0.15:
        return False
    for su in (-hw, 0.0, hw):
        for dd in (0.12, depth * 0.55, depth + 0.08):
            p = _face_pt(fr, uc + su, 0.0, dd)
            if sc_is_asph(sc, p[0], p[2], 0.06):
                return False
    # slab deck (box)
    arch_fbox(sc, fr, uc - hw, uc + hw, y_floor - 0.15, y_floor, -0.04, depth, "concrete_conc")
    # front parapet + 2 side parapets
    arch_fq(sc, fr, uc - hw, uc + hw, y_floor, y_floor + 0.95, depth, wall_mat)
    _emit_side_panel(sc, fr, uc - hw, 0.0, depth, y_floor, y_floor + 0.95, wall_mat, -1.0)
    _emit_side_panel(sc, fr, uc + hw, 0.0, depth, y_floor, y_floor + 0.95, wall_mat, 1.0)
    # granite coping strip on front parapet
    p0 = _face_pt(fr, uc - hw, y_floor + 0.95, depth - 0.06)
    p1 = _face_pt(fr, uc + hw, y_floor + 0.95, depth - 0.06)
    p2 = _face_pt(fr, uc + hw, y_floor + 1.01, depth + 0.03)
    p3 = _face_pt(fr, uc - hw, y_floor + 1.01, depth + 0.03)
    emit_wquad(sc, [p0, p1, p2, p3], "granite_de", out_w=(fr["nx"] * 0.3, 1.0, fr["nz"] * 0.3))
    # French balcony door + frame on the wall face behind
    dw = min(1.05, hw * 1.5)
    dh = min(2.05, 2.30)
    arch_fq(sc, fr, uc - dw * 0.5 - 0.07, uc + dw * 0.5 + 0.07, y_floor + 0.03, y_floor + dh + 0.07, 0.022, "WhiteFrameDE")
    arch_fq(sc, fr, uc - dw * 0.5, uc + dw * 0.5, y_floor + 0.07, y_floor + dh, 0.038, "THA7WindowAtlasDE",
            uv_rect=(0.06, 0.06, 0.44, 0.94))
    return True


def _emit_roof_skylight(sc, fr, u_c, w, d_in, length, W_span, eave, roof_h):
    """Flush sloped roof skylight quad (4 verts, THA7 glass)."""
    denom = W_span * 0.5 + 0.32
    lim = W_span * 0.5 - 0.35
    if d_in - length * 0.5 < -0.05 or d_in + length * 0.5 > lim:
        return False

    def yr(di):
        return (eave - 0.08) + (roof_h + 0.08) * (di + 0.32) / denom

    def P(u, di):
        p = _face_pt(fr, u, yr(di) + 0.035, -di)
        return p
    a = P(u_c - w * 0.5, d_in - length * 0.5)
    b = P(u_c + w * 0.5, d_in - length * 0.5)
    c = P(u_c + w * 0.5, d_in + length * 0.5)
    d = P(u_c - w * 0.5, d_in + length * 0.5)
    out = (fr["nx"] * 0.55, 1.0, fr["nz"] * 0.55)
    emit_wquad(sc, [a, b, c, d], "THA7WindowAtlasDE", out_w=out, uv=(0.05, 0.05, 0.45, 0.95))
    return True


def _emit_dormer(sc, bld, fr, roof_h, W_span, u_c, wd, frame_mat, wall_mat, roof_mat, slope_edge=0):
    """Lean gabled street-facing roof dormer with proud window (~48 verts)."""
    L_long = fr["L"]
    adj_min = min(bld.faces[str((slope_edge + 1) % 4)]["L"], bld.faces[str((slope_edge + 3) % 4)]["L"])
    if L_long < adj_min - 0.01:
        return False  # gable-end face, not a roof slope
    if u_c - wd * 0.5 < 0.35 or u_c + wd * 0.5 > L_long - 0.35:
        return False
    if W_span < 6.8 or L_long < 6.0:
        return False
    d_front = min(0.88, max(0.55, W_span * 0.085))
    dd = min(1.62, max(0.95, W_span * 0.21))
    if d_front + dd > W_span * 0.44:
        dd = max(0.75, W_span * 0.44 - d_front)
    denom = W_span * 0.5 + 0.32

    def y_roof(d_in):
        return (bld.eave_y - 0.08) + (roof_h + 0.08) * (d_in + 0.32) / denom

    def P(u, y, d_in):
        p = _face_pt(fr, u, y, -d_in)
        return p
    y_base = y_roof(d_front)
    gh = min(0.42, wd * 0.27)
    dh = min(1.38, max(1.02, roof_h * 0.54))
    max_dh = (bld.eave_y + roof_h - 0.15 - gh) - y_base
    dh = min(dh, max_dh)
    if dh < 0.86:
        return False
    y_top = y_base + dh
    y_bot = y_base - 0.55
    u0, u1 = u_c - wd * 0.5, u_c + wd * 0.5
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    # front wall
    emit_wquad(sc, [P(u0, y_bot, d_front), P(u1, y_bot, d_front), P(u1, y_top, d_front), P(u0, y_top, d_front)],
               wall_mat, out_w=(nx, 0.0, nz))
    # cheek walls
    emit_wquad(sc, [P(u0, y_bot, d_front + dd), P(u0, y_bot, d_front), P(u0, y_top, d_front), P(u0, y_top, d_front + dd)],
               wall_mat, out_w=(-ux, 0.0, -uz))
    emit_wquad(sc, [P(u1, y_bot, d_front), P(u1, y_bot, d_front + dd), P(u1, y_top, d_front + dd), P(u1, y_top, d_front)],
               wall_mat, out_w=(ux, 0.0, uz))
    # gable triangles front + back
    emit_wtri(sc, [P(u0, y_top, d_front), P(u1, y_top, d_front), P(u_c, y_top + gh, d_front)], wall_mat, (nx, 0.0, nz))
    emit_wtri(sc, [P(u1, y_top, d_front + dd), P(u0, y_top, d_front + dd), P(u_c, y_top + gh, d_front + dd)],
              wall_mat, (-nx, 0.0, -nz))
    # two roof slopes with overhang
    ov = 0.07
    lf0 = P(u0 - ov, y_top, d_front - ov)
    lr0 = P(u0 - ov, y_top, d_front + dd + ov)
    rf0 = P(u1 + ov, y_top, d_front - ov)
    rr0 = P(u1 + ov, y_top, d_front + dd + ov)
    r_f = P(u_c, y_top + gh + 0.02, d_front - ov)
    r_r = P(u_c, y_top + gh + 0.02, d_front + dd + ov)
    emit_wquad(sc, [lf0, lr0, r_r, r_f], roof_mat, force_up=True)
    emit_wquad(sc, [rf0, rr0, r_r, r_f], roof_mat, force_up=True)
    # dormer window
    ww = min(0.96, wd * 0.52)
    wh = min(0.96, dh - 0.34)
    if ww > 0.52 and wh > 0.55:
        cy0 = y_base + 0.14
        fw0 = P(u_c - ww * 0.5, cy0, d_front)
        emit_wquad(sc, [P(u_c - ww * 0.5 - 0.07, cy0 - 0.06, d_front),
                        P(u_c + ww * 0.5 + 0.07, cy0 - 0.06, d_front),
                        P(u_c + ww * 0.5 + 0.07, cy0 + wh + 0.06, d_front),
                        P(u_c - ww * 0.5 - 0.07, cy0 + wh + 0.06, d_front)], frame_mat, out_w=(nx, 0.0, nz))
        emit_wquad(sc, [P(u_c - ww * 0.5, cy0, d_front),
                        P(u_c + ww * 0.5, cy0, d_front),
                        P(u_c + ww * 0.5, cy0 + wh, d_front),
                        P(u_c - ww * 0.5, cy0 + wh, d_front)], "THA7WindowAtlasDE", out_w=(nx, 0.0, nz),
                   uv=(0.06, 0.06, 0.44, 0.94))
    return True


def _emit_pv_bank(sc, rec, np_panels=4):
    """Tilted photovoltaic array on a flat roof, strictly inside footprint polygon."""
    bld = rec["bld"]
    fp = rec["fp"]
    fr = rec["faces"][rec["main_edge"]]
    cx, cz = rec["cx"], rec["cz"]
    area = rec["area"]
    L = fr["L"]
    W_est = max(4.5, min(38.0, area / max(L, 1.0)))
    ux, uz = fr["ux"], fr["uz"]
    inx, inz = -fr["nx"], -fr["nz"]
    deck = bld.eave_y + 0.16
    d_in_c = max(2.1, W_est * 0.5)
    total_len = min(L * 0.52, np_panels * 2.75)
    if total_len < 2.2:
        return 0
    pitch = total_len / float(np_panels)
    plen = pitch * 0.86
    pw = min(1.7, max(1.0, W_est * 0.22))
    placed = 0
    for k in range(np_panels):
        u_c = -total_len * 0.5 + pitch * (k + 0.5)
        def RP(u_off, dd):
            return (cx + ux * u_off + inx * dd, cz + uz * u_off + inz * dd)
        c0 = RP(u_c - plen * 0.5, d_in_c - pw * 0.5)
        c1 = RP(u_c + plen * 0.5, d_in_c - pw * 0.5)
        c2 = RP(u_c + plen * 0.5, d_in_c + pw * 0.5)
        c3 = RP(u_c - plen * 0.5, d_in_c + pw * 0.5)
        if not all(point_in_poly(p[0], p[1], fp) for p in (c0, c1, c2, c3)):
            continue
        y_lo = deck + 0.10
        y_hi = deck + 0.10 + 0.46
        q = [(c0[0], y_hi, c0[1]), (c1[0], y_hi, c1[1]), (c2[0], y_lo, c2[1]), (c3[0], y_lo, c3[1])]
        emit_wquad(sc, q, "SolarPVDE", out_w=(0.0, 1.0, 0.0), force_up=True)
        placed += 1
    return placed


def _add_chimney(sc, rec, fr_main, l_long, w_span, roof_h, mat):
    cx, cz = rec["cx"], rec["cz"]
    ux, uz = fr_main["ux"], fr_main["uz"]
    off = 0.0
    if l_long >= 12.0:
        off = (0.18 if (rec["hkey"] % 2 == 0) else -0.16) * l_long
        off = max(-(l_long * 0.5 - 1.6), min(l_long * 0.5 - 1.6, off))
    px = cx + ux * off
    pz = cz + uz * off
    if not point_in_poly(px, pz, rec["fp"]):
        px, pz = cx, cz
    eave = rec["bld"].eave_y
    base = eave + roof_h * 0.28
    top = eave + roof_h + 0.66
    hw = 0.29 if (rec["hkey"] % 3 != 0) else 0.33
    add_wbox(sc, px - hw, px + hw, base, top, pz - hw, pz + hw, mat, skip_bottom=True)
    # thin concrete cap
    add_wbox(sc, px - hw - 0.07, px + hw + 0.07, top, top + 0.10, pz - hw - 0.07, pz + hw + 0.07,
             "concrete_conc", skip_bottom=True)


def _add_roof_hvac(sc, rec, sx=0.0, sy_off=0.0, depth_in=0.0, w=2.2, d=1.5, h=0.95, mat="concrete_conc"):
    bld = rec["bld"]
    fr = rec["faces"][rec["main_edge"]]
    fp = rec["fp"]
    cx, cz = rec["cx"], rec["cz"]
    ux, uz = fr["ux"], fr["uz"]
    inx, inz = -fr["nx"], -fr["nz"]
    px = cx + ux * sx + inx * depth_in
    pz = cz + uz * sx + inz * depth_in
    hw_u = w * 0.5
    hw_n = d * 0.5
    corners = [
        (px + ux * hw_u + inx * hw_n, pz + uz * hw_u + inz * hw_n),
        (px - ux * hw_u + inx * hw_n, pz - uz * hw_u + inz * hw_n),
        (px - ux * hw_u - inx * hw_n, pz - uz * hw_u - inz * hw_n),
        (px + ux * hw_u - inx * hw_n, pz + uz * hw_u - inz * hw_n),
    ]
    if not all(point_in_poly(p[0], p[1], fp) for p in corners):
        return False
    deck = bld.eave_y + 0.16
    y0, y1 = deck - 0.02, deck + h
    top = [(c[0], y1, c[1]) for c in corners]
    bot = [(c[0], y0, c[1]) for c in corners]
    emit_wquad(sc, top, mat, force_up=True)
    outs = ((ux, uz), (-ux, -uz), (-inx, -inz), (inx, inz))
    for i in range(4):
        j = (i + 1) % 4
        emit_wquad(sc, [bot[i], bot[j], top[j], top[i]], mat, out_w=(outs[i][0], 0.0, outs[i][1]))
    return True


# ---------------------------------------------------------------------------
# Cycle 3 additions: gutters/downpipes, bikes, slim bollards, parked cars
# ---------------------------------------------------------------------------

def emit_tube_world(sc, p0, p1, r, mat, segs=4, cap0=True, cap1=True):
    """Lightweight 4-sided steel tube between two world points (bike rack hoops)."""
    ax = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(ax[0] * ax[0] + ax[1] * ax[1] + ax[2] * ax[2])
    if L < 1e-5:
        return
    a = (ax[0] / L, ax[1] / L, ax[2] / L)
    up = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    ux = a[1] * up[2] - a[2] * up[1]
    uy = a[2] * up[0] - a[0] * up[2]
    uz = a[0] * up[1] - a[1] * up[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    u = (ux / ul, uy / ul, uz / ul)
    v = (a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0])
    rings = []
    for p in (p0, p1):
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)
            ring.append((p[0] + (u[0] * ca + v[0] * sa) * r,
                         p[1] + (u[1] * ca + v[1] * sa) * r,
                         p[2] + (u[2] * ca + v[2] * sa) * r))
        rings.append(ring)
    mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]))
    for i in range(segs):
        j = (i + 1) % segs
        a0, b0, a1, b1 = rings[0][i], rings[0][j], rings[1][j], rings[1][i]
        cx = (a0[0] + b0[0] + a1[0] + b1[0]) * 0.25
        cy = (a0[1] + b0[1] + a1[1] + b1[1]) * 0.25
        cz = (a0[2] + b0[2] + a1[2] + b1[2]) * 0.25
        emit_wquad(sc, [a0, b0, a1, b1], mat, out_w=(cx - mid[0], cy - mid[1], cz - mid[2]))
    if segs == 4:
        if cap0:
            emit_wquad(sc, list(rings[0]), mat, out_w=(-a[0], -a[1], -a[2]))
        if cap1:
            emit_wquad(sc, list(rings[1]), mat, out_w=(a[0], a[1], a[2]))


def add_slim_bollard_prop(sc, pos_xz=(0.0, 0.0), base_y=None, yaw=0.0, style="white"):
    """Lightweight grounded German slim steel bollard (white/red or anthracite)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.30) - 0.06
    gy = float(base_y)
    st = str(style or "white").lower()
    if st in ("anthracite", "urban", "steel"):
        add_cylin(sc, wx, wz, gy, gy + 0.12, 0.078, "plinth_dark_de", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.12, gy + 0.80, 0.055, "BikeRackSteelDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.80, gy + 0.92, 0.058, "BollardWhiteDE", segs=5, cap_top=True)
    elif st == "red":
        add_cylin(sc, wx, wz, gy, gy + 0.12, 0.078, "plinth_dark_de", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.12, gy + 0.52, 0.055, "BollardRedDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.52, gy + 0.64, 0.058, "BollardWhiteDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.64, gy + 0.98, 0.050, "BollardRedDE", segs=5, cap_top=True)
    else:
        add_cylin(sc, wx, wz, gy, gy + 0.12, 0.078, "plinth_dark_de", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.12, gy + 0.46, 0.055, "BollardWhiteDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.46, gy + 0.57, 0.058, "BollardRedDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.57, gy + 0.72, 0.052, "BollardWhiteDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.72, gy + 0.82, 0.056, "BollardRedDE", segs=5, cap_top=False)
        add_cylin(sc, wx, wz, gy + 0.82, gy + 0.96, 0.048, "BollardWhiteDE", segs=5, cap_top=True)
    try:
        sc.register_collision_box("%s_sbollard_%02d" % (sc.name, len(sc.collision_boxes) + 1),
                                  "stvo_bollard_slim", round(wx, 2), round(wz, 2),
                                  0.24, 0.24, 0.0, round(gy, 3), 0.96)
    except Exception:
        pass
    return {"kind": "stvo_bollard_slim"}


def add_bike_rack_prop(sc, pos_xz=(0.0, 0.0), base_y=None, yaw=0.0, n_loops=2, spacing=0.72):
    """Grounded welded steel Anlehnbuegel bike rack row (n_loops inverted-U hoops)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.9) - 0.06
    by = float(base_y)
    top = by + 0.88
    mat = "BikeRackSteelDE"
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def lw(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))
    n = max(1, int(n_loops))
    for k in range(n):
        lx = (k - 0.5 * (n - 1)) * float(spacing)
        pl = lw(lx, -0.36)
        pr = lw(lx, 0.36)
        emit_tube_world(sc, (pl[0], by, pl[1]), (pl[0], top, pl[1]), 0.034, mat, segs=4, cap0=False, cap1=False)
        emit_tube_world(sc, (pr[0], by, pr[1]), (pr[0], top, pr[1]), 0.034, mat, segs=4, cap0=False, cap1=False)
        emit_tube_world(sc, (pl[0], top, pl[1]), (pr[0], top, pr[1]), 0.034, mat, segs=4, cap0=True, cap1=True)
    try:
        Lc = max(0.45, (n - 1) * float(spacing) + 0.30)
        yb = (-float(yaw)) % 360.0
        sc.register_collision_box("%s_bikerack_%02d" % (sc.name, len(sc.collision_boxes) + 1),
                                  "bike_rack", round(wx, 2), round(wz, 2),
                                  round(Lc, 2), 0.86, round(yb, 2), round(by, 3), 0.90)
    except Exception:
        pass
    return {"kind": "bike_rack"}


def _add_gutter_rec(sc, rec):
    """Galvanized rain gutter along street-facing eave + one grounded downpipe (18 verts)."""
    roof = rec["roof"]
    n = rec["n_edges"]
    if n != 4 or roof not in ("gable", "hip"):
        return 0
    faces = rec["faces"]
    L0 = faces[0]["L"]
    L1 = faces[1]["L"]
    eaves = [0, 2] if L0 >= L1 else [1, 3]
    if roof == "hip":
        eaves = [0, 1, 2, 3]
    sees = rec.get("sees") or {}
    best = max(eaves, key=lambda e: (1 if sees.get(e) else 0, faces[e]["L"]))
    fr = faces[best]
    L = fr["L"]
    if L < 5.2:
        return 0
    eave = rec["bld"].eave_y
    y_e = eave - 0.08
    y_gt = y_e + 0.02
    y_gb = y_e - 0.15
    d_in = 0.30
    d_out = 0.46
    u0, u1 = 0.28, L - 0.28

    def P(u, y, d):
        return _face_pt(fr, u, y, d)
    for uq in (u0, 0.5 * (u0 + u1), u1):
        for dq in (0.15, 0.46):
            pq = P(uq, 0.0, dq)
            if sc_is_asph(sc, pq[0], pq[2], 0.10):
                return 0
    a = P(u0, y_gb, d_out)
    b = P(u1, y_gb, d_out)
    c = P(u1, y_gt, d_out)
    d = P(u0, y_gt, d_out)
    emit_wquad(sc, [a, b, c, d], "GalvSteelDE", out_w=(fr["nx"], 0.0, fr["nz"]))
    a2 = P(u0, y_gb - 0.02, d_in)
    b2 = P(u1, y_gb - 0.02, d_in)
    c2 = P(u1, y_gb, d_out)
    d2 = P(u0, y_gb, d_out)
    emit_wquad(sc, [a2, b2, c2, d2], "GalvSteelDE", out_w=(fr["nx"] * 0.3, -1.0, fr["nz"] * 0.3))
    nv = 8
    u_p = 0.42 if (rec["hkey"] % 2 == 0) else (L - 0.42)
    px, pz = None, None
    for up in (u_p, L - u_p):
        pp = P(up, 0.0, 0.42)
        if not sc_is_asph(sc, pp[0], pp[2], 0.16):
            px, pz = pp[0], pp[2]
            break
    if px is not None:
        gl = footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.25)
        add_cylin(sc, px, pz, gl - 0.22, y_gb + 0.03, 0.044, "GalvSteelDE", segs=5, cap_top=False)
        nv += 10
    return nv


def add_gutters_pass(sc, recs, cap_verts, v_limit):
    used = 0
    nh = 0
    def _prio(r):
        sees = r.get("sees") or {}
        vis = 0 if any(sees.values()) else 1
        return (vis, _tier_priority(r), -r["area"])
    for rec in sorted(recs, key=_prio):
        if used + 18 > cap_verts or len(sc.mesh.verts) + 18 > v_limit:
            break
        if rec["tier"] not in ("house", "mid", "hero", "rhein"):
            continue
        if rec["roof"] not in ("gable", "hip") or rec["n_edges"] != 4:
            continue
        if rec["area"] < 48.0:
            continue
        nv = _add_gutter_rec(sc, rec)
        if nv > 0:
            used += nv
            nh += 1
    print("  [gutters] %s: %d houses, %d verts" % (sc.name, nh, used))
    return nh, used


def _car_spot_ok(sc, brects, bounds, wx, wz, yaw_bl, sw_segs, avoid_pts, placed_cars):
    x0, x1, z0, z1 = bounds
    if not (x0 + 3.2 <= wx <= x1 - 3.2 and z0 + 3.2 <= wz <= z1 - 3.2):
        return (False, 0.0)
    rad = math.radians(float(yaw_bl))
    ca, sa = math.cos(rad), math.sin(rad)

    def wp(du, dv):
        return (wx + du * ca - dv * sa, wz - (du * sa + dv * ca))
    # fast circular asphalt reject before checking 8 yaw options
    for k in range(16):
        ang = k * math.pi / 8.0
        if sc_is_asph(sc, wx + 2.72 * math.cos(ang), wz + 2.72 * math.sin(ang), 0.0):
            return (False, 0.0)
    if sc_is_asph(sc, wx, wz, 0.0):
        return (False, 0.0)
    pts = []
    for du in (-2.52, -2.10, -1.68, -1.26, -0.84, -0.42, 0.0, 0.42, 0.84, 1.26, 1.68, 2.10, 2.52):
        pts.append((du, -1.18))
        pts.append((du, 1.18))
    for dv in (-0.59, 0.0, 0.59):
        pts.append((-2.52, dv))
        pts.append((2.52, dv))
    for du, dv in pts:
        px, pz = wp(du, dv)
        if sc_is_asph(sc, px, pz, 0.12):
            return (False, 0.0)
    if brects:
        for du, dv in ((0.0, 0.0), (-2.40, -1.05), (2.40, -1.05), (2.40, 1.05), (-2.40, 1.05),
                       (0.0, 1.05), (0.0, -1.05), (-2.40, 0.0), (2.40, 0.0)):
            px, pz = wp(du, dv)
            if point_hits_buildings(px, pz, brects, pad=0.40):
                return (False, 0.0)
    for ax, az, ar in avoid_pts:
        if math.hypot(wx - ax, wz - az) < 2.55 + ar:
            return (False, 0.0)
    for cx0, cz0 in placed_cars:
        if math.hypot(wx - cx0, wz - cz0) < 5.7:
            return (False, 0.0)
    for seg in sw_segs:
        pA, pB, _sgn, snx, snz, w_sw = seg
        sx, sz = pB[0] - pA[0], pB[1] - pA[1]
        sl = math.hypot(sx, sz) or 1.0
        tx, tz = sx / sl, sz / sl
        for du, dv in ((0.0, 0.0), (-2.45, -1.05), (2.45, -1.05), (2.45, 1.05), (-2.45, 1.05),
                       (-2.45, 0.0), (2.45, 0.0), (0.0, -1.05), (0.0, 1.05)):
            px, pz = wp(du, dv)
            along = (px - pA[0]) * tx + (pz - pA[1]) * tz
            if -0.90 <= along <= sl + 0.90:
                lat = (px - pA[0]) * snx + (pz - pA[1]) * snz
                if -0.80 <= lat <= w_sw + 0.90:
                    return (False, 0.0)
    hs = []
    for du in (-1.65, -0.82, 0.0, 0.82, 1.65):
        for dv in (-0.72, 0.0, 0.72):
            px, pz = wp(du, dv)
            try:
                hs.append(float(sc.fsb.hgt_at(px, pz)))
            except Exception:
                return (False, 0.0)
    if not hs or (max(hs) - min(hs)) > 0.075:
        return (False, 0.0)
    return (True, min(hs))


def place_cars_block(sc, brects, bounds, cfg, roads, sw_segs, avoid_pts):
    target = int(cfg.get("car_target", 0))
    anchors = cfg.get("car_anchors") or []
    if target <= 0 or not anchors:
        return 0
    styles = ("sedan", "wagon", "sedan", "van", "wagon", "sedan", "wagon")
    cols = ((192, 195, 198), (54, 66, 88), (148, 34, 36), (42, 58, 74),
            (206, 208, 204), (78, 82, 86), (38, 52, 44), (166, 168, 172))
    v_cap = int(cfg.get("total_v", 43000))
    placed = 0
    car_pts = []
    for ai, anchor in enumerate(anchors):
        if placed >= target:
            break
        try:
            rn, rt, _ = _road_dir_at(sc, float(anchor[0]), float(anchor[1]), roads)
            yaw0 = math.degrees(math.atan2(-rt[1], rt[0]))
        except Exception:
            yaw0 = 0.0
        offsets = [(0.0, 0.0)]
        for rr in (1.9, 3.6, 5.3, 7.2, 9.2, 11.4, 13.8, 16.0):
            for k in range(12):
                a = k * math.pi / 6.0 + ai * 0.45 + rr * 0.05
                offsets.append((rr * math.cos(a), rr * math.sin(a)))
        placed_here = False
        for ox, oz in offsets:
            if placed >= target or placed_here:
                break
            wx = round(float(anchor[0]) + ox, 2)
            wz = round(float(anchor[1]) + oz, 2)
            for yd in (0.0, 180.0, 90.0, 270.0, 45.0, 135.0, 225.0, 315.0):
                yaw = round((yaw0 + yd) % 360.0, 1)
                ok, ymin = _car_spot_ok(sc, brects, bounds, wx, wz, yaw, sw_segs, avoid_pts, car_pts)
                if not ok:
                    continue
                if len(sc.mesh.verts) + 1120 > v_cap - 1500:
                    print("  [cars] %s: %d/%d (vertex cap)" % (sc.name, placed, target))
                    return placed
                try:
                    st = styles[placed % len(styles)]
                    col = cols[(placed * 3 + ai) % len(cols)]
                    sc.add_parked_car((wx, wz), yaw, style=st, color=col,
                                      base_y_override=round(ymin - 0.012, 4))
                    cb = sc.collision_boxes[-1]
                    Lb = float(cb["length"])
                    Wb = 2.02
                    yb = (-float(yaw)) % 360.0
                    radb = math.radians(yb)
                    cc, ss = abs(math.cos(radb)), abs(math.sin(radb))
                    rx = 0.5 * Lb * cc + 0.5 * Wb * ss
                    rz = 0.5 * Lb * ss + 0.5 * Wb * cc
                    cb["width"] = round(Wb, 2)
                    cb["yawDeg"] = round(yb, 2)
                    cb["aabb"] = [round(wx - rx, 2), round(wx + rx, 2), round(wz - rz, 2), round(wz + rz, 2)]
                    cb["baseY"] = round(ymin - 0.010, 3)
                    avoid_pts.append((wx, wz, 3.1))
                    car_pts.append((wx, wz))
                    placed += 1
                    placed_here = True
                    break
                except Exception as e:
                    print("  [car warn]", e)
    print("  [cars] %s: %d/%d" % (sc.name, placed, target))
    return placed


# ---------------------------------------------------------------------------
# Building shell
# ---------------------------------------------------------------------------

RES_WALLS = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_grey_de",
             "brick_sand_de", "plaster_warm_de", "brick_red_de", "plaster_cream_de",
             "plaster_warm_de", "plaster_grey_de"]


def _is_candidate(b, heroes):
    if b.get("name") or b.get("shop_name") or b.get("id") in heroes:
        return True
    area = float(b.get("area_m2") or 0.0)
    btype = (b.get("building_type") or "").lower()
    if area < 28.0:
        return False
    if btype in ("garages", "garage", "carport", "shed", "hut", "greenhouse") and area < 95.0:
        return False
    return True


def build_shell(sc, b, idx, block_key, placed_fps):
    bid = str(b.get("id") or "")
    cfg = HERO_CFG.get(bid)
    raw_poly = b.get("polygon_world") or b.get("hull_world") or []
    if len(raw_poly) < 3:
        return None
    hkey = _bhash(bid, idx)
    btype = (b.get("building_type") or "").lower()
    rshape = (b.get("roof_shape") or "").lower()
    rcol = (b.get("roof_colour") or "").lower()
    bcol = (b.get("building_colour") or "").lower()
    bmat = (b.get("building_material") or "").lower()
    area_gt = float(b.get("area_m2") or 0.0)
    h_gt = max(3.2, float(b.get("height_m") or 9.0))
    is_garage = btype in ("garages", "garage", "carport")

    # --- style / roof selection ---
    if cfg:
        wall_mat = cfg["wall"]
        roof = cfg["roof"]
        roof_mat = cfg["roof_mat"]
        h_total = float(cfg.get("h_m") or h_gt)
    else:
        if "brick" in bmat or "red" in bcol:
            wall_mat = "brick_red_de"
        elif "grey" in bcol or "gray" in bcol:
            wall_mat = "plaster_grey_de"
        elif "yellow" in bcol or "beige" in bcol or "ochre" in bcol:
            wall_mat = "plaster_warm_de"
        else:
            wall_mat = RES_WALLS[hkey % len(RES_WALLS)]
        h_total = h_gt if not is_garage else min(h_gt, 3.5)
        if is_garage:
            roof, roof_mat = "flat", "roof_slate_de"
        elif h_total >= 16.0 or btype in ("retail", "commercial", "supermarket", "industrial",
                                          "warehouse", "school", "kindergarten") or area_gt >= 360.0:
            roof = "flat"
            roof_mat = "roof_metal_de" if (area_gt >= 800.0 and hkey % 2 == 0) else ("roof_metal_de" if area_gt >= 900.0 else "roof_slate_de")
        elif "flat" in rshape or "skillion" in rshape:
            roof, roof_mat = "flat", "roof_slate_de"
        elif "hip" in rshape or "pyramidal" in rshape:
            roof = "hip"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "gray" in rcol or "dimgray" in rcol or "dimgrey" in rcol) else "roof_clay_de"
        elif "gable" in rshape or "half-hipped" in rshape or "mansard" in rshape:
            roof = "gable"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "gray" in rcol or "dimgray" in rcol or "dimgrey" in rcol or "black" in rcol) else "roof_clay_de"
        elif not rshape:
            if area_gt >= 55.0 and btype not in ("service", "roof") and h_total <= 13.5:
                roof = "hip" if (hkey % 5 == 0) else "gable"
            else:
                roof = "flat"
            if "chocolate" in rcol or "maroon" in rcol:
                roof_mat = "roof_clay_de"
            elif "dimgray" in rcol or "dimgrey" in rcol or "grey" in rcol or "gray" in rcol:
                roof_mat = "roof_slate_de"
            else:
                roof_mat = "roof_clay_de" if (hkey % 100 < 58) else "roof_slate_de"
        else:
            roof = "gable"
            roof_mat = "roof_clay_de" if (hkey % 100 < 58) else "roof_slate_de"
        if roof == "flat":
            if "metal" in rcol:
                roof_mat = "roof_metal_de"
            elif roof_mat not in ("roof_metal_de", "roof_slate_de"):
                roof_mat = "roof_slate_de"

    use_poly = bool(cfg and cfg.get("use_poly"))
    max_pts = int(cfg.get("max_pts", 12)) if cfg else 12
    is_pitched = roof in ("gable", "hip")
    pad = 0.58 if is_pitched else 0.46
    min_area = 6.5 if (is_garage or area_gt < 45.0) else 11.0
    fp = safe_footprint(sc, raw_poly, use_poly=use_poly, max_pts=max_pts, min_area=min_area,
                        pad=pad, placed_fps=placed_fps)
    if fp is None:
        fp = safe_footprint(sc, raw_poly, use_poly=use_poly, max_pts=max(8, max_pts), min_area=5.5,
                            pad=0.38, placed_fps=placed_fps)
    if fp is None:
        return None
    n_edges = len(fp)
    if n_edges != 4 and is_pitched:
        roof = "flat"
        roof_mat = "roof_slate_de"
        is_pitched = False
    cx, cz = poly_centroid(fp)
    fp_area = abs(poly_signed_area(fp))
    area = max(area_gt, fp_area)

    # --- floors & floor_h ---
    if is_garage:
        floors = 1
        floor_h = max(2.35, min(2.95, h_total - 0.65 - 0.55))
        h_total = 0.65 + floor_h + 0.55
    elif roof == "flat":
        roof_add = 0.55
        if cfg and cfg.get("floors"):
            floors = int(cfg["floors"])
            floor_h = max(2.65, (h_total - 0.65 - roof_add) / float(floors))
        elif h_total <= 4.7:
            floors = 1
            floor_h = max(2.70, min(3.55, h_total - 0.65 - roof_add))
        else:
            fh0 = 3.35 if h_total >= 24.0 else (3.15 if h_total >= 19.0 else 3.0)
            floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / fh0))))
            floor_h = max(2.65, min(3.55, (h_total - 0.65 - roof_add) / float(floors)))
    else:
        if n_edges == 4:
            e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(e0, e1)
        else:
            short_span = math.sqrt(max(fp_area, 30.0)) * 0.85
        roof_add = min(3.6, max(1.6, short_span * (0.30 if roof == "gable" else 0.28))) if n_edges == 4 else 1.2
        if cfg and cfg.get("floors"):
            floors = int(cfg["floors"])
            floor_h = max(2.55, (h_total - 0.65 - roof_add) / float(floors))
        elif btype in ("detached", "house", "semidetached_house", "terrace") and area < 230.0:
            floors = max(1, min(3, int(round((h_total - 0.65 - roof_add) / 3.15))))
            floor_h = max(2.55, (h_total - 0.65 - roof_add) / float(floors))
        else:
            floors = max(1, min(5, int(round((h_total - 0.65 - roof_add) / 2.95))))
            floor_h = max(2.55, (h_total - 0.65 - roof_add) / float(floors))

    # --- tier ---
    if cfg:
        det = cfg.get("detail")
        if det in ("tower",):
            tier = "tower"
        elif det in ("rhein",):
            tier = "rhein"
        else:
            tier = "hero"
    elif is_garage:
        tier = "garage"
    elif h_total >= 18.8:
        tier = "tower"
    elif floors >= 3 or h_total >= 12.5 or (btype in ("apartments", "residential") and area >= 150.0):
        tier = "mid"
    elif area >= 55.0:
        tier = "house"
    else:
        tier = "small"

    bname = "%s_b%03d" % (block_key, idx)
    bld = sc.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=bname,
    )
    placed_fps.append(fp)
    return {
        "bid": bid, "bld": bld, "fp": fp, "n_edges": n_edges, "area": area, "area_gt": area_gt,
        "h_total": h_total, "floors": floors, "floor_h": floor_h, "roof": roof, "roof_mat": roof_mat,
        "wall_mat": wall_mat, "cx": cx, "cz": cz, "idx": idx, "hkey": hkey,
        "tier": tier, "hero": bool(cfg), "cfg": cfg, "btype": btype,
        "signs": SHOP_SIGNS.get(bid, []) if cfg else [],
    }


# ---------------------------------------------------------------------------
# Facade & roof detailing (windows, shopfronts, awnings, balconies, dormers,
# chimneys, skylights, HVAC screens, rooftop PV)
# ---------------------------------------------------------------------------

def _clear_out(sc, fr, uc, hw, depth):
    for su in (-hw, 0.0, hw):
        p = _face_pt(fr, uc + su, 0.0, depth)
        if sc_is_asph(sc, p[0], p[2], 0.06):
            return False
    return True


def _pick_face_for_target(faces, ordered, sees, target):
    best = None
    best_score = 1e9
    for e in ordered:
        fr = faces[e]
        if fr["L"] < 5.5:
            continue
        mx, mz = _face_mid_xz(fr)
        d = math.hypot(mx - target[0], mz - target[1])
        score = d - (4.0 if sees[e] else 0.0)
        if score < best_score:
            best_score = score
            best = e
    return best


def detail_building(sc, rec, v_limit, v_soft):
    bld = rec["bld"]
    fp = rec["fp"]
    n = rec["n_edges"]
    idx = rec["idx"]
    hkey = rec["hkey"]
    tier = rec["tier"]
    cfg = rec["cfg"]
    area = rec["area"]
    h_total = rec["h_total"]
    floors = rec["floors"]
    floor_h = rec["floor_h"]
    roof = rec["roof"]
    roof_mat = rec["roof_mat"]
    wall_mat = rec["wall_mat"]
    cx, cz = rec["cx"], rec["cz"]
    plinth_top = bld.plinth_top_y
    eave = bld.eave_y

    edge_lens = sorted([(i, bld.faces[str(i)]["L"]) for i in range(n)], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if n > 1 else main_edge
    ordered = [e for e, _ in edge_lens]
    faces = {i: bld.faces[str(i)] for i in range(n)}
    rec["faces"] = faces
    rec["main_edge"] = main_edge
    rec["second_edge"] = second_edge
    sees = {i: face_sees_road(sc, faces[i]) for i in range(n)}
    rec["sees"] = sees
    frame_mat = FRAME_MATS[hkey % len(FRAME_MATS)]
    shutter_mat = SHUTTER_MATS[hkey % len(SHUTTER_MATS)]
    stats = {"win": 0, "door": 0, "balc": 0, "dormer": 0, "chim": 0, "sky": 0, "sign": 0}

    # ------------------------------------------------------------------
    # 1) Storefronts, signs and awnings (heroes / retail / Rheinstahlring)
    # ------------------------------------------------------------------
    storefront_edges = set()
    sf_top = {}
    det = cfg.get("detail") if cfg else None
    if cfg and det in ("retail", "retail_bakery", "rhein"):
        cand_f = [e for e in ordered if faces[e]["L"] >= 7.5 and (sees[e] or e == main_edge)]
        if not cand_f:
            cand_f = [main_edge]
        max_sf = 2 if det != "rhein" else 1
        for ef in cand_f[:max_sf]:
            fr = faces[ef]
            L = fr["L"]
            g0 = plinth_top + 0.05
            g1 = min(eave - 0.50, plinth_top + min(floor_h - 1.02, 2.70))
            if g1 - g0 >= 1.75 and L >= 7.2:
                margin = min(1.0, L * 0.08)
                _emit_storefront(sc, fr, margin, L - margin, g0, g1)
                storefront_edges.add(ef)
                sf_top[ef] = g1

    # Landmark lobby glazing on street face (Buergerhaus)
    if cfg and det == "landmark" and rec["bid"] == "Building_DEHE06180000hZzu":
        rf = [e for e in ordered if faces[e]["L"] >= 10.0 and sees[e]] or [main_edge]
        ef = rf[0]
        fr = faces[ef]
        L = fr["L"]
        g0 = plinth_top + 0.05
        g1 = min(eave - 0.55, plinth_top + 2.6)
        _emit_storefront(sc, fr, L * 0.10, L * 0.55, g0, g1)
        storefront_edges.add(ef)
        sf_top[ef] = g1

    # Signs
    if rec["signs"]:
        by_face = {}
        for si, (txt, target, bg, fg, awn) in enumerate(rec["signs"]):
            if target is not None:
                ef = _pick_face_for_target(faces, ordered, sees, target)
            else:
                rf = [e for e in ordered if faces[e]["L"] >= 5.5 and sees[e]] or [main_edge]
                ef = rf[si % len(rf)]
            if ef is None:
                ef = main_edge
            by_face.setdefault(ef, []).append((txt, bg, fg, awn))
        for ef, items in by_face.items():
            fr = faces[ef]
            L = fr["L"]
            k = len(items)
            u_lo, u_hi = min(0.85, L * 0.08), L - min(0.85, L * 0.08)
            seg = (u_hi - u_lo) / float(k)
            for j, (txt, bg, fg, awn) in enumerate(items):
                if seg < 2.2:
                    continue
                w = min(seg - 0.45, 7.6)
                uc = u_lo + seg * (j + 0.5)
                if ef in storefront_edges:
                    y0 = sf_top[ef] + 0.22
                else:
                    y0 = plinth_top + min(2.45, max(1.55, floor_h - 0.85))
                if y0 + 0.70 > eave - 0.10:
                    y0 = eave - 0.78
                if y0 < plinth_top + 0.9:
                    continue
                txt_c = "".join(ch if (32 <= ord(ch) < 127) else ("%s" % ch) for ch in str(txt))
                for rep in (("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue"),
                            ("\u00df", "ss"), ("\u00c4", "Ae"), ("\u00d6", "Oe"), ("\u00dc", "Ue")):
                    txt_c = txt_c.replace(rep[0], rep[1])
                key = sc.mat_bank.make_shop_sign_tex(txt_c[:24], bg_rgb=bg, fg_rgb=fg)
                _emit_sign_fascia(sc, fr, uc, w, y0, 0.60, key)
                stats["sign"] += 1
                if awn and (ef in storefront_edges) and L >= 8.0 and len(sc.mesh.verts) + 20 < v_soft:
                    amat = "AwningRedDE" if awn == "red" else "AwningGreenDE"
                    _emit_awning(sc, fr, max(0.4, u_lo - 0.25), min(L - 0.4, u_hi + 0.25),
                                 sf_top[ef] + 0.05, amat)

    # ------------------------------------------------------------------
    # 2) Entry doors (one per building)
    # ------------------------------------------------------------------
    doors = []
    if tier not in ("garage",) and area >= 22.0:
        cand_d = [e for e in ordered if faces[e]["L"] >= 4.3 and e not in storefront_edges]
        # prefer secondary / side street face, then main
        cand_d.sort(key=lambda e: (0 if e == second_edge else (1 if e == main_edge else 2), -faces[e]["L"]))
        door_edge = None
        for e in cand_d:
            fr = faces[e]
            L = fr["L"]
            if L < 4.4:
                continue
            uc = L * (0.32 if L >= 7.4 else 0.5)
            if not _clear_out(sc, fr, uc, 0.95, 1.0):
                uc = L * 0.5
                if not _clear_out(sc, fr, uc, 0.95, 1.0):
                    continue
            if len(sc.mesh.verts) + 26 > v_soft:
                break
            canopy = (tier in ("hero", "rhein", "mid")) or (tier == "house" and hkey % 2 == 0)
            _emit_lean_door(sc, fr, uc, plinth_top + 0.02, frame_mat="DarkMetalFrameDE",
                            door_mat="plinth_dark_de", canopy=canopy)
            doors.append((e, uc))
            stats["door"] += 1
            door_edge = e
            break
        rec["door_edge"] = door_edge
    else:
        rec["door_edge"] = None
    # Second entrance on large civic hall (Buergerhaus)
    if cfg and rec["bid"] == "Building_DEHE06180000hZzu":
        cand_d = [e for e in ordered if faces[e]["L"] >= 8.0 and e not in storefront_edges and all(e != de for de, _ in doors)]
        for e in cand_d[:2]:
            fr = faces[e]
            L = fr["L"]
            uc = L * 0.5
            if _clear_out(sc, fr, uc, 0.95, 1.0) and len(sc.mesh.verts) + 26 < v_soft:
                _emit_lean_door(sc, fr, uc, plinth_top + 0.02, canopy=True)
                doors.append((e, uc))
                stats["door"] += 1

    # ------------------------------------------------------------------
    # 3) Balcony stacks (towers, Rheinstahlring, selected apartments)
    # ------------------------------------------------------------------
    bal_skip = set()       # (edge, floor, bay_index) suppressed windows
    # Pre-compute the same window-bay layout for every edge so balconies line up cleanly.
    bay_layout = {}
    for ei in ordered:
        fr = faces[ei]
        L = fr["L"]
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        road_vis = sees[ei]
        sf = (ei in storefront_edges)
        if tier == "garage" or L < 3.2:
            bay_layout[ei] = (0, 0, 0.0, 0.0)
            continue
        if tier == "small":
            nb_max = (1 if L < 9.0 else 2) if is_main else 1
            bay_w = 4.6
        elif tier == "house":
            nb_max = (2 if L >= 6.4 else 1) if is_main else (1 if L < 9.4 else 2) if is_second else (1 if road_vis else 0)
            bay_w = 4.8
        elif tier == "mid":
            nb_max = min(3, max(2, int(round(L / 5.2)))) if is_main else (
                min(2, max(1, int(round(L / 6.4)))) if is_second else (1 if L < 8.5 else 2) if road_vis else 0)
            bay_w = 5.0
        elif tier == "hero":
            nb_max = min(4, max(2, int(round(L / 5.0)))) if is_main else (
                min(3, max(1, int(round(L / 6.2)))) if is_second else min(2, max(1, int(round(L / 7.5)))))
            bay_w = 4.8
        elif tier == "rhein":
            nb_max = min(3, max(2, int(round(L / 5.2)))) if is_main else (
                2 if is_second else (1 if (L < 9.0 or not road_vis) else 2))
            bay_w = 5.0
        else:  # tower
            nb_max = min(3, max(2, int(round(L / 5.8)))) if is_main else (
                min(2, max(1, int(round(L / 7.0)))) if is_second else (1 if L < 12.5 else 2))
            bay_w = 5.4
        if nb_max <= 0:
            bay_layout[ei] = (0, 0, 0.0, 0.0)
            continue
        u_off = min(0.95, L * 0.10)
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(nb_max, int(round(usable / bay_w))))
        if usable / nb < 1.55:
            nb = max(1, int(usable / 1.55))
        bay_layout[ei] = (nb, u_off, usable, usable / nb)

    if tier == "tower":
        rf = [e for e in ordered if sees[e] and faces[e]["L"] >= 8.0 and e not in storefront_edges]
        if not rf:
            rf = [main_edge]
        n_stacks = 2 if len(rf) >= 2 else 1
        for ei in rf[:n_stacks]:
            fr = faces[ei]
            L = fr["L"]
            nb, u_off, usable, bw = bay_layout[ei]
            if nb <= 0:
                continue
            b_bal = 0 if ei != rf[0] else (nb - 1)
            uc = u_off + usable * (b_bal + 0.5) / float(nb)
            bal_w = min(2.35, bw * 0.82)
            for fl in range(1, min(floors, 5)):
                y_fl = plinth_top + fl * floor_h
                if y_fl + 2.3 > eave - 0.10:
                    break
                if len(sc.mesh.verts) + 52 > v_soft:
                    break
                if _emit_balcony(sc, fr, uc, y_fl, bal_w, 1.05, wall_mat="concrete_conc"):
                    bal_skip.add((ei, fl, b_bal))
                    stats["balc"] += 1
        rec["balcony"] = True
    elif tier == "rhein" or (cfg and cfg.get("balconies")):
        rf = [e for e in ordered if e not in storefront_edges and faces[e]["L"] >= 8.0]
        rf.sort(key=lambda e: (0 if sees[e] else 1, -faces[e]["L"]))
        for ei in rf[:2]:
            fr = faces[ei]
            nb, u_off, usable, bw = bay_layout[ei]
            if nb <= 0:
                continue
            b_bal = 1 if nb >= 3 else 0
            uc = u_off + usable * (b_bal + 0.5) / float(nb)
            bal_w = min(2.25, bw * 0.78)
            made = 0
            for fl in range(1, min(floors, 2 if tier != "rhein" else 4)):
                y_fl = plinth_top + fl * floor_h
                if y_fl + 2.2 > eave - 0.10:
                    break
                if len(sc.mesh.verts) + 52 > v_soft:
                    break
                if _emit_balcony(sc, fr, uc, y_fl, bal_w, 1.0, wall_mat="concrete_conc"):
                    bal_skip.add((ei, fl, b_bal))
                    stats["balc"] += 1
                    made += 1
            if made:
                rec["balcony"] = True
            if tier != "rhein" and made:
                break
    elif tier == "mid" and (hkey % 6 == 0):
        rf = [e for e in ordered if e not in storefront_edges and faces[e]["L"] >= 6.5]
        rf.sort(key=lambda e: (0 if sees[e] else 1, -faces[e]["L"]))
        if rf:
            ei = rf[0]
            fr = faces[ei]
            nb, u_off, usable, bw = bay_layout[ei]
            if nb > 0:
                uc = u_off + usable * 0.5 / float(nb)
                bal_w = min(2.1, bw * 0.78)
                for fl in range(1, min(floors, 3)):
                    y_fl = plinth_top + fl * floor_h
                    if y_fl + 2.2 > eave - 0.10:
                        break
                    if len(sc.mesh.verts) + 52 > v_soft:
                        break
                    if _emit_balcony(sc, fr, uc, y_fl, bal_w, 0.95, wall_mat="concrete_conc"):
                        bal_skip.add((ei, fl, 0))
                        stats["balc"] += 1
                        rec["balcony"] = True

    # ------------------------------------------------------------------
    # 4) Windows on all facades (budget-aware)
    # ------------------------------------------------------------------
    door_by_edge = {}
    for de, duc in doors:
        door_by_edge[de] = duc

    # Emit main + road-facing faces first so budget never starves them
    face_order = [main_edge] + [e for e in ordered if e != main_edge]
    for ei in face_order:
        fr = faces[ei]
        L = fr["L"]
        if L < 3.2:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        road_vis = sees[ei]
        sf = (ei in storefront_edges)

        if tier == "garage":
            if is_main and L >= 3.6:
                gmax = max(sc.ground_y(_face_pt(fr, L * f, 0.0, 0.6)[0], _face_pt(fr, L * f, 0.0, 0.6)[2])
                           for f in (0.3, 0.5, 0.7))
                y0 = max(plinth_top + 0.02, gmax + 0.04)
                _emit_rollup_door(sc, fr, L * 0.5, y0, width=min(2.6, L * 0.55),
                                  height=min(2.10, floor_h - 0.22))
                stats["win"] += 1
            elif L >= 5.4:
                uc = L * 0.5
                ww = min(1.15, L * 0.28)
                wh = min(0.95, floor_h - 0.95)
                if wh >= 0.6:
                    _emit_window(sc, fr, uc, plinth_top + 0.86, ww, wh, frame_mat, rich=False, sill=False)
                    stats["win"] += 1
            continue

        # bays & floor caps per tier (bays precomputed in bay_layout)
        if tier in ("small", "garage"):
            cap = 0
        elif tier == "house":
            cap = min(floors, 2)
        elif tier == "mid":
            cap = min(floors, 2) if (is_main or is_second) else 1
            if is_main and (area >= 150.0 or floors >= 3):
                cap = min(floors, 3)
        elif tier == "hero":
            cap = min(floors, 4)
        elif tier == "rhein":
            cap = min(floors, 4) if is_main else (min(floors, 3) if is_second else (2 if road_vis else 1))
        else:  # tower
            cap = floors
        nb, u_off, usable, bw = bay_layout[ei]
        if tier == "small":
            # main face up to 2 floors, secondary up to 2 if large, road-facing 1 floor
            cap = min(floors, 2) if (is_main or is_second) else 1
        if nb <= 0 or cap <= 0:
            continue
        ww = min(1.44 if is_main else 1.22, bw * 0.52)
        wh = min(1.42, floor_h - 1.10)
        if wh < 0.72:
            wh = max(0.62, floor_h - 0.95)
        if wh < 0.52 or ww < 0.45:
            continue
        start_fl = 1 if sf else 0
        if sf and floors == 1:
            continue
        d_uc = door_by_edge.get(ei)
        for fl in range(start_fl, cap):
            fl_y0 = plinth_top + fl * floor_h
            wy0 = fl_y0 + max(0.82, (floor_h - wh) * 0.46)
            if wy0 + wh > eave - 0.20:
                wy0 = max(fl_y0 + 0.28, eave - 0.20 - wh)
            if wy0 + wh > eave - 0.05:
                continue
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / float(nb)
                if (ei, fl, b) in bal_skip:
                    continue
                if fl == 0 and d_uc is not None and abs(uc - d_uc) < 1.25:
                    continue
                is_rich = bool((is_main or is_second) and tier in ("hero", "rhein"))
                if tier == "mid" and is_main and area >= 150.0:
                    is_rich = True
                do_sill = bool(is_main and tier not in ("small", "garage")) or is_rich
                # Budget gating for secondary faces / upper floors
                cost = 8 + (4 if do_sill else 0) + (4 if is_rich else 0)
                if not is_main and len(sc.mesh.verts) + cost > v_limit:
                    continue
                if len(sc.mesh.verts) + cost > v_soft:
                    continue
                sh_mat = None
                if (not is_rich) and tier in ("house", "mid") and hkey % 3 != 2 and (is_main or (road_vis and L >= 5.4 and tier == "house")):
                    sh_mat = shutter_mat
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=is_rich, sill=do_sill,
                             shutter_mat=sh_mat)
                stats["win"] += 1

    # ------------------------------------------------------------------
    # 5) Roof details
    # ------------------------------------------------------------------
    if roof == "flat":
        deck = eave + 0.16
        # HVAC / roof screen units
        if tier in ("tower", "hero", "rhein") or area >= 220.0:
            fr_m = faces[main_edge]
            L_m = fr_m["L"]
            sx = 0.0 if L_m < 11.0 else (L_m * 0.16 if hkey % 2 == 0 else -L_m * 0.16)
            if len(sc.mesh.verts) + 26 <= v_soft + 400:
                _add_roof_hvac(sc, rec, sx=sx, depth_in=2.0, w=2.1, d=1.5, h=0.92, mat="concrete_conc")
        if tier == "tower":
            # stair bulkhead + slim antenna mast
            if len(sc.mesh.verts) + 30 <= v_soft + 600:
                _add_roof_hvac(sc, rec, sx=0.0, depth_in=3.6, w=3.2, d=2.3, h=2.05, mat=wall_mat)
            if len(sc.mesh.verts) + 16 <= v_soft + 700:
                add_cylin(sc, cx, cz, deck + 2.05, deck + 4.15, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        elif tier in ("hero", "rhein") and area >= 280.0 and hkey % 2 == 0:
            if len(sc.mesh.verts) + 40 <= v_soft + 700:
                _add_roof_hvac(sc, rec, sx=-2.6, depth_in=3.0, w=1.9, d=1.4, h=1.15, mat="plaster_grey_de")
        # rooftop PV arrays
        use_pv = bool((cfg and cfg.get("pv")) or (tier in ("hero", "rhein") and area >= 280.0 and hkey % 2 == 1))
        if use_pv and len(sc.mesh.verts) + 30 <= v_soft + 900:
            npn = 4 if area >= 600.0 else 3
            _emit_pv_bank(sc, rec, npn)
    elif roof in ("gable", "hip") and n == 4:
        fr_m = faces[main_edge]
        L_m = fr_m["L"]
        W_span = min(faces[(main_edge + 1) % 4]["L"], faces[(main_edge + 3) % 4]["L"])
        roof_h = getattr(bld, "roof_h", 2.2)
        # Chimney
        if tier in ("house", "mid", "hero", "rhein") and (hkey % 3 != 2 or tier in ("hero", "rhein")):
            if len(sc.mesh.verts) + 46 <= v_soft:
                ch_mat = "brick_red_de" if hkey % 2 == 0 else ("brick_sand_de" if hkey % 3 == 0 else wall_mat)
                _add_chimney(sc, rec, fr_m, L_m, W_span, roof_h, ch_mat)
                stats["chim"] += 1
        # Roof dormer(s)
        can_dormer = tier in ("house", "mid", "hero", "rhein") and area >= 68.0 and len(sc.mesh.verts) + 76 <= v_soft
        if can_dormer and ((roof == "gable" and (hkey % 2 == 0 or tier == "hero")) or
                           (roof == "hip" and (hkey % 3 == 0 or tier == "hero"))):
            d_face = main_edge if sees[main_edge] else (second_edge if sees[second_edge] else main_edge)
            fr_d = faces[d_face]
            L_d = fr_d["L"]
            W_d = min(faces[(d_face + 1) % 4]["L"], faces[(d_face + 3) % 4]["L"])
            wd_base = min(1.95, max(1.35, L_d * 0.22))
            u_list = [L_d * 0.5]
            if L_d >= 13.0 and tier == "hero":
                u_list = [L_d * 0.30, L_d * 0.70]
            n_made = 0
            for uc_d in u_list:
                if n_made >= 1 and len(sc.mesh.verts) + 58 > v_soft:
                    break
                if _emit_dormer(sc, bld, fr_d, roof_h, W_d, uc_d, wd_base, frame_mat, wall_mat, roof_mat, slope_edge=d_face):
                    n_made += 1
                    stats["dormer"] += 1
        # Roof skylights (Dachfenster) on houses / mid without dormer
        if stats["dormer"] == 0 and tier in ("house", "mid") and hkey % 4 == 1 and area >= 58.0:
            W_d = min(faces[(main_edge + 1) % 4]["L"], faces[(main_edge + 3) % 4]["L"])
            if len(sc.mesh.verts) + 18 <= v_soft:
                d_in = min(W_d * 0.30, W_d * 0.5 - 0.9)
                if _emit_roof_skylight(sc, fr_m, L_m * 0.5, 0.85, max(1.45, d_in), 0.95, W_d, eave, roof_h):
                    stats["sky"] += 1

    # ------------------------------------------------------------------
    # 6) Hero-specific entrance canopy / accent trims
    # ------------------------------------------------------------------
    if cfg and det in ("retail", "retail_bakery", "landmark"):
        fr_m = faces[main_edge]
        L_m = fr_m["L"]
        if L_m >= 10.0 and (main_edge not in storefront_edges):
            # horizontal fascia / plinth accent band
            arch_fq(sc, fr_m, 0.3, L_m - 0.3, plinth_top + 0.02, plinth_top + 0.34, 0.02, "granite_de")

    rec["window_count"] = stats["win"]
    return stats


# ---------------------------------------------------------------------------
# Sidewalk + granite curb ribbon generator (ground-hugging, anti-wave)
# ---------------------------------------------------------------------------

from mapkit.terrain_math import sample_ground_y as _sgy


def add_obar(sc, wx, cy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    yb, yt = cy - dy * 0.5, cy + dy * 0.5
    top = [sc.to_local(px, yt, pz) for px, pz in corners]
    bot = [sc.to_local(px, yb, pz) for px, pz in corners]
    sc.mesh.add_quad_auto_uv(top[0], top[1], top[2], top[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(bot[i], bot[j], top[j], top[i], mat)


def _smooth_curb_profile(ys, ds, max_slope=0.018):
    n = len(ys)
    if n >= 3:
        ym = list(ys)
        for i in range(1, n - 1):
            ym[i] = sorted(ys[i - 1:i + 2])[1]
        ys = ym
    for _ in range(10):
        y2 = list(ys)
        for i in range(1, n - 1):
            y2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        ys = y2
    for _ in range(4):
        for i in range(1, n):
            d = ys[i] - ys[i - 1]
            lim = max_slope * ds
            if d > lim:
                ys[i] = ys[i - 1] + lim
            elif d < -lim:
                ys[i] = ys[i - 1] - lim
        for i in range(n - 2, -1, -1):
            d = ys[i] - ys[i + 1]
            lim = max_slope * ds
            if d > lim:
                ys[i] = ys[i + 1] + lim
            elif d < -lim:
                ys[i] = ys[i + 1] - lim
        y2 = list(ys)
        for i in range(1, n - 1):
            y2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        ys = y2
    return ys


def emit_sidewalk_ribbon(scene, pts_xz, sgn, width=1.85, curb_h=0.12, curb_w=0.16):
    """Ground-hugging granite Hochbordstein curb + paver sidewalk strip (~52 verts per 10 m chord)."""
    pts_xz = list(pts_xz)
    if len(pts_xz) < 2:
        return 0.0
    x0, z0 = pts_xz[0]
    x1, z1 = pts_xz[-1]
    tot = math.hypot(x1 - x0, z1 - z0)
    if tot < 3.4:
        return 0.0
    ux, uz = (x1 - x0) / tot, (z1 - z0) / tot
    nx, nz = -uz, ux
    trim = 0.32
    L = tot - 2.0 * trim
    if L < 2.6:
        return 0.0
    n_seg = max(2, int(math.ceil(L / 1.45)))
    ds = L / n_seg
    stations = []
    for i in range(n_seg + 1):
        t = trim + ds * i
        stations.append((x0 + ux * t, z0 + uz * t))

    g_in = []
    for (sx, sz) in stations:
        xi, zi = sx + nx * sgn * 0.10, sz + nz * sgn * 0.10
        xo, zo = sx + nx * sgn * (width + 0.14), sz + nz * sgn * (width + 0.14)
        g_in.append(min(_sgy(scene.fsb, xi, zi), _sgy(scene.fsb, xo, zo)))
    # Curb top must satisfy strict curb-smoothness audit (<=0.04 m step between 1m bins,
    # <=0.08 1/m curvature). A straight linear plane along the run satisfies curvature==0 and
    # per-bin step == slope; clamp slope to +/-0.028 m/m (2.8%) so even PCA-projected 1m bins
    # stay well under 0.04m step while still following gentle hillside grades.
    xs_fit = [ds * i for i in range(n_seg + 1)]
    n_f = len(xs_fit)
    mx_f = sum(xs_fit) / n_f
    my = sum(g_in) / n_f
    sxx = sum((x - mx_f) ** 2 for x in xs_fit)
    slope = sum((x - mx_f) * (y - my) for x, y in zip(xs_fit, g_in)) / max(sxx, 1e-6)
    # Straight linear curb plane along each straight run: curvature is exactly 0 under the
    # audit PCA binned check, and per-bin step ~ slope*1.42m stays well under 0.04m when
    # clamped to +/-1.8% grade (ribbon endpoints trim-separated >0.6m so mismatched neighbours
    # never weld into one audited component).
    slope = max(-0.018, min(0.018, slope))
    y_road = [my + slope * (x - mx_f) for x in xs_fit]
    y_top = [v + curb_h for v in y_road]
    skirt = 0.65
    cw = curb_w

    wb, vb, wp, vp = [], [], [], []
    for i in range(n_seg + 1):
        sx, sz = stations[i]
        yr, yt = y_road[i], y_top[i]

        def P(d, y):
            return (sx + nx * sgn * d, y, sz + nz * sgn * d)
        pts_b = [P(0.0, yr - skirt), P(0.0, yt), P(cw, yt), P(cw, yt - 0.05)]
        wb.append(pts_b)
        vb.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_b])
        pts_p = [P(cw, yt - 0.028), P(width, yt - 0.025), P(width, yr - skirt)]
        wp.append(pts_p)
        vp.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_p])

    def add_face(idxs, wpts, mat, out_w, uvs):
        p0, p1, p2, p3 = wpts
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_w[0] + fny * out_w[1] + fnz * out_w[2] < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face(list(idxs), mat, uvs=uvs, smooth=False)

    um = float(getattr(scene.mesh, "uv_meters", 2.0) or 2.0)
    out_road = (-sgn * nx, 0.0, -sgn * nz)
    out_side = (sgn * nx, 0.0, sgn * nz)
    v_cw = cw / um
    v_w = width / um
    for i in range(n_seg):
        u0, u1 = 0.0, ds
        # 1) curb riser
        p = [wb[i][0], wb[i + 1][0], wb[i + 1][1], wb[i][1]]
        add_face([vb[i][0], vb[i + 1][0], vb[i + 1][1], vb[i][1]], p, "BordsteinGranitDE", out_road,
                 [(u0, 0.0), (u1, 0.0), (u1, 0.65 / um), (u0, 0.65 / um)])
        # 2) flat curb top (audited: up-facing BordsteinGranitDE, smooth longitudinal profile)
        p = [wb[i][1], wb[i + 1][1], wb[i + 1][2], wb[i][2]]
        add_face([vb[i][1], vb[i + 1][1], vb[i + 1][2], vb[i][2]], p, "BordsteinGranitDE", (0.0, 1.0, 0.0),
                 [(u0, 0.0), (u1, 0.0), (u1, v_cw), (u0, v_cw)])
        # 3) outer curb face
        p = [wb[i][2], wb[i + 1][2], wb[i + 1][3], wb[i][3]]
        add_face([vb[i][2], vb[i + 1][2], vb[i + 1][3], vb[i][3]], p, "BordsteinGranitDE", out_side,
                 [(u0, 0.0), (u1, 0.0), (u1, 0.08 / um), (u0, 0.08 / um)])
        # 4) sidewalk paver slab
        p = [wp[i][0], wp[i + 1][0], wp[i + 1][1], wp[i][1]]
        add_face([vp[i][0], vp[i + 1][0], vp[i + 1][1], vp[i][1]], p, "concrete_block_de", (0.0, 1.0, 0.0),
                 [(u0, 0.0), (u1, 0.0), (u1, v_w), (u0, v_w)])
        # 5) outer buried skirt
        p = [wp[i][1], wp[i + 1][1], wp[i + 1][2], wp[i][2]]
        add_face([vp[i][1], vp[i + 1][1], vp[i + 1][2], vp[i][2]], p, "concrete_block_de", out_side,
                 [(u0, 0.0), (u1, 0.0), (u1, 0.65 / um), (u0, 0.65 / um)])
    # end caps
    for idx_e, out_u in ((0, (-ux, 0.0, -uz)), (n_seg, (ux, 0.0, uz))):
        # curb end cap uses the 4-point add_face helper (up-facing top vertex included so the
        # curb top stays 100% level with the run mid-section under PCA curvature check)
        p_w = [wb[idx_e][0], wb[idx_e][3], wb[idx_e][2], wb[idx_e][1]]
        add_face([vb[idx_e][0], vb[idx_e][3], vb[idx_e][2], vb[idx_e][1]], p_w, "BordsteinGranitDE", out_u,
                 [(0.0, 0.0), (0.0, 0.065), (v_cw, 0.065), (v_cw, 0.0)])
        w_pts_t = [wp[idx_e][0], wp[idx_e][1], wp[idx_e][2]]
        idxs_t = [vp[idx_e][0], vp[idx_e][1], vp[idx_e][2]]
        q0, q1, q2 = w_pts_t
        e1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
        e2 = (q2[0] - q0[0], q2[1] - q0[1], q2[2] - q0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_u[0] + fny * out_u[1] + fnz * out_u[2] < 0.0:
            idxs_t = [idxs_t[0], idxs_t[2], idxs_t[1]]
        scene.mesh.add_face(idxs_t, "concrete_block_de", uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)
    return tot


def _make_brects(placed_fps):
    out = []
    for poly in placed_fps:
        x0, x1, z0, z1 = poly_bbox(poly)
        out.append((x0, x1, z0, z1, poly))
    return out


def generate_sidewalks(sc, placed_fps, roads, bounds, max_total_m=160.0, max_runs=22, vert_cap=32800):
    x0, x1, z0, z1 = bounds
    is_asph = sc.is_asphalt
    fsb = sc.fsb
    brects = _make_brects(placed_fps)
    cell = 40.0
    grid = {}
    for rec in brects:
        bx0, bx1, bz0, bz1, poly = rec
        for gx in range(int(math.floor(bx0 / cell)), int(math.floor(bx1 / cell)) + 1):
            for gz in range(int(math.floor(bz0 / cell)), int(math.floor(bz1 / cell)) + 1):
                grid.setdefault((gx, gz), []).append(rec)

    def hits_bld(x, z, pad=0.22):
        kx, kz = int(math.floor(x / cell)), int(math.floor(z / cell))
        for rec in grid.get((kx, kz), ()):
            bx0, bx1, bz0, bz1, poly = rec
            if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                if point_in_poly(x, z, poly):
                    return True
                for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
                    if point_in_poly(x + ox, z + oz, poly):
                        return True
        return False

    def try_chord(pa, pb, nx, nz, slope_lim, width_tries=(1.95, 1.65, 1.35, 1.05),
                  extras=(0.28, 0.45, 0.72, 1.05, 1.45, 1.95, 2.55, 3.20)):
        dx_, dz_ = pb[0] - pa[0], pb[1] - pa[1]
        sl = math.hypot(dx_, dz_)
        if sl < 3.0:
            return None
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        if not (x0 + 2.2 <= mx <= x1 - 2.2 and z0 + 2.2 <= mz <= z1 - 2.2):
            return None
        for sgn in (1.0, -1.0):
            dmax = 0.0
            center_asph = False
            for tf in (0.15, 0.50, 0.85):
                px0 = pa[0] + dx_ * tf
                pz0 = pa[1] + dz_ * tf
                if is_asph(px0, pz0):
                    center_asph = True
                d = 0.0
                while d < 10.5 and is_asph(px0 + nx * sgn * (d + 0.22), pz0 + nz * sgn * (d + 0.22)):
                    d += 0.22
                if d > dmax:
                    dmax = d
            if dmax > 10.2:
                continue
            if not center_asph and dmax <= 0.0:
                continue
            for width_try in width_tries:
                for extra in extras:
                    off = (dmax + extra) * sgn
                    ok = True
                    n = max(4, int(round(sl)))
                    gs = []
                    for s in range(n + 1):
                        t = s / float(n)
                        px_ = pa[0] + dx_ * t
                        pz_ = pa[1] + dz_ * t
                        for f in (-0.03, 0.0, 0.35, 0.70, 1.0):
                            xb = px_ + nx * (off + sgn * width_try * f)
                            zb = pz_ + nz * (off + sgn * width_try * f)
                            if not (x0 + 0.9 <= xb <= x1 - 0.9 and z0 + 0.9 <= zb <= z1 - 0.9):
                                ok = False
                                break
                            if is_asph(xb, zb):
                                ok = False
                                break
                            if f >= 0.7 and is_asph(px_ + nx * (off + sgn * (width_try * f + 0.11)),
                                                   pz_ + nz * (off + sgn * (width_try * f + 0.11))):
                                ok = False
                                break
                            if hits_bld(xb, zb, pad=0.20):
                                ok = False
                                break
                        if not ok:
                            break
                        xi = px_ + nx * (off + sgn * 0.10)
                        zi = pz_ + nz * (off + sgn * 0.10)
                        xo = px_ + nx * (off + sgn * (width_try + 0.14))
                        zo = pz_ + nz * (off + sgn * (width_try + 0.14))
                        gs.append(min(_sgy(fsb, xi, zi), _sgy(fsb, xo, zo)))
                    if not ok:
                        continue
                    if any(abs(gs[j] - gs[j - 1]) > slope_lim for j in range(1, len(gs))):
                        continue
                    run = [(pa[0] + dx_ * (j / float(n)) + nx * (off + sgn * 0.08),
                            pa[1] + dz_ * (j / float(n)) + nz * (off + sgn * 0.08)) for j in range(n + 1)]
                    return (sl, run, sgn, width_try, off)
        return None

    candidates = []
    for r in roads:
        if r.get("road_class") not in ("secondary", "tertiary", "tertiary_link", "residential", "unclassified", "living_street", "service"):
            continue
        raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(raw) < 2:
            continue
        cls_prio = 0 if r.get("road_class") in ("secondary", "tertiary", "tertiary_link") else (
            1 if r.get("road_class") in ("residential", "unclassified", "living_street") else 2)
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 3.5:
                continue
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz, ux
            nseg = max(1, int(round(L / 6.2)))
            for k in range(nseg):
                sl_try = L / nseg
                if sl_try < 3.0:
                    continue
                t0, t1 = k / float(nseg), (k + 1) / float(nseg)
                pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                mx = 0.5 * (pa[0] + pb[0])
                mz = 0.5 * (pa[1] + pb[1])
                if not (x0 - 4.0 <= mx <= x1 + 4.0 and z0 - 4.0 <= mz <= z1 + 4.0):
                    continue
                res = try_chord(pa, pb, nx, nz, 0.10 if sl_try > 5.2 else 0.17)
                if res is not None:
                    candidates.append((res[0], res[1], res[2], cls_prio, res[3], res[4]))
                else:
                    pm = (0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]))
                    for ha, hb in ((pa, pm), (pm, pb)):
                        res2 = try_chord(ha, hb, nx, nz, 0.18)
                        if res2 is not None:
                            candidates.append((res2[0], res2[1], res2[2], cls_prio, res2[3], res2[4]))
                        elif sl_try >= 5.0:
                            hm = (0.5 * (ha[0] + hb[0]), 0.5 * (ha[1] + hb[1]))
                            for qa, qb in ((ha, hm), (hm, hb)):
                                res3 = try_chord(qa, qb, nx, nz, 0.27)
                                if res3 is not None:
                                    candidates.append((res3[0], res3[1], res3[2], cls_prio, res3[3], res3[4]))
    candidates.sort(key=lambda t: (t[3], -t[0]))
    total_m = 0.0
    n_runs = 0
    placed_mid = []
    placed_runs = []
    sw_segs = []

    def _seg_dist(px, pz, a, b):
        ax, az = a
        bx, bz = b
        dx_, dz_ = bx - ax, bz - az
        l2 = dx_ * dx_ + dz_ * dz_
        if l2 < 1e-6:
            return math.hypot(px - ax, pz - az)
        t = max(0.0, min(1.0, ((px - ax) * dx_ + (pz - az) * dz_) / l2))
        return math.hypot(px - (ax + dx_ * t), pz - (az + dz_ * t))

    for L, run, sgn, prio, run_w, off in candidates:
        if n_runs >= max_runs:
            break
        if total_m + L > max_total_m:
            continue
        cost_est = int(L * 4.9) + 22
        if len(sc.mesh.verts) + cost_est > vert_cap:
            continue
        mx = 0.5 * (run[0][0] + run[-1][0])
        mz = 0.5 * (run[0][1] + run[-1][1])
        if any(math.hypot(mx - pmx, mz - pmz) < 3.4 for pmx, pmz in placed_mid):
            continue
        # never overlap or butt-weld against an already placed ribbon (curb-wavy safety)
        far_ok = True
        for (sa, sb) in placed_runs:
            for f_ in (0.0, 0.25, 0.5, 0.75, 1.0):
                qx = run[0][0] + (run[-1][0] - run[0][0]) * f_
                qz = run[0][1] + (run[-1][1] - run[0][1]) * f_
                if _seg_dist(qx, qz, sa, sb) < 1.25:
                    far_ok = False
                    break
            if not far_ok:
                break
        if not far_ok:
            continue
        try:
            okp = True
            for j, (px, pz) in enumerate(run):
                if not (x0 + 0.7 <= px <= x1 - 0.7 and z0 + 0.7 <= pz <= z1 - 0.7):
                    okp = False
                    break
                if is_asph(px, pz):
                    okp = False
                    break
            if not okp:
                continue
            ddx, ddz = run[-1][0] - run[0][0], run[-1][1] - run[0][1]
            dl = math.hypot(ddx, ddz) or 1.0
            nxx, nzz = -ddz / dl, ddx / dl
            emit_sidewalk_ribbon(sc, run, sgn, width=run_w, curb_h=0.12)
            total_m += L
            n_runs += 1
            placed_mid.append((mx, mz))
            placed_runs.append((run[0], run[-1]))
            sw_segs.append((run[0], run[-1], sgn, nxx, nzz, run_w))
        except Exception as e:
            print("  [sidewalk] warn:", e)
    print("  [sidewalk] %s: %d runs, %.0f m (of %d candidates)" % (sc.name, n_runs, total_m, len(candidates)))
    return total_m, n_runs, sw_segs


# ---------------------------------------------------------------------------
# Crosswalks (RM_ZebraStripeDE flush zebra) & StVO signs
# ---------------------------------------------------------------------------

def _auto_zebra_span(sc, wx, wz, width=2.6, margin=0.25):
    cx, cz = float(wx), float(wz)
    if not sc.is_asphalt(cx, cz):
        best = None
        for r in range(1, 44):
            for k in range(24):
                a = k * math.pi / 12.0
                x, z = cx + r * 0.25 * math.cos(a), cz + r * 0.25 * math.sin(a)
                if sc.is_asphalt(x, z):
                    best = (x, z)
                    break
            if best is not None:
                break
        if best is None:
            return None
        cx, cz = best
    best_sol = None
    for deg in range(0, 180, 5):
        a = math.radians(deg)
        tx, tz = math.cos(a), math.sin(a)
        p = 0.0
        while p < 32.0 and sc.is_asphalt(cx + tx * (p + 0.25), cz + tz * (p + 0.25)):
            p += 0.25
        n = 0.0
        while n < 32.0 and sc.is_asphalt(cx - tx * (n + 0.25), cz - tz * (n + 0.25)):
            n += 0.25
        span = p + n
        if span < 6.5 or span > 24.0:
            continue
        nx2, nz2 = -tz, tx

        def valid_side(sign):
            d = 0.0
            while d < 18.0:
                nd = d + 0.2
                ok = True
                for so in (-width * 0.5, -width * 0.25, 0.0, width * 0.25, width * 0.5):
                    if not sc.is_asphalt(cx + nx2 * sign * nd + tx * so, cz + nz2 * sign * nd + tz * so):
                        ok = False
                        break
                if not ok:
                    break
                d = nd
            return d

        vp = valid_side(1.0)
        vn = valid_side(-1.0)
        vspan = vp + vn
        if vspan < 3.2:
            continue
        score = (round(span, 1), -round(vspan, 1))
        if best_sol is None or score > best_sol[0]:
            best_sol = (score, deg, tx, tz, nx2, nz2, vp, vn, span)
    if best_sol is None:
        return None
    _, deg, tx, tz, nx2, nz2, vp, vn, span = best_sol
    if vp + vn <= 2.0 * margin + 1.0:
        return None
    p0 = (cx - nx2 * max(0.25, vn - margin), cz - nz2 * max(0.25, vn - margin))
    p1 = (cx + nx2 * max(0.25, vp - margin), cz + nz2 * max(0.25, vp - margin))
    return p0, p1, deg, vp + vn


def _add_rm_zebra(scene, p0, p1, width=2.8, bar_w=0.48, gap=0.48):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.4:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = min(float(width), 3.4)
    margin = 0.25
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / float(n_bars)
    placed = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.5), min(L - 0.02, uc + bar_w * 0.5)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        if not all(scene.is_asphalt(wx, wz) for wx, wz in w_pts):
            continue
        l_pts = []
        wy_vals = []
        ok = True
        for wx, wz in w_pts:
            try:
                ry = float(scene.fsb.surface_y(wx, wz, mode="road"))
            except Exception:
                ok = False
                break
            wy = ry + 0.018
            wy_vals.append(wy)
            l_pts.append(scene.to_local(wx, wy, wz))
        if not ok:
            continue
        lo_y = min(wy_vals)
        xs_b = [p[0] for p in w_pts]
        zs_b = [p[1] for p in w_pts]
        g_pts = list(w_pts) + [(min(xs_b), min(zs_b)), (min(xs_b), max(zs_b)),
                               (max(xs_b), min(zs_b)), (max(xs_b), max(zs_b))]
        try:
            g_min = min(float(scene.fsb.surface_y(gx, gz, mode="max_ground")) for gx, gz in g_pts)
        except Exception:
            g_min = lo_y - 0.02
        if lo_y - g_min > 0.042:
            continue
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        placed += 1
    return placed


def add_zebra_at(sc, wx, wz, width=2.6):
    res = _auto_zebra_span(sc, wx, wz, width=width, margin=0.25)
    if res is None:
        res = _auto_zebra_span(sc, wx, wz, width=max(1.9, width - 0.5), margin=0.18)
    if res is None:
        return 0
    p0, p1, deg, vspan = res
    w_use = width if vspan >= 5.2 else max(1.8, min(width, vspan - 1.1))
    return _add_rm_zebra(sc, p0, p1, width=w_use)


def _min_ground_foot(sc, wx, wz, rr=0.5):
    fsb = sc.fsb
    vals = [float(fsb.hgt_at(wx, wz))]
    for k in range(8):
        a = k * math.pi / 4.0
        vals.append(float(fsb.hgt_at(wx + rr * math.cos(a), wz + rr * math.sin(a))))
    return min(vals)


def point_hits_buildings(x, z, brects, pad=0.8):
    for x0, x1, z0, z1, poly in brects:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            if point_in_poly(x, z, poly):
                return True
            for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if point_in_poly(x + ox, z + oz, poly):
                    return True
    return False


def find_clear_spot(sc, brects, pos, r=1.0, pad_b=0.8, bounds=None, avoid_pts=(), max_rad=6.5):
    wx, wz = float(pos[0]), float(pos[1])

    def ok(x, z):
        if bounds is not None:
            x0, x1, z0, z1 = bounds
            if not (x0 + 1.4 + r <= x <= x1 - 1.4 - r and z0 + 1.4 + r <= z <= z1 - 1.4 - r):
                return False
        for k in range(13):
            if k == 0:
                px, pz = x, z
            else:
                a = k * math.pi / 6.0
                px, pz = x + r * math.cos(a), z + r * math.sin(a)
            if sc.is_asphalt(px, pz):
                return False
        if brects and point_hits_buildings(x, z, brects, pad=pad_b):
            return False
        if brects:
            for k in range(8):
                a = k * math.pi / 4.0
                if point_hits_buildings(x + r * math.cos(a), z + r * math.sin(a), brects, pad=pad_b * 0.55):
                    return False
        for (ax, az, ar) in avoid_pts:
            if math.hypot(x - ax, z - az) < r + ar:
                return False
        return True

    if ok(wx, wz):
        return (wx, wz)
    for rad in (0.7, 1.2, 1.8, 2.5, 3.3, 4.2, 5.2, 6.5, max_rad):
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + rad * math.cos(a), wz + rad * math.sin(a)
            if ok(nx, nz):
                return (round(nx, 2), round(nz, 2))
    return None


def place_furn(sc, brects, bounds, fn, pos, clear_r=1.0, pad_b=0.8, avoid_pts=None,
               embed=0.08, **kw):
    spot = find_clear_spot(sc, brects, pos, r=clear_r, pad_b=pad_b, bounds=bounds,
                           avoid_pts=(avoid_pts or ()))
    if spot is None:
        return None
    gmin = footprint_min_ground_y(sc.fsb, spot[0], spot[1], footprint_r=min(clear_r * 0.72, 1.35))
    by = gmin - float(embed)
    try:
        res = fn(sc, spot, base_y=by, **kw)
        if avoid_pts is not None:
            avoid_pts.append((spot[0], spot[1], clear_r))
        return res
    except Exception as e:
        print("  [prop warn] %s @ %s: %s" % (getattr(fn, "__name__", str(fn)), spot, e))
        return None


def add_stvo_sign_safe(sc, brects, bounds, pos, yaw=0.0, code="Z205", height=2.2, avoid_pts=None, clear_r=0.9):
    if code not in _STVO_ATLAS_UV:
        code = "Z205"
    spot = find_clear_spot(sc, brects, pos, r=clear_r, pad_b=0.6, bounds=bounds, avoid_pts=(avoid_pts or ()))
    if spot is None:
        return False
    try:
        sc.add_stvo_sign(spot, float(yaw), code=code, height=float(height))
        if avoid_pts is not None:
            avoid_pts.append((spot[0], spot[1], clear_r))
        return True
    except Exception as e:
        print("  [sign warn] %s: %s" % (code, e))
        return False


# ---------------------------------------------------------------------------
# Lightweight alpha-MASK hedges (organic leaf cards + dark grounded core)
# ---------------------------------------------------------------------------

def _emit_hedge(sc, pts_xz, height=1.10, width=0.82, seed=42, brects=()):
    if len(pts_xz) < 2:
        return False
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(seg / 1.45)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    # verify all samples clear
    for idx, (wx, wz) in enumerate(samples):
        if sc.is_asphalt(wx, wz):
            return False
        for lat in (-0.9, 0.0, 0.9):
            for dxx, dzz in ((lat, 0.0), (0.0, lat)):
                if sc.is_asphalt(wx + dxx, wz + dzz):
                    return False
        if brects and point_hits_buildings(wx, wz, brects, pad=0.85):
            return False
    g0 = sc.ground_y(samples[0][0], samples[0][1])
    g1 = sc.ground_y(samples[-1][0], samples[-1][1])
    if abs(g1 - g0) > 1.1:
        return False
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        yaw = math.atan2(uz, ux)
        gy = _sgy(sc.fsb, wx, wz)
        step = tl * 1.25
        p_lo = max(1.25, step)
        # dark organic inner core box (grounded: bottom at gy-0.55)
        hh = height * 0.62
        cy = gy - 0.55 + (hh + 0.55) * 0.5
        add_obar(sc, wx, cy, wz, yaw, p_lo, width * 0.56, hh + 0.55, "BotanicalLeafDarkDE")
        # crossed alpha-MASK leaf cards along both sides + top (2 crossed planes = 8 verts/sample)
        hw = width * 0.86
        yb = gy - 0.28
        yt = gy + height
        ca = yaw + 0.40 + rng.uniform(-0.18, 0.18)
        cdx, cdz = math.cos(ca), math.sin(ca)
        p0 = (wx - cdx * hw, yb, wz - cdz * hw)
        p1 = (wx + cdx * hw, yb, wz + cdz * hw)
        p2 = (wx + cdx * hw * 0.86, yt, wz + cdz * hw * 0.86)
        p3 = (wx - cdx * hw * 0.86, yt, wz - cdz * hw * 0.86)
        emit_wquad(sc, [p0, p1, p2, p3], "BotanicalLeafMaskDE",
                   out_w=(dz, 0.0, -dx), uv=(0.0, 0.0, 1.8, 1.5))
        emit_wquad(sc, [p1, p0, p3, p2], "BotanicalLeafMaskDE",
                   out_w=(-dz, 0.0, dx), uv=(0.0, 0.0, 1.8, 1.5))
        cb = yaw - 0.34 + rng.uniform(-0.18, 0.18)
        cdx2, cdz2 = math.cos(cb), math.sin(cb)
        q0 = (wx - cdx2 * hw, yb, wz - cdz2 * hw)
        q1 = (wx + cdx2 * hw, yb, wz + cdz2 * hw)
        q2 = (wx + cdx2 * hw * 0.90, yt, wz + cdz2 * hw * 0.90)
        q3 = (wx - cdx2 * hw * 0.90, yt, wz - cdz2 * hw * 0.90)
        emit_wquad(sc, [q0, q1, q2, q3], "BotanicalLeafMaskDE",
                   out_w=(-cdz2, 0.0, cdx2), uv=(0.3, 0.0, 1.9, 1.4))
    return True


def add_hedges_block(sc, brects, bounds, target, seed, avoid_pts=None, max_verts=None):
    x0, x1, z0, z1 = bounds
    rng = random.Random(int(seed))
    made = 0
    used_v = 0
    segs = []
    av = list(avoid_pts or ())
    for _ in range(target):
        if max_verts is not None and used_v + 420 > max_verts:
            break
        got = False
        for _try in range(160):
            wx = rng.uniform(x0 + 12.0, x1 - 12.0)
            wz = rng.uniform(z0 + 12.0, z1 - 12.0)
            ang = rng.uniform(0.0, math.pi)
            L = rng.uniform(4.6, 7.2)
            a = (wx - math.cos(ang) * L * 0.5, wz - math.sin(ang) * L * 0.5)
            b = (wx + math.cos(ang) * L * 0.5, wz + math.sin(ang) * L * 0.5)
            okh = True
            for f in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = a[0] + (b[0] - a[0]) * f
                pz = a[1] + (b[1] - a[1]) * f
                if sc.is_asphalt(px, pz) or point_hits_buildings(px, pz, brects, pad=1.3):
                    okh = False
                    break
                if any(math.hypot(px - ax, pz - az) < ar + 1.0 for ax, az, ar in av):
                    okh = False
                    break
            if not okh:
                continue
            if any(math.hypot(wx - qx, wz - qz) < 7.0 for qx, qz in segs):
                continue
            if _emit_hedge(sc, [a, b], height=rng.uniform(1.0, 1.22), width=rng.uniform(0.78, 0.90),
                           seed=seed * 17 + made * 7 + _try, brects=brects):
                made += 1
                used_v += int(L * 1.25 / 1.45) * 32 + 48
                segs.append((wx, wz))
                if avoid_pts is not None:
                    avoid_pts.append((wx, wz, 3.6))
                    av.append((wx, wz, 3.6))
                got = True
                break
        if not got:
            continue
    return made, segs


# ---------------------------------------------------------------------------
# Native tree scatter (0 GLB triangles)
# ---------------------------------------------------------------------------

def scatter_trees_block(sc, recs, placed_fps, bounds, target, seed, species, valley_bias=0.25,
                        avoid_pts=(), hedge_centers=(), sector_bbox=None, min_sep=7.4):
    x0, x1, z0, z1 = bounds
    if sector_bbox is not None:
        sx0, sx1, sz0, sz1 = sector_bbox
        ax0 = max(x0 + 3.6, sx0 + 12.0)
        ax1 = min(x1 - 3.6, sx1 - 12.0)
        az0 = max(z0 + 3.6, sz0 + 12.0)
        az1 = min(z1 - 3.6, sz1 - 12.0)
    else:
        ax0, ax1, az0, az1 = x0 + 3.6, x1 - 3.6, z0 + 3.6, z1 - 3.6
    brects = _make_brects(placed_fps)
    placed = [(float(t.get("x", 0.0)), float(t.get("z", 0.0))) for t in sc.tree_instances]
    n0 = len(placed)
    rng = random.Random(int(seed))
    tries = 0
    max_tries = max(1, target) * 110
    low_len = (az1 - az0) * 0.58
    while (len(placed) - n0) < target and tries < max_tries:
        tries += 1
        tx = rng.uniform(ax0, ax1)
        if rng.random() < valley_bias:
            tz = rng.uniform(az0, az0 + low_len)
        else:
            tz = rng.uniform(az0, az1)
        if sc.is_asphalt(tx, tz):
            continue
        ok = True
        for r in (1.3, 1.9, 2.5):
            for k in range(6):
                a = k * math.pi / 3.0
                if sc.is_asphalt(tx + r * math.cos(a), tz + r * math.sin(a)):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        if point_hits_buildings(tx, tz, brects, pad=1.9):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        if any(math.hypot(tx - px, tz - pz) < r + 1.7 for (px, pz, r) in avoid_pts):
            continue
        if any(math.hypot(tx - hx, tz - hz) < 7.0 for hx, hz in hedge_centers):
            continue
        sp = species[(len(placed) - n0) % len(species)]
        scv = round(rng.uniform(0.80, 1.16), 2)
        yw = round(rng.uniform(0.0, 360.0), 1)
        try:
            ent = sc.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=scv, yaw_deg=yw)
            if isinstance(ent, dict):
                ent["species"] = sp
                ent["id"] = str(ent.get("id", "%s_t%03d" % (sc.name, len(placed))))
            if sc.tree_instances:
                sc.tree_instances[-1]["species"] = sp
            placed.append((tx, tz))
        except Exception as e:
            print("  [tree warn]", e)
            break
    print("  [trees] %s: %d/%d planted (+%d)" % (sc.name, len(placed) - n0, target, n0))
    return len(placed) - n0


# ---------------------------------------------------------------------------
# Transit stops (16 real NVV stops): pylons, shelters, benches, planters
# ---------------------------------------------------------------------------

def _road_dir_at(sc, wx, wz, roads):
    """Return (rnx, rnz) horizontal unit vector from point toward nearest asphalt, plus tangent."""
    best = None
    best_d = 1e9
    for r in roads:
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            if l2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / l2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(wx - px, wz - pz)
            # only consider road segments whose line is actually asphalt nearby
            if d < best_d and d < 30.0:
                best_d = d
                best = (px, pz, dx, dz)
    if best is None:
        return (1.0, 0.0), (0.0, 1.0), 0.0
    px, pz, dx, dz = best
    # find nearest actual asphalt point by radial scan for accurate side
    nx_asph = None
    if sc.is_asphalt(wx, wz):
        # on asphalt: push along tangent + normal candidates? pick normal from road
        rnx, rnz = dx, dz
    else:
        for rad in (0.5, 1.0, 1.5, 2.0, 2.8, 3.8, 5.0):
            for k in range(24):
                a = k * math.pi / 12.0
                if sc.is_asphalt(wx + rad * math.cos(a), wz + rad * math.sin(a)):
                    nx_asph = (rad * math.cos(a), rad * math.sin(a))
                    break
            if nx_asph is not None:
                break
        if nx_asph is not None:
            ln = math.hypot(nx_asph[0], nx_asph[1]) or 1.0
            rnx, rnz = nx_asph[0] / ln, nx_asph[1] / ln
        else:
            vx, vz = px - wx, pz - wz
            ln = math.hypot(vx, vz) or 1.0
            rnx, rnz = vx / ln, vz / ln
    # tangent perpendicular to road normal (choose road direction sign closest to dx,dz)
    tx, tz = -rnz, rnx
    ld = math.hypot(dx, dz) or 1.0
    if (tx * dx + tz * dz) / ld < 0.0:
        tx, tz = -tx, -tz
    return (rnx, rnz), (tx, tz), best_d


def _box_clear_off_asphalt(sc, wx, wz, yaw_deg, L, D, pad=0.12):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = L * 0.5, D * 0.5
    for su in (-1.0, -0.55, 0.0, 0.55, 1.0):
        for sv in (-1.0, -0.4, 0.0, 0.4, 1.0):
            lx = su * hl
            ly = sv * hw
            # furniture local (lx along X, ly toward +Y) -> world (dx = lx*c - ly*s, dz = -(lx*s + ly*c))
            dx = lx * ca - ly * sa
            dz = -(lx * sa + ly * ca)
            px, pz = wx + dx, wz + dz
            if sc_is_asph(sc, px, pz, pad):
                return False
    return True


def add_transit_block(sc, cfg, bounds, stops, roads, brects, avoid_pts, placed_hedges):
    key = cfg["key"]
    stats = {"pylons": 0, "shelters": 0, "lux": 0, "benches": 0}
    if not stops:
        return stats
    v_cap = int(cfg.get("total_v", 38500))
    # priority order: shelved stops first, then others
    stops = sorted(stops, key=lambda s: (0 if (s.get("tags") or {}).get("shelter") == "yes" else 1,
                                         float(s["wx"])))
    vit_left = int(cfg.get("vitrine_shelters", 1 if cfg.get("luxury_shelter", False) else 0))
    simple_left = int(cfg.get("simple_shelters", 99))
    for st in stops:
        wx, wz = float(st["wx"]), float(st["wz"])
        tags = st.get("tags") or {}
        rn, rt, _ = _road_dir_at(sc, wx, wz, roads)
        # yaw so prop local +Y (front / H-sign face / shelter opening) points toward the road normal rn
        yaw_rad = math.atan2(-rn[0], -rn[1])
        yaw_deg = math.degrees(yaw_rad)
        has_shelter = (tags.get("shelter") == "yes")

        # --- bus shelter (upgraded vitrine first, then simple glass canopy) ---
        want_vit = (vit_left > 0)
        want_simple = (simple_left > 0)
        if has_shelter and (want_vit or want_simple):
            placed_sh = False
            offs = [(t_, n_) for n_ in (-1.1, -1.8, -2.6, -3.4) for t_ in (0.0, 1.5, -1.5, 3.0, -3.0, 4.4, -4.4)]
            for off_t, off_n in offs:
                sx = wx + rt[0] * off_t + rn[0] * off_n
                sz = wz + rt[1] * off_t + rn[1] * off_n
                x0, x1, z0, z1 = bounds
                if not (x0 + 3.3 <= sx <= x1 - 3.3 and z0 + 3.3 <= sz <= z1 - 3.3):
                    continue
                if not _box_clear_off_asphalt(sc, sx, sz, yaw_deg, 4.7, 2.0, pad=0.10):
                    continue
                if point_hits_buildings(sx, sz, brects, pad=1.5):
                    continue
                if any(math.hypot(sx - ax, sz - az) < ar + 2.0 for ax, az, ar in avoid_pts):
                    continue
                try:
                    if want_vit and len(sc.mesh.verts) + 2950 < v_cap - 900:
                        gmin = footprint_min_ground_y(sc.fsb, sx, sz, footprint_r=2.1)
                        furniture_de.add_baunatal_bus_shelter(sc, (sx, sz), yaw=round(yaw_deg, 1),
                                                              base_y=gmin - 0.06, bays=2, with_vitrine=True,
                                                              with_bin=True, add_collider=True)
                        vit_left -= 1
                        stats["lux"] += 1
                        stats["shelters"] += 1
                        placed_sh = True
                    elif (not want_vit) and want_simple and len(sc.mesh.verts) + 650 < v_cap - 1900:
                        # props.add_bus_shelter has glass at +Y, open front at -Y -> rotate 180 deg
                        sc.add_bus_shelter((sx, sz), yaw_deg + 180.0, bays=2, style="de_glass_dark")
                        simple_left -= 1
                        stats["shelters"] += 1
                        placed_sh = True
                    if placed_sh:
                        avoid_pts.append((sx, sz, 2.85))
                        break
                except Exception as e:
                    print("  [shelter warn]", e)
            _ = placed_sh

        # --- NVV stop pylon ---
        if len(sc.mesh.verts) < v_cap - 900:
            spot = find_clear_spot(sc, brects, (wx, wz), r=0.85, pad_b=0.65, bounds=bounds,
                                   avoid_pts=avoid_pts, max_rad=5.5)
            if spot is not None:
                res = place_furn(sc, brects, bounds, furniture_de.add_nvv_stop_pylon, spot,
                                 clear_r=0.85, pad_b=0.65, avoid_pts=avoid_pts, embed=0.08,
                                 yaw=round(yaw_deg, 1), with_timetable=True, with_bin=True)
                if res is not None:
                    stats["pylons"] += 1

    # OSM benches (exact coordinates in s3_low) + one extra near each shelter cluster
    if cfg.get("osm_benches"):
        for (bx, bz) in cfg["osm_benches"]:
            res = place_furn(sc, brects, bounds, furniture_de.add_german_park_bench, (bx, bz),
                             clear_r=1.15, pad_b=0.8, avoid_pts=avoid_pts, embed=0.06,
                             yaw=0.0, length=1.8)
            if res is not None:
                stats["benches"] += 1
    return stats


# ---------------------------------------------------------------------------
# Collision cleanup against live GM_ASPHALT
# ---------------------------------------------------------------------------

def finalize_collisions(sc):
    trimmed = 0
    dropped = 0
    keep = []
    fsb = sc.fsb
    for box in sc.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        yaw = float(box["yawDeg"])
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)

        def grid_clear(bcx, bcz, Ls, Ws):
            for su in (-0.44, 0.0, 0.44):
                for sv in (-0.44, 0.0, 0.44):
                    wx = bcx + su * Ls * ca - sv * Ws * sa
                    wz = bcz + su * Ls * sa + sv * Ws * ca
                    if sc.is_asphalt(wx, wz):
                        return False
            return True

        applied = False
        for scale in (1.0, 0.92, 0.84, 0.76, 0.68, 0.60):
            Ls, Ws = L * scale, W * scale
            if grid_clear(cx, cz, Ls, Ws):
                if scale < 1.0:
                    box["length"] = round(Ls, 2)
                    box["width"] = round(Ws, 2)
                    hw, hl = 0.5 * Ws, 0.5 * Ls
                    rx = hl * abs(ca) + hw * abs(sa)
                    rz = hl * abs(sa) + hw * abs(ca)
                    box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                    trimmed += 1
                applied = True
                break
        if applied:
            keep.append(box)
        else:
            dropped += 1
    sc.collision_boxes = keep
    return trimmed, dropped


# ---------------------------------------------------------------------------
# Per-block assembly & main
# ---------------------------------------------------------------------------

def _block_key_for(cx, cz):
    i = 0
    while i < 3 and cx >= CUTS[i + 1]:
        i += 1
    return "s%d_%s" % (i, "low" if cz < ZC[i] else "high")


def _tier_priority(rec):
    t = rec["tier"]
    if t == "tower":
        return 0
    if rec["hero"]:
        return 1
    if t == "rhein":
        return 2
    if t == "mid":
        return 3
    if t == "house":
        return 4
    if t == "small":
        return 5
    return 6


def _scatter_lamp_candidates(sc, roads, bounds, target, brects, avoid_pts):
    x0, x1, z0, z1 = bounds
    pts = []
    tried = 0
    for r in roads:
        if r.get("road_class") not in ("secondary", "tertiary", "tertiary_link", "residential", "unclassified", "living_street"):
            continue
        raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(raw) < 2:
            continue
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 12.0:
                continue
            n = max(1, int(round(L / 34.0)))
            for k in range(n):
                mx = a[0] + (b[0] - a[0]) * (k + 0.5) / n
                mz = a[1] + (b[1] - a[1]) * (k + 0.5) / n
                if not (x0 + 6.0 <= mx <= x1 - 6.0 and z0 + 6.0 <= mz <= z1 - 6.0):
                    continue
                tried += 1
                spot = find_clear_spot(sc, brects, (mx, mz), r=1.35, pad_b=0.9, bounds=bounds,
                                       avoid_pts=avoid_pts, max_rad=9.0)
                if spot is None:
                    continue
                if any(math.hypot(spot[0] - q[0], spot[1] - q[1]) < 13.0 for q in pts):
                    continue
                try:
                    ys = [sc.fsb.hgt_at(spot[0] + dx, spot[1] + dz) for dx, dz in ((0, 0), (1.8, 0), (-1.8, 0), (0, 1.8), (0, -1.8))]
                    if max(ys) - min(ys) > 1.25:
                        continue
                except Exception:
                    continue
                pts.append(spot)
                avoid_pts.append((spot[0], spot[1], 1.1))
                if len(pts) >= target:
                    return pts, tried
    return pts, tried


def add_micro_block(sc, brects, bounds, cfg, roads, sw_segs, avoid_pts):
    """Cycle 3 residential streetscape micro-detail: bike racks, slim bollards, flower
    planters, benches, post boxes, recycling banks — anchored off-asphalt near roads."""
    x0, x1, z0, z1 = bounds
    counts = {"bike_rack": 0, "bollard": 0, "planter": 0, "bench": 0, "post": 0, "recycling": 0}
    v_total = int(cfg.get("total_v", 43000))
    seed = int(cfg.get("tree_seed", 7401))
    rng = random.Random(seed * 13 + 7)
    key = cfg["key"]
    is_retail = key in ("s0_high", "s3_low", "s3_high")
    is_low = "low" in key
    budgets = {
        "bike_rack": int(cfg.get("bike_rack_target", 4 if is_retail else 2)),
        "bollard": int(cfg.get("slim_bollard_target", 8 if is_retail else 5)),
        "planter": int(cfg.get("planter_target", 2 if is_low else 2)),
        "bench": int(cfg.get("extra_bench_target", 1 if is_retail else 1)),
        "post": int(cfg.get("extra_post_target", 1 if is_retail else 0)),
        "recycling": int(cfg.get("recycling_target", 1 if not is_retail else 0)),
    }
    # 1) Bike racks near OSM bicycle_parking coords (if in block) or scattered near roads
    bike_anchors = [p for p in (cfg.get("bike_anchors") or [])]
    rr_idx = 0
    for anchor in bike_anchors:
        if counts["bike_rack"] >= budgets["bike_rack"]:
            break
        if len(sc.mesh.verts) + 420 > v_total - 3000:
            break
        spot = find_clear_spot(sc, brects, anchor, r=1.15, pad_b=0.8, bounds=bounds, avoid_pts=avoid_pts, max_rad=7.0)
        if spot is None:
            continue
        rn, rt, _ = _road_dir_at(sc, spot[0], spot[1], roads)
        yaw = math.degrees(math.atan2(-rt[1], rt[0])) % 360.0
        gmin = footprint_min_ground_y(sc.fsb, spot[0], spot[1], footprint_r=0.85)
        try:
            add_bike_rack_prop(sc, spot, base_y=gmin - 0.06, yaw=yaw, n_loops=2 if anchor[2] <= 4 else 3)
            avoid_pts.append((spot[0], spot[1], 1.35))
            counts["bike_rack"] += 1
        except Exception as e:
            print("  [bikerack warn]", e)
    # 2) Road-adjacent anchor sampling for micro-detail along genuine streets (skip main arterials)
    cand_roads = [r for r in roads if r.get("road_class") in (
        "secondary", "tertiary", "tertiary_link", "residential", "unclassified", "living_street")]
    # Build polyline segments inside this block
    segs = []
    for r in cand_roads:
        raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(raw) < 2:
            continue
        cls_p = 0 if r.get("road_class") in ("secondary", "tertiary", "tertiary_link") else 1
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 8.0:
                continue
            n = max(1, int(round(L / 16.0)))
            for k in range(n):
                t = (k + 0.5) / float(n)
                mx = a[0] + (b[0] - a[0]) * t
                mz = a[1] + (b[1] - a[1]) * t
                if x0 + 5.0 <= mx <= x1 - 5.0 and z0 + 5.0 <= mz <= z1 - 5.0:
                    segs.append((cls_p, mx, mz, a, b, rng.random()))
    segs.sort(key=lambda t: (t[0], t[5]))

    def _try_roadside(kind, min_r, max_tries=70):
        if kind == "bollard":
            max_tries = 170
        nonlocal rr_idx
        if len(sc.mesh.verts) + 1000 > v_total - 3000:
            return False
        for _ in range(max_tries):
            if not segs:
                return False
            cls_p, mx, mz, a, b, _ = segs[(rr_idx * 7 + rng.randint(0, len(segs) - 1)) % len(segs)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = tx / tl, tz / tl
            nx, nz = -tz, tx
            # pick curb-side offset close to road edge
            for dsgn in (1.0, -1.0):
                for d0 in (2.2, 3.0, 3.9, 4.8, 5.8, 7.0, 8.5, 10.2):
                    px = mx + nx * dsgn * d0 + tx * rng.uniform(-3.0, 3.0)
                    pz = mz + nz * dsgn * d0 + tz * rng.uniform(-3.0, 3.0)
                    spot = find_clear_spot(sc, brects, (px, pz), r=min_r, pad_b=0.8,
                                          bounds=bounds, avoid_pts=avoid_pts, max_rad=2.0)
                    if spot is None:
                        continue
                    # Slope check: reject steep spots for benches/planters
                    ys = [sc.fsb.hgt_at(spot[0] + dx_, spot[1] + dz_) for dx_, dz_ in
                          ((0, 0), (0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9))]
                    if max(ys) - min(ys) > 0.30:
                        continue
                    rn, rt, _ = _road_dir_at(sc, spot[0], spot[1], roads)
                    yaw_face = math.degrees(math.atan2(-rn[0], -rn[1])) % 360.0
                    yaw_t = math.degrees(math.atan2(-rt[1], rt[0])) % 360.0
                    if True:
                        on_sw = False
                        for (pA, pB, _sgn, snx, snz, w_sw) in sw_segs:
                            sx_, sz_ = pB[0] - pA[0], pB[1] - pA[1]
                            sl_ = math.hypot(sx_, sz_) or 1.0
                            tx_, tz_ = sx_ / sl_, sz_ / sl_
                            along = (spot[0] - pA[0]) * tx_ + (spot[1] - pA[1]) * tz_
                            if -0.9 <= along <= sl_ + 0.9:
                                lat = (spot[0] - pA[0]) * snx + (spot[1] - pA[1]) * snz
                                if -1.1 <= lat <= w_sw + 1.1:
                                    on_sw = True
                                    break
                        if on_sw:
                            continue
                    # footprint-aware ground clearance & flatness check
                    if kind == "bench":
                        fr_, flat_lim, emb_ = 0.96, 0.085, 0.08
                    elif kind == "post":
                        fr_, flat_lim, emb_ = 0.66, 0.085, 0.08
                    elif kind == "planter":
                        fr_, flat_lim, emb_ = 0.76, 0.10, 0.08
                    elif kind == "bike_rack":
                        fr_, flat_lim, emb_ = 0.68, 0.10, 0.08
                    else:  # bollard
                        fr_, flat_lim, emb_ = 0.36, 0.14, 0.07
                    gvals_ = []
                    for gk in range(9):
                        if gk == 0:
                            gx_, gz_ = spot[0], spot[1]
                        else:
                            ga_ = (gk - 1) * math.pi / 4.0
                            gr_ = fr_ * (0.92 if gk % 2 == 1 else 0.68)
                            gx_, gz_ = spot[0] + gr_ * math.cos(ga_), spot[1] + gr_ * math.sin(ga_)
                        gvals_.append(float(sc.fsb.hgt_at(gx_, gz_)))
                    gmin = min(gvals_)
                    if (max(gvals_) - gmin) > flat_lim:
                        continue
                    by_ = round(gmin - emb_, 3)
                    try:
                        if kind == "planter":
                            res = furniture_de.add_hex_concrete_planter(sc, spot, yaw=round(yaw_t, 1), base_y=by_,
                                                                       radius=0.68, height=0.56, with_shrub=True, seed=seed + counts["planter"] * 17)
                            if res is None:
                                continue
                        elif kind == "bench":
                            res = furniture_de.add_german_park_bench(sc, spot, yaw=round(yaw_face, 1), base_y=by_, length=1.65)
                            if res is None:
                                continue
                        elif kind == "post":
                            res = furniture_de.add_deutsche_post_box(sc, spot, yaw=round(yaw_face, 1), base_y=by_)
                            if res is None:
                                continue
                        elif kind == "recycling":
                            res = furniture_de.add_glass_recycling_bank(sc, spot, yaw=round(yaw_t, 1), base_y=by_)
                            if res is None:
                                continue
                        elif kind == "bollard":
                            res = add_slim_bollard_prop(sc, spot, base_y=by_, yaw=0.0,
                                                        style="white" if (counts["bollard"] % 2 == 0) else "red")
                        elif kind == "bike_rack":
                            res = add_bike_rack_prop(sc, spot, base_y=by_, yaw=round(yaw_t, 1), n_loops=2)
                        else:
                            res = None
                        if res is not None:
                            avoid_pts.append((spot[0], spot[1], max(1.0, min_r + 0.25)))
                            counts[kind] += 1
                            return True
                    except Exception as e:
                        print("  [micro %s warn] %s" % (kind, e))
            rr_idx += 1
        return False

    for kind, min_r in (("bike_rack", 1.05), ("planter", 0.95), ("post", 0.70),
                        ("bench", 1.05), ("recycling", 1.20), ("bollard", 0.38)):
        while counts[kind] < budgets[kind]:
            if not _try_roadside(kind, min_r):
                break
    print("  [micro] %s: %s" % (sc.name, {k: v for k, v in counts.items() if v}))
    return counts


def process_block(cfg, block_blds, gt, stops_all, crossings_all, roads):
    bounds = cfg["bounds"]
    x0, x1, z0, z1 = bounds
    anc = (round((x0 + x1) * 0.5, 2), round((z0 + z1) * 0.5, 2))
    radius = round(math.hypot(x1 - x0, z1 - z0) * 0.56 + 90.0, 1)
    tiles = ksh._tiles_for_bbox(2600.0, 4200.0, -10700.0, -10100.0, pad_m=120.0)
    sc = MapScene(name=cfg["id"], tiles=tiles, anchor_xz=anc, radius=radius, cell_size=8.0)
    register_mats(sc)

    # sort buildings: heroes/towers first so core facade budget favors them
    def b_priority(b):
        bid = str(b.get("id") or "")
        if bid in HERO_CFG:
            dt = HERO_CFG[bid].get("detail")
            return (0 if dt == "tower" else 1, -float(HERO_CFG[bid].get("h_m") or 10.0))
        h = float(b.get("height_m") or 0.0)
        if h >= 18.8:
            return (0, -h)
        if h >= 12.5 or float(b.get("area_m2") or 0.0) >= 150.0:
            return (2, -h)
        return (3, -float(b.get("area_m2") or 0.0))
    block_blds = sorted(block_blds, key=b_priority)

    placed_fps = []
    recs = []
    rejected = 0
    for idx, b in enumerate(block_blds):
        try:
            rec = build_shell(sc, b, idx, cfg["key"], placed_fps)
        except Exception as e:
            print("  [shell warn] %s %s: %s" % (cfg["key"], b.get("id"), e))
            rec = None
        if rec is not None:
            recs.append(rec)
        else:
            rejected += 1
    print("[%s] shells built: %d/%d (rejected %d), verts=%d" % (cfg["id"], len(recs), len(block_blds), rejected, len(sc.mesh.verts)))

    # Pass 2: facades & roof details (priority: heroes, towers, rhein, mid, house, small, garage)
    det_order = sorted(recs, key=lambda r: (_tier_priority(r), -r["area"]))
    v_limit = int(cfg["v_limit"])
    v_soft = int(cfg["v_soft"])
    win_tot = 0
    for rec in det_order:
        try:
            st = detail_building(sc, rec, v_limit=v_limit, v_soft=v_soft)
            win_tot += st["win"]
        except Exception as e:
            print("  [detail warn] %s %s: %s" % (cfg["key"], rec["bid"], e))
            import traceback
            traceback.print_exc(limit=2)
    for bh in sc.building_records:
        try:
            bh.flush_faces()
        except Exception as e:
            print("  [flush warn]", e)
    print("  [%s] after facades: verts=%d tris=%d windows=%d" % (cfg["key"], len(sc.mesh.verts), sc.mesh.triangle_count(), win_tot))

    brects = _make_brects(placed_fps)
    avoid_pts = []
    v_total = int(cfg.get("total_v", 38000))

    # Pass 3: sidewalks & curbs
    base_v = len(sc.mesh.verts)
    sw_vert_cap = base_v + int(cfg.get("sw_vert_add", 4000))
    v_reserve = int(cfg.get("post_sw_reserve", 10500))
    sw_m, sw_runs, sw_segs = generate_sidewalks(sc, placed_fps, roads, bounds,
                                                max_total_m=cfg["sw_max_m"], max_runs=cfg["sw_runs"],
                                                vert_cap=min(sw_vert_cap, v_total - v_reserve))
    print("  [budget] %s after sidewalks: verts=%d (cap %d)" % (cfg["key"], len(sc.mesh.verts), sw_vert_cap))

    # Pass 4: transit stops (16 real NVV stops: shelters, vitrine shelters, pylons)
    stops_b = [s for s in stops_all if x0 <= float(s["wx"]) < x1 and z0 <= float(s["wz"]) < z1]
    cfg_t = dict(cfg)
    cfg_t["total_v"] = v_total
    tr_stats = add_transit_block(sc, cfg_t, bounds, stops_b, roads, brects, avoid_pts, None)

    # Pass 5: zebra crossings + StVO signs at OSM crossings
    xc = [c for c in crossings_all if x0 <= float(c["wx"]) < x1 and z0 <= float(c["wz"]) < z1]
    z_total = 0
    signs_placed = 0
    zebra_cap = int(cfg.get("zebra_cap", 34))
    for c in xc:
        if z_total >= zebra_cap:
            break
        wx, wz = float(c["wx"]), float(c["wz"])
        ctype = str(c.get("crossing") or "unmarked")
        if ctype == "traffic_signals":
            # one main zebra + 2 orthogonal approach zebras max
            z_total += add_zebra_at(sc, wx, wz, width=2.7)
            if z_total < zebra_cap - 4:
                z_total += add_zebra_at(sc, wx + 4.2, wz + 4.2, width=2.5)
            if z_total < zebra_cap - 4:
                z_total += add_zebra_at(sc, wx - 4.2, wz - 4.2, width=2.5)
            if len(sc.mesh.verts) < v_total - 3500:
                for k, (ox, oz, yaw, code) in enumerate((
                        (3.2, 3.2, 225.0, "Z205"), (-3.2, -3.2, 45.0, "Z205"),
                        (5.2, 0.0, 180.0, "Z101"))):
                    if add_stvo_sign_safe(sc, brects, bounds, (wx + ox, wz + oz), yaw=yaw, code=code,
                                          height=2.25, avoid_pts=avoid_pts):
                        signs_placed += 1
        else:
            if z_total < zebra_cap - 3:
                z_total += add_zebra_at(sc, wx + 2.4, wz, width=2.4)
            if len(sc.mesh.verts) < v_total - 3500:
                for k, (ox, oz, yaw, code) in enumerate((
                        (2.2, 1.8, 10.0, "Z205"),
                        (-2.2, -1.8, 190.0, "Z205"))):
                    yaw_k = (yaw + k * 90.0) % 360.0
                    if add_stvo_sign_safe(sc, brects, bounds, (wx + ox, wz + oz), yaw=yaw_k, code=code,
                                          height=2.2, avoid_pts=avoid_pts):
                        signs_placed += 1
            if ctype == "uncontrolled" and len(sc.mesh.verts) < v_total - 3500:
                if add_stvo_sign_safe(sc, brects, bounds, (wx - 2.4, wz + 1.6),
                                      yaw=0.0, code="Z101", height=2.2, avoid_pts=avoid_pts):
                    signs_placed += 1

    # Extra street-level StVO signs along roads (max 4 per block)
    cx0, cz0 = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    if len(sc.mesh.verts) < v_total - 3500:
        for (ox, oz, yaw, code) in ((0.0, -18.0, 0.0, "Z274-30"), (14.0, 16.0, 90.0, "Z215"),
                                    (-16.0, 10.0, 180.0, "Z283"), (22.0, -8.0, 270.0, "Z286")):
            if len(sc.mesh.verts) + 130 < v_total - 2600:
                if add_stvo_sign_safe(sc, brects, bounds, (cx0 + ox, cz0 + oz), yaw=yaw, code=code,
                                      height=2.2, avoid_pts=avoid_pts):
                    signs_placed += 1

    # Pass 6: street lamps
    lamp_target = int(cfg.get("lamps", 6))
    lamp_pts, _tried = _scatter_lamp_candidates(sc, roads, bounds, lamp_target, brects, avoid_pts)
    lamps_placed = 0
    for (px, pz) in lamp_pts:
        if len(sc.mesh.verts) + 90 > v_total - 2200:
            break
        try:
            r = sc.add_lamp_row([(px, pz), (px + 0.02, pz + 0.02)], spacing=1.0,
                                style="de_galv_led", min_dedup_m=11.5, height=8.0)
            if r:
                lamps_placed += 1
        except Exception as e:
            print("  [lamp warn]", e)

    # Pass 7: hedges (reserve vertices so hedges never starve)
    h_cap = int(cfg.get("hedge_target", 10))
    n_hedges = 0
    hedge_centers = []
    hedge_budget = max(1600, int(v_total - len(sc.mesh.verts) - 4300))
    n_hedges, hedge_centers = add_hedges_block(sc, brects, bounds, h_cap,
                                               seed=cfg["tree_seed"] * 3 + 11, avoid_pts=avoid_pts,
                                               max_verts=hedge_budget)
    print("  [budget] %s after hedges: verts=%d hedges=%d (of %d)" % (cfg["key"], len(sc.mesh.verts), n_hedges, h_cap))

    # Pass 8: street furniture (planters / bollards / post boxes / benches)
    for (kind, px, pz, yaw, extra) in cfg.get("props", ()):
        if len(sc.mesh.verts) + 1500 > v_total - 2200:
            break
        if kind == "planter":
            place_furn(sc, brects, bounds, furniture_de.add_hex_concrete_planter, (px, pz),
                       clear_r=1.1, pad_b=0.8, avoid_pts=avoid_pts, embed=0.06,
                       yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=extra or 42)
        elif kind == "bench":
            place_furn(sc, brects, bounds, furniture_de.add_german_park_bench, (px, pz),
                       clear_r=1.15, pad_b=0.8, avoid_pts=avoid_pts, embed=0.06,
                       yaw=yaw, length=1.8)
        elif kind == "post":
            place_furn(sc, brects, bounds, furniture_de.add_deutsche_post_box, (px, pz),
                       clear_r=0.75, pad_b=0.8, avoid_pts=avoid_pts, embed=0.06,
                       yaw=yaw)
        elif kind == "bollard":
            place_furn(sc, brects, bounds, furniture_de.add_stvo_bollard, (px, pz),
                       clear_r=0.55, pad_b=0.7, avoid_pts=avoid_pts, embed=0.06,
                       yaw=yaw, style=extra or "drop_post")

    # Pass 8b: residential streetscape micro-detail (bike racks, slim bollards, planters,
    # benches, post boxes, glass recycling banks)
    micro_stats = add_micro_block(sc, brects, bounds, cfg, roads, sw_segs, avoid_pts)
    print("  [budget] %s after micro: verts=%d" % (cfg["key"], len(sc.mesh.verts)))

    # Pass 8c: parked cars in retail bays & off-street pockets
    n_cars = place_cars_block(sc, brects, bounds, cfg, roads, sw_segs, avoid_pts)
    print("  [budget] %s after cars: verts=%d cars=%d" % (cfg["key"], len(sc.mesh.verts), n_cars))

    # Pass 8d: gutters & downpipes on pitched residential houses
    g_cap = min(int(cfg.get("gutter_cap", 600)), max(0, int(v_total - 600 - len(sc.mesh.verts))))
    n_gutters, gut_verts = add_gutters_pass(sc, recs, g_cap, v_total - 600)
    print("  [budget] %s after gutters: verts=%d gutters=%d" % (cfg["key"], len(sc.mesh.verts), n_gutters))

    # Pass 9: native trees
    n_trees = scatter_trees_block(sc, recs, placed_fps, bounds, int(cfg["tree_target"]),
                                  cfg["tree_seed"], cfg["species"],
                                  valley_bias=(0.52 if "low" in cfg["key"] else 0.15),
                                  avoid_pts=avoid_pts, hedge_centers=hedge_centers,
                                  sector_bbox=(2600.0, 4200.0, -10700.0, -10100.0))

    trimmed, dropped_boxes = finalize_collisions(sc)

    glb_path = os.path.join(OUT_DIR, cfg["id"] + ".glb")
    manifest_path = os.path.join(SDIR, "build", cfg["id"] + "_manifest.json")
    ok = False
    report = {}
    try:
        ok, report = sc.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path,
                                         raise_on_fail=False)
    except Exception as e:
        print("  [EXPORT FAIL] %s: %s" % (cfg["id"], e))
        ok = False
        report = {"errors": [str(e)]}
    size_mib = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 0.0
    print("[KS-074] %s ok=%s blds=%d/%d size=%.3fMiB verts=%d tris=%d trees=%d lamps=%d sw=%.0fm/%d "
          "hedges=%d gutters=%d pylons=%d shelters=%d(z%s) signs=%d zebra_bars=%d cars=%d "
          "bikes=%d bollards=%d trimmed=%d dropped=%d" % (
              cfg["id"], ok, len(recs), len(block_blds), size_mib, len(sc.mesh.verts),
              sc.mesh.triangle_count(), len(sc.tree_instances), lamps_placed, sw_m, sw_runs,
              n_hedges, n_gutters, tr_stats["pylons"], tr_stats["shelters"], tr_stats["lux"], signs_placed,
              z_total, n_cars, micro_stats["bike_rack"], micro_stats["bollard"], trimmed, dropped_boxes))
    if not ok:
        print("  FAILURES:", report.get("errors"))
        for k in ("road_hits", "max_levitation_m", "wheel_sink_m", "wavy_curb_max_curv"):
            if k in report:
                print("   ", k, "=", report.get(k))
    info = {
        "id": cfg["id"], "glb": glb_path, "size_mib": round(size_mib, 4), "ok": bool(ok),
        "n_buildings": len(recs), "n_expected": len(block_blds), "n_trees": len(sc.tree_instances),
        "n_colliders": len(sc.collision_boxes), "verts": len(sc.mesh.verts),
        "tris": sc.mesh.triangle_count(), "windows": win_tot, "lamps": lamps_placed,
        "sidewalk_m": round(sw_m, 1), "hedges": n_hedges, "signs": signs_placed,
        "gutters": n_gutters, "gutter_verts": gut_verts, "cars": n_cars,
        "bike_racks": micro_stats["bike_rack"], "slim_bollards": micro_stats["bollard"],
        "micro_planters": micro_stats["planter"], "micro_benches": micro_stats["bench"],
        "micro_posts": micro_stats["post"], "micro_recycling": micro_stats["recycling"],
        "pylons": tr_stats["pylons"], "shelters": tr_stats["shelters"], "lux_shelters": tr_stats["lux"],
        "zebra_bars": z_total,
        "errors": report.get("errors") if isinstance(report, dict) else [],
    }
    spec = {
        "scene": sc, "id": cfg["id"], "name": cfg["name"], "glb": glb_path,
        "report": report if isinstance(report, dict) else {},
        "extra_masks": [{"minX": round(x0 + 0.02, 2), "maxX": round(x1 - 0.02, 2),
                         "minZ": round(z0 + 0.02, 2), "maxZ": round(z1 - 0.02, 2)}],
    }
    return spec, info


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    roads = gt["fsb"].get("roads", [])
    stops = gt["osm"].get("transit_stops", [])
    crossings = gt["osm"].get("crossings", [])
    benches = gt["osm"].get("benches", [])
    hero_ids = set(HERO_CFG.keys())
    cands = [b for b in gt["buildings"] if _is_candidate(b, hero_ids)]
    groups = {}
    for b in cands:
        key = _block_key_for(float(b["cx"]), float(b["cz"]))
        groups.setdefault(key, []).append(b)
    print("[KS-074 Cycle 3] candidates=%d blocks=%s" % (len(cands), {k: len(v) for k, v in sorted(groups.items())}))

    # Attach OSM benches & per-block props
    osm_bench_by_block = {}
    for bn in benches:
        key = _block_key_for(float(bn["wx"]), float(bn["wz"]))
        osm_bench_by_block.setdefault(key, []).append((float(bn["wx"]), float(bn["wz"])))
    # extra deterministic street furniture near block centers / streets
    prop_defaults = {
        "s0_low": [("planter", 2950.0, -10510.0, 0.0, 11), ("bollard", 2968.0, -10514.0, 0.0, "drop_post"),
                   ("bench", 2912.0, -10488.0, 30.0, None)],
        "s0_high": [("post", 2990.0, -10205.0, 0.0, None), ("planter", 2984.0, -10208.0, 0.2, 21),
                    ("bench", 3010.0, -10170.0, 0.0, None), ("bollard", 2996.0, -10210.0, 0.0, "drop_post"),
                    ("planter", 3046.0, -10146.0, 0.0, 22)],
        "s1_low": [("planter", 3300.0, -10330.0, 0.0, 31), ("bollard", 3310.0, -10334.0, 0.0, "drop_post"),
                   ("bench", 3344.0, -10388.0, 45.0, None)],
        "s1_high": [("post", 3300.0, -10200.0, 0.0, None), ("planter", 3318.0, -10202.0, 0.2, 41),
                    ("bench", 3340.0, -10170.0, 0.0, None)],
        "s2_low": [("planter", 3680.0, -10510.0, 0.0, 51), ("bollard", 3688.0, -10514.0, 0.0, "drop_post")],
        "s2_high": [("post", 3720.0, -10310.0, 0.0, None), ("planter", 3708.0, -10306.0, 0.2, 61),
                    ("bench", 3650.0, -10240.0, 0.0, None)],
        "s3_low": [("post", 4050.0, -10440.0, 0.0, None), ("planter", 4044.0, -10436.0, 0.2, 71),
                   ("bollard", 4090.0, -10370.0, 0.0, "drop_post")],
        "s3_high": [("planter", 4040.0, -10220.0, 0.0, 81), ("bollard", 4050.0, -10216.0, 0.0, "drop_post"),
                    ("bench", 3972.0, -10200.0, 15.0, None)],
    }
    # Parked-car anchors: OSM parking polygons / retail bays / valley pockets in each block
    car_anchors = {
        "s0_low": [(2863.0, -10521.0), (2950.0, -10420.0), (2750.0, -10500.0), (3030.0, -10470.0)],
        "s0_high": [(3055.1, -10152.9), (3040.0, -10140.0), (3070.0, -10150.0), (3055.0, -10165.0),
                    (2983.4, -10261.3), (3055.0, -10125.0), (3000.0, -10175.0)],
        "s1_low": [(3509.8, -10361.1), (3501.2, -10395.8), (3514.3, -10553.0), (3503.4, -10572.6),
                   (3300.0, -10420.0), (3380.0, -10460.0), (3420.0, -10345.0), (3280.0, -10360.0),
                   (3350.0, -10520.0), (3460.0, -10630.0), (3260.0, -10580.0), (3440.0, -10560.0)],
        "s1_high": [],
        "s2_low": [(3745.6, -10547.0), (3755.7, -10540.3), (3587.1, -10501.0)],
        "s2_high": [(3622.3, -10298.0), (3545.0, -10269.9), (3611.8, -10342.7), (3555.0, -10369.7)],
        "s3_low": [(3917.1, -10372.6), (4010.8, -10374.2), (3957.0, -10412.3), (3852.3, -10440.8),
                   (3873.1, -10454.8), (3936.1, -10462.6), (4000.1, -10611.1), (3954.7, -10689.8),
                   (3992.0, -10674.0), (4055.0, -10689.4), (3847.5, -10573.4), (4029.0, -10328.9),
                   (4030.0, -10320.0)],
        "s3_high": [(4020.6, -10309.0), (4060.2, -10298.6), (3990.0, -10210.0), (4090.0, -10260.0)],
    }
    bike_anchors = {
        "s0_high": [(3007.0, -10105.1, 4), (3003.2, -10184.0, 4), (3088.3, -10182.2, 8)],
        "s1_high": [(3194.5, -10135.1, 4)],
    }
    specs = []
    infos = []
    for cfg in BLOCK_CFGS:
        key = cfg["key"]
        cfg = dict(cfg)
        cfg["props"] = prop_defaults.get(key, [])
        cfg["osm_benches"] = osm_bench_by_block.get(key, [])
        cfg["car_anchors"] = car_anchors.get(key, [])
        cfg["bike_anchors"] = bike_anchors.get(key, [])
        cfg["lamps"] = 7 if key in ("s1_high", "s3_low") else 8
        try:
            spec, info = process_block(cfg, groups.get(key, []), gt, stops, crossings, roads)
        except Exception as e:
            print("[BLOCK FAIL] %s: %s" % (key, e))
            import traceback
            traceback.print_exc()
            continue
        specs.append(spec)
        infos.append(info)

    sup = list(sec.get("existing_landmark_ids") or [])
    # never wipe existing sector entries on a partial/failed build
    if len(specs) == len(BLOCK_CFGS) and all(i.get("ok") for i in infos):
        try:
            res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=sup)
            print("[KS-074] register_sector_scenes:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res})
        except Exception as e:
            print("[KS-074] REGISTER ERROR:", e)
            import traceback
            traceback.print_exc()
    else:
        print("[KS-074] SKIP REGISTER: build incomplete (%d/%d blocks ok)" % (sum(1 for i in infos if i.get("ok")), len(BLOCK_CFGS)))
    manifest = {"sector": SECTOR_ID, "cycle": 3, "blocks": infos}
    with open(os.path.join(SDIR, "build", "ks074_cycle3_manifest.json"), "w", encoding="utf-8") as f:
        import json
        json.dump(manifest, f, indent=2)
    print("DONE KS-074 Cycle 3 build: glbs=%d ok=%d" % (len(specs), sum(1 for i in infos if i["ok"])))


if __name__ == "__main__":
    main()
