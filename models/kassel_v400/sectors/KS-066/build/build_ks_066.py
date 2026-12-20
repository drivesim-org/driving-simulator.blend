#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-066 - Mulang / Druseltal Nord (Tier 3, Bad Wilhelmshoehe) Cycle 3 Builder.

Splits the 1500 x 750 m sector into 15 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks066_sw_mulang_chinoiserie   [400, 1040]  x [-6400, -6080]  43 blds (Pagoda, village, gates)
  2. ks066_nw_cvjm_hillside        [400, 1040]  x [-6080, -5650]  22 blds (CVJM, Hugo-Preuss tram)
  3. ks066_sc_linden_south         [1040, 1320] x [-6400, -6215]  31 blds
  4. ks066_sc_drusel_quay          [1040, 1320] x [-6215, -6030]  29 blds (Drusel, bridge, Waldorf)
  5. ks066_nc_druseltal_s          [1040, 1320] x [-6030, -5840]  32 blds
  6. ks066_nc_druseltal_n          [1040, 1320] x [-5840, -5650]  39 blds
  7. ks066_se_brabanter_n          [1320, 1610] x [-6400, -6240]  17 blds (Brabanter tram, Kurhaus N)
  8. ks066_se_brabanter_s          [1320, 1610] x [-6240, -6080]  26 blds (Ev. church, shops)
  9. ks066_se_kurhaus_sued         [1610, 1900] x [-6400, -6080]  28 blds
 10. ks066_ne_kurhaus_west         [1320, 1610] x [-6080, -5930]  47 blds (dense street frontages)
 11. ks066_ne_kw_mid               [1320, 1610] x [-5930, -5780]  29 blds
 12. ks066_ne_kw_nord              [1320, 1610] x [-5780, -5650]  19 blds (Claar Zahnarzte)
 13. ks066_ne_kurhaus_ost_s        [1610, 1900] x [-6080, -5930]  48 blds (Freibad stop, Kurhaus)
 14. ks066_ne_kurhaus_ost_m        [1610, 1900] x [-5930, -5780]  36 blds (Diana Aderhold)
 15. ks066_ne_kurhaus_ost_n        [1610, 1900] x [-5780, -5650]  14 blds (Kleine Stromer, Doenche)

Cycle 3 upgrades:
  - 15-block disjoint partition: every dense block <= 48 buildings so every street-facing facade
    gets rich 3-4 bay framed windows, projecting sills, balconies, shopfronts and gable dormers;
    only non-street rear/courtyard walls are simplified.
  - Mulang Chinoiserie village polish: octagonal pagoda terrace with dressed sandstone course bands,
    carved stone balustrade posts/rails, long grounded hillside staircase with newel posts and
    cheek walls; two Chinoiserie tea pavilions/kiosks, ornamental red/dark-wood garden fences
    and carved stone garden lanterns.
  - Drusel stream: FSB verified to have zero COVER_WATER, so natural dark-water ribbon is kept
    and enriched with wet-slate/mossy boulders, shoreline reeds, riffle foam streaks, wild hedges
    and a head-on footbridge camera from the south-east bank.
  - Commercial corridors: striped awnings, pilasters, fascia signs and shopfronts across
    Kurhausstrasse, Druseltalstrasse, Brabanter Strasse and Max-Planck-Strasse.
  - Automatic contour-hugging hillside stone retaining walls along streets, StVO signs,
    traffic signals, waste bins, bike racks, benches, planters, bollards, lamps and hedges.

Strictly ASCII source; no Cyrillic, no baked 3D trees, no hedge core tokens.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Preload Blender native libs before path modification
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
except Exception:
    pass

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit import props as _mk_props
from mapkit.terrain_math import footprint_min_ground_y, sample_ground_y
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

# Cycle 4: lean smooth wheel (8-seg tire bands, outer-only rim disc, single dark backing quad)
# reduces parked-car vertex count ~20% while keeping full tire/rim silhouette.
def _add_wheel_lean(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width,
                    tire_mat="CarTireDE", rim_mat="CarRimDE", segs=10):
    segs = max(6, min(8, int(segs)))
    _xf = _mk_props._xform_point

    def to_loc(px, py, pz):
        return scene.to_local(*_xf(wx, wz, base_y, yaw_deg, px, py, pz))

    y_in = ly - width * 0.5
    y_out = ly + width * 0.5
    r_sh = radius * 0.90
    rings = [(y_in, r_sh), (y_in + width * 0.16, radius), (y_out - width * 0.16, radius), (y_out, r_sh)]
    ring_pts = []
    for yy, rr in rings:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            rv.append(to_loc(lx + math.cos(ang) * rr, yy, lz_center + math.sin(ang) * rr))
        ring_pts.append(rv)
    for ri in range(3):
        ra, rb = ring_pts[ri], ring_pts[ri + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            idxs = [scene.mesh.add_vert(*p) for p in (ra[i], rb[i], rb[jn], ra[jn])]
            scene.mesh.add_face(idxs, tire_mat, uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)
    out_sgn = 1.0 if ly >= 0.0 else -1.0
    yy = ly + out_sgn * (width * 0.5 - 0.015)
    c_loc = to_loc(lx, yy, lz_center)
    ref_in = to_loc(lx, ly, lz_center)
    rim_r = radius * 0.66
    hub_r = radius * 0.24
    rim_pts = []
    hub_pts = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        rim_pts.append(to_loc(lx + math.cos(ang) * rim_r, yy, lz_center + math.sin(ang) * rim_r))
        hub_pts.append(to_loc(lx + math.cos(ang) * hub_r, yy + out_sgn * 0.012, lz_center + math.sin(ang) * hub_r))

    def emit_tri(pa, pb, pc, mat, uvf):
        cx_t = (pa[0] + pb[0] + pc[0]) / 3.0
        cy_t = (pa[1] + pb[1] + pc[1]) / 3.0
        cz_t = (pa[2] + pb[2] + pc[2]) / 3.0
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * (cx_t - ref_in[0]) + ny * (cy_t - ref_in[1]) + nz * (cz_t - ref_in[2]) < 0.0:
            pb, pc = pc, pb
            uvf = [uvf[0], uvf[2], uvf[1]]
        idxs = [scene.mesh.add_vert(*pa), scene.mesh.add_vert(*pb), scene.mesh.add_vert(*pc)]
        scene.mesh.add_face(idxs, mat, uvs=uvf, smooth=False)

    for i in range(segs):
        jn = (i + 1) % segs
        emit_tri(c_loc, rim_pts[i], rim_pts[jn], rim_mat, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
        emit_tri(c_loc, hub_pts[jn], hub_pts[i], "plinth_dark_de", [(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)])
    y_back = ly + out_sgn * (width * 0.32)
    hw = radius * 1.04
    z0, z1 = 0.18, radius * 1.96
    q = [to_loc(lx - hw, y_back, z0), to_loc(lx + hw, y_back, z0),
         to_loc(lx + hw, y_back, z1), to_loc(lx - hw, y_back, z1)]
    cx_q = sum(v[0] for v in q) * 0.25
    cy_q = sum(v[1] for v in q) * 0.25
    cz_q = sum(v[2] for v in q) * 0.25
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * (cx_q - ref_in[0]) + ny * (cy_q - ref_in[1]) + nz * (cz_q - ref_in[2]) < 0.0:
        q = [q[0], q[3], q[2], q[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], "plinth_dark_de",
                        uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)


_mk_props._add_wheel = _add_wheel_lean

SECTOR_ID = "KS-066"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
FSB_JSON = os.path.join(SDIR, "build", "fsb_sector.json")

V_CAP = 46500
MAX_MIB = 2.15

# Sub-block partition rects (cycle 7: shared by texture LOD & block lookup)
BLOCK_RECTS = {
    "sw_mulang_chinoiserie": (800.0, 1040.0, -6260.0, -6080.0),
    "sw_anthoni_hillside": (400.0, 1040.0, -6400.0, -6260.0),
    "nw_cvjm_hillside": (400.0, 1040.0, -6080.0, -5650.0),
    "sc_linden_south": (1040.0, 1320.0, -6400.0, -6215.0),
    "sc_drusel_quay": (1040.0, 1320.0, -6215.0, -6030.0),
    "nc_druseltal_s": (1040.0, 1320.0, -6030.0, -5840.0),
    "nc_druseltal_n": (1040.0, 1320.0, -5840.0, -5650.0),
    "se_brabanter_n": (1320.0, 1610.0, -6400.0, -6240.0),
    "se_brabanter_s": (1320.0, 1610.0, -6240.0, -6080.0),
    "se_kurhaus_sued": (1610.0, 1900.0, -6400.0, -6080.0),
    "ne_kurhaus_west": (1320.0, 1610.0, -6080.0, -5930.0),
    "ne_kw_mid": (1320.0, 1610.0, -5930.0, -5780.0),
    "ne_kw_nord": (1320.0, 1610.0, -5780.0, -5650.0),
    "ne_kurhaus_ost_s": (1610.0, 1900.0, -6080.0, -5930.0),
    "ne_kurhaus_ost_m": (1610.0, 1900.0, -5930.0, -5780.0),
    "ne_kurhaus_ost_n": (1610.0, 1900.0, -5780.0, -5650.0),
}

# Cycle 8: secondary retail junctions receiving additional corner shopfronts + striped awnings
SECONDARY_RETAIL_BLOCKS = {
    "ne_kw_mid", "ne_kurhaus_west", "ne_kurhaus_ost_s", "ne_kurhaus_ost_m",
    "se_kurhaus_sued", "se_brabanter_s", "nc_druseltal_s", "nc_druseltal_n",
    "ne_kw_nord", "se_brabanter_n",
}

FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
WALL_SOLID_MATS = [
    "PlasterCreamBrightDE", "PlasterOchreLightDE", "PlasterRoseLightDE",
    "PlasterSageLightDE", "PlasterGreyLightDE", "PlasterWhiteDE",
]
AWNING_MATS = {
    "red": "AwningRedDE",
    "blue": "AwningBlueDE",
    "green": "AwningGreenDE",
}

SHOP_LABELS = {
    "Floristik & Wohnkultur": ("FLORISTIK WOHNKULTUR", "green"),
    "Edeka Todenhöfer": ("EDEKA TODENHOEFER", "blue"),
    "Nausester": ("FRISEUR NAUSESTER", "red"),
    "Schwälmer Brotladen": ("SCHWAELMER BROTLADEN", "red"),
    "Diana Aderhold": ("DIANA ADERHOLD", "blue"),
    "Designer Moden Susanne Werner": ("MODE WERNER", "blue"),
}

# Generic commercial fascia labels for corridor shopfronts (ASCII safe)
CORRIDOR_SHOPS = [
    ("CAFE DRUSELBLICK", "red"),
    ("BAECKEREI MULANG", "green"),
    ("APOTHEKE", "blue"),
    ("GALERIE AM KURHAUS", "green"),
    ("WEIN & FEINKOST", "red"),
    ("OPTIK WILHELMSHOEHE", "blue"),
    ("FUSSPFLEGE", "green"),
    ("BUCHHANDLUNG", "red"),
    ("BLUMEN ATELIER", "green"),
    ("FRISEUR SALON", "blue"),
    ("TEXTILPFLEGE", "green"),
    ("BISTRO DRUSEL", "red"),
    ("ZAHNAERZTE", "blue"),
    ("REISEBUERO", "green"),
]

# Shared PIL shop-sign atlas registry (2 cols x 12 rows = 24 cells, 512x288 baseline JPEG)
SHOP_ATLAS_COLS = 2
SHOP_ATLAS_ROWS = 12
SHOP_ATLAS_LABELS = [
    ("FLORISTIK WOHNKULTUR", (24, 62, 34)),
    ("EDEKA TODENHOEFER", (22, 44, 78)),
    ("FRISEUR NAUSESTER", (96, 24, 22)),
    ("SCHWAELMER BROTLADEN", (96, 24, 22)),
    ("DIANA ADERHOLD", (22, 44, 78)),
    ("MODE WERNER", (22, 44, 78)),
    ("CVJM-HOCHSCHULE", (22, 42, 68)),
    ("KLEINE STROMER", (168, 52, 34)),
    ("CAFE DRUSELBLICK", (96, 24, 22)),
    ("BAECKEREI MULANG", (24, 62, 34)),
    ("APOTHEKE", (22, 44, 78)),
    ("GALERIE AM KURHAUS", (24, 62, 34)),
    ("WEIN & FEINKOST", (96, 24, 22)),
    ("OPTIK WILHELMSHOEHE", (22, 44, 78)),
    ("FUSSPFLEGE", (24, 62, 34)),
    ("BUCHHANDLUNG", (96, 24, 22)),
    ("BLUMEN ATELIER", (24, 62, 34)),
    ("FRISEUR SALON", (22, 44, 78)),
    ("TEXTILPFLEGE", (24, 62, 34)),
    ("BISTRO DRUSEL", (96, 24, 22)),
    ("ZAHNAERZTE", (22, 44, 78)),
    ("REISEBUERO", (24, 62, 34)),
    ("BACKHAUS", (96, 24, 22)),
    ("SPARKASSE", (22, 44, 78)),
]
SHOP_ATLAS_KEY = "ShopSign_KS066Atlas"
KVG_ROUTE_ATLAS_KEY = "ShopSign_KVGRouteAtlas"
SHOP_UV = {}
for _si, (_stxt, _sbg) in enumerate(SHOP_ATLAS_LABELS):
    _sc = _si % SHOP_ATLAS_COLS
    _sr = _si // SHOP_ATLAS_COLS
    _su0 = _sc / float(SHOP_ATLAS_COLS) + 0.002
    _su1 = (_sc + 1) / float(SHOP_ATLAS_COLS) - 0.002
    _sv1 = 1.0 - _sr / float(SHOP_ATLAS_ROWS) - 0.004
    _sv0 = 1.0 - (_sr + 1) / float(SHOP_ATLAS_ROWS) + 0.004
    SHOP_UV[_stxt] = (_su0, _sv0, _su1, _sv1)
ROUTE_UV = {
    "4": (0.015, 0.04, 0.485, 0.96),
    "52": (0.515, 0.04, 0.985, 0.96),
}


def _ensure_ks066_atlases(cache_dir: str) -> None:
    """Generate shared baseline SOF0 JPEG shop-sign and KVG route-number atlases once."""
    from mapkit.core import _load_font, _save_baseline_jpeg, _draw_centered

    shop_path = os.path.join(cache_dir, "mk_ks066_shop_sign_atlas.jpg")
    if not os.path.exists(shop_path):
        cw, ch = 256, 24
        W, H = cw * SHOP_ATLAS_COLS, ch * SHOP_ATLAS_ROWS
        im = _PIL_Image.new("RGB", (W, H), (30, 34, 40))
        dr = _PIL_ImageDraw.Draw(im)
        for i, (text, bg) in enumerate(SHOP_ATLAS_LABELS):
            c = i % SHOP_ATLAS_COLS
            r = i // SHOP_ATLAS_COLS
            x0, y0 = c * cw, r * ch
            dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
            dr.rectangle([x0 + 1, y0 + 1, x0 + cw - 2, y0 + ch - 2], outline=(244, 242, 235), width=1)
            fsize = 16
            fnt = _load_font(fsize)
            bb = dr.textbbox((0, 0), text, font=fnt)
            tw = bb[2] - bb[0]
            if tw > cw - 12:
                fsize = max(10, int(fsize * (cw - 12) / max(1, tw)))
                fnt = _load_font(fsize)
            _draw_centered(dr, (x0 + 5, y0 + 1, x0 + cw - 5, y0 + ch - 1), text, fnt, (246, 244, 238))
        _save_baseline_jpeg(im, shop_path, quality=80)
    route_path = os.path.join(cache_dir, "mk_ks066_kvg_routes.jpg")
    if not os.path.exists(route_path):
        im = _PIL_Image.new("RGB", (128, 64), (22, 92, 44))
        dr = _PIL_ImageDraw.Draw(im)
        for idx, txt in enumerate(("4", "52")):
            x0 = idx * 64
            dr.rectangle([x0, 0, x0 + 63, 63], fill=(248, 248, 244))
            dr.rectangle([x0 + 3, 3, x0 + 60, 60], outline=(18, 92, 42), width=4)
            _draw_centered(dr, (x0 + 2, 2, x0 + 62, 62), txt, _load_font(38), (18, 72, 34))
        _save_baseline_jpeg(im, route_path, quality=84)


_LIVE_WATER_TILES = None


def _load_live_water():
    """Load live .fsb `cov` grids for the sector tiles once (COVER_WATER == 17)."""
    global _LIVE_WATER_TILES
    if _LIVE_WATER_TILES is not None:
        return _LIVE_WATER_TILES
    tiles = {}
    try:
        for ix in range(400, 404):
            for iz in (387, 388):
                p = os.path.join(ksh.FSB_CACHE, f"{ix}_{iz}.fsb")
                if not os.path.exists(p):
                    continue
                hdr, payload = ksh._read_fsb(p)
                cov = (hdr.get("sections") or {}).get("cov")
                if not cov:
                    continue
                arr = ksh._decode_section(payload, cov)
                cn = int(hdr.get("coverN") or 0)
                if cn > 0 and arr.size >= cn * cn:
                    sz = float(hdr.get("size", 500.0))
                    tiles[(ix, iz)] = (
                        float(hdr["cx"]) - sz * 0.5,
                        float(hdr["cz"]) - sz * 0.5,
                        sz / float(cn),
                        arr.reshape(cn, cn),
                    )
    except Exception:
        tiles = {}
    _LIVE_WATER_TILES = tiles
    return tiles


def _is_live_water(wx: float, wz: float) -> bool:
    """True if world (wx, wz) lies inside a live FSB COVER_WATER (17) cell."""
    tiles = _load_live_water()
    if not tiles:
        return False
    ix = int(math.floor(wx / 500.0)) + 400
    iz = int(math.floor(wz / 500.0)) + 400
    t = tiles.get((ix, iz))
    if t is None:
        return False
    x0, z0, cell, arr = t
    ci = int(math.floor((wx - x0) / cell))
    cj = int(math.floor((wz - z0) / cell))
    if 0 <= ci < arr.shape[1] and 0 <= cj < arr.shape[0]:
        return int(arr[cj, ci]) == 17
    return False


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    try:
        _ensure_ks066_atlases(mb.cache_dir)
        mb._proc_files[SHOP_ATLAS_KEY] = os.path.join(mb.cache_dir, "mk_ks066_shop_sign_atlas.jpg")
        mb._proc_files[KVG_ROUTE_ATLAS_KEY] = os.path.join(mb.cache_dir, "mk_ks066_kvg_routes.jpg")
    except Exception:
        pass
    for name, rgb, rough, metal, spec in [
        ("PlasterWhiteDE", (0.86, 0.85, 0.81), 0.82, 0.0, 0.22),
        ("PlasterCreamBrightDE", (0.84, 0.78, 0.65), 0.82, 0.0, 0.22),
        ("PlasterOchreLightDE", (0.80, 0.66, 0.41), 0.82, 0.0, 0.22),
        ("PlasterRoseLightDE", (0.80, 0.65, 0.57), 0.82, 0.0, 0.22),
        ("PlasterSageLightDE", (0.68, 0.73, 0.65), 0.82, 0.0, 0.22),
        ("PlasterGreyLightDE", (0.72, 0.73, 0.72), 0.82, 0.0, 0.22),
        ("PlasterOchreDE", (0.76, 0.62, 0.37), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.74, 0.60, 0.55), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.62, 0.67, 0.60), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GraniteTrimDE", (0.64, 0.65, 0.66), 0.78, 0.02, 0.24),
        ("ChimneyBrickDE", (0.52, 0.25, 0.19), 0.86, 0.0, 0.20),
        ("VermilionLacquerDE", (0.50, 0.065, 0.035), 0.44, 0.05, 0.30),
        ("ImperialRoofTileDE", (0.065, 0.130, 0.110), 0.50, 0.12, 0.32),
        ("GoldFinialDE", (0.80, 0.60, 0.16), 0.26, 0.80, 0.45),
        ("SandstoneTrimDE", (0.58, 0.47, 0.33), 0.82, 0.0, 0.20),
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("TimberDarkDE", (0.13, 0.085, 0.055), 0.78, 0.0, 0.18),
        ("WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30),
        ("CatenaryMastGreenDE", (0.15, 0.24, 0.18), 0.52, 0.35, 0.28),
        ("RM_TramRailSteel", (0.23, 0.25, 0.27), 0.32, 0.84, 0.48),
        ("RM_WhiteStripeDE", (0.86, 0.86, 0.84), 0.72, 0.0, 0.22),
        ("LanternGlowDE", (0.92, 0.76, 0.42), 0.35, 0.0, 0.35),
        ("DruselWaterDE", (0.09, 0.21, 0.24), 0.14, 0.06, 0.56),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.12, 0.12), 0.50, 0.45, 0.35),
        ("PlatformTactileYellowDE", (0.82, 0.64, 0.08), 0.62, 0.05, 0.30),
        ("AwningRedDE", (0.56, 0.11, 0.11), 0.76, 0.0, 0.20),
        ("AwningBlueDE", (0.09, 0.24, 0.48), 0.76, 0.0, 0.20),
        ("AwningGreenDE", (0.11, 0.34, 0.18), 0.76, 0.0, 0.20),
        ("AwningCreamDE", (0.82, 0.78, 0.68), 0.78, 0.0, 0.18),
        ("RoofSkylightDE", (0.70, 0.77, 0.82), 0.22, 0.18, 0.40),
        ("KVGBlueDE", (0.05, 0.20, 0.52), 0.40, 0.15, 0.32),
        ("TreeGuardGreenDE", (0.13, 0.26, 0.16), 0.55, 0.30, 0.25),
        ("WetSlateDE", (0.11, 0.13, 0.15), 0.26, 0.08, 0.44),
        ("MossStoneDE", (0.24, 0.28, 0.19), 0.84, 0.0, 0.20),
        ("ReedGreenDE", (0.26, 0.36, 0.16), 0.78, 0.0, 0.22),
        ("FoamWaterDE", (0.42, 0.48, 0.52), 0.26, 0.02, 0.46),
        ("WasteBinBodyDE", (0.16, 0.21, 0.25), 0.56, 0.32, 0.32),
        ("BikeRackSteelDE", (0.46, 0.48, 0.50), 0.38, 0.78, 0.42),
        ("SignalLensRedDE", (0.78, 0.08, 0.06), 0.28, 0.0, 0.40),
        ("SignalLensGreenDE", (0.08, 0.62, 0.24), 0.28, 0.0, 0.40),
        # Cycle 4 palette & riparian / Chinoiserie / catenary materials (solid mats = 0 texture bytes)
        ("PlasterOchreRichDE", (0.68, 0.47, 0.22), 0.84, 0.0, 0.20),
        ("PlasterRoseWarmDE", (0.67, 0.45, 0.38), 0.84, 0.0, 0.20),
        ("PlasterSageMutedDE", (0.49, 0.56, 0.48), 0.84, 0.0, 0.20),
        ("HistoricBrickDE", (0.42, 0.21, 0.15), 0.86, 0.0, 0.18),
        ("BasaltWetDE", (0.065, 0.074, 0.082), 0.24, 0.08, 0.48),
        ("DruselWaterShallowDE", (0.15, 0.29, 0.29), 0.11, 0.08, 0.62),
        ("RiffleFoamLightDE", (0.54, 0.60, 0.64), 0.28, 0.0, 0.46),
        ("ChinoiserieLatticeWoodDE", (0.36, 0.11, 0.045), 0.54, 0.05, 0.30),
        ("ChinoiserieFretGoldDE", (0.74, 0.50, 0.15), 0.34, 0.65, 0.42),
        ("ChinoiserieGlazeWarmDE", (0.56, 0.47, 0.30), 0.26, 0.06, 0.46),
        ("InsulatorCeramicDE", (0.80, 0.77, 0.70), 0.26, 0.0, 0.45),
        ("BenchTimberWarmDE", (0.38, 0.23, 0.12), 0.76, 0.0, 0.20),
        # Cycle 5 path, tram flag & freight-saving solid equivalents
        ("MulangGravelPathDE", (0.71, 0.65, 0.53), 0.92, 0.0, 0.16),
        ("KVGFlagGreenDE", (0.05, 0.40, 0.19), 0.48, 0.15, 0.30),
        ("RoofClaySolidDE", (0.48, 0.26, 0.17), 0.74, 0.02, 0.22),
        ("RoofSlateSolidDE", (0.23, 0.26, 0.30), 0.62, 0.05, 0.26),
        # Cycle 7: subtle dark wet-asphalt / gravel parking-bay apron patch (replaces car shadows)
        ("ParkingApronDarkDE", (0.075, 0.080, 0.090), 0.96, 0.0, 0.08),
        # Cycle 6 Mulang flagstone path, hanging flower baskets & retail brackets
        ("MulangFlagstoneLightDE", (0.78, 0.73, 0.63), 0.88, 0.0, 0.18),
        ("MulangFlagstoneWarmDE", (0.69, 0.62, 0.51), 0.88, 0.0, 0.18),
        ("MulangFlagstoneSlateDE", (0.56, 0.54, 0.51), 0.86, 0.0, 0.20),
        ("FlowerPetalRedDE", (0.76, 0.10, 0.12), 0.60, 0.0, 0.22),
        ("FlowerLeafGreenDE", (0.16, 0.34, 0.14), 0.76, 0.0, 0.18),
        ("WickerBasketDE", (0.42, 0.31, 0.18), 0.82, 0.0, 0.16),
        ("WetSandstoneDE", (0.25, 0.23, 0.19), 0.40, 0.02, 0.42),
        ("WetStoneWeirDE", (0.21, 0.195, 0.175), 0.72, 0.0, 0.26),
        ("WeirSpillDE", (0.76, 0.80, 0.82), 0.26, 0.0, 0.48),
        ("BambooPanelWarmDE", (0.50, 0.42, 0.21), 0.62, 0.0, 0.24),
        ("BambooFrameDarkDE", (0.15, 0.11, 0.065), 0.70, 0.0, 0.20),
        ("AdColPostDarkDE", (0.09, 0.11, 0.13), 0.42, 0.60, 0.38),
        ("AdColGlazeDE", (0.62, 0.56, 0.42), 0.34, 0.20, 0.42),
        ("FlowerSoilBedDE", (0.22, 0.16, 0.11), 0.92, 0.0, 0.14),
        ("FlowerPetalYellowDE", (0.84, 0.68, 0.12), 0.60, 0.0, 0.22),
        ("FlowerPetalRoseDE", (0.80, 0.32, 0.42), 0.60, 0.0, 0.22),
        # Cycle 8: glistening wet-rock highlight facets on Drusel weir / basin boulders
        ("WetRockSheenDE", (0.23, 0.29, 0.34), 0.08, 0.14, 0.82),
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Cycle 5: replace low-vertex expensive Poly Haven sets with matching solid PBR mats
    # (frees ~250-300 KiB/GLB so all 16 GLBs sit comfortably <= 2.12 MiB without losing roofs)
    for _wname in ("concrete_conc", "granite_de", "plaster_grey_de", "block_warm_de"):
        try:
            mb._tex_specs.pop(_wname, None)
        except Exception:
            pass
    for name, rgb, rough, metal, spec in [
        ("concrete_conc", (0.66, 0.66, 0.64), 0.86, 0.0, 0.22),
        ("granite_de", (0.62, 0.63, 0.65), 0.76, 0.02, 0.24),
        ("plaster_grey_de", (0.72, 0.73, 0.72), 0.82, 0.0, 0.22),
        ("block_warm_de", (0.60, 0.55, 0.47), 0.82, 0.01, 0.20),
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass

    # Cycle 7: per-block texture LOD. Tight blocks cap 512px Poly Haven maps to 320px (frees ~150-230 KiB/GLB
    # so sc_drusel_quay regains textured roof_clay_de and headroom blocks fit extra vehicles/details).
    _bkey = ""
    _r = getattr(sc, "_ks_rect", None)
    if _r is not None:
        for _bk, _rr in BLOCK_RECTS.items():
            if tuple(_rr) == tuple(_r):
                _bkey = _bk
                break
    for _nm, _spec in list(mb._tex_specs.items()):
        _md = int(_spec.get("max_dim", 512))
        # All blocks: sandstone/plaster maps at 320px (visually crisp at street distance, frees ~100 KiB/GLB)
        if _nm in ("stone_wall_de", "plaster_cream_de", "plaster_warm_de"):
            _md = min(_md, 320)
        elif _nm in ("roof_slate_de", "roof_clay_de"):
            _md = min(_md, 320 if _bkey in ("sc_drusel_quay", "sw_mulang_chinoiserie") else 384)
        if _bkey in ("sc_drusel_quay", "nc_druseltal_s", "ne_kurhaus_ost_m", "nc_druseltal_n", "se_kurhaus_sued",
                     "se_brabanter_s", "ne_kw_nord", "ne_kw_mid", "ne_kurhaus_west", "sc_linden_south",
                     "se_brabanter_n", "ne_kurhaus_ost_s", "nw_cvjm_hillside"):
            _md = min(_md, 320)
        # Cycle 8: sw_mulang_chinoiserie frees ~60 KiB headroom via 256px roof/plaster maps
        if _bkey == "sw_mulang_chinoiserie" and _nm in ("roof_slate_de", "roof_clay_de", "plaster_cream_de", "plaster_warm_de"):
            _md = min(_md, 256)
        # Cycle 11: trim tightest GLBs (ne_kw_mid, ne_kw_nord) ~40 KiB via 288px roof maps
        if _bkey in ("ne_kw_mid", "ne_kw_nord") and _nm in ("roof_slate_de", "roof_clay_de"):
            _md = min(_md, 288)
        if _md < int(_spec.get("max_dim", 512)):
            mb._tex_specs[_nm] = dict(_spec, max_dim=_md)


# ---------------------------------------------------------------------------
# Polygon & orientation helpers
# ---------------------------------------------------------------------------

def _poly_area2(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return s


def _poly_area(pts):
    return abs(_poly_area2(pts)) * 0.5


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw_phys(pts):
    if _poly_area2(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def _shrink_toward_centroid(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _clean_poly(pts, eps=0.35, max_pts=10):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) < 0.5:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            xi = (x1 - x0) * (z - z0) / (z1 - z0) + x0
            if x < xi:
                inside = not inside
    return inside


def _edge_out_clear(sc: MapScene, a, b, out_margin=0.34):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 0.25:
        return True
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    ns = max(1, int(math.ceil(L / 1.15)))
    for k in range(ns + 1):
        t = k / float(ns)
        px, pz = a[0] + dx * t, a[1] + dz * t
        if sc.is_asphalt(px, pz):
            return False
        for m_off in (out_margin * 0.55, out_margin):
            for p_off in (-0.12, 0.0, 0.12):
                qx = px + nx * m_off + ux * p_off
                qz = pz + nz * m_off + uz * p_off
                if sc.is_asphalt(qx, qz):
                    return False
    return True


def _safe_footprint(sc: MapScene, pts, min_area: float = 12.0, out_margin: float = 0.34):
    pts = _ensure_ccw_phys(_clean_poly(pts, eps=0.30, max_pts=10))
    if len(pts) < 3 or _poly_area(pts) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.88, 0.84, 0.80, 0.75, 0.70, 0.64, 0.58):
        test = _shrink_toward_centroid(cur, fac) if fac < 1.0 else cur
        if _poly_area(test) < min_area:
            break
        ok = True
        n = len(test)
        for i in range(n):
            if not _edge_out_clear(sc, test[i], test[(i + 1) % n], out_margin=out_margin):
                ok = False
                break
        if ok:
            cx, cz = _poly_centroid(test)
            if not sc.is_asphalt(cx, cz):
                return _ensure_ccw_phys(test)
    return None


def _face_frame(p0, p1, half_w=0.0):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 1e-6:
        return None
    ux, uz = dx / L, dz / L
    return {
        "p0": (float(p0[0]), float(p0[1])),
        "ux": ux, "uz": uz,
        "nx": -uz, "nz": ux,
        "L": L,
    }


def _fpt(fr, u, y, d):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _emit_wquad(sc: MapScene, pts_w, mat, out_hint_w=None, force_up=False, uv_scale=None, uv_rect=None):
    """Emit world tri/quad oriented by force_up or out_hint_w."""
    locs = [sc.to_local(*p) for p in pts_w]
    n_pts = len(locs)
    if n_pts < 3:
        return
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif out_hint_w is not None:
        olx, oly, olz = out_hint_w[0], -out_hint_w[2], out_hint_w[1]
        flip = (nx * olx + ny * oly + nz * olz) < 0.0
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        if n_pts == 4:
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            if flip:
                locs = [locs[0], locs[3], locs[2], locs[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        else:
            uvs = [(u0, v0), (u1, v0), (0.5 * (u0 + u1), v1)]
            if flip:
                locs = [locs[0], locs[2], locs[1]]
                uvs = [uvs[0], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        sc.mesh.add_face(idxs, mat, uvs=uvs)
        return
    if n_pts == 4:
        if flip:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale)
    else:
        if flip:
            locs = [locs[0], locs[2], locs[1]]
        u0 = 0.5 if uv_scale is None else float(uv_scale)
        l01 = math.sqrt((locs[1][0] - locs[0][0]) ** 2 + (locs[1][1] - locs[0][1]) ** 2 + (locs[1][2] - locs[0][2]) ** 2) * u0
        l02 = math.sqrt((locs[2][0] - locs[0][0]) ** 2 + (locs[2][1] - locs[0][1]) ** 2 + (locs[2][2] - locs[0][2]) ** 2) * u0
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (l01, 0.0), (0.5 * l02, l02)])


def _emit_face_quad(sc: MapScene, fr, u0, u1, y0, y1, d, mat, uv_scale=0.5, uv_rect=None):
    pts = [
        _fpt(fr, u0, y0, d),
        _fpt(fr, u1, y0, d),
        _fpt(fr, u1, y1, d),
        _fpt(fr, u0, y1, d),
    ]
    _emit_wquad(sc, pts, mat, out_hint_w=(fr["nx"], 0.0, fr["nz"]), uv_scale=uv_scale, uv_rect=uv_rect)


def _emit_face_tri(sc: MapScene, fr, u0, u1, y_base, y_apex, d, mat, uv_scale=0.5):
    pts = [
        _fpt(fr, u0, y_base, d),
        _fpt(fr, u1, y_base, d),
        _fpt(fr, 0.5 * (u0 + u1), y_apex, d),
    ]
    _emit_wquad(sc, pts, mat, out_hint_w=(fr["nx"], 0.0, fr["nz"]), uv_scale=uv_scale)


# ---------------------------------------------------------------------------
# Simple solid box / bar / prism helpers
# ---------------------------------------------------------------------------

def _add_world_box(sc: MapScene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = (x0, x1) if x0 <= x1 else (x1, x0)
    y0, y1 = (y0, y1) if y0 <= y1 else (y1, y0)
    z0, z1 = (z0, z1) if z0 <= z1 else (z1, z0)
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    sc.mesh.add_box_world(lmin, lmax, mat)


def _add_box_local_rot(sc: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, yaw_rad: float, mat: str, uv_scale: float | None = None, skip_top: bool = False, skip_bottom: bool = True) -> None:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx: float, ly: float, lz: float):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        wy = cy + ly
        return sc.to_local(wx, wy, wz)

    b0 = w2l(-hx, -hy, -hz)
    b1 = w2l(hx, -hy, -hz)
    b2 = w2l(hx, -hy, hz)
    b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz)
    t1 = w2l(hx, hy, -hz)
    t2 = w2l(hx, hy, hz)
    t3 = w2l(-hx, hy, hz)
    if not skip_top:
        sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale, force_up=True)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_oct_prism(sc: MapScene, cx: float, cz: float, yaw_rad: float, r_bot: float, r_top: float, y_bot: float, y_top: float, mat: str, cap_top: bool = False, cap_bot: bool = False, cap_mat: str | None = None, uv_scale: float | None = None):
    n = 8
    ang0 = yaw_rad + math.pi / 8.0

    def pt(r, k, y):
        a = ang0 + k * math.tau / n
        return (cx + math.cos(a) * r, y, cz + math.sin(a) * r)

    cb = [pt(r_bot, k, y_bot) for k in range(n)]
    ct = [pt(r_top if r_top > 1e-3 else 0.05, k, y_top) for k in range(n)]
    for k in range(n):
        kn = (k + 1) % n
        mid = ((cb[k][0] + cb[kn][0]) * 0.5, y_bot, (cb[k][2] + cb[kn][2]) * 0.5)
        out_hint = (mid[0] - cx, 0.0, mid[2] - cz)
        _emit_wquad(sc, [cb[k], cb[kn], ct[kn], ct[k]], mat, out_hint_w=out_hint, uv_scale=uv_scale)
    cm = cap_mat or mat
    if cap_top:
        _emit_wquad(sc, ct, cm, force_up=True, uv_scale=uv_scale)
    if cap_bot:
        _emit_wquad(sc, list(reversed(cb)), cm, force_up=False, uv_scale=uv_scale)


def _add_oct_roof_tier(sc: MapScene, cx: float, cz: float, yaw_rad: float, r_eave: float, r_mid: float, r_top: float, y0: float, h_mid: float, h_top: float, mat: str, fascia_mat: str):
    """Two-stage upturned octagonal pagoda roof frustum with fascia rim and corner ribs."""
    n = 8
    ang0 = yaw_rad + math.pi / 8.0

    def pt(r, k, y):
        a = ang0 + k * math.tau / n
        return (cx + math.cos(a) * r, y, cz + math.sin(a) * r)

    e = [pt(r_eave, k, y0) for k in range(n)]
    m = [pt(r_mid, k, y0 + h_mid) for k in range(n)]
    t = [pt(r_top, k, y0 + h_top) for k in range(n)]
    em = [pt(r_eave, k, y0 - 0.14) for k in range(n)]
    for k in range(n):
        kn = (k + 1) % n
        out_hint = (0.5 * (e[k][0] + e[kn][0]) - cx, 0.15, 0.5 * (e[k][2] + e[kn][2]) - cz)
        _emit_wquad(sc, [e[k], e[kn], m[kn], m[k]], mat, out_hint_w=out_hint)
        _emit_wquad(sc, [m[k], m[kn], t[kn], t[k]], mat, out_hint_w=out_hint)
        # Fascia underside / eave edge
        out_f = (0.5 * (e[k][0] + e[kn][0]) - cx, 0.0, 0.5 * (e[k][2] + e[kn][2]) - cz)
        _emit_wquad(sc, [em[k], em[kn], e[kn], e[k]], fascia_mat, out_hint_w=out_f)
        _emit_wquad(sc, [em[k], em[kn], e[kn], e[k]], fascia_mat, out_hint_w=(0.0, -1.0, 0.0))
    _emit_wquad(sc, t, mat, force_up=True)
    # Upturned corner ribs
    for k in range(n):
        a = ang0 + k * math.tau / n
        ca, sa = math.cos(a), math.sin(a)
        # Rib runs radially outward from mid ring to past eave, tilted upward
        p_in = (cx + ca * (r_eave * 0.80), y0 + 0.20, cz + sa * (r_eave * 0.80))
        p_out = (cx + ca * (r_eave + 0.42), y0 + 0.48, cz + sa * (r_eave + 0.42))
        # Cross section 0.18 wide perpendicular to radial
        px, pz = -sa * 0.09, ca * 0.09
        for sgn in (-1.0, 1.0):
            pass
        q = [
            (p_in[0] - px, p_in[1] + 0.08, p_in[2] - pz),
            (p_in[0] + px, p_in[1] + 0.08, p_in[2] + pz),
            (p_out[0] + px * 0.7, p_out[1] + 0.10, p_out[2] + pz * 0.7),
            (p_out[0] - px * 0.7, p_out[1] + 0.10, p_out[2] - pz * 0.7),
        ]
        _emit_wquad(sc, q, mat, force_up=True)
        _emit_wquad(sc, [(p[0], p[1] - 0.14, p[2]) for p in reversed(q)], mat, force_up=True)
        # outer side faces
        _emit_wquad(sc, [q[1], q[2], (q[2][0], q[2][1] - 0.14, q[2][2]), (q[1][0], q[1][1] - 0.14, q[1][2])], mat, out_hint_w=(ca, 0.2, sa))
        _emit_wquad(sc, [q[3], q[0], (q[0][0], q[0][1] - 0.14, q[0][2]), (q[3][0], q[3][1] - 0.14, q[3][2])], mat, out_hint_w=(ca, 0.2, sa))


# ---------------------------------------------------------------------------
# Compact multi-facade building emitter (~220-420 verts per building)
# ---------------------------------------------------------------------------

def _face_out_clear(sc: MapScene, fr, d: float, pad: float = 0.12) -> bool:
    L = fr["L"]
    for frac in (0.06, 0.25, 0.5, 0.75, 0.94):
        u = L * frac
        for dd in (0.05, d * 0.5, d):
            x, _, z = _fpt(fr, u, 0.0, dd)
            if sc.is_asphalt(x, z):
                return False
            for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
                if sc.is_asphalt(x + ox, z + oz):
                    return False
    return True


def _emit_window(sc: MapScene, fr, uc, y0, ww, wh, frame_mat, rich=False, wide=False, medium=False):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    # Outer 3D frame plate proud +0.025
    _emit_face_quad(sc, fr, u0 - 0.075, u1 + 0.075, y0 - 0.055, y1 + 0.055, 0.025, frame_mat, uv_scale=0.5)
    # Reflective glass THA7 proud +0.042
    uv_g = (0.04, 0.04, 0.96, 0.96) if wide else (0.05, 0.05, 0.48, 0.95)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.042, "THA7WindowAtlasDE", uv_rect=uv_g)
    if rich or medium:
        um = uc
        _emit_face_quad(sc, fr, um - 0.028, um + 0.028, y0 + 0.04, y1 - 0.04, 0.054, frame_mat, uv_scale=0.5)
        if rich:
            # Horizontal casement transom bar
            yt = y0 + wh * 0.62
            _emit_face_quad(sc, fr, u0, u1, yt - 0.026, yt + 0.026, 0.054, frame_mat, uv_scale=0.5)
        # Projecting 3D sill ledge with front lip
        p_a = _fpt(fr, u0 - 0.10, y0 - 0.055, 0.02)
        p_b = _fpt(fr, u1 + 0.10, y0 - 0.055, 0.02)
        p_c = _fpt(fr, u1 + 0.10, y0 - 0.055, 0.14)
        p_d = _fpt(fr, u0 - 0.10, y0 - 0.055, 0.14)
        _emit_wquad(sc, [p_a, p_b, p_c, p_d], frame_mat, force_up=True, uv_scale=0.5)
        if rich:
            # Front vertical lip of projecting sill
            q_a = _fpt(fr, u0 - 0.10, y0 - 0.125, 0.14)
            q_b = _fpt(fr, u1 + 0.10, y0 - 0.125, 0.14)
            _emit_wquad(sc, [q_a, q_b, p_c, p_d], frame_mat, out_hint_w=(fr["nx"], 0.0, fr["nz"]), uv_scale=0.5)
            # Top head trim bar
            _emit_face_quad(sc, fr, u0 - 0.095, u1 + 0.095, y1 + 0.055, y1 + 0.135, 0.055, frame_mat, uv_scale=0.5)


def _emit_door(sc: MapScene, fr, uc, y0, w=1.05, h=2.08, frame_mat="DarkMetalFrameDE", door_mat="TimberDarkDE"):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y1 = y0 + h
    _emit_face_quad(sc, fr, u0 - 0.13, u1 + 0.13, y0 - 0.03, y1 + 0.14, 0.025, frame_mat, uv_scale=0.5)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.045, door_mat, uv_scale=0.5)
    _emit_face_quad(sc, fr, uc - 0.028, uc + 0.028, y0 + 0.05, y1 - 0.08, 0.056, frame_mat, uv_scale=0.5)
    # Threshold step
    p_a = _fpt(fr, u0 - 0.14, y0 - 0.02, 0.02)
    p_b = _fpt(fr, u1 + 0.14, y0 - 0.02, 0.02)
    p_c = _fpt(fr, u1 + 0.14, y0 - 0.02, 0.36)
    p_d = _fpt(fr, u0 - 0.14, y0 - 0.02, 0.36)
    _emit_wquad(sc, [p_a, p_b, p_c, p_d], "GraniteTrimDE", force_up=True, uv_scale=0.5)


def _emit_balcony(sc: MapScene, fr, uc, fl_y0, bay_w, depth=1.05, slab_mat="ConcreteLightDE", rail_mat="GalvSteelDE"):
    """Balcony slab + solid concrete/steel parapet (28 verts)."""
    bw = min(1.95, max(1.35, bay_w * 0.78))
    u0 = max(0.15, uc - bw * 0.5)
    u1 = min(fr["L"] - 0.15, uc + bw * 0.5)
    y_slab = fl_y0 - 0.04
    thick = 0.16
    d_out = depth
    # Slab top, bottom, front face
    _emit_wquad(sc, [_fpt(fr, u0, y_slab, 0.0), _fpt(fr, u1, y_slab, 0.0), _fpt(fr, u1, y_slab, d_out), _fpt(fr, u0, y_slab, d_out)], slab_mat, force_up=True, uv_scale=0.5)
    _emit_wquad(sc, [_fpt(fr, u0, y_slab - thick, 0.0), _fpt(fr, u1, y_slab - thick, 0.0), _fpt(fr, u1, y_slab - thick, d_out), _fpt(fr, u0, y_slab - thick, d_out)], slab_mat, force_up=False, uv_scale=0.5)
    _emit_face_quad(sc, fr, u0, u1, y_slab - thick, y_slab, d_out, slab_mat, uv_scale=0.5)
    # Parapet front + left/right sides
    ph = 0.94
    _emit_face_quad(sc, fr, u0, u1, y_slab, y_slab + ph, d_out, slab_mat, uv_scale=0.5)
    _emit_face_quad(sc, fr, u0 - 0.03, u1 + 0.03, y_slab + ph, y_slab + ph + 0.06, d_out + 0.03, "GraniteTrimDE", uv_scale=0.5)
    # Side parapet faces (nearly perpendicular to wall)
    for su in (u0, u1):
        su2 = su + 0.12 if su == u0 else su - 0.12
        out_u = (fr["ux"] * (-1.0 if su == u0 else 1.0), 0.0, fr["uz"] * (-1.0 if su == u0 else 1.0))
        _emit_wquad(sc, [_fpt(fr, su, y_slab, 0.02), _fpt(fr, su, y_slab, d_out), _fpt(fr, su, y_slab + ph, d_out), _fpt(fr, su, y_slab + ph, 0.02)], slab_mat, out_hint_w=out_u, uv_scale=0.5)
        _emit_wquad(sc, [_fpt(fr, su2, y_slab + ph + 0.03, 0.02), _fpt(fr, su2, y_slab + ph + 0.03, d_out), _fpt(fr, su2, y_slab + ph + 0.08, d_out), _fpt(fr, su2, y_slab + ph + 0.08, 0.02)], rail_mat, out_hint_w=(0.0, 1.0, 0.0), uv_scale=0.5)


def _emit_shopfront(sc: MapScene, fr, su0, su1, y_base, shop_h, sign_tex, awning_mat=None, allow_awning=False, awning_stripes=None, sign_rect=(0.0, 0.0, 1.0, 1.0)):
    w = su1 - su0
    y_g0 = y_base + 0.12
    y_g1 = y_base + shop_h - 0.34
    fmat = "DarkMetalFrameDE"
    # Dark stone/aluminium storefront surround pilasters + lintel (deep 3D reveal)
    _emit_face_quad(sc, fr, su0 - 0.16, su1 + 0.16, y_g0 - 0.10, y_g1 + 0.14, 0.03, "plinth_dark_de", uv_scale=0.5)
    # Glazed shopfront with 2x2 THA7 panes
    _emit_face_quad(sc, fr, su0, su1, y_g0, y_g1, 0.055, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98))
    # Top & bottom transom bars
    _emit_face_quad(sc, fr, su0 - 0.04, su1 + 0.04, y_g1, y_g1 + 0.09, 0.085, fmat, uv_scale=0.5)
    _emit_face_quad(sc, fr, su0 - 0.04, su1 + 0.04, y_g0 - 0.08, y_g0, 0.085, fmat, uv_scale=0.5)
    # Mid transom light bar for taller shopfronts
    if shop_h >= 2.9:
        _emit_face_quad(sc, fr, su0, su1, y_g1 - 0.56, y_g1 - 0.48, 0.082, fmat, uv_scale=0.5)
    # Vertical mullions
    n_v = max(2, min(6, int(round(w / 1.85))))
    for k in range(n_v + 1):
        um = su0 + w * k / float(n_v)
        _emit_face_quad(sc, fr, um - 0.045, um + 0.045, y_g0, y_g1, 0.08, fmat, uv_scale=0.5)
    # Door handle / recessed doorway accent at one bay
    _emit_face_quad(sc, fr, su0 + w * 0.47, su0 + w * 0.53, y_g0, y_g1, 0.092, fmat, uv_scale=0.5)
    # Sign fascia band
    fas_y0 = y_base + shop_h - 0.28
    fas_y1 = fas_y0 + 0.60
    _emit_face_quad(sc, fr, su0 - 0.10, su1 + 0.10, fas_y0 - 0.07, fas_y1 + 0.07, 0.085, fmat, uv_scale=0.5)
    _emit_face_quad(sc, fr, su0, su1, fas_y0, fas_y1, 0.12, sign_tex, uv_rect=sign_rect)
    # Small projecting blade sign perpendicular to facade near one end (only if fully clear of asphalt)
    if w >= 5.0 and _face_out_clear(sc, fr, 1.20, 0.16):
        bu = su0 + min(1.1, w * 0.16)
        bp0 = _fpt(fr, bu, fas_y0 + 0.06, 0.10)
        bp1 = _fpt(fr, bu, fas_y0 + 0.56, 0.10)
        bp2 = _fpt(fr, bu, fas_y0 + 0.56, 1.02)
        bp3 = _fpt(fr, bu, fas_y0 + 0.06, 1.02)
        for hint in ((fr["ux"], 0.0, fr["uz"]), (-fr["ux"], 0.0, -fr["uz"])):
            _emit_wquad(sc, [bp0, bp1, bp2, bp3], fmat, out_hint_w=hint, uv_scale=0.5)
    # Awning (striped canopy + hanging valance)
    if allow_awning and awning_mat:
        aw_y = fas_y0 - 0.06
        aw_d = 0.98
        aw_drop = 0.32
        aw_mat2 = awning_stripes or awning_mat
        n_stripes = max(2, min(6, int(round((su1 - su0) / 1.8))))
        for si in range(n_stripes):
            ua = su0 + 0.12 + (su1 - su0 - 0.24) * si / n_stripes
            ub = su0 + 0.12 + (su1 - su0 - 0.24) * (si + 1) / n_stripes
            am = awning_mat if si % 2 == 0 else aw_mat2
            p0 = _fpt(fr, ua, aw_y, 0.10)
            p1 = _fpt(fr, ub, aw_y, 0.10)
            p2 = _fpt(fr, ub, aw_y - aw_drop, aw_d)
            p3 = _fpt(fr, ua, aw_y - aw_drop, aw_d)
            _emit_wquad(sc, [p0, p1, p2, p3], am, force_up=True, uv_scale=0.5)
            _emit_wquad(sc, [p0, p1, p2, p3], am, force_up=False, uv_scale=0.5)
            # Front valance
            p4 = _fpt(fr, ub, aw_y - aw_drop - 0.18, aw_d)
            p5 = _fpt(fr, ua, aw_y - aw_drop - 0.18, aw_d)
            _emit_wquad(sc, [p3, p2, p4, p5], am, out_hint_w=(fr["nx"], 0.0, fr["nz"]), uv_scale=0.5)
            _emit_wquad(sc, [p3, p2, p4, p5], am, out_hint_w=(-fr["nx"], 0.0, -fr["nz"]), uv_scale=0.5)


def _pick_building_style_core(bld: dict, idx: int, block_key: str = ""):
    name = str(bld.get("name") or "").strip()
    shop = str(bld.get("shop_name") or "").strip()
    btype = str(bld.get("building_type") or (bld.get("tags") or {}).get("building") or "").lower()
    tags = bld.get("tags") or {}
    street = str(tags.get("addr:street") or "")
    rshape = str(bld.get("roof_shape") or tags.get("roof:shape") or "").lower()
    rcol = str(bld.get("roof_colour") or tags.get("roof:colour") or "").lower()
    h_total = max(4.0, float(bld.get("height_m") or 9.2))
    area = float(bld.get("area_m2") or 0.0)
    is_church = ("church" in btype) or ("evangel" in name.lower()) or ("Gemeinde" in name)
    is_school = ("school" in btype) or ("CVJM" in name) or ("kindergarten" in btype) or ("Kleine Stromer" in name)
    is_cvjm = "CVJM" in name
    # Textured Poly Haven brick only in roomy blocks to protect smooth-plaster texture budgets elsewhere
    brick_acc = "brick_red_de" if (block_key in ("sw_anthoni_hillside", "ne_kurhaus_ost_n") and idx % 9 == 3) else "HistoricBrickDE"
    if is_church:
        return "plaster_cream_de", "gable", "roof_slate_de", True, False
    if is_cvjm:
        return "ConcreteLightDE", "flat", "ConcreteLightDE", False, True
    if "Kleine Stromer" in name:
        return "PlasterOchreLightDE", "hip", "roof_clay_de", False, False
    if "Claar" in name:
        return "ConcreteLightDE", "flat", "roof_metal_de", False, False
    if "Mulang" in street or "Anthoniweg" in street:
        wm = ["plaster_warm_de", "PlasterOchreRichDE", "PlasterRoseWarmDE", "PlasterSageMutedDE",
              "PlasterOchreLightDE", brick_acc, "plaster_cream_de"][idx % 7]
        roof = "mansard" if idx % 4 == 1 else "gable"
        return wm, roof, "roof_slate_de", False, False
    if is_school:
        return "plaster_warm_de", "flat", "roof_metal_de", False, False
    if "flat" in rshape or (h_total >= 13.0 and area > 180.0) or btype in ("commercial", "office", "retail", "hotel"):
        if btype in ("commercial", "office", "retail") and area >= 250.0:
            return ["ConcreteLightDE", "plaster_grey_de", "plaster_cream_de", "PlasterCreamBrightDE", "HistoricBrickDE"][idx % 5], "flat", "roof_metal_de", False, False
        if "flat" in rshape or h_total >= 13.5:
            return ["plaster_cream_de", "plaster_grey_de", "PlasterCreamBrightDE", "PlasterRoseWarmDE",
                    "PlasterOchreLightDE", "PlasterSageMutedDE", "plaster_warm_de"][idx % 7], "flat", "roof_metal_de" if idx % 3 == 0 else "ConcreteLightDE", False, False
    if "hip" in rshape or "half-hipped" in rshape or "pyramidal" in rshape:
        wm = ["plaster_cream_de", "PlasterOchreRichDE", "PlasterRoseWarmDE", "PlasterSageMutedDE", "PlasterOchreLightDE"][idx % 5]
        rm = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 2 == 0) else "roof_clay_de"
        return wm, "hip", rm, False, False
    if "gab" in rshape or "mansard" in rshape:
        wm = ["plaster_warm_de", "PlasterOchreRichDE", "PlasterRoseWarmDE", brick_acc, "PlasterSageMutedDE", "plaster_cream_de"][idx % 6]
        rm = "roof_slate_de" if ("slate" in rcol or idx % 3 != 0) else "roof_clay_de"
        roof = "mansard" if ("mansard" in rshape or idx % 3 == 1) else "gable"
        return wm, roof, rm, False, False
    if btype in ("apartments",) and h_total >= 11.5:
        wm = ["PlasterOchreRichDE", "plaster_cream_de", "PlasterRoseWarmDE", "plaster_warm_de",
              "PlasterSageMutedDE", "PlasterCreamBrightDE", brick_acc][idx % 7]
        roof = "mansard" if idx % 3 != 0 else "flat"
        rm = "roof_slate_de" if roof == "mansard" else ("roof_metal_de" if idx % 3 == 0 else "ConcreteLightDE")
        return wm, roof, rm, False, False
    # General Kassel residential / hillside villas: rich ochre, rose, muted sage, brick accents + slate/clay + mansard/hip
    wm = ["PlasterOchreRichDE", "plaster_warm_de", "PlasterRoseWarmDE", "HistoricBrickDE", "PlasterCreamBrightDE",
          "PlasterSageMutedDE", brick_acc, "PlasterOchreLightDE", "plaster_cream_de", "PlasterRoseLightDE"][idx % 10]
    if idx % 3 == 0:
        roof = "mansard"
        rm = "roof_slate_de"
    elif idx % 3 == 1:
        roof = "hip"
        rm = "roof_slate_de" if idx % 4 != 2 else "roof_clay_de"
    else:
        roof = "gable"
        rm = "roof_slate_de" if idx % 3 != 1 else "roof_clay_de"
    return wm, roof, rm, False, False


def _pick_building_style(bld: dict, idx: int, block_key: str = ""):
    wm, roof, rm, is_church, is_cvjm = _pick_building_style_core(bld, idx, block_key)
    # Cycle 7: per-block texture LOD (320px) freed enough budget that ALL 16 blocks including
    # sc_drusel_quay now carry textured Poly Haven roof_clay_de + roof_slate_de (no RoofClaySolidDE).
    return wm, roof, rm, is_church, is_cvjm


def _prepare_footprint(sc: MapScene, bld: dict, is_landmark: bool):
    raw = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(raw) < 3:
        return None
    poly = _clean_poly([(float(p[0]), float(p[1])) for p in raw], eps=0.35, max_pts=10)
    if len(poly) < 3:
        return None
    orig_area = _poly_area(poly)
    # Keep true polygon for complex named landmarks like CVJM
    name = str(bld.get("name") or "")
    if "CVJM" in name and len(poly) >= 5:
        return _safe_footprint(sc, poly, min_area=12.0, out_margin=0.32)
    if len(poly) == 4:
        return _safe_footprint(sc, poly, min_area=12.0, out_margin=0.34)
    # Cycle 6: concave >6-pt footprints near the Drusel stream must keep their true polygon outline
    # (oriented bounding rects inflated U/L-shaped blocks over the live stream & bridge abutments).
    _rc = getattr(sc, "_ks_rect", None)
    if _rc is not None and len(raw) > 6:
        _cx_r, _cz_r = float(bld.get("cx") or 0.0), float(bld.get("cz") or 0.0)
        if _rc[0] <= _cx_r <= _rc[1] and _rc[2] <= _cz_r <= _rc[3] and _rc[0] >= 1035.0 and _rc[1] <= 1325.0 and _rc[2] <= -6025.0 and _rc[3] >= -6220.0:
            _cp = _clean_poly([(float(p[0]), float(p[1])) for p in raw], eps=0.40, max_pts=10)
            if len(_cp) >= 5:
                return _safe_footprint(sc, _cp, min_area=12.0, out_margin=0.30)
    # Try oriented bounding rect for clean gable/hip roofs unless very irregular
    try:
        corners, m = kbk.oriented_rect_from_poly(poly)
        rect_area = float(m.get("area") or _poly_area(corners))
        ratio = rect_area / max(1.0, orig_area)
        # Cycle 6: reject badly inflated bounding rects (U/L-shaped blocks) to keep true outline
        if ratio <= 1.58 or len(poly) <= 6 or is_landmark:
            if ratio <= 1.85:
                fp = _safe_footprint(sc, corners, min_area=12.0, out_margin=0.34)
                if fp is not None:
                    return fp
    except Exception:
        pass
    # Fallback: simplified polygon (max 8 points) with flat roof
    if len(poly) > 8:
        poly = _clean_poly(poly, eps=0.6, max_pts=8)
    return _safe_footprint(sc, poly, min_area=12.0, out_margin=0.32)


def _build_compact_building(sc: MapScene, bld: dict, idx: int, block_id: str, urban_corridor: bool = False, detail: str = "normal", shop_list=None, street_frontage: bool = False, block_key: str = ""):
    name = str(bld.get("name") or "").strip()
    shop = str(bld.get("shop_name") or "").strip()
    btype = str(bld.get("building_type") or (bld.get("tags") or {}).get("building") or "").lower()
    is_landmark = bool(name or shop or btype in ("church", "school", "kindergarten", "commercial", "office"))
    fp = _prepare_footprint(sc, bld, is_landmark=is_landmark)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    area = _poly_area(fp)
    h_total = max(4.0, float(bld.get("height_m") or 9.2))
    wall_mat, roof, roof_mat, is_church, is_cvjm = _pick_building_style(bld, idx, block_key=block_key)

    # Non-4-gon gets flat parapet roof (except church converted to 4-gon via rect if possible)
    if n_edges != 4:
        roof = "flat"
        roof_mat = "ConcreteLightDE"

    # Floors & heights
    if n_edges == 4:
        e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
        e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
        short_span = min(e0, e1)
    else:
        short_span = math.sqrt(max(area, 30.0)) * 0.8

    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 14.0 else 3.0
    elif roof == "mansard":
        roof_add = min(3.55, max(2.15, short_span * 0.32))
        floor_h = 3.0 if h_total > 8.0 else 2.85
    elif roof == "gable":
        roof_add = min(3.3, max(1.7, short_span * 0.30))
        floor_h = 3.0 if (h_total > 8.0 or is_church) else 2.85
    else:
        roof_add = min(3.1, max(1.55, short_span * 0.27))
        floor_h = 3.0 if h_total > 8.0 else 2.85
    if is_church:
        floors = max(1, int(round((h_total - 0.55 - roof_add) / 3.4)))
    else:
        floors = max(1, min(9, int(round((h_total - 0.55 - roof_add) / floor_h))))
    floor_h = max(2.65, (h_total - 0.55 - roof_add) / floors)

    # Grounding over footprint
    samp = list(fp) + [(cx, cz)]
    for i in range(n_edges):
        a, b = fp[i], fp[(i + 1) % n_edges]
        samp.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(float(sc.fsb.surface_y(px, pz, mode="max_ground")) for px, pz in samp)
    gmin = min(gmin, footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=min(3.5, max(1.2, math.sqrt(max(area, 10.0)) * 0.22))))
    plinth_h = 0.55
    y_base = gmin - 1.8
    plinth_top = gmin + plinth_h
    eave_y = plinth_top + floors * floor_h

    # Face frames
    faces = []
    for i in range(n_edges):
        fr = _face_frame(fp[i], fp[(i + 1) % n_edges])
        if fr is not None:
            fr["edge"] = i
            faces.append(fr)
    if not faces:
        return None
    edge_lens = sorted([(fr["edge"], fr["L"]) for fr in faces], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    face_by_edge = {fr["edge"]: fr for fr in faces}

    # Street-facing edge detection: which facade fronts live GM_ASPHALT (closest road)?
    face_asp = {}
    for fr in faces:
        best_d = 999.0
        for frac in (0.16, 0.5, 0.84):
            u_s = fr["L"] * frac
            for d_s in (1.5, 2.8, 4.2, 6.2, 8.5, 11.5, 15.0, 20.0):
                sx_, _, sz_ = _fpt(fr, u_s, 0.0, d_s)
                if sc.is_asphalt(sx_, sz_):
                    if d_s < best_d:
                        best_d = d_s
                    break
        face_asp[fr["edge"]] = best_d
    street_edge = main_edge
    if face_asp:
        cand_se = min(face_asp, key=lambda e: face_asp[e])
        if face_asp[cand_se] <= 22.0:
            street_edge = cand_se
    if street_frontage and face_asp.get(street_edge, 999.0) > 26.0 and face_asp.get(main_edge, 999.0) <= 26.0:
        street_edge = main_edge

    # Emit plinth, walls, cornice
    for fr in faces:
        L = fr["L"]
        # Plinth skirt buried -1.8 under min ground
        _emit_face_quad(sc, fr, 0.0, L, y_base, plinth_top, 0.03, "plinth_dark_de", uv_scale=0.45)
        # Upper wall
        _emit_face_quad(sc, fr, 0.0, L, plinth_top, eave_y, 0.0, wall_mat, uv_scale=0.45)
        # Cornice band
        if detail != "low":
            _emit_face_quad(sc, fr, 0.0, L, eave_y - 0.14, eave_y + 0.02, 0.06, "plinth_dark_de", uv_scale=0.45)

    # Roof (gable, hip, and mansard 2-slope steep lower + shallow upper)
    if roof in ("gable", "hip", "mansard") and n_edges == 4 and len(faces) == 4:
        overhang = 0.30 if (floors >= 2 and detail != "low") else (0.14 if detail == "low" else 0.30)
        if is_church:
            overhang = 0.25
        elif roof == "mansard":
            overhang = 0.22
        pts_w = []
        for i in range(4):
            fr_i = face_by_edge[i]
            fr_prev = face_by_edge[(i - 1) % 4]
            px, pz = fr_i["p0"]
            pts_w.append((px + (fr_i["nx"] + fr_prev["nx"]) * overhang, pz + (fr_i["nz"] + fr_prev["nz"]) * overhang))
        L0 = face_by_edge[0]["L"]
        L1 = face_by_edge[1]["L"]
        y_e = eave_y + 0.02
        y_r = eave_y + roof_add
        if L0 >= L1:
            u_dir = (face_by_edge[0]["ux"], face_by_edge[0]["uz"])
            r0 = (0.5 * (pts_w[3][0] + pts_w[0][0]), 0.5 * (pts_w[3][1] + pts_w[0][1]))
            r1 = (0.5 * (pts_w[1][0] + pts_w[2][0]), 0.5 * (pts_w[1][1] + pts_w[2][1]))
            if roof == "hip":
                hip_in = min(L0 * 0.44, L1 * 0.48)
            elif roof == "mansard":
                hip_in = min(L0 * 0.40, L1 * 0.44)
            else:
                hip_in = 0.0
            ri0 = (r0[0] + u_dir[0] * hip_in, r0[1] + u_dir[1] * hip_in)
            ri1 = (r1[0] - u_dir[0] * hip_in, r1[1] - u_dir[1] * hip_in)
            if roof == "mansard":
                # Steep lower mansard slope (~72 deg) to shoulder ring + cornice break, then shallow upper hip
                y_m = y_e + roof_add * 0.70
                ins_m = max(0.30, min(0.62, short_span * 0.085))
                pts_m = []
                for i in range(4):
                    fr_i = face_by_edge[i]
                    fr_prev = face_by_edge[(i - 1) % 4]
                    px, pz = fr_i["p0"]
                    pts_m.append((px - (fr_i["nx"] + fr_prev["nx"]) * ins_m, pz - (fr_i["nz"] + fr_prev["nz"]) * ins_m))
                for (a_i, b_i) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    _emit_wquad(sc, [(pts_w[a_i][0], y_e, pts_w[a_i][1]), (pts_w[b_i][0], y_e, pts_w[b_i][1]),
                                     (pts_m[b_i][0], y_m, pts_m[b_i][1]), (pts_m[a_i][0], y_m, pts_m[a_i][1])],
                                roof_mat, force_up=True, uv_scale=0.45)
                # Cornice break band around mansard shoulder
                mb = 0.14
                pts_mb = []
                for i in range(4):
                    fr_i = face_by_edge[i]
                    fr_prev = face_by_edge[(i - 1) % 4]
                    px, pz = fr_i["p0"]
                    pts_mb.append((px - (fr_i["nx"] + fr_prev["nx"]) * (ins_m - mb), pz - (fr_i["nz"] + fr_prev["nz"]) * (ins_m - mb)))
                for (a_i, b_i) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    _emit_wquad(sc, [(pts_m[a_i][0], y_m, pts_m[a_i][1]), (pts_m[b_i][0], y_m, pts_m[b_i][1]),
                                     (pts_mb[b_i][0], y_m + 0.10, pts_mb[b_i][1]), (pts_mb[a_i][0], y_m + 0.10, pts_mb[a_i][1])],
                                "SandstoneTrimDE", force_up=True, uv_scale=0.5)
                    _emit_wquad(sc, [(pts_m[a_i][0], y_m - 0.12, pts_m[a_i][1]), (pts_m[b_i][0], y_m - 0.12, pts_m[b_i][1]),
                                     (pts_mb[b_i][0], y_m + 0.10, pts_mb[b_i][1]), (pts_mb[a_i][0], y_m + 0.10, pts_mb[a_i][1])],
                                "SandstoneTrimDE", out_hint_w=((pts_m[a_i][0] - cx) * 0.5 + (pts_m[b_i][0] - cx) * 0.5, 0.0,
                                                              (pts_m[a_i][1] - cz) * 0.5 + (pts_m[b_i][1] - cz) * 0.5), uv_scale=0.5)
                # Upper shallow hip roof from pts_m to ridge ri0..ri1
                m_y = [(pm[0], y_m, pm[1]) for pm in pts_m]
                _emit_wquad(sc, [m_y[0], m_y[1], (ri1[0], y_r, ri1[1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[2], m_y[3], (ri0[0], y_r, ri0[1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[1], m_y[2], (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[3], m_y[0], (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
            else:
                _emit_wquad(sc, [(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (ri1[0], y_r, ri1[1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (ri0[0], y_r, ri0[1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                if roof == "gable":
                    _emit_face_tri(sc, face_by_edge[1], 0.0, face_by_edge[1]["L"], eave_y, y_r, 0.0, wall_mat, uv_scale=0.45)
                    _emit_face_tri(sc, face_by_edge[3], 0.0, face_by_edge[3]["L"], eave_y, y_r, 0.0, wall_mat, uv_scale=0.45)
                else:
                    _emit_wquad(sc, [(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                    _emit_wquad(sc, [(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
            ridge_a, ridge_b = ri0, ri1
        else:
            u_dir = (face_by_edge[1]["ux"], face_by_edge[1]["uz"])
            r0 = (0.5 * (pts_w[0][0] + pts_w[1][0]), 0.5 * (pts_w[0][1] + pts_w[1][1]))
            r1 = (0.5 * (pts_w[2][0] + pts_w[3][0]), 0.5 * (pts_w[2][1] + pts_w[3][1]))
            if roof == "hip":
                hip_in = min(L1 * 0.44, L0 * 0.48)
            elif roof == "mansard":
                hip_in = min(L1 * 0.40, L0 * 0.44)
            else:
                hip_in = 0.0
            ri0 = (r0[0] + u_dir[0] * hip_in, r0[1] + u_dir[1] * hip_in)
            ri1 = (r1[0] - u_dir[0] * hip_in, r1[1] - u_dir[1] * hip_in)
            if roof == "mansard":
                y_m = y_e + roof_add * 0.70
                ins_m = max(0.30, min(0.62, short_span * 0.085))
                pts_m = []
                for i in range(4):
                    fr_i = face_by_edge[i]
                    fr_prev = face_by_edge[(i - 1) % 4]
                    px, pz = fr_i["p0"]
                    pts_m.append((px - (fr_i["nx"] + fr_prev["nx"]) * ins_m, pz - (fr_i["nz"] + fr_prev["nz"]) * ins_m))
                for (a_i, b_i) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    _emit_wquad(sc, [(pts_w[a_i][0], y_e, pts_w[a_i][1]), (pts_w[b_i][0], y_e, pts_w[b_i][1]),
                                     (pts_m[b_i][0], y_m, pts_m[b_i][1]), (pts_m[a_i][0], y_m, pts_m[a_i][1])],
                                roof_mat, force_up=True, uv_scale=0.45)
                mb = 0.14
                pts_mb = []
                for i in range(4):
                    fr_i = face_by_edge[i]
                    fr_prev = face_by_edge[(i - 1) % 4]
                    px, pz = fr_i["p0"]
                    pts_mb.append((px - (fr_i["nx"] + fr_prev["nx"]) * (ins_m - mb), pz - (fr_i["nz"] + fr_prev["nz"]) * (ins_m - mb)))
                for (a_i, b_i) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    _emit_wquad(sc, [(pts_m[a_i][0], y_m, pts_m[a_i][1]), (pts_m[b_i][0], y_m, pts_m[b_i][1]),
                                     (pts_mb[b_i][0], y_m + 0.10, pts_mb[b_i][1]), (pts_mb[a_i][0], y_m + 0.10, pts_mb[a_i][1])],
                                "SandstoneTrimDE", force_up=True, uv_scale=0.5)
                m_y = [(pm[0], y_m, pm[1]) for pm in pts_m]
                _emit_wquad(sc, [m_y[0], m_y[1], (ri1[0], y_r, ri1[1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[2], m_y[3], (ri0[0], y_r, ri0[1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[1], m_y[2], (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [m_y[3], m_y[0], (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
            else:
                _emit_wquad(sc, [(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (ri1[0], y_r, ri1[1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
                _emit_wquad(sc, [(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (ri0[0], y_r, ri0[1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                if roof == "gable":
                    _emit_face_tri(sc, face_by_edge[0], 0.0, face_by_edge[0]["L"], eave_y, y_r, 0.0, wall_mat, uv_scale=0.45)
                    _emit_face_tri(sc, face_by_edge[2], 0.0, face_by_edge[2]["L"], eave_y, y_r, 0.0, wall_mat, uv_scale=0.45)
                else:
                    _emit_wquad(sc, [(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (ri1[0], y_r, ri1[1])], roof_mat, force_up=True, uv_scale=0.45)
                    _emit_wquad(sc, [(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (ri0[0], y_r, ri0[1])], roof_mat, force_up=True, uv_scale=0.45)
            ridge_a, ridge_b = ri0, ri1
        # Gable/hip chimney
        if detail != "low" and (idx % 3 != 2 or detail == "normal") and n_edges == 4 and area >= 55.0:
            f_c = 0.32 + 0.12 * (idx % 3)
            chx = ridge_a[0] + (ridge_b[0] - ridge_a[0]) * f_c
            chz = ridge_a[1] + (ridge_b[1] - ridge_a[1]) * f_c
            if not sc.is_asphalt(chx, chz):
                ch_y0 = eave_y - 0.40
                ch_y1 = y_r + 0.52
                _add_world_box(sc, chx - 0.34, ch_y0, chz - 0.34, chx + 0.34, ch_y1, chz + 0.34, "ChimneyBrickDE")
                _add_world_box(sc, chx - 0.40, ch_y1, chz - 0.40, chx + 0.40, ch_y1 + 0.10, chz + 0.40, "ConcreteLightDE")
        # Simple roof dormer on larger gabled houses (placed INSIDE the roof slope, never protruding)
        if detail != "low" and roof == "gable" and n_edges == 4 and area >= 80.0 and area < 560.0 and (idx % 3 != 2) and not is_church:
            slope_edges = (0, 2) if L0 >= L1 else (1, 3)
            fr_d = None
            for cand in (street_edge, main_edge, slope_edges[0]):
                if cand in slope_edges and cand in face_by_edge:
                    fr_d = face_by_edge[cand]
                    break
            if fr_d is not None and fr_d["L"] >= 6.5:
                half_span_d = max(2.0, short_span * 0.5)
                x_in = min(half_span_d - 0.55, max(0.85, half_span_d * 0.34))
                n_dor = 1 if (fr_d["L"] < 11.0 or detail == "compact") else 2
                dy0 = eave_y + 0.06
                dy1 = eave_y + roof_add * 0.60
                if dy1 - dy0 >= 0.55:
                    yaw_d = math.atan2(-fr_d["uz"], fr_d["ux"])
                    for di in range(n_dor):
                        du = fr_d["L"] * ((di + 0.5) / n_dor)
                        dxp = fr_d["p0"][0] + fr_d["ux"] * du - fr_d["nx"] * x_in
                        dzp = fr_d["p0"][1] + fr_d["uz"] * du - fr_d["nz"] * x_in
                        if sc.is_asphalt(dxp, dzp):
                            continue
                        _add_box_local_rot(sc, dxp, 0.5 * (dy0 + dy1), dzp, 1.50, dy1 - dy0, 1.05, yaw_d, wall_mat, skip_bottom=True)
                        d_win = -x_in + 0.555
                        if d_win < -0.05:
                            _emit_face_quad(sc, fr_d, du - 0.40, du + 0.40, dy0 + 0.22, dy1 - 0.10, d_win, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.46, 0.94))
                        # Dormer roof cap integrated into roof slope
                        _add_box_local_rot(sc, dxp, dy1 + 0.03, dzp, 1.72, 0.10, 1.18, yaw_d, roof_mat, skip_bottom=True)
    else:
        # Flat parapet roof (low tier simplified)
        top_p = eave_y + 0.55
        deck_y = eave_y + 0.16
        for fr in faces:
            L = fr["L"]
            _emit_face_quad(sc, fr, 0.0, L, eave_y, top_p, 0.12, wall_mat, uv_scale=0.45)
            if detail != "low":
                p_a = _fpt(fr, 0.0, top_p, 0.16)
                p_b = _fpt(fr, L, top_p, 0.16)
                p_c = _fpt(fr, L, top_p, -0.28)
                p_d = _fpt(fr, 0.0, top_p, -0.28)
                _emit_wquad(sc, [p_a, p_b, p_c, p_d], "ConcreteLightDE", force_up=True, uv_scale=0.45)
                _emit_face_quad(sc, fr, 0.0, L, deck_y, top_p, -0.24, wall_mat, uv_scale=0.45)
        if n_edges == 4:
            deck_pts = []
            for i in range(4):
                fr_i = face_by_edge[i]
                fr_prev = face_by_edge[(i - 1) % 4]
                px, pz = fr_i["p0"]
                inset = 0.22
                deck_pts.append((px - (fr_i["nx"] + fr_prev["nx"]) * inset, deck_y, pz - (fr_i["nz"] + fr_prev["nz"]) * inset))
            _emit_wquad(sc, deck_pts, "ConcreteLightDE", force_up=True, uv_scale=0.45)
        else:
            inner = []
            for i in range(n_edges):
                fr_i = face_by_edge[i]
                fr_prev = face_by_edge[(i - 1) % n_edges]
                px, pz = fr_i["p0"]
                inset = 0.22
                inner.append((px - (fr_i["nx"] + fr_prev["nx"]) * inset, deck_y, pz - (fr_i["nz"] + fr_prev["nz"]) * inset))
            c_loc = (cx, deck_y, cz)
            for i in range(n_edges):
                _emit_wquad(sc, [c_loc, inner[i], inner[(i + 1) % n_edges]], "ConcreteLightDE", force_up=True, uv_scale=0.45)
        # Rooftop penthouse / HVAC / skylights on larger flat roofs
        if detail == "normal" and area >= 120.0 and (idx % 2 == 0 or is_landmark):
            fr_m = face_by_edge[main_edge]
            yaw_m = math.atan2(fr_m["uz"], fr_m["ux"])
            px_h = cx + fr_m["nx"] * min(2.2, short_span * 0.16)
            pz_h = cz + fr_m["nz"] * min(2.2, short_span * 0.16)
            if not _point_in_poly(px_h, pz_h, fp) or _point_in_poly(px_h, pz_h, _shrink_toward_centroid(fp, 0.7)):
                _add_box_local_rot(sc, cx, deck_y + 1.05, cz, min(4.2, math.sqrt(area) * 0.30), 2.1, min(3.4, math.sqrt(area) * 0.25), yaw_m, "plaster_grey_de", skip_bottom=True)
                if area >= 350.0 or is_cvjm:
                    hx = cx - fr_m["nx"] * min(1.6, short_span * 0.12)
                    hz = cz - fr_m["nz"] * min(1.6, short_span * 0.12)
                    _add_world_box(sc, hx - 1.1, deck_y, hz - 0.9, hx + 1.1, deck_y + 1.15, hz + 0.9, "GalvSteelDE")
            if area >= 380.0 and idx % 3 == 0:
                _add_box_local_rot(sc, cx, deck_y + 0.16, cz, min(4.5, math.sqrt(area) * 0.28), 0.20, 1.1, yaw_m, "RoofSkylightDE", skip_bottom=True)

    # Shopfront assignment (named shops first; corridor frontages on street-facing edge)
    shop_edges = {}
    if shop_list:
        avail = [e for e, L in edge_lens if L >= 5.5]
        if street_edge in avail:
            avail.remove(street_edge)
            avail.insert(0, street_edge)
        for si, (sign_text, aw_key) in enumerate(shop_list[:3]):
            if si < len(avail):
                eid = avail[si]
                shop_edges[eid] = (sign_text, AWNING_MATS.get(aw_key), aw_key)
    elif (urban_corridor or face_asp.get(street_edge, 999.0) <= 11.5) and detail != "low" and floors >= 2 and edge_lens[0][1] >= 6.8 and h_total >= 7.4 and face_asp.get(street_edge, 999.0) <= 15.0 and (idx % 3 != 0 or face_asp.get(street_edge, 999.0) <= 7.5):
        label, aw_key = CORRIDOR_SHOPS[idx % len(CORRIDOR_SHOPS)]
        shop_edges[street_edge] = (label, AWNING_MATS.get(aw_key), aw_key)
        # Cycle 5/8: second corner shopfront + striped awning on secondary/commercial frontages
        # (Cycle 8: broaden to compact-tier buildings on secondary retail blocks so every retail junction gets corner awnings)
        _sec_ret = block_key in SECONDARY_RETAIL_BLOCKS
        if ((detail == "normal" or (detail == "compact" and _sec_ret)) and n_edges == 4 and second_edge != street_edge
                and second_edge not in shop_edges and len(edge_lens) > 1 and edge_lens[1][1] >= 8.0
                and face_asp.get(second_edge, 999.0) <= 12.0 and (idx % 2 == 0 or (_sec_ret and idx % 2 == 1))):
            lbl2, aw2 = CORRIDOR_SHOPS[(idx + 5) % len(CORRIDOR_SHOPS)]
            shop_edges[second_edge] = (lbl2, AWNING_MATS.get(aw2), aw2)
    elif (block_key in SECONDARY_RETAIL_BLOCKS and n_edges == 4 and second_edge != street_edge
          and len(edge_lens) > 1 and edge_lens[1][1] >= 7.5 and face_asp.get(second_edge, 999.0) <= 10.0
          and detail in ("normal", "compact") and floors >= 2 and idx % 3 == 0):
        # Cycle 8: standalone corner shopfront + striped awning on secondary retail junctions (e.g. side-street corner)
        lbl2, aw2 = CORRIDOR_SHOPS[(idx + 7) % len(CORRIDOR_SHOPS)]
        shop_edges[second_edge] = (lbl2, AWNING_MATS.get(aw2), aw2)

    # Helper: window bay layout per edge/detail (tuned so normal ~600-850 verts, compact ~350-480)
    def bay_layout(ei, L):
        is_st = (ei == street_edge)
        is_m = (ei == main_edge)
        is_s = (ei == second_edge)
        if detail == "low":
            if not (is_st or is_m or is_s):
                return 0, 5.2, 0
            if is_st:
                return 4.0, (3 if area >= 150.0 else 2), min(floors, 3)
            if is_m:
                return 4.8, (2 if area >= 150.0 else 1), min(floors, 3)
            return 5.6, 1, min(floors, 2)
        if detail == "compact":
            if is_st:
                return (4.0 if area >= 150.0 else 4.3), (3 if area >= 170.0 else 2), min(floors, 4)
            if is_m:
                return 4.5, 2, min(floors, 3)
            if is_s:
                return 4.8, (2 if area >= 150.0 else 1), min(floors, 3)
            return 5.6, (1 if area >= 160.0 else 0), min(floors, 2)
        # normal detail: rich multi-bay across street-facing facade, medium on sides, plain rear
        if is_church:
            return 4.0, (4 if is_st or is_m else 3), min(floors, 7)
        if is_st:
            bw = 3.8 if area >= 160.0 else 4.1
            cap = 4 if area >= 220.0 else (3 if area >= 90.0 else 2)
            return bw, cap, min(floors, 6)
        if is_m:
            return 4.2, (3 if area >= 150.0 else 2), min(floors, 5)
        if is_s:
            if area < 65.0:
                return 4.9, 1, min(floors, 3)
            return 4.5, (2 if area >= 160.0 else 1), min(floors, 4)
        # Rear / courtyard walls: simplified single bay on larger buildings only
        if area >= 120.0:
            return 5.4, 1, min(floors, 2)
        return 5.4, 0, 0

    # Choose balconies aligned with the street/main facade bay layout (normal tier, <=2 levels)
    balcony_cfg = None
    if detail == "normal" and floors >= 2 and area >= 95.0 and (btype in ("apartments", "residential", "mixed", "yes", "house", "detached") or floors >= 3) and (idx % 2 == 0 or street_frontage):
        for cand_e in (street_edge, main_edge):
            fr_b = face_by_edge[cand_e]
            if fr_b["L"] < 7.2:
                continue
            if cand_e in shop_edges:
                continue
            if not _face_out_clear(sc, fr_b, 1.20, 0.14):
                continue
            bw_b, nb_b, _ = bay_layout(cand_e, fr_b["L"])
            if nb_b < 2:
                continue
            nb_bal = 4 if fr_b["L"] >= 14.0 else (3 if fr_b["L"] >= 9.5 else 2)
            bay_u = fr_b["L"] / float(nb_bal)
            bal_bays = [nb_bal // 2] if idx % 3 != 1 else [max(0, nb_bal // 2 - 1), min(nb_bal - 1, nb_bal // 2)]
            if len(bal_bays) > 1 and fr_b["L"] < 11.0:
                bal_bays = [nb_bal // 2]
            balcony_cfg = (cand_e, bal_bays, bay_u)
            break

    # Emit windows, shopfronts, balconies, doors
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    shutter_mat = "TimberDarkDE" if idx % 3 != 0 else "PlasterSageLightDE"
    for fr in faces:
        ei = fr["edge"]
        L = fr["L"]
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        is_street = (ei == street_edge)
        # Shopfront
        if ei in shop_edges and floors >= 1 and L >= 5.5:
            sign_text, aw_mat, aw_key = shop_edges[ei]
            sign_key = sign_text[:22].strip().upper()
            if sign_key not in SHOP_UV:
                sign_key = SHOP_ATLAS_LABELS[idx % len(SHOP_ATLAS_LABELS)][0]
            sign_tex = SHOP_ATLAS_KEY
            sign_rect = SHOP_UV[sign_key]
            su0 = max(0.35, L * 0.06)
            su1 = min(L - 0.35, L * 0.94)
            allow_aw = (detail in ("normal", "compact")) and _face_out_clear(sc, fr, 1.10, 0.14)
            shop_h = min(3.38, floor_h - 0.08)
            _emit_shopfront(sc, fr, su0, su1, plinth_top, shop_h, sign_tex, awning_mat=aw_mat, allow_awning=allow_aw, awning_stripes="AwningCreamDE", sign_rect=sign_rect)
        if L < 3.2:
            continue
        start_fl = 1 if (ei in shop_edges and floors >= 2) else 0
        if floors <= start_fl:
            continue
        bay_w, nb_cap, max_fl = bay_layout(ei, L)
        if nb_cap <= 0 or max_fl <= start_fl:
            continue
        u_off = min(1.0, L * 0.09)
        usable = max(0.8, L - 2.0 * u_off)
        nb = max(1, min(nb_cap, int(round(usable / bay_w))))
        ww = min(1.50 if is_street else (1.32 if is_main else 1.15), bay_w * 0.50)
        if is_church:
            ww = max(ww, 1.18)
        wh = min(1.48 if not is_church else 2.35, floor_h - 1.10)
        if wh < 0.72:
            wh = max(0.65, floor_h - 0.92)
        # Richness policy:
        #   - street-facing facade: rich (frame + glass + mullion + transom + sill + sill lip + head trim)
        #     on alternate bays / lower floors; medium (frame+glass+mullion+sill) on remaining street bays.
        #   - main/secondary facades: medium framed + sill windows in normal tier, plain in compact.
        #   - rear/courtyard: plain glass+frame (minimal vertices).
        is_featured = is_street or is_main or is_second
        for fl in range(start_fl, max_fl):
            fl_y0 = plinth_top + fl * floor_h
            wy0 = fl_y0 + (0.86 if wh <= 1.5 else 0.55)
            if wy0 + wh > eave_y - 0.18:
                wy0 = max(fl_y0 + 0.25, eave_y - 0.18 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if balcony_cfg and ei == balcony_cfg[0] and fl >= 1 and b in balcony_cfg[1]:
                    dh = min(2.15, floor_h - 0.35)
                    _emit_window(sc, fr, uc, fl_y0 + 0.08, min(0.95, ww), dh, frame_mat, rich=False, wide=False)
                    continue
                if detail == "low":
                    _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=False, wide=False)
                elif detail == "compact":
                    if is_street:
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=True, wide=(ww > 1.25))
                    elif is_featured:
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=(b == 0), wide=(ww > 1.25))
                    else:
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=False, wide=False)
                else:
                    if is_street:
                        if fl < 4 and (b % 2 == 0 or nb <= 2):
                            _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=True, medium=False, wide=(ww > 1.25))
                        else:
                            _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=True, wide=(ww > 1.25))
                    elif is_main or (is_second and fl < 3):
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=is_featured, wide=(ww > 1.25))
                    elif is_second:
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=False, wide=False)
                    else:
                        _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, rich=False, medium=False, wide=False)
                    # Residential timber/sage shutters flanking select street-side windows
                    if (is_street and street_frontage and h_total < 14.5
                            and idx % 2 == 0 and b % 2 == 1 and fl >= 1 and ww >= 0.90 and not is_church):
                        sw_w = ww * 0.48
                        for sgn in (-1.0, 1.0):
                            su0_s = uc + sgn * (ww * 0.55 + 0.08)
                            su1_s = su0_s + sgn * sw_w
                            if su0_s > 0.10 and su1_s < L - 0.10:
                                a_u, b_u = (su0_s, su1_s) if su0_s < su1_s else (su1_s, su0_s)
                                _emit_face_quad(sc, fr, a_u, b_u, wy0 + 0.02, wy0 + wh - 0.02, 0.048, shutter_mat, uv_scale=0.5)

        # Entry door on secondary/non-shop facade or street facade without shopfront
        if detail != "low" and (ei not in shop_edges) and L >= 4.2 and not is_church and not is_cvjm:
            door_ok = (is_street and detail == "normal" and idx % 3 == 0) or (is_second and idx % 2 == 0) or (len(edge_lens) == 1)
            if door_ok and _face_out_clear(sc, fr, 0.55, 0.10):
                uc_d = L * (0.28 if is_street else 0.5)
                _emit_door(sc, fr, uc_d, plinth_top + 0.02, w=1.04, h=min(2.12, floor_h - 0.25), frame_mat=frame_mat, door_mat="TimberDarkDE")

    # Horizontal stringcourse + corner quoin accents on street-facing facade
    if detail == "normal" and n_edges == 4 and street_edge in face_by_edge and area >= 100.0 and not is_church:
        fr_s = face_by_edge[street_edge]
        Ls = fr_s["L"]
        if Ls >= 5.0:
            sc_y = plinth_top + floor_h - 0.08
            if sc_y + 0.16 < eave_y - 0.5:
                _emit_face_quad(sc, fr_s, 0.0, Ls, sc_y, sc_y + 0.15, 0.055, "SandstoneTrimDE", uv_scale=0.5)
                q_w = min(0.32, Ls * 0.055)
                for q0 in (0.0, Ls - q_w):
                    _emit_face_quad(sc, fr_s, q0, q0 + q_w, plinth_top + 0.05, eave_y - 0.10, 0.045, "SandstoneTrimDE", uv_scale=0.5)

    # Balconies emission
    if balcony_cfg:
        eid, bay_indices, bay_u = balcony_cfg
        fr_b = face_by_edge[eid]
        for fl in range(1, min(floors, 4)):
            fl_y0 = plinth_top + fl * floor_h
            for b in bay_indices:
                uc = bay_u * (b + 0.5)
                _emit_balcony(sc, fr_b, uc, fl_y0, bay_u, depth=1.02, slab_mat="ConcreteLightDE", rail_mat="GalvSteelDE")

    # Collision box (shrink if touching live asphalt so mapkit verify road_hits == 0)
    try:
        _, m = kbk.oriented_rect_from_poly(fp)
        b_cx, b_cz = float(m["cx"]), float(m["cz"])
        b_L, b_W = float(m["length"]), float(m["width"])
        b_yaw = float(math.degrees(m["yaw_rad"]))
        rad_c = math.radians(b_yaw)
        ca, sa = math.cos(rad_c), math.sin(rad_c)
        reg_box = False
        for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.62, 0.54):
            Ls, Ws = b_L * scale, b_W * scale
            hit_a = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = b_cx + su * Ls * ca - sv * Ws * sa
                    wz = b_cz + su * Ls * sa + sv * Ws * ca
                    if sc.is_asphalt(wx, wz):
                        hit_a = True
                        break
                if hit_a:
                    break
            if not hit_a:
                sc.register_collision_box(
                    f"{block_id}_b{idx:03d}", "building",
                    b_cx, b_cz, Ls, Ws, b_yaw, gmin, h_total, footprint_xz=fp,
                )
                reg_box = True
                break
    except Exception:
        pass

    return {
        "bld": bld, "fp": fp, "cx": cx, "cz": cz, "area": area, "h_total": h_total,
        "gmin": gmin, "plinth_top": plinth_top, "eave_y": eave_y, "floors": floors,
        "floor_h": floor_h, "roof": roof, "roof_h": roof_add, "wall_mat": wall_mat,
        "is_church": is_church, "is_cvjm": is_cvjm, "faces": face_by_edge,
        "main_edge": main_edge, "second_edge": second_edge, "street_edge": street_edge,
        "n_edges": n_edges, "urban": urban_corridor,
    }


# ---------------------------------------------------------------------------
# Hero: Chinoiserie Pagoda on level stone terrace + terraced stairs + gates
# ---------------------------------------------------------------------------

def _add_chinoiserie_pagoda(sc: MapScene, cx: float, cz: float, yaw_deg: float = 18.0, scale: float = 1.0) -> None:
    yaw = math.radians(yaw_deg)
    s = scale
    c, sn = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    # Level terrace podium on ~3m hillside slope: sample ground across 16x16m footprint
    gvals = []
    for ix in range(-8, 9, 2):
        for iz in range(-8, 9, 2):
            wx, wz = l2w(ix * s, iz * s)
            gvals.append(sc.ground_y(wx, wz))
    gmin = min(gvals)
    gmax = max(gvals)
    deck_y = gmax + 0.14
    terr_bot = gmin - 1.45
    r_terr = 8.6 * s

    # Octagonal stone retaining podium from below terrain up to level deck_y
    _add_oct_prism(sc, cx, cz, yaw, r_terr + 0.18, r_terr, terr_bot, deck_y, "stone_wall_de", cap_top=False, uv_scale=0.40)
    # Dressed sandstone horizontal stringcourse bands around the octagonal podium wall
    for band_off, band_h in ((0.34, 0.20), (0.94, 0.18), (1.56, 0.18), (2.18, 0.18), (2.80, 0.20)):
        yb = deck_y - band_off
        if yb - band_h * 0.5 > terr_bot + 0.3:
            _add_oct_prism(sc, cx, cz, yaw, r_terr + 0.245, r_terr + 0.245, yb - band_h * 0.5, yb + band_h * 0.5, "SandstoneTrimDE", cap_top=False, uv_scale=0.45)
            _add_oct_prism(sc, cx, cz, yaw, r_terr + 0.26, r_terr + 0.26, yb + band_h * 0.5, yb + band_h * 0.5 + 0.03, "SandstoneBuffDE", cap_top=True, cap_mat="SandstoneBuffDE", uv_scale=0.45)

    # Cycle 4: recessed blind arches & Chinoiserie lattice panels set between the podium sandstone bands
    # Only decorate sides that actually have exposed podium wall above terrain; 2 bays/side to save verts.
    ang0_ext = yaw + math.pi / 8.0
    r_flat = r_terr * math.cos(math.pi / 8.0)
    for k_f in range(8):
        a0_f = ang0_ext + k_f * math.tau / 8.0
        a1_f = ang0_ext + (k_f + 1) * math.tau / 8.0
        p0fx, p0fz = cx + math.cos(a0_f) * r_terr, cz + math.sin(a0_f) * r_terr
        p1fx, p1fz = cx + math.cos(a1_f) * r_terr, cz + math.sin(a1_f) * r_terr
        fr_p = _face_frame((p0fx, p0fz), (p1fx, p1fz))
        if fr_p is None:
            continue
        fmx, fmz = 0.5 * (p0fx + p1fx), 0.5 * (p0fz + p1fz)
        if (fmx - cx) * fr_p["nx"] + (fmz - cz) * fr_p["nz"] < 0.0:
            fr_p = _face_frame((p1fx, p1fz), (p0fx, p0fz))
        Lf = fr_p["L"]
        a_mid_f = ang0_ext + (k_f + 0.5) * math.tau / 8.0
        gm_in = sc.ground_y(cx + math.cos(a_mid_f) * r_flat, cz + math.sin(a_mid_f) * r_flat)
        gm_out = sc.ground_y(cx + math.cos(a_mid_f) * (r_flat + 1.6), cz + math.sin(a_mid_f) * (r_flat + 1.6))
        g_bot_f = min(gm_in, gm_out)
        exposed = deck_y - g_bot_f
        if exposed < 1.55:
            continue
        tiers_p = []
        if exposed >= 1.65:
            tiers_p.append((deck_y - 1.46, deck_y - 0.44))
        if exposed >= 2.95:
            tiers_p.append((deck_y - 2.70, deck_y - 1.68))
        for ti_p, (py0, py1) in enumerate(tiers_p):
            is_front_p = (k_f == 7)
            bays_p = [0.255, 0.745] if not is_front_p else [0.23, 0.77]
            h_tier = py1 - py0
            for bi_p, bf_p in enumerate(bays_p):
                uc_p = Lf * bf_p
                bw_p = 1.06 if not is_front_p else 1.24
                ua_p, ub_p = uc_p - bw_p * 0.5, uc_p + bw_p * 0.5
                arch_mode = ((k_f + bi_p + ti_p) % 2 == 0)
                # Recessed backing panel (dark timber for lattice bays, shaded sandstone for blind arches)
                back_mat = "TimberDarkDE" if not arch_mode else "SandstoneTrimDE"
                _emit_face_quad(sc, fr_p, ua_p + 0.06, ub_p - 0.06, py0 + 0.07, py1 - 0.07, 0.028, back_mat, uv_scale=0.45)
                # Outer sandstone frame: sill + head + side jambs proud +0.15m
                _emit_face_quad(sc, fr_p, ua_p - 0.04, ub_p + 0.04, py0, py0 + 0.10, 0.15, "SandstoneBuffDE", uv_scale=0.45)
                _emit_face_quad(sc, fr_p, ua_p - 0.04, ub_p + 0.04, py1 - 0.10, py1, 0.15, "SandstoneBuffDE", uv_scale=0.45)
                for (ju0, ju1) in ((ua_p, ua_p + 0.10), (ub_p - 0.10, ub_p)):
                    _emit_face_quad(sc, fr_p, ju0, ju1, py0 + 0.08, py1 - 0.08, 0.15, "SandstoneBuffDE", uv_scale=0.45)
                if arch_mode:
                    # Blind arch: spring line, 3-segment elliptical arch ring, corner spandrels & keystone
                    h_in_p = h_tier - 0.20
                    y_spr = py0 + 0.10 + h_in_p * 0.44
                    y_top_in = py1 - 0.10
                    rx_o = bw_p * 0.5 - 0.10
                    ry_o = min(y_top_in - y_spr, rx_o * 0.92)
                    rx_i = max(0.18, rx_o - 0.12)
                    ry_i = max(0.12, ry_o - 0.12)
                    arc_angs = [math.pi, 0.72 * math.pi, 0.5 * math.pi, 0.28 * math.pi, 0.0]
                    o_pts = [(uc_p + math.cos(a) * rx_o, y_spr + math.sin(a) * ry_o) for a in arc_angs]
                    i_pts = [(uc_p + math.cos(a) * rx_i, y_spr + math.sin(a) * ry_i) for a in arc_angs]
                    for ai in range(len(arc_angs) - 1):
                        q0 = _fpt(fr_p, o_pts[ai][0], o_pts[ai][1], 0.15)
                        q1 = _fpt(fr_p, o_pts[ai + 1][0], o_pts[ai + 1][1], 0.15)
                        q2 = _fpt(fr_p, i_pts[ai + 1][0], i_pts[ai + 1][1], 0.15)
                        q3 = _fpt(fr_p, i_pts[ai][0], i_pts[ai][1], 0.15)
                        _emit_wquad(sc, [q0, q1, q2, q3], "SandstoneBuffDE", out_hint_w=(fr_p["nx"], 0.0, fr_p["nz"]), uv_scale=0.45)
                    # Corner spandrels left/right
                    for sgn_s in (-1.0, 1.0):
                        u_side = ua_p + 0.10 if sgn_s < 0 else ub_p - 0.10
                        u_arch = uc_p + sgn_s * rx_o
                        q0 = _fpt(fr_p, u_side, y_spr, 0.15)
                        q1 = _fpt(fr_p, u_arch, y_spr, 0.15)
                        q2 = _fpt(fr_p, u_arch, min(y_top_in, y_spr + ry_o), 0.15)
                        q3 = _fpt(fr_p, u_side, y_top_in, 0.15)
                        _emit_wquad(sc, [q0, q1, q2, q3], "SandstoneBuffDE", out_hint_w=(fr_p["nx"], 0.0, fr_p["nz"]), uv_scale=0.45)
                    # Keystone at crown + recessed timber cross-lattice in the blind tie
                    _emit_face_quad(sc, fr_p, uc_p - 0.085, uc_p + 0.085, y_top_in - 0.10, y_top_in + 0.02, 0.165, "SandstoneTrimDE", uv_scale=0.45)
                    _emit_face_quad(sc, fr_p, uc_p - 0.028, uc_p + 0.028, py0 + 0.12, y_top_in - 0.09, 0.072, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
                    _emit_face_quad(sc, fr_p, ua_p + 0.14, ub_p - 0.14, 0.5 * (py0 + y_top_in), 0.5 * (py0 + y_top_in) + 0.05, 0.072, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
                else:
                    # Carved Chinoiserie fretwork lattice panel inset inside sandstone frame
                    for vi in range(2):
                        ux_v = ua_p + 0.16 + (ub_p - ua_p - 0.32) * vi
                        _emit_face_quad(sc, fr_p, ux_v - 0.035, ux_v + 0.035, py0 + 0.10, py1 - 0.10, 0.092, "VermilionLacquerDE", uv_scale=0.5)
                    yy_h = py0 + h_tier * 0.50
                    _emit_face_quad(sc, fr_p, ua_p + 0.10, ub_p - 0.10, yy_h - 0.028, yy_h + 0.028, 0.105, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
                    # Small gilded center boss
                    _emit_face_quad(sc, fr_p, uc_p - 0.06, uc_p + 0.06, 0.5 * (py0 + py1) - 0.055, 0.5 * (py0 + py1) + 0.055, 0.115, "ChinoiserieFretGoldDE", uv_scale=0.5)

    # Terrace deck paving & sandstone rim coping
    _add_oct_prism(sc, cx, cz, yaw, r_terr, r_terr, deck_y - 0.02, deck_y + 0.04, "block_warm_de", cap_top=True, cap_mat="block_warm_de", uv_scale=0.42)
    _add_oct_prism(sc, cx, cz, yaw, r_terr + 0.16, r_terr + 0.16, deck_y - 0.14, deck_y + 0.10, "SandstoneTrimDE", cap_top=True, cap_mat="SandstoneTrimDE", uv_scale=0.45)

    # Carved stone balustrade: octagonal stone posts at 8 corners + mid-edge posts + top/mid rails
    # Skip the front (+X local, side k==7) so the staircase enters cleanly.
    r_bal = r_terr - 0.08
    bal_pts = []
    for k in range(8):
        a_c = yaw + math.pi / 8.0 + k * math.tau / 8.0
        bal_pts.append((cx + math.cos(a_c) * r_bal, cz + math.sin(a_c) * r_bal))
    for k in range(8):
        p0, p1 = bal_pts[k], bal_pts[(k + 1) % 8]
        mx_p, mz_p = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        is_front_side = (k == 7)
        post_positions = [p0] if is_front_side else [p0, (mx_p, mz_p)]
        for pi_, (px_p, pz_p) in enumerate(post_positions):
            _add_box_local_rot(sc, px_p, deck_y + 0.48, pz_p, 0.34, 1.12, 0.34, yaw, "SandstoneTrimDE", uv_scale=0.45)
            _add_box_local_rot(sc, px_p, deck_y + 1.08, pz_p, 0.46, 0.12, 0.46, yaw, "SandstoneBuffDE", uv_scale=0.45)
            _add_box_local_rot(sc, px_p, deck_y + 1.20, pz_p, 0.26, 0.16, 0.26, yaw, "SandstoneTrimDE", uv_scale=0.45)
            # Cycle 7/10: carved stone balustrade lanterns seated on every accessible corner + mid post (full upper-terrace ring)
            if (pi_ == 0 and k != 7) or (pi_ == 1 and k in (0, 1, 2, 3, 4, 5, 6)):
                _add_box_local_rot(sc, px_p, deck_y + 1.42, pz_p, 0.24, 0.28, 0.24, yaw, "LanternGlowDE", skip_bottom=True)
                _add_box_local_rot(sc, px_p, deck_y + 1.62, pz_p, 0.42, 0.08, 0.42, yaw, "ImperialRoofTileDE", skip_bottom=True)
                _add_box_local_rot(sc, px_p, deck_y + 1.73, pz_p, 0.16, 0.14, 0.16, yaw, "GoldFinialDE", skip_bottom=True)
        if not is_front_side:
            seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            dx_s, dz_s = (p1[0] - p0[0]) / seg_len, (p1[1] - p0[1]) / seg_len
            yaw_s = math.atan2(-dz_s, dx_s)
            for r_y, r_h, r_w in ((deck_y + 0.90, 0.14, 0.20), (deck_y + 0.44, 0.10, 0.15)):
                _add_box_local_rot(sc, mx_p, r_y, mz_p, seg_len - 0.10, r_h, r_w, yaw_s, "SandstoneTrimDE", uv_scale=0.45)
            for bf in (0.25, 0.50, 0.75):
                bx_b = p0[0] + (p1[0] - p0[0]) * bf
                bz_b = p0[1] + (p1[1] - p0[1]) * bf
                _add_box_local_rot(sc, bx_b, deck_y + 0.66, bz_b, 0.13, 0.46, 0.13, yaw_s, "SandstoneBuffDE", uv_scale=0.45)

    # Downhill stone staircase on local +X side (east/southeast toward camera)
    step_w = 3.2 * s
    # Deck octagon flat at +X is at r_terr*cos(pi/8) ~= 7.95m; start steps flush with deck edge
    x_start = r_terr * 0.925 + 0.02
    step_run = 0.56 * s
    last_k = -1

    def _stair_top(d_l):
        return deck_y - 0.175 * ((d_l - x_start) / max(0.1, step_run) + 1.0)

    for k in range(48):
        dist_l = x_start + k * step_run
        wx, wz = l2w(dist_l, 0.0)
        gy_k = sc.ground_y(wx, wz)
        top_k = deck_y - 0.175 * (k + 1)
        if top_k < gy_k + 0.13:
            break
        bot_k = gy_k - 0.65
        _add_box_local_rot(sc, wx, 0.5 * (bot_k + top_k), wz, step_run + 0.12, top_k - bot_k, step_w, yaw, "SandstoneTrimDE" if k % 2 == 0 else "SandstoneBuffDE", uv_scale=0.45)
        last_k = k
    # Stair cheek walls (stone balustrades following the stair slope) + carved newel posts
    if last_k >= 2:
        stair_end_d = x_start + last_k * step_run
        for side_lz in (-step_w * 0.5 - 0.20, step_w * 0.5 + 0.20):
            n_seg = max(2, int(math.ceil((stair_end_d - x_start) / 3.2)))
            seg_span = max(1.0, (stair_end_d - x_start) / n_seg)
            for si in range(n_seg):
                d0 = x_start + si * seg_span
                d1 = x_start + (si + 1) * seg_span
                wx0, wz0 = l2w(d0, side_lz)
                wx1, wz1 = l2w(d1, side_lz)
                g0 = sc.ground_y(wx0, wz0)
                g1 = sc.ground_y(wx1, wz1)
                t0 = max(g0 + 0.74, _stair_top(d0) + 0.78)
                t1 = max(g1 + 0.74, _stair_top(d1) + 0.78)
                if si == 0:
                    t0 = deck_y + 1.02
                yb = min(g0, g1) - 0.72
                yaw_s = math.atan2(-(wz1 - wz0), wx1 - wx0)
                seg_len = math.hypot(wx1 - wx0, wz1 - wz0)
                t_mid = 0.5 * (t0 + t1)
                _add_box_local_rot(sc, 0.5 * (wx0 + wx1), 0.5 * (yb + t_mid), 0.5 * (wz0 + wz1), seg_len + 0.12, t_mid - yb, 0.36, yaw_s, "stone_wall_de", uv_scale=0.4)
                _add_box_local_rot(sc, 0.5 * (wx0 + wx1), t_mid + 0.06, 0.5 * (wz0 + wz1), seg_len + 0.18, 0.13, 0.46, yaw_s, "SandstoneTrimDE", uv_scale=0.45)
                # Cycle 5: intermediate carved stone stair-cheek garden lanterns seated on the cheek walls
                if 0 < si < n_seg - 1 and (si % 2 == 1 or si == 2):
                    lx_m, lz_m = 0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.05, lz_m, 0.42, 0.22, 0.42, yaw_s, "SandstoneTrimDE", skip_bottom=True)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.31, lz_m, 0.22, 0.30, 0.22, yaw_s, "SandstoneBuffDE", skip_bottom=True)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.49, lz_m, 0.42, 0.06, 0.42, yaw_s, "SandstoneTrimDE", skip_bottom=True)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.65, lz_m, 0.28, 0.28, 0.28, yaw_s, "LanternGlowDE", skip_bottom=True)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.83, lz_m, 0.44, 0.07, 0.44, yaw_s, "ImperialRoofTileDE", skip_bottom=True)
                    _add_box_local_rot(sc, lx_m, t_mid + 0.91, lz_m, 0.13, 0.13, 0.13, yaw_s, "GoldFinialDE", skip_bottom=True)
            # Top & bottom newel posts on each cheek
            for d_end, is_top in ((x_start - 0.15, True), (stair_end_d + 0.25, False)):
                wx_n, wz_n = l2w(d_end, side_lz)
                gy_n = sc.ground_y(wx_n, wz_n)
                top_n = (deck_y + 1.05) if is_top else (gy_n + 1.05)
                bot_n = min(gy_n, deck_y) - 0.75
                _add_box_local_rot(sc, wx_n, 0.5 * (bot_n + top_n - 0.12), wz_n, 0.46, (top_n - 0.12) - bot_n, 0.46, yaw, "SandstoneTrimDE", uv_scale=0.45)
                _add_box_local_rot(sc, wx_n, top_n + 0.02, wz_n, 0.58, 0.14, 0.58, yaw, "SandstoneBuffDE", uv_scale=0.45)
                if is_top:
                    _add_box_local_rot(sc, wx_n, top_n + 0.32, wz_n, 0.32, 0.44, 0.32, yaw, "LanternGlowDE", uv_scale=0.5)
                    _add_box_local_rot(sc, wx_n, top_n + 0.65, wz_n, 0.66, 0.12, 0.66, yaw, "ImperialRoofTileDE", uv_scale=0.5)
                    _add_box_local_rot(sc, wx_n, top_n + 0.78, wz_n, 0.24, 0.14, 0.24, yaw, "GoldFinialDE", uv_scale=0.5)

    # Pagoda base plinth on the level deck
    gy = deck_y + 0.05
    _add_oct_prism(sc, cx, cz, yaw, 6.2 * s, 6.05 * s, gy, gy + 0.42, "SandstoneTrimDE", cap_top=True, cap_mat="ConcreteLightDE", uv_scale=0.45)

    # 8 vermilion colonnade columns on radius 5.3m (grounded on podium via deck)
    ang0 = yaw + math.pi / 8.0
    for k in range(8):
        a = ang0 + k * math.tau / 8.0
        px = cx + math.cos(a) * 5.25 * s
        pz = cz + math.sin(a) * 5.25 * s
        _add_box_local_rot(sc, px, gy + 0.21, pz, 0.46 * s, 0.42, 0.46 * s, a, "SandstoneTrimDE", skip_bottom=True)
        _add_box_local_rot(sc, px, gy + 1.95 * s, pz, 0.28 * s, 3.15 * s, 0.28 * s, a, "VermilionLacquerDE", skip_bottom=True, skip_top=True)

    # Lower core octagonal pavilion walls (radius 3.95m) with THA7 windows / vermilion lattice panels
    _add_oct_prism(sc, cx, cz, yaw, 3.95 * s, 3.95 * s, gy + 0.42, gy + 3.72, "plaster_warm_de", cap_top=False, uv_scale=0.42)
    # Add 8 facade bay decorations (glass, frames, doors) around the octagonal core
    for k in range(8):
        a0 = ang0 + k * math.tau / 8.0
        a1 = ang0 + (k + 1) * math.tau / 8.0
        p0x, p0z = cx + math.cos(a0) * 3.95 * s, cz + math.sin(a0) * 3.95 * s
        p1x, p1z = cx + math.cos(a1) * 3.95 * s, cz + math.sin(a1) * 3.95 * s
        fr = _face_frame((p0x, p0z), (p1x, p1z))
        if fr is None:
            continue
        L = fr["L"]
        u0, u1 = L * 0.20, L * 0.80
        is_front = (k in (7, 0, 1, 2))
        # Vermilion door/window frame
        _emit_face_quad(sc, fr, u0 - 0.10, u1 + 0.10, gy + 0.52, gy + 3.56, 0.045, "VermilionLacquerDE", uv_scale=0.5)
        if is_front:
            _emit_face_quad(sc, fr, u0, u1, gy + 0.62, gy + 2.62, 0.075, "TimberDarkDE", uv_scale=0.5)
            # Lattice crossbars
            um = 0.5 * (u0 + u1)
            _emit_face_quad(sc, fr, um - 0.04, um + 0.04, gy + 0.62, gy + 2.62, 0.095, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, u0, u1, gy + 1.55, gy + 1.66, 0.095, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, u0 + 0.16, u1 - 0.16, gy + 2.76, gy + 3.42, 0.075, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
        else:
            _emit_face_quad(sc, fr, u0 + 0.10, u1 - 0.10, gy + 1.32, gy + 2.90, 0.060, "ChinoiserieGlazeWarmDE", uv_rect=(0.03, 0.03, 0.97, 0.97))
            _emit_face_quad(sc, fr, u0 + 0.22, u1 - 0.22, gy + 1.48, gy + 2.76, 0.075, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
            _emit_face_quad(sc, fr, 0.5 * L - 0.032, 0.5 * L + 0.032, gy + 1.32, gy + 2.90, 0.088, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, u0 + 0.14, u1 - 0.14, gy + 2.08, gy + 2.14, 0.088, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, 0.5 * L - 0.055, 0.5 * L + 0.055, gy + 2.46, gy + 2.58, 0.095, "ChinoiserieFretGoldDE", uv_scale=0.5)

    # Red ring beam around lower colonnade
    _add_oct_prism(sc, cx, cz, yaw, 5.72 * s, 5.72 * s, gy + 3.66, gy + 3.92, "VermilionLacquerDE", cap_top=False, uv_scale=0.5)

    # Lower sweeping octagonal roof
    _add_oct_roof_tier(sc, cx, cz, yaw, 7.35 * s, 4.75 * s, 2.85 * s, gy + 3.92, 1.08 * s, 1.78 * s, "ImperialRoofTileDE", "VermilionLacquerDE")

    # Upper tier core (radius 2.65m)
    _add_oct_prism(sc, cx, cz, yaw, 2.65 * s, 2.65 * s, gy + 5.20 * s, gy + 7.55 * s, "plaster_warm_de", cap_top=False, uv_scale=0.42)
    for k in range(8):
        a = ang0 + k * math.tau / 8.0
        px = cx + math.cos(a) * 2.82 * s
        pz = cz + math.sin(a) * 2.82 * s
        _add_box_local_rot(sc, px, gy + 6.35 * s, pz, 0.21 * s, 2.30 * s, 0.21 * s, a, "VermilionLacquerDE", skip_bottom=True, skip_top=True)
        # Cycle 5: warm glazed fretwork window panels on all 8 faces of the upper pagoda drum
        a_mid = ang0 + (k + 0.5) * math.tau / 8.0
        p0m = (cx + math.cos(ang0 + k * math.tau / 8.0) * 2.65 * s, cz + math.sin(ang0 + k * math.tau / 8.0) * 2.65 * s)
        p1m = (cx + math.cos(ang0 + (k + 1) * math.tau / 8.0) * 2.65 * s, cz + math.sin(ang0 + (k + 1) * math.tau / 8.0) * 2.65 * s)
        fr_u = _face_frame(p0m, p1m)
        if fr_u is not None:
            Lu = fr_u["L"]
            _emit_face_quad(sc, fr_u, Lu * 0.20, Lu * 0.80, gy + 5.74 * s, gy + 7.22 * s, 0.045, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr_u, Lu * 0.25, Lu * 0.75, gy + 5.94 * s, gy + 7.04 * s, 0.065, "ChinoiserieGlazeWarmDE", uv_rect=(0.03, 0.03, 0.97, 0.97))
            _emit_face_quad(sc, fr_u, Lu * 0.50 - 0.030, Lu * 0.50 + 0.030, gy + 5.94 * s, gy + 7.04 * s, 0.080, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr_u, Lu * 0.25, Lu * 0.75, gy + 6.45 * s, gy + 6.50 * s, 0.078, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
            _emit_face_quad(sc, fr_u, Lu * 0.47, Lu * 0.53, gy + 6.77 * s, gy + 7.01 * s, 0.086, "ChinoiserieFretGoldDE", uv_scale=0.5)

    # Upper sweeping octagonal roof
    _add_oct_roof_tier(sc, cx, cz, yaw, 4.55 * s, 2.75 * s, 1.35 * s, gy + 7.58 * s, 1.05 * s, 1.95 * s, "ImperialRoofTileDE", "VermilionLacquerDE")

    # Golden finial spire: central mast extends from inside upper core (for structural grounding chain) through roof to apex
    lx, ly, lz = sc.to_local(cx, gy + 6.90 * s, cz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 5.35 * s, 0.085 * s, "GoldFinialDE", segs=8, cap_top=True)
    for gy_off, r_ring in ((9.78, 0.28), (10.22, 0.22), (10.66, 0.16)):
        lxr, lyr, lzr = sc.to_local(cx, gy + gy_off * s, cz)
        sc.mesh.add_cylinder_world(lxr, lyr, lzr, lzr + 0.16 * s, r_ring * s, "GoldFinialDE", segs=8, cap_top=True)
    # Decorative gold orb below spire tip
    lx_o, ly_o, lz_o = sc.to_local(cx, gy + 11.75 * s, cz)
    sc.mesh.add_cylinder_world(lx_o, ly_o, lz_o, lz_o + 0.42 * s, 0.20 * s, "GoldFinialDE", segs=8, cap_top=True)

    # 4 Terrace corner stone lanterns (bases embedded into deck podium)
    for lx_c, lz_c in ((-5.4, -5.4), (5.4, -5.4), (5.4, 5.4), (-5.4, 5.4)):
        wx, wz = l2w(lx_c * s, lz_c * s)
        _add_box_local_rot(sc, wx, deck_y + 0.55, wz, 0.52 * s, 1.10, 0.52 * s, yaw, "SandstoneTrimDE")
        _add_box_local_rot(sc, wx, deck_y + 1.32, wz, 0.42 * s, 0.48 * s, 0.42 * s, yaw, "LanternGlowDE")
        _add_box_local_rot(sc, wx, deck_y + 1.66, wz, 0.74 * s, 0.14 * s, 0.74 * s, yaw, "ImperialRoofTileDE")
        _add_box_local_rot(sc, wx, deck_y + 1.78, wz, 0.28 * s, 0.16 * s, 0.28 * s, yaw, "GoldFinialDE")

    # Cycle 11: 4 carved stone Chinoiserie incense burners (three-legged stone tripod with pierced lid & gold finial)
    # seated on the upper terrace deck at the 4 cardinal-diagonal quadrants (r=7.15m, between colonnade & balustrade)
    for k_q in (1, 3, 5, 7):
        a_q = ang0 + k_q * math.tau / 8.0
        qx = cx + math.cos(a_q) * 6.95 * s
        qz = cz + math.sin(a_q) * 6.95 * s
        y_d = deck_y + 0.04
        # Three carved stone legs + base plinth
        for lk in range(3):
            la = k_q * 1.1 + lk * math.tau / 3.0
            lx_l = qx + math.cos(la) * 0.30 * s
            lz_l = qz + math.sin(la) * 0.30 * s
            _add_box_local_rot(sc, lx_l, y_d + 0.22, lz_l, 0.14 * s, 0.44, 0.14 * s, la, "SandstoneTrimDE", skip_bottom=True)
        # Tripod bowl (octagonal prism) + rim
        _add_oct_prism(sc, qx, qz, a_q, 0.36 * s, 0.44 * s, y_d + 0.38, y_d + 0.72, "SandstoneBuffDE", cap_top=False, uv_scale=0.5)
        _add_oct_prism(sc, qx, qz, a_q, 0.50 * s, 0.50 * s, y_d + 0.72, y_d + 0.80, "SandstoneTrimDE", cap_top=True, cap_mat="SandstoneTrimDE", uv_scale=0.5)
        # Pierced vermilion/stone lid + glowing ember vents + gold lotus finial
        _add_oct_prism(sc, qx, qz, a_q, 0.42 * s, 0.16 * s, y_d + 0.80, y_d + 1.18, "ImperialRoofTileDE", cap_top=True, cap_mat="ImperialRoofTileDE", uv_scale=0.5)
        _add_box_local_rot(sc, qx, y_d + 0.62, qz, 0.30 * s, 0.14, 0.30 * s, a_q, "LanternGlowDE", skip_bottom=True)
        _add_box_local_rot(sc, qx, y_d + 1.28, qz, 0.18 * s, 0.16, 0.18 * s, a_q, "GoldFinialDE", skip_bottom=True)

    # Collision boxes: terrace podium + pagoda core
    sc.register_collision_box("ks066_mulang_pagoda_terrace", "building", cx, cz, 15.5 * s, 15.5 * s, yaw_deg, terr_bot, deck_y - terr_bot)
    sc.register_collision_box("ks066_mulang_pagoda", "building", cx, cz, 11.4 * s, 11.4 * s, yaw_deg, deck_y, 12.8 * s)


def _add_chinoiserie_gate(sc: MapScene, cx: float, cz: float, yaw_deg: float = 42.0, scale: float = 1.0, triple: bool = True) -> None:
    yaw = math.radians(yaw_deg)
    s = scale
    c, sn = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    cols_x = (-3.2 * s, -1.15 * s, 1.15 * s, 3.2 * s) if triple else (-2.5 * s, 2.5 * s)
    gvals = []
    for lx in cols_x:
        for lz in (-0.55 * s, 0.55 * s):
            wx, wz = l2w(lx, lz)
            gvals.append(sc.ground_y(wx, wz))
    gmin = min(gvals)
    gmax = max(gvals)
    gy = gmax + 0.06
    y_bot = gmin - 1.35

    # Stone footing curb across gate threshold (buried to gmin)
    _add_box_local_rot(sc, cx, 0.5 * (y_bot + gy + 0.14), cz, (7.6 if triple else 6.0) * s, (gy + 0.14 - y_bot), 1.10 * s, yaw, "stone_wall_de", uv_scale=0.4)

    # Vermilion columns + stone bases
    for i_c, lx in enumerate(cols_x):
        wx, wz = l2w(lx, 0.0)
        is_outer = (i_c in (0, len(cols_x) - 1)) if triple else False
        top_y = gy + (3.10 if is_outer else 3.75) * s
        _add_box_local_rot(sc, wx, gy + 0.22, wz, 0.54 * s, 0.44, 0.54 * s, yaw, "SandstoneTrimDE", skip_bottom=True)
        _add_box_local_rot(sc, wx, 0.5 * (gy + 0.35 + top_y), wz, 0.32 * s, top_y - gy - 0.35, 0.32 * s, yaw, "VermilionLacquerDE", skip_bottom=True)

    # Main horizontal beams & frieze plaque
    beam_y1 = gy + 3.18 * s
    _add_box_local_rot(sc, cx, beam_y1, cz, (8.0 if triple else 6.4) * s, 0.30 * s, 0.36 * s, yaw, "VermilionLacquerDE")
    _add_box_local_rot(sc, cx, beam_y1 + 0.36 * s, cz, (7.0 if triple else 5.6) * s, 0.22 * s, 0.30 * s, yaw, "VermilionLacquerDE")
    # Golden central plaque
    _add_box_local_rot(sc, cx, beam_y1 + 0.18 * s, cz, 1.15 * s, 0.46 * s, 0.14 * s, yaw, "GoldFinialDE")

    # Roof tiers: center main roof + 2 side roofs
    _add_box_local_rot(sc, cx, beam_y1 + 0.72 * s, cz, 5.2 * s, 0.22 * s, 1.28 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, beam_y1 + 1.02 * s, cz, 3.5 * s, 0.22 * s, 0.86 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, beam_y1 + 1.28 * s, cz, 1.9 * s, 0.18 * s, 0.44 * s, yaw, "ImperialRoofTileDE")
    # Cycle 9: ornate hanging vermilion/gold lanterns under the side gate bays
    for lx_l in ((-2.05 * s, 2.05 * s) if triple else (-1.55 * s, 1.55 * s)):
        wx_l, wz_l = l2w(lx_l, 0.0)
        y_top_l = gy + 2.86 * s
        _add_box_local_rot(sc, wx_l, y_top_l, wz_l, 0.035 * s, 0.26 * s, 0.035 * s, yaw, "DarkMetalFrameDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_l, y_top_l - 0.22 * s, wz_l, 0.34 * s, 0.07 * s, 0.34 * s, yaw, "GoldFinialDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_l, y_top_l - 0.42 * s, wz_l, 0.26 * s, 0.34 * s, 0.26 * s, yaw, "LanternGlowDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_l, y_top_l - 0.62 * s, wz_l, 0.30 * s, 0.07 * s, 0.30 * s, yaw, "VermilionLacquerDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_l, y_top_l - 0.74 * s, wz_l, 0.06 * s, 0.18 * s, 0.06 * s, yaw, "GoldFinialDE", skip_bottom=True)
    if triple:
        for sgn in (-1.0, 1.0):
            wx_s, wz_s = l2w(sgn * 2.85 * s, 0.0)
            _add_box_local_rot(sc, wx_s, beam_y1 + 0.50 * s, wz_s, 2.35 * s, 0.22 * s, 1.02 * s, yaw, "ImperialRoofTileDE")
            _add_box_local_rot(sc, wx_s, beam_y1 + 0.74 * s, wz_s, 1.4 * s, 0.16 * s, 0.56 * s, yaw, "ImperialRoofTileDE")
            # Upturned gold eave tips
            for lz_tip in (-0.52 * s, 0.52 * s):
                wx_t, wz_t = l2w(sgn * 4.15 * s, lz_tip)
                _add_box_local_rot(sc, wx_t, beam_y1 + 0.68 * s, wz_t, 0.36 * s, 0.16 * s, 0.22 * s, yaw, "GoldFinialDE")
    # Gold ridge finials
    for lx_f in (-1.3 * s, 1.3 * s):
        wx_f, wz_f = l2w(lx_f, 0.0)
        _add_box_local_rot(sc, wx_f, beam_y1 + 1.32 * s, wz_f, 0.36 * s, 0.18 * s, 0.22 * s, yaw, "GoldFinialDE")
    # Hanging lantern glows
    for lx_g in ((-1.15 * s, 1.15 * s) if triple else (0.0,)):
        wx_g, wz_g = l2w(lx_g, 0.0)
        _add_box_local_rot(sc, wx_g, beam_y1 - 0.52 * s, wz_g, 0.34 * s, 0.48 * s, 0.34 * s, yaw, "LanternGlowDE")


def _add_chinoiserie_fence(sc: MapScene, pts_xz, height: float = 1.35, post_spacing: float = 2.35) -> None:
    """Ornamental Chinoiserie red/dark-wood garden fence following terrain on stone plinths."""
    if len(pts_xz) < 2:
        return
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg_len < 0.4:
            continue
        dx, dz = b[0] - a[0], b[1] - a[1]
        ux, uz = dx / seg_len, dz / seg_len
        yaw_s = math.atan2(-dz, dx)
        n_bays = max(1, int(round(seg_len / post_spacing)))
        for k in range(n_bays):
            t0, t1 = k / float(n_bays), (k + 1) / float(n_bays)
            x0, z0 = a[0] + dx * t0, a[1] + dz * t0
            x1, z1 = a[0] + dx * t1, a[1] + dz * t1
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            g0, g1 = sc.ground_y(x0, z0), sc.ground_y(x1, z1)
            gm = sc.ground_y(mx, mz)
            # Skip bay if touching live asphalt
            if sc.is_asphalt(mx, mz) or sc.is_asphalt(x0, z0) or sc.is_asphalt(x1, z1):
                continue
            # Low dressed stone plinth wall under fence
            plinth_top = gm + 0.30
            plinth_bot = min(g0, g1, gm) - 0.65
            _add_box_local_rot(sc, mx, 0.5 * (plinth_bot + plinth_top), mz,
                               seg_len * (1.0 / n_bays) + 0.16, plinth_top - plinth_bot, 0.28, yaw_s,
                               "stone_wall_de", uv_scale=0.45)
            _add_box_local_rot(sc, mx, plinth_top + 0.05, mz,
                               seg_len * (1.0 / n_bays) + 0.22, 0.10, 0.36, yaw_s,
                               "SandstoneTrimDE", uv_scale=0.45)
            # Timber base rail and top rail (following bay midpoint terrain)
            for rail_dy, rail_h, rail_w in ((0.56, 0.11, 0.11), (height - 0.14, 0.14, 0.14)):
                _add_box_local_rot(sc, mx, plinth_top + rail_dy, mz,
                                   seg_len * (1.0 / n_bays), rail_h, rail_w, yaw_s,
                                   "TimberDarkDE", uv_scale=0.5)
            # Vermilion ornamental vertical slats (2-face pickets: 8 verts each, alternating heights)
            n_slats = max(2, int(round(seg_len / n_bays / 0.52)))
            snx, snz = -dz / seg_len, dx / seg_len
            for si in range(n_slats):
                tf = (si + 0.5) / n_slats
                sx_s, sz_s = x0 + (x1 - x0) * tf, z0 + (z1 - z0) * tf
                gs = sc.ground_y(sx_s, sz_s)
                ptop = gs + 0.30 + height - (0.08 if si % 2 == 0 else 0.22)
                pbot = plinth_top if gs < plinth_top else gs + 0.26
                sh = max(0.25, ptop - pbot)
                yc_s = pbot + sh * 0.5
                hw_s = 0.042
                for sgn_f in (-1.0, 1.0):
                    ox = snx * 0.034 * sgn_f
                    oz = snz * 0.034 * sgn_f
                    p_a = (sx_s - ux * hw_s + ox, pbot, sz_s - uz * hw_s + oz)
                    p_b = (sx_s + ux * hw_s + ox, pbot, sz_s + uz * hw_s + oz)
                    p_c = (sx_s + ux * hw_s + ox, ptop, sz_s + uz * hw_s + oz)
                    p_d = (sx_s - ux * hw_s + ox, ptop, sz_s - uz * hw_s + oz)
                    _emit_wquad(sc, [p_a, p_b, p_c, p_d], "VermilionLacquerDE", out_hint_w=(snx * sgn_f, 0.0, snz * sgn_f), uv_scale=0.5)
            # Posts at bay start (end post handled by next bay or final)
            if k == 0 or n_bays == 1:
                post_h = height + 0.38
                _add_box_local_rot(sc, x0, g0 - 0.45 + post_h * 0.5, z0, 0.20, post_h, 0.20, yaw_s,
                                   "TimberDarkDE", uv_scale=0.5)
                _add_box_local_rot(sc, x0, g0 - 0.45 + post_h + 0.10, z0, 0.28, 0.14, 0.28, yaw_s,
                                   "ImperialRoofTileDE", uv_scale=0.5)
                _add_box_local_rot(sc, x0, g0 - 0.45 + post_h + 0.22, z0, 0.12, 0.12, 0.12, yaw_s,
                                   "GoldFinialDE", uv_scale=0.5)
        # Terminal post at segment end
        ge = sc.ground_y(b[0], b[1])
        post_h = height + 0.38
        _add_box_local_rot(sc, b[0], ge - 0.45 + post_h * 0.5, b[1], 0.20, post_h, 0.20, yaw_s,
                           "TimberDarkDE", uv_scale=0.5)
        _add_box_local_rot(sc, b[0], ge - 0.45 + post_h + 0.10, b[1], 0.28, 0.14, 0.28, yaw_s,
                           "ImperialRoofTileDE", uv_scale=0.5)
        _add_box_local_rot(sc, b[0], ge - 0.45 + post_h + 0.22, b[1], 0.12, 0.12, 0.12, yaw_s,
                           "GoldFinialDE", uv_scale=0.5)


def _add_stone_garden_lantern(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, scale: float = 1.0) -> None:
    """Carved stone Asian garden lantern grounded into terrain."""
    gy = sc.ground_y(wx, wz)
    yaw = math.radians(yaw_deg)
    s = scale
    # Wide buried base + pedestal
    _add_box_local_rot(sc, wx, gy - 0.25 + 0.36 * s, wz, 0.62 * s, 0.72 * s, 0.62 * s, yaw, "SandstoneTrimDE", uv_scale=0.45)
    _add_box_local_rot(sc, wx, gy + 0.62 * s, wz, 0.32 * s, 0.85 * s, 0.32 * s, yaw, "SandstoneBuffDE", uv_scale=0.45)
    _add_box_local_rot(sc, wx, gy + 1.07 * s, wz, 0.56 * s, 0.14 * s, 0.56 * s, yaw, "SandstoneTrimDE", uv_scale=0.45)
    # Lantern light chamber (glowing box with stone corner ribs)
    _add_box_local_rot(sc, wx, gy + 1.38 * s, wz, 0.40 * s, 0.48 * s, 0.40 * s, yaw, "LanternGlowDE", uv_scale=0.5)
    for sx_ in (-0.20, 0.20):
        for sz_ in (-0.20, 0.20):
            c_, s_ = math.cos(yaw), math.sin(yaw)
            px = wx + (sx_ * c_ + sz_ * s_) * s
            pz = wz + (-sx_ * s_ + sz_ * c_) * s
            _add_box_local_rot(sc, px, gy + 1.38 * s, pz, 0.08 * s, 0.50 * s, 0.08 * s, yaw, "SandstoneTrimDE", uv_scale=0.45)
    # Sweeping stone cap roof + finial
    _add_box_local_rot(sc, wx, gy + 1.68 * s, wz, 0.72 * s, 0.12 * s, 0.72 * s, yaw, "ImperialRoofTileDE", uv_scale=0.5)
    _add_box_local_rot(sc, wx, gy + 1.80 * s, wz, 0.48 * s, 0.12 * s, 0.48 * s, yaw, "ImperialRoofTileDE", uv_scale=0.5)
    _add_box_local_rot(sc, wx, gy + 1.94 * s, wz, 0.20 * s, 0.18 * s, 0.20 * s, yaw, "GoldFinialDE", uv_scale=0.5)


def _add_tea_pavilion(sc: MapScene, cx: float, cz: float, yaw_deg: float = 20.0, scale: float = 1.0, name: str = "tea") -> None:
    """Chinoiserie tea pavilion / garden kiosk with stone plinth, posts, glazed bays, sweeping roof."""
    yaw = math.radians(yaw_deg)
    s = scale
    c, sn = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    hw, hd = 2.55 * s, 2.25 * s
    gvals = []
    for ix in (-hw, 0.0, hw):
        for iz in (-hd, 0.0, hd):
            wx, wz = l2w(ix, iz)
            gvals.append(sc.ground_y(wx, wz))
    gmin, gmax = min(gvals), max(gvals)
    deck_y = gmax + 0.18
    bot_y = gmin - 1.25
    # Stone plinth foundation + dressed cap
    _add_box_local_rot(sc, cx, 0.5 * (bot_y + deck_y), cz, hw * 2 + 0.64, deck_y - bot_y, hd * 2 + 0.64, yaw, "stone_wall_de", uv_scale=0.42)
    _add_box_local_rot(sc, cx, deck_y + 0.07, cz, hw * 2 + 0.86, 0.14, hd * 2 + 0.86, yaw, "SandstoneTrimDE", uv_scale=0.45)
    # Front entry steps on local +X side
    step_x = hw + 0.65
    for k in range(3):
        g_st = sc.ground_y(*l2w(step_x + k * 0.35, 0.0))
        top_st = deck_y - 0.16 * k
        if top_st <= g_st + 0.08:
            break
        wx_s, wz_s = l2w(step_x + k * 0.35, 0.0)
        _add_box_local_rot(sc, wx_s, 0.5 * (g_st - 0.45 + top_st), wz_s, 0.62, top_st - (g_st - 0.45), 1.75 * s, yaw, "SandstoneBuffDE", uv_scale=0.45)
    # 4 corner + 4 mid posts (vermilion) on stone bases
    post_xs = (-hw + 0.18, 0.0, hw - 0.18)
    post_zs = (-hd + 0.18, hd - 0.18)
    post_top = deck_y + 3.05 * s
    for px_l in post_xs:
        for pz_l in post_zs:
            if px_l == 0.0 and not (pz_l in post_zs):
                continue
            wx_p, wz_p = l2w(px_l, pz_l)
            _add_box_local_rot(sc, wx_p, deck_y + 0.21, wz_p, 0.38 * s, 0.42, 0.38 * s, yaw, "SandstoneTrimDE", skip_bottom=True)
            _add_box_local_rot(sc, wx_p, 0.5 * (deck_y + 0.40 + post_top), wz_p, 0.22 * s, post_top - deck_y - 0.40, 0.22 * s, yaw, "VermilionLacquerDE", skip_bottom=True)
    # Low timber/plaster dado walls around perimeter with recessed THA7 lattice windows above
    sides = [
        (l2w(-hw + 0.02, -hd + 0.02), l2w(hw - 0.02, -hd + 0.02)),
        (l2w(hw - 0.02, -hd + 0.02), l2w(hw - 0.02, hd - 0.02)),
        (l2w(hw - 0.02, hd - 0.02), l2w(-hw + 0.02, hd - 0.02)),
        (l2w(-hw + 0.02, hd - 0.02), l2w(-hw + 0.02, -hd + 0.02)),
    ]
    for si, (p0, p1) in enumerate(sides):
        fr = _face_frame(p0, p1)
        if fr is None:
            continue
        L = fr["L"]
        # Ensure normal points outward from pavilion center
        mx_l = 0.5 * (p0[0] + p1[0])
        mz_l = 0.5 * (p0[1] + p1[1])
        if (mx_l - cx) * fr["nx"] + (mz_l - cz) * fr["nz"] < 0:
            # flip frame direction by swapping p0/p1
            fr = _face_frame(p1, p0)
            L = fr["L"]
        # Dado wall (warm plaster + vermilion dado rail + carved wood lower lattice panel)
        _emit_face_quad(sc, fr, 0.0, L, deck_y + 0.05, deck_y + 0.92 * s, 0.0, "plaster_warm_de", uv_scale=0.45)
        _emit_face_quad(sc, fr, 0.0, L, deck_y + 0.90 * s, deck_y + 1.00 * s, 0.05, "VermilionLacquerDE", uv_scale=0.5)
        # Recessed glazed/lattice band: warm glazed Chinoiserie pane + crisp vermilion/wood Chinese fretwork
        is_door_side = (si == 1)
        y_win0, y_win1 = deck_y + 1.00 * s, deck_y + 2.62 * s
        if is_door_side:
            # Entrance doorway (timber doors) centered with flanking fretwork glazed windows
            du0, du1 = L * 0.34, L * 0.66
            for (ga, gb) in ((0.0, du0 - 0.08), (du1 + 0.08, L)):
                _emit_face_quad(sc, fr, ga, gb, y_win0, y_win1, 0.03, "ChinoiserieGlazeWarmDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
                # Fretwork mullions & transoms on flanking windows
                nfm = 2
                for mi in range(1, nfm):
                    um = ga + (gb - ga) * mi / float(nfm)
                    _emit_face_quad(sc, fr, um - 0.034, um + 0.034, y_win0, y_win1, 0.06, "VermilionLacquerDE", uv_scale=0.5)
                for ty_f in (0.36, 0.68):
                    yt_f = y_win0 + (y_win1 - y_win0) * ty_f
                    _emit_face_quad(sc, fr, ga, gb, yt_f - 0.028, yt_f + 0.028, 0.062, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
                # Gilded corners on fretwork window
                for (cu, cy) in ((ga + 0.06, y_win0 + 0.07), (gb - 0.06, y_win0 + 0.07), (ga + 0.06, y_win1 - 0.07), (gb - 0.06, y_win1 - 0.07)):
                    _emit_face_quad(sc, fr, cu - 0.045, cu + 0.045, cy - 0.045, cy + 0.045, 0.068, "ChinoiserieFretGoldDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, du0, du1, deck_y + 0.05, deck_y + 2.62 * s, 0.035, "TimberDarkDE", uv_scale=0.5)
            # Vermilion door frame, mid rail & hardware panels
            _emit_face_quad(sc, fr, du0 - 0.10, du1 + 0.10, deck_y + 2.62 * s, deck_y + 2.76 * s, 0.07, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, 0.5 * (du0 + du1) - 0.04, 0.5 * (du0 + du1) + 0.04, deck_y + 0.08, deck_y + 2.58 * s, 0.06, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, du0 + 0.08, du1 - 0.08, deck_y + 1.25 * s, deck_y + 1.31 * s, 0.055, "VermilionLacquerDE", uv_scale=0.5)
        else:
            # Bright warm glazed Chinoiserie pane base (replaces near-black THA7 quad)
            _emit_face_quad(sc, fr, 0.16, L - 0.16, y_win0, y_win1, 0.03, "ChinoiserieGlazeWarmDE", uv_rect=(0.02, 0.02, 0.98, 0.98))
            # Crisp vermilion outer frame + Chinese fretwork grid (vertical mullions + upper transoms + diagonal corner frets)
            _emit_face_quad(sc, fr, 0.10, L - 0.10, y_win0, y_win0 + 0.055, 0.06, "VermilionLacquerDE", uv_scale=0.5)
            _emit_face_quad(sc, fr, 0.10, L - 0.10, y_win1 - 0.055, y_win1, 0.06, "VermilionLacquerDE", uv_scale=0.5)
            n_m = max(3, int(round((L - 0.32) / (0.62 * s))))
            for k_m in range(n_m + 1):
                um = 0.16 + (L - 0.32) * k_m / n_m
                _emit_face_quad(sc, fr, um - 0.034, um + 0.034, y_win0, y_win1, 0.058, "VermilionLacquerDE", uv_scale=0.5)
            # Dark-wood horizontal transom band + quatrefoil fret strip near top of window
            for hy_f in (0.44, 0.70):
                yh_f = y_win0 + (y_win1 - y_win0) * hy_f
                _emit_face_quad(sc, fr, 0.16, L - 0.16, yh_f - 0.028, yh_f + 0.028, 0.062, "ChinoiserieLatticeWoodDE", uv_scale=0.5)
            # Small gilded fret accents at window midpoints
            for k_m in range(n_m):
                um_c = 0.16 + (L - 0.32) * (k_m + 0.5) / n_m
                ym_c = y_win0 + (y_win1 - y_win0) * 0.81
                _emit_face_quad(sc, fr, um_c - 0.07, um_c + 0.07, ym_c - 0.055, ym_c + 0.055, 0.066, "ChinoiserieFretGoldDE", uv_scale=0.5)
        # Upper lintel beam
        _emit_face_quad(sc, fr, 0.0, L, deck_y + 2.76 * s, deck_y + 3.04 * s, 0.07, "VermilionLacquerDE", uv_scale=0.5)
    # Sweeping two-tier pagoda hipped roof with wide eaves + upturned gold eave tips
    roof_y0 = deck_y + 3.04 * s
    r_eave = math.hypot(hw, hd) + 1.40 * s
    _add_oct_prism(sc, cx, cz, yaw + math.pi / 4.0, r_eave, 2.70 * s, roof_y0, roof_y0 + 0.88 * s, "ImperialRoofTileDE", cap_top=True, cap_mat="ImperialRoofTileDE", uv_scale=0.45)
    # Vermilion eave fascia band under roof rim
    _add_oct_prism(sc, cx, cz, yaw + math.pi / 4.0, r_eave + 0.08, r_eave + 0.08, roof_y0 - 0.14, roof_y0 + 0.04, "VermilionLacquerDE", cap_top=False, uv_scale=0.5)
    # Upper roof tier
    _add_oct_prism(sc, cx, cz, yaw + math.pi / 4.0, 3.05 * s, 0.24 * s, roof_y0 + 0.80 * s, roof_y0 + 2.02 * s, "ImperialRoofTileDE", cap_top=True, cap_mat="ImperialRoofTileDE", uv_scale=0.45)
    _add_oct_prism(sc, cx, cz, yaw + math.pi / 4.0, 3.12 * s, 3.12 * s, roof_y0 + 0.72 * s, roof_y0 + 0.86 * s, "VermilionLacquerDE", cap_top=False, uv_scale=0.5)
    # Upturned gold eave tips at four cardinal roof corners
    for k_c in range(4):
        a_c = yaw + math.pi / 4.0 + k_c * math.tau / 4.0
        tx_c, tz_c = cx + math.cos(a_c) * (r_eave + 0.22 * s), cz + math.sin(a_c) * (r_eave + 0.22 * s)
        _add_box_local_rot(sc, tx_c, roof_y0 + 0.16 * s, tz_c, 0.34 * s, 0.14 * s, 0.18 * s, a_c, "GoldFinialDE", uv_scale=0.5)
    # Gold finial spire with collar rings + mast extending into roof core
    lx, ly, lz = sc.to_local(cx, roof_y0 + 0.5 * s, cz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 2.55 * s, 0.07 * s, "GoldFinialDE", segs=8, cap_top=True)
    lxr, lyr, lzr = sc.to_local(cx, roof_y0 + 2.16 * s, cz)
    sc.mesh.add_cylinder_world(lxr, lyr, lzr, lzr + 0.16 * s, 0.22 * s, "GoldFinialDE", segs=8, cap_top=True)
    # Hanging lantern glow under front eave
    wx_g, wz_g = l2w(hw + 0.72 * s, 0.0)
    _add_box_local_rot(sc, wx_g, roof_y0 - 0.42 * s, wz_g, 0.28 * s, 0.44 * s, 0.28 * s, yaw, "LanternGlowDE", uv_scale=0.5)
    # Cycle 9: hanging gold-capped silk lanterns under the four eave corners
    for lx_e, lz_e in ((hw - 0.15 * s, hd - 0.15 * s), (-hw + 0.15 * s, hd - 0.15 * s),
                       (hw - 0.15 * s, -hd + 0.15 * s), (-hw + 0.15 * s, -hd + 0.15 * s)):
        wx_e, wz_e = l2w(lx_e, lz_e)
        _add_box_local_rot(sc, wx_e, roof_y0 - 0.13 * s, wz_e, 0.035 * s, 0.24 * s, 0.035 * s, yaw, "DarkMetalFrameDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_e, roof_y0 - 0.37 * s, wz_e, 0.22 * s, 0.30 * s, 0.22 * s, yaw, "LanternGlowDE", skip_bottom=True)
        _add_box_local_rot(sc, wx_e, roof_y0 - 0.55 * s, wz_e, 0.27 * s, 0.07 * s, 0.27 * s, yaw, "GoldFinialDE", skip_bottom=True)
    # Collision box
    try:
        sc.register_collision_box(f"ks066_mulang_{name}", "building", cx, cz, hw * 2 + 0.7, hd * 2 + 0.7, yaw_deg, bot_y, deck_y + 5.4 * s - bot_y)
    except Exception:
        pass


def _add_mulang_chinoiserie_village(sc: MapScene) -> None:
    """Historic Mulang Chinoiserie village context around the pagoda terrace."""
    # Two Chinoiserie tea pavilions / garden kiosks in the Mulang hillside clearing
    _add_tea_pavilion(sc, 962.0, -6168.0, yaw_deg=24.0, scale=1.0, name="tea_main")
    _add_tea_pavilion(sc, 951.0, -6123.0, yaw_deg=-12.0, scale=0.78, name="tea_small")
    # Ornamental red/dark-wood garden fence segments framing the clearing and terrace approach
    _add_chinoiserie_fence(sc, [(956.0, -6121.0), (950.0, -6126.0), (946.0, -6130.0)], height=1.30)
    _add_chinoiserie_fence(sc, [(977.0, -6185.0), (970.0, -6177.0), (964.0, -6172.0)], height=1.30)
    _add_chinoiserie_fence(sc, [(930.0, -6150.0), (924.0, -6160.0), (920.0, -6168.0)], height=1.25)
    # Cycle 4: extended ornamental Chinoiserie garden fence runs terraced along the hillside clearing
    _add_chinoiserie_fence(sc, [(926.0, -6133.0), (921.5, -6143.0), (919.0, -6154.0), (915.0, -6164.0)], height=1.32, post_spacing=2.7)
    _add_chinoiserie_fence(sc, [(957.5, -6175.5), (950.0, -6179.5), (943.5, -6183.5)], height=1.28, post_spacing=2.7)
    _add_chinoiserie_fence(sc, [(946.0, -6130.0), (942.5, -6128.0), (939.5, -6126.0)], height=1.26, post_spacing=2.7)
    # Carved stone garden lanterns along the terrace approach and tea pavilion
    for lx_l, lz_l, lyaw, lsc in (
        (958.1, -6141.6, 18.0, 1.0),
        (956.5, -6146.4, 18.0, 1.0),
        (965.5, -6164.5, 24.0, 0.95),
        (953.0, -6119.0, -12.0, 0.95),
        (975.0, -6182.0, 24.0, 0.9),
        (960.5, -6155.0, 18.0, 0.95),
        (923.2, -6137.5, 18.0, 0.92),
        (961.5, -6178.0, 24.0, 0.88),
    ):
        _add_stone_garden_lantern(sc, lx_l, lz_l, yaw_deg=lyaw, scale=lsc)
    # Cycle 5: formal Chinoiserie terraced gravel garden path linking Gate 2 (980,-6188) to the pagoda stair foot (973.36,-6149.21)
    _add_mulang_garden_path(sc)


def _water_runs_row(zm: float, x_min: float = 1040.0, x_max: float = 1320.0):
    """Return exact live COVER_WATER x-intervals [(x0, x1), ...] for world z = zm."""
    runs = []
    for (tx0, tz0, cell, arr) in _load_live_water().values():
        if zm < tz0 or zm >= tz0 + arr.shape[0] * cell:
            continue
        cj = int((zm - tz0) / cell)
        ci0 = max(0, int(math.floor((x_min - tx0) / cell)))
        ci1 = min(arr.shape[1], int(math.ceil((x_max - tx0) / cell)))
        in_run = False
        s_ci = 0
        for ci in range(ci0, ci1 + 1):
            w_ok = (ci < ci1) and int(arr[cj, ci]) == 17
            if w_ok and not in_run:
                s_ci = ci
                in_run = True
            elif not w_ok and in_run:
                runs.append((max(x_min, tx0 + s_ci * cell), min(x_max, tx0 + ci * cell)))
                in_run = False
    runs.sort()
    return runs


def _drusel_run_at(zm: float):
    """Main Drusel live-water run (x0, x1) at z=zm inside SC block (None for wide basins/ponds)."""
    best = None
    for (a, b) in _water_runs_row(zm):
        w = b - a
        if 1045.0 <= a < 1315.0 and 1.2 <= w <= 11.5:
            if best is None or w > (best[1] - best[0]):
                best = (a, b)
    return best


def _emit_water_band(sc: MapScene, pts_xz, lift: float, mat: str, uv_scale: float = 0.6) -> bool:
    """Emit a terrain-following overlay band ONLY when all corners sit inside live COVER_WATER."""
    for (x_, z_) in pts_xz:
        if not _is_live_water(x_, z_):
            return False
    pts = [(x_, sc.ground_y(x_, z_) - 0.15 + lift, z_) for (x_, z_) in pts_xz]
    sc.mesh.add_quad_auto_uv(sc.to_local(*pts[0]), sc.to_local(*pts[1]), sc.to_local(*pts[2]), sc.to_local(*pts[3]), mat, uv_scale=uv_scale, force_up=True)
    return True


def _weir_water_span(wx: float, wz: float, ft_x: float, ft_z: float, fn_x: float, fn_z: float, d_c: float, limit: float = 2.8, step: float = 0.05):
    """Return (s_lo, s_hi) of the live COVER_WATER span along the weir cross-line at distance d_c."""
    runs = []
    start = None
    n = int(round(2.0 * limit / step))
    for i in range(n + 1):
        si = -limit + i * step
        px = wx + fn_x * si + ft_x * d_c
        pz = wz + fn_z * si + ft_z * d_c
        w = _is_live_water(px, pz)
        if w and start is None:
            start = si
        elif not w and start is not None:
            runs.append((start, si - step))
            start = None
    if start is not None:
        runs.append((start, limit))
    best = None
    for (a, b) in runs:
        if b - a < 0.6:
            continue
        mid = 0.5 * (a + b)
        key = (0 if (a <= 0.0 <= b) else 1, abs(mid))
        if best is None or key < best[0]:
            best = (key, (a, b))
    return best[1] if best else None


def _emit_natural_weir_block(sc: MapScene, wx: float, wz: float, ft_x: float, ft_z: float, fn_x: float, fn_z: float,
                             d_c: float, band_w: float, rise: float, s_lo: float, s_hi: float,
                             mat: str, side_mat: str | None = None, bow: float = 0.0) -> None:
    """Irregular bowed dark wet-rock weir ledge block strictly inside the live COVER_WATER stream."""
    side_mat = side_mat or mat
    n_sub = max(1, int(math.ceil((s_hi - s_lo) / 0.50)))
    d_up, d_dn = d_c - band_w * 0.5, d_c + band_w * 0.5

    def top_at(x_, z_):
        return sc.ground_y(x_, z_) - 0.15 + rise

    def bot_at(x_, z_):
        return sc.ground_y(x_, z_) - 0.85

    def _bow(s_k):
        # parabolic bow across the channel so the ledge curves naturally downstream in midstream
        u = (s_k - 0.5 * (s_lo + s_hi)) / max(0.5, 0.5 * (s_hi - s_lo))
        return bow * (1.0 - u * u)

    prev = None
    for k in range(n_sub + 1):
        s_k = s_lo + (s_hi - s_lo) * k / n_sub
        db = _bow(s_k)
        ux, uz = wx + fn_x * s_k + ft_x * (d_up + db), wz + fn_z * s_k + ft_z * (d_up + db)
        dx_, dz_ = wx + fn_x * s_k + ft_x * (d_dn + db), wz + fn_z * s_k + ft_z * (d_dn + db)
        cur = (ux, uz, dx_, dz_)
        if prev is not None:
            a_ux, a_uz, a_dx, a_dz = prev
            _emit_wquad(sc, [
                (a_ux, top_at(a_ux, a_uz), a_uz),
                (a_dx, top_at(a_dx, a_dz), a_dz),
                (cur[2], top_at(cur[2], cur[3]), cur[3]),
                (cur[0], top_at(cur[0], cur[1]), cur[1]),
            ], mat, force_up=True, uv_scale=0.55)
            _emit_wquad(sc, [
                (a_dx, bot_at(a_dx, a_dz), a_dz),
                (cur[2], bot_at(cur[2], cur[3]), cur[3]),
                (cur[2], top_at(cur[2], cur[3]), cur[3]),
                (a_dx, top_at(a_dx, a_dz), a_dz),
            ], side_mat, out_hint_w=(ft_x, 0.0, ft_z), uv_scale=0.55)
            _emit_wquad(sc, [
                (a_ux, bot_at(a_ux, a_uz), a_uz),
                (cur[0], bot_at(cur[0], cur[1]), cur[1]),
                (cur[0], top_at(cur[0], cur[1]), cur[1]),
                (a_ux, top_at(a_ux, a_uz), a_uz),
            ], side_mat, out_hint_w=(-ft_x, 0.0, -ft_z), uv_scale=0.55)
        if k == 0 or k == n_sub:
            hint = (-fn_x, 0.0, -fn_z) if k == 0 else (fn_x, 0.0, fn_z)
            _emit_wquad(sc, [
                (cur[0], bot_at(cur[0], cur[1]), cur[1]),
                (cur[2], bot_at(cur[2], cur[3]), cur[3]),
                (cur[2], top_at(cur[2], cur[3]), cur[3]),
                (cur[0], top_at(cur[0], cur[1]), cur[1]),
            ], side_mat, out_hint_w=hint, uv_scale=0.55)
        prev = cur


def _add_chinoiserie_rest_stop(sc: MapScene, cx: float, cz: float, yaw_deg: float = -90.0, scale: float = 1.0) -> None:
    """Compact Chinoiserie garden rest pavilion: stone pad, vermilion posts, timber bench, upturned roof."""
    yaw = math.radians(yaw_deg)
    s = scale
    c, sn = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    gy = footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=1.15)
    # Dressed stone terrace pad (buried lower course => grounded)
    _add_box_local_rot(sc, cx, gy - 0.26 + 0.18, cz, 2.15 * s, 0.84 * s, 1.75 * s, yaw, "GraniteTrimDE", uv_scale=0.45)
    _add_box_local_rot(sc, cx, gy + 0.235, cz, 2.24 * s, 0.10 * s, 1.84 * s, yaw, "SandstoneBuffDE", uv_scale=0.45, skip_bottom=True)
    top_y = gy + 0.285
    post_h = 2.18 * s
    for lx_p in (-0.78 * s, 0.78 * s):
        px, pz = l2w(lx_p, -0.56 * s)
        _add_box_local_rot(sc, px, top_y + 0.10, pz, 0.26 * s, 0.20 * s, 0.26 * s, yaw, "SandstoneTrimDE", skip_bottom=True)
        _add_box_local_rot(sc, px, top_y + 0.20 + post_h * 0.5, pz, 0.15 * s, post_h, 0.15 * s, yaw, "VermilionLacquerDE", skip_bottom=True)
    for lx_b in (-0.54 * s, 0.54 * s):
        px, pz = l2w(lx_b, 0.02 * s)
        _add_box_local_rot(sc, px, top_y + 0.20, pz, 0.07 * s, 0.40 * s, 0.46 * s, yaw, "DarkMetalFrameDE", skip_bottom=True)
    px_s, pz_s = l2w(0.0, 0.04 * s)
    _add_box_local_rot(sc, px_s, top_y + 0.43, pz_s, 1.42 * s, 0.065 * s, 0.50 * s, yaw, "BenchTimberWarmDE", skip_bottom=True)
    for dy_b, dz_b in ((0.68, -0.22), (0.84, -0.25)):
        px_b, pz_b = l2w(0.0, dz_b * s)
        _add_box_local_rot(sc, px_b, top_y + dy_b * s, pz_b, 1.42 * s, 0.13 * s, 0.055 * s, yaw, "BenchTimberWarmDE", skip_bottom=True)
    roof_y = top_y + 0.20 + post_h
    _add_box_local_rot(sc, cx, roof_y + 0.05, cz, 2.02 * s, 0.20 * s, 0.24 * s, yaw, "VermilionLacquerDE")
    px_f, pz_f = l2w(0.0, -0.44 * s)
    _add_box_local_rot(sc, px_f, roof_y - 0.02, pz_f, 1.86 * s, 0.14 * s, 0.14 * s, yaw, "VermilionLacquerDE")
    _add_box_local_rot(sc, cx, roof_y + 0.22, cz, 2.46 * s, 0.12 * s, 1.42 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, roof_y + 0.40, cz, 1.96 * s, 0.12 * s, 1.06 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, roof_y + 0.56, cz, 1.28 * s, 0.10 * s, 0.66 * s, yaw, "ImperialRoofTileDE")
    for lx_t in (-1.20 * s, 1.20 * s):
        for lz_t in (-0.68 * s, 0.68 * s):
            px_t, pz_t = l2w(lx_t, lz_t)
            _add_box_local_rot(sc, px_t, roof_y + 0.34, pz_t, 0.26 * s, 0.10 * s, 0.18 * s, yaw, "GoldFinialDE", skip_bottom=True)
    for lx_r in (-0.62 * s, 0.62 * s):
        px_r, pz_r = l2w(lx_r, 0.0)
        _add_box_local_rot(sc, px_r, roof_y + 0.67, pz_r, 0.24 * s, 0.14 * s, 0.16 * s, yaw, "GoldFinialDE", skip_bottom=True)
    px_l, pz_l = l2w(0.0, 0.30 * s)
    _add_box_local_rot(sc, px_l, roof_y - 0.26, pz_l, 0.22 * s, 0.32 * s, 0.22 * s, yaw, "LanternGlowDE")
    _add_box_local_rot(sc, px_l, roof_y - 0.07, pz_l, 0.05 * s, 0.14 * s, 0.05 * s, yaw, "DarkMetalFrameDE", skip_bottom=True)


def _add_chinoiserie_garden_arch(sc: MapScene, cx: float, cz: float, yaw_deg: float = -6.5, scale: float = 1.0) -> None:
    """Small ornamental Chinoiserie garden arch spanning the Mulang path (vermilion posts + upturned roof)."""
    yaw = math.radians(yaw_deg)
    s = scale
    c, sn = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    half_span = 1.32 * s
    gA = sc.ground_y(*l2w(-half_span, 0.0))
    gB = sc.ground_y(*l2w(half_span, 0.0))
    gy_hi = max(gA, gB)
    top_y = gy_hi + 2.82 * s
    for sgn in (-1.0, 1.0):
        px, pz = l2w(sgn * half_span, 0.0)
        g_p = gA if sgn < 0 else gB
        _add_box_local_rot(sc, px, g_p - 0.25 + 0.24, pz, 0.44 * s, 0.98 * s, 0.44 * s, yaw, "SandstoneTrimDE", uv_scale=0.45)
        _add_box_local_rot(sc, px, (g_p + 0.22 + top_y) * 0.5, pz, 0.25 * s, top_y - (g_p + 0.22), 0.25 * s, yaw, "VermilionLacquerDE", skip_bottom=True)
    _add_box_local_rot(sc, cx, top_y + 0.06, cz, 3.04 * s, 0.24 * s, 0.26 * s, yaw, "VermilionLacquerDE")
    _add_box_local_rot(sc, cx, top_y + 0.34, cz, 2.76 * s, 0.16 * s, 0.22 * s, yaw, "VermilionLacquerDE")
    _add_box_local_rot(sc, cx, top_y + 0.20, cz, 0.86 * s, 0.42 * s, 0.10 * s, yaw, "GoldFinialDE")
    _add_box_local_rot(sc, cx, top_y + 0.60, cz, 3.34 * s, 0.18 * s, 1.04 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, top_y + 0.80, cz, 2.48 * s, 0.16 * s, 0.72 * s, yaw, "ImperialRoofTileDE")
    _add_box_local_rot(sc, cx, top_y + 0.96, cz, 1.28 * s, 0.14 * s, 0.36 * s, yaw, "ImperialRoofTileDE")
    for lx_t in (-1.57 * s, 1.57 * s):
        for lz_t in (-0.50 * s, 0.50 * s):
            px_t, pz_t = l2w(lx_t, lz_t)
            _add_box_local_rot(sc, px_t, top_y + 0.72, pz_t, 0.30 * s, 0.12 * s, 0.20 * s, yaw, "GoldFinialDE", skip_bottom=True)
    for lx_r in (-0.56 * s, 0.56 * s):
        px_r, pz_r = l2w(lx_r, 0.0)
        _add_box_local_rot(sc, px_r, top_y + 1.07, pz_r, 0.28 * s, 0.16 * s, 0.18 * s, yaw, "GoldFinialDE", skip_bottom=True)
    _add_box_local_rot(sc, cx, top_y - 0.36, cz, 0.30 * s, 0.42 * s, 0.30 * s, yaw, "LanternGlowDE")
    _add_box_local_rot(sc, cx, top_y - 0.13, cz, 0.06 * s, 0.14 * s, 0.06 * s, yaw, "DarkMetalFrameDE", skip_bottom=True)


def _add_mulang_garden_path(sc: MapScene) -> None:
    """Terraced stone/flagstone garden walkway from Chinoiserie Gate 2 up to the pagoda main stairs."""
    wp = [
        (980.00, -6188.00), (979.42, -6179.00), (978.40, -6170.00),
        (977.20, -6162.00), (975.80, -6155.50), (974.60, -6151.00), (973.36, -6149.21),
    ]
    half_w = 0.88
    path_pts = []
    for i in range(len(wp) - 1):
        a, b = wp[i], wp[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nseg = max(1, int(math.ceil(L / 1.25)))
        tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -tz, tx
        for k in range(nseg + (1 if i == len(wp) - 2 else 0)):
            t = k / float(nseg)
            wx, wz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            path_pts.append((wx, wz, nx, nz, tx, tz, sc.ground_y(wx, wz)))
    n_pts = len(path_pts)
    y_run = [0.0] * n_pts
    y_run[0] = path_pts[0][6] + 0.045
    for i in range(1, n_pts):
        g_cur = path_pts[i][6]
        step_y = max(g_cur + 0.10, y_run[i - 1] - 0.14)
        step_y = min(step_y, g_cur + 0.45)
        y_run[i] = step_y
    slab_mats = ("MulangFlagstoneLightDE", "MulangFlagstoneWarmDE", "MulangFlagstoneSlateDE")
    for i in range(n_pts - 1):
        x0, z0, nx, nz, tx, tz, _g0 = path_pts[i]
        x1, z1, _, _, _, _, _g1 = path_pts[i + 1]
        y0, y1 = y_run[i], y_run[i + 1]
        n_lanes = 2
        for li in range(n_lanes):
            f0 = -1.0 + 2.0 * li / n_lanes
            f1 = -1.0 + 2.0 * (li + 1) / n_lanes
            a_w = (x0 + nx * half_w * f0, y0 + 0.018, z0 + nz * half_w * f0)
            b_w = (x0 + nx * half_w * f1, y0 + 0.018, z0 + nz * half_w * f1)
            c_w = (x1 + nx * half_w * f1, y1 + 0.018, z1 + nz * half_w * f1)
            d_w = (x1 + nx * half_w * f0, y1 + 0.018, z1 + nz * half_w * f0)
            sc.mesh.add_quad_auto_uv(sc.to_local(*a_w), sc.to_local(*b_w), sc.to_local(*c_w), sc.to_local(*d_w), "MulangGravelPathDE", uv_scale=0.55, force_up=True)
        # Cycle 6: alternating natural flagstone slabs (3 weathered stone tones) laid in two lanes with gravel joints
        seg_L = max(0.35, math.hypot(x1 - x0, z1 - z0))
        t_in = min(0.14, 0.045 / seg_L)
        inset_f = 0.050 / half_w
        for li in range(n_lanes):
            f0 = -1.0 + 2.0 * li / n_lanes + inset_f
            f1 = -1.0 + 2.0 * (li + 1) / n_lanes - inset_f
            sx0, sz0 = x0 + tx * t_in, z0 + tz * t_in
            sx1, sz1 = x1 - tx * t_in, z1 - tz * t_in
            sy0 = y0 + (y1 - y0) * t_in + 0.046
            sy1 = y0 + (y1 - y0) * (1.0 - t_in) + 0.046
            p0 = (sx0 + nx * half_w * f0, sy0, sz0 + nz * half_w * f0)
            p1 = (sx0 + nx * half_w * f1, sy0, sz0 + nz * half_w * f1)
            p2 = (sx1 + nx * half_w * f1, sy1, sz1 + nz * half_w * f1)
            p3 = (sx1 + nx * half_w * f0, sy1, sz1 + nz * half_w * f0)
            s_mat = slab_mats[(i + li) % 3]
            sc.mesh.add_quad_auto_uv(sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2), sc.to_local(*p3), s_mat, uv_scale=0.52, force_up=True)
        for sgn in (-1.0, 1.0):
            kx0 = x0 + nx * (half_w + 0.11) * sgn
            kz0 = z0 + nz * (half_w + 0.11) * sgn
            kx1 = x1 + nx * (half_w + 0.11) * sgn
            kz1 = z1 + nz * (half_w + 0.11) * sgn
            gy_k0 = sc.ground_y(kx0, kz0)
            gy_k1 = sc.ground_y(kx1, kz1)
            top_k0 = max(y0 + 0.085, gy_k0 + 0.055)
            top_k1 = max(y1 + 0.085, gy_k1 + 0.055)
            kb0, kb1 = min(gy_k0, y0) - 0.45, min(gy_k1, y1) - 0.45
            nk0x, nk0z = nx * sgn, nz * sgn
            kw = 0.135
            p0o = (kx0 + nk0x * kw, kb0, kz0 + nk0z * kw)
            p1o = (kx1 + nk0x * kw, kb1, kz1 + nk0z * kw)
            t0o = (kx0 + nk0x * kw, top_k0, kz0 + nk0z * kw)
            t1o = (kx1 + nk0x * kw, top_k1, kz1 + nk0z * kw)
            p0i = (kx0 - nk0x * 0.04, kb0, kz0 - nk0z * 0.04)
            p1i = (kx1 - nk0x * 0.04, kb1, kz1 - nk0z * 0.04)
            t0i = (kx0 - nk0x * 0.04, top_k0, kz0 - nk0z * 0.04)
            t1i = (kx1 - nk0x * 0.04, top_k1, kz1 - nk0z * 0.04)
            _emit_wquad(sc, [p0o, p1o, t1o, t0o], "SandstoneTrimDE", out_hint_w=(nk0x, 0.0, nk0z), uv_scale=0.45)
            _emit_wquad(sc, [p0i, p1i, t1i, t0i], "SandstoneTrimDE", out_hint_w=(-nk0x, 0.0, -nk0z), uv_scale=0.45)
            _emit_wquad(sc, [t0o, t1o, t1i, t0i], "SandstoneTrimDE", force_up=True, uv_scale=0.45)
        # Occasional weathered sandstone threshold slab across the path
        if i % 5 == 2 and abs(y0 - y1) < 0.12:
            y_step_top = max(y0, y1) + 0.060
            st_hw = half_w - 0.10
            sa = (x0 - tx * 0.20 - nx * st_hw, y_step_top, z0 - tz * 0.20 - nz * st_hw)
            sb = (x0 - tx * 0.20 + nx * st_hw, y_step_top, z0 - tz * 0.20 + nz * st_hw)
            sc_q = (x0 + tx * 0.20 - nx * st_hw, y_step_top - 0.012, z0 + tz * 0.20 - nz * st_hw)
            sd = (x0 + tx * 0.20 + nx * st_hw, y_step_top - 0.012, z0 + tz * 0.20 + nz * st_hw)
            _emit_wquad(sc, [sa, sb, sc_q, sd], "SandstoneBuffDE", force_up=True, uv_scale=0.45)
    for lx_l, lz_l, lsc in (
        (977.92, -6181.4, 1.0), (981.02, -6176.6, 0.95),
        (976.42, -6166.8, 0.98), (979.42, -6160.2, 0.94),
        (974.06, -6154.6, 0.96), (976.58, -6152.8, 0.92),
    ):
        _add_stone_garden_lantern(sc, lx_l, lz_l, yaw_deg=18.0, scale=lsc)
    # Cycle 6: Chinoiserie garden arch spanning the path + hillside rest-stop pavilion beside it
    _add_chinoiserie_garden_arch(sc, 978.91, -6174.5, yaw_deg=-6.5, scale=0.98)
    _add_chinoiserie_rest_stop(sc, 981.1, -6165.6, yaw_deg=-90.0, scale=1.0)
    # Cycle 7: Mulang hillside polish - woven bamboo screen panels flanking the path & flower beds by the stairs
    _add_bamboo_screen_run(sc, [(982.30, -6184.8), (981.95, -6181.8), (981.65, -6179.2)], height=1.85)
    _add_bamboo_screen_run(sc, [(973.10, -6168.6), (972.65, -6165.6), (972.28, -6162.9)], height=1.80)
    _add_bamboo_screen_run(sc, [(973.35, -6171.6), (972.92, -6169.2)], height=1.76)
    _add_mulang_flower_bed(sc, 960.49, -6142.45, yaw_deg=18.0, length=3.6, width=1.05)
    _add_mulang_flower_bed(sc, 958.97, -6147.12, yaw_deg=18.0, length=3.6, width=1.05)
    _add_mulang_flower_bed(sc, 967.16, -6144.61, yaw_deg=18.0, length=3.3, width=1.0)
    _add_mulang_flower_bed(sc, 965.64, -6149.29, yaw_deg=18.0, length=3.3, width=1.0)
    _add_mulang_flower_bed(sc, 981.85, -6168.2, yaw_deg=-78.0, length=2.6, width=0.90)
    # Cycle 9: two extra sandstone-kerbed beds flanking the lower garden approach below Gate 2
    _add_mulang_flower_bed(sc, 977.85, -6185.6, yaw_deg=-4.0, length=2.5, width=0.85)
    _add_mulang_flower_bed(sc, 976.55, -6170.6, yaw_deg=-5.5, length=2.3, width=0.85)
    for lx_l, lz_l, lsc in (
        (981.85, -6184.6, 0.88), (980.6, -6169.8, 0.9), (973.6, -6152.6, 0.9),
    ):
        _add_stone_garden_lantern(sc, lx_l, lz_l, yaw_deg=18.0, scale=lsc)


def _add_bamboo_screen_run(sc: MapScene, pts_xz, height: float = 1.80) -> None:
    """Chinoiserie garden bamboo lattice screen on dark timber posts & deep stone plinth following terrain."""
    if len(pts_xz) < 2:
        return
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg_len < 0.5:
            continue
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if sc.is_asphalt(mx, mz):
            continue
        yaw_s = math.atan2(-(b[1] - a[1]), b[0] - a[0])
        g0, g1, gm = sc.ground_y(*a), sc.ground_y(*b), sc.ground_y(mx, mz)
        gmin, gmax = min(g0, g1, gm), max(g0, g1, gm)
        bot_k = gmin - 0.70
        top_pl = gmax + 0.30
        # Low dressed sandstone plinth (deeply buried on slopes) + timber rails
        _add_box_local_rot(sc, mx, 0.5 * (bot_k + top_pl), mz, seg_len + 0.14, top_pl - bot_k, 0.34, yaw_s,
                           "SandstoneTrimDE", uv_scale=0.45)
        rail_y0 = top_pl + 0.12
        rail_y1 = top_pl + height
        _add_box_local_rot(sc, mx, rail_y0, mz, seg_len + 0.06, 0.14, 0.16, yaw_s, "BambooFrameDarkDE", skip_bottom=False)
        _add_box_local_rot(sc, mx, rail_y1, mz, seg_len + 0.14, 0.15, 0.18, yaw_s, "BambooFrameDarkDE", skip_bottom=False)
        # Dark timber end posts + mid posts extending down into the plinth/ground
        n_post = max(2, int(round(seg_len / 1.7)) + 1)
        for k in range(n_post):
            t = k / float(n_post - 1)
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            gk = sc.ground_y(px, pz)
            p_bot = min(gk, gmin) - 0.55
            p_top = rail_y1 + 0.16
            _add_box_local_rot(sc, px, 0.5 * (p_bot + p_top), pz, 0.17, p_top - p_bot, 0.17, yaw_s,
                               "BambooFrameDarkDE", skip_bottom=False)
        # Woven bamboo pole infill: alternating full-width horizontal bamboo slats + thin dark binding rails
        n_slats = 8
        for si in range(n_slats):
            sy = rail_y0 + 0.17 + (rail_y1 - rail_y0 - 0.30) * si / max(1, n_slats - 1)
            h_s = 0.125 if si % 2 == 0 else 0.085
            off_z = 0.040 if si % 2 == 0 else -0.040
            _add_box_local_rot(sc, mx + off_z * math.sin(yaw_s), sy, mz + off_z * math.cos(yaw_s),
                               seg_len - 0.08, h_s, 0.060, yaw_s, "BambooPanelWarmDE", skip_bottom=True)
        for bf in (0.25, 0.5, 0.75):
            bx = a[0] + (b[0] - a[0]) * bf
            bz = a[1] + (b[1] - a[1]) * bf
            _add_box_local_rot(sc, bx, rail_y1 - 0.14, bz, 0.07, rail_y1 - rail_y0 - 0.26, 0.10, yaw_s,
                               "BambooFrameDarkDE", skip_bottom=True)


def _add_mulang_flower_bed(sc: MapScene, cx: float, cz: float, yaw_deg: float = 0.0, length: float = 3.4, width: float = 1.0) -> None:
    """Low sandstone-kerbed Chinoiserie flower bed with soil and red/rose/yellow blossom clusters."""
    yaw = math.radians(yaw_deg)
    c, sn = math.cos(yaw), math.sin(yaw)
    hl, hw = length * 0.5, width * 0.5

    def l2w(lx, lz):
        return (cx + lx * c + lz * sn, cz - lx * sn + lz * c)

    gvals = [sc.ground_y(*l2w(lx, lz)) for lx in (-hl, -hl * 0.5, 0.0, hl * 0.5, hl) for lz in (-hw, 0.0, hw)]
    gmin, gmax = min(gvals), max(gvals)
    kerb_top = min(gmax + 0.20, gmin + 0.42)
    kerb_bot = gmin - 0.40
    # Dressed sandstone kerb wall (4 sides) + dark soil bed surface
    for (lx, lz, sx, sz) in (
        (0.0, -hw, length + 0.16, 0.20), (0.0, hw, length + 0.16, 0.20),
        (-hl, 0.0, 0.20, width), (hl, 0.0, 0.20, width),
    ):
        wx_k, wz_k = l2w(lx, lz)
        _add_box_local_rot(sc, wx_k, 0.5 * (kerb_bot + kerb_top), wz_k, sx, kerb_top - kerb_bot, sz, yaw,
                           "SandstoneTrimDE", uv_scale=0.45)
    soil_pts = []
    for (lx, lz) in ((-hl + 0.10, -hw + 0.10), (hl - 0.10, -hw + 0.10), (hl - 0.10, hw - 0.10), (-hl + 0.10, hw - 0.10)):
        wx_s, wz_s = l2w(lx, lz)
        soil_pts.append((wx_s, kerb_top - 0.06, wz_s))
    sc.mesh.add_quad_auto_uv(sc.to_local(*soil_pts[0]), sc.to_local(*soil_pts[1]), sc.to_local(*soil_pts[2]), sc.to_local(*soil_pts[3]),
                             "FlowerSoilBedDE", uv_scale=0.55, force_up=True)
    # Leafy mounds + bright blossom clusters along the bed
    rng = random.Random(int(abs(cx * 97 + cz * 131)) % 100000)
    n_cl = max(4, int(round(length / 0.62)))
    petal_mats = ("FlowerPetalRedDE", "FlowerPetalRoseDE", "FlowerPetalYellowDE")
    for k in range(n_cl):
        tf = (k + 0.5) / n_cl
        lx = -hl + 0.28 + (length - 0.56) * tf
        for lz_off, rad_k, h_k in ((-0.20, 0.26, 0.22), (0.16, 0.24, 0.26)):
            if abs(lz_off) > hw - 0.18:
                lz_off = 0.0
            wx_f, wz_f = l2w(lx, lz_off)
            _add_box_local_rot(sc, wx_f, kerb_top + 0.11, wz_f, rad_k * 2.0, 0.20, rad_k * 1.7, yaw + rng.uniform(-0.4, 0.4),
                               "FlowerLeafGreenDE", skip_bottom=True)
            p_mat = petal_mats[(k + (1 if lz_off > 0 else 0)) % len(petal_mats)]
            _add_box_local_rot(sc, wx_f, kerb_top + h_k + 0.04, wz_f, rad_k * 1.45, 0.13, rad_k * 1.35, yaw + rng.uniform(-0.5, 0.5),
                               p_mat, skip_bottom=True)
            if k % 2 == 0:
                _add_box_local_rot(sc, wx_f + 0.12, kerb_top + h_k + 0.13, wz_f - 0.06, rad_k * 0.8, 0.11, rad_k * 0.8, yaw,
                                   petal_mats[(k + 2) % len(petal_mats)], skip_bottom=True)


# ---------------------------------------------------------------------------
# Hero: Drusel live-water channel, quay walls, weir & timber footbridge
# ---------------------------------------------------------------------------

def _add_stream_boulder(sc: MapScene, wx: float, wz: float, radius: float = 0.62, h: float = 0.55, seed: int = 0, mat: str = "WetSlateDE", base_y: float | None = None, sheen: bool = False) -> None:
    """Low-poly irregular wet-slate/mossy boulder embedded into the Drusel bank or stream bed.
    Cycle 8: optional `sheen` adds two glistening wet-rock highlight facets across the crown (strictly inside water)."""
    if sc.is_asphalt(wx, wz):
        return
    gy = float(base_y) if base_y is not None else sc.ground_y(wx, wz)
    rng = random.Random(seed * 97 + 13)
    n = 7
    ang0 = rng.uniform(0.0, math.tau)
    y_bot = gy - 0.40
    y_top = gy + h
    mid_y = gy + h * 0.48
    ring_b = []
    ring_m = []
    ring_t = []
    for k in range(n):
        a = ang0 + k * math.tau / n
        rb = radius * rng.uniform(0.86, 1.12)
        rm = radius * rng.uniform(0.82, 1.08)
        rt = radius * rng.uniform(0.28, 0.48)
        ring_b.append((wx + math.cos(a) * rb, y_bot, wz + math.sin(a) * rb))
        ring_m.append((wx + math.cos(a) * rm, mid_y, wz + math.sin(a) * rm))
        ring_t.append((wx + math.cos(a) * rt, y_top + rng.uniform(-0.05, 0.06), wz + math.sin(a) * rt))
    for k in range(n):
        kn = (k + 1) % n
        out_h = (0.5 * (ring_m[k][0] + ring_m[kn][0]) - wx, 0.1, 0.5 * (ring_m[k][2] + ring_m[kn][2]) - wz)
        m_use = "MossStoneDE" if (k % 3 == 0 and mat == "WetSlateDE") else mat
        _emit_wquad(sc, [ring_b[k], ring_b[kn], ring_m[kn], ring_m[k]], m_use, out_hint_w=out_h, uv_scale=0.7)
        _emit_wquad(sc, [ring_m[k], ring_m[kn], ring_t[kn], ring_t[k]], m_use, out_hint_w=out_h, uv_scale=0.7)
    _emit_wquad(sc, ring_t, mat, force_up=True, uv_scale=0.7)
    top_inner = [(wx + (p[0] - wx) * 0.55, y_top + 0.04, wz + (p[2] - wz) * 0.55) for p in ring_t]
    _emit_wquad(sc, top_inner, "MossStoneDE", force_up=True, uv_scale=0.7)
    if sheen and radius >= 0.20:
        # Cycle 8/9: three angled wet-sheen highlight facets on the boulder crown (glistening water-polished rock)
        for k_f in range(3):
            r_sh = radius * (0.66 if k_f < 2 else 0.50)
            a0 = ang0 + k_f * (math.tau / 3.0) + 0.28
            pA = (wx + math.cos(a0) * r_sh, y_top + 0.094, wz + math.sin(a0) * r_sh)
            pB = (wx + math.cos(a0 + 0.72) * r_sh * 0.86, y_top + 0.112, wz + math.sin(a0 + 0.72) * r_sh * 0.86)
            pC = (wx + math.cos(a0 + 0.72) * r_sh * 0.40, y_top + 0.072, wz + math.sin(a0 + 0.72) * r_sh * 0.40)
            pD = (wx + math.cos(a0) * r_sh * 0.44, y_top + 0.062, wz + math.sin(a0) * r_sh * 0.44)
            _emit_wquad(sc, [pA, pB, pC, pD], "WetRockSheenDE", force_up=True, uv_scale=0.8)


def _add_stream_reeds(sc: MapScene, wx: float, wz: float, seed: int = 0, spread: float = 0.9, count: int = 7) -> None:
    """Shoreline sedge / reed cards clustered along the Drusel bank waterline (2 crossed cards each, fast)."""
    if sc.is_asphalt(wx, wz) or _is_live_water(wx, wz):
        return
    rng = random.Random(seed * 131 + 7)
    for i in range(count):
        ox = rng.uniform(-spread, spread)
        oz = rng.uniform(-spread, spread)
        px, pz = wx + ox, wz + oz
        if sc.is_asphalt(px, pz) or _is_live_water(px, pz):
            continue
        gy = sc.ground_y(px, pz)
        yaw_a = rng.uniform(0.0, math.pi)
        h_card = rng.uniform(0.58, 0.98)
        w_card = rng.uniform(0.28, 0.42)
        mat_c = "BotanicalLeafMaskDE" if i % 2 == 0 else "BotanicalLeafDarkDE"
        for yaw_off in (0.0, math.pi * 0.5):
            ya = yaw_a + yaw_off
            cx_l, cy_l, cz_l = sc.to_local(px, gy + h_card * 0.5 - 0.08, pz)
            u_l = (math.cos(ya) * w_card * 0.5, -math.sin(ya) * w_card * 0.5, 0.0)
            v_l = (0.0, 0.0, h_card * 0.5)
            sc.add_foliage_card((cx_l, cy_l, cz_l), u_l, v_l, 1.0, 1.0, mat_name=mat_c)


def _add_drusel_quay_strip(sc: MapScene, z_start: float, z_end: float, side: float, thick: float = 0.34) -> int:
    """Continuous welded stone quay wall + weathered sandstone coping strictly outside live water."""
    if z_start > z_end:
        z_start, z_end = z_end, z_start
    xs_by_z = []
    n_rows = int(round((z_end - z_start) / 2.0)) + 1
    for ri in range(n_rows):
        zm = z_start + ri * 2.0
        # sample the centre of the 2m cell row containing zm
        run = _drusel_run_at(zm)
        if run is None:
            xs_by_z.append(None)
            continue
        xb = run[0] if side < 0 else run[1]
        # bank check: wall footprint must be dry, off-road and inside the block
        x_out = xb + side * (thick + 0.10)
        x_in = xb - side * 0.02
        if (not _in_block(sc, x_out, zm, 0.6) or sc.is_asphalt(x_in, zm) or sc.is_asphalt(x_out, zm)
                or sc.is_asphalt(xb, zm) or sc.is_asphalt(xb + side * 0.5, zm)
                or _is_live_water(x_out, zm)):
            xs_by_z.append(None)
            continue
        # heights: bank terrain just outside wall + adjacent live water surface (terrain - 0.15)
        h_bank = sc.ground_y(xb + side * (thick * 0.55), zm)
        h_wat = sc.ground_y(xb - side * 0.75, zm) - 0.15
        top = max(h_bank + 0.28, h_wat + 0.16)
        bot = min(h_bank, h_wat) - 0.85
        xs_by_z.append((xb, top, bot))
    segs = 0
    for ri in range(n_rows - 1):
        a = xs_by_z[ri]
        b = xs_by_z[ri + 1]
        if a is None or b is None:
            continue
        xbA, topA, botA = a
        xbB, topB, botB = b
        if abs(xbB - xbA) > 1.8:
            continue
        zA = z_start + ri * 2.0
        zB = zA + 2.0
        x_inA = xbA + side * 0.015
        x_inB = xbB + side * 0.015
        x_outA = xbA + side * (thick + 0.06)
        x_outB = xbB + side * (thick + 0.06)
        x_capA = xbA + side * (thick + 0.13)
        x_capB = xbB + side * (thick + 0.13)
        # inner water-facing wall face
        _emit_wquad(sc, [(x_inA, botA, zA), (x_inB, botB, zB), (x_inB, topA + 0.06, zB), (x_inA, topA + 0.06, zA)],
                    "stone_wall_de", out_hint_w=(-side, 0.0, 0.0), uv_scale=0.55)
        # outer bank-facing wall face
        _emit_wquad(sc, [(x_outA, botA, zA), (x_outB, botB, zB), (x_outB, topA + 0.02, zB), (x_outA, topA + 0.02, zA)],
                    "stone_wall_de", out_hint_w=(side, 0.0, 0.0), uv_scale=0.55)
        # sandstone coping cap + outer lip (flush inner edge, modest 0.13 overhang on bank side)
        _emit_wquad(sc, [(x_inA, topA + 0.06, zA), (x_inB, topB + 0.06, zB), (x_capB, topB + 0.06, zB), (x_capA, topA + 0.06, zA)],
                    "SandstoneTrimDE", force_up=True, uv_scale=0.5)
        _emit_wquad(sc, [(x_capA, topA - 0.05, zA), (x_capB, topB - 0.05, zB), (x_capB, topB + 0.06, zB), (x_capA, topA + 0.06, zA)],
                    "SandstoneTrimDE", out_hint_w=(side, 0.0, 0.0), uv_scale=0.5)
        segs += 1
    return segs


def _add_drusel_stream_and_bridge(sc: MapScene) -> None:
    """Align Drusel stream quay walls, stepped weir, narrow foam cascade, boulders, reeds & footbridge
    strictly with the LIVE FSB COVER_WATER stream through SC block (zero opaque water/foam quads on grass)."""
    # 1) Stone quay walls + sandstone coping strictly outside live water along the canyon, upper reaches
    #    and the south forested ravine reach (Cycle 7 extension)
    _add_drusel_quay_strip(sc, -6092.0, -6069.0, -1.0)
    _add_drusel_quay_strip(sc, -6092.0, -6069.0, 1.0)
    _add_drusel_quay_strip(sc, -6063.0, -6036.0, -1.0)
    _add_drusel_quay_strip(sc, -6063.0, -6036.0, 1.0)
    _add_drusel_quay_strip(sc, -6176.0, -6096.0, -1.0)
    _add_drusel_quay_strip(sc, -6176.0, -6096.0, 1.0)

    # 2) Natural curved stepped wet-rock weir across the real stream at (1153.0,-6084.6)
    wx_w, wz_w = 1153.0, -6084.6
    ft_x, ft_z = 0.728, -0.685   # downstream flow direction (north-west -> south-east)
    fn_x, fn_z = 0.685, 0.728    # across-channel normal
    span_c = _weir_water_span(wx_w, wz_w, ft_x, ft_z, fn_x, fn_z, 0.42)
    if span_c is not None:
        s0, s1 = span_c
        sm = 0.5 * (s0 + s1)
        sl = s0 + 0.55
        sr = s1 - 0.55
        crest_len = sr - sl
        if crest_len >= 1.0:
            rng_w = random.Random(66123)
            bow_w = 0.20
            n_rocks = max(5, int(round(crest_len / 0.34)))
            rock_centers = []
            for bi in range(n_rocks):
                u = (bi + 0.5) / n_rocks
                sc_ = sl + crest_len * u
                uu = 2.0 * u - 1.0
                db = bow_w * (1.0 - uu * uu) + rng_w.uniform(-0.05, 0.05)
                d_r = 0.42 + db + rng_w.uniform(-0.06, 0.06)
                px_r = wx_w + fn_x * sc_ + ft_x * d_r
                pz_r = wz_w + fn_z * sc_ + ft_z * d_r
                rad_r = 0.30 + rng_w.uniform(-0.03, 0.04)
                # ensure full rock footprint stays inside live water
                rr_chk = rad_r * 1.18
                ok_w = _is_live_water(px_r, pz_r)
                for ang_k in range(6):
                    ang = ang_k * math.tau / 6.0
                    if not _is_live_water(px_r + math.cos(ang) * rr_chk, pz_r + math.sin(ang) * rr_chk):
                        ok_w = False
                        break
                if not ok_w:
                    continue
                h_r = 0.15 + rng_w.uniform(-0.035, 0.055)
                bmat_r = "WetSlateDE" if bi % 3 != 1 else "BasaltWetDE"
                gy_w = sc.ground_y(px_r, pz_r) - 0.15
                _add_stream_boulder(sc, px_r, pz_r, radius=rad_r, h=h_r, seed=900 + bi, mat=bmat_r, base_y=gy_w, sheen=True)
                rock_centers.append((sc_, d_r, rad_r))
            # delicate narrow white-water ripples threading through the gaps (strictly inside live water)
            for gi in range(len(rock_centers) - 1):
                if gi % 2 == 1:
                    continue
                sa_c, da_c, ra_c = rock_centers[gi]
                sb_c, db_c, rb_c = rock_centers[gi + 1]
                s_gap = 0.5 * (sa_c + sb_c)
                d_gap = 0.5 * (da_c + db_c) + 0.26
                gp_x = wx_w + fn_x * s_gap + ft_x * d_gap
                gp_z = wz_w + fn_z * s_gap + ft_z * d_gap
                # tapered 2-segment ripple (narrow rhombus strip pointing downstream)
                hw_g = 0.13
                hl_g = 0.34
                q_pts = [
                    (gp_x - ft_x * hl_g - fn_x * hw_g, gp_z - ft_z * hl_g - fn_z * hw_g),
                    (gp_x - ft_x * hl_g + fn_x * 0.02, gp_z - ft_z * hl_g + fn_z * 0.02),
                    (gp_x + fn_x * 0.02, gp_z + fn_z * 0.02),
                    (gp_x + ft_x * 0.24 - fn_x * 0.0, gp_z + ft_z * 0.24 - fn_z * 0.0),
                    (gp_x - ft_x * hl_g * 0.8 + fn_x * hw_g, gp_z - ft_z * hl_g * 0.8 + fn_z * hw_g),
                ]
                # emit as two slim triangles/quads only if corners are inside water
                if all(_is_live_water(px_, pz_) for (px_, pz_) in q_pts):
                    p_l = (q_pts[0][0], sc.ground_y(*q_pts[0]) - 0.15 + 0.018, q_pts[0][1])
                    p_cu = (q_pts[1][0], sc.ground_y(*q_pts[1]) - 0.15 + 0.018, q_pts[1][1])
                    p_tip = (q_pts[3][0], sc.ground_y(*q_pts[3]) - 0.15 + 0.018, q_pts[3][1])
                    p_ru = (q_pts[4][0], sc.ground_y(*q_pts[4]) - 0.15 + 0.018, q_pts[4][1])
                    # main spill streak (short vertical lip at the rock drop + flat wisp downstream)
                    y_lip0 = sc.ground_y(gp_x - ft_x * 0.16, gp_z - ft_z * 0.16) - 0.15 + 0.015
                    _emit_wquad(sc, [(gp_x - ft_x * 0.16 - fn_x * 0.11, y_lip0, gp_z - ft_z * 0.16 - fn_z * 0.11),
                                     (gp_x - ft_x * 0.16 + fn_x * 0.11, y_lip0, gp_z - ft_z * 0.16 + fn_z * 0.11),
                                     (gp_x - ft_x * 0.16 + fn_x * 0.11, y_lip0 + 0.055, gp_z - ft_z * 0.16 + fn_z * 0.11),
                                     (gp_x - ft_x * 0.16 - fn_x * 0.11, y_lip0 + 0.055, gp_z - ft_z * 0.16 - fn_z * 0.11)],
                                "WeirSpillDE", out_hint_w=(ft_x, 0.0, ft_z), uv_scale=0.75)
                    _emit_wquad(sc, [p_l, p_cu, p_tip, p_ru], "FoamWaterDE", force_up=True, uv_scale=0.7)
                # second shorter outer ripple downstream
                d_gap2 = d_gap + 0.46
                gp2_x = wx_w + fn_x * s_gap + ft_x * d_gap2
                gp2_z = wz_w + fn_z * s_gap + ft_z * d_gap2
                hw_2, hl_2 = 0.09, 0.20
                q2 = [
                    (gp2_x - ft_x * hl_2 - fn_x * hw_2, gp2_z - ft_z * hl_2 - fn_z * hw_2),
                    (gp2_x + fn_x * 0.01, gp2_z + fn_z * 0.01),
                    (gp2_x + ft_x * hl_2 + fn_x * hw_2, gp2_z + ft_z * hl_2 + fn_z * hw_2),
                    (gp2_x + ft_x * hl_2 - fn_x * hw_2, gp2_z + ft_z * hl_2 - fn_z * hw_2),
                ]
                if all(_is_live_water(px_, pz_) for (px_, pz_) in q2):
                    _emit_water_band(sc, q2, 0.016, "RiffleFoamLightDE", uv_scale=0.7)

    # Cycle 7: 3 subtle rock clusters in wide basin / shallow reaches (ALL footprints strictly in live water)
    for bi_c, (rx_c, rz_c, rr_c, rh_c, bm_c) in enumerate((
        # basin A below the weir
        (1165.5, -6091.5, 0.32, 0.16, "WetSlateDE"), (1167.0, -6091.8, 0.28, 0.13, "MossStoneDE"),
        (1169.0, -6093.2, 0.34, 0.15, "BasaltWetDE"), (1168.2, -6093.6, 0.26, 0.11, "WetSlateDE"),
        # basin B diagonal channel
        (1188.5, -6097.3, 0.30, 0.14, "WetSlateDE"), (1189.4, -6096.4, 0.25, 0.11, "BasaltWetDE"),
        (1198.2, -6103.4, 0.27, 0.13, "MossStoneDE"),
        # upper reach shallow & downstream of footbridge
        (1105.2, -6035.4, 0.28, 0.14, "WetSlateDE"), (1106.6, -6035.3, 0.22, 0.11, "MossStoneDE"),
        (1135.5, -6074.6, 0.30, 0.14, "BasaltWetDE"), (1137.0, -6075.4, 0.28, 0.13, "WetSlateDE"),
    )):
        rr_chk = rr_c * 1.18
        ok_w = _is_live_water(rx_c, rz_c)
        for ak in range(8):
            ang = ak * math.tau / 8.0
            if not _is_live_water(rx_c + math.cos(ang) * rr_chk, rz_c + math.sin(ang) * rr_chk):
                ok_w = False
                break
        if not ok_w:
            continue
        _add_stream_boulder(sc, rx_c, rz_c, radius=rr_c, h=rh_c, seed=960 + bi_c, mat=bm_c,
                            base_y=sc.ground_y(rx_c, rz_c) - 0.15, sheen=True)

    # 3) Subtle narrow riffle wisps at 6 natural shallow spots (all corners strictly inside live water)
    for z_r in (-6063.0, -6055.0, -6045.0, -6113.0, -6123.0, -6141.0):
        run_c = _drusel_run_at(z_r)
        run_n = _drusel_run_at(z_r + 2.0)
        run_s = _drusel_run_at(z_r - 2.0)
        if not (run_c and run_n and run_s):
            continue
        xc = 0.5 * (run_c[0] + run_c[1])
        xn = 0.5 * (run_n[0] + run_n[1])
        xs_ = 0.5 * (run_s[0] + run_s[1])
        tx_, tz_ = xn - xs_, 4.0
        tl_ = math.hypot(tx_, tz_) or 1.0
        tx_, tz_ = tx_ / tl_, tz_ / tl_
        nx_, nz_ = -tz_, tx_
        hw_r = min(0.24, max(0.12, (run_c[1] - run_c[0]) * 0.14))
        hl_r = 0.46
        qxz = [
            (xc - tx_ * hl_r - nx_ * hw_r, z_r - tz_ * hl_r - nz_ * hw_r),
            (xc - tx_ * hl_r + nx_ * hw_r, z_r - tz_ * hl_r + nz_ * hw_r),
            (xc + tx_ * hl_r + nx_ * hw_r, z_r + tz_ * hl_r + nz_ * hw_r),
            (xc + tx_ * hl_r - nx_ * hw_r, z_r + tz_ * hl_r - nz_ * hw_r),
        ]
        _emit_water_band(sc, qxz, 0.022, "RiffleFoamLightDE", uv_scale=0.7)

    # 4) Wet-slate / basalt boulders & sedge reeds strictly along the real live stream banks
    boulder_specs = [
        (-6161.0, 1.0, 0.46, 0.34, "WetSlateDE"), (-6151.0, -1.0, 0.54, 0.40, "MossStoneDE"),
        (-6141.0, 1.0, 0.48, 0.36, "BasaltWetDE"), (-6131.0, -1.0, 0.56, 0.42, "WetSlateDE"),
        (-6121.0, 1.0, 0.52, 0.38, "MossStoneDE"), (-6111.0, -1.0, 0.46, 0.34, "WetSlateDE"),
        (-6101.0, 1.0, 0.58, 0.42, "BasaltWetDE"), (-6096.0, -1.0, 0.64, 0.46, "WetSlateDE"),
        (-6088.0, 1.0, 0.50, 0.36, "WetSlateDE"), (-6084.0, -1.0, 0.44, 0.32, "MossStoneDE"),
        (-6080.0, 1.0, 0.56, 0.40, "WetSlateDE"), (-6077.0, -1.0, 0.62, 0.44, "BasaltWetDE"),
        (-6075.0, 1.0, 0.50, 0.36, "WetSlateDE"), (-6072.0, -1.0, 0.58, 0.42, "MossStoneDE"),
        (-6068.0, 1.0, 0.46, 0.34, "WetSlateDE"), (-6063.0, -1.0, 0.50, 0.36, "BasaltWetDE"),
        (-6058.0, 1.0, 0.42, 0.30, "WetSlateDE"), (-6052.0, -1.0, 0.48, 0.34, "MossStoneDE"),
        (-6045.0, 1.0, 0.46, 0.32, "WetSlateDE"), (-6038.0, -1.0, 0.54, 0.38, "BasaltWetDE"),
        (-6034.0, 1.0, 0.50, 0.36, "WetSlateDE"), (-6031.0, -1.0, 0.46, 0.32, "MossStoneDE"),
    ]
    for bi, (zm, side, rr, rh, bmat) in enumerate(boulder_specs):
        run = _drusel_run_at(zm)
        if run is None:
            continue
        xb = run[0] if side < 0 else run[1]
        bx_ = xb + side * 0.06
        if sc.is_asphalt(bx_, zm) or not _in_block(sc, bx_, zm, 1.0):
            continue
        _add_stream_boulder(sc, bx_, zm, radius=rr, h=rh, seed=bi + 40, mat=bmat, sheen=(rr >= 0.46))
    reed_specs = [
        (-6158.0, -1.0), (-6146.0, 1.0), (-6136.0, -1.0), (-6126.0, 1.0), (-6116.0, -1.0),
        (-6106.0, 1.0), (-6098.0, -1.0), (-6086.0, 1.0), (-6082.0, -1.0), (-6078.0, 1.0),
        (-6074.0, -1.0), (-6070.0, 1.0), (-6065.0, -1.0), (-6060.0, 1.0), (-6054.0, -1.0),
        (-6048.0, 1.0), (-6041.0, -1.0), (-6036.0, 1.0), (-6032.0, -1.0),
    ]
    for ri, (zm, side) in enumerate(reed_specs):
        run = _drusel_run_at(zm)
        if run is None:
            continue
        xb = run[0] if side < 0 else run[1]
        rx_ = xb + side * 1.05
        if sc.is_asphalt(rx_, zm) or _is_live_water(rx_, zm) or not _in_block(sc, rx_, zm, 1.2):
            continue
        _add_stream_reeds(sc, rx_, zm, seed=ri + 80, spread=0.72, count=5)

    # 5) Timber footbridge across the real stream at (1130.5,-6073.2)
    bx, bz = 1130.5, -6073.2
    bdx, bdz = 0.316, 0.949
    yaw_b = math.atan2(-bdz, bdx)
    span = 8.3
    e1x, e1z = bx - bdx * span * 0.5, bz - bdz * span * 0.5
    e2x, e2z = bx + bdx * span * 0.5, bz + bdz * span * 0.5
    gy_c = sc.ground_y(bx, bz)
    gy_e1 = sc.ground_y(e1x, e1z)
    gy_e2 = sc.ground_y(e2x, e2z)
    deck_y = max(gy_c + 1.08, gy_e1 + 0.22, gy_e2 + 0.22)
    deck_thick = 0.26
    for lx_ab, g_end in ((-4.05, gy_e1), (4.05, gy_e2)):
        ax_w = bx + bdx * lx_ab
        az_w = bz + bdz * lx_ab
        gmin_ab = min(g_end, gy_c) - 1.1
        top_ab = deck_y - 0.10
        _add_box_local_rot(sc, ax_w, 0.5 * (gmin_ab + top_ab), az_w, 1.45, top_ab - gmin_ab, 2.85, yaw_b, "stone_wall_de", uv_scale=0.45)
        _add_box_local_rot(sc, ax_w, top_ab + 0.04, az_w, 1.65, 0.14, 3.05, yaw_b, "SandstoneTrimDE", uv_scale=0.45)
        px_w = bx + bdx * (lx_ab + (0.95 if lx_ab > 0 else -0.95))
        pz_w = bz + bdz * (lx_ab + (0.95 if lx_ab > 0 else -0.95))
        gy_p = sc.ground_y(px_w, pz_w)
        _add_box_local_rot(sc, px_w, gy_p - 0.16, pz_w, 2.1, 0.46, 2.65, yaw_b, "block_warm_de", uv_scale=0.45)
    _add_box_local_rot(sc, bx, deck_y - deck_thick * 0.5, bz, span, deck_thick, 2.24, yaw_b, "TimberDarkDE", uv_scale=0.5)
    for lx_r in (-2.0, 0.0, 2.0):
        rx_w = bx + bdx * lx_r
        rz_w = bz + bdz * lx_r
        _add_box_local_rot(sc, rx_w, deck_y + 0.03, rz_w, 0.22, 0.08, 2.30, yaw_b, "TimberDarkDE", skip_bottom=True)
    for oz in (-1.04, 1.04):
        for lx_p in (-3.95, -1.98, 0.0, 1.98, 3.95):
            px_w = bx + bdx * lx_p - bdz * oz
            pz_w = bz + bdz * lx_p + bdx * oz
            _add_box_local_rot(sc, px_w, deck_y + 0.52, pz_w, 0.16, 1.24, 0.16, yaw_b, "TimberDarkDE", skip_bottom=True)
        for r_y in (deck_y + 1.06, deck_y + 0.58):
            px_w = bx - bdz * oz
            pz_w = bz + bdx * oz
            _add_box_local_rot(sc, px_w, r_y, pz_w, span + 0.15, 0.11, 0.11, yaw_b, "TimberDarkDE")
        for phase in (-1.0, 1.0):
            for lx_c in (-2.95, -0.98, 0.98, 2.95):
                px_w = bx + bdx * lx_c - bdz * oz
                pz_w = bz + bdz * lx_c + bdx * oz
                _add_box_local_rot(sc, px_w, deck_y + 0.60, pz_w, 2.10, 0.06, 0.07, yaw_b + phase * 0.40, "TimberDarkDE")
    for lx_n in (-3.95, 3.95):
        for oz_n in (-1.04, 1.04):
            px_n = bx + bdx * lx_n - bdz * oz_n
            pz_n = bz + bdz * lx_n + bdx * oz_n
            _add_box_local_rot(sc, px_n, deck_y + 0.54, pz_n, 0.26, 1.16, 0.26, yaw_b, "SandstoneTrimDE", skip_bottom=True)
            _add_box_local_rot(sc, px_n, deck_y + 1.18, pz_n, 0.22, 0.26, 0.22, yaw_b, "LanternGlowDE", skip_bottom=True)
            _add_box_local_rot(sc, px_n, deck_y + 1.37, pz_n, 0.32, 0.08, 0.32, yaw_b, "ImperialRoofTileDE", skip_bottom=True)
    # Cycle 7: balustrade mid-span lantern posts on the Drusel timber footbridge (both rails)
    for oz_m in (-1.04, 1.04):
        for lx_m in (-1.98, 1.98):
            px_m = bx + bdx * lx_m - bdz * oz_m
            pz_m = bz + bdz * lx_m + bdx * oz_m
            _add_box_local_rot(sc, px_m, deck_y + 1.26, pz_m, 0.14, 0.56, 0.14, yaw_b, "SandstoneTrimDE", skip_bottom=True)
            _add_box_local_rot(sc, px_m, deck_y + 1.62, pz_m, 0.20, 0.20, 0.20, yaw_b, "LanternGlowDE", skip_bottom=True)
            _add_box_local_rot(sc, px_m, deck_y + 1.76, pz_m, 0.28, 0.07, 0.28, yaw_b, "ImperialRoofTileDE", skip_bottom=True)


# ---------------------------------------------------------------------------
# Church / CVJM / Kindergarten hero enhancements
# ---------------------------------------------------------------------------

def _add_evangelical_church_features(sc: MapScene, rec: dict) -> None:
    if not rec:
        return
    fr = rec["faces"][rec["main_edge"]]
    L = fr["L"]
    cx, cz = rec["cx"], rec["cz"]
    plinth = rec["plinth_top"]
    eave = rec["eave_y"]
    roof_h = rec["roof_h"]
    gmin = rec["gmin"]
    # Sandstone entrance portal on main facade
    uc = L * 0.5
    pw = 3.2
    if _face_out_clear(sc, fr, 0.62, 0.12):
        # Portal jambs, lintel, recessed doors
        for su in (uc - pw * 0.5 - 0.34, uc + pw * 0.5):
            _emit_face_quad(sc, fr, su, su + 0.34, plinth - 0.1, plinth + 3.6, 0.42, "SandstoneTrimDE", uv_scale=0.45)
        _emit_face_quad(sc, fr, uc - pw * 0.5 - 0.5, uc + pw * 0.5 + 0.5, plinth + 3.55, plinth + 4.15, 0.52, "SandstoneTrimDE", uv_scale=0.45)
        # Gabled portal pediment
        _emit_wquad(sc, [
            _fpt(fr, uc - pw * 0.5 - 0.55, plinth + 4.15, 0.48),
            _fpt(fr, uc + pw * 0.5 + 0.55, plinth + 4.15, 0.48),
            _fpt(fr, uc, plinth + 5.15, 0.48),
        ], "SandstoneTrimDE", out_hint_w=(fr["nx"], 0.0, fr["nz"]), uv_scale=0.45)
        # Timber double doors
        _emit_face_quad(sc, fr, uc - pw * 0.5 + 0.12, uc + pw * 0.5 - 0.12, plinth + 0.05, plinth + 3.30, 0.46, "TimberDarkDE", uv_scale=0.5)
        _emit_face_quad(sc, fr, uc - 0.06, uc + 0.06, plinth + 0.05, plinth + 3.30, 0.49, "SandstoneTrimDE", uv_scale=0.5)
        # Stone steps (embedded to ground)
        step_bot = gmin - 0.45
        for k in range(3):
            d0 = 0.10 + k * 0.34
            ytop = plinth - 0.12 * k
            _add_world_box(sc,
                _fpt(fr, uc - pw * 0.5 - 0.2, 0, d0)[0], step_bot, _fpt(fr, uc - pw * 0.5 - 0.2, 0, d0)[2],
                _fpt(fr, uc + pw * 0.5 + 0.2, 0, d0 + 0.34)[0], ytop, _fpt(fr, uc + pw * 0.5 + 0.2, 0, d0 + 0.34)[2],
                "ConcreteLightDE")
        # Round rose window above portal
        _emit_face_quad(sc, fr, uc - 1.15, uc + 1.15, plinth + 5.45, plinth + 7.45, 0.06, "SandstoneTrimDE", uv_scale=0.5)
        _emit_face_quad(sc, fr, uc - 0.92, uc + 0.92, plinth + 5.68, plinth + 7.22, 0.085, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98))

    # Belfry cupola + slate spire + gold cross on roof ridge (overlaps roof/wall so structurally supported)
    ridge_y = eave + roof_h
    cup_bot = ridge_y - 1.55
    cup_top = ridge_y + 1.35
    _add_box_local_rot(sc, cx, 0.5 * (cup_bot + cup_top), cz, 2.45, cup_top - cup_bot, 2.45, 0.0, "plaster_cream_de", uv_scale=0.42)
    # Louvered belfry openings on 4 sides
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        yaw_s = ang
        c_s, s_s = math.cos(yaw_s), math.sin(yaw_s)
        for sgn in (1.0,):
            _add_box_local_rot(sc, cx + 1.22 * s_s, ridge_y + 0.32, cz + 1.22 * c_s, 0.16, 1.15, 0.95, yaw_s + math.pi * 0.5, "TimberDarkDE")
    # Spire pyramid
    _add_oct_prism(sc, cx, cz, math.pi / 8.0, 1.85, 0.08, cup_top, cup_top + 3.15, "roof_slate_de", cap_top=False, uv_scale=0.45)
    # Gold cross (mast extends down inside belfry cupola so support chain stays <= 2 hops)
    lx, ly, lz = sc.to_local(cx, cup_bot + 0.5, cz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 6.35, 0.065, "GoldFinialDE", segs=8, cap_top=True)
    _add_box_local_rot(sc, cx, cup_top + 5.05, cz, 1.15, 0.10, 0.10, 0.0, "GoldFinialDE")


def _add_cvjm_features(sc: MapScene, rec: dict) -> None:
    if not rec:
        return
    plinth = rec["plinth_top"]
    eave = rec["eave_y"]
    fr = rec["faces"][rec["main_edge"]]
    L = fr["L"]
    uc = L * 0.5
    cx, cz = rec["cx"], rec["cz"]
    # Modern glazed entrance portal + canopy
    if _face_out_clear(sc, fr, 0.85, 0.14):
        _emit_face_quad(sc, fr, uc - 3.1, uc + 3.1, plinth + 0.10, plinth + 4.2, 0.12, "DarkMetalFrameDE", uv_scale=0.5)
        _emit_face_quad(sc, fr, uc - 2.85, uc + 2.85, plinth + 0.22, plinth + 4.02, 0.16, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98))
        for um in (-1.4, 0.0, 1.4):
            _emit_face_quad(sc, fr, uc + um - 0.05, uc + um + 0.05, plinth + 0.12, plinth + 4.1, 0.19, "DarkMetalFrameDE", uv_scale=0.5)
        # Cantilever glass/metal canopy above portal
        p0 = _fpt(fr, uc - 3.6, plinth + 4.35, 0.0)
        p1 = _fpt(fr, uc + 3.6, plinth + 4.35, 0.0)
        p2 = _fpt(fr, uc + 3.6, plinth + 4.20, 1.25)
        p3 = _fpt(fr, uc - 3.6, plinth + 4.20, 1.25)
        _emit_wquad(sc, [p0, p1, p2, p3], "ConcreteLightDE", force_up=True, uv_scale=0.45)
        _emit_wquad(sc, [p0, p1, p2, p3], "ConcreteLightDE", force_up=False, uv_scale=0.45)
        # Sign fascia "CVJM-HOCHSCHULE"
        _emit_face_quad(sc, fr, uc - 3.4, uc + 3.4, plinth + 4.55, plinth + 5.35, 0.22, SHOP_ATLAS_KEY, uv_rect=SHOP_UV["CVJM-HOCHSCHULE"])
        _emit_face_quad(sc, fr, uc - 3.5, uc + 3.5, plinth + 4.48, plinth + 5.42, 0.18, "DarkMetalFrameDE", uv_scale=0.5)
    # Large glazed vertical stair tower on front edge (proud 0.10m)
    st_u = L * 0.78
    if L > 18.0 and _face_out_clear(sc, fr, 0.16, 0.10):
        _emit_face_quad(sc, fr, st_u - 1.6, st_u + 1.6, plinth + 0.15, eave - 0.4, 0.08, "ConcreteLightDE", uv_scale=0.45)
        _emit_face_quad(sc, fr, st_u - 1.35, st_u + 1.35, plinth + 0.28, eave - 0.55, 0.115, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98))
        for k in range(1, rec["floors"] + 1):
            y_k = plinth + k * rec["floor_h"]
            _emit_face_quad(sc, fr, st_u - 1.35, st_u + 1.35, y_k - 0.10, y_k + 0.10, 0.13, "DarkMetalFrameDE", uv_scale=0.5)
    # Rooftop penthouse + campus terrace parapet accent
    _add_box_local_rot(sc, cx - 6.0, eave + 1.85, cz + 4.0, 8.2, 3.1, 6.4, 0.15, "plaster_grey_de", skip_bottom=True)
    _add_box_local_rot(sc, cx - 6.0, eave + 3.55, cz + 4.0, 8.6, 0.24, 6.8, 0.15, "ConcreteLightDE", skip_bottom=True)


def _add_kleine_stromer_features(sc: MapScene, rec: dict) -> None:
    if not rec:
        return
    fr = rec["faces"][rec["main_edge"]]
    L = fr["L"]
    uc = L * 0.5
    plinth = rec["plinth_top"]
    # Colorful kindergarten accent panels + sign fascia + play canopy
    if L >= 6.0:
        colors = ["AwningRedDE", "PlatformTactileYellowDE", "AwningBlueDE", "AwningGreenDE"]
        n_seg = 4
        for k in range(n_seg):
            u0 = L * 0.08 + (L * 0.84) * k / n_seg
            u1 = u0 + (L * 0.84) / n_seg - 0.15
            _emit_face_quad(sc, fr, u0, u1, plinth + 0.35, plinth + 1.25, 0.06, colors[k % len(colors)], uv_scale=0.5)
        _emit_face_quad(sc, fr, uc - 2.4, uc + 2.4, plinth + 2.95, plinth + 3.65, 0.18, SHOP_ATLAS_KEY, uv_rect=SHOP_UV["KLEINE STROMER"])
        _emit_face_quad(sc, fr, uc - 2.48, uc + 2.48, plinth + 2.89, plinth + 3.71, 0.14, "DarkMetalFrameDE", uv_scale=0.5)


# ---------------------------------------------------------------------------
# Hillside retaining walls
# ---------------------------------------------------------------------------

def _add_retaining_wall(sc: MapScene, pts_xz, height: float = 1.15, thick: float = 0.38, mat: str = "stone_wall_de", cap_mat: str = "SandstoneTrimDE") -> int:
    """Terrain-hugging hillside stone retaining wall clear of asphalt and buildings."""
    segs_added = 0
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg_l = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg_l < 0.5:
            continue
        nsub = max(1, int(math.ceil(seg_l / 2.6)))
        tx, tz = (b[0] - a[0]) / seg_l, (b[1] - a[1]) / seg_l
        nx, nz = -tz, tx
        for k in range(nsub):
            t0, t1 = k / float(nsub), (k + 1) / float(nsub)
            x0, z0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            x1, z1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            # Clear check against asphalt and collision boxes
            yaw_seg = math.atan2(-tz, tx)
            if (_ring_clear(sc, mx, mz, thick * 0.5 + 1.45)
                    and _ring_clear(sc, x0, z0, thick * 0.5 + 0.95)
                    and _ring_clear(sc, x1, z1, thick * 0.5 + 0.95)
                    and _rect_clear(sc, mx, mz, max(1.2, math.hypot(x1 - x0, z1 - z0)), thick + 0.55, math.degrees(yaw_seg), margin=0.25)):
                bad = False
                for cx_, cz_, hx_, hz_ in _scene_cbox_aabbs(sc):
                    if abs(mx - cx_) < hx_ + 0.9 and abs(mz - cz_) < hz_ + 0.9:
                        bad = True
                        break
                if not bad:
                    g0 = sc.ground_y(x0, z0)
                    g1 = sc.ground_y(x1, z1)
                    top0 = g0 + height
                    top1 = g1 + height
                    bot0 = g0 - 0.85
                    bot1 = g1 - 0.85
                    hw = thick * 0.5
                    # Front/back/top/coping
                    p0a = (x0 - nx * hw, bot0, z0 - nz * hw)
                    p0b = (x0 + nx * hw, bot0, z0 + nz * hw)
                    p1a = (x1 - nx * hw, bot1, z1 - nz * hw)
                    p1b = (x1 + nx * hw, bot1, z1 + nz * hw)
                    t0a = (p0a[0], top0, p0a[2]); t0b = (p0b[0], top0, p0b[2])
                    t1a = (p1a[0], top1, p1a[2]); t1b = (p1b[0], top1, p1b[2])
                    _emit_wquad(sc, [p0a, p1a, t1a, t0a], mat, out_hint_w=(-nx, 0.0, -nz), uv_scale=0.45)
                    _emit_wquad(sc, [p0b, p1b, t1b, t0b], mat, out_hint_w=(nx, 0.0, nz), uv_scale=0.45)
                    # Coping cap
                    cw = hw + 0.07
                    c0a = (x0 - nx * cw, top0, z0 - nz * cw)
                    c0b = (x0 + nx * cw, top0, z0 + nz * cw)
                    c1a = (x1 - nx * cw, top1, z1 - nz * cw)
                    c1b = (x1 + nx * cw, top1, z1 + nz * cw)
                    _emit_wquad(sc, [c0a, c1a, c1b, c0b], cap_mat, force_up=True, uv_scale=0.5)
                    _emit_wquad(sc, [t0a, t1a, c1a, c0a], cap_mat, out_hint_w=(-nx, 0.0, -nz), uv_scale=0.5)
                    _emit_wquad(sc, [t0b, t1b, c1b, c0b], cap_mat, out_hint_w=(nx, 0.0, nz), uv_scale=0.5)
                    segs_added += 1
    return segs_added


# ---------------------------------------------------------------------------
# Clear-placement & collision-box queries
# ---------------------------------------------------------------------------

def _scene_cbox_aabbs(sc: MapScene):
    out = []
    for b in sc.collision_boxes:
        ab = b.get("aabb")
        if ab and len(ab) == 4:
            cx_ = 0.5 * (ab[0] + ab[1])
            cz_ = 0.5 * (ab[2] + ab[3])
            out.append((cx_, cz_, 0.5 * (ab[1] - ab[0]), 0.5 * (ab[3] - ab[2])))
    return out


def _ring_clear(sc: MapScene, px: float, pz: float, r: float) -> bool:
    if sc.is_asphalt(px, pz) or _is_live_water(px, pz):
        return False
    for k in range(10):
        a = math.tau * k / 10.0
        for frac in (1.0, 0.6):
            qx, qz = px + math.cos(a) * r * frac, pz + math.sin(a) * r * frac
            if sc.is_asphalt(qx, qz) or _is_live_water(qx, qz):
                return False
    return True


def _rect_clear(sc: MapScene, cx: float, cz: float, sx: float, sz: float, yaw_deg: float, margin: float = 0.0) -> bool:
    hsx = 0.5 * (sx + 2.0 * margin)
    hsz = 0.5 * (sz + 2.0 * margin)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    nx = max(2, int(math.ceil(2.0 * hsx / 0.45)) + 1)
    nz = max(2, int(math.ceil(2.0 * hsz / 0.45)) + 1)
    for conv in (0, 1):
        for ix in range(nx):
            lx = -hsx + 2.0 * hsx * ix / (nx - 1)
            for iz in range(nz):
                lz = -hsz + 2.0 * hsz * iz / (nz - 1)
                if conv == 0:
                    wx = cx + lx * c - lz * s
                    wz = cz + lx * s + lz * c
                else:
                    wx = cx + lx * c + lz * s
                    wz = cz - lx * s + lz * c
                if sc.is_asphalt(wx, wz) or _is_live_water(wx, wz):
                    return False
    return True


def _cbox_clear(sc: MapScene, px: float, pz: float, radius: float, pad: float = 0.55) -> bool:
    for cx_, cz_, hx_, hz_ in _scene_cbox_aabbs(sc):
        if abs(px - cx_) < hx_ + radius + pad and abs(pz - cz_) < hz_ + radius + pad:
            return False
    return True


def _rect_cbox_clear(sc: MapScene, cx: float, cz: float, sx: float, sz: float, yaw_deg: float, pad: float = 0.45) -> bool:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    hx, hz = sx * 0.5 + pad, sz * 0.5 + pad
    for a in (-1.0, 0.0, 1.0):
        for b in (-1.0, 0.0, 1.0):
            px = cx + a * hx * c + b * hz * s
            pz = cz - a * hx * s + b * hz * c
            for cx_, cz_, chx_, chz_ in _scene_cbox_aabbs(sc):
                if abs(px - cx_) < chx_ + pad * 0.5 and abs(pz - cz_) < chz_ + pad * 0.5:
                    return False
    return True


def _in_block(sc: MapScene, tx: float, tz: float, pad: float = 1.0) -> bool:
    r = getattr(sc, "_ks_rect", None)
    if r is None:
        return True
    x0, x1, z0, z1 = r
    return (x0 + pad) <= tx <= (x1 - pad) and (z0 + pad) <= tz <= (z1 - pad)


def _find_clear_site(sc: MapScene, px: float, pz: float, r_foot: float, radii=(0.0, 1.8, 3.0, 4.5, 6.2, 8.2, 10.5), nring: int = 12):
    for rad in radii:
        n_k = nring if rad > 0 else 1
        for k in range(n_k):
            a = math.tau * k / nring
            tx, tz = px + math.cos(a) * rad, pz + math.sin(a) * rad
            if not _in_block(sc, tx, tz, 1.0):
                continue
            if _ring_clear(sc, tx, tz, r_foot) and _ring_clear(sc, tx, tz, r_foot * 1.45) and _cbox_clear(sc, tx, tz, r_foot, pad=0.45):
                return (tx, tz)
    return None


def _find_clear_rect(sc: MapScene, px: float, pz: float, sx: float, sz: float, yaw_deg: float, radii=(0.0, 1.6, 2.8, 4.2, 5.8, 7.5, 9.5, 11.5), nring: int = 16, prefer_shift: float = 0.0):
    # Optional lateral shift along local Z first
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    base_shifts = [(0.0, 0.0)]
    if abs(prefer_shift) > 1e-3:
        # shift perpendicular to local X (local Z maps to (sin, cos) in world XZ)
        base_shifts = [(prefer_shift * s, prefer_shift * c), (0.0, 0.0)]
    for shx, shz in base_shifts:
        for rad_m in radii:
            n_k = nring if rad_m > 0 else 1
            for k in range(n_k):
                a = math.tau * k / nring
                tx, tz = px + shx + math.cos(a) * rad_m, pz + shz + math.sin(a) * rad_m
                if not _in_block(sc, tx, tz, 1.5):
                    continue
                if _rect_clear(sc, tx, tz, sx, sz, yaw_deg, margin=0.28) and _rect_cbox_clear(sc, tx, tz, sx, sz, yaw_deg, pad=0.40):
                    return (tx, tz)
    return None


# ---------------------------------------------------------------------------
# Tram rails (RM_TramRailSteel), platforms, shelters, catenary, zebra
# ---------------------------------------------------------------------------

def _exact_road_y(fsb, x: float, z: float) -> float:
    ys = [y for m, y, _ in fsb.hits_at(x, z) if m == 0]
    if ys:
        return max(ys)
    return float(fsb.surface_y(x, z, mode="road"))


def _add_tram_rails(sc: MapScene, rect, tram_rails: list) -> int:
    """Lay embedded RM_TramRailSteel strips along FSB tramway rails inside block rect."""
    x0r, x1r, z0r, z1r = rect
    added = 0
    half_w = 0.068
    fsb = sc.fsb
    for rail in tram_rails:
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            ax, _, az = pts[i]
            bx, _, bz = pts[i + 1]
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0r <= mx < x1r and z0r < mz <= z1r):
                continue
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.25:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz * half_w, ux * half_w
            nsub = max(1, int(math.ceil(L / 2.2)))
            for k in range(nsub):
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                xa, za = ax + dx * t0, az + dz * t0
                xb, zb = ax + dx * t1, az + dz * t1
                corners = [
                    (xa + nx, za + nz), (xa - nx, za - nz),
                    (xb - nx, zb - nz), (xb + nx, zb + nz),
                ]
                locs = []
                valid = True
                for cx_, cz_ in corners:
                    if fsb.has_asphalt(cx_, cz_):
                        cy = _exact_road_y(fsb, cx_, cz_) + 0.018
                    else:
                        cy = float(fsb.surface_y(cx_, cz_, mode="max_ground")) + 0.014
                    locs.append(sc.to_local(cx_, cy, cz_))
                    if cy < -10000:
                        valid = False
                if valid:
                    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_TramRailSteel", uv_scale=1.0, force_up=True)
                    added += 1
    return added


def _add_tram_signal(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None) -> None:
    """Compact KVG/DÜW trackside tram signal (F0/F1 bar signal on slim mast)."""
    gy = float(base_y) if base_y is not None else footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.40)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = sc.to_local(wx, gy - 0.38, wz)[2]
    z_top = sc.to_local(wx, gy + 3.05, wz)[2]
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.34, 0.14, "ConcreteLightDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.30, z_top, 0.048, "GalvSteelDE", segs=8, cap_top=True)
    # dark signal housing
    head_y = gy + 2.56
    hx = wx + 0.17 * c
    hz = wz - 0.17 * s
    _add_box_local_rot(sc, hx, head_y, hz, 0.18, 0.72, 0.44, yaw, "plinth_dark_de", skip_bottom=True)
    # attachment clamp bracket bridging pole and housing
    _add_box_local_rot(sc, wx + 0.08 * c, head_y, wz - 0.08 * s, 0.16, 0.08, 0.08, yaw, "GalvSteelDE")
    _add_box_local_rot(sc, wx + 0.08 * c, head_y - 0.22, wz - 0.08 * s, 0.16, 0.06, 0.06, yaw, "GalvSteelDE")
    # white F0/F1 bars facing both +local X and -local X
    for sgn_f in (1.0, -1.0):
        fx = hx + (0.098 * sgn_f) * c
        fz = hz - (0.098 * sgn_f) * s
        for (dy_b, sx_b, sz_b) in ((0.17, 0.024, 0.26), (-0.16, 0.024, 0.09)):
            _add_box_local_rot(sc, fx + (0.014 * sgn_f) * c, head_y + dy_b, fz - (0.014 * sgn_f) * s, 0.022, 0.075, sz_b, yaw, "WhiteFrameDE")
    # small green-amber lens block side
    _add_box_local_rot(sc, hx + 0.02 * c, head_y - 0.05, hz - 0.02 * s, 0.20, 0.09, 0.12, yaw, "KVGFlagGreenDE", skip_bottom=True)


def _add_tram_platform(sc: MapScene, name: str, cx: float, cz: float, tx: float, tz: float, side_offset: float, blds=None, with_shelter: bool = True, lx_shifts=(0.0,), route: str = "4") -> bool:
    """Raised granite/block platform right alongside rails + tactile strip + rails + shelter + NVV pylon."""
    yaw_deg = math.degrees(math.atan2(-tz, tx))  # local X along track tangent
    yaw = math.radians(yaw_deg)
    nx, nz = -tz, tx  # track left normal
    plat_site = None
    off_cands = (side_offset, side_offset + 0.45, side_offset + 0.9, side_offset - 0.4,
                 5.8, 6.4, 7.0, 7.6, 8.2, 8.8, 9.4, 4.5, 3.6, 3.0, 2.4, 2.0)
    for lx_sh in lx_shifts:
        for sgn in (1.0, -1.0):
            for off in off_cands:
                px = cx + tx * lx_sh + nx * off * sgn
                pz = cz + tz * lx_sh + nz * off * sgn
                if _in_block(sc, px, pz, 4.35) and _rect_clear(sc, px, pz, 8.0, 2.0, yaw_deg, margin=0.30) and _rect_cbox_clear(sc, px, pz, 8.0, 2.0, yaw_deg, pad=0.35):
                    plat_site = (px, pz, off * sgn)
                    break
            if plat_site is not None:
                break
        if plat_site is not None:
            break
    if plat_site is None:
        return False
    px, pz, used_off = plat_site
    # Sample ground under 8.0 x 2.0 platform in both yaw conventions to get true envelope
    c, s = math.cos(yaw), math.sin(yaw)
    gvals = []
    for a in (-4.0, -2.0, 0.0, 2.0, 4.0):
        for b in (-1.0, 0.0, 1.0):
            for sxgn in (1.0, -1.0):
                wx = px + a * c + (b * s) * sxgn
                wz = pz - a * s + (b * c) * sxgn
                gvals.append(sc.ground_y(wx, wz))
    gmin_p = min(gvals)
    gmax_p = max(gvals)
    top_y = gmax_p + 0.24
    bot_y = gmin_p - 0.85
    # Platform base body (paving blocks)
    _add_box_local_rot(sc, px, 0.5 * (top_y + bot_y), pz, 8.0, top_y - bot_y, 2.0, yaw, "block_warm_de", uv_scale=0.45)
    # Top light concrete walking surface
    p0 = sc.to_local(px - 3.9 * c - 0.85 * s, top_y + 0.015, pz + 3.9 * s - 0.85 * c)
    p1 = sc.to_local(px + 3.9 * c - 0.85 * s, top_y + 0.015, pz - 3.9 * s - 0.85 * c)
    p2 = sc.to_local(px + 3.9 * c + 0.85 * s, top_y + 0.015, pz - 3.9 * s + 0.85 * c)
    p3 = sc.to_local(px - 3.9 * c + 0.85 * s, top_y + 0.015, pz + 3.9 * s + 0.85 * c)
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "ConcreteLightDE", uv_scale=0.5, force_up=True)
    # Track-side sandstone/granite coping strip (thickness 0.22, height 0.12)
    for sgn, sgn_v in ((1.0, 1.0), (1.0, -1.0), (-1.0, 1.0), (-1.0, -1.0)):
        pass
    # Determine track-side local Z sign: track center relative to platform is along -normal*used_off
    track_side_z = -1.0 if used_off > 0 else 1.0
    # In local box frame (wx=cx+lx*c+lz*s, wz=cz-lx*s+lz*c): local +Z maps to (s,c).
    # normal nx=-tz, nz=tx. Compare (s,c) with (nx,nz): since yaw=atan2(-tz,tx), cos=tx/1? Let's compute:
    # tx=cos(yaw), tz=-sin(yaw) => s=sin(yaw)=-tz, c=cos(yaw)=tx. So local +Z -> (-tz, tx) = +normal!
    # Thus track center is at local z = -used_off. If used_off>0, track is at negative local z.
    cop_z = track_side_z * 0.88
    _add_box_local_rot(sc, px + cop_z * s, top_y + 0.05, pz + cop_z * c, 7.95, 0.12, 0.24, yaw, "SandstoneTrimDE", uv_scale=0.5, skip_bottom=True)
    # Yellow tactile safety strip parallel to coping (0.42m wide)
    tact_z = track_side_z * 0.52
    q0 = (px + (-3.6) * c + (tact_z - 0.20) * s, top_y + 0.035, pz - (-3.6) * s + (tact_z - 0.20) * c)
    q1 = (px + 3.6 * c + (tact_z - 0.20) * s, top_y + 0.035, pz - 3.6 * s + (tact_z - 0.20) * c)
    q2 = (px + 3.6 * c + (tact_z + 0.20) * s, top_y + 0.035, pz - 3.6 * s + (tact_z + 0.20) * c)
    q3 = (px + (-3.6) * c + (tact_z + 0.20) * s, top_y + 0.035, pz + 3.6 * s + (tact_z + 0.20) * c)
    sc.mesh.add_quad_auto_uv(sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*q2), sc.to_local(*q3), "PlatformTactileYellowDE", uv_scale=0.5, force_up=True)
    # Back-edge safety railing (3 posts + top rail)
    rail_z = -track_side_z * 0.90
    for lx_p in (-3.7, 0.0, 3.7):
        _add_box_local_rot(sc, px + lx_p * c + rail_z * s, top_y + 0.52, pz - lx_p * s + rail_z * c, 0.07, 1.04, 0.07, yaw, "DarkMetalFrameDE", skip_bottom=True)
    _add_box_local_rot(sc, px + rail_z * s, top_y + 1.04, pz + rail_z * c, 7.6, 0.07, 0.07, yaw, "DarkMetalFrameDE", skip_bottom=True)
    _add_box_local_rot(sc, px + rail_z * s, top_y + 0.58, pz + rail_z * c, 7.6, 0.05, 0.05, yaw, "DarkMetalFrameDE", skip_bottom=True)
    # Register collision box for raised platform
    sc.register_collision_box(f"ks066_plat_{name}", "platform", px, pz, 8.0, 2.0, yaw_deg, gmin_p, 0.34)

    # KVG 2-bay glass shelter behind platform (further from tracks)
    if with_shelter and len(sc.mesh.verts) < V_CAP - 1500:
        sh_shift = -track_side_z * 2.35
        ssite = _find_clear_rect(sc, px, pz, 5.6, 2.1, yaw_deg, radii=(2.6, 3.6, 4.8, 6.2, 8.0), prefer_shift=sh_shift)
        if ssite is not None:
            try:
                sc.add_bus_shelter(ssite, yaw=yaw_deg, bays=2, style="de_glass_dark")
            except Exception:
                pass

    # NVV stop pylon near platform end
    if len(sc.mesh.verts) < V_CAP - 600:
        for lx_end in (4.9, -4.9, 5.8, -5.8, 3.2, -3.2):
            for z_off in (rail_z, track_side_z * 1.35):
                px_e = px + lx_end * c + z_off * s
                pz_e = pz - lx_end * s + z_off * c
                if _ring_clear(sc, px_e, pz_e, 0.72) and _cbox_clear(sc, px_e, pz_e, 0.55, pad=0.35):
                    by = footprint_min_ground_y(sc.fsb, px_e, pz_e, footprint_r=0.45) - 0.05
                    try:
                        furniture_de.add_nvv_stop_pylon(sc, (px_e, pz_e), yaw=yaw, base_y=by)
                        break
                    except Exception:
                        pass
            else:
                continue
            break
    # KVG stop flag + trackside tram signal at opposite platform ends (F0/F1)
    if len(sc.mesh.verts) < V_CAP - 260:
        for (lx_f, z_f, want_sig) in ((4.75, rail_z, False), (-4.75, track_side_z * 1.35, True), (-4.75, rail_z, False), (4.75, track_side_z * 1.35, True)):
            if len(sc.mesh.verts) > V_CAP - 220:
                break
            px_f = px + lx_f * c + z_f * s
            pz_f = pz - lx_f * s + z_f * c
            if not (_ring_clear(sc, px_f, pz_f, 0.42) and _cbox_clear(sc, px_f, pz_f, 0.45, pad=0.25)):
                continue
            by_f = footprint_min_ground_y(sc.fsb, px_f, pz_f, footprint_r=0.36) - 0.05
            try:
                if want_sig:
                    _add_tram_signal(sc, px_f, pz_f, yaw_deg=yaw_deg + 90.0, base_y=by_f)
                else:
                    _add_kvg_stop_flag(sc, px_f, pz_f, yaw_deg=yaw_deg, base_y=by_f, route=route)
            except Exception:
                pass
    return True


def _add_kvg_stop_flag(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None, label: int = 0, route: str = "4") -> None:
    """KVG green/white tram stop flag on a slim galvanized pole with crisp route-number plates."""
    gy = float(base_y) if base_y is not None else footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.40)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = sc.to_local(wx, gy - 0.38, wz)[2]
    z_top = sc.to_local(wx, gy + 3.35, wz)[2]
    # concrete foot + slim pole
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.34, 0.13, "ConcreteLightDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.30, z_top, 0.042, "GalvSteelDE", segs=8, cap_top=True)
    # KVG green flag plate (0.56 wide along local Z, 0.64 tall) + white inner H board
    plate_y = gy + 2.92
    hx = 0.18 * c
    hz = -0.18 * s
    _add_box_local_rot(sc, wx + hx, plate_y, wz + hz, 0.055, 0.66, 0.56, yaw, "KVGFlagGreenDE")
    # white inner face on both sides of flag
    for sgn_f in (-1.0, 1.0):
        fx = wx + (0.18 + 0.032 * sgn_f) * c
        fz = wz - (0.18 + 0.032 * sgn_f) * s
        px_ = s * 0.22
        pz_ = c * 0.22
        p0 = (fx - px_, plate_y - 0.24, fz - pz_)
        p1 = (fx + px_, plate_y - 0.24, fz + pz_)
        p2 = (fx + px_, plate_y + 0.24, fz + pz_)
        p3 = (fx - px_, plate_y + 0.24, fz - pz_)
        _emit_wquad(sc, [p0, p1, p2, p3], "WhiteFrameDE", out_hint_w=(c * sgn_f, 0.0, -s * sgn_f), uv_scale=0.5)
        # green H glyph style blocks on the white board
        for h_off in (-0.11, 0.11):
            qx_ = fx + c * 0.008 * sgn_f + s * h_off
            qz_ = fz - s * 0.008 * sgn_f + c * h_off
            _add_box_local_rot(sc, qx_, plate_y, qz_, 0.018, 0.30, 0.065, yaw, "KVGFlagGreenDE")
        _add_box_local_rot(sc, fx + c * 0.008 * sgn_f, plate_y, fz - s * 0.008 * sgn_f, 0.018, 0.065, 0.24, yaw, "KVGFlagGreenDE")
    # attachment brackets bridging pole and flag / sub-plate
    _add_box_local_rot(sc, wx + 0.09 * c, plate_y + 0.20, wz - 0.09 * s, 0.20, 0.05, 0.06, yaw, "GalvSteelDE")
    _add_box_local_rot(sc, wx + 0.09 * c, plate_y - 0.20, wz - 0.09 * s, 0.20, 0.05, 0.06, yaw, "GalvSteelDE")
    # small route sub-plate below flag (green backing + crisp KVG route-number plate on both faces)
    sub_y = gy + 2.38
    _add_box_local_rot(sc, wx + hx, sub_y, wz + hz, 0.05, 0.31, 0.35, yaw, "KVGFlagGreenDE")
    _add_box_local_rot(sc, wx + 0.09 * c, sub_y + 0.04, wz - 0.09 * s, 0.20, 0.05, 0.06, yaw, "GalvSteelDE")
    _add_box_local_rot(sc, wx + 0.09 * c, sub_y - 0.12, wz - 0.09 * s, 0.20, 0.05, 0.06, yaw, "GalvSteelDE")
    r_rect = ROUTE_UV.get(str(route), ROUTE_UV["4"])
    for sgn_r in (-1.0, 1.0):
        rfx = wx + (0.18 + 0.030 * sgn_r) * c
        rfz = wz - (0.18 + 0.030 * sgn_r) * s
        rp_ = s * 0.135
        rq_ = c * 0.135
        rp0 = (rfx - rp_, sub_y - 0.135, rfz - rq_)
        rp1 = (rfx + rp_, sub_y - 0.135, rfz + rq_)
        rp2 = (rfx + rp_, sub_y + 0.135, rfz + rq_)
        rp3 = (rfx - rp_, sub_y + 0.135, rfz - rq_)
        _emit_wquad(sc, [rp0, rp1, rp2, rp3], KVG_ROUTE_ATLAS_KEY, out_hint_w=(c * sgn_r, 0.0, -s * sgn_r), uv_rect=r_rect)
    _add_box_local_rot(sc, wx + 0.09 * c, sub_y, wz - 0.09 * s, 0.20, 0.05, 0.06, yaw, "GalvSteelDE")


def _safe_tram_flags(sc: MapScene, pts, route: str = "4") -> int:
    """Place grounded KVG tram stop flags at verified clear curb/pole spots."""
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 260:
            break
        if not _in_block(sc, px, pz, 1.0):
            continue
        site = _find_clear_site(sc, px, pz, 0.50, radii=(0.0, 1.0, 1.8, 2.6))
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.36) - 0.05
        try:
            _add_kvg_stop_flag(sc, tx, tz, yaw_deg=pyaw, base_y=by, route=route)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_catenary_corridor(sc: MapScene, corridor_pts, side_offset: float = 4.8, wire_h: float = 6.2) -> None:
    nodes = []
    mast_info = []
    for ci, (cx, cz) in enumerate(corridor_pts):
        cy = sc.ground_y(cx, cz)
        wire_y = cy + wire_h
        for ang_deg in (0, 90, 180, 270, 35, 145, 215, 325, 60, 120, 240, 300):
            dx = side_offset * math.cos(math.radians(ang_deg))
            dz = side_offset * math.sin(math.radians(ang_deg))
            mx, mz = cx + dx, cz + dz
            if not (404.0 < mx < 1896.0 and -6396.0 < mz < -5654.0):
                continue
            if (not _ring_clear(sc, mx, mz, 0.65)) or (not _cbox_clear(sc, mx, mz, 0.55, pad=0.4)):
                continue
            my = sc.ground_y(mx, mz)
            lx, ly, lz = sc.to_local(mx, my, mz)
            arm_y = max(my, cy) + wire_h + 0.14
            z_bot = sc.to_local(mx, my - 0.95, mz)[2]
            z_top = sc.to_local(mx, arm_y + 0.38, mz)[2]
            # Mast concrete foot + green steel mast
            sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.65, 0.21, "ConcreteLightDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.55, z_top, 0.095, "CatenaryMastGreenDE", segs=8, cap_top=True)
            arm_yaw = math.atan2(-(cz - mz), cx - mx)
            arm_len = side_offset + 0.85
            _add_box_local_rot(sc, (mx + cx) * 0.5, arm_y, (mz + cz) * 0.5, arm_len, 0.08, 0.08, arm_yaw, "CatenaryMastGreenDE", skip_bottom=True)
            _add_box_local_rot(sc, mx + (cx - mx) * 0.46, arm_y - 0.82, mz + (cz - mz) * 0.46, side_offset * 0.80 + 0.55, 0.055, 0.055, arm_yaw, "CatenaryMastGreenDE", skip_bottom=True)
            # Hanger rod from arm to contact wire
            _add_box_local_rot(sc, cx, wire_y + (arm_y - wire_y) * 0.5, cz, 0.045, max(0.15, arm_y - wire_y), 0.045, 0.0, "CatenaryMastGreenDE", skip_bottom=True)
            # Cycle 4: ceramic insulator stack at arm/wire junction + mast-top cap (overlapping mast/arm)
            ins_y1 = min(arm_y - 0.10, max(wire_y + 0.06, wire_y + 0.18))
            _add_box_local_rot(sc, cx, ins_y1, cz, 0.11, 0.12, 0.11, arm_yaw, "InsulatorCeramicDE", skip_bottom=True)
            _add_box_local_rot(sc, cx, max(wire_y + 0.02, ins_y1 - 0.13), cz, 0.08, 0.08, 0.08, arm_yaw, "InsulatorCeramicDE", skip_bottom=True)
            _add_box_local_rot(sc, mx, arm_y + 0.24, mz, 0.24, 0.12, 0.24, arm_yaw, "InsulatorCeramicDE", skip_bottom=True)
            nodes.append((cx, wire_y, cz))
            mast_info.append((mx, arm_y, mz, cx, cz, my))
            break
        else:
            nodes.append((cx, wire_y, cz))
    for i in range(len(nodes) - 1):
        ax, ay, az = nodes[i]
        bx, by, bz = nodes[i + 1]
        w0 = sc.to_local(ax, ay, az)
        w1 = sc.to_local(bx, by, bz)
        sc.mesh.add_quad_auto_uv(
            (w0[0], w0[1] - 0.028, w0[2] + 0.01),
            (w1[0], w1[1] - 0.028, w1[2] + 0.01),
            (w1[0], w1[1] + 0.028, w1[2] + 0.01),
            (w0[0], w0[1] + 0.028, w0[2] + 0.01),
            "WireDarkDE",
        )
        # Cycle 4: upper messenger wire parallel to contact wire + periodic droppers
        m0 = sc.to_local(ax, ay + 0.56, az)
        m1 = sc.to_local(bx, by + 0.56, bz)
        sc.mesh.add_quad_auto_uv(
            (m0[0], m0[1] - 0.022, m0[2] + 0.01),
            (m1[0], m1[1] - 0.022, m1[2] + 0.01),
            (m1[0], m1[1] + 0.022, m1[2] + 0.01),
            (m0[0], m0[1] + 0.022, m0[2] + 0.01),
            "WireDarkDE",
        )
        # Dropper wires connecting catenary messenger to contact wire at 1/3 and 2/3 span
        for frac in (0.34, 0.66):
            dx_ = ax + (bx - ax) * frac
            dy_ = ay + (by - ay) * frac
            dz_ = az + (bz - az) * frac
            d0 = sc.to_local(dx_, dy_, dz_)
            d1 = sc.to_local(dx_, dy_ + 0.56, dz_)
            sc.mesh.add_quad_auto_uv(
                (d0[0] - 0.016, d0[1], d0[2] + 0.01), (d0[0] + 0.016, d0[1], d0[2] + 0.01),
                (d1[0] + 0.016, d1[1], d1[2] + 0.01), (d1[0] - 0.016, d1[1], d1[2] + 0.01),
                "WireDarkDE",
            )
    # Cycle 4: span wires linking opposing masts across the tram corridor (every 3rd node)
    for i in range(0, len(mast_info), 3):
        mx1, ay1, mz1, cx1, cz1, my1 = mast_info[i]
        best = None
        best_d = 99.0
        for j in range(len(mast_info)):
            if i == j:
                continue
            mx2, ay2, mz2, cx2, cz2, my2 = mast_info[j]
            if abs(j - i) > 8:
                continue
            d = math.hypot(mx2 - mx1, mz2 - mz1)
            # Opposite masts are ~2*side_offset apart (8.5..11.5 m)
            if 2.0 * side_offset - 1.8 <= d <= 2.0 * side_offset + 2.0 and d < best_d:
                best_d = d
                best = (mx2, ay2, mz2)
        if best is None:
            continue
        mx2, ay2, mz2 = best
        # Span wire at messenger height connecting mt1->mt2
        s0 = sc.to_local(mx1, ay1 + 0.46, mz1)
        s1 = sc.to_local(mx2, ay2 + 0.46, mz2)
        # Perpendicular ribbon facing up/forward
        ddx, _, ddz = (s1[0] - s0[0]), 0.0, (s1[2] - s0[2])
        dl = math.hypot(ddx, ddz) or 1.0
        px_, pz_ = -ddz / dl * 0.022, ddx / dl * 0.022
        sc.mesh.add_quad_auto_uv(
            (s0[0] - px_, s0[1], s0[2] - pz_), (s1[0] - px_, s1[1], s1[2] - pz_),
            (s1[0] + px_, s1[1], s1[2] + pz_), (s0[0] + px_, s0[1], s0[2] + pz_),
            "WireDarkDE",
        )
        # Two small ceramic suspension insulators along the span wire near each mast (close enough for grounded support)
        for frac in (0.06, 0.94):
            ix_ = mx1 + (mx2 - mx1) * frac
            iy_ = ay1 + (ay2 - ay1) * frac + 0.46
            iz_ = mz1 + (mz2 - mz1) * frac
            _add_box_local_rot(sc, ix_, iy_ - 0.06, iz_, 0.075, 0.14, 0.075, 0.0, "InsulatorCeramicDE", skip_bottom=True)


def _add_rm_zebra(sc: MapScene, p0, p1, width: float = 3.0) -> None:
    """Asphalt-flush RM_WhiteStripeDE zebra stripes clipped to live GM_ASPHALT."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w_u = 0.50
    gap_u = 0.50
    margin_u = max(0.3, (L - 3.5) * 0.2)
    usable_u = max(1.0, L - 2.0 * margin_u)
    n_bars = max(2, int(usable_u / (bar_w_u + gap_u)))
    pitch_u = usable_u / n_bars
    nscan = max(4, int(math.ceil(W / 0.25)))
    ds = W / nscan
    margin_k = max(1, int(math.ceil(0.65 / ds)))
    for bi in range(n_bars):
        uc = margin_u + (bi + 0.5) * pitch_u
        ua = max(0.02, uc - bar_w_u * 0.5)
        ub = min(L - 0.02, uc + bar_w_u * 0.5)
        um = 0.5 * (ua + ub)
        osmask = []
        for k in range(nscan + 1):
            v = -W * 0.5 + k * ds
            osmask.append(sc.is_asphalt(x0 + ux * um + vx * v, z0 + uz * um + vz * v))
        best = None
        k = 0
        while k <= nscan:
            if not osmask[k]:
                k += 1
                continue
            k0 = k
            while k <= nscan and osmask[k]:
                k += 1
            k1 = k - 1
            if best is None or (k1 - k0) > (best[1] - best[0]):
                best = (k0, k1)
        if best is None:
            continue
        k0, k1 = best[0] + margin_k, best[1] - margin_k
        if k1 <= k0:
            continue
        va0 = -W * 0.5 + k0 * ds
        va1 = -W * 0.5 + k1 * ds
        if va1 - va0 < 0.6:
            continue
        nch = max(1, int(math.ceil((va1 - va0) / 0.42)))
        for ci in range(nch):
            cva = va0 + (va1 - va0) * ci / nch
            cvb = va0 + (va1 - va0) * (ci + 1) / nch
            corners = []
            for (u, v) in ((ua, cva), (ua, cvb), (ub, cvb), (ub, cva)):
                wx = x0 + ux * u + vx * v
                wz = z0 + uz * u + vz * v
                ry = _exact_road_y(sc.fsb, wx, wz) if sc.is_asphalt(wx, wz) else sc.road_y(wx, wz)
                corners.append(sc.to_local(wx, ry + 0.018, wz))
            sc.mesh.add_quad_auto_uv(corners[0], corners[1], corners[2], corners[3], "RM_WhiteStripeDE", force_up=True)


# ---------------------------------------------------------------------------
# Furniture, hedges, lamps, trees
# ---------------------------------------------------------------------------

def _dist_to_asphalt(sc: MapScene, px: float, pz: float, rmax: float = 5.5, step: float = 0.4) -> float:
    """Distance from (px,pz) to nearest live GM_ASPHALT within rmax (or rmax+1 if none)."""
    if sc.is_asphalt(px, pz):
        return 0.0
    d = step
    while d <= rmax:
        for k in range(12):
            a = math.tau * k / 12.0
            if sc.is_asphalt(px + math.cos(a) * d, pz + math.sin(a) * d):
                return d
        d += step
    return rmax + 1.0


def _find_curb_site(sc: MapScene, px: float, pz: float, r_foot: float, radii=(0.0, 1.6, 3.0, 4.5, 6.0), nring: int = 12):
    """Find a clear site right beside a paved asphalt curb (0.30..2.3 m from live GM_ASPHALT)."""
    for rad in radii:
        n_k = nring if rad > 0 else 1
        for k in range(n_k):
            a = math.tau * k / nring
            tx, tz = px + math.cos(a) * rad, pz + math.sin(a) * rad
            if not _in_block(sc, tx, tz, 1.0):
                continue
            if not (_ring_clear(sc, tx, tz, r_foot) and _ring_clear(sc, tx, tz, r_foot * 1.45) and _cbox_clear(sc, tx, tz, r_foot, pad=0.45)):
                continue
            da = _dist_to_asphalt(sc, tx, tz, rmax=r_foot + 2.2, step=0.35)
            if 0.30 <= da <= r_foot + 1.95:
                return (tx, tz)
    return None


def _add_park_bench_lean(sc: MapScene, wx: float, wz: float, yaw_deg: float, base_y: float, length: float = 1.80) -> None:
    """Compact German parkside bench (~160 verts vs 1344 mapkit): cast steel side frames, timber slats, stone feet."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    hl = length * 0.5
    # local -> world: wx + lx*c + lz*s, wz - lx*s + lz*c (matches _add_box_local_rot)
    def l2w(lx, lz):
        return (wx + lx * c + lz * s, wz - lx * s + lz * c)
    # 4 buried stone/plinth feet + 2 cast steel side frames
    for sx in (-hl + 0.16, hl - 0.16):
        for lz_f in (-0.20, 0.22):
            fx, fz = l2w(sx, lz_f)
            _add_box_local_rot(sc, fx, base_y + 0.05, fz, 0.14, 0.16, 0.14, yaw, "plinth_dark_de")
        # Side steel frame: front leg, rear slanted back upright, seat arm & armrest
        fx0, fz0 = l2w(sx, 0.20)
        _add_box_local_rot(sc, fx0, base_y + 0.25, fz0, 0.055, 0.52, 0.055, yaw, "DarkMetalFrameDE", skip_bottom=True)
        fx1, fz1 = l2w(sx, -0.22)
        _add_box_local_rot(sc, fx1, base_y + 0.50, fz1, 0.055, 0.96, 0.055, yaw, "DarkMetalFrameDE", skip_bottom=True)
        # Side seat rail + armrest rail
        mx_s, mz_s = l2w(sx, 0.0)
        _add_box_local_rot(sc, mx_s, base_y + 0.445, mz_s, 0.05, 0.05, 0.46, yaw, "DarkMetalFrameDE", skip_bottom=True)
        _add_box_local_rot(sc, mx_s, base_y + 0.66, mz_s, 0.045, 0.045, 0.48, yaw, "DarkMetalFrameDE", skip_bottom=True)
        # Armrest top slat
        ax_a, az_a = l2w(sx, 0.22)
        _add_box_local_rot(sc, ax_a, base_y + 0.69, az_a, 0.08, 0.045, 0.44, yaw, "TimberDarkDE", skip_bottom=True)
    # Seat slats (4) + backrest slats (3)
    seat_w = 0.47
    for lz_s in (-0.17, -0.055, 0.06, 0.175):
        px, pz = l2w(0.0, lz_s)
        _add_box_local_rot(sc, px, base_y + 0.485, pz, length - 0.08, 0.045, 0.095, yaw, "TimberDarkDE", skip_bottom=True)
    for dy_b, dz_b in ((0.64, -0.215), (0.78, -0.225), (0.91, -0.235)):
        px, pz = l2w(0.0, dz_b)
        _add_box_local_rot(sc, px, base_y + dy_b, pz, length - 0.08, 0.095, 0.045, yaw, "TimberDarkDE", skip_bottom=True)


def _safe_bench(sc: MapScene, pts) -> int:
    cnt = 0
    for bx, bz, byaw in pts:
        if len(sc.mesh.verts) > V_CAP - 240:
            break
        if not _in_block(sc, bx, bz, 1.5):
            continue
        site = _find_clear_site(sc, bx, bz, 1.15)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.95) - 0.05
        try:
            _add_park_bench_lean(sc, tx, tz, byaw, by, length=1.80)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_planter(sc: MapScene, pts) -> int:
    cnt = 0
    for i, (px, pz) in enumerate(pts):
        if len(sc.mesh.verts) > V_CAP - 500:
            break
        if not _in_block(sc, px, pz, 1.5):
            continue
        site = _find_clear_site(sc, px, pz, 1.10)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.90) - 0.06
        try:
            furniture_de.add_hex_concrete_planter(sc, (tx, tz), yaw=0.0, base_y=by, with_shrub=True, seed=int(abs(px)) % 97 + i)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_bollard(sc: MapScene, pts) -> int:
    """Place StVO drop-post bollard strictly along paved road curbs (never on park lawns/hillsides)."""
    cnt = 0
    for bx, bz in pts:
        if len(sc.mesh.verts) > V_CAP - 160:
            break
        if not _in_block(sc, bx, bz, 1.5):
            continue
        site = _find_curb_site(sc, bx, bz, 0.42, radii=(0.0, 1.5, 2.8, 4.2, 5.8, 7.5), nring=14)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.36) - 0.04
        try:
            furniture_de.add_stvo_bollard(sc, (tx, tz), yaw=0.0, base_y=by, style="drop_post")
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_flower_basket_stand(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None, with_sign: bool = False, sign_label: str = "", sign_side: float = 1.0) -> None:
    """Slim dark-metal retail street pole with twin hanging flower baskets and optional steel bracket sign (~210 verts)."""
    gy = float(base_y) if base_y is not None else footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.42)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def l2w(lx, lz):
        return (wx + lx * c + lz * s, wz - lx * s + lz * c)

    # Grounded cast-iron base collar + slim pole
    _add_box_local_rot(sc, wx, gy - 0.16 + 0.19, wz, 0.20, 0.38, 0.20, yaw, "plinth_dark_de", uv_scale=0.5)
    _add_box_local_rot(sc, wx, gy + 1.36, wz, 0.075, 2.74, 0.075, yaw, "DarkMetalFrameDE", skip_bottom=True)
    # Cross arm carrying two hanging baskets (along local X)
    arm_y = gy + 2.68
    _add_box_local_rot(sc, wx, arm_y, wz, 1.02, 0.055, 0.055, yaw, "DarkMetalFrameDE", skip_bottom=True)
    for lx_b in (-0.42, 0.42):
        bx_, bz_ = l2w(lx_b, 0.0)
        # Hanging chain / hook
        _add_box_local_rot(sc, bx_, arm_y - 0.16, bz_, 0.028, 0.32, 0.028, yaw, "GalvSteelDE", skip_bottom=True)
        # Wicker bowl (tapered octagonal prism) + dark iron rim
        by_b = arm_y - 0.60
        _add_oct_prism(sc, bx_, bz_, yaw, 0.17, 0.24, by_b - 0.10, by_b + 0.16, "WickerBasketDE", cap_top=False, cap_bot=False)
        _add_box_local_rot(sc, bx_, by_b + 0.17, bz_, 0.44, 0.045, 0.44, yaw, "DarkMetalFrameDE", skip_bottom=True)
        # Leafy foliage mound + bright red/pink flower clusters spilling over the rim
        _add_oct_prism(sc, bx_, bz_, yaw, 0.23, 0.15, by_b + 0.18, by_b + 0.39, "FlowerLeafGreenDE", cap_top=True)
        for k_f in range(4):
            ang = yaw + k_f * math.tau / 4.0 + 0.4
            fx_ = bx_ + math.cos(ang) * 0.15
            fz_ = bz_ + math.sin(ang) * 0.15
            _add_box_local_rot(sc, fx_, by_b + 0.40 + 0.05 * (k_f % 2), fz_, 0.17, 0.12, 0.17, ang, "FlowerPetalRedDE", skip_bottom=True)
        # Trailing leaf tuft on outer rim
        tx_, tz_ = l2w(lx_b + (0.20 if lx_b > 0 else -0.20), 0.0)
        _add_box_local_rot(sc, tx_, by_b + 0.20, tz_, 0.14, 0.26, 0.14, yaw, "FlowerLeafGreenDE", skip_bottom=True)
        _add_box_local_rot(sc, tx_, by_b + 0.33, tz_, 0.11, 0.10, 0.11, yaw, "FlowerPetalRedDE", skip_bottom=True)
    # Optional projecting steel shop blade bracket from the upper pole
    if with_sign:
        sy_ = gy + 2.22
        br_x = sign_side * 0.44
        _add_box_local_rot(sc, wx + (sign_side * 0.20) * c, sy_ + 0.30, wz - (sign_side * 0.20) * s, 0.50, 0.045, 0.045, yaw, "GalvSteelDE", skip_bottom=True)
        _add_box_local_rot(sc, wx + (sign_side * 0.20) * c, sy_ - 0.20, wz - (sign_side * 0.20) * s, 0.50, 0.045, 0.045, yaw, "GalvSteelDE", skip_bottom=True)
        # Diagonal brace
        _add_box_local_rot(sc, wx + (sign_side * 0.16) * c, sy_ + 0.18, wz - (sign_side * 0.16) * s, 0.36, 0.035, 0.035, yaw + sign_side * 0.78, "GalvSteelDE", skip_bottom=True)
        # Small double-sided sign board at the arm end
        sx_w, sz_w = l2w(sign_side * 0.42, 0.0)
        _add_box_local_rot(sc, sx_w, sy_ + 0.05, sz_w, 0.055, 0.42, 0.66, yaw, "DarkMetalFrameDE", skip_bottom=True)
        label_key = sign_label if sign_label in SHOP_UV else SHOP_ATLAS_LABELS[0][0]
        s_rect = SHOP_UV[label_key]
        for sgn_f in (-1.0, 1.0):
            fx = sx_w + 0.030 * c * sgn_f
            fz = sz_w - 0.030 * s * sgn_f
            px_ = s * 0.30
            pz_ = c * 0.30
            p0 = (fx - px_, sy_ - 0.15, fz - pz_)
            p1 = (fx + px_, sy_ - 0.15, fz + pz_)
            p2 = (fx + px_, sy_ + 0.25, fz + pz_)
            p3 = (fx - px_, sy_ + 0.25, fz - pz_)
            _emit_wquad(sc, [p0, p1, p2, p3], SHOP_ATLAS_KEY, out_hint_w=(c * sgn_f, 0.0, -s * sgn_f), uv_rect=s_rect)


def _safe_baskets(sc: MapScene, pts, with_sign_list=None) -> int:
    """Place grounded flower-basket retail poles along paved curbs (verified clear of asphalt/buildings/water)."""
    cnt = 0
    for i, (bx, bz, byaw) in enumerate(pts):
        if len(sc.mesh.verts) > V_CAP + 1700:
            break
        if not _in_block(sc, bx, bz, 1.5):
            continue
        site = _find_curb_site(sc, bx, bz, 0.56, radii=(0.0, 1.5, 2.8, 4.2, 5.8), nring=14)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.46) - 0.05
        try:
            ws = bool(with_sign_list and i < len(with_sign_list) and with_sign_list[i]) if with_sign_list else (i == 0)
            _add_flower_basket_stand(sc, tx, tz, yaw_deg=byaw, base_y=by, with_sign=ws,
                                     sign_label=CORRIDOR_SHOPS[(i * 5 + int(abs(bx))) % len(CORRIDOR_SHOPS)][0],
                                     sign_side=(1.0 if i % 2 == 0 else -1.0))
            cnt += 1
        except Exception:
            pass
    return cnt


# Pre-validated flat curbside parking positions (exact wheel-ground check, asphalt-clear collision box,
# building-clear footprint): (wx, wz, blender_yaw_deg, style)
PARKED_CAR_SITES = {
    # Cycle 4 sites retained (where in-block and flat)
    "se_brabanter_n": [
        (1529.90, -6241.10, 120.4, "wagon"),
        (1526.20, -6246.10, 127.0, "sedan"),
        (1498.00, -6291.00, 255.1, "wagon"),
        # Cycle 6 verified curbside pockets
        (1495.40, -6285.93, 131.8, "sedan"),
        (1511.90, -6257.79, 215.4, "wagon"),
        (1507.27, -6264.29, 215.4, "sedan"),
        # Cycle 7 verified curbside pockets
        (1436.00, -6342.00, 238.6, "sedan"),
        (1486.00, -6276.00, 131.8, "sedan"),
        (1472.00, -6320.00, 238.6, "sedan"),
        (1592.00, -6306.00, -167.9, "sedan"),
        (1454.00, -6332.00, 238.6, "sedan"),
        (1460.00, -6328.00, 238.6, "sedan"),
        (1462.00, -6304.00, 238.6, "sedan"),
        # Cycle 8 verified curbside pockets
        (1477.50, -6317.50, 238.6, "sedan"),
        (1477.50, -6296.50, 238.0, "sedan"),
        (1482.00, -6293.50, 238.0, "sedan"),
        (1485.00, -6310.00, 238.0, "sedan"),
        (1489.50, -6307.00, 238.0, "sedan"),

        # Cycle 9 verified curbside pockets
        (1478.00, -6316.00, 238.6, "sedan"),

        # Cycle 10 verified curbside pockets
        (1510.14, -6261.46, 125.4, "sedan"),

    ],
    "se_brabanter_s": [
        (1542.50, -6221.50, 120.4, "sedan"),
        (1535.30, -6233.30, 120.4, "wagon"),
        (1530.50, -6115.50, 49.9, "sedan"),
        (1531.00, -6107.00, 45.0, "sedan"),
        # Cycle 6 verified curbside pockets
        (1418.21, -6089.78, 219.2, "sedan"),
        (1401.36, -6085.29, 309.2, "wagon"),
        (1406.16, -6103.79, 222.2, "sedan"),
        (1384.60, -6103.90, 312.2, "sedan"),
        (1379.72, -6109.30, 312.2, "wagon"),
        (1389.06, -6122.67, 222.2, "sedan"),
        (1384.17, -6128.06, 222.2, "wagon"),
        (1369.42, -6119.61, 222.2, "sedan"),
        # Cycle 7 verified curbside pockets
        (1518.00, -6108.00, 48.9, "sedan"),
        (1424.00, -6090.00, 129.2, "sedan"),
        (1508.00, -6104.00, 87.4, "sedan"),
        (1520.00, -6088.00, 34.0, "sedan"),
        # Cycle 8 verified curbside pockets
        (1326.00, -6142.50, 129.9, "sedan"),
        (1357.50, -6126.00, 222.2, "sedan"),
        (1360.50, -6121.50, 132.2, "sedan"),
        (1389.00, -6127.50, 132.2, "sedan"),
        (1426.50, -6084.00, 129.2, "sedan"),
        (1440.00, -6184.50, -49.7, "sedan"),
        (1455.00, -6166.50, -49.7, "sedan"),

        # Cycle 9 verified curbside pockets
        (1464.00, -6156.00, -49.7, "sedan"),
        (1476.00, -6118.50, -49.7, "sedan"),

    ],
    "se_kurhaus_sued": [
        (1786.50, -6385.50, 129.2, "sedan"),
        (1701.00, -6159.00, 225.0, "sedan"),
        (1722.00, -6156.00, 225.0, "wagon"),
        (1725.00, -6177.00, 180.0, "wagon"),
        (1737.00, -6165.00, 135.0, "sedan"),
        # Cycle 6 verified curbside pockets
        (1881.18, -6292.13, 319.8, "sedan"),
        (1710.35, -6134.11, 242.3, "wagon"),
        (1704.03, -6137.42, 242.3, "sedan"),
        (1683.46, -6149.25, 276.1, "sedan"),
        (1734.74, -6153.55, 149.9, "wagon"),
        (1794.51, -6394.04, 219.2, "sedan"),
        (1892.38, -6286.89, 320.4, "wagon"),
        # Cycle 7 verified curbside pockets
        (1778.00, -6396.00, 128.1, "sedan"),
        (1798.00, -6350.00, -64.5, "sedan"),
        # Cycle 8 verified curbside pockets
        (1701.50, -6131.50, 242.3, "sedan"),
        (1731.50, -6173.50, 219.5, "sedan"),
        (1737.50, -6158.50, 59.9, "sedan"),
        (1821.50, -6371.50, -50.5, "sedan"),
        (1859.00, -6289.00, -40.2, "wagon"),

        # Cycle 11 verified curbside pockets
        (1786.30, -6381.46, -154.5, "sedan"),
        (1729.83, -6149.53, 227.1, "sedan"),

    ],
    "ne_kw_mid": [
        (1552.50, -5853.50, 295.2, "sedan"),
        (1588.00, -5869.00, 315.0, "sedan"),
        (1589.50, -5876.50, 202.5, "wagon"),
        (1541.50, -5856.50, 0.0, "sedan"),
        # Cycle 7 verified curbside pockets
        (1334.00, -5902.00, -60.4, "sedan"),
        (1356.00, -5900.00, -60.4, "sedan"),
        (1332.00, -5908.00, -53.9, "sedan"),
        (1340.00, -5924.00, -53.9, "sedan"),
        (1338.00, -5896.00, -60.4, "sedan"),
        (1354.00, -5906.00, 29.6, "sedan"),
        # Cycle 8 verified curbside pockets
        (1323.00, -5919.50, -53.9, "sedan"),
        (1359.00, -5894.00, -60.4, "sedan"),
        (1372.50, -5856.50, 37.7, "sedan"),
        (1383.00, -5862.50, 37.7, "sedan"),
        (1386.00, -5858.00, 37.7, "sedan"),
        (1518.00, -5919.50, 197.0, "sedan"),
        (1518.00, -5915.00, 107.0, "sedan"),
        (1528.50, -5858.00, -1.5, "sedan"),

        # Cycle 9 verified curbside pockets
        (1536.00, -5858.00, 88.5, "sedan"),
        (1546.50, -5858.00, -1.5, "sedan"),
        (1554.00, -5847.50, 0.1, "sedan"),

    ],
    "ne_kw_nord": [
        (1324.00, -5665.00, 90.0, "sedan"),
        (1324.00, -5659.00, 90.0, "wagon"),
        (1501.00, -5764.00, 239.9, "sedan"),
        (1555.00, -5701.00, 270.0, "wagon"),
        # Cycle 6 verified curbside pockets
        (1418.28, -5741.64, 112.1, "sedan"),
        (1388.65, -5685.38, 205.6, "wagon"),
        (1384.93, -5691.54, 295.6, "sedan"),
        (1381.83, -5697.99, 295.6, "sedan"),
        (1378.74, -5704.45, 295.6, "wagon"),
        (1376.28, -5711.21, 205.6, "sedan"),
        (1373.19, -5717.66, 205.6, "wagon"),
        (1370.10, -5724.12, 205.6, "sedan"),
        # Cycle 7 verified curbside pockets
        (1552.00, -5722.00, -86.3, "sedan"),
        (1552.00, -5716.00, -86.3, "sedan"),
        (1554.00, -5710.00, -86.3, "sedan"),
        (1562.00, -5710.00, -86.3, "sedan"),
        (1360.00, -5672.00, 103.1, "sedan"),
        # Cycle 8 verified curbside pockets
        (1326.00, -5654.00, 109.9, "sedan"),
        (1333.50, -5757.50, 34.5, "sedan"),
        (1347.00, -5739.50, 34.5, "sedan"),
        (1348.50, -5760.50, 34.5, "sedan"),
        (1351.50, -5756.00, 34.5, "sedan"),
        (1423.50, -5730.50, 112.1, "sedan"),

    ],
    "ne_kurhaus_ost_m": [
        (1690.50, -5815.50, 113.6, "sedan"),
        (1742.50, -5815.50, 102.4, "wagon"),
        (1668.00, -5824.00, 270.0, "sedan"),
        (1680.00, -5791.00, 284.9, "wagon"),
        (1698.00, -5794.00, 135.0, "sedan"),
        (1710.00, -5896.00, 180.0, "wagon"),
        (1749.00, -5827.00, 90.0, "sedan"),
        # Cycle 7 verified curbside pockets
        (1752.00, -5822.00, 192.4, "sedan"),
        (1668.00, -5804.00, -69.8, "sedan"),
        # Cycle 9 verified curbside pockets
        (1636.00, -5862.00, -90.2, "sedan"),
        (1640.00, -5802.00, -90.5, "sedan"),
        (1678.00, -5866.00, 11.8, "sedan"),
        (1700.00, -5886.00, -85.9, "sedan"),

    ],
    "ne_kurhaus_west": [
        (1404.50, -5978.00, 120.0, "sedan"),
        (1408.00, -5971.00, 115.0, "sedan"),
        (1394.00, -5964.00, 295.0, "sedan"),
        (1380.00, -6013.00, 120.0, "wagon"),
        (1366.00, -6027.00, 150.0, "sedan"),
        (1492.00, -5974.50, 115.0, "wagon"),
        (1460.50, -6002.50, 300.0, "sedan"),
        # Cycle 6 verified curbside pockets
        (1477.58, -5968.59, 294.1, "sedan"),
        (1493.07, -5979.51, 294.1, "wagon"),
        (1477.50, -6005.44, 299.5, "sedan"),
        (1463.66, -5997.61, 299.5, "sedan"),
        # Cycle 8 verified curbside pockets
        (1323.00, -5949.50, -53.9, "sedan"),
        (1324.50, -5945.00, -53.9, "sedan"),
        (1329.00, -5942.00, -53.9, "sedan"),
        (1330.50, -5937.50, -53.9, "sedan"),
        (1332.00, -6062.00, -45.0, "sedan"),
        (1335.00, -5934.50, 36.1, "sedan"),

        # Cycle 9 verified curbside pockets
        (1357.50, -6011.00, -44.8, "sedan"),

        # Cycle 11 verified curbside pockets
        (1490.48, -5982.61, 114.1, "sedan"),
        (1476.84, -6009.86, 119.5, "sedan"),
        (1465.75, -6029.44, 119.5, "sedan"),

    ],
    "ne_kurhaus_ost_n": [
        (1688.50, -5767.50, 107.9, "sedan"),
        (1708.50, -5767.50, 114.6, "wagon"),
        (1698.00, -5740.00, 270.0, "sedan"),
        # Cycle 7 verified curbside pockets
        (1718.00, -5762.00, -69.8, "sedan"),
        (1720.00, -5756.00, -64.1, "sedan"),
        (1714.00, -5774.00, -69.8, "sedan"),
        (1716.00, -5768.00, -69.8, "sedan"),
        (1816.00, -5776.00, -71.2, "sedan"),
        (1722.00, -5750.00, -64.1, "sedan"),
        # Cycle 8 verified curbside pockets
        (1640.00, -5720.00, -90.5, "sedan"),
        (1667.00, -5658.50, 92.2, "sedan"),

        # Cycle 9 verified curbside pockets
        (1802.00, -5776.00, -71.2, "sedan"),

        # Cycle 10 verified curbside pockets
        (1714.93, -5774.98, -69.8, "sedan"),
        (1713.34, -5771.20, -69.8, "sedan"),
        (1717.00, -5769.35, -69.8, "sedan"),

        # Cycle 11 verified curbside pockets
        (1722.13, -5745.11, -64.1, "sedan"),

    ],
    "ne_kurhaus_ost_s": [
        (1702.50, -6011.50, 182.6, "sedan"),
        (1719.00, -6004.00, 59.9, "sedan"),
        (1691.50, -6002.50, 337.5, "wagon"),
        # Cycle 7 verified curbside pockets
        (1616.00, -5964.00, 91.6, "sedan"),
        (1862.00, -5990.00, 191.3, "sedan"),
        # Cycle 9 verified curbside pockets
        (1614.00, -5942.00, 91.6, "sedan"),
        (1878.00, -6032.00, 186.8, "sedan"),
        (1880.00, -6014.00, 186.8, "sedan"),

        # Cycle 11 verified curbside pockets
        (1891.67, -5935.82, 191.3, "sedan"),
        (1874.22, -5938.45, 191.3, "sedan"),
        (1873.04, -5944.34, 191.3, "sedan"),
        (1871.86, -5950.22, 191.3, "sedan"),

    ],
    "nc_druseltal_n": [
        (1086.50, -5723.50, 81.0, "sedan"),
        (1076.50, -5727.50, 81.0, "wagon"),
        (1156.50, -5737.50, 210.3, "sedan"),
        (1160.50, -5723.50, 120.3, "wagon"),
        (1071.00, -5674.00, 225.0, "sedan"),
        (1077.00, -5674.00, 180.0, "wagon"),
        (1077.00, -5719.00, 315.0, "sedan"),
        (1164.00, -5734.00, 120.1, "sedan"),
        (1173.00, -5719.00, 135.0, "wagon"),
        # Cycle 6 verified curbside pockets
        (1213.32, -5756.46, 207.5, "sedan"),
        (1209.97, -5762.90, 297.5, "wagon"),
        (1206.62, -5769.33, 297.5, "sedan"),
        (1215.95, -5786.47, 207.5, "sedan"),
        # Cycle 7 verified curbside pockets
        (1188.00, -5836.00, 125.9, "sedan"),
        (1210.00, -5802.00, 117.5, "sedan"),
        # Cycle 8 verified curbside pockets
        (1074.50, -5738.00, 77.3, "sedan"),
        (1074.50, -5733.50, 77.3, "sedan"),
        (1076.00, -5744.00, 167.3, "sedan"),
        (1091.00, -5732.00, 77.3, "sedan"),

    ],
    "nc_druseltal_s": [
        (1162.50, -6001.50, 135.0, "wagon"),
        (1170.50, -5851.50, 135.0, "sedan"),
        (1304.50, -5945.50, 315.0, "sedan"),
        (1314.50, -5957.50, 135.0, "wagon"),
        # Cycle 6 verified curbside pockets
        (1170.36, -5856.60, 223.2, "sedan"),
        (1156.28, -5843.40, 223.2, "wagon"),
        (1161.30, -5860.63, 323.1, "sedan"),
        (1154.96, -5865.38, 323.1, "sedan"),
        (1148.63, -5870.13, 323.1, "wagon"),
        (1141.46, -5875.18, 329.2, "sedan"),
        (1134.46, -5879.35, 329.2, "wagon"),
        (1127.46, -5883.52, 329.2, "sedan"),
        # Cycle 7 verified curbside pockets
        (1198.00, -5928.00, -35.8, "sedan"),
        (1120.00, -5890.00, 156.2, "sedan"),
        (1308.00, -5940.00, -53.9, "sedan"),
        # Cycle 8 verified curbside pockets
        (1079.00, -5904.00, 263.3, "sedan"),
        (1125.50, -5889.00, 149.2, "sedan"),

    ],
    "sc_linden_south": [
        (1078.50, -6263.50, 135.0, "sedan"),
        (1109.50, -6284.50, 315.0, "wagon"),
        # Cycle 6 verified curbside pockets
        (1105.36, -6295.46, 131.6, "sedan"),
        (1112.21, -6298.33, 131.6, "wagon"),
        (1175.82, -6353.79, 221.6, "sedan"),
        (1178.37, -6361.52, 131.6, "sedan"),
        # Cycle 7 verified curbside pocket
        (1098.00, -6388.00, 129.4, "sedan"),
        # Cycle 8 verified curbside pockets
        (1173.50, -6359.50, 41.6, "sedan"),

        # Cycle 10 verified curbside pockets
        (1176.08, -6357.75, 41.6, "sedan"),

        # Cycle 11 verified curbside pockets
        (1108.40, -6298.42, 131.6, "sedan"),

    ],
    "sc_drusel_quay": [
        (1280.50, -6088.50, 332.2, "sedan"),
        # Cycle 6 verified curbside pockets
        (1155.62, -6163.08, 129.2, "wagon"),
        (1292.14, -6078.63, 135.0, "sedan"),
        (1296.74, -6073.06, 45.0, "sedan"),
        # Cycle 11 verified curbside pockets
        (1312.95, -6082.02, 45.0, "sedan"),
        (1300.59, -6067.52, -45.0, "sedan"),
        (1304.83, -6063.28, 45.0, "sedan"),
        (1309.08, -6059.04, 45.0, "sedan"),

    ],
    "nw_cvjm_hillside": [
        (1007.00, -5911.00, 75.1, "sedan"),
        # Cycle 6 verified curbside pockets
        (1009.32, -6062.79, 354.4, "wagon"),
        (1016.85, -5909.48, 353.3, "sedan"),
        (931.81, -5748.11, 80.9, "sedan"),
        (937.66, -5737.26, 80.9, "wagon"),
        (970.31, -5727.90, 80.9, "sedan"),
        (965.98, -5682.65, 353.4, "sedan"),
        # Cycle 10 verified curbside pockets
        (843.86, -6035.39, -99.3, "sedan"),
        (842.89, -6029.47, -99.3, "sedan"),
        (851.13, -6026.60, -99.3, "sedan"),

    ],
    "sw_anthoni_hillside": [
        (886.50, -6323.50, 93.3, "sedan"),
        (998.00, -6303.00, 255.1, "sedan"),
        # Cycle 7 verified curbside pockets
        (848.00, -6344.00, -90.3, "sedan"),
        (526.00, -6382.00, 63.4, "sedan"),
        (526.00, -6376.00, 100.5, "sedan"),
        (530.00, -6352.00, 190.5, "sedan"),
        (842.00, -6272.00, -95.1, "sedan"),
        (918.00, -6376.00, 20.2, "sedan"),
        # Cycle 9 verified curbside pockets
        (526.00, -6370.00, 190.5, "sedan"),
        (528.00, -6358.00, 190.5, "sedan"),
        (532.00, -6346.00, 197.3, "sedan"),
        (538.00, -6368.00, 190.5, "sedan"),
        (542.00, -6356.00, 197.3, "sedan"),
        (554.00, -6388.00, 137.7, "sedan"),
        (830.00, -6278.00, 84.9, "sedan"),
        (832.00, -6302.00, -5.1, "sedan"),

        # Cycle 10 verified curbside pockets
        (528.21, -6374.29, 100.5, "sedan"),
        (528.03, -6382.00, 63.4, "sedan"),
        (528.30, -6385.22, 63.4, "sedan"),

        # Cycle 11 verified curbside pockets
        (541.98, -6347.26, 197.3, "sedan"),
        (539.08, -6353.41, 10.5, "sedan"),
        (538.26, -6357.84, 10.5, "sedan"),
        (538.26, -6363.94, 190.5, "sedan"),

    ],
    "sw_mulang_chinoiserie": [
        (912.50, -6105.50, 286.4, "sedan"),
        (886.50, -6157.50, 286.4, "sedan"),
        (840.00, -6253.00, 30.1, "sedan"),
        (897.00, -6154.00, 90.0, "sedan"),
        (900.00, -6145.00, 135.0, "wagon"),
        (912.00, -6097.00, 90.0, "sedan"),
        # Cycle 10 verified curbside pockets
        (820.57, -6167.27, -63.1, "sedan"),

        # Cycle 11 verified curbside pockets
        (828.06, -6171.06, -63.1, "sedan"),
        (830.77, -6165.71, -63.1, "sedan"),
        (824.41, -6160.80, -63.1, "sedan"),
        (833.49, -6160.36, -63.1, "sedan"),

    ],
}

CAR_COLORS = [
    (192, 195, 198), (30, 34, 40), (128, 34, 32), (34, 66, 118),
    (208, 204, 192), (62, 70, 76), (150, 152, 156), (44, 82, 58),
]


def _add_safe_parked_cars(sc: MapScene, key: str) -> int:
    """Seat parked cars flush on flat curbside pockets validated against live FSB terrain/asphalt."""
    sites = PARKED_CAR_SITES.get(key) or []
    placed = 0
    for (wx, wz, yaw_deg, style) in sites:
        if len(sc.mesh.verts) > V_CAP + 800:
            break
        # skip sites outside this block rect (each site belongs to exactly one GLB)
        r_blk = getattr(sc, "_ks_rect", None)
        if r_blk is not None:
            bx0, bx1, bz0, bz1 = r_blk
            if not (bx0 + 2.5 <= wx <= bx1 - 2.5 and bz0 + 2.5 <= wz <= bz1 - 2.5):
                continue
        # Re-validate at build time against exact FSB: flat wheel ground, asphalt pad & collision clear
        rad = math.radians(yaw_deg)
        co, si = math.cos(rad), math.sin(rad)
        if style == "wagon":
            L, Wd, wxf, wxr = 4.62, 1.80, 1.38, -1.32
        elif style == "van":
            L, Wd, wxf, wxr = 4.95, 1.92, 1.52, -1.52
        else:
            L, Wd, wxf, wxr = 4.46, 1.78, 1.34, -1.28

        def to_w(lx, ly):
            return (wx + lx * co - ly * si, wz - (lx * si + ly * co))

        ok = True
        for lx in (-L * 0.5, -L * 0.25, 0.0, L * 0.25, L * 0.5):
            for ly in (-Wd * 0.5, 0.0, Wd * 0.5):
                px, pz = to_w(lx, ly)
                if not _in_block(sc, px, pz, 0.5) or sc.is_asphalt(px, pz) or _is_live_water(px, pz):
                    ok = False
                    break
                if sc.fsb.has_asphalt_pad(px, pz, pad=0.10):
                    ok = False
                    break
                if not _cbox_clear(sc, px, pz, 0.25, pad=0.25):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        # collision box samples under both yaw conventions
        yc = math.radians(yaw_deg + 90.0)
        ca, sa = math.cos(yc), math.sin(yc)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                for (px, pz) in ((wx + su * L * ca - sv * Wd * sa, wz + su * L * sa + sv * Wd * ca),
                                 (wx + su * L * ca + sv * Wd * sa, wz - su * L * sa + sv * Wd * ca)):
                    if sc.is_asphalt(px, pz) or _is_live_water(px, pz):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        wy = Wd * 0.5 - 0.095
        wpts = [to_w(wxf, wy), to_w(wxf, -wy), to_w(wxr, wy), to_w(wxr, -wy)]
        g_all = []
        w_centers = []
        for px, pz in wpts:
            wc = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
            w_centers.append(wc)
            g_all.append(wc)
            for k in range(6):
                a = k * math.tau / 6.0
                g_all.append(float(sc.fsb.surface_y(px + math.cos(a) * 0.25, pz + math.sin(a) * 0.25, mode="max_ground")))
        # Include all body footprint corners, midpoints & center so base <= fsb_min + 0.002 (0 levitation!)
        for lx in (-L * 0.5, -L * 0.25, 0.0, L * 0.25, L * 0.5):
            for ly in (-Wd * 0.5, 0.0, Wd * 0.5):
                px, pz = to_w(lx, ly)
                g_all.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
        # Also bbox corners (axis-aligned) for audit foot-print sampling
        for lx in (-L * 0.5, L * 0.5):
            for ly in (-Wd * 0.5, Wd * 0.5):
                px, pz = to_w(lx, ly)
                g_all.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
        base = min(g_all) + 0.002
        # Keep visual wheel sink modest (reject severe slopes > 0.08m at any wheel)
        if max(max(0.0, w_centers[i] - base) for i in range(4)) > 0.085:
            continue
        col = CAR_COLORS[(placed + sum(ord(c) for c in key)) % len(CAR_COLORS)]
        try:
            sc.add_parked_car((wx, wz), yaw=float(yaw_deg), style=style, color=col, base_y_override=base)
            # Cycle 7: flush gravel-bitumen parking apron just beneath the car footprint (grounded, 1 cm proud)
            _emit_parking_apron(sc, wx, wz, float(yaw_deg), L, Wd, base)
            placed += 1
        except Exception:
            pass
    return placed


def _emit_parking_apron(sc: MapScene, wx: float, wz: float, yaw_deg: float, L: float, Wd: float, base_y: float) -> None:
    """Terrain-hugging dark gravel-bitumen apron under a parked car.
    Cycle 7: wider skirt (0.52 / 0.40 m) on sloped pockets so wheels sit cleanly on the pad."""
    rad = math.radians(yaw_deg)
    co, si = math.cos(rad), math.sin(rad)
    # sample local slope spread to widen skirt on sloped pockets
    c_pts = [(wx + (L * 0.5) * co - (Wd * 0.5) * si, wz - (L * 0.5) * si - (Wd * 0.5) * co),
             (wx - (L * 0.5) * co + (Wd * 0.5) * si, wz + (L * 0.5) * si + (Wd * 0.5) * co),
             (wx + (L * 0.5) * co + (Wd * 0.5) * si, wz - (L * 0.5) * si + (Wd * 0.5) * co),
             (wx - (L * 0.5) * co - (Wd * 0.5) * si, wz + (L * 0.5) * si - (Wd * 0.5) * co)]
    g_c = [float(sc.fsb.surface_y(px, pz, mode="max_ground")) for (px, pz) in c_pts]
    spread = max(g_c) - min(g_c)
    widen = min(0.24, max(0.0, (spread - 0.04) * 0.55))
    hl, hw = L * 0.5 + 0.38 + widen, Wd * 0.5 + 0.28 + widen * 0.7

    def w2x(lx, ly):
        return (wx + lx * co - ly * si, wz - (lx * si + ly * co))

    for (lx0, lx1, ly0, ly1) in ((-hl, hl, -hw, 0.0), (-hl, hl, 0.0, hw)):
        corners = [w2x(lx0, ly0), w2x(lx1, ly0), w2x(lx1, ly1), w2x(lx0, ly1)]
        # Skip apron near any GM_ASPHALT cell so it never dips below road level (road_hits guard)
        mx0, mz0 = (lx0 + lx1) * 0.5, (ly0 + ly1) * 0.5
        near_road = False
        for sx in (lx0, mx0, lx1):
            for sy in (ly0, mz0, ly1):
                px, pz = w2x(sx, sy)
                if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt_pad(px, pz, pad=0.30):
                    near_road = True
                    break
            if near_road:
                break
        if near_road:
            # retry with standard un-widened skirt, skip half if still near road
            if widen > 0.0:
                hl2, hw2 = L * 0.5 + 0.34, Wd * 0.5 + 0.26
                c2 = [w2x(-hl2 if ly0 < 0 else -hl2, ly0), w2x(hl2, ly0), w2x(hl2, ly1), w2x(-hl2, ly1)]
                bad = False
                for (px, pz) in c2:
                    if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt_pad(px, pz, pad=0.30):
                        bad = True
                        break
                if bad:
                    return
                pts = [(px, max(float(sc.fsb.surface_y(px, pz, mode="max_ground")), base_y) + 0.030, pz) for (px, pz) in c2]
                _emit_wquad(sc, pts, "ParkingApronDarkDE", force_up=True, uv_scale=0.55)
            return
        # bowl every corner down onto local FSB ground (at least base_y) + tiny lift so apron hugs terrain
        pts = []
        for (px, pz) in corners:
            gy = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
            pts.append((px, max(gy, base_y) + 0.030, pz))
        _emit_wquad(sc, pts, "ParkingApronDarkDE", force_up=True, uv_scale=0.55)


def _safe_pylon(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 700:
            break
        if not _in_block(sc, px, pz, 1.5):
            continue
        site = _find_clear_site(sc, px, pz, 0.78)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.50) - 0.05
        try:
            furniture_de.add_nvv_stop_pylon(sc, (tx, tz), yaw=math.radians(pyaw), base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_postbox(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 450:
            break
        if not _in_block(sc, px, pz, 1.5):
            continue
        site = _find_clear_site(sc, px, pz, 0.85)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.65) - 0.05
        try:
            furniture_de.add_deutsche_post_box(sc, (tx, tz), yaw=math.radians(pyaw), base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_recycling(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 1800:
            break
        site = _find_clear_site(sc, px, pz, 2.15)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=1.95) - 0.08
        try:
            furniture_de.add_glass_recycling_bank(sc, (tx, tz), yaw=math.radians(pyaw), base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_lamps(sc: MapScene, pts, height: float = 8.0) -> int:
    cnt = 0
    for p in pts:
        if len(sc.mesh.verts) > V_CAP - 300:
            break
        if not _in_block(sc, p[0], p[1], 2.0):
            continue
        site = _find_clear_site(sc, p[0], p[1], 0.95)
        if site is None:
            continue
        try:
            sc.add_lamp_row([site], spacing=10.0, style="de_galv_led", min_dedup_m=16.0, height=height)
            cnt += 1
        except Exception:
            pass
    return cnt


def _safe_hedge(sc: MapScene, pts, seed: int, height: float = 1.05, width: float = 0.80, style: str = "privet_trimmed") -> None:
    if len(sc.mesh.verts) > V_CAP - 700:
        return
    run = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        n_st = max(1, int(math.ceil(seg_len / 0.55)))
        ok = True
        for k in range(n_st + 1):
            t = k / float(n_st)
            wx, wz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not _in_block(sc, wx, wz, 0.8) or not _ring_clear(sc, wx, wz, width * 0.55 + 0.30) or not _cbox_clear(sc, wx, wz, width * 0.55, pad=0.45):
                ok = False
                break
        if ok:
            if not run:
                run = [a]
            run.append(b)
        else:
            if len(run) >= 2 and len(sc.mesh.verts) < V_CAP - 300:
                try:
                    sc.add_hedge(run[:10], height=height, width=width, style=style, seed=seed + i)
                except Exception:
                    pass
            run = []
    if len(run) >= 2 and len(sc.mesh.verts) < V_CAP - 300:
        try:
            sc.add_hedge(run[:10], height=height, width=width, style=style, seed=seed + 50)
        except Exception:
            pass


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_sign_local(sc: MapScene, wx: float, wz: float, yaw_deg: float, code: str = "Z205", height: float = 2.2) -> None:
    """Grounded StVO sign built directly in local coords (avoids mapkit clamp height offset bug)."""
    uv = STVO_UV.get(code)
    if uv is None:
        return
    gy = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45)
    lx, ly, lz_g = sc.to_local(wx, gy, wz)
    _, _, lz_bot = sc.to_local(wx, gy - 0.36, wz)
    _, _, lz_top = sc.to_local(wx, gy + height + 0.06, wz)
    # Buried galvanized pole
    sc.mesh.add_cylinder_world(lx, ly, lz_bot, lz_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    rad = math.radians(yaw_deg)
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    plate_z = lz_g + (height - 0.38)
    hw, hh = pw * 0.5, ph * 0.5
    front_d, back_d = 0.030, 0.010
    p_f = [
        (lx + fx * front_d - rx * hw, ly + fy * front_d - ry * hw, plate_z - hh),
        (lx + fx * front_d + rx * hw, ly + fy * front_d + ry * hw, plate_z - hh),
        (lx + fx * front_d + rx * hw, ly + fy * front_d + ry * hw, plate_z + hh),
        (lx + fx * front_d - rx * hw, ly + fy * front_d - ry * hw, plate_z + hh),
    ]
    u0, v0, u1, v1 = uv
    # Front face outward normal +(fx, fy): reversed winding
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    off_b = front_d - back_d
    p_b = [(p[0] - fx * off_b, p[1] - fy * off_b, p[2]) for p in p_f]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # Thin metallic rim
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_b[i], p_b[j], p_f[j], p_f[i])], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_f[i], p_f[j], p_b[j], p_b[i])], "SignBackDE", smooth=False)
    # Mounting clamps (tiny boxes bridging pole to plate back) in world coords
    fw_x, fw_z = math.cos(rad), -math.sin(rad)
    for dz in (-0.18, 0.18):
        _add_box_local_rot(sc, wx + fw_x * 0.018, gy + height - 0.38 + dz, wz + fw_z * 0.018,
                           0.11, 0.075, 0.09, rad, "GalvSteelDE")


def _safe_stvo(sc: MapScene, pts) -> int:
    """Grounded German StVO signs: pts = [(x, z, yaw_deg, code, height)]."""
    cnt = 0
    for px, pz, pyaw, code, h in pts:
        if len(sc.mesh.verts) > V_CAP - 200:
            break
        site = _find_clear_site(sc, px, pz, 0.60)
        if site is None:
            continue
        tx, tz = site
        try:
            _add_stvo_sign_local(sc, tx, tz, pyaw, code=code, height=h)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_waste_bin(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None) -> None:
    """Compact German street litter bin (hanging hood + steel body on concrete plinth)."""
    gy = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = sc.to_local(wx, gy - 0.30, wz)[2]
    # Buried concrete foot
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.34, 0.23, "ConcreteLightDE", segs=8, cap_top=True)
    # Main dark steel cylindrical body
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.32, z_bot + 1.02, 0.21, "WasteBinBodyDE", segs=10, cap_top=True)
    # Hood / lid
    _add_box_local_rot(sc, wx, gy + 1.08, wz, 0.50, 0.10, 0.50, math.radians(yaw_deg), "GalvSteelDE", skip_bottom=True)
    _add_box_local_rot(sc, wx, gy + 1.17, wz, 0.34, 0.06, 0.34, math.radians(yaw_deg), "WasteBinBodyDE", skip_bottom=True)
    # Recycling/accent band around waist
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.62, z_bot + 0.72, 0.222, "KVGBlueDE", segs=10, cap_top=False)


def _safe_bins(sc: MapScene, pts) -> int:
    cnt = 0
    for p in pts:
        if len(sc.mesh.verts) > V_CAP - 160:
            break
        px, pz = p[0], p[1]
        pyaw = p[2] if len(p) > 2 else 0.0
        if not _in_block(sc, px, pz, 1.5):
            continue
        site = _find_clear_site(sc, px, pz, 0.55)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.40) - 0.05
        try:
            _add_waste_bin(sc, tx, tz, yaw_deg=pyaw, base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_bike_rack(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, n_hoops: int = 3, base_y: float | None = None) -> None:
    """Compact galvanized steel inverted-U bicycle rack (n hoops along local Z spacing)."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    gy = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    # Sample ground across the rack footprint to embed all feet safely
    gvals = [sc.ground_y(wx + lz * s, wz + lz * c) for lz in (-0.7, 0.0, 0.7)]
    y_bot = min(gvals) - 0.25
    for hi in range(n_hoops):
        lz_off = (hi - (n_hoops - 1) * 0.5) * 0.72
        hx = wx + lz_off * s
        hz = wz + lz_off * c
        # Two vertical posts at local X = ±0.34
        for sx in (-0.34, 0.34):
            px = hx + sx * c
            pz = hz - sx * s
            g_p = sc.ground_y(px, pz)
            _add_box_local_rot(sc, px, 0.5 * (min(g_p - 0.25, y_bot + 0.4) + (gy + 0.82)), pz, 0.055, (gy + 0.82) - min(g_p - 0.25, y_bot + 0.4), 0.055, yaw, "BikeRackSteelDE", skip_bottom=True)
        # Top horizontal bar
        _add_box_local_rot(sc, hx, gy + 0.84, hz, 0.74, 0.06, 0.06, yaw, "BikeRackSteelDE", skip_bottom=True)
        # Mid tie bar
        _add_box_local_rot(sc, hx, gy + 0.38, hz, 0.30, 0.045, 0.045, yaw, "BikeRackSteelDE", skip_bottom=True)


def _safe_bike_racks(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 420:
            break
        if not _in_block(sc, px, pz, 2.0):
            continue
        site = _find_clear_rect(sc, px, pz, 0.95, 2.5, pyaw, radii=(0.0, 1.4, 2.6, 4.0, 5.5), nring=12)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=1.25) - 0.05
        try:
            _add_bike_rack(sc, tx, tz, yaw_deg=pyaw, n_hoops=3, base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_ad_column(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None) -> None:
    """Berlin-style cylindrical lit advertising column (Litfasssaeule) with cast-iron base, poster drum, cornice & glass cap."""
    gy = float(base_y) if base_y is not None else footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.80) - 0.05
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = sc.to_local(wx, gy - 0.22, wz)[2]
    z_base = sc.to_local(wx, gy + 0.52, wz)[2]
    z_drum0 = sc.to_local(wx, gy + 0.60, wz)[2]
    z_drum1 = sc.to_local(wx, gy + 2.38, wz)[2]
    z_corn = sc.to_local(wx, gy + 2.52, wz)[2]
    z_cap = sc.to_local(wx, gy + 2.72, wz)[2]
    # Cast-iron stepped plinth
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_base, 0.86, "AdColPostDarkDE", segs=12, cap_top=True)
    # Poster drum (slightly narrower than plinth) + upper cornice ring
    sc.mesh.add_cylinder_world(lx, ly, z_drum0, z_drum1, 0.74, "AdColGlazeDE", segs=12, cap_top=False)
    # Framed poster panels around the drum (dark iron stiles + shop poster panels)
    for k in range(6):
        ang = k * math.tau / 6.0 + 0.25
        px = wx + math.cos(ang) * 0.765
        pz = wz + math.sin(ang) * 0.765
        yaw_k = math.atan2(-math.cos(ang), -math.sin(ang))
        _add_box_local_rot(sc, px, gy + 1.49, pz, 0.04, 1.58, 0.50, yaw_k, "AdColPostDarkDE", skip_bottom=True)
        # Poster face inset (reuse shop-sign atlas panels as colourful city posters)
        px2 = wx + math.cos(ang) * 0.79
        pz2 = wz + math.sin(ang) * 0.79
        _add_box_local_rot(sc, px2, gy + 1.49, pz2, 0.02, 1.40, 0.42, yaw_k, "FlowerPetalRoseDE" if k % 3 == 0 else ("AwningCreamDE" if k % 3 == 1 else "KVGBlueDE"), skip_bottom=True)
    sc.mesh.add_cylinder_world(lx, ly, z_drum1, z_corn, 0.88, "AdColPostDarkDE", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_corn, z_cap, 0.66, "AdColPostDarkDE", segs=10, cap_top=True)


def _safe_ad_columns(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP + 1500:
            break
        if not _in_block(sc, px, pz, 2.0):
            continue
        site = None
        # Cycle 8: wider ring search + slightly tighter footprint (0.90m) so every targeted retail/tram block places one
        for r_ft in (0.90, 1.02):
            site = _find_clear_site(sc, px, pz, r_ft, radii=(0.0, 1.2, 2.2, 3.2, 4.4, 5.6, 7.0, 8.5), nring=16)
            if site is not None:
                break
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.80) - 0.05
        try:
            _add_ad_column(sc, tx, tz, yaw_deg=pyaw, base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_traffic_signal(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, base_y: float | None = None) -> None:
    """German traffic signal: galvanized mast + dark signal head with red/amber/green lenses + visor hoods."""
    gy = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = sc.to_local(wx, gy - 0.40, wz)[2]
    # Concrete base collar + steel mast
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.38, 0.17, "ConcreteLightDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.36, z_bot + 3.45, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    # Signal head housing (proud on +local X facing direction)
    head_y = gy + 2.85
    hx = wx + 0.22 * c
    hz = wz - 0.22 * s
    _add_box_local_rot(sc, hx, head_y, hz, 0.26, 0.98, 0.34, yaw, "plinth_dark_de", skip_bottom=True)
    # 3 lens discs on facing side (+local X direction = (c, 0, -s) in world XZ)
    # Right tangent along local Z = (s, 0, c)
    for li, (dy, mat_name) in enumerate(((0.31, "SignalLensRedDE"), (0.0, "PlatformTactileYellowDE"), (-0.31, "SignalLensGreenDE"))):
        ly_c = head_y + dy
        fx = hx + 0.145 * c
        fz = hz - 0.145 * s
        hl = 0.105
        p0 = (fx - s * hl, ly_c - hl, fz - c * hl)
        p1 = (fx + s * hl, ly_c - hl, fz + c * hl)
        p2 = (fx + s * hl, ly_c + hl, fz + c * hl)
        p3 = (fx - s * hl, ly_c + hl, fz - c * hl)
        _emit_wquad(sc, [p0, p1, p2, p3], mat_name, out_hint_w=(c, 0.0, -s), uv_scale=0.5)
        # Visor hood above each lens
        _add_box_local_rot(sc, fx + 0.05 * c, ly_c + 0.135, fz - 0.05 * s, 0.16, 0.035, 0.30, yaw, "plinth_dark_de", skip_bottom=True)
    # Small directional/pedestrian box on opposite side
    _add_box_local_rot(sc, wx - 0.20 * c, gy + 2.35, wz + 0.20 * s, 0.18, 0.42, 0.24, yaw, "plinth_dark_de", skip_bottom=True)


def _safe_signals(sc: MapScene, pts) -> int:
    cnt = 0
    for px, pz, pyaw in pts:
        if len(sc.mesh.verts) > V_CAP - 260:
            break
        if not _in_block(sc, px, pz, 1.5):
            continue
        site = _find_clear_site(sc, px, pz, 0.55)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.42) - 0.05
        try:
            _add_traffic_signal(sc, tx, tz, yaw_deg=pyaw, base_y=by)
            cnt += 1
        except Exception:
            pass
    return cnt


def _add_street_hillside_walls(sc: MapScene, rect, streets, seed: int = 1, max_segs: int = 42) -> int:
    """Place terrain-hugging stone retaining walls along hillside street frontages inside `rect`."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    target_streets = {"Kurhausstraße", "Druseltalstraße", "Brabanter Straße", "Max-Planck-Straße",
                      "Baunsbergstraße", "Lindenstraße", "Hugo-Preuß-Straße", "Mulangstraße",
                      "Anthoniweg", "Hunrodstraße", "Odenwaldstraße", "Niederwaldstraße",
                      "Vogelsbergstraße", "Elbeweg", "Havelweg", "Neißeweg", "Spreeweg",
                      "Westerwaldstraße", "Steinhöferstraße", "Panoramaweg"}
    total_before = sc.mesh.verts_count() if hasattr(sc.mesh, "verts_count") else len(sc.mesh.verts)
    cand_lines = []
    for st in streets:
        nm = str(st.get("name") or "")
        if nm not in target_streets:
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        # Keep points whose bbox intersects rect expanded by 12m
        xs = [float(p[0]) for p in geom]
        zs = [float(p[1]) for p in geom]
        if max(xs) < x0 - 12 or min(xs) > x1 + 12 or max(zs) < z0 - 12 or min(zs) > z1 + 12:
            continue
        for side in (-1.0, 1.0):
            for off in ((7.2, 10.0) if side > 0 else (7.6,)):
                line = []
                for i in range(len(geom) - 1):
                    ax_, az_ = float(geom[i][0]), float(geom[i][1])
                    bx_, bz_ = float(geom[i + 1][0]), float(geom[i + 1][1])
                    dx_, dz_ = bx_ - ax_, bz_ - az_
                    L_ = math.hypot(dx_, dz_)
                    if L_ < 1.0:
                        continue
                    nx_, nz_ = -dz_ / L_, dx_ / L_
                    # Ensure consistent side (use +X or +Z dominant normal orientation)
                    if nx_ < 0 or (abs(nx_) < 0.15 and nz_ < 0):
                        nx_, nz_ = -nx_, -nz_
                    px_o = 0.5 * (ax_ + bx_) + nx_ * off * side
                    pz_o = 0.5 * (az_ + bz_) + nz_ * off * side
                    if not (x0 + 1.2 <= px_o <= x1 - 1.2 and z0 + 1.2 <= pz_o <= z1 - 1.2):
                        if len(line) >= 2:
                            cand_lines.append(line)
                        line = []
                        continue
                    if not line:
                        line.append((px_o, pz_o))
                    else:
                        if math.hypot(px_o - line[-1][0], pz_o - line[-1][1]) > 1.2:
                            line.append((px_o, pz_o))
                if len(line) >= 2:
                    cand_lines.append(line)
    # Break candidate lines into short 2-3 point runs and emit where clear
    rng.shuffle(cand_lines)
    segs_added = 0
    for line in cand_lines:
        if segs_added >= max_segs:
            break
        # Split into chunks of up to 3 points; jitter slightly along normal for natural placement
        for ci in range(0, len(line) - 1, 2):
            if segs_added >= max_segs:
                break
            chunk = line[ci:min(len(line), ci + 3)]
            if len(chunk) < 2:
                continue
            h_wall = 0.95 + 0.30 * rng.random()
            before_v = len(sc.mesh.verts)
            n_add = _add_retaining_wall(sc, chunk, height=h_wall)
            if n_add > 0:
                segs_added += n_add
            elif len(sc.mesh.verts) == before_v:
                continue
    return segs_added


def _add_garden_fences(sc: MapScene, rect, streets, seed: int = 1, max_runs: int = 6) -> int:
    """Low hillside front-garden stone plinth + iron/timber fence runs along street edges."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    target_streets = {"Kurhausstraße", "Druseltalstraße", "Brabanter Straße", "Max-Planck-Straße",
                      "Baunsbergstraße", "Lindenstraße", "Hugo-Preuß-Straße", "Mulangstraße",
                      "Anthoniweg", "Hunrodstraße", "Odenwaldstraße", "Niederwaldstraße",
                      "Vogelsbergstraße", "Elbeweg", "Havelweg", "Neißeweg", "Spreeweg",
                      "Westerwaldstraße", "Steinhöferstraße", "Panoramaweg"}
    runs = []
    for st in streets:
        nm = str(st.get("name") or "")
        if nm not in target_streets:
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        for side in (-1.0, 1.0):
            line = []
            for i in range(len(geom) - 1):
                ax_, az_ = float(geom[i][0]), float(geom[i][1])
                bx_, bz_ = float(geom[i + 1][0]), float(geom[i + 1][1])
                dx_, dz_ = bx_ - ax_, bz_ - az_
                L_ = math.hypot(dx_, dz_)
                if L_ < 1.0:
                    continue
                nx_, nz_ = -dz_ / L_, dx_ / L_
                if nx_ < 0 or (abs(nx_) < 0.15 and nz_ < 0):
                    nx_, nz_ = -nx_, -nz_
                off = 5.2 if side > 0 else 5.8
                px_o = 0.5 * (ax_ + bx_) + nx_ * off * side
                pz_o = 0.5 * (az_ + bz_) + nz_ * off * side
                if not (x0 + 1.2 <= px_o <= x1 - 1.2 and z0 + 1.2 <= pz_o <= z1 - 1.2):
                    if len(line) >= 2:
                        runs.append(line)
                    line = []
                    continue
                if not line:
                    line.append((px_o, pz_o))
                elif math.hypot(px_o - line[-1][0], pz_o - line[-1][1]) > 1.5:
                    line.append((px_o, pz_o))
            if len(line) >= 2:
                runs.append(line)
    rng.shuffle(runs)
    built = 0
    for line in runs:
        if built >= max_runs or len(sc.mesh.verts) > V_CAP - 900:
            break
        # Try a 2-3 point chunk
        chunk = line[:min(3, len(line))]
        if len(chunk) < 2:
            continue
        # Verify chunk clear of asphalt + buildings
        ok = True
        for pt in chunk:
            if not _ring_clear(sc, pt[0], pt[1], 0.85) or not _cbox_clear(sc, pt[0], pt[1], 0.60, pad=0.45):
                ok = False
                break
        if not ok:
            continue
        # Emit stone plinth + posts + rails along chunk
        for i in range(len(chunk) - 1):
            a, b = chunk[i], chunk[i + 1]
            seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg_len < 1.2 or seg_len > 16.0:
                continue
            n_bays = max(1, int(round(seg_len / 2.6)))
            dx_, dz_ = b[0] - a[0], b[1] - a[1]
            yaw_s = math.atan2(-dz_, dx_)
            for k in range(n_bays):
                t0, t1 = k / float(n_bays), (k + 1) / float(n_bays)
                px0, pz0 = a[0] + dx_ * t0, a[1] + dz_ * t0
                px1, pz1 = a[0] + dx_ * t1, a[1] + dz_ * t1
                mx, mz = 0.5 * (px0 + px1), 0.5 * (pz0 + pz1)
                g0, g1 = sc.ground_y(px0, pz0), sc.ground_y(px1, pz1)
                gm = sc.ground_y(mx, mz)
                if sc.is_asphalt(mx, mz) or sc.is_asphalt(px0, pz0) or sc.is_asphalt(px1, pz1):
                    continue
                plinth_top = gm + 0.48
                plinth_bot = min(g0, g1, gm) - 0.55
                bay_len = seg_len / n_bays
                if not _rect_clear(sc, mx, mz, bay_len + 0.16, 0.42, math.degrees(yaw_s), margin=0.08):
                    continue
                if not _rect_clear(sc, px0, pz0, 0.30, 0.30, math.degrees(yaw_s), margin=0.08):
                    continue
                _add_box_local_rot(sc, mx, 0.5 * (plinth_bot + plinth_top), mz, bay_len + 0.06, plinth_top - plinth_bot, 0.26, yaw_s, "stone_wall_de", uv_scale=0.45)
                _add_box_local_rot(sc, mx, plinth_top + 0.05, mz, bay_len + 0.10, 0.10, 0.32, yaw_s, "SandstoneTrimDE", uv_scale=0.45)
                # End post with square cap
                for px_p, pz_p, g_p in ((px0, pz0, g0),):
                    _add_box_local_rot(sc, px_p, plinth_top + 0.42, pz_p, 0.16, 0.90, 0.16, yaw_s, "DarkMetalFrameDE", skip_bottom=True)
                    _add_box_local_rot(sc, px_p, plinth_top + 0.90, pz_p, 0.22, 0.08, 0.22, yaw_s, "SandstoneTrimDE", skip_bottom=True)
                # Mid rails (two horizontal iron bars)
                for r_dy in (0.28, 0.70):
                    _add_box_local_rot(sc, mx, plinth_top + r_dy, mz, bay_len - 0.10, 0.055, 0.055, yaw_s, "DarkMetalFrameDE", skip_bottom=True)
        built += 1
    return built


def _tree_site_clear(sc: MapScene, tx: float, tz: float, excl_circles, placed_trees) -> bool:
    if not _in_block(sc, tx, tz, 2.0):
        return False
    if sc.is_asphalt(tx, tz):
        return False
    if not _ring_clear(sc, tx, tz, 1.15):
        return False
    for ex, ez, er in excl_circles:
        if math.hypot(tx - ex, tz - ez) < er:
            return False
    for cx_, cz_, hx_, hz_ in _scene_cbox_aabbs(sc):
        # Only enforce against building/prop collision boxes (all boxes here are buildings/platforms/props)
        if abs(tx - cx_) < hx_ + 3.6 and abs(tz - cz_) < hz_ + 3.6:
            return False
    for px_, pz_ in placed_trees:
        if math.hypot(tx - px_, tz - pz_) < 7.4:
            return False
    return True


def _scatter_trees(sc: MapScene, rect, count: int, seed: int, species_mix, excl_circles=None, explicit=None) -> int:
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    excl = list(excl_circles or [])
    n_added = 0

    def try_add(tx, tz, sp, tsc, tyaw):
        nonlocal n_added
        if not _tree_site_clear(sc, tx, tz, excl, placed):
            return False
        try:
            sc.add_tree((tx, tz), species=sp, scale=tsc, yaw_deg=tyaw)
            placed.append((tx, tz))
            n_added += 1
            return True
        except Exception:
            return False

    if explicit:
        for (tx, tz, sp, tsc, tyaw) in explicit:
            if n_added >= count:
                break
            try_add(tx, tz, sp, tsc, tyaw)

    # Deterministic jittered grid across block inset 12m from sector outer border
    margin = 10.0
    cell = 14.0
    cands = []
    gx = x0 + margin
    while gx <= x1 - margin:
        gz = z0 + margin
        while gz <= z1 - margin:
            for _ in range(2):
                cx_ = gx + rng.uniform(-5.5, 5.5)
                cz_ = gz + rng.uniform(-5.5, 5.5)
                if x0 + 6.0 <= cx_ <= x1 - 6.0 and z0 + 6.0 <= cz_ <= z1 - 6.0:
                    cands.append((cx_, cz_))
            gz += cell
        gx += cell
    rng.shuffle(cands)
    # Also random uniform fallback candidates for dense hillside/urban gaps
    for _ in range(count * 10):
        cx_ = rng.uniform(x0 + 6.0, x1 - 6.0)
        cz_ = rng.uniform(z0 + 6.0, z1 - 6.0)
        cands.append((cx_, cz_))
    for (cx_, cz_) in cands:
        if n_added >= count:
            break
        sp = species_mix[n_added % len(species_mix)]
        tsc = round(rng.uniform(0.86, 1.28), 2)
        tyaw = round(rng.uniform(0.0, 360.0), 1)
        try_add(cx_, cz_, sp, tsc, tyaw)
    return n_added


# ---------------------------------------------------------------------------
# OSM shop attachment
# ---------------------------------------------------------------------------

def _attach_shop_info(gt: dict) -> dict:
    shop_map = {}
    shops = (gt.get("osm") or {}).get("shops") or []
    blds = gt.get("buildings") or []
    for s in shops:
        nm = str(s.get("name") or "").strip()
        wx, wz = s.get("wx"), s.get("wz")
        if wx is None or wz is None:
            continue
        label, aw_key = SHOP_LABELS.get(nm, (nm.upper()[:20] or "LADEN", "blue"))
        target = None
        for b in blds:
            if (b.get("area_m2") or 0) < 18.0:
                continue
            poly = b.get("polygon_world") or []
            if len(poly) >= 3 and _point_in_poly(float(wx), float(wz), poly):
                target = b
                break
        if target is None:
            best_d = 1e9
            for b in blds:
                if (b.get("area_m2") or 0) < 18.0:
                    continue
                d = math.hypot(float(b["cx"]) - float(wx), float(b["cz"]) - float(wz))
                if d < best_d:
                    best_d = d
                    target = b
            if best_d > 18.0:
                target = None
        if target is not None:
            shop_map.setdefault(id(target), []).append((label, aw_key))
    # Named buildings with shops / signs in OSM
    for b in blds:
        nm = str(b.get("name") or "")
        if "Claar" in nm:
            shop_map.setdefault(id(b), []).append(("CLAAR ZAHNAERZTE", "blue"))
        elif "Kleine Stromer" in nm:
            shop_map.setdefault(id(b), []).append(("KLEINE STROMER", "red"))
        elif "CVJM" in nm:
            shop_map.setdefault(id(b), []).append(("CVJM-HOCHSCHULE", "blue"))
    return shop_map


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def _rail_pts_in_rect(tram_rails, rect, step: int = 12, inset: float = 2.0):
    x0, x1, z0, z1 = rect
    rp = (tram_rails[0].get("pts") if tram_rails else []) or []
    sel = []
    for i in range(0, len(rp), max(1, step)):
        px_, _, pz_ = rp[i]
        if x0 + inset <= px_ <= x1 - inset and z0 + inset <= pz_ <= z1 - inset:
            sel.append((px_, pz_))
    return sel


FSB_SIGN_CODE_MAP = {
    "205": "Z205", "101": "Z101", "201-50": "Z101", "215": "Z215",
    "274-30": "Z274-30", "283": "Z283", "350": "Z350", "286": "Z286", "306": "Z286",
}


def _safe_fsb_signs(sc: MapScene, rect, fsb_signs, max_n: int = 5, seed: int = 0) -> int:
    x0, x1, z0, z1 = rect
    cands = []
    for s in (fsb_signs or []):
        sx, sz = float(s.get("x", 0.0)), float(s.get("z", 0.0))
        if not (x0 + 1.0 <= sx <= x1 - 1.0 and z0 + 1.0 <= sz <= z1 - 1.0):
            continue
        code = None
        for c in (s.get("codes") or []):
            if str(c) in FSB_SIGN_CODE_MAP:
                code = FSB_SIGN_CODE_MAP[str(c)]
                break
        if code is None:
            continue
        h = min(2.65, max(1.95, float(s.get("height_m") or 2.15)))
        yaw_deg = math.degrees(float(s.get("yaw") or 0.0))
        cands.append((sx, sz, yaw_deg, code, h))
    rng = random.Random(seed)
    rng.shuffle(cands)
    cnt = 0
    for sx, sz, yaw_deg, code, h in cands:
        if cnt >= max_n or len(sc.mesh.verts) > V_CAP - 250:
            break
        site = _find_clear_site(sc, sx, sz, 0.62, radii=(0.0, 1.2, 2.2, 3.2))
        if site is None:
            continue
        try:
            _add_stvo_sign_local(sc, site[0], site[1], yaw_deg, code=code, height=h)
            cnt += 1
        except Exception:
            pass
    return cnt


def _sanitize_scene_mesh(sc: MapScene) -> None:
    """Drop degenerate faces (duplicate indices, bad UV count, near-zero area) so Blender keeps 1:1 polygon loops."""
    m = sc.mesh
    n0 = len(m.faces)
    faces = []
    mats = []
    uvs = []
    smooth = []
    dropped = {}
    V = m.verts
    for f, mat, u, sm in zip(m.faces, m.face_mats, m.face_uvs, m.face_smooth):
        ok = (len(f) >= 3 and len(set(int(i) for i in f)) == len(f) and len(u) == len(f))
        if ok:
            # local vertex coordinates of the face
            pts = [V[int(i)] for i in f]
            max_area = 0.0
            for k in range(1, len(pts) - 1):
                ax_, ay_, az_ = pts[k][0] - pts[0][0], pts[k][1] - pts[0][1], pts[k][2] - pts[0][2]
                bx_, by_, bz_ = pts[k + 1][0] - pts[0][0], pts[k + 1][1] - pts[0][1], pts[k + 1][2] - pts[0][2]
                cx_ = ay_ * bz_ - az_ * by_
                cy_ = az_ * bx_ - ax_ * bz_
                cz_ = ax_ * by_ - ay_ * bx_
                ar = 0.5 * math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_)
                if ar > max_area:
                    max_area = ar
            if max_area < 1e-5:
                ok = False
        if ok:
            faces.append(f)
            mats.append(mat)
            uvs.append(u)
            smooth.append(sm)
        else:
            key = str(mat)
            dropped[key] = dropped.get(key, 0) + 1
    m.faces = faces
    m.face_mats = mats
    m.face_uvs = uvs
    m.face_smooth = smooth
    if dropped:
        print(f"[KS-066] sanitized {n0 - len(faces)} degenerate faces in {sc.name}: {dropped}")


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = [[400, 387], [400, 388], [401, 387], [401, 388], [402, 387], [402, 388], [403, 387], [403, 388]]
    fsb_data = json.load(open(FSB_JSON, "r", encoding="utf-8"))
    tram_rails = fsb_data.get("tram_rails") or []
    fsb_signs = fsb_data.get("signs") or []
    osm_streets = (gt.get("osm") or {}).get("streets") or []
    shop_map = _attach_shop_info(gt)

    # 15 strictly disjoint blocks tiling [400,1900] x [-6400,-5650]; each <= 48 buildings
    subblocks = [
        {
            "key": "sw_mulang_chinoiserie",
            "id": "ks066_sw_mulang_chinoiserie",
            "name": "KS-066 SW Mulang Chinoiserie Pagoda & Village",
            "rect": (800.0, 1040.0, -6260.0, -6080.0),
            "tree_target": 24, "tree_seed": 6101,
            "species_mix": ("oak", "linden", "birch", "linden", "conifer", "oak", "birch"),
        },
        {
            "key": "sw_anthoni_hillside",
            "id": "ks066_sw_anthoni_hillside",
            "name": "KS-066 SW Anthoniweg & Mulang Hillside",
            "rect": (400.0, 1040.0, -6400.0, -6260.0),
            "tree_target": 38, "tree_seed": 6116,
            "species_mix": ("oak", "linden", "birch", "conifer", "linden", "oak", "birch"),
        },
        {
            "key": "nw_cvjm_hillside",
            "id": "ks066_nw_cvjm_hillside",
            "name": "KS-066 NW CVJM Hillside & Hugo-Preuss Tram",
            "rect": (400.0, 1040.0, -6080.0, -5650.0),
            "tree_target": 34, "tree_seed": 6102,
            "species_mix": ("conifer", "linden", "oak", "birch", "conifer", "linden", "oak", "conifer"),
        },
        {
            "key": "sc_linden_south",
            "id": "ks066_sc_linden_south",
            "name": "KS-066 SC Lindenstrasse South Hillside",
            "rect": (1040.0, 1320.0, -6400.0, -6215.0),
            "tree_target": 24, "tree_seed": 6108,
            "species_mix": ("linden", "oak", "birch", "linden", "conifer"),
        },
        {
            "key": "sc_drusel_quay",
            "id": "ks066_sc_drusel_quay",
            "name": "KS-066 SC Drusel Stream Quay & Waldorfschule",
            "rect": (1040.0, 1320.0, -6215.0, -6030.0),
            "tree_target": 18, "tree_seed": 6103,
            "species_mix": ("linden", "oak", "birch", "linden", "conifer", "linden"),
        },
        {
            "key": "nc_druseltal_s",
            "id": "ks066_nc_druseltal_s",
            "name": "KS-066 NC Druseltal Sued Hillside",
            "rect": (1040.0, 1320.0, -6030.0, -5840.0),
            "tree_target": 24, "tree_seed": 6104,
            "species_mix": ("oak", "linden", "birch", "linden", "oak", "conifer"),
        },
        {
            "key": "nc_druseltal_n",
            "id": "ks066_nc_druseltal_n",
            "name": "KS-066 NC Druseltal Nord Hillside",
            "rect": (1040.0, 1320.0, -5840.0, -5650.0),
            "tree_target": 28, "tree_seed": 6109,
            "species_mix": ("linden", "oak", "birch", "conifer", "linden", "oak"),
        },
        {
            "key": "se_brabanter_n",
            "id": "ks066_se_brabanter_n",
            "name": "KS-066 SE Brabanter Strasse North & Kurhaus",
            "rect": (1320.0, 1610.0, -6400.0, -6240.0),
            "tree_target": 14, "tree_seed": 6105,
            "species_mix": ("linden", "oak", "linden", "birch", "oak"),
        },
        {
            "key": "se_brabanter_s",
            "id": "ks066_se_brabanter_s",
            "name": "KS-066 SE Kurhaus South & Evangelical Church",
            "rect": (1320.0, 1610.0, -6240.0, -6080.0),
            "tree_target": 18, "tree_seed": 6110,
            "species_mix": ("linden", "oak", "linden", "birch", "linden", "oak"),
        },
        {
            "key": "se_kurhaus_sued",
            "id": "ks066_se_kurhaus_sued",
            "name": "KS-066 SE Kurhaus Strasse Sued",
            "rect": (1610.0, 1900.0, -6400.0, -6080.0),
            "tree_target": 22, "tree_seed": 6111,
            "species_mix": ("linden", "oak", "linden", "birch", "linden"),
        },
        {
            "key": "ne_kurhaus_west",
            "id": "ks066_ne_kurhaus_west",
            "name": "KS-066 NE Bad Wilhelmshoehe Kurhaus West",
            "rect": (1320.0, 1610.0, -6080.0, -5930.0),
            "tree_target": 22, "tree_seed": 6106,
            "species_mix": ("linden", "linden", "oak", "birch", "linden", "oak"),
        },
        {
            "key": "ne_kw_mid",
            "id": "ks066_ne_kw_mid",
            "name": "KS-066 NE Kurhaus Mid & Max-Planck",
            "rect": (1320.0, 1610.0, -5930.0, -5780.0),
            "tree_target": 18, "tree_seed": 6112,
            "species_mix": ("linden", "oak", "linden", "birch", "linden", "oak"),
        },
        {
            "key": "ne_kw_nord",
            "id": "ks066_ne_kw_nord",
            "name": "KS-066 NE Druseltal Nord & Claar Zahnarzte",
            "rect": (1320.0, 1610.0, -5780.0, -5650.0),
            "tree_target": 14, "tree_seed": 6113,
            "species_mix": ("linden", "linden", "oak", "birch", "linden", "conifer"),
        },
        {
            "key": "ne_kurhaus_ost_s",
            "id": "ks066_ne_kurhaus_ost_s",
            "name": "KS-066 NE Kurhaus Ost Sued & Freibad",
            "rect": (1610.0, 1900.0, -6080.0, -5930.0),
            "tree_target": 22, "tree_seed": 6107,
            "species_mix": ("linden", "oak", "linden", "birch", "linden", "conifer"),
        },
        {
            "key": "ne_kurhaus_ost_m",
            "id": "ks066_ne_kurhaus_ost_m",
            "name": "KS-066 NE Kurhaus Ost Mitte & Diana Aderhold",
            "rect": (1610.0, 1900.0, -5930.0, -5780.0),
            "tree_target": 16, "tree_seed": 6114,
            "species_mix": ("linden", "oak", "linden", "birch", "linden"),
        },
        {
            "key": "ne_kurhaus_ost_n",
            "id": "ks066_ne_kurhaus_ost_n",
            "name": "KS-066 NE Bad Wilhelmshoehe Kurhaus Ost & Doenche",
            "rect": (1610.0, 1900.0, -5780.0, -5650.0),
            "tree_target": 12, "tree_seed": 6115,
            "species_mix": ("linden", "oak", "linden", "birch", "linden", "conifer"),
        },
    ]

    _only_blocks = [s for s in (os.environ.get("KS066_BLOCKS") or "").split(",") if s.strip()]
    if _only_blocks:
        subblocks = [sb for sb in subblocks if sb["key"] in _only_blocks]

    # Partition matched buildings into the 15 disjoint blocks
    by_key = {sb["key"]: [] for sb in subblocks}
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        btype = str(b.get("building_type") or (b.get("tags") or {}).get("building") or "").lower()
        if area < 18.0:
            continue
        if btype in ("garages", "garage") and area < 110.0:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 < cz <= z1:
                by_key[sb["key"]].append(b)
                break

    # Main street names prioritized for rich street-facing facades & commercial frontages
    MAIN_STREETS = {"Kurhausstraße", "Druseltalstraße", "Brabanter Straße", "Hugo-Preuß-Straße",
                    "Max-Planck-Straße", "Baunsbergstraße", "Lindenstraße", "Mulangstraße"}

    built_specs = []
    all_blds_built = 0
    all_trees = 0
    manifest = {"sector": SECTOR_ID, "blocks": [], "total_buildings": 0, "total_trees": 0}

    for sb in subblocks:
        key = sb["key"]
        eid = sb["id"]
        x0, x1, z0, z1 = sb["rect"]
        rect = (x0, x1, z0, z1)
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.70 + 100.0, 1)
        v_cap = V_CAP

        qb = by_key[key]
        # Priority: named/shop buildings, street frontages, tall/commercial -> high LOD first
        def _sort_key(b):
            area_v = float(b.get("area_m2") or 0.0)
            street = str((b.get("tags") or {}).get("addr:street") or "")
            bt = str(b.get("building_type") or (b.get("tags") or {}).get("building") or "").lower()
            return (
                0 if (b.get("name") or b.get("shop_name") or id(b) in shop_map) else 1,
                0 if street in MAIN_STREETS else 1,
                0 if bt in ("church", "school", "kindergarten", "commercial", "apartments", "retail") else 1,
                -(float(b.get("height_m") or 0.0) * area_v),
            )
        qb.sort(key=_sort_key)
        print(f"[KS-066] Building {key}: {len(qb)} candidate matched buildings...")

        sc = MapScene(name=eid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        sc._ks_bbox = bbox
        sc._ks_rect = rect
        _register_custom_mats(sc)
        sc._ks_wall_pts = []
        excl_trees = []

        # ------------------------------------------------------------------
        # 1) Hero & transit structures (collision boxes registered first)
        # ------------------------------------------------------------------
        if key == "sw_mulang_chinoiserie":
            _add_chinoiserie_pagoda(sc, 945.0, -6140.0, yaw_deg=18.0, scale=1.0)
            _add_chinoiserie_gate(sc, 958.0, -6116.0, yaw_deg=42.0, scale=1.0, triple=True)
            _add_chinoiserie_gate(sc, 980.0, -6188.0, yaw_deg=-18.0, scale=1.12, triple=True)
            _add_mulang_chinoiserie_village(sc)
            excl_trees.extend([(945.0, -6140.0, 20.0), (958.0, -6116.0, 8.8), (980.0, -6188.0, 9.8)])
            excl_trees.extend([(962.0, -6168.0, 5.8), (951.0, -6123.0, 4.8)])
            # Cycle 4: keep the exact central pagoda elevation sightline (972,-6118)->(945,-6140) unobstructed
            _ax_sl, _az_sl = 972.0, -6118.0
            _bx_sl, _bz_sl = 945.0, -6140.0
            _dx_sl, _dz_sl = _bx_sl - _ax_sl, _bz_sl - _az_sl
            _dl_sl = math.hypot(_dx_sl, _dz_sl)
            _ux_sl, _uz_sl = _dx_sl / _dl_sl, _dz_sl / _dl_sl
            for _st_sl in (4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0):
                _px_sl = _ax_sl + _ux_sl * _st_sl
                _pz_sl = _az_sl + _uz_sl * _st_sl
                excl_trees.append((_px_sl, _pz_sl, 6.2))
            # Exclude pagoda stairs and balustrade footprint from trees
            _yaw_p = math.radians(18.0)
            _cp, _sp = math.cos(_yaw_p), math.sin(_yaw_p)
            for _dd in (9.0, 14.0, 19.0, 24.0, 29.0, 33.0):
                _wx = 945.0 + _dd * _cp
                _wz = -6140.0 - _dd * _sp
                excl_trees.append((_wx, _wz, 3.4))
            # Exclude village fences & lanterns
            for _fp in ((956.0, -6121.0), (950.0, -6126.0), (946.0, -6130.0), (977.0, -6185.0),
                        (970.0, -6177.0), (964.0, -6172.0), (930.0, -6150.0), (924.0, -6160.0), (920.0, -6168.0),
                        (926.0, -6133.0), (921.5, -6143.0), (919.0, -6154.0), (915.0, -6164.0),
                        (957.5, -6175.5), (951.0, -6179.5), (944.0, -6184.0),
                        (941.0, -6127.0), (934.0, -6123.0), (927.0, -6120.0),
                        (967.0, -6172.0), (973.0, -6171.5), (978.5, -6168.0)):
                excl_trees.append((_fp[0], _fp[1], 2.5))
            for _lp in ((958.1, -6141.6), (956.5, -6146.4), (965.5, -6164.5), (953.0, -6119.0),
                        (975.0, -6182.0), (960.5, -6155.0), (922.5, -6138.0), (943.5, -6128.0),
                        (962.0, -6177.0), (981.0, -6164.5),
                        # Cycle 5 terraced garden path + flanking lanterns (keep clear of native trees)
                        (979.8, -6188.0), (979.4, -6182.0), (978.8, -6176.0), (978.4, -6170.0),
                        (977.6, -6163.0), (976.2, -6156.5), (974.8, -6152.0), (977.92, -6181.4),
                        (981.02, -6176.6), (976.42, -6166.8), (979.42, -6160.2), (974.06, -6154.6),
                        (976.58, -6152.8)):
                excl_trees.append((_lp[0], _lp[1], 2.2))
            # Cycle 6: keep Mulang garden arch, rest-stop pavilion and new garden-path camera sightline clear
            excl_trees.extend([(978.91, -6174.5, 3.8), (981.1, -6165.6, 4.2), (986.8, -6202.9, 4.4), (982.8, -6205.5, 2.8)])
            # Cycle 7: clear bamboo screen runs & stair flower beds from native trees
            excl_trees.extend([(982.0, -6182.0, 3.0), (972.8, -6166.0, 3.0),
                               (960.5, -6142.5, 3.2), (959.0, -6147.1, 3.2), (967.2, -6144.6, 3.0),
                               (965.6, -6149.3, 3.0), (981.9, -6168.2, 2.8),
                               (977.85, -6185.6, 2.8), (976.55, -6170.6, 2.8)])
            # Cycle 7: clear new balustrade lantern posts around pagoda perimeter
            for _blk in range(8):
                _bac = math.radians(18.0) + math.pi / 8.0 + _blk * math.tau / 8.0
                excl_trees.append((945.0 + math.cos(_bac) * 8.52, -6140.0 + math.sin(_bac) * 8.52, 2.6))
            _mx0, _mz0 = 982.8, -6205.5
            _mx1, _mz1 = 976.8, -6158.0
            _mdl = math.hypot(_mx1 - _mx0, _mz1 - _mz0)
            _mux, _muz = (_mx1 - _mx0) / _mdl, (_mz1 - _mz0) / _mdl
            for _mst in (4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0, 40.0, 44.0):
                excl_trees.append((_mx0 + _mux * _mst, _mz0 + _muz * _mst, 2.3))

        elif key == "nw_cvjm_hillside":
            _add_tram_rails(sc, rect, tram_rails)
            _add_tram_platform(sc, "hugo_preuss", 978.9, -5719.2, -0.11, 0.99, 4.6, route="4")
            cat_pts = _rail_pts_in_rect(tram_rails, rect, step=11)
            if cat_pts:
                _add_catenary_corridor(sc, cat_pts, side_offset=4.8, wire_h=6.15)

        elif key == "sc_linden_south":
            _add_tram_rails(sc, rect, tram_rails)
            cat_pts = _rail_pts_in_rect(tram_rails, rect, step=13)
            if cat_pts:
                _add_catenary_corridor(sc, cat_pts, side_offset=5.0, wire_h=6.15)

        elif key == "sc_drusel_quay":
            _add_drusel_stream_and_bridge(sc)
            _add_chinoiserie_gate(sc, 1100.0, -6205.0, yaw_deg=68.0, scale=1.0, triple=True)
            excl_trees.extend([(1100.0, -6205.0, 8.8)])
            # Cycle 6: clear native trees along the REAL live Drusel stream, weir and footbridge
            for pt in [(1086, -6033), (1098, -6034), (1106, -6036), (1113, -6042), (1114, -6054), (1116, -6062),
                       (1119, -6068), (1124, -6071), (1130, -6073), (1136, -6075), (1142, -6077),
                       (1147, -6079), (1149, -6081), (1153, -6084), (1155, -6086), (1158, -6089),
                       (1165, -6092), (1176, -6094), (1190, -6099), (1200, -6106), (1214, -6118),
                       (1228, -6130), (1242, -6144), (1252, -6154), (1255, -6164), (1258, -6173), (1275, -6178)]:
                excl_trees.append((pt[0], pt[1], 4.8))
            excl_trees.append((1130.5, -6073.2, 8.5))
            excl_trees.append((1153.0, -6084.6, 5.0))
            _add_tram_rails(sc, rect, tram_rails)
            _add_tram_platform(sc, "waldorfschule", 1049.1, -6065.5, -0.78, 0.62, 5.2, lx_shifts=(-4.0, -6.0, 0.0), route="4")
            # Cycle 6: verified clear KVG route-4 stop flag beside flat platform end
            _add_kvg_stop_flag(sc, 1042.2, -6072.94, yaw_deg=-141.5, base_y=footprint_min_ground_y(sc.fsb, 1042.2, -6072.94, footprint_r=0.40) - 0.05, route="4")
            cat_pts = _rail_pts_in_rect(tram_rails, rect, step=9)
            if cat_pts:
                _add_catenary_corridor(sc, cat_pts, side_offset=5.2, wire_h=6.15)

        elif key == "se_brabanter_n":
            _add_tram_rails(sc, rect, tram_rails)
            _add_tram_platform(sc, "brabanter", 1443.2, -6326.9, -0.85, -0.53, 2.2, route="4")
            # Cycle 6: verified clear KVG route-4 stop flag beside platform end
            _add_kvg_stop_flag(sc, 1441.26, -6332.77, yaw_deg=148.0, base_y=footprint_min_ground_y(sc.fsb, 1441.26, -6332.77, footprint_r=0.40) - 0.05, route="4")
            cat_pts = _rail_pts_in_rect(tram_rails, rect, step=11)
            if cat_pts:
                _add_catenary_corridor(sc, cat_pts, side_offset=4.8, wire_h=6.15)

        elif key == "se_kurhaus_sued":
            _add_tram_rails(sc, rect, tram_rails)
            cat_pts = _rail_pts_in_rect(tram_rails, rect, step=12)
            if cat_pts:
                _add_catenary_corridor(sc, cat_pts, side_offset=4.9, wire_h=6.15)

        elif key == "ne_kurhaus_ost_s":
            _add_tram_platform(sc, "freibad", 1703.2, -6063.3, -0.34, 0.94, 2.4, with_shelter=True, route="52")

        elif key == "ne_kurhaus_ost_n":
            _add_tram_platform(sc, "doenche", 1725.7, -5687.1, 0.26, 0.97, 2.4, with_shelter=True, lx_shifts=(12.0, 10.0, 0.0), route="52")

        # ------------------------------------------------------------------
        # 2) Compact multi-facade buildings with street-priority LOD
        # ------------------------------------------------------------------
        added = 0
        hero_recs = {}
        v_bld_cap = v_cap - 4200  # reserve budget for post-building walls/fences/furniture
        n_qb = max(1, len(qb))
        for i, b in enumerate(qb):
            cur_v = len(sc.mesh.verts)
            if cur_v >= v_bld_cap - 90:
                break
            street = str((b.get("tags") or {}).get("addr:street") or "")
            near_street = street in MAIN_STREETS
            urban = near_street
            # Dynamic LOD: all street-frontage buildings keep rich framed multi-bay windows;
            # only non-street rear/courtyard blocks fall to compact/low tiers.
            rem = max(1, n_qb - i)
            avg_allowed = (v_bld_cap - cur_v) / float(rem)
            if avg_allowed >= 500.0:
                detail = "normal"
            elif avg_allowed >= 240.0:
                detail = "compact"
            elif near_street:
                detail = "compact" if cur_v < v_bld_cap - 520 else "low"
            else:
                detail = "low" if avg_allowed >= 90.0 else "low"
            rec = _build_compact_building(
                sc, b, i, eid,
                urban_corridor=urban,
                detail=detail,
                shop_list=shop_map.get(id(b)),
                street_frontage=near_street,
                block_key=key,
            )
            if rec is not None:
                added += 1
                if rec["is_church"]:
                    hero_recs["church"] = rec
                    _add_evangelical_church_features(sc, rec)
                elif rec["is_cvjm"]:
                    hero_recs["cvjm"] = rec
                    _add_cvjm_features(sc, rec)
                elif "Kleine Stromer" in str(b.get("name") or ""):
                    hero_recs["kita"] = rec
                    _add_kleine_stromer_features(sc, rec)
        print(f"[KS-066]   {key}: built {added}/{len(qb)} buildings, verts now {len(sc.mesh.verts)}")

        # ------------------------------------------------------------------
        # 3) Hillside retaining walls, garden fences, street furniture, signs
        # ------------------------------------------------------------------
        dense = (len(qb) >= 36)
        # Manual block-specific retaining walls
        if key == "sw_mulang_chinoiserie":
            _add_retaining_wall(sc, [(904.0, -6162.0), (926.0, -6166.0), (948.0, -6162.0), (968.0, -6154.0)], height=1.10)
            _add_retaining_wall(sc, [(916.0, -6108.0), (932.0, -6104.0), (950.0, -6098.0)], height=1.05)
            _add_retaining_wall(sc, [(988.0, -6218.0), (1004.0, -6224.0), (1020.0, -6220.0)], height=1.15)
        elif key == "sw_anthoni_hillside":
            _add_retaining_wall(sc, [(876.0, -6308.0), (900.0, -6314.0), (924.0, -6310.0)], height=1.12)
            _add_retaining_wall(sc, [(962.0, -6354.0), (986.0, -6360.0), (1010.0, -6356.0)], height=1.15)
            _add_retaining_wall(sc, [(742.0, -6348.0), (764.0, -6342.0), (786.0, -6346.0)], height=1.08)
        elif key == "nw_cvjm_hillside":
            _add_retaining_wall(sc, [(868.0, -5640.0), (902.0, -5642.0), (928.0, -5646.0)], height=1.25)
            _add_retaining_wall(sc, [(944.0, -5796.0), (962.0, -5808.0), (984.0, -5816.0)], height=1.10)
            _add_retaining_wall(sc, [(910.0, -5904.0), (932.0, -5910.0), (956.0, -5906.0)], height=1.15)
            _add_retaining_wall(sc, [(972.0, -5972.0), (994.0, -5978.0), (1012.0, -5972.0)], height=1.05)
        elif key == "sc_linden_south":
            _add_retaining_wall(sc, [(1052.0, -6338.0), (1072.0, -6330.0), (1092.0, -6326.0)], height=1.10)
            _add_retaining_wall(sc, [(1128.0, -6276.0), (1148.0, -6270.0), (1168.0, -6274.0)], height=1.15)
            _add_retaining_wall(sc, [(1244.0, -6368.0), (1262.0, -6362.0), (1280.0, -6366.0)], height=1.08)
        elif key == "sc_drusel_quay":
            _add_retaining_wall(sc, [(1128.0, -6088.0), (1148.0, -6082.0), (1168.0, -6072.0)], height=1.10)
            _add_retaining_wall(sc, [(1168.0, -6046.0), (1178.0, -6040.0), (1188.0, -6038.0)], height=1.05)
            _add_retaining_wall(sc, [(1092.0, -6180.0), (1112.0, -6172.0), (1132.0, -6166.0)], height=1.15)
        elif key == "nc_druseltal_s":
            _add_retaining_wall(sc, [(1084.0, -5976.0), (1106.0, -5970.0), (1128.0, -5972.0)], height=1.10)
            _add_retaining_wall(sc, [(1152.0, -5908.0), (1176.0, -5902.0), (1198.0, -5906.0)], height=1.15)
            _add_retaining_wall(sc, [(1216.0, -5862.0), (1236.0, -5856.0), (1256.0, -5860.0)], height=1.05)
        elif key == "nc_druseltal_n":
            _add_retaining_wall(sc, [(1084.0, -5792.0), (1106.0, -5786.0), (1128.0, -5788.0)], height=1.15)
            _add_retaining_wall(sc, [(1192.0, -5766.0), (1212.0, -5760.0), (1230.0, -5764.0)], height=1.08)
            _add_retaining_wall(sc, [(1134.0, -5710.0), (1154.0, -5704.0), (1174.0, -5708.0)], height=1.10)
        elif key == "se_brabanter_n":
            _add_retaining_wall(sc, [(1476.0, -6368.0), (1502.0, -6366.0), (1528.0, -6360.0)], height=1.20)
            _add_retaining_wall(sc, [(1364.0, -6262.0), (1384.0, -6256.0), (1404.0, -6254.0)], height=1.10)
            _add_retaining_wall(sc, [(1548.0, -6328.0), (1568.0, -6322.0), (1588.0, -6324.0)], height=1.08)
        elif key == "se_brabanter_s":
            _add_retaining_wall(sc, [(1518.0, -6148.0), (1538.0, -6142.0), (1558.0, -6144.0)], height=1.08)
            _add_retaining_wall(sc, [(1344.0, -6188.0), (1364.0, -6182.0), (1384.0, -6184.0)], height=1.05)
        elif key == "se_kurhaus_sued":
            _add_retaining_wall(sc, [(1664.0, -6392.0), (1692.0, -6388.0), (1720.0, -6380.0)], height=1.15)
            _add_retaining_wall(sc, [(1746.0, -6286.0), (1768.0, -6282.0), (1790.0, -6276.0)], height=1.05)
            _add_retaining_wall(sc, [(1818.0, -6218.0), (1838.0, -6212.0), (1858.0, -6214.0)], height=1.10)
        elif key == "ne_kurhaus_west":
            _add_retaining_wall(sc, [(1328.0, -6022.0), (1348.0, -6016.0), (1368.0, -6014.0)], height=1.05)
            _add_retaining_wall(sc, [(1436.0, -5972.0), (1456.0, -5966.0), (1476.0, -5968.0)], height=1.05)
            _add_retaining_wall(sc, [(1546.0, -5948.0), (1562.0, -5944.0), (1578.0, -5946.0)], height=1.00)
        elif key == "ne_kw_mid":
            _add_retaining_wall(sc, [(1328.0, -5902.0), (1348.0, -5896.0), (1368.0, -5898.0)], height=1.05)
            _add_retaining_wall(sc, [(1472.0, -5858.0), (1492.0, -5852.0), (1512.0, -5854.0)], height=1.08)
            _add_retaining_wall(sc, [(1548.0, -5822.0), (1566.0, -5816.0), (1584.0, -5818.0)], height=1.02)
        elif key == "ne_kw_nord":
            _add_retaining_wall(sc, [(1478.0, -5762.0), (1498.0, -5756.0), (1518.0, -5758.0)], height=1.05)
            _add_retaining_wall(sc, [(1342.0, -5712.0), (1362.0, -5706.0), (1382.0, -5708.0)], height=1.08)
        elif key == "ne_kurhaus_ost_s":
            _add_retaining_wall(sc, [(1652.0, -6024.0), (1676.0, -6018.0), (1700.0, -6016.0)], height=1.05)
            _add_retaining_wall(sc, [(1772.0, -6018.0), (1792.0, -6012.0), (1812.0, -6014.0)], height=1.08)
            _add_retaining_wall(sc, [(1668.0, -5952.0), (1688.0, -5946.0), (1708.0, -5948.0)], height=1.02)
        elif key == "ne_kurhaus_ost_m":
            _add_retaining_wall(sc, [(1772.0, -5888.0), (1792.0, -5882.0), (1812.0, -5884.0)], height=1.05)
            _add_retaining_wall(sc, [(1668.0, -5858.0), (1688.0, -5852.0), (1708.0, -5854.0)], height=1.05)
            _add_retaining_wall(sc, [(1848.0, -5812.0), (1866.0, -5806.0), (1884.0, -5808.0)], height=1.02)
        elif key == "ne_kurhaus_ost_n":
            _add_retaining_wall(sc, [(1738.0, -5762.0), (1758.0, -5756.0), (1778.0, -5758.0)], height=1.05)
            _add_retaining_wall(sc, [(1668.0, -5722.0), (1688.0, -5716.0), (1708.0, -5718.0)], height=1.05)
            _add_retaining_wall(sc, [(1844.0, -5726.0), (1862.0, -5720.0), (1880.0, -5722.0)], height=1.02)

        # Auto hillside street-frontage walls & low garden fences
        _add_street_hillside_walls(sc, rect, osm_streets, seed=sb["tree_seed"] + 7, max_segs=(10 if dense else 18))
        _add_garden_fences(sc, rect, osm_streets, seed=sb["tree_seed"] + 11, max_runs=(1 if dense else 3))

        # Cycle 4: curated flat curbside parked cars (adds vehicle colliders before bench/planter placement)
        n_cars = _add_safe_parked_cars(sc, key)
        print(f"[KS-066]   {key}: parked cars placed = {n_cars}")

        # Cycle 5: dense curb-side hex planters, benches, lamps and bins in core blocks
        if key == "ne_kurhaus_ost_s":
            _safe_planter(sc, [(1620.0, -6070.0), (1650.0, -6028.0), (1632.0, -6046.0)])
            _safe_bench(sc, [(1674.0, -6010.0, -35.0), (1680.0, -6028.0, 20.0), (1632.0, -6046.0, 65.0)])
            _safe_lamps(sc, [(1656.0, -6016.0), (1662.0, -6004.0)], height=7.7)
        elif key == "ne_kurhaus_ost_n":
            _safe_planter(sc, [(1638.0, -5656.0), (1668.0, -5674.0), (1656.0, -5698.0)])
            _safe_bench(sc, [(1656.0, -5698.0, 70.0), (1662.0, -5698.0, 70.0), (1668.0, -5674.0, 105.0)])
            _safe_lamps(sc, [(1656.0, -5698.0), (1644.0, -5686.0)], height=7.7)
        elif key == "ne_kurhaus_west":
            _safe_planter(sc, [(1420.0, -5944.0), (1414.0, -5956.0), (1384.0, -6004.0)])
            _safe_bench(sc, [(1414.0, -5956.0, 110.0), (1408.0, -5968.0, 20.0), (1384.0, -6004.0, 35.0)])
            _safe_lamps(sc, [(1408.0, -5968.0), (1384.0, -6004.0), (1414.0, -5956.0)], height=7.7)
            _safe_bins(sc, [(1396.0, -5986.0, 20.0), (1456.0, -5960.0, 110.0)])
        elif key == "ne_kw_mid":
            _safe_planter(sc, [(1384.0, -5890.0), (1408.0, -5890.0)])
            _safe_bench(sc, [(1348.0, -5884.0, 40.0), (1354.0, -5872.0, 60.0), (1378.0, -5872.0, 30.0)])
            _safe_lamps(sc, [(1330.0, -5914.0), (1342.0, -5896.0)], height=7.7)
        elif key == "ne_kw_nord":
            _safe_planter(sc, [(1342.0, -5764.0), (1360.0, -5740.0)])
            _safe_bench(sc, [(1324.0, -5776.0, 15.0), (1336.0, -5758.0, 15.0), (1354.0, -5728.0, 60.0)])
            _safe_lamps(sc, [(1360.0, -5740.0), (1366.0, -5728.0)], height=7.7)
        elif key == "sc_linden_south":
            _safe_planter(sc, [(1056.0, -6360.0), (1068.0, -6384.0)])
            _safe_bench(sc, [(1056.0, -6252.0, 30.0), (1062.0, -6246.0, 30.0)])
            _safe_lamps(sc, [(1056.0, -6252.0), (1062.0, -6246.0)], height=7.7)
        elif key == "nc_druseltal_s":
            _safe_planter(sc, [(1116.0, -5888.0), (1134.0, -5864.0)])
            _safe_bench(sc, [(1068.0, -5900.0, 75.0), (1080.0, -5876.0, 75.0), (1098.0, -5882.0, 75.0)])
            _safe_lamps(sc, [(1074.0, -5900.0), (1080.0, -5876.0)], height=7.7)
        elif key == "nc_druseltal_n":
            _safe_planter(sc, [(1092.0, -5794.0), (1092.0, -5788.0)])
            _safe_bench(sc, [(1074.0, -5674.0, 260.0), (1080.0, -5836.0, 160.0)])
            _safe_lamps(sc, [(1080.0, -5740.0), (1086.0, -5728.0)], height=7.7)
        elif key == "sc_drusel_quay":
            _safe_planter(sc, [(1050.0, -6073.0), (1104.0, -6103.0)])
            _safe_bench(sc, [(1056.0, -6079.0, 40.0), (1068.0, -6073.0, 30.0), (1086.0, -6103.0, 60.0)])
            _safe_lamps(sc, [(1056.0, -6079.0), (1086.0, -6103.0)], height=7.7)
            _safe_bins(sc, [(1044.0, -6055.0, 40.0)])
        elif key == "se_kurhaus_sued":
            _safe_planter(sc, [(1650.0, -6138.0), (1656.0, -6132.0)])
            _safe_bench(sc, [(1614.0, -6120.0, 145.0), (1614.0, -6102.0, 145.0), (1620.0, -6090.0, 135.0)])
            _safe_lamps(sc, [(1620.0, -6090.0), (1626.0, -6084.0)], height=7.7)

        # Cycle 6: hanging flower-basket street poles + projecting steel retail sign brackets on secondary shop corridors
        basket_pts = {
            "sc_drusel_quay": [(1050.0, -6068.0, 40.0), (1062.0, -6072.0, 30.0), (1092.0, -6086.0, 60.0), (1062.0, -6085.0, 30.0)],
            "nc_druseltal_s": [(1068.0, -5900.0, 75.0), (1080.0, -5876.0, 75.0), (1098.0, -5882.0, 75.0), (1116.0, -5888.0, 70.0)],
            "nc_druseltal_n": [(1110.0, -5780.0, 260.0), (1210.0, -5740.0, 30.0), (1160.0, -5730.0, 120.0), (1092.0, -5794.0, 260.0)],
            "sc_linden_south": [(1056.0, -6360.0, 30.0), (1068.0, -6384.0, 30.0), (1056.0, -6252.0, 30.0)],
            "ne_kurhaus_west": [(1420.0, -5962.0, 110.0), (1460.0, -5970.0, 20.0), (1490.0, -5980.0, 300.0), (1414.0, -5956.0, 110.0)],
            "ne_kw_mid": [(1490.0, -5860.0, 40.0), (1550.0, -5858.0, 210.0), (1348.0, -5884.0, 40.0), (1384.0, -5890.0, 40.0), (1408.0, -5890.0, 40.0)],
            "ne_kw_nord": [(1364.0, -5740.0, 15.0), (1500.0, -5745.0, 80.0), (1548.0, -5710.0, 20.0), (1360.0, -5740.0, 15.0)],
            "se_brabanter_n": [(1438.0, -6318.0, -36.0), (1486.0, -6312.0, -36.0), (1450.0, -6320.0, -36.0)],
            "se_brabanter_s": [(1444.0, -6154.0, 20.0), (1530.0, -6226.0, 120.0), (1610.0, -6118.0, 145.0), (1470.0, -6186.0, 20.0)],
            "ne_kurhaus_ost_m": [(1772.0, -5884.0, 65.0), (1700.0, -5812.0, 110.0), (1832.0, -5846.0, 15.0), (1718.0, -5906.0, 20.0), (1776.0, -5880.0, 65.0)],
            "ne_kurhaus_ost_s": [(1692.0, -6006.0, -35.0), (1770.0, -6032.0, 65.0), (1820.0, -5960.0, 60.0), (1692.0, -5998.0, -35.0), (1768.0, -6046.0, 20.0)],
            "ne_kurhaus_ost_n": [(1692.0, -5756.0, -35.0), (1798.0, -5706.0, 70.0), (1704.0, -5748.0, -20.0)],
            "se_kurhaus_sued": [(1712.0, -6160.0, 145.0), (1752.0, -6368.0, 55.0), (1614.0, -6120.0, 145.0), (1614.0, -6102.0, 145.0), (1620.0, -6090.0, 135.0)],
            "sw_anthoni_hillside": [(886.5, -6323.5, 93.0), (998.0, -6303.0, 255.0)],
            # Cycle 10: remaining 4 blocks covered (16/16 blocks now host wicker flower baskets/sign brackets)
            "ne_kurhaus_ost_m": [(1799.5, -5855.2, 65.0), (1804.1, -5865.9, 15.0), (1809.1, -5858.1, 15.0)],
            "se_brabanter_n": [(1322.3, -6280.4, -36.0), (1326.7, -6298.7, -36.0), (1333.4, -6290.5, -36.0)],
            "sw_mulang_chinoiserie": [(1030.8, -6232.1, 30.0), (1030.3, -6227.1, 30.0), (1029.8, -6222.2, 30.0)],
            "nw_cvjm_hillside": [(995.0, -5902.5, 84.0), (1004.7, -5895.8, 40.0), (994.4, -5896.5, 84.0)],
        }.get(key)
        if basket_pts:
            _safe_baskets(sc, basket_pts, with_sign_list=[False, True, False])

        # Hedges (wild slope on steep hillsides/historic village, privet elsewhere)
        if key == "sw_mulang_chinoiserie":
            _safe_hedge(sc, [(934.0, -6148.0), (938.0, -6132.0), (944.0, -6124.0)], seed=101, height=1.10)
            _safe_hedge(sc, [(1004.0, -6218.0), (1018.0, -6212.0), (1030.0, -6216.0)], seed=102, height=1.10)
            # Cycle 4: hillside understory hedges framing the Mulang clearing
            _safe_hedge(sc, [(976.0, -6188.0), (988.0, -6196.0), (1002.0, -6198.0)], seed=103, height=1.12, width=0.92, style="wild_shrub_slope")
            _safe_hedge(sc, [(924.0, -6168.0), (918.0, -6176.0), (912.0, -6184.0)], seed=104, height=1.08, width=0.90, style="wild_shrub_slope")
        elif key == "sw_anthoni_hillside":
            _safe_hedge(sc, [(904.0, -6316.0), (920.0, -6308.0), (938.0, -6312.0)], seed=162, style="wild_shrub_slope")
            _safe_hedge(sc, [(1008.0, -6358.0), (1022.0, -6352.0), (1034.0, -6356.0)], seed=163, style="wild_shrub_slope")
            # Cycle 4: more understory hedges on the Steinhöfer/Mulang slope
            _safe_hedge(sc, [(850.0, -6326.0), (864.0, -6330.0), (878.0, -6326.0)], seed=164, height=1.10, width=0.90, style="wild_shrub_slope")
            _safe_hedge(sc, [(940.0, -6372.0), (956.0, -6376.0), (972.0, -6372.0)], seed=165, height=1.15, width=0.95, style="wild_shrub_slope")
        elif key == "nw_cvjm_hillside":
            _safe_hedge(sc, [(986.0, -5744.0), (996.0, -5758.0), (1002.0, -5768.0)], seed=121)
            _safe_hedge(sc, [(868.0, -5704.0), (884.0, -5710.0), (898.0, -5716.0)], seed=123)
            _safe_hedge(sc, [(918.0, -5812.0), (932.0, -5818.0), (944.0, -5822.0)], seed=124, height=1.08, style="wild_shrub_slope")
        elif key == "sc_linden_south":
            _safe_hedge(sc, [(1164.0, -6348.0), (1178.0, -6342.0), (1192.0, -6346.0)], seed=161, style="wild_shrub_slope")
        elif key == "sc_drusel_quay":
            _safe_hedge(sc, [(1162.0, -6084.0), (1174.0, -6080.0), (1184.0, -6074.0)], seed=151, height=1.05, style="wild_shrub_slope")
            _safe_hedge(sc, [(1126.0, -6056.0), (1138.0, -6054.0), (1146.0, -6052.0)], seed=152, height=0.95, style="wild_shrub_slope")
            # Cycle 4: riparian bank sedge hedge run along upper Drusel quay
            _safe_hedge(sc, [(1155.0, -6044.0), (1158.0, -6038.0), (1161.0, -6032.0)], seed=153, height=1.02, width=0.88, style="wild_shrub_slope")
        elif key == "nc_druseltal_s":
            _safe_hedge(sc, [(1182.0, -5998.0), (1196.0, -5992.0), (1208.0, -5996.0)], seed=141)
            _safe_hedge(sc, [(1104.0, -5908.0), (1118.0, -5902.0), (1130.0, -5906.0)], seed=142)
        elif key == "nc_druseltal_n":
            _safe_hedge(sc, [(1204.0, -5812.0), (1218.0, -5806.0), (1230.0, -5810.0)], seed=143)
        elif key == "se_brabanter_n":
            _safe_hedge(sc, [(1316.0, -6138.0), (1332.0, -6134.0), (1348.0, -6130.0)], seed=111)
        elif key == "se_brabanter_s":
            _safe_hedge(sc, [(1696.0, -6178.0), (1712.0, -6174.0), (1726.0, -6170.0)], seed=113)
        elif key == "se_kurhaus_sued":
            _safe_hedge(sc, [(1764.0, -6228.0), (1780.0, -6222.0), (1794.0, -6226.0)], seed=114)
            _safe_hedge(sc, [(1688.0, -6142.0), (1702.0, -6138.0), (1716.0, -6144.0)], seed=115, height=1.08)
        elif key == "ne_kurhaus_west":
            _safe_hedge(sc, [(1322.0, -5842.0), (1338.0, -5848.0), (1352.0, -5854.0)], seed=131)
            _safe_hedge(sc, [(1485.0, -5925.0), (1500.0, -5918.0), (1512.0, -5914.0)], seed=132)
        elif key == "ne_kw_mid":
            _safe_hedge(sc, [(1424.0, -5866.0), (1438.0, -5860.0), (1450.0, -5864.0)], seed=135)
        elif key == "ne_kw_nord":
            _safe_hedge(sc, [(1532.0, -5742.0), (1546.0, -5736.0), (1558.0, -5740.0)], seed=136)
        elif key == "ne_kurhaus_ost_s":
            _safe_hedge(sc, [(1692.0, -6018.0), (1706.0, -6012.0), (1720.0, -6008.0)], seed=133)
        elif key == "ne_kurhaus_ost_m":
            _safe_hedge(sc, [(1806.0, -5888.0), (1820.0, -5882.0), (1832.0, -5878.0)], seed=134)
            _safe_hedge(sc, [(1716.0, -5842.0), (1730.0, -5838.0), (1744.0, -5842.0)], seed=138, height=1.06)
            _safe_hedge(sc, [(1662.0, -5792.0), (1676.0, -5796.0), (1690.0, -5792.0)], seed=139, height=1.04)
        elif key == "ne_kurhaus_ost_n":
            _safe_hedge(sc, [(1682.0, -5742.0), (1696.0, -5736.0), (1708.0, -5740.0)], seed=137)
            _safe_hedge(sc, [(1784.0, -5748.0), (1798.0, -5742.0), (1812.0, -5746.0)], seed=140, height=1.06)

        # Benches (compact blocks get 1-2, sparse blocks 3-4)
        if key == "sw_mulang_chinoiserie":
            _safe_bench(sc, [(928.0, -6126.0, 35.0), (964.0, -6154.0, 125.0), (1040.0, -6158.0, 200.0), (996.0, -6206.0, 310.0)])
        elif key == "sw_anthoni_hillside":
            _safe_bench(sc, [(968.0, -6344.0, 25.0), (890.0, -6324.0, 110.0), (1018.0, -6306.0, 200.0)])
        elif key == "nw_cvjm_hillside":
            _safe_bench(sc, [(986.0, -5732.0, 84.0), (994.0, -5776.0, 84.0), (962.0, -5850.0, 60.0), (880.0, -5702.0, 0.0)])
        elif key == "sc_linden_south":
            _safe_bench(sc, [(1182.0, -6288.0, 30.0), (1250.0, -6348.0, 110.0)])
        elif key == "sc_drusel_quay":
            _safe_bench(sc, [(1038.0, -6072.0, 40.0), (1104.0, -6216.0, 300.0), (1136.0, -6054.0, 20.0), (1200.0, -6150.0, 180.0)])
        elif key == "nc_druseltal_s":
            _safe_bench(sc, [(1168.0, -5982.0, 15.0), (1140.0, -5888.0, 75.0), (1216.0, -5890.0, 160.0)])
        elif key == "nc_druseltal_n":
            _safe_bench(sc, [(1216.0, -5810.0, 160.0), (1092.0, -5764.0, 260.0), (1160.0, -5718.0, 30.0)])
        elif key == "se_brabanter_n":
            _safe_bench(sc, [(1344.0, -6228.0, -25.0), (1460.0, -6332.0, -36.0)])
        elif key == "se_brabanter_s":
            _safe_bench(sc, [(1444.0, -6154.0, 20.0), (1620.0, -6176.0, 145.0)])
        elif key == "se_kurhaus_sued":
            _safe_bench(sc, [(1712.0, -6188.0, 145.0), (1752.0, -6368.0, 55.0), (1792.0, -6380.0, 128.0)])
        elif key == "ne_kurhaus_west":
            _safe_bench(sc, [(1442.0, -5904.0, 110.0), (1492.0, -5768.0, -35.0)])
        elif key == "ne_kw_mid":
            _safe_bench(sc, [(1492.0, -5828.0, 40.0), (1552.0, -5862.0, 210.0)])
        elif key == "ne_kw_nord":
            _safe_bench(sc, [(1364.0, -5738.0, 15.0), (1508.0, -5732.0, 80.0)])
        elif key == "ne_kurhaus_ost_s":
            _safe_bench(sc, [(1692.0, -6006.0, -35.0), (1772.0, -6034.0, 65.0)])
        elif key == "ne_kurhaus_ost_m":
            _safe_bench(sc, [(1772.0, -5884.0, 65.0), (1832.0, -5846.0, 15.0), (1688.0, -5812.0, 110.0)])
        elif key == "ne_kurhaus_ost_n":
            _safe_bench(sc, [(1692.0, -5756.0, -35.0), (1802.0, -5706.0, 70.0), (1722.0, -5762.0, 105.0)])

        # Planters
        if key == "sw_mulang_chinoiserie":
            _safe_planter(sc, [(962.0, -6112.0), (954.0, -6104.0), (988.0, -6184.0), (1020.0, -6140.0), (972.0, -6198.0)])
        elif key == "sw_anthoni_hillside":
            _safe_planter(sc, [(930.0, -6330.0), (1010.0, -6348.0), (786.0, -6338.0), (990.0, -6298.0)])
        elif key == "nw_cvjm_hillside":
            _safe_planter(sc, [(992.0, -5710.0), (1004.0, -5785.0), (962.0, -5850.0), (1020.0, -5944.0), (902.0, -5632.0)])
        elif key == "sc_linden_south":
            _safe_planter(sc, [(1168.0, -6280.0), (1246.0, -6354.0), (1098.0, -6348.0)])
        elif key == "sc_drusel_quay":
            _safe_planter(sc, [(1124.0, -6214.0), (1055.0, -6122.0), (1176.0, -6070.0), (1088.0, -6148.0), (1192.0, -6042.0)])
        elif key == "nc_druseltal_s":
            _safe_planter(sc, [(1168.0, -5992.0), (1144.0, -5884.0), (1218.0, -5894.0), (1222.0, -5952.0)])
        elif key == "nc_druseltal_n":
            _safe_planter(sc, [(1218.0, -5814.0), (1100.0, -5772.0), (1090.0, -5712.0), (1168.0, -5722.0)])
        elif key == "se_brabanter_n":
            _safe_planter(sc, [(1320.0, -6314.0), (1480.0, -6346.0), (1584.0, -6294.0)])
        elif key == "se_brabanter_s":
            _safe_planter(sc, [(1320.0, -6168.0), (1452.0, -6178.0), (1584.0, -6182.0)])
        elif key == "se_kurhaus_sued":
            _safe_planter(sc, [(1630.0, -6175.0), (1815.0, -6205.0), (1700.0, -6338.0), (1736.0, -6138.0)])
        elif key == "ne_kurhaus_west":
            _safe_planter(sc, [(1318.0, -5868.0), (1438.0, -5912.0), (1510.0, -5802.0), (1556.0, -5858.0), (1424.0, -5982.0), (1352.0, -5742.0)])
        elif key == "ne_kw_mid":
            _safe_planter(sc, [(1340.0, -5876.0), (1458.0, -5880.0), (1546.0, -5832.0)])
        elif key == "ne_kw_nord":
            _safe_planter(sc, [(1372.0, -5746.0), (1464.0, -5718.0), (1552.0, -5726.0)])
        elif key == "ne_kurhaus_ost_s":
            _safe_planter(sc, [(1648.0, -5960.0), (1748.0, -5998.0), (1824.0, -5972.0), (1758.0, -6052.0)])
        elif key == "ne_kurhaus_ost_m":
            _safe_planter(sc, [(1658.0, -5868.0), (1768.0, -5888.0), (1824.0, -5824.0), (1706.0, -5836.0)])
        elif key == "ne_kurhaus_ost_n":
            _safe_planter(sc, [(1688.0, -5748.0), (1774.0, -5712.0), (1858.0, -5706.0)])

        # Bollards
        if key == "sw_mulang_chinoiserie":
            _safe_bollard(sc, [(968.0, -6110.0), (976.0, -6108.0), (988.0, -6190.0), (962.0, -6120.0)])
        elif key == "nw_cvjm_hillside":
            _safe_bollard(sc, [(990.0, -5726.0), (998.0, -5742.0), (1004.0, -5760.0), (984.0, -5708.0)])
        elif key == "sc_drusel_quay":
            _safe_bollard(sc, [(1120.0, -6208.0), (1108.0, -6212.0), (1036.0, -6080.0), (1054.0, -6082.0)])
        elif key == "se_brabanter_n":
            _safe_bollard(sc, [(1458.0, -6340.0), (1470.0, -6346.0), (1482.0, -6352.0)])
        elif key == "se_brabanter_s":
            _safe_bollard(sc, [(1552.0, -6200.0), (1564.0, -6206.0), (1372.0, -6126.0)])
        elif key == "ne_kurhaus_west":
            _safe_bollard(sc, [(1516.0, -5804.0), (1528.0, -5798.0), (1452.0, -5876.0), (1464.0, -5870.0)])
        elif key == "ne_kw_mid":
            _safe_bollard(sc, [(1572.0, -5852.0), (1584.0, -5846.0)])
        elif key == "ne_kw_nord":
            _safe_bollard(sc, [(1360.0, -5744.0), (1372.0, -5740.0)])
        elif key == "ne_kurhaus_ost_s":
            _safe_bollard(sc, [(1640.0, -6062.0), (1654.0, -6068.0)])
        elif key == "ne_kurhaus_ost_m":
            _safe_bollard(sc, [(1786.0, -5922.0), (1798.0, -5916.0)])
        elif key == "ne_kurhaus_ost_n":
            _safe_bollard(sc, [(1714.0, -5742.0), (1726.0, -5738.0)])

        # Post boxes
        if key == "nw_cvjm_hillside":
            _safe_postbox(sc, [(872.0, -5694.0, 15.0)])
        elif key == "sw_mulang_chinoiserie":
            _safe_postbox(sc, [(962.0, -6110.0, 18.0)])
        elif key == "nc_druseltal_n":
            _safe_postbox(sc, [(1148.0, -5774.0, 12.0)])
        elif key == "ne_kurhaus_west":
            _safe_postbox(sc, [(1464.0, -5784.0, 40.0)])
        elif key == "se_brabanter_s":
            _safe_postbox(sc, [(1568.0, -6216.0, -25.0)])
        elif key == "ne_kurhaus_ost_m":
            _safe_postbox(sc, [(1668.0, -5892.0, -15.0)])

        # Street lamps (batch adds grounding + dedup)
        lamp_pts = {
            "sw_mulang_chinoiserie": [(930.0, -6150.0), (1022.0, -6110.0), (1010.0, -6224.0), (896.0, -6172.0), (974.0, -6218.0)],
            "sw_anthoni_hillside": [(890.0, -6320.0), (960.0, -6330.0), (1020.0, -6260.0), (760.0, -6340.0)],
            "nw_cvjm_hillside": [(970.0, -5680.0), (982.0, -5745.0), (995.0, -5815.0), (1004.0, -5900.0), (1016.0, -6000.0), (958.0, -5758.0), (924.0, -5822.0)],
            "sc_linden_south": [(1068.0, -6246.0), (1146.0, -6296.0), (1230.0, -6250.0), (1286.0, -6338.0)],
            "sc_drusel_quay": [(1038.0, -6078.0), (1110.0, -6170.0), (1150.0, -6120.0), (1180.0, -6210.0), (1070.0, -6330.0)],
            "nc_druseltal_s": [(1150.0, -5992.0), (1124.0, -5910.0), (1204.0, -5860.0), (1216.0, -5968.0)],
            "nc_druseltal_n": [(1106.0, -5782.0), (1222.0, -5742.0), (1172.0, -5698.0), (1140.0, -5810.0)],
            "se_brabanter_n": [(1330.0, -6210.0), (1395.0, -6300.0), (1515.0, -6305.0), (1552.0, -6262.0)],
            "se_brabanter_s": [(1368.0, -6182.0), (1476.0, -6150.0), (1590.0, -6138.0)],
            "se_kurhaus_sued": [(1635.0, -6338.0), (1770.0, -6375.0), (1840.0, -6265.0), (1620.0, -6226.0)],
            "ne_kurhaus_west": [(1345.0, -5745.0), (1455.0, -5825.0), (1565.0, -5905.0), (1495.0, -5742.0), (1412.0, -5892.0), (1545.0, -5712.0)],
            "ne_kw_mid": [(1340.0, -5860.0), (1456.0, -5892.0), (1560.0, -5836.0)],
            "ne_kw_nord": [(1376.0, -5744.0), (1490.0, -5724.0), (1552.0, -5720.0)],
            "ne_kurhaus_ost_s": [(1655.0, -5985.0), (1745.0, -6055.0), (1815.0, -5935.0), (1838.0, -6002.0)],
            "ne_kurhaus_ost_m": [(1668.0, -5916.0), (1745.0, -5904.0), (1815.0, -5862.0)],
            "ne_kurhaus_ost_n": [(1684.0, -5806.0), (1768.0, -5704.0), (1850.0, -5716.0)],
        }.get(key)
        if lamp_pts:
            _safe_lamps(sc, lamp_pts, height=7.7)

        # Zebra crossings (asphalt-flush RM_WhiteStripeDE)
        if key == "nw_cvjm_hillside":
            _add_rm_zebra(sc, (966.0, -5788.0), (980.0, -5782.0), width=3.0)
            _add_rm_zebra(sc, (1006.0, -6018.0), (1020.0, -6026.0), width=3.0)
        elif key == "sc_linden_south":
            _add_rm_zebra(sc, (1122.0, -6272.0), (1136.0, -6266.0), width=3.0)
        elif key == "sc_drusel_quay":
            _add_rm_zebra(sc, (1088.0, -6164.0), (1104.0, -6156.0), width=3.0)
        elif key == "nc_druseltal_s":
            _add_rm_zebra(sc, (1150.0, -5992.0), (1164.0, -6000.0), width=3.0)
        elif key == "nc_druseltal_n":
            _add_rm_zebra(sc, (1088.0, -5796.0), (1102.0, -5788.0), width=3.0)
        elif key == "se_brabanter_n":
            _add_rm_zebra(sc, (1464.0, -6298.0), (1478.0, -6310.0), width=3.0)
            _add_rm_zebra(sc, (1572.0, -6328.0), (1584.0, -6314.0), width=3.0)
        elif key == "se_brabanter_s":
            _add_rm_zebra(sc, (1478.0, -6184.0), (1492.0, -6174.0), width=3.0)
        elif key == "se_kurhaus_sued":
            _add_rm_zebra(sc, (1728.0, -6116.0), (1744.0, -6126.0), width=3.0)
        elif key == "ne_kurhaus_west":
            _add_rm_zebra(sc, (1518.0, -5845.0), (1534.0, -5835.0), width=3.2)
            _add_rm_zebra(sc, (1432.0, -5690.0), (1446.0, -5698.0), width=3.0)
        elif key == "ne_kw_mid":
            _add_rm_zebra(sc, (1488.0, -5882.0), (1502.0, -5874.0), width=3.0)
        elif key == "ne_kw_nord":
            _add_rm_zebra(sc, (1468.0, -5708.0), (1482.0, -5700.0), width=3.0)
        elif key == "ne_kurhaus_ost_s":
            _add_rm_zebra(sc, (1618.0, -5985.0), (1634.0, -5975.0), width=3.2)
            _add_rm_zebra(sc, (1752.0, -6092.0), (1768.0, -6102.0), width=3.2)
        elif key == "ne_kurhaus_ost_m":
            _add_rm_zebra(sc, (1708.0, -5896.0), (1722.0, -5904.0), width=3.2)
        elif key == "ne_kurhaus_ost_n":
            _add_rm_zebra(sc, (1716.0, -5766.0), (1730.0, -5776.0), width=3.0)

        # NVV stop pylons (extra standalone stops)
        if key == "nw_cvjm_hillside":
            _safe_pylon(sc, [(986.0, -5712.0, 84.0), (992.0, -5762.0, -96.0)])
        elif key == "sc_drusel_quay":
            _safe_pylon(sc, [(1036.0, -6082.0, 40.0)])
        elif key == "ne_kurhaus_west":
            _safe_pylon(sc, [(1420.0, -5944.0, -35.0), (1478.0, -5988.0, 110.0)])
            _safe_tram_flags(sc, [(1452.0, -5978.0, 20.0)], route="4")
        elif key == "ne_kurhaus_ost_s":
            _safe_pylon(sc, [(1720.0, -6064.0, -20.0), (1644.0, -6048.0, 25.0)])
            _safe_tram_flags(sc, [(1708.0, -6064.0, 40.0)], route="52")
        elif key == "ne_kurhaus_ost_n":
            _safe_pylon(sc, [(1742.0, -5692.0, 15.0), (1712.0, -5676.0, -10.0)])
            _safe_tram_flags(sc, [(1728.0, -5670.0, 30.0)], route="52")

        # Traffic signals near real junctions (probed clear sidewalk corners)
        sig_pts = {
            "nc_druseltal_n": [(1311.0, -5816.0, 0.0)],
            "se_brabanter_n": [(1415.3, -6345.9, 180.0), (1504.6, -6294.9, 90.0)],
            "se_brabanter_s": [(1594.6, -6116.2, 200.0)],
            "se_kurhaus_sued": [(1736.7, -6125.7, 270.0), (1857.5, -6098.4, 300.0)],
            "ne_kw_mid": [(1507.3, -5935.2, 40.0), (1556.0, -5945.4, 120.0)],
            "ne_kw_nord": [(1371.8, -5651.8, 160.0), (1403.1, -5659.4, 140.0), (1560.0, -5679.3, 100.0)],
            "ne_kurhaus_ost_s": [(1736.7, -6125.7, 270.0), (1857.5, -6098.4, 300.0)],
            "ne_kurhaus_ost_m": [(1668.4, -5929.5, 60.0)],
            "ne_kurhaus_ost_n": [(1735.7, -5708.1, 120.0), (1731.1, -5679.4, 60.0)],
        }.get(key)
        if sig_pts:
            _safe_signals(sc, sig_pts)

        # Waste bins & bike racks near shops / stops
        bin_pts = {
            "sw_mulang_chinoiserie": [(952.0, -6115.0, 20.0)],
            "nw_cvjm_hillside": [(988.0, -5724.0, 84.0), (896.0, -5700.0, 0.0)],
            "sc_drusel_quay": [(1044.0, -6070.0, 40.0), (1138.0, -6060.0, 20.0)],
            "se_brabanter_n": [(1438.0, -6318.0, -36.0), (1486.0, -6312.0, 10.0)],
            "se_brabanter_s": [(1470.0, -6186.0, 20.0), (1544.0, -6176.0, 30.0)],
            "ne_kurhaus_west": [(1456.0, -5900.0, 110.0), (1512.0, -5810.0, -35.0), (1364.0, -5752.0, 20.0)],
            "ne_kurhaus_ost_s": [(1692.0, -5998.0, -35.0), (1768.0, -6046.0, 20.0), (1824.0, -5960.0, 60.0)],
            "ne_kw_mid": [(1470.0, -5876.0, 20.0), (1562.0, -5838.0, 10.0)],
            "ne_kw_nord": [(1460.0, -5718.0, 20.0), (1364.0, -5740.0, 0.0)],
            "ne_kurhaus_ost_m": [(1718.0, -5906.0, 20.0), (1832.0, -5852.0, 90.0)],
            "ne_kurhaus_ost_n": [(1704.0, -5748.0, -20.0)],
        }.get(key)
        if bin_pts:
            _safe_bins(sc, bin_pts)

        rack_pts = {
            "nw_cvjm_hillside": [(984.0, -5736.0, 84.0), (990.5, -5712.0, 84.0)],
            "nc_druseltal_s": [(1116.0, -5888.0, 75.0), (1080.0, -5876.0, 75.0), (1074.0, -5886.0, 75.0)],
            "sc_linden_south": [(1056.0, -6360.0, 30.0), (1068.0, -6384.0, 30.0)],
            "se_kurhaus_sued": [(1614.0, -6128.0, 145.0), (1620.0, -6120.0, 145.0)],
            "se_brabanter_s": [(1444.0, -6154.0, 20.0), (1530.0, -6226.0, 120.0)],
            "sc_drusel_quay": [(1042.0, -6076.0, 40.0), (1041.0, -6064.0, 40.0)],
            "se_brabanter_n": [(1448.0, -6338.0, -36.0), (1452.5, -6341.5, -36.0)],
            "se_brabanter_s": [(1500.0, -6214.0, 20.0)],
            "ne_kurhaus_west": [(1466.0, -5896.0, 110.0), (1452.0, -5908.0, 110.0), (1323.0, -6050.0, 0.0), (1323.0, -6068.0, 0.0)],
            "ne_kw_mid": [(1500.0, -5868.0, 40.0), (1548.0, -5872.0, 210.0)],
            "ne_kw_nord": [(1504.0, -5752.0, 80.0), (1362.0, -5734.0, 15.0)],
            "ne_kurhaus_ost_s": [(1700.0, -6010.0, -35.0), (1708.0, -6058.0, -35.0), (1764.0, -6042.0, 65.0)],
            "ne_kurhaus_ost_m": [(1724.0, -5904.0, 20.0), (1776.0, -5880.0, 65.0)],
            "ne_kurhaus_ost_n": [(1704.0, -5756.0, 30.0), (1724.0, -5682.0, 0.0)],
        }.get(key)
        if rack_pts:
            _safe_bike_racks(sc, rack_pts)

        # Cycle 7: Berlin-style lit advertising columns (Litfasssaeulen) at commercial corners / tram stops
        adcol_pts = {
            "sc_drusel_quay": [(1052.0, -6064.0, 30.0), (1044.0, -6051.0, 40.0), (1062.0, -6085.0, 30.0), (1066.0, -6071.0, 40.0)],
            "se_brabanter_n": [(1450.0, -6320.0, -36.0), (1477.5, -6317.5, -36.0)],
            "ne_kurhaus_west": [(1470.0, -5964.0, 110.0), (1424.0, -5960.0, 110.0), (1326.0, -5940.0, -50.0), (1328.0, -6062.0, -45.0), (1340.0, -6028.0, 36.0)],
            "ne_kw_mid": [(1486.0, -5862.0, 40.0), (1324.0, -5922.0, -53.0), (1330.0, -5914.0, -53.0), (1336.0, -5926.0, -53.0), (1336.0, -5854.0, 37.0), (1340.0, -5836.0, 37.0)],
            "ne_kw_nord": [(1502.0, -5748.0, 80.0), (1362.0, -5730.0, 15.0), (1333.5, -5757.5, 34.0), (1347.0, -5739.5, 34.0)],
            "ne_kurhaus_ost_s": [(1696.0, -6002.0, -35.0), (1768.0, -6036.0, 65.0)],
            "ne_kurhaus_ost_m": [(1770.0, -5880.0, 65.0), (1724.0, -5904.0, 20.0), (1776.0, -5880.0, 65.0)],
            "ne_kurhaus_ost_n": [(1694.0, -5752.0, -35.0), (1720.0, -5680.0, 0.0), (1640.0, -5720.0, -90.0)],
            "se_kurhaus_sued": [(1714.0, -6156.0, 145.0), (1614.0, -6128.0, 145.0), (1620.0, -6120.0, 145.0), (1614.0, -6302.0, 55.0), (1620.0, -6090.0, 135.0)],
            # Cycle 9: remaining 7 blocks now covered (16/16 blocks have Litfasssaeulen)
            "sw_mulang_chinoiserie": [(1029.8, -6229.0, 30.0), (1028.9, -6214.7, 30.0)],
            "sw_anthoni_hillside": [(615.4, -6396.5, 60.0), (622.5, -6394.2, 60.0), (636.7, -6389.4, 60.0)],
            "nw_cvjm_hillside": [(1009.0, -6034.5, 84.0), (1034.3, -6044.7, 40.0), (1015.2, -6075.4, 30.0)],
            "sc_linden_south": [(1224.8, -6217.9, 130.0), (1232.6, -6224.2, 130.0), (1240.3, -6230.6, 130.0)],
            "nc_druseltal_s": [(1093.1, -5883.0, 75.0), (1301.8, -5969.8, 45.0)],
            "nc_druseltal_n": [(1087.0, -5665.5, 80.0), (1089.1, -5653.1, 80.0)],
            "se_brabanter_s": [(1507.5, -6102.8, 49.0), (1513.1, -6094.5, 49.0)],
        }.get(key)
        if adcol_pts:
            _safe_ad_columns(sc, adcol_pts)

        # StVO street signs (from real FSB sign positions)
        _safe_fsb_signs(sc, rect, fsb_signs, max_n=(5 if dense else 7), seed=sb["tree_seed"])

        # ------------------------------------------------------------------
        # 4) Mixed native trees (0 GLB verts) + fallback furniture if budget
        # ------------------------------------------------------------------
        _scatter_trees(
            sc, rect,
            count=sb["tree_target"],
            seed=sb["tree_seed"],
            species_mix=sb["species_mix"],
            excl_circles=excl_trees,
            explicit=[(1026.0, -6143.0, "oak", 1.48, 12.0)] if key == "sw_mulang_chinoiserie" else None,
        )
        if len(sc.mesh.verts) < v_cap - 1400:
            _safe_planter(sc, [
                (x0 + 0.25 * (x1 - x0), z0 + 0.25 * (z1 - z0)),
                (x0 + 0.75 * (x1 - x0), z0 + 0.75 * (z1 - z0)),
            ])
        if len(sc.mesh.verts) < v_cap - 800:
            _safe_lamps(sc, [
                (x0 + 0.25 * (x1 - x0), z0 + 0.50 * (z1 - z0)),
                (x0 + 0.75 * (x1 - x0), z0 + 0.50 * (z1 - z0)),
            ], height=7.8)

        # ------------------------------------------------------------------
        # 5) Export GLB (Tier 3 limit <= 2.20 MiB)
        # ------------------------------------------------------------------
        glb = _glb_path(eid)
        _sanitize_scene_mesh(sc)
        print(f"[KS-066] Exporting {glb} (verts={len(sc.mesh.verts)}, tris={sc.mesh.triangle_count()})...")
        ok, rep = sc.build_and_verify(glb, max_mib=MAX_MIB, raise_on_fail=False)
        sz_mib = os.path.getsize(glb) / 1048576.0 if os.path.exists(glb) else 0.0
        print(
            f"[KS-066] {eid}: ok={ok} blds={added}/{len(qb)} size={sz_mib:.3f} MiB verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} "
            f"road_hits={rep.get('road_hits')} lev={rep.get('levitation_props', 0)} trees={len(sc.tree_instances)}"
        )
        if not ok:
            print(f"[KS-066] WARNING detail for {eid}: {rep.get('errors') or rep}")
        all_blds_built += added
        all_trees += len(sc.tree_instances)
        mask_rect = [{"minX": round(x0 + 0.02, 2), "maxX": round(x1 - 0.02, 2), "minZ": round(z0 + 0.02, 2), "maxZ": round(z1 - 0.02, 2)}]
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": sb["name"],
            "glb": glb,
            "report": rep,
            "extra_masks": mask_rect,
        })
        manifest["blocks"].append({
            "id": eid,
            "glb": glb,
            "size_mib": round(sz_mib, 4),
            "buildings": added,
            "candidates": len(qb),
            "trees": len(sc.tree_instances),
            "verts": len(sc.mesh.verts),
            "tris": sc.mesh.triangle_count(),
            "colliders": len(sc.collision_boxes),
        })

    manifest["total_buildings"] = all_blds_built
    manifest["total_trees"] = all_trees
    os.makedirs(os.path.join(SDIR, "build"), exist_ok=True)
    with open(os.path.join(SDIR, "build", "ks066_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # Register all 15 sub-blocks + native trees atomically
    if _only_blocks:
        print("[KS-066] KS066_BLOCKS filter active; skipping sector registration.")
        return
    print(f"[KS-066] Registering {len(built_specs)} sub-block scenes + {all_trees} native trees...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"].get("existing_landmark_ids", []),
    )
    print("[KS-066] Registration result:", {k: v for k, v in res.items() if k in ("count", "glbs", "trees", "mask_overlaps")} if isinstance(res, dict) else res)

    # Write Cycle 7 hero QA cameras JSON
    cycle_dir = os.path.join(SDIR, "renders", "cycle_11")
    os.makedirs(cycle_dir, exist_ok=True)
    hero_cams = [
        {"id": "hero_mulang_pagoda", "pos": (972.0, -6118.0), "target": (945.0, -6140.0), "pitch": 10.0, "vfov": 58.0, "eye": 2.5},
        {"id": "hero_mulang_pagoda_side", "pos": (964.0, -6162.0), "target": (945.0, -6140.0), "pitch": 8.0, "vfov": 58.0, "eye": 2.6},
        {"id": "hero_mulang_stairs", "pos": (975.0, -6152.0), "target": (949.0, -6142.0), "pitch": 9.0, "vfov": 60.0, "eye": 2.4},
        {"id": "hero_mulang_village", "pos": (955.0, -6114.0), "target": (947.0, -6136.0), "pitch": 4.0, "vfov": 60.0, "eye": 2.4},
        {"id": "hero_mulang_teahouse", "pos": (950.0, -6158.0), "target": (960.0, -6166.0), "pitch": 4.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_chinoiserie_gate", "pos": (938.0, -6106.0), "target": (958.0, -6116.0), "pitch": 4.0, "vfov": 55.0, "eye": 2.3},
        {"id": "hero_chinoiserie_gate2", "pos": (994.0, -6172.0), "target": (980.0, -6188.0), "pitch": 4.0, "vfov": 55.0, "eye": 2.3},
        {"id": "hero_drusel_footbridge", "pos": (1136.5, -6080.5), "target": (1130.5, -6073.2), "pitch": -2.0, "vfov": 60.0, "eye": 2.2},
        {"id": "hero_drusel_rocks", "pos": (1161.5, -6099.0), "target": (1170.0, -6092.5), "pitch": 0.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_drusel_quay", "pos": (1205.0, -6108.0), "target": (1176.0, -6094.0), "pitch": 0.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_drusel_stream_up", "pos": (1104.0, -6044.0), "target": (1116.5, -6062.0), "pitch": 0.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_waldorf_tram", "pos": (1036.0, -6082.0), "target": (1054.0, -6062.0), "pitch": 0.0, "vfov": 65.0, "eye": 2.5},
        {"id": "hero_brabanter_tram", "pos": (1454.0, -6336.0), "target": (1442.0, -6327.0), "pitch": 0.0, "vfov": 65.0, "eye": 2.5},
        {"id": "hero_kurhaus_shops", "pos": (1546.0, -6198.0), "target": (1512.0, -6222.0), "pitch": 4.0, "vfov": 62.0, "eye": 2.5},
        {"id": "hero_kurhaus_mid", "pos": (1580.0, -6150.0), "target": (1618.0, -6060.0), "pitch": 4.0, "vfov": 62.0, "eye": 2.5},
        {"id": "hero_druseltal_corridor", "pos": (1520.0, -5685.0), "target": (1600.0, -5698.0), "pitch": 3.0, "vfov": 62.0, "eye": 2.5},
        {"id": "hero_claar_zahnarzte", "pos": (1382.0, -5712.0), "target": (1352.0, -5693.0), "pitch": 4.0, "vfov": 60.0, "eye": 2.5},
        {"id": "hero_ev_church", "pos": (1612.0, -6104.0), "target": (1592.0, -6083.0), "pitch": 8.0, "vfov": 60.0, "eye": 2.5},
        {"id": "hero_cvjm", "pos": (916.0, -5694.0), "target": (879.0, -5676.0), "pitch": 8.0, "vfov": 60.0, "eye": 2.5},
        {"id": "hero_freibad_stop", "pos": (1708.0, -6070.0), "target": (1703.0, -6063.0), "pitch": 0.0, "vfov": 65.0, "eye": 2.5},
        # Cycle 4 QA verification cameras
        {"id": "hero_mulang_pond_garden", "pos": (928.0, -6168.0), "target": (948.0, -6138.0), "pitch": 7.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_drusel_boulders", "pos": (1122.0, -6063.5), "target": (1130.5, -6073.2), "pitch": -2.0, "vfov": 62.0, "eye": 2.2},
        {"id": "hero_kurhaus_cars_brabanter", "pos": (1538.0, -6114.5), "target": (1530.5, -6115.5), "pitch": 1.0, "vfov": 60.0, "eye": 2.4},
        {"id": "hero_elbeweg_cars", "pos": (1676.0, -5810.0), "target": (1720.0, -5815.0), "pitch": 2.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_brabanter_catenary", "pos": (1492.0, -6272.0), "target": (1540.0, -6258.0), "pitch": 10.0, "vfov": 62.0, "eye": 2.5},
        # Cycle 5 QA verification cameras
        {"id": "hero_mulang_garden_path", "pos": (982.8, -6205.5), "target": (976.8, -6158.0), "pitch": 5.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_mulang_path_stairs", "pos": (985.0, -6158.0), "target": (960.0, -6144.0), "pitch": 7.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_drusel_weir", "pos": (1150.0, -6080.0), "target": (1153.6, -6085.0), "pitch": -12.0, "vfov": 62.0, "eye": 2.6},
        {"id": "hero_waldorf_platform", "pos": (1042.6, -6070.2), "target": (1046.8, -6074.8), "pitch": 0.0, "vfov": 64.0, "eye": 2.5},
        {"id": "hero_doenche_platform", "pos": (1738.0, -5672.0), "target": (1725.0, -5676.0), "pitch": 0.0, "vfov": 64.0, "eye": 2.5},
        {"id": "hero_kurhaus_parked_wave", "pos": (1560.0, -5868.0), "target": (1594.0, -5874.0), "pitch": 1.0, "vfov": 62.0, "eye": 2.4},
        # Cycle 8 QA verification cameras
        {"id": "hero_adcol_kw_mid", "pos": (1348.0, -5908.0), "target": (1324.0, -5916.0), "pitch": 2.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_retail_corner_sued", "pos": (1632.0, -6106.0), "target": (1612.0, -6120.0), "pitch": 3.0, "vfov": 64.0, "eye": 2.4},
        {"id": "hero_drusel_weir_sheen", "pos": (1150.8, -6079.2), "target": (1153.4, -6084.6), "pitch": -10.0, "vfov": 60.0, "eye": 2.6},
        # Cycle 9 QA verification cameras
        {"id": "hero_drusel_weir_crest", "pos": (1151.2, -6080.9), "target": (1153.2, -6084.4), "pitch": -12.0, "vfov": 55.0, "eye": 2.4},
        {"id": "hero_mulang_tea_lanterns", "pos": (967.5, -6159.8), "target": (962.4, -6168.4), "pitch": 5.0, "vfov": 62.0, "eye": 2.4},
        {"id": "hero_adcol_linden", "pos": (1217.0, -6212.8), "target": (1226.0, -6220.0), "pitch": 2.0, "vfov": 62.0, "eye": 2.4},
        # Cycle 10 QA verification cameras
        {"id": "hero_mulang_terrace_ring", "pos": (934.5, -6148.5), "target": (942.5, -6141.2), "pitch": 7.0, "vfov": 62.0, "eye": 2.6},
        {"id": "hero_baskets_ost_m", "pos": (1794.0, -5850.0), "target": (1804.0, -5862.0), "pitch": 2.0, "vfov": 62.0, "eye": 2.4},
        # Cycle 11 QA verification cameras
        {"id": "hero_mulang_incense_quad", "pos": (940.2, -6135.4), "target": (944.2, -6140.2), "pitch": 6.0, "vfov": 62.0, "eye": 2.6},
    ]
    cam_list = []
    for hc in hero_cams:
        px_, pz_ = hc["pos"]
        tx_, tz_ = hc["target"]
        dx_, dz_ = tx_ - px_, tz_ - pz_
        hdg = (math.degrees(math.atan2(dx_, -dz_)) + 360.0) % 360.0
        cam_list.append({
            "id": hc["id"],
            "kind": "hero",
            "out": os.path.join(cycle_dir, f"{hc['id']}.jpg"),
            "x": px_, "z": pz_,
            "eyeHeight": hc["eye"],
            "headingDeg": round(hdg, 2),
            "pitchDeg": hc["pitch"],
            "vfovDeg": hc["vfov"],
            "width": 1280, "height": 800,
            "hour": 14.0,
        })
    with open(os.path.join(SDIR, "qa", "hero_cameras_cycle_11.json"), "w", encoding="utf-8") as f:
        json.dump({"sector_id": SECTOR_ID, "cameras": cam_list}, f, indent=2)
    print(f"[KS-066] Wrote hero camera batch ({len(cam_list)} cameras) to qa/hero_cameras_cycle_07.json")


if __name__ == "__main__":
    build_all()
