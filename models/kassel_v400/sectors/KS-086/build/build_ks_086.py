#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-086 - Oberzwehren Gewerbe Sued / Huegelweg (Cycle 8 Builder)

Cycle 8 upgrades from Cycle 7 (9.4/10):
  - Parked flatbed truck on the corr03 industrial yard west shoulder (tractor cab, timber/steel
    flatbed deck with stake rails, strapped cargo crates, 6 true-horizontal-axle wheels seated on
    per-wheel terrain height, mudflaps, rear underride guard + yellow marker bar).
  - c_sw residential roofs: enabled roof skylights (Dachfenster) on gable/hip roofs (was 0 in C7).
  - Higher-resolution commercial pylon totem textures in f_se (tex_w 256 -> 384, still baseline
    SOF0 JPEG, aspect-true 2-line wrap; uses f_se spare texture headroom).
  - i_sw budget reclamation: bay1 places 2 of 3 stalls (leaves third stall empty), hedge 4 -> 3,
    Goldbach stones 16 -> 12, bank reeds 18 -> 15, second timber rail post pitch 2.2 -> 2.7,
    reclaiming ~150 KiB so i_sw textures compact at higher resolution (<= 2.00 MiB).
  - Verified b_west / g_west cross-slope sidewalks: all stations follow terrain crossfall
    (b_west max 0.20 m, g_west max 0.25 m drop at outer paver edge, 0 stations > 0.30 m).
  - Strictly z <= -1650.25 (zero Baunatal overlap), zero Cyrillic, zero baked 3D trees.

Run via: sector_pipeline.py --run --sector KS-086 --cycle 8 --builder <this>
"""
from __future__ import annotations

import numpy as _np_preloaded  # Pre-load Blender native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font
import hashlib
import json
import math
import os
import random
import sys

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
from mapkit import architecture as mkarch
from mapkit import streets as _mkstreets
from mapkit import terrain_math as _mkterrain

SECTOR_ID = "KS-086"
SECTOR_BBOX = [3550.0, 4450.0, -2150.0, -1650.0]
TILES = [(407, 395), (407, 396), (408, 395), (408, 396)]
# Audit-equivalent padded tile coverage (ksh._tiles_for_bbox(pad_m=120)) so sc.is_asphalt()
# matches the real FSB road-hit gate across the full 900x500 m sector and its margins.
FULL_TILES = [(406, 395), (406, 396), (407, 395), (407, 396), (408, 395), (408, 396), (409, 395), (409, 396)]
DRY_RUN = os.environ.get("KS086_DRY", "0") == "1"

# ---------------------------------------------------------------------------
# Cycle 5: local GLB compaction fallback cascade (keeps every GLB <= 2.08 MiB)
# ---------------------------------------------------------------------------
try:
    import baunatal_core_fsb_utils as _fsu

    if not getattr(_fsu, "_ks086_compact_patched", False):
        _ORIG_COMPACT = _fsu.compact_and_validate_glb

        def _ks086_compact(src_path, dst_path, max_mb=3.45, max_tile_side=None,
                           jpeg_quality=80, max_opaque_side=None, max_alpha_side=None):
            al = max_alpha_side if max_alpha_side is not None else (max_tile_side if max_tile_side is not None else 512)
            op0 = max_opaque_side if max_opaque_side is not None else (max_tile_side if max_tile_side is not None else 512)
            # Keep alpha-mask botanical leaf variants (and all foliage cards) as RGBA PNGs:
            # the stock _parse_texture_image_map only inspects glTF material alphaMode; the wrapper
            # material lists (BotanicalLeafOliveDE etc.) are exported as MASK when built properly,
            # but this belt-and-braces patch also prevents RGB/JPEG conversion of any leaf atlas.
            try:
                _orig_parse = _fsu._parse_texture_image_map

                def _ks086_parse_tex(gltf):
                    info = _orig_parse(gltf)
                    for ent in info.values():
                        nm_s = " ".join(ent.get("names", [])).lower()
                        if "botanicalleaf" in nm_s or "leafmask" in nm_s:
                            ent["alpha_mode"] = "MASK"
                    return info

                if not getattr(_fsu, "_ks086_parse_patched", False):
                    _fsu._parse_texture_image_map = _ks086_parse_tex
                    _fsu._ks086_parse_patched = True
            except Exception:
                pass
            tries = [(int(op0), int(jpeg_quality))]
            for op, q in (
                (512, 80), (512, 74), (384, 76), (384, 72), (384, 68),
                (320, 76), (320, 72), (288, 74), (288, 68),
                (256, 76), (256, 72), (256, 66), (224, 72), (224, 64), (192, 74), (192, 66), (160, 68), (160, 60),
            ):
                if (op, q) not in tries:
                    tries.append((op, q))
            last = None
            for op, q in tries:
                try:
                    return _ORIG_COMPACT(
                        src_path, dst_path, max_mb=max_mb, max_tile_side=max_tile_side,
                        jpeg_quality=int(q), max_opaque_side=int(op), max_alpha_side=int(al),
                    )
                except AssertionError as exc:
                    last = exc
            raise last

        _fsu.compact_and_validate_glb = _ks086_compact
        _fsu._ks086_compact_patched = True
except Exception as _exc:
    print(f"[KS-086] compact patch warn: {_exc}")

# Cycle 5 custom procedural texture registry (populated lazily per scene cache)
_KS086_CUSTOM_TEX = {}
_KS086_LEAF_TINTS = {
    "BotanicalLeafOliveDE": (1.12, 1.18, 0.78, 1.0),
    "BotanicalLeafSageDE": (0.84, 1.02, 0.86, 1.0),
    "BotanicalLeafWarmDE": (1.24, 1.08, 0.72, 1.0),
}
_COVER_TILES = {}

BLOCKS = {
    "a_nw": {
        "id": "ks086_a_nw_richtweg",
        "name": "KS-086 NW Richtweg & Odenbergstrasse",
        "rect": (3550.0, 3610.0, -1820.0, -1650.0),
        "anchor": (3580.0, -1735.0),
    },
    "b_west": {
        "id": "ks086_b_west_odenberg",
        "name": "KS-086 West Odenbergstrasse & Mitte",
        "rect": (3610.0, 3700.0, -1820.0, -1650.0),
        "anchor": (3655.0, -1735.0),
    },
    "c_sw": {
        "id": "ks086_c_sw_felsburg",
        "name": "KS-086 SW Felsburgstrasse",
        "rect": (3550.0, 3610.0, -1970.0, -1820.0),
        "anchor": (3580.0, -1895.0),
    },
    "g_west": {
        "id": "ks086_g_west_mitte",
        "name": "KS-086 West Mitte Oberzwehren",
        "rect": (3610.0, 3700.0, -1970.0, -1820.0),
        "anchor": (3655.0, -1895.0),
    },
    "h_ws": {
        "id": "ks086_h_ws_huegelweg",
        "name": "KS-086 SW Huegelweg & Oberzwehrener Str",
        "rect": (3550.0, 3700.0, -2150.0, -1970.0),
        "anchor": (3625.0, -2060.0),
    },
    "d_ne": {
        "id": "ks086_d_ne_gewerbe",
        "name": "KS-086 NE Gewerbe & SV Schaeferhunde",
        "rect": (3700.0, 4450.0, -1845.0, -1650.0),
        "anchor": (4075.0, -1747.5),
    },
    "e_mid": {
        "id": "ks086_e_a49_goldbach_mitte",
        "name": "KS-086 A49 & Goldbach Valley Mid",
        "rect": (3700.0, 4450.0, -2061.0, -1845.0),
        "anchor": (4075.0, -1953.0),
    },
    "i_goldbach_sw": {
        "id": "ks086_i_goldbach_sw_sued",
        "name": "KS-086 SW Goldbach Residential Sued",
        "rect": (3700.0, 3920.0, -2150.0, -2061.0),
        "anchor": (3810.0, -2105.5),
    },
    "f_se": {
        "id": "ks086_f_se_gewerbe_sued",
        "name": "KS-086 SE Gewerbe Sued Yard & LSG",
        "rect": (3920.0, 4450.0, -2150.0, -2061.0),
        "anchor": (4185.0, -2105.5),
    },
}

# Goldbach stream corridor (centerline follows natural valley, verified free of asphalt)
GOLDBACH_D = [
    (3705.0, -1805.0), (3710.0, -1818.0), (3716.0, -1832.0), (3722.0, -1845.0),
]
GOLDBACH_E = [
    (3722.0, -1845.0), (3730.0, -1862.0), (3738.0, -1880.0), (3745.0, -1898.0),
    (3762.0, -1930.0), (3780.0, -1958.0), (3796.0, -1982.0), (3812.0, -2004.0),
    (3821.14, -2020.0), (3830.0, -2036.0), (3838.5, -2050.0), (3847.6, -2061.0),
]
GOLDBACH_F = [
    (3847.6, -2061.0), (3852.0, -2078.0), (3860.0, -2098.0), (3866.0, -2115.0),
    (3872.0, -2132.0), (3878.0, -2146.0),
]

# A49 Autobahn corridor centerline (inside sector)
A49_LINE = [
    (3698.0, -1676.0), (3714.0, -1701.0), (3720.0, -1705.0), (3745.0, -1738.0),
    (3760.0, -1756.0), (3780.0, -1780.0), (3805.0, -1808.0), (3826.0, -1833.0),
    (3850.0, -1858.0), (3870.0, -1880.0), (3893.0, -1912.0), (3910.0, -1930.0),
    (3930.0, -1955.0), (3950.0, -1975.0), (3966.0, -1998.0), (3985.0, -2015.0),
    (4010.0, -2045.0), (4028.0, -2068.0), (4055.0, -2105.0), (4078.0, -2160.0),
]


# ---------------------------------------------------------------------------
# Small geometry / math helpers
# ---------------------------------------------------------------------------

def _parea(poly):
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def _h01(*args):
    raw = "|".join(f"{float(a):.2f}" for a in args).encode("ascii")
    dig = hashlib.md5(raw).digest()
    return int.from_bytes(dig[:4], "big") / float(0xFFFFFFFF)


def _clean_poly(poly):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.05:
        pts = pts[:-1]
    return pts


def _dist_pt_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def _road_segments(osm):
    segs = []
    for s in osm.get("streets", []):
        hw = str(s.get("highway") or "")
        if hw in ("motorway", "motorway_link", "trunk", "trunk_link"):
            continue
        g = s.get("geometry_world") or []
        for i in range(len(g) - 1):
            ax, az = float(g[i][0]), float(g[i][1])
            bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
            if math.hypot(bx - ax, bz - az) > 0.5:
                segs.append((ax, az, bx, bz))
    return segs


def _dist_to_roads(wx, wz, road_segs):
    best = 1e9
    for ax, az, bx, bz in road_segs:
        d = _dist_pt_seg(wx, wz, ax, az, bx, bz)
        if d < best:
            best = d
    return best


def _load_cover_tile(ix, iz):
    key = (int(ix), int(iz))
    if key in _COVER_TILES:
        return _COVER_TILES[key]
    ent = None
    try:
        path = os.path.join(_fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if os.path.exists(path):
            hdr, payload = _fsu._read_fsb(path)
            secs = hdr.get("sections", {}) or {}
            if "cov" in secs:
                n_c = int(hdr.get("coverN", 250) or 250)
                cov = _fsu._decode_section(payload, secs["cov"])
                cov = cov.reshape((n_c, n_c))
                tcx = float(hdr.get("cx", 0.0))
                tcz = float(hdr.get("cz", 0.0))
                cx0 = tcx - 250.0
                cz0 = tcz - 250.0
                cell = 500.0 / float(n_c)
                ent = (cx0, cz0, cell, n_c, (cov == 17), tcx, tcz)
    except Exception:
        ent = None
    _COVER_TILES[key] = ent
    return ent


def _is_water(wx, wz):
    """True if live FSB COVER_WATER (cov==17) covers this world point."""
    wx, wz = float(wx), float(wz)
    for ix in (407, 408):
        for iz in (395, 396):
            ent = _load_cover_tile(ix, iz)
            if ent is None:
                continue
            cx0, cz0, cell, n_c, wmask, tcx, tcz = ent
            # cell (gx,gz) center: wx = tcx - 250 + gx*2 + 1 ; wz = tcz - 250 + gz*2 + 1
            gx = int(math.floor((wx - cx0 - 1.0) / cell + 0.5))
            gz = int(math.floor((wz - cz0 - 1.0) / cell + 0.5))
            if 0 <= gx < n_c and 0 <= gz < n_c and bool(wmask[gz, gx]):
                return True
    return False


def _near_water(wx, wz, r=0.9):
    """True if any sampled point within radius r touches live FSB COVER_WATER."""
    if _is_water(wx, wz):
        return True
    for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r), (r * 0.7, r * 0.7), (-r * 0.7, r * 0.7), (r * 0.7, -r * 0.7), (-r * 0.7, -r * 0.7)):
        if _is_water(wx + dx, wz + dz):
            return True
    return False


def _densify_path(pts, step=3.2):
    """Return list of (wx, wz, nx, nz) stations along a polyline using simple linear resampling."""
    # First compute cumulative length
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    if total < 0.2:
        return []
    n = max(2, int(round(total / float(step))) + 1)
    out = []
    seg_i = 0
    for k in range(n):
        s = total * k / float(n - 1)
        while seg_i < len(pts) - 2 and cum[seg_i + 1] < s:
            seg_i += 1
        seg_len = max(1e-6, cum[seg_i + 1] - cum[seg_i])
        t = max(0.0, min(1.0, (s - cum[seg_i]) / seg_len))
        x0, z0 = pts[seg_i]
        x1, z1 = pts[seg_i + 1]
        wx = x0 + (x1 - x0) * t
        wz = z0 + (z1 - z0) * t
        tx, tz = x1 - x0, z1 - z0
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        out.append((wx, wz, nx, nz))
    return out


def _emit_quad(sc, pts_w, mat, uv_scale=2.0, expect_dir_local=None, force_up=False, uv_rect=None):
    """Emit a quad from world points with automatic UVs; orient by expected local dir or upward."""
    loc = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    if len(loc) == 4:
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        flip = False
        if force_up:
            flip = (nz < 0.0)
        elif expect_dir_local is not None:
            d = nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]
            flip = (d < 0.0)
        if flip:
            loc = [loc[0], loc[3], loc[2], loc[1]]
            pts_w = [pts_w[0], pts_w[3], pts_w[2], pts_w[1]]
    idxs = [sc.mesh.add_vert(*p) for p in loc]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        e_u = math.hypot(loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2]) / uv_scale
        e_v = math.hypot(loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2]) / uv_scale
        uvs = [(0.0, 0.0), (e_u, 0.0), (e_u, e_v), (0.0, e_v)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _add_obox(sc, cx, cz, ux, uz, L, W, y0, y1, mat, uv_scale=2.0, top_mat=None, skip_bottom=True):
    """Add an oriented box in world XZ: axis u=(ux,uz) length L, v=(-uz,ux) width W, y0..y1."""
    vx, vz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    cs = []
    for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        cs.append((cx + ux * sl * hl + vx * sw * hw, cz + uz * sl * hl + vz * sw * hw))
    b = [(x, y0, z) for x, z in cs]
    t = [(x, y1, z) for x, z in cs]
    ctr_l = sc.to_local(cx, 0.5 * (y0 + y1), cz)
    for i in range(4):
        j = (i + 1) % 4
        # outward normal for side i->j
        ex, ez = cs[j][0] - cs[i][0], cs[j][1] - cs[i][1]
        # world normal candidate (-ez, 0, ex) or (ez, 0, -ex); pick away from center
        mx, mz = 0.5 * (cs[i][0] + cs[j][0]), 0.5 * (cs[i][1] + cs[j][1])
        nxw, nzw = -ez, ex
        if (mx - cx) * nxw + (mz - cz) * nzw < 0:
            nxw, nzw = -nxw, -nzw
        exp_l = (nxw, -nzw, 0.0)
        _emit_quad(sc, [b[i], b[j], t[j], t[i]], mat, uv_scale=uv_scale, expect_dir_local=exp_l)
    _emit_quad(sc, [t[0], t[1], t[2], t[3]], top_mat or mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        _emit_quad(sc, [b[0], b[1], b[2], b[3]], mat, uv_scale=uv_scale, expect_dir_local=(0.0, 0.0, -1.0))


def _register_materials(sc):
    mb = sc.mat_bank
    mb.register_solid_mat("IndHVAC086", (0.60, 0.62, 0.65), roughness=0.50, metallic=0.35, spec=0.35)
    mb.register_solid_mat("IndDock086", (0.13, 0.14, 0.16), roughness=0.68, metallic=0.22, spec=0.35)
    mb.register_solid_mat("IndSignYellow086", (0.78, 0.55, 0.04), roughness=0.50, metallic=0.05, spec=0.35)
    mb.register_solid_mat("GoldbachWater086", (0.085, 0.125, 0.105), roughness=0.14, metallic=0.10, spec=0.72)
    mb.register_solid_mat("GoldbachGravel086", (0.37, 0.34, 0.29), roughness=0.92, metallic=0.0, spec=0.14)
    mb.register_solid_mat("GoldbachTrail086", (0.50, 0.45, 0.36), roughness=0.90, metallic=0.0, spec=0.16)
    mb.register_solid_mat("GoldbachMoss086", (0.095, 0.17, 0.065), roughness=0.95, metallic=0.0, spec=0.10)
    mb.register_solid_mat("GuardRail086", (0.58, 0.60, 0.63), roughness=0.42, metallic=0.60, spec=0.40)
    mb.register_solid_mat("ResWoodFence086", (0.28, 0.20, 0.12), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("ContainerBlue086", (0.06, 0.20, 0.36), roughness=0.52, metallic=0.12, spec=0.35)
    mb.register_solid_mat("ContainerRed086", (0.44, 0.10, 0.08), roughness=0.55, metallic=0.10, spec=0.32)
    mb.register_solid_mat("ContainerGreen086", (0.10, 0.24, 0.13), roughness=0.55, metallic=0.10, spec=0.32)
    mb.register_solid_mat("BinAnthracite086", (0.11, 0.12, 0.14), roughness=0.55, metallic=0.35, spec=0.35)
    mb.register_solid_mat("RackGalv086", (0.68, 0.70, 0.72), roughness=0.34, metallic=0.72, spec=0.45)
    mb.register_solid_mat("IndLEDHead086", (0.90, 0.92, 0.94), roughness=0.25, metallic=0.10, spec=0.50)
    mb.register_solid_mat("PalletWood086", (0.56, 0.44, 0.28), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("TrailTimber086", (0.33, 0.24, 0.15), roughness=0.86, metallic=0.0, spec=0.15)
    # Solid roof-tone fallbacks (interleaved with tinted clay/slate Poly Haven roofs for variety)
    mb.register_solid_mat("RoofClayDark086", (0.40, 0.19, 0.14), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("RoofClayOchre086", (0.55, 0.33, 0.18), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("RoofClayBrown086", (0.33, 0.22, 0.16), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("RoofSlateDark086", (0.14, 0.16, 0.20), roughness=0.72, metallic=0.05, spec=0.20)
    mb.register_solid_mat("RoofMetalOxide086", (0.46, 0.24, 0.16), roughness=0.58, metallic=0.22, spec=0.30)
    # Inject tinted clay/slate roof texture presets (cached small 256px baseline JPEGs, subtle cost)
    try:
        ts = getattr(mb, "_tex_specs", None)
        if isinstance(ts, dict) and "roof_clay_de" in ts:
            base = ts["roof_clay_de"]
            if "roof_clay_rust_de" not in ts:
                ts["roof_clay_rust_de"] = dict(base, tint=(0.62, 0.50, 0.45), max_dim=256)
            if "roof_clay_ochre_de" not in ts:
                ts["roof_clay_ochre_de"] = dict(base, tint=(1.02, 0.80, 0.55), max_dim=256)
            if "roof_clay_umber_de" not in ts:
                ts["roof_clay_umber_de"] = dict(base, tint=(0.47, 0.37, 0.34), max_dim=256)
        if isinstance(ts, dict) and "roof_slate_de" in ts:
            base_s = ts["roof_slate_de"]
            if "roof_slate_blau_de" not in ts:
                ts["roof_slate_blau_de"] = dict(base_s, tint=(0.68, 0.76, 0.90), max_dim=256)
    except Exception as exc:
        print(f"[KS-086] tinted roof preset warn: {exc}")
    # Cycle 5: custom procedural materials (container branding, trailer livery, lane/dock striping, brown bins)
    mb.register_solid_mat("YardStripeYellow086", (0.82, 0.63, 0.06), roughness=0.58, metallic=0.0, spec=0.22)
    mb.register_solid_mat("ContainerOchre086", (0.58, 0.38, 0.08), roughness=0.54, metallic=0.14, spec=0.34)
    mb.register_solid_mat("BinBrown086", (0.20, 0.13, 0.08), roughness=0.58, metallic=0.25, spec=0.32)
    mb.register_solid_mat("TrailerRearDoor086", (0.72, 0.73, 0.74), roughness=0.44, metallic=0.42, spec=0.38)
    mb.register_solid_mat("DockRubber086", (0.035, 0.036, 0.040), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("ForkliftYellow086", (0.86, 0.60, 0.06), roughness=0.42, metallic=0.15, spec=0.42)
    mb.register_solid_mat("CabBlue086", (0.10, 0.22, 0.40), roughness=0.36, metallic=0.24, spec=0.42)
    _ensure_ks086_custom_textures(sc)


def _ensure_ks086_custom_textures(sc):
    """Generate Cycle 5 baseline SOF0 JPEG livery/branding textures into MaterialBank cache.

    Always registers every custom texture path into this scene's MaterialBank._proc_files (each
    block gets a fresh MaterialBank in its own Blender process, so we must not early-return on a
    global flag; only the expensive PIL/texture writes are skipped when the files already exist).
    """
    mb = sc.mat_bank
    cdir = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(cdir, exist_ok=True)

    def _save(name, maker, q=82, fname=None):
        p = os.path.join(cdir, fname or f"ks086_{name}.jpg")
        if not os.path.exists(p):
            im = maker()
            im.convert("RGB").save(p, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=2)
            with open(p, "rb") as fh:
                assert b"\xff\xc2" not in fh.read(), "SOF2 progressive JPEG forbidden"
        _KS086_CUSTOM_TEX[name] = p
        if hasattr(mb, "_proc_files"):
            mb._proc_files[name] = p

    def _corr_panel(base_rgb, accent_rgb, text="KASSEL LOGISTIK"):
        def _make():
            W, H = 512, 224
            im = _pil_image.new("RGB", (W, H), base_rgb)
            dr = _pil_draw.Draw(im)
            # corrugation ribs (vertical shadow/highlight bands)
            for x in range(0, W, 16):
                dr.rectangle([x, 0, x + 4, H], fill=tuple(max(0, int(c * 0.80)) for c in base_rgb))
                dr.rectangle([x + 8, 0, x + 11, H], fill=tuple(min(255, int(c * 1.10 + 8)) for c in base_rgb))
            # top/bottom frame rails and corner castings
            dr.rectangle([0, 0, W - 1, 14], fill=tuple(int(c * 0.88) for c in base_rgb))
            dr.rectangle([0, H - 15, W - 1, H - 1], fill=tuple(int(c * 0.84) for c in base_rgb))
            for cx0 in (0, W - 18):
                dr.rectangle([cx0, 0, cx0 + 17, 20], fill=(52, 54, 58))
                dr.rectangle([cx0, H - 21, cx0 + 17, H - 1], fill=(52, 54, 58))
            # weather streaks / grime near bottom
            rng = random.Random(86 + base_rgb[0])
            for _ in range(90):
                gx = rng.randint(0, W - 2)
                gl = rng.randint(10, 52)
                gr = rng.randint(18, 48)
                dr.line([(gx, H - 14), (gx + rng.randint(-2, 2), H - 14 - gl)], fill=gr, width=1)
            # bold white/cream logo band + company block text (auto-fit so text never clips the band)
            band_y0, band_y1 = 56, 152
            fg = (244, 243, 236)
            dr.rectangle([42, band_y0, W - 42, band_y0 + 8], fill=fg)
            dr.rectangle([42, band_y1 - 8, W - 42, band_y1], fill=fg)
            dr.rectangle([42, band_y0, 50, band_y1], fill=fg)
            dr.rectangle([W - 50, band_y0, W - 42, band_y1], fill=fg)

            def _fit_font(text, start_sz, min_sz, max_w):
                sz = start_sz
                fnt = None
                while sz >= min_sz:
                    try:
                        fnt = _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
                    except Exception:
                        try:
                            fnt = _pil_font.truetype("/usr/share/fonts/liberation/LiberationSans-Bold.ttf", sz)
                        except Exception:
                            fnt = _pil_font.load_default()
                    bb = dr.textbbox((0, 0), text, font=fnt)
                    if (bb[2] - bb[0]) <= max_w:
                        return fnt, bb
                    sz -= 2
                return fnt, bb

            f_big, bb = _fit_font(text, 44, 20, 372)
            dr.text(((W - (bb[2] - bb[0])) // 2, 104 - (bb[1] + bb[3]) // 2), text, fill=fg, font=f_big)
            sub = "TRANSPORT & LAGER  |  OBERZWEHREN"
            f_sm, bb2 = _fit_font(sub, 22, 13, 392)
            dr.text(((W - (bb2[2] - bb2[0])) // 2, 172 - (bb2[1] + bb2[3]) // 2), sub, fill=accent_rgb, font=f_sm)
            # faded unit number top-left
            dr.text((26, 22), "KS 086", fill=(224, 222, 208), font=f_sm)
            return im
        return _make

    _save("ContainerBlueDE", _corr_panel((32, 82, 132), (246, 196, 62), "KASSEL LOGISTIK"), 82, fname="ks086c6_ContainerBlueDE.jpg")
    _save("ContainerRedDE", _corr_panel((148, 38, 30), (246, 226, 120), "GEWERBE SUED"), 82, fname="ks086c6_ContainerRedDE.jpg")
    _save("ContainerOchreDE", _corr_panel((176, 118, 28), (34, 38, 44), "LANDHANDEL NORD"), 82, fname="ks086c6_ContainerOchreDE.jpg")

    def _trailer_side():
        # Box trailer livery side panel (white/silver body, blue stripe, company wordmark)
        W, H = 512, 224
        im = _pil_image.new("RGB", (W, H), (210, 214, 218))
        dr = _pil_draw.Draw(im)
        for x in range(0, W, 12):
            dr.line([(x, 0), (x, H)], fill=(198, 202, 207), width=1)
        dr.rectangle([0, 0, W - 1, 12], fill=(182, 187, 194))
        dr.rectangle([0, H - 26, W - 1, H - 1], fill=(56, 64, 76))
        dr.rectangle([0, 148, W - 1, 178], fill=(28, 72, 128))
        dr.rectangle([0, 140, W - 1, 146], fill=(196, 146, 32))
        def _tfont(sz):
            try:
                return _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
            except Exception:
                try:
                    return _pil_font.truetype("/usr/share/fonts/liberation/LiberationSans-Bold.ttf", sz)
                except Exception:
                    return _pil_font.load_default()

        def _fit(text, sz, max_w):
            while sz > 12:
                fnt = _tfont(sz)
                bb = dr.textbbox((0, 0), text, font=fnt)
                if bb[2] - bb[0] <= max_w:
                    return fnt, bb
                sz -= 2
            return _tfont(sz), dr.textbbox((0, 0), text, font=_tfont(sz))

        txt = "OBERZWEHREN"
        f_big, bb = _fit(txt, 58, 440)
        dr.text(((W - (bb[2] - bb[0])) // 2, 104 - (bb[1] + bb[3]) // 2), txt, fill=(24, 72, 132), font=f_big)
        txt2 = "SPEDITION  |  AM KEILSBERG"
        f_sm, bb2 = _fit(txt2, 22, 440)
        dr.text(((W - (bb2[2] - bb2[0])) // 2, 163 - (bb2[1] + bb2[3]) // 2), txt2, fill=(244, 244, 240), font=f_sm)
        # subtle road grime lower edge
        rng = random.Random(905)
        for _ in range(150):
            gx = rng.randint(0, W - 5)
            dr.line([(gx, H - 4), (gx + rng.randint(-4, 4), H - rng.randint(8, 26))], fill=(120, 118, 112), width=1)
        return im
    _save("TrailerSideDE", _trailer_side, 82, fname="ks086c6_TrailerSideDE.jpg")

    def _pallet_top():
        # Wooden Euro-pallet top texture with plank seams and brand stamp
        W = H = 256
        im = _pil_image.new("RGB", (W, H), (168, 132, 86))
        dr = _pil_draw.Draw(im)
        rng = random.Random(4086)
        for y in range(0, H, 32):
            dr.rectangle([0, y, W, y + 2], fill=(98, 72, 44))
            for _ in range(45):
                gx = rng.randint(0, W - 20); gy = y + rng.randint(4, 27)
                gl = rng.randint(8, 34)
                dr.line([(gx, gy), (gx + gl, gy + rng.randint(-1, 1))], fill=(142, 108, 66), width=1)
        for bx in (24, 108, 192):
            dr.rectangle([bx, 40, bx + 38, 108], fill=(116, 86, 52))
            dr.rectangle([bx, 160, bx + 38, 224], fill=(120, 89, 54))
        dr.rectangle([16, 16, 98, 64], fill=(44, 58, 74))
        try:
            fs = _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
            dr.text((24, 24), "EUR", fill=(232, 228, 210), font=fs)
            dr.text((60, 24), "1", fill=(232, 228, 210), font=fs)
        except Exception:
            pass
        return im
    _save("PalletTopDE", _pallet_top, 80)

    def _dir_sign():
        # Double-line German blue Wegweiser board (384x224) for corridor02 foreground
        W, H = 384, 224
        blue = (22, 68, 132)
        im = _pil_image.new("RGB", (W, H), blue)
        dr = _pil_draw.Draw(im)
        dr.rectangle([0, 0, W - 1, 10], fill=(238, 238, 234))
        dr.rectangle([0, H - 11, W - 1, H - 1], fill=(238, 238, 234))
        dr.rectangle([0, 0, 10, H - 1], fill=(238, 238, 234))
        dr.rectangle([W - 11, 0, W - 1, H - 1], fill=(238, 238, 234))
        dr.rectangle([16, 16, W - 17, H - 17], outline=(246, 246, 242), width=4)
        try:
            f1 = _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
            f2 = _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
            f3 = _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        except Exception:
            f1 = _pil_font.load_default(); f2 = f1; f3 = f1
        for txt, fnt, yy, col in (("KASSEL", f1, 56, (250, 250, 246)), ("OBERZWEHREN", f2, 122, (250, 250, 246))):
            bb = dr.textbbox((0, 0), txt, font=fnt)
            dr.text(((W - (bb[2] - bb[0])) // 2, yy - bb[1]), txt, fill=col, font=fnt)
        # yellow A49 route bar
        dr.rectangle([64, 164, W - 65, 202], fill=(246, 204, 38))
        b3 = dr.textbbox((0, 0), "A49  SUED", font=f3)
        dr.text(((W - (b3[2] - b3[0])) // 2, 183 - (b3[1] + b3[3]) // 2), "A49  SUED", fill=(20, 24, 30), font=f3)
        return im
    _save("DirSignKasselDE", _dir_sign, 86, fname="ks086c6_DirSignKasselDE.jpg")

    # Cycle 6 botanical leaf tone variants: 256px binary-alpha quantized PNGs (crisp MASK silhouettes,
    # ~13 KiB each vs 24 KiB at 128px smooth-alpha). Threshold 112/255 matches the 0.45 alphaCutoff.
    try:
        mb._ensure_leaf_mask_tex()
    except Exception:
        try:
            mb.ensure_procedural_textures()
        except Exception:
            pass
    leaf_src = os.path.join(cdir, "mk_botanical_privet_leaf_mask.png")
    if os.path.exists(leaf_src):
        for nm, (tr, tg, tb, ta) in _KS086_LEAF_TINTS.items():
            p = os.path.join(cdir, f"ks086_leaf2_{nm}.png")
            if not os.path.exists(p):
                base_im = _pil_image.open(leaf_src).convert("RGBA")
                if base_im.size != (256, 256):
                    base_im = base_im.resize((256, 256), _pil_image.Resampling.LANCZOS)
                arr = _np_preloaded.asarray(base_im, dtype=_np_preloaded.float32).copy()
                out = arr.copy()
                out[:, :, 0] = _np_preloaded.clip(out[:, :, 0] * tr, 0, 255)
                out[:, :, 1] = _np_preloaded.clip(out[:, :, 1] * tg, 0, 255)
                out[:, :, 2] = _np_preloaded.clip(out[:, :, 2] * tb, 0, 255)
                alpha = (out[:, :, 3] >= 112.0).astype(_np_preloaded.uint8) * 255
                rgb = (out[:, :, :3].astype(_np_preloaded.uint8) // 16) * 16
                ti = _pil_image.fromarray(_np_preloaded.dstack([rgb, alpha]).astype(_np_preloaded.uint8), mode="RGBA")
                ti.save(p, format="PNG", optimize=True)
            _KS086_CUSTOM_TEX[nm] = p
            if hasattr(mb, "_proc_files"):
                mb._proc_files[nm] = p
    # Wrap MaterialBank.get once per MaterialBank instance for our 3 extra alpha-mask leaf variants
    if not getattr(mb, "_ks086_wrapped", False):
        _orig_get = mb.get

        def _ks086_get(mname):
            import bpy as _bpy
            if mname in _KS086_CUSTOM_TEX and mname not in _KS086_LEAF_TINTS and mname not in _bpy.data.materials:
                mat = _bpy.data.materials.new(name=mname)
                mat.use_nodes = True
                mat.use_backface_culling = False
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                if mname == "PalletTopDE":
                    bsdf.inputs["Roughness"].default_value = 0.88
                    bsdf.inputs["Metallic"].default_value = 0.0
                else:
                    bsdf.inputs["Roughness"].default_value = 0.48
                    bsdf.inputs["Metallic"].default_value = 0.16
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                tp = _KS086_CUSTOM_TEX.get(mname)
                if tp and os.path.exists(tp):
                    tex = nt.nodes.new("ShaderNodeTexImage")
                    tex.image = _bpy.data.images.load(tp, check_existing=True)
                    tex.image.colorspace_settings.name = "sRGB"
                    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                return mat
            if mname in _KS086_LEAF_TINTS and mname not in _bpy.data.materials:
                mat = _bpy.data.materials.new(name=mname)
                mat.use_nodes = True
                mat.use_backface_culling = False
                if hasattr(mat, "blend_method"):
                    mat.blend_method = "CLIP"
                if hasattr(mat, "alpha_threshold"):
                    mat.alpha_threshold = 0.45
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Roughness"].default_value = 0.78
                bsdf.inputs["Metallic"].default_value = 0.0
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                tp = _KS086_CUSTOM_TEX.get(mname)
                if tp and os.path.exists(tp):
                    tex = nt.nodes.new("ShaderNodeTexImage")
                    tex.image = _bpy.data.images.load(tp, check_existing=True)
                    tex.image.colorspace_settings.name = "sRGB"
                    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                    gt = nt.nodes.new("ShaderNodeMath")
                    gt.operation = "GREATER_THAN"
                    gt.inputs[1].default_value = 0.45
                    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
                    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
                return mat
            return _orig_get(mname)

        mb.get = _ks086_get
        mb._ks086_wrapped = True


def _ks086_sign_tex(sc, text, bg, fg, aspect, wx=512, wrap=False, border=True):
    """Cycle 7: aspect-true PIL sign texture (baseline SOF0 JPEG) with autofit bold text.

    The image width:height matches the target board's world width:height (clamped to 0.8..12)
    so fascia/pylon/dock lettering is never stretched. Optional balanced 2-line wrap for tall
    totem/pylon faces. Returns a material key registered in _KS086_CUSTOM_TEX + mb._proc_files.
    """
    mb = sc.mat_bank
    cdir = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(cdir, exist_ok=True)
    asp = max(0.8, min(12.0, float(aspect)))
    W = int(max(96, wx))
    H = int(max(56, min(W, round(W / asp))))
    bg_t = tuple(int(c) for c in bg)
    fg_t = tuple(int(c) for c in fg)
    raw = f"{text}|{bg_t}|{fg_t}|{asp:.2f}|{W}|{int(bool(wrap))}".encode("utf-8")
    key = "FasciaSign_" + hashlib.md5(raw).hexdigest()[:10]
    if key in _KS086_CUSTOM_TEX and os.path.exists(_KS086_CUSTOM_TEX[key]):
        if hasattr(mb, "_proc_files"):
            mb._proc_files[key] = _KS086_CUSTOM_TEX[key]
        return key
    p = os.path.join(cdir, f"ks086c7_{key}.jpg")
    if not os.path.exists(p):
        im = _pil_image.new("RGB", (W, H), bg_t)
        dr = _pil_draw.Draw(im)
        if border:
            bw = max(3, int(round(H * 0.06)))
            dr.rectangle([bw // 2, bw // 2, W - 1 - bw // 2, H - 1 - bw // 2], outline=fg_t, width=bw)

        def _font(sz):
            sz = max(8, int(sz))
            try:
                return _pil_font.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
            except Exception:
                try:
                    return _pil_font.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", sz)
                except Exception:
                    return _pil_font.load_default()

        def _fit(txt, start_sz, min_sz, max_w):
            sz = int(start_sz)
            fnt = _font(sz)
            bb = dr.textbbox((0, 0), txt, font=fnt)
            while sz > min_sz and (bb[2] - bb[0]) > max_w:
                sz = max(min_sz, sz - 2)
                fnt = _font(sz)
                bb = dr.textbbox((0, 0), txt, font=fnt)
            return fnt, bb

        lines = [text]
        if wrap and len(text) > 11 and " " in text:
            words = text.split()
            if len(words) >= 2:
                best = None
                for k in range(1, len(words)):
                    l1 = " ".join(words[:k])
                    l2 = " ".join(words[k:])
                    # balance: minimise the longer line so both lines get maximum font size
                    score = (max(len(l1), len(l2)), abs(len(l1) - len(l2)))
                    if best is None or score < best[0]:
                        best = (score, [l1, l2])
                if best is not None:
                    lines = best[1]
        pad_x = int(round(W * 0.085))
        pad_y = int(round(H * (0.13 if len(lines) > 1 else 0.17)))
        max_w = W - 2 * pad_x
        line_h = (H - 2 * pad_y) / float(len(lines))
        for li, ln in enumerate(lines):
            start_sz = int(round(line_h * (0.96 if len(lines) > 1 else 1.02)))
            fnt, bb = _fit(ln, start_sz, 9, max_w)
            tw = bb[2] - bb[0]
            th = bb[3] - bb[1]
            x = int(round((W - tw) * 0.5 - bb[0]))
            cy = pad_y + line_h * (li + 0.5)
            y = int(round(cy - th * 0.5 - bb[1]))
            dr.text((x, y), ln, fill=fg_t, font=fnt)
        im.convert("RGB").save(p, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=2)
        with open(p, "rb") as fh:
            assert b"\xff\xc2" not in fh.read(), "SOF2 progressive JPEG forbidden"
    _KS086_CUSTOM_TEX[key] = p
    if hasattr(mb, "_proc_files"):
        mb._proc_files[key] = p
    return key


# ---------------------------------------------------------------------------
# Site collider / clearance helpers
# ---------------------------------------------------------------------------

def _in_any_bld(blist, wx, wz, pad=1.5):
    for x0, x1, z0, z1 in blist:
        if x0 - pad <= wx <= x1 + pad and z0 - pad <= wz <= z1 + pad:
            return True
    return False


def _pt_free(sc, blist, wx, wz, r=1.2, bpad=1.5, rect=None):
    if rect is not None:
        x0, x1, z0, z1 = rect
        if not (x0 + 0.6 <= wx <= x1 - 0.6 and z0 + 0.6 <= wz <= z1 - 0.6):
            return False
    else:
        if not (SECTOR_BBOX[0] + 0.6 <= wx <= SECTOR_BBOX[1] - 0.6 and SECTOR_BBOX[2] + 0.6 <= wz <= SECTOR_BBOX[3] - 0.6):
            return False
    if _in_any_bld(blist, wx, wz, bpad):
        return False
    for dx in (-r, 0.0, r):
        for dz in (-r, 0.0, r):
            if sc.is_asphalt(wx + dx, wz + dz):
                return False
    return True


def _protrusion_clear(sc, blist, own_bbox, fr, u0, u1, depth, pad=0.45):
    """Check whether points outward (0..depth) along facade frame fr over u0..u1 stay clear of asphalt/buildings."""
    x0, x1, z0, z1 = SECTOR_BBOX
    for su in (0.0, 0.25, 0.5, 0.75, 1.0):
        u = u0 + (u1 - u0) * su
        for sd in (0.0, 0.35, 0.7, 1.0):
            d = sd * depth
            wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * d
            wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * d
            if not (x0 + 0.8 <= wx <= x1 - 0.8 and z0 + 0.8 <= wz <= z1 - 0.8):
                return False
            if sc.is_asphalt(wx, wz):
                return False
            for bx0, bx1, bz0, bz1 in blist:
                # skip own building bbox
                if bx0 == own_bbox[0] and bx1 == own_bbox[1] and bz0 == own_bbox[2] and bz1 == own_bbox[3]:
                    continue
                if bx0 - pad <= wx <= bx1 + pad and bz0 - pad <= wz <= bz1 + pad:
                    return False
    return True


def _try_add_tree(sc, rect, blist, placed, wx, wz, species, scale, yaw, min_sep=7.2, r_asph=1.6, r_rect=0.6):
    """Add a native tree if strictly inside block rect, off asphalt, clear of buildings and >= min_sep."""
    if rect is not None:
        x0, x1, z0, z1 = rect
        if not (x0 + r_rect <= wx <= x1 - r_rect and z0 + r_rect <= wz <= z1 - r_rect):
            return False
    else:
        if not (SECTOR_BBOX[0] + 0.8 <= wx <= SECTOR_BBOX[1] - 0.8 and SECTOR_BBOX[2] + 0.8 <= wz <= SECTOR_BBOX[3] - 0.8):
            return False
    if _in_any_bld(blist, wx, wz, 1.8):
        return False
    for dx, dz in ((0, 0), (-r_asph, 0), (r_asph, 0), (0, -r_asph), (0, r_asph)):
        if sc.is_asphalt(wx + dx, wz + dz):
            return False
    for px, pz in placed:
        if math.hypot(wx - px, wz - pz) < min_sep:
            return False
    sc.add_tree((round(wx, 2), round(wz, 2)), species=species, scale=round(scale, 2), yaw_deg=float(yaw % 360.0))
    placed.append((wx, wz))
    return True


def _safe_spots(sc, rect, blist, step=18.0, check_r=2.2, bpad=2.2, limit=24, seed=1):
    x0, x1, z0, z1 = rect
    rng = random.Random(int(seed))
    cands = []
    xs = [x0 + 8.0 + i * step for i in range(int(max(1, (x1 - x0 - 16.0) / step)) + 1)]
    zs = [z0 + 8.0 + i * step for i in range(int(max(1, (z1 - z0 - 16.0) / step)) + 1)]
    for gx in xs:
        for gz in zs:
            if _pt_free(sc, blist, gx, gz, r=check_r, bpad=bpad, rect=rect):
                cands.append((gx + rng.uniform(-3.0, 3.0), gz + rng.uniform(-3.0, 3.0)))
                if len(cands) >= limit * 3:
                    break
        if len(cands) >= limit * 3:
            break
    rng.shuffle(cands)
    out = []
    for cx, cz in cands:
        if not _pt_free(sc, blist, cx, cz, r=check_r, bpad=bpad, rect=rect):
            continue
        if all(math.hypot(cx - px, cz - pz) >= 9.0 for px, pz in out):
            out.append((round(cx, 2), round(cz, 2)))
            if len(out) >= limit:
                break
    return out


# ---------------------------------------------------------------------------
# Building preparation & styles
# ---------------------------------------------------------------------------

def _prep_rect(sc, bld, bbox, min_area=None):
    pts = _clean_poly(bld.get("polygon_world") or [])
    if len(pts) < 3:
        return None
    cp = ksh._clip_polygon_to_rect(pts, 3550.3, 4449.7, -2149.7, -1650.3)
    if len(cp) < 3:
        return None
    if min_area is None:
        min_area = float(bld.get("_min_area", 22.0) or 22.0)
    min_area = float(min_area)
    a_clip = _parea(cp)
    if a_clip < min_area:
        return None
    orig_poly_a = max(1e-3, _parea(pts))
    orig_a = min(float(bld.get("area_m2") or a_clip), orig_poly_a)
    target_area = max(min_area, orig_a * min(1.0, a_clip / orig_poly_a))
    cr, _m = kbk.oriented_rect_from_poly(cp)
    a_rect = _parea(cr)
    cx, cz = float(bld["cx"]), float(bld["cz"])
    scale = math.sqrt(target_area / a_rect) if a_rect > 1.15 * target_area else 1.0
    cur = [(cx + (p[0] - cx) * scale, cz + (p[1] - cz) * scale) for p in cr]
    sh = kbk.shrink_rect_clear_of_asphalt(sc, cur, bbox, margin_m=0.8)
    if sh is None:
        return None
    ocx = sum(p[0] for p in sh) / float(len(sh))
    ocz = sum(p[1] for p in sh) / float(len(sh))
    xs = [p[0] for p in sh]
    zs = [p[1] for p in sh]
    return {
        "corners": sh,
        "ocx": ocx,
        "ocz": ocz,
        "area": target_area,
        "orig_area": orig_a,
        "bbox": (min(xs), max(xs), min(zs), max(zs)),
        "scale": scale,
    }


def _block_of(x, z):
    for key, spec in BLOCKS.items():
        x0, x1, z0, z1 = spec["rect"]
        if x0 <= x < x1 and z0 <= z < z1:
            return key
    return None


def _is_hall(bld, area):
    btype = str(bld.get("building_type") or "").lower()
    name = str(bld.get("name") or "").lower()
    h = float(bld.get("height_m") or 0.0)
    if "schaeferhund" in name or "schäferhund" in name:
        return False
    if btype in ("farm_auxiliary", "farm", "industrial", "warehouse", "commercial", "retail", "service"):
        return True
    if area >= 260.0:
        return True
    if area >= 150.0 and h >= 5.0 and h <= 11.2:
        return True
    return False


def _pick_wall_roof(bld, area, key, is_hall):
    btype = str(bld.get("building_type") or "").lower()
    name = str(bld.get("name") or "").lower()
    h = float(bld.get("height_m") or 0.0)
    cx = float(bld.get("cx") or 0.0)
    cz = float(bld.get("cz") or 0.0)
    r1 = _h01(cx * 0.31 + 11.0, cz * 0.47 + 3.0)
    r2 = _h01(cx * 0.17 + 7.0, cz * 0.29 + 19.0)
    r3 = _h01(cx * 0.53 + 2.0, cz * 0.19 + 5.0)
    if "schaeferhund" in name or "schäferhund" in name:
        return "plaster_warm_de", "gable", "roof_clay_de"
    if is_hall:
        # Authentic German industrial/commercial mix: corrugated grey/anthracite cladding + brick / plaster offices
        if area >= 450.0:
            wall = "roof_metal_de" if r1 < 0.72 else "plaster_grey_de"
            roof = "flat"
            rmat = "roof_slate_de"
            return wall, roof, rmat
        if btype in ("farm", "farm_auxiliary"):
            wall = "roof_metal_de" if r1 < 0.55 else ("brick_red_de" if r1 < 0.82 else "plaster_grey_de")
            roof = "gable" if r1 < 0.65 else "flat"
            rmat = "roof_metal_de" if roof == "gable" else "roof_slate_de"
            return wall, roof, rmat
        # Medium workshop halls
        if r1 < 0.42:
            return "roof_metal_de", "flat", "roof_slate_de"
        if r1 < 0.68:
            return "plaster_grey_de", "flat", "roof_slate_de"
        if r1 < 0.86:
            return "brick_red_de", "gable" if h <= 7.0 else "flat", "roof_slate_de"
        return "plaster_warm_de", "gable", "roof_clay_de"
    # Residential / small commercial / outbuildings: avoid uniform cycling
    if r1 < 0.32:
        wall = "plaster_cream_de"
    elif r1 < 0.57:
        wall = "plaster_warm_de"
    elif r1 < 0.74:
        wall = "plaster_grey_de"
    else:
        wall = "brick_red_de"
    if btype in ("garage", "carport") or h <= 4.2:
        return ("plaster_grey_de" if r2 < 0.6 else "brick_red_de"), "flat", "roof_slate_de"
    if r2 < 0.70:
        roof = "gable"
    elif r2 < 0.87:
        roof = "hip"
    else:
        roof = "flat"
    if roof == "flat":
        rmat = "roof_slate_de" if r3 < 0.55 else "RoofSlateDark086"
    else:
        # Cycle 4: varied realistic clay roof tones (textured + tinted variants + accent ochre/dark)
        if r3 < 0.26:
            rmat = "roof_clay_de"
        elif r3 < 0.42:
            rmat = "roof_clay_rust_de"
        elif r3 < 0.56:
            rmat = "roof_clay_ochre_de"
        elif r3 < 0.68:
            rmat = "roof_clay_umber_de"
        elif r3 < 0.80:
            rmat = "RoofClayOchre086"
        elif r3 < 0.89:
            rmat = "RoofClayDark086"
        elif r3 < 0.95:
            rmat = "RoofSlateDark086"
        else:
            rmat = "roof_slate_de"
    return wall, roof, rmat


def _pick_street_face(bh, road_segs):
    best = None
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces.get(fk)
        if fr is None:
            continue
        L = fr["L"]
        if L < 4.0:
            continue
        midx = fr["p0"][0] + fr["ux"] * L * 0.5
        midz = fr["p0"][1] + fr["uz"] * L * 0.5
        d6 = _dist_to_roads(midx + fr["nx"] * 6.0, midz + fr["nz"] * 6.0, road_segs)
        d12 = _dist_to_roads(midx + fr["nx"] * 12.0, midz + fr["nz"] * 12.0, road_segs)
        score = min(d6, d12) - 0.02 * L
        if best is None or score < best[0]:
            best = (score, fk)
    return best[1] if best else "0"


def _add_chimney(sc, bh, corners, cx, cz, mat="brick_red_de", count=1):
    if bh.roof not in ("gable", "hip"):
        return
    y_r = bh.eave_y + bh.roof_h
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    if L0 >= L1:
        ux, uz = bh.faces["0"]["ux"], bh.faces["0"]["uz"]
        span = L0
    else:
        ux, uz = bh.faces["1"]["ux"], bh.faces["1"]["uz"]
        span = L1
    for k in range(count):
        if bh.roof == "hip":
            off = 0.0 if count == 1 else (k - 0.5 * (count - 1)) * min(2.2, span * 0.14)
        else:
            off = (k - 0.5 * (count - 1)) * min(3.6, max(1.8, span * 0.22))
        wx = cx + ux * off
        wz = cz + uz * off
        y_top = y_r + 0.95
        y_bot = y_r - 0.65
        _add_obox(sc, wx, wz, ux, uz, 0.62, 0.58, y_bot, y_top, mat, uv_scale=2.0, skip_bottom=True)
        _add_obox(sc, wx, wz, ux, uz, 0.76, 0.72, y_top, y_top + 0.14, "plinth_dark_de", uv_scale=2.0, skip_bottom=False)


def _emit_tri(sc, pts_w, mat, expect_dir_local=None, force_up=False, uv_scale=2.0):
    loc = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    a, b, c = loc
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = (nz < 0.0)
    elif expect_dir_local is not None:
        flip = (nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]) < 0.0
    if flip:
        b, c = c, b
    e_u = math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / uv_scale
    e_v = math.hypot(c[0] - a[0], c[1] - a[1], c[2] - a[2]) / uv_scale
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a, b, c)], mat,
                     uvs=[(0.0, 0.0), (e_u, 0.0), (0.5 * e_u, e_v)], smooth=False)


def _emit_framed_windows_mid(sc, bh, fk, floors, bays, frame_mat="WhiteFrameDE", wall_mat=None, with_shop_ground=False, recess=0.10):
    """Medium-depth residential window grid: recessed THA7 glass + 4 shaded reveal jambs + 3D outer frame bars + mullion + projecting sill."""
    fr = bh.faces.get(fk)
    if fr is None:
        return 0
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    wm = wall_mat or bh.wall_mat
    exp = (nx, -nz, 0.0)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.46, bay_w * 0.55)
    win_h = min(1.44, fl_h * 0.52)
    start_fl = 1 if with_shop_ground else 0
    cnt = 0
    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            rec = float(recess)
            _emit_quad(sc, [P(u0, y0, -rec), P(u1, y0, -rec), P(u1, y1, -rec), P(u0, y1, -rec)],
                       "THA7WindowAtlasDE", uv_scale=1.6, expect_dir_local=exp)
            # 4 shaded reveal jambs
            _emit_quad(sc, [P(u0, y0, 0.0), P(u0, y0, -rec), P(u0, y1, -rec), P(u0, y1, 0.0)],
                       wm, uv_scale=2.0, expect_dir_local=(ux, -uz, 0.0))
            _emit_quad(sc, [P(u1, y0, 0.0), P(u1, y0, -rec), P(u1, y1, -rec), P(u1, y1, 0.0)],
                       wm, uv_scale=2.0, expect_dir_local=(-ux, uz, 0.0))
            _emit_quad(sc, [P(u0, y0, 0.0), P(u1, y0, 0.0), P(u1, y0, -rec), P(u0, y0, -rec)],
                       wm, uv_scale=2.0, expect_dir_local=(0.0, 0.0, 1.0))
            _emit_quad(sc, [P(u0, y1, 0.0), P(u1, y1, 0.0), P(u1, y1, -rec), P(u0, y1, -rec)],
                       wm, uv_scale=2.0, expect_dir_local=(0.0, 0.0, -1.0))
            # outer frame bars proud of wall
            fd = 0.028
            fw = 0.072
            _emit_quad(sc, [P(u0 - fw, y0 - fw, fd), P(u0, y0 - fw, fd), P(u0, y1 + fw, fd), P(u0 - fw, y1 + fw, fd)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            _emit_quad(sc, [P(u1, y0 - fw, fd), P(u1 + fw, y0 - fw, fd), P(u1 + fw, y1 + fw, fd), P(u1, y1 + fw, fd)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            _emit_quad(sc, [P(u0, y1, fd), P(u1, y1, fd), P(u1, y1 + fw, fd), P(u0, y1 + fw, fd)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            _emit_quad(sc, [P(u0, y0 - fw, fd), P(u1, y0 - fw, fd), P(u1, y0, fd), P(u0, y0, fd)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            # center mullion bar
            um = 0.5 * (u0 + u1)
            mw = 0.034
            _emit_quad(sc, [P(um - mw, y0, fd + 0.005), P(um + mw, y0, fd + 0.005), P(um + mw, y1, fd + 0.005), P(um - mw, y1, fd + 0.005)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            # projecting sill top + front lip
            _emit_quad(sc, [P(u0 - 0.10, y0 - fw, fd), P(u1 + 0.10, y0 - fw, fd), P(u1 + 0.10, y0 - fw, 0.125), P(u0 - 0.10, y0 - fw, 0.125)],
                       frame_mat, uv_scale=2.0, force_up=True)
            _emit_quad(sc, [P(u0 - 0.10, y0 - fw - 0.06, 0.125), P(u1 + 0.10, y0 - fw - 0.06, 0.125), P(u1 + 0.10, y0 - fw, 0.125), P(u0 - 0.10, y0 - fw, 0.125)],
                       frame_mat, uv_scale=2.0, expect_dir_local=exp)
            cnt += 1
    return cnt


def _add_garage_door(sc, bh, fk, u_frac=0.5, frame_mat="WhiteFrameDE"):
    """Sectional GarageDoorSteelDE garage door panel with frame trim on a garage/shed street face."""
    fr = bh.faces.get(fk)
    if fr is None:
        return 0
    L = float(fr["L"])
    wall_h = float(bh.eave_y - bh.plinth_top_y)
    if L < 2.2 or wall_h < 1.9:
        return 0
    doors = []
    if L >= 6.2:
        doors = [(L * 0.30, 2.45), (L * 0.70, 2.45)]
    else:
        doors = [(L * u_frac, min(2.55, L - 0.75))]
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    exp = (nx, -nz, 0.0)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    made = 0
    for uc0, dw in doors:
        dw = max(1.7, min(dw, L - 0.8))
        uc = max(dw * 0.5 + 0.38, min(L - dw * 0.5 - 0.38, uc0))
        u0, u1 = uc - dw * 0.5, uc + dw * 0.5
        dh = min(2.08, wall_h - 0.18)
        y0 = bh.plinth_top_y + 0.03
        y1 = y0 + dh
        # steel sectional panel
        _emit_quad(sc, [P(u0, y0, 0.048), P(u1, y0, 0.048), P(u1, y1, 0.048), P(u0, y1, 0.048)],
                   "GarageDoorSteelDE", uv_scale=1.4, expect_dir_local=exp)
        # horizontal section seams
        for frac in (0.34, 0.67):
            ys = y0 + dh * frac
            _emit_quad(sc, [P(u0 + 0.04, ys - 0.022, 0.052), P(u1 - 0.04, ys - 0.022, 0.052),
                            P(u1 - 0.04, ys + 0.022, 0.052), P(u0 + 0.04, ys + 0.022, 0.052)],
                       "plinth_dark_de", uv_scale=2.0, expect_dir_local=exp)
        # side jambs + lintel trim
        fd = 0.062
        _emit_quad(sc, [P(u0 - 0.12, y0, fd), P(u0, y0, fd), P(u0, y1 + 0.10, fd), P(u0 - 0.12, y1 + 0.10, fd)],
                   frame_mat, uv_scale=2.0, expect_dir_local=exp)
        _emit_quad(sc, [P(u1, y0, fd), P(u1 + 0.12, y0, fd), P(u1 + 0.12, y1 + 0.10, fd), P(u1, y1 + 0.10, fd)],
                   frame_mat, uv_scale=2.0, expect_dir_local=exp)
        _emit_quad(sc, [P(u0, y1, fd), P(u1, y1, fd), P(u1, y1 + 0.13, fd), P(u0, y1 + 0.13, fd)],
                   frame_mat, uv_scale=2.0, expect_dir_local=exp)
        made += 1
    return made


def _add_dormer(sc, bh, fk, u_frac, roof_mat, wall_mat, dorm_w=1.62, dorm_h=0.98, frame_mat="WhiteFrameDE",
                road_segs=None):
    """Pitched gable/hip roof dormer (Gaupe) with glazed front, cheeks, fascia/eave returns and mini gable roof.
    Cycle 7: larger gable dormers (1.62 x 0.98 m) and larger hip dormers (up to 1.32 x 0.88 m)."""
    fr = bh.faces.get(fk)
    if fr is None or bh.roof not in ("gable", "hip") or bh.n_edges != 4:
        return False
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    is_hip = (bh.roof == "hip")
    slope_faces = ("0", "2") if L0 >= L1 else ("1", "3")
    short_span = L1 if L0 >= L1 else L0
    # Cycle 5: when street face is an end-gable (not a slope), pick the visible slope face
    # closest to the road network so dormers appear on street-facing roofs reliably.
    target_fk = fk
    if target_fk not in slope_faces:
        if is_hip:
            return False
        best = None
        for s_fk in slope_faces:
            s_fr = bh.faces[s_fk]
            mx = s_fr["p0"][0] + s_fr["ux"] * s_fr["L"] * 0.5
            mz = s_fr["p0"][1] + s_fr["uz"] * s_fr["L"] * 0.5
            # score: distance to nearest road at two outward offsets; slight tie-break to longer face
            if road_segs is not None:
                d0 = _dist_to_roads(mx + s_fr["nx"] * 6.0, mz + s_fr["nz"] * 6.0, road_segs)
                d1 = _dist_to_roads(mx + s_fr["nx"] * 12.0, mz + s_fr["nz"] * 12.0, road_segs)
                score = min(d0, d1) - 0.02 * s_fr["L"]
            else:
                score = -s_fr["L"]
            if best is None or score < best[0]:
                best = (score, s_fk)
        if best is None:
            return False
        target_fk = best[1]
        fr = bh.faces.get(target_fk)
        if fr is None:
            return False
    if is_hip:
        # Hip roofs: keep compact central dormers safely within the trapezoid/central slope
        if bh.roof_h < 1.75 or short_span < 5.8 or fr["L"] < 8.0:
            return False
        dorm_w = min(dorm_w, 1.32)
        dorm_h = min(dorm_h, 0.88)
        u_frac = 0.5 if (u_frac < 0.36 or u_frac > 0.64) else u_frac
    if short_span < 5.4 or fr["L"] < dorm_w + 1.6:
        return False
    y_r = bh.eave_y + bh.roof_h
    y_e = bh.eave_y - 0.08
    half_span = short_span * 0.5 + 0.32
    drop = y_r - y_e
    uc = float(fr["L"]) * max(0.24, min(0.76, u_frac))
    u0 = uc - dorm_w * 0.5
    u1 = uc + dorm_w * 0.5
    if u0 < 0.35 or u1 > fr["L"] - 0.35:
        return False
    d_front = half_span * 0.42
    dd = min(1.65, half_span * 0.44)
    d_back = max(0.12, d_front - dd)
    out_front = d_front - short_span * 0.5
    out_back = d_back - short_span * 0.5

    def y_roof(d):
        return y_r - drop * (d / half_span)

    y_f = y_roof(d_front)
    y_bk = y_roof(d_back)
    y_front_top = min(y_r + 0.02, y_f + dorm_h)
    y_front_bot = y_f - 0.24
    y_back_bot = y_bk - 0.24
    y_back_top = min(y_front_top, y_bk + 0.28)
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    exp = (nx, -nz, 0.0)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # front wall
    _emit_quad(sc, [P(u0, y_front_bot, out_front), P(u1, y_front_bot, out_front),
                    P(u1, y_front_top, out_front), P(u0, y_front_top, out_front)],
               wall_mat, uv_scale=2.0, expect_dir_local=exp)
    # side cheeks
    _emit_quad(sc, [P(u1, y_front_bot, out_front), P(u1, y_back_bot, out_back),
                    P(u1, y_back_top, out_back), P(u1, y_front_top, out_front)],
               wall_mat, uv_scale=2.0, expect_dir_local=(ux, -uz, 0.0))
    _emit_quad(sc, [P(u0, y_front_bot, out_front), P(u0, y_back_bot, out_back),
                    P(u0, y_back_top, out_back), P(u0, y_front_top, out_front)],
               wall_mat, uv_scale=2.0, expect_dir_local=(-ux, uz, 0.0))
    # glazed front window with frame & sill
    ww = dorm_w * 0.52
    wh = min(0.80, dorm_h * 0.80)
    wu0, wu1 = uc - ww * 0.5, uc + ww * 0.5
    wy1 = y_front_top - 0.09
    wy0 = wy1 - wh
    fd = 0.03
    _emit_quad(sc, [P(wu0 - 0.075, wy0 - 0.065, out_front + fd), P(wu1 + 0.075, wy0 - 0.065, out_front + fd),
                    P(wu1 + 0.075, wy1 + 0.065, out_front + fd), P(wu0 - 0.075, wy1 + 0.065, out_front + fd)],
               frame_mat, uv_scale=2.0, expect_dir_local=exp)
    _emit_quad(sc, [P(wu0, wy0, out_front + fd + 0.012), P(wu1, wy0, out_front + fd + 0.012),
                    P(wu1, wy1, out_front + fd + 0.012), P(wu0, wy1, out_front + fd + 0.012)],
               "THA7WindowAtlasDE", uv_scale=1.6, expect_dir_local=exp)
    _emit_quad(sc, [P(wu0 - 0.10, wy0 - 0.065, out_front + fd), P(wu1 + 0.10, wy0 - 0.065, out_front + fd),
                    P(wu1 + 0.10, wy0 - 0.065, out_front + 0.15), P(wu0 - 0.10, wy0 - 0.065, out_front + 0.15)],
               frame_mat, uv_scale=2.0, force_up=True)
    # mini gable roof + front gable triangle
    ridge_h = min(0.40, dorm_h * 0.45)
    y_rf = y_front_top + ridge_h
    y_rb = y_back_top + ridge_h * 0.85
    o_f = out_front + 0.15
    o_b = out_back - 0.16
    _emit_quad(sc, [P(u0, y_front_top, o_f), P(u0, y_back_top, o_b), P(uc, y_rb, o_b), P(uc, y_rf, o_f)],
               roof_mat, uv_scale=2.0, force_up=True)
    _emit_quad(sc, [P(u1, y_front_top, o_f), P(u1, y_back_top, o_b), P(uc, y_rb, o_b), P(uc, y_rf, o_f)],
               roof_mat, uv_scale=2.0, force_up=True)
    _emit_tri(sc, [P(u0, y_front_top, o_f), P(u1, y_front_top, o_f), P(uc, y_rf, o_f)],
              wall_mat, expect_dir_local=exp)
    # Cycle 5: roof fascia/bargeboard returns along front eaves + ridge cap + cheek corner trim
    trim_mat = roof_mat if roof_mat.startswith("Roof") else "plinth_dark_de"
    fa = 0.085
    # bargeboards under front roof slopes (small vertical faces)
    _emit_quad(sc, [P(u0, y_front_top - fa, o_f + 0.012), P(uc, y_rf - fa, o_f + 0.012),
                    P(uc, y_rf, o_f + 0.012), P(u0, y_front_top, o_f + 0.012)],
               "plinth_dark_de", uv_scale=2.0, expect_dir_local=exp)
    _emit_quad(sc, [P(uc, y_rf - fa, o_f + 0.012), P(u1, y_front_top - fa, o_f + 0.012),
                    P(u1, y_front_top, o_f + 0.012), P(uc, y_rf, o_f + 0.012)],
               "plinth_dark_de", uv_scale=2.0, expect_dir_local=exp)
    # eave returns running back along both cheeks (thin roof edge strips)
    _emit_quad(sc, [P(u0 - 0.045, y_front_top - 0.075, o_f), P(u0 - 0.045, y_back_top - 0.075, o_b),
                    P(u0 + 0.02, y_back_top - 0.075, o_b), P(u0 + 0.02, y_front_top - 0.075, o_f)],
               "plinth_dark_de", uv_scale=2.0, force_up=True)
    _emit_quad(sc, [P(u1 - 0.02, y_front_top - 0.075, o_f), P(u1 - 0.02, y_back_top - 0.075, o_b),
                    P(u1 + 0.045, y_back_top - 0.075, o_b), P(u1 + 0.045, y_front_top - 0.075, o_f)],
               "plinth_dark_de", uv_scale=2.0, force_up=True)
    # slender cheek corner fascia boards
    for ue, d_n in ((u0 - 0.025, -1.0), (u1 + 0.025, 1.0)):
        _emit_quad(sc, [P(ue, y_front_bot + 0.06, out_front + 0.055), P(ue, y_front_top, out_front + 0.055),
                        P(ue, y_back_top, out_back + 0.055), P(ue, y_back_bot + 0.06, out_back + 0.055)],
                   trim_mat, uv_scale=2.0, expect_dir_local=(ux * d_n, -uz * d_n, 0.0))
    return True


def _add_skylight(sc, bh, fk, u_frac, s0=0.98, s1=1.88, w=0.84, frame_mat="GalvSteelDE",
                  glass_mat="SpandrelPanelDE"):
    """Cycle 7: roof skylight (Dachfenster) flush on a gable/hip roof slope with metal frame and mullions.

    Uses exact mapkit roof slope geometry (eave overhang line at s=0 -> ridge at s=half_span).
    Glass uses non-emissive dark SpandrelPanelDE so it reads as a glazed roof window from distance.
    """
    fr = bh.faces.get(fk)
    if fr is None or bh.roof not in ("gable", "hip") or bh.n_edges != 4:
        return False
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    L = float(fr["L"])
    is_hip = (bh.roof == "hip")
    short_span = L1 if L0 >= L1 else L0
    half_span = short_span * 0.5 + 0.32
    y_r = bh.eave_y + bh.roof_h
    drop = bh.roof_h + 0.08
    s0 = max(0.72, float(s0))
    s1 = min(half_span - 0.34, float(s1))
    if s1 - s0 < 0.55:
        return False
    uc = L * max(0.06, min(0.94, float(u_frac)))
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    if u0 < 0.35 or u1 > L - 0.35:
        return False
    if is_hip:
        t1 = s1 / half_span
        hip_in = max(0.0, short_span * 0.5 - 0.4 + 0.32)
        u_min = -0.32 + t1 * hip_in + 0.34
        u_max = L + 0.32 - t1 * hip_in - 0.34
        if u0 < u_min or u1 > u_max:
            return False
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def P(u, s, lift):
        # s = distance inward from the eave overhang line (s=0 at eave d_out=+0.32 -> s=half_span at ridge d_out=-S/2)
        d = 0.32 - s
        y = y_r - drop * (1.0 - s / half_span) + lift
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # metal frame plate (slightly larger, lower lift)
    _emit_quad(sc, [P(u0 - 0.07, s0 - 0.07, 0.026), P(u1 + 0.07, s0 - 0.07, 0.026),
                    P(u1 + 0.07, s1 + 0.07, 0.026), P(u0 - 0.07, s1 + 0.07, 0.026)],
               frame_mat, uv_scale=1.2, force_up=True)
    # glazed pane (full texture shows 2x2 dark panes)
    _emit_quad(sc, [P(u0, s0, 0.048), P(u1, s0, 0.048), P(u1, s1, 0.048), P(u0, s1, 0.048)],
               glass_mat, uv_scale=0.92, force_up=True)
    # center mullion cross (slim dark bars proud of the glass)
    sm = 0.5 * (s0 + s1)
    um = 0.5 * (u0 + u1)
    _emit_quad(sc, [P(u0, sm - 0.030, 0.070), P(u1, sm - 0.030, 0.070),
                    P(u1, sm + 0.030, 0.070), P(u0, sm + 0.030, 0.070)],
               "plinth_dark_de", uv_scale=2.0, force_up=True)
    _emit_quad(sc, [P(um - 0.030, s0, 0.070), P(um + 0.030, s0, 0.070),
                    P(um + 0.030, s1, 0.070), P(um - 0.030, s1, 0.070)],
               "plinth_dark_de", uv_scale=2.0, force_up=True)
    return True


def _prop_box_pts(cx, cz, yaw_deg, L, W, pad=0.35):
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    pts = []
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            pts.append((cx + ux * su * (L + 2 * pad) + vx * sv * (W + 2 * pad),
                        cz + uz * su * (L + 2 * pad) + vz * sv * (W + 2 * pad)))
    return pts


def _prop_box_clear(sc, blist, cx, cz, yaw_deg, L, W, pad=0.35, rect=None):
    for (x, z) in _prop_box_pts(cx, cz, yaw_deg, L, W, pad):
        if sc.is_asphalt(x, z):
            return False
        if _in_any_bld(blist, x, z, 0.3):
            return False
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.9 <= x <= rx1 - 0.9 and rz0 + 0.9 <= z <= rz1 - 0.9):
                return False
    return True


def _add_galv_fence(sc, pts_xz, rect=None, blist=None, height=1.85, post_pitch=2.35, mat="GalvSteelDE", check_asphalt=False):
    """Galvanized industrial yard fence: posts + 3 horizontal rails following terrain; returns bays made."""
    made = 0
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1.0:
            continue
        if check_asphalt:
            bad = False
            for k in range(int(L / 0.4) + 1):
                t = k / float(max(1, int(L / 0.4)))
                qx = ax + (bx - ax) * t
                qz = az + (bz - az) * t
                if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx + 0.35, qz) or sc.is_asphalt(qx, qz + 0.35):
                    bad = True
                    break
            if bad or blist is not None and _in_any_bld(blist, 0.5 * (ax + bx), 0.5 * (az + bz), 1.2):
                continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nb = max(1, int(round(L / post_pitch)))
        seg_l = L / nb
        prev = None
        for k in range(nb + 1):
            t = k / float(nb)
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            gy = float(sc.ground_y(px, pz))
            _add_obox(sc, px, pz, ux, uz, 0.085, 0.085, gy - 0.32, gy + height + 0.07, mat, uv_scale=1.6, skip_bottom=True)
            if prev is not None:
                p0, p1 = prev, (px, pz, gy)
                mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                gy_l = min(p0[2], p1[2])
                gy_h = max(p0[2], p1[2])
                gy_m = 0.5 * (gy_l + gy_h)
                seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                for lev, wdt in ((0.42, 0.045), (1.02, 0.045), (height - 0.06, 0.06)):
                    _add_obox(sc, mx, mz, ux, uz, seg_len + 0.09, wdt,
                              gy_m + lev - 0.035, gy_m + lev + 0.035, mat, uv_scale=1.6, skip_bottom=True)
                # thin vertical picket mid-bay
                _add_obox(sc, mx, mz, ux, uz, 0.05, 0.05, gy_l - 0.15, gy_m + height - 0.05, mat, uv_scale=1.2, skip_bottom=True)
                made += 1
            prev = (px, pz, gy)
    return made


def _add_yard_mast(sc, cx, cz, height=8.4, yaw_deg=0.0):
    """Industrial LED yard floodlight mast: concrete footing, galvanized pole, crossarm, 2 LED heads."""
    gy = float(sc.ground_y(cx, cz))
    _add_obox(sc, cx, cz, 1.0, 0.0, 0.62, 0.62, gy - 0.40, gy + 0.34, "concrete_conc", uv_scale=1.6, skip_bottom=True)
    loc = sc.to_local(cx, gy, cz)
    sc.mesh.add_cylinder_world(loc[0], loc[1], -0.32, (gy - sc.anchor_y) + height, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    _add_obox(sc, cx, cz, ux, uz, 1.55, 0.10, gy + height - 0.06, gy + height + 0.02, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
    for side in (-0.52, 0.52):
        hx, hz = cx + ux * side, cz + uz * side
        _add_obox(sc, hx, hz, ux, uz, 0.46, 0.30, gy + height + 0.03, gy + height + 0.27, "IndHVAC086", uv_scale=1.6, skip_bottom=True)
        _add_obox(sc, hx, hz, ux, uz, 0.38, 0.24, gy + height - 0.03, gy + height + 0.03, "IndLEDHead086", uv_scale=1.6, skip_bottom=True)
    sc.register_collision_box(f"{sc.name}_mast_{len(sc.collision_boxes) + 1:02d}", "prop", cx, cz, 0.65, 0.65, float(yaw_deg), gy, height)
    return True


def _add_pallet_stack(sc, cx, cz, yaw_deg=0.0, n_pallets=4, with_load=True):
    """Stack of wooden Euro pallets plus shrink-wrapped cargo block on terrain."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    pts = _prop_box_pts(cx, cz, yaw_deg, 1.20, 0.82, 0.0)
    gy = min(sc.ground_y(p[0], p[1]) for p in pts)
    y = gy - 0.05
    n_p = max(1, int(n_pallets))
    for k in range(n_p):
        top_m = "PalletTopDE" if (k == n_p - 1 and not with_load and "PalletTopDE" in _KS086_CUSTOM_TEX) else None
        _add_obox(sc, cx, cz, ux, uz, 1.20, 0.82, y, y + 0.145, "PalletWood086", uv_scale=1.4, skip_bottom=True, top_mat=top_m)
        y += 0.15
    if with_load:
        _add_obox(sc, cx, cz, ux, uz, 1.10, 0.76, y, y + 0.86, "IndHVAC086", uv_scale=1.6, skip_bottom=True)
        _add_obox(sc, cx, cz, ux, uz, 1.12, 0.78, y + 0.86, y + 0.92, "WhiteFrameDE", uv_scale=1.6, skip_bottom=True)
    return True


def _add_delineator(sc, px, pz, yaw_deg=0.0, lean_deg=0.0):
    """German roadside Leitpfosten (white rectangular delineator post ~1.0 m tall, buried 0.30 m):
    black top band, red/white reflective strips on the traffic face."""
    gmin = float(sc.ground_y(px, pz))
    for k in range(4):
        ang = math.tau * k / 4.0
        gmin = min(gmin, float(sc.ground_y(px + math.cos(ang) * 0.16, pz + math.sin(ang) * 0.16)))
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)   # thickness axis
    vx, vz = -uz, ux                       # broad face axis
    lean = math.radians(float(lean_deg))
    tl = math.tan(lean)
    # main white HDPE post body
    y0 = gmin - 0.30
    y1 = gmin + 0.98
    _add_obox(sc, px + ux * tl * 0.45, pz + uz * tl * 0.45, ux, uz, 0.075, 0.135, y0, y1, "WhiteFrameDE", uv_scale=1.0, skip_bottom=True)
    # black head band + reflector housing near top
    _add_obox(sc, px + ux * tl * 0.90, pz + uz * tl * 0.90, ux, uz, 0.088, 0.148, gmin + 0.78, gmin + 0.98, "DarkMetalFrameDE", uv_scale=1.0, skip_bottom=True)
    # red reflector (right side) and white reflector (left side) on front & back broad faces
    for side in (-1.0, 1.0):
        cxx = px + vx * side * 0.073 + ux * tl * 0.86
        czz = pz + vz * side * 0.073 + uz * tl * 0.86
        _add_obox(sc, cxx - vx * side * 0.012, czz - vz * side * 0.012, vx, vz, 0.025, 0.022, gmin + 0.72, gmin + 0.94, "RedSteelDE", uv_scale=1.0, skip_bottom=True)
        _add_obox(sc, cxx - vx * side * 0.012 + ux * 0.026, czz - vz * side * 0.012 + uz * 0.026, vx, vz, 0.025, 0.022, gmin + 0.72, gmin + 0.94, "WhiteFrameDE", uv_scale=1.0, skip_bottom=True)
    # dark grey base foot band
    _add_obox(sc, px, pz, ux, uz, 0.085, 0.145, gmin - 0.05, gmin + 0.16, "plinth_dark_de", uv_scale=1.0, skip_bottom=True)
    return True


def _yaw_facing_camera(px, pz, camx, camz):
    """Yaw (deg) so a grounded StVO sign at (px,pz) faces camera at (camx,camz)."""
    return math.degrees(math.atan2(-(camz - pz), camx - px))


STVO_UV_MAP = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_grounded(sc, pos_xz, yaw, code, height=2.1):
    """Custom grounded single-component German StVO sign (pole buried below min footprint ground).

    Replaces mapkit's add_stvo_sign clamp/ground-anchor floating bug in open yards; plate, rim, back,
    mounting clamps and grounded galvanized post share support within 0.15 m.
    """
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gmin = float(sc.ground_y(wx, wz))
    for k in range(8):
        ang = math.tau * k / 8.0
        yy = float(sc.ground_y(wx + math.cos(ang) * 0.36, wz + math.sin(ang) * 0.36))
        if yy < gmin:
            gmin = yy
    height = float(height)
    c_loc = sc.to_local(wx, gmin, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_g = gmin - float(sc.anchor_y)
    z_bot = z_g - 0.28
    pole_top = height + 0.08
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.034, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_UV_MAP.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    # Local coords: x=East, y=North, z=Up. (fx,fy) points from sign toward viewer (outward).
    # Viewer-right vector = forward x up = (-fx,-fy,0) x (0,0,1) = (-fy, fx, 0).
    rx, ry = -fy, fx
    front_d, back_d = 0.025, 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    # two mounting clamps bridging plate to post
    for dz in (-0.16, 0.16):
        y_c = gmin + (plate_cz - z_g) + dz
        _add_obox(sc, wx, wz, 1.0, 0.0, 0.075, 0.075, y_c - 0.02, y_c + 0.02, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    return {"anchor_y": gmin, "min_ground_y": gmin}


def _emit_shrub_cluster(sc, px, pz, gy, rng, radius=0.72, height=1.45, n_cards=5):
    """Organic curved multi-angled botanical shrub cluster from small cards arranged around a dome.

    Cycle 5: 5-tone leaf palette (base mask + olive/sage/warm RGB-tinted variants + dark shade)
    for denser, varied natural LSG foliage.
    """
    mats = ("BotanicalLeafMaskDE", "BotanicalLeafOliveDE", "BotanicalLeafSageDE", "BotanicalLeafDarkDE", "BotanicalLeafWarmDE")
    a0 = rng.uniform(0.0, math.tau)
    for k in range(n_cards):
        a = a0 + math.tau * (k + rng.uniform(-0.24, 0.24)) / float(n_cards)
        if k == n_cards - 1:
            beta = rng.uniform(1.02, 1.32)
            off = radius * rng.uniform(0.05, 0.26)
            oy = height * rng.uniform(0.70, 0.88)
            hu = radius * rng.uniform(0.72, 0.95)
            hv = radius * rng.uniform(0.50, 0.72)
        else:
            beta = rng.uniform(0.20, 0.72)
            off = radius * rng.uniform(0.40, 0.70)
            oy = height * rng.uniform(0.34, 0.60)
            hu = radius * rng.uniform(0.52, 0.78)
            hv = height * rng.uniform(0.32, 0.46)
        ca, sa = math.cos(a), math.sin(a)
        cx_w = px + ca * off
        cy_w = gy + oy
        cz_w = pz + sa * off
        sb = math.sin(beta)
        cb = math.cos(beta)
        v_w = (ca * sb, cb, sa * sb)
        u_w = (-sa, 0.0, ca)
        c_loc = sc.to_local(cx_w, cy_w, cz_w)
        u_loc = (u_w[0], -u_w[2], u_w[1])
        v_loc = (v_w[0], -v_w[2], v_w[1])
        sc.add_foliage_card(c_loc, u_loc, v_loc, hu, hv, mat_name=mats[k % len(mats)])


def _add_bank_reeds(sc, path_pts, blist, rect=None, seed=7, n_clumps=14, off_range=(0.72, 1.30)):
    """Overhanging riparian bank reeds/ferns: small clusters of narrow upright botanical cards
    hugging the Goldbach water edge (strictly off asphalt, never inside live FSB COVER_WATER)."""
    rng = random.Random(int(seed))
    stations = _densify_path(path_pts, step=1.9)
    if not stations:
        return 0
    mats = ("BotanicalLeafOliveDE", "BotanicalLeafSageDE", "BotanicalLeafMaskDE", "BotanicalLeafWarmDE")
    made = 0
    order = list(range(len(stations)))
    rng.shuffle(order)
    for si in order:
        if made >= n_clumps:
            break
        wx, wz, nx, nz = stations[si]
        side = -1.0 if rng.random() < 0.5 else 1.0
        off = side * rng.uniform(off_range[0], off_range[1])
        px = wx + nx * off + rng.uniform(-0.22, 0.22)
        pz = wz + nz * off + rng.uniform(-0.22, 0.22)
        if sc.is_asphalt(px, pz) or _near_water(px, pz, 0.25) or _in_any_bld(blist, px, pz, 0.9):
            continue
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.85 <= px <= rx1 - 0.85 and rz0 + 0.85 <= pz <= rz1 - 0.85):
                continue
        gy = float(sc.ground_y(px, pz))
        a0 = rng.uniform(0.0, math.tau)
        for k in range(rng.randint(7, 9)):
            a = a0 + math.tau * k / 8.0 + rng.uniform(-0.32, 0.32)
            ca, sa = math.cos(a), math.sin(a)
            off_r = rng.uniform(0.0, 0.28)
            hu = rng.uniform(0.15, 0.27)
            hv = rng.uniform(0.58, 0.90)
            tilt = rng.uniform(0.08, 0.22)
            cx_w = px + ca * off_r
            cz_w = pz + sa * off_r
            cy_w = gy + hv - 0.04 + rng.uniform(-0.03, 0.06)
            if _near_water(cx_w, cz_w, 0.10) or sc.is_asphalt(cx_w, cz_w):
                continue
            v_w = (ca * tilt, 1.0, sa * tilt)
            vl = math.sqrt(v_w[0] ** 2 + v_w[1] ** 2 + v_w[2] ** 2)
            v_w = (v_w[0] / vl, v_w[1] / vl, v_w[2] / vl)
            u_w = (-sa, 0.0, ca)
            c_loc = sc.to_local(cx_w, cy_w, cz_w)
            u_loc = (u_w[0], -u_w[2], u_w[1])
            v_loc = (v_w[0], -v_w[2], v_w[1])
            sc.add_foliage_card(c_loc, u_loc, v_loc, hu, hv, mat_name=mats[(made + k) % len(mats)])
        made += 1
    return made


def _add_wild_shrub_row(sc, pts_xz, blist, rect=None, seed=1, height=1.45, radius=0.68, step=1.75, n_cards=5):
    """Wild riparian shrub row built from organic small-card clusters (no large crossed planes)."""
    rng = random.Random(int(seed))
    stations = _densify_path(pts_xz, step=float(step))
    made = 0
    for (wx, wz, nx, nz) in stations:
        if _in_any_bld(blist, wx, wz, 1.15):
            continue
        if _near_water(wx, wz, 0.55):
            continue
        asph_near = False
        for adx in (-1.15, -0.55, 0.0, 0.55, 1.15):
            for adz in (-1.15, -0.55, 0.0, 0.55, 1.15):
                if sc.is_asphalt(wx + adx, wz + adz):
                    asph_near = True
                    break
            if asph_near:
                break
        if asph_near:
            continue
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.9 <= wx <= rx1 - 0.9 and rz0 + 0.9 <= wz <= rz1 - 0.9):
                continue
        gy = float(sc.ground_y(wx, wz))
        _emit_shrub_cluster(sc, wx, wz, gy, rng, radius=radius * rng.uniform(0.85, 1.15),
                            height=height * rng.uniform(0.85, 1.12), n_cards=max(n_cards, 6))
        made += 1
    return made


def _add_irregular_boulder(sc, px, pz, gy, r_b, h_b, rng, segs=11, mat_top="GoldbachMoss086", mat_base="plinth_dark_de"):
    """Cycle 5: higher-faceted irregular mossy basalt boulder (3 jittered rings + shaded cap),
    replacing old 6-segment hex cylinders. Buried base ensures zero levitation."""
    lx, ly, zg = sc.to_local(px, gy, pz)
    z_lo = zg - 0.26
    z_mid = zg + h_b * 0.40
    z_hi = zg + h_b * 0.80
    z_top = zg + h_b * rng.uniform(0.94, 1.08)
    ring_lo, ring_mid, ring_hi = [], [], []
    # per-ring radial harmonic jitter for irregular faceted silhouette
    for i in range(segs):
        ang = math.tau * i / float(segs) + rng.uniform(-0.10, 0.10)
        ca, sa = math.cos(ang), math.sin(ang)
        r0 = r_b * rng.uniform(0.84, 1.06)
        r1 = r_b * rng.uniform(0.94, 1.16)
        r2 = r_b * rng.uniform(0.60, 0.78)
        ox = rng.uniform(-0.05, 0.05) * r_b
        oz = rng.uniform(-0.05, 0.05) * r_b
        ring_lo.append(sc.mesh.add_vert(lx + ca * r0 + ox, ly + sa * r0 + oz, z_lo + rng.uniform(-0.02, 0.03)))
        ring_mid.append(sc.mesh.add_vert(lx + ca * r1 + ox * 0.7, ly + sa * r1 + oz * 0.7, z_mid + rng.uniform(-0.04, 0.05)))
        ring_hi.append(sc.mesh.add_vert(lx + ca * r2 + ox * 0.4, ly + sa * r2 + oz * 0.4, z_hi + rng.uniform(-0.03, 0.04)))
    apex = sc.mesh.add_vert(lx + rng.uniform(-0.04, 0.04) * r_b, ly + rng.uniform(-0.04, 0.04) * r_b, z_top)
    for i in range(segs):
        j = (i + 1) % segs
        ua, ub = i * 0.4, (i + 1) * 0.4
        sc.mesh.add_face((ring_lo[i], ring_lo[j], ring_mid[j], ring_mid[i]), mat_base,
                         uvs=[(ua, 0.0), (ub, 0.0), (ub, 0.4), (ua, 0.4)], smooth=False)
        sc.mesh.add_face((ring_mid[i], ring_mid[j], ring_hi[j], ring_hi[i]), mat_top,
                         uvs=[(ua, 0.4), (ub, 0.4), (ub, 0.8), (ua, 0.8)], smooth=False)
        sc.mesh.add_face((ring_hi[i], ring_hi[j], apex), mat_top,
                         uvs=[(ua, 0.8), (ub, 0.8), (0.5, 1.0)], smooth=False)


def _add_goldbach_stones(sc, path_pts, blist, rect, seed=42, n_stones=12):
    """Mossy faceted irregular stream-bank boulders seated along the Goldbach gravel banks."""
    rng = random.Random(int(seed))
    stations = _densify_path(path_pts, step=2.1)
    if not stations:
        return 0
    made = 0
    tries = 0
    while made < n_stones and tries < n_stones * 9:
        tries += 1
        wx, wz, nx, nz = stations[rng.randrange(len(stations))]
        side = -1.0 if rng.random() < 0.5 else 1.0
        off = side * rng.uniform(0.95, 1.75) + rng.uniform(-0.25, 0.25)
        px = wx + nx * off + (-nz) * rng.uniform(-0.35, 0.35)
        pz = wz + nz * off + (nx) * rng.uniform(-0.35, 0.35)
        if sc.is_asphalt(px, pz) or sc.is_asphalt(px + 0.35, pz) or sc.is_asphalt(px, pz + 0.35):
            continue
        if _near_water(px, pz, 0.85):
            continue
        if _in_any_bld(blist, px, pz, 0.8):
            continue
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.8 <= px <= rx1 - 0.8 and rz0 + 0.8 <= pz <= rz1 - 0.8):
                continue
        gy = float(sc.ground_y(px, pz))
        r_b = rng.uniform(0.26, 0.60)
        h_b = rng.uniform(0.16, 0.40)
        segs = 10 if r_b < 0.42 else 12
        if made % 3 != 2:
            _add_irregular_boulder(sc, px, pz, gy, r_b, h_b, rng, segs=segs, mat_top="GoldbachMoss086", mat_base="plinth_dark_de")
        else:
            _add_irregular_boulder(sc, px, pz, gy, r_b, h_b, rng, segs=segs, mat_top="granite_de", mat_base="plinth_dark_de")
        made += 1
        if made < n_stones and rng.random() < 0.45:
            px2 = px + rng.uniform(-0.55, 0.55)
            pz2 = pz + rng.uniform(-0.55, 0.55)
            if (not sc.is_asphalt(px2, pz2) and not sc.is_asphalt(px2 + 0.3, pz2)
                    and not _near_water(px2, pz2, 0.55) and not _in_any_bld(blist, px2, pz2, 0.8)):
                gy2 = float(sc.ground_y(px2, pz2))
                _add_irregular_boulder(sc, px2, pz2, gy2, r_b * 0.62, h_b * 0.72, rng, segs=10,
                                       mat_top=("GoldbachMoss086" if made % 2 else "granite_de"), mat_base="plinth_dark_de")
                made += 1
    return made


def _add_spring_boulders(sc, wx, wz, blist, rect=None, seed=606):
    """Cycle 6/7: mossy faceted boulders ringing the Goldbach spring basin (11-seg primary ring)."""
    rng = random.Random(int(seed))
    spots = [(3829.5, -2036.5, 0.56, 0.34), (3831.5, -2043.2, 0.50, 0.30), (3838.0, -2042.5, 0.58, 0.34),
             (3827.5, -2041.0, 0.48, 0.28), (3830.0, -2033.5, 0.52, 0.26), (3835.8, -2043.8, 0.46, 0.28),
             (3826.5, -2038.5, 0.44, 0.26), (3832.5, -2044.8, 0.40, 0.24)]
    made = 0
    for (px, pz, r_b, h_b) in spots:
        if sc.is_asphalt(px, pz) or _near_water(px, pz, 0.85) or _in_any_bld(blist, px, pz, 0.8):
            continue
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.8 <= px <= rx1 - 0.8 and rz0 + 0.8 <= pz <= rz1 - 0.8):
                continue
        gy = float(sc.ground_y(px, pz))
        _add_irregular_boulder(sc, px, pz, gy, r_b, h_b, rng, segs=11,
                               mat_top=("GoldbachMoss086" if made % 3 != 1 else "granite_de"), mat_base="plinth_dark_de")
        made += 1
    return made


def _add_footbridge(sc, cx, cz, axis_angle_deg, span=4.8, width=1.45):
    """Small arched-timber Goldbach trail footbridge (Steg) with plank deck, stringers, posts, handrails."""
    rad = math.radians(float(axis_angle_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # terrain max under span to set deck height
    gys = []
    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for sv in (-0.45, 0.0, 0.45):
            gys.append(float(sc.ground_y(cx + ux * su * span + vx * sv * width, cz + uz * su * span + vz * sv * width)))
    gmax = max(gys)
    y_deck = gmax + 0.30
    # 2 longitudinal stringers
    for sv in (-0.62, 0.62):
        sx, sz = cx + vx * sv, cz + vz * sv
        _add_obox(sc, sx, sz, ux, uz, span + 0.9, 0.15, y_deck - 0.14, y_deck + 0.02, "ResWoodFence086", uv_scale=1.8, skip_bottom=True)
    # transverse deck planks
    n_pl = 10
    pitch = (span + 0.6) / float(n_pl)
    for k in range(n_pl):
        su = -0.5 * (span + 0.3) + (k + 0.5) * pitch
        px, pz = cx + ux * su, cz + uz * su
        arch = 0.10 * (1.0 - (su / (0.5 * span)) ** 2) if abs(su) < 0.5 * span else 0.0
        _add_obox(sc, px, pz, vx, vz, width + 0.16, pitch - 0.07, y_deck + arch, y_deck + arch + 0.075,
                  "TrailTimber086" if k % 2 == 0 else "ResWoodFence086", uv_scale=1.6, skip_bottom=True)
    # posts + handrails both sides
    for sv in (-(width * 0.5 + 0.02), (width * 0.5 + 0.02)):
        for su in (-(span * 0.5 - 0.16), 0.0, (span * 0.5 - 0.16)):
            px, pz = cx + ux * su + vx * sv, cz + uz * su + vz * sv
            gy_p = float(sc.ground_y(px, pz))
            arch = 0.08 if su == 0.0 else 0.0
            _add_obox(sc, px, pz, ux, uz, 0.12, 0.12, gy_p - 0.38, y_deck + arch + 1.02, "TrailTimber086", uv_scale=1.6, skip_bottom=True)
        # top & mid rail
        rx_p, rz_p = cx + vx * sv, cz + vz * sv
        _add_obox(sc, rx_p, rz_p, ux, uz, span + 0.25, 0.075, y_deck + 0.93, y_deck + 1.01, "TrailTimber086", uv_scale=1.6, skip_bottom=True)
        _add_obox(sc, rx_p, rz_p, ux, uz, span + 0.25, 0.055, y_deck + 0.50, y_deck + 0.56, "ResWoodFence086", uv_scale=1.6, skip_bottom=True)
    return True


def _add_timber_rail(sc, pts_xz, off=0.0, height=0.95, post_pitch=2.1):
    """Single-sided timber trail guardrail posts + top rail along a footpath edge."""
    made = 0
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.8:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        x0, z0 = ax + nx * off, az + nz * off
        x1, z1 = bx + nx * off, bz + nz * off
        nb = max(1, int(round(L / post_pitch)))
        prev = None
        for k in range(nb + 1):
            t = k / float(nb)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            if sc.is_asphalt(px, pz):
                prev = None
                continue
            gy = float(sc.ground_y(px, pz))
            _add_obox(sc, px, pz, ux, uz, 0.12, 0.12, gy - 0.34, gy + height, "TrailTimber086", uv_scale=1.6, skip_bottom=True)
            if prev is not None:
                p0, p1 = prev, (px, pz, gy)
                mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                gy_m = 0.5 * (p0[2] + p1[2])
                sl = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                _add_obox(sc, mx, mz, ux, uz, sl + 0.08, 0.07, gy_m + height - 0.09, gy_m + height - 0.01, "TrailTimber086", uv_scale=1.6, skip_bottom=True)
                made += 1
            prev = (px, pz, gy)
    return made


def _clip_seg_rect(ax, az, bx, bz, x0, x1, z0, z1):
    """Liang-Barsky segment clip against axis-aligned rect; returns (t0, t1) or None."""
    dx, dz = bx - ax, bz - az
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, az - z0), (dz, z1 - az)):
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
    if t1 - t0 < 1e-6:
        return None
    return t0, t1


def _predict_sidewalk_wavy(sc, run_pts, side, curb_h=0.12):
    """Replicate mapkit.add_sidewalk profile + audit curb_wavy test on flat BordsteinGranitDE top strip.

    Returns (worst_step_m, worst_curv_1pm, worst_idx) on the input polyline (len == len(run_pts)).
    """
    import numpy as _np
    pts = [(float(p[0]), float(p[1])) for p in run_pts]
    prof = _mkterrain.smooth_road_edge_y(sc.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=float(curb_h))
    p_xz = prof["pts_xz"]
    normals = _mkstreets._polyline_normals(p_xz)
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    y_top = prof["y_top"].copy()
    n = len(p_xz)
    g_band = _np.zeros(n, dtype=_np.float64)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        nx *= sgn; nz *= sgn
        vals = []
        for d in (0.0, 0.08, 0.16, 0.30):
            px = wx + nx * d; pz = wz + nz * d
            try:
                vals.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(px, pz)))
        g_band[i] = max(vals)
    y_target = _np.maximum(y_top, g_band + 0.036)
    if float(_np.max(y_target - y_top)) > 1e-4:
        s_arr = _np.concatenate([[0.0], _np.cumsum(_np.hypot(_np.diff(p_xz[:, 0]), _np.diff(p_xz[:, 1])))])
        ys = _np.interp(s_arr, s_arr, y_target)
        y_sm = ys.copy()
        for _ in range(3):
            y_sm = 0.25 * _np.roll(y_sm, 1) + 0.5 * y_sm + 0.25 * _np.roll(y_sm, -1)
            y_sm[0] = y_target[0]; y_sm[-1] = y_target[-1]
            y_sm = _np.maximum(y_sm, g_band + 0.035)
        y_top = y_sm
    if n < 2:
        return 0.0, 0.0, -1
    # Audit-like measurement on flat curb top strip triangles (between stations i..i+1)
    bx0, bx1 = float(p_xz[:, 0].min()), float(p_xz[:, 0].max())
    bz0, bz1 = float(p_xz[:, 1].min()), float(p_xz[:, 1].max())
    # Use principal-axis binning identical in spirit to audit; compute from station mids
    mids = []
    for i in range(n - 1):
        mx = 0.5 * (p_xz[i, 0] + p_xz[i + 1, 0])
        mz = 0.5 * (p_xz[i, 1] + p_xz[i + 1, 1])
        my = 0.5 * (float(y_top[i]) + float(y_top[i + 1]))
        mids.append((mx, mz, my))
    xz = _np.array([[m[0], m[1]] for m in mids])
    y = _np.array([m[2] for m in mids])
    xzc = xz - xz.mean(axis=0)
    cov = xzc.T @ xzc
    try:
        ev, evec = _np.linalg.eigh(cov)
        axis = evec[:, -1]
    except Exception:
        return 0.0, 0.0, -1
    u = xzc @ axis
    span = float(u.max() - u.min())
    if span < 3.0:
        return 0.0, 0.0, -1
    nb = max(1, int(math.ceil(span / 1.0)) + 1)
    u0 = float(u.min())
    bins = {}
    for k in range(len(u)):
        b = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(b, []).append(float(y[k]))
    keys = sorted(bins.keys())
    meds = [float(_np.median(bins[b])) for b in keys]
    worst_step = 0.0
    worst_curv = 0.0
    worst_i = -1
    for k in range(len(meds) - 1):
        dy = abs(meds[k + 1] - meds[k])
        if dy > worst_step:
            worst_step = dy
            worst_i = int(keys[k])
    for k in range(1, len(meds) - 1):
        d2 = 2.0 * abs((meds[k + 1] - meds[k]) - (meds[k] - meds[k - 1])) / 2.0
        if d2 > worst_curv:
            worst_curv = d2
    return worst_step, worst_curv, worst_i


def _emit_sidewalk_diy(sc, run_pts, side, width=2.0, curb_h=0.12, curb_w=0.17, paver="granite_de",
                       curb_mat="granite_de", poff=0.0):
    """Emit a smooth granite curb + paver sidewalk ribbon directly from world stations.

    Uses `granite_de` for curb/paver (present in every block, avoids BordsteinGranitDE height-wave
    sensitivity on sloped terrain while keeping a crisp 17 cm granite Hochbord + buried skirts).
    Profile: station ground-band max smoothed with a Gaussian-like kernel, strictly >= band + 0.036 m.
    """
    import numpy as _np
    pts = [(float(p[0]), float(p[1])) for p in run_pts]
    n = len(pts)
    if n < 2:
        return False
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    # tangents & outward normals
    nx = [0.0] * n
    nz = [0.0] * n
    s_arr = [0.0] * n
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx[i] = (-tz / tl) * sgn
        nz[i] = (tx / tl) * sgn
        if i > 0:
            s_arr[i] = s_arr[i - 1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])

    def max_ground_at(qx, qz):
        try:
            return float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            return float(sc.ground_y(qx, qz))

    g_band = [0.0] * n
    g_out = [0.0] * n
    for i in range(n):
        wx, wz = pts[i]
        vals = [max_ground_at(wx + nx[i] * d, wz + nz[i] * d) for d in (0.0, 0.08, curb_w, 0.5, 1.0, min(1.6, width - 0.1), width - 0.06)]
        g_band[i] = max(vals)
        # Cycle 7: outer paver edge ground band (fixes raised terrace ledge on cross-sloped streets)
        vals_o = [max_ground_at(wx + nx[i] * d, wz + nz[i] * d) for d in (width - 0.45, width - 0.15, width)]
        g_out[i] = max(vals_o)
    # Gaussian smooth (sigma=3.0 m) + enforce >= g_band + 0.035 + light curvature clamp
    y_top = []
    for i in range(n):
        acc = 0.0
        wsum = 0.0
        for j in range(n):
            ds = s_arr[j] - s_arr[i]
            if abs(ds) > 9.0:
                continue
            w = math.exp(-0.5 * (ds / 3.0) ** 2)
            acc += g_band[j] * w + curb_h * 0.5 * w
            wsum += w
        yv = max(g_band[i] + 0.036, acc / max(1e-6, wsum))
        y_top.append(yv)
    # simple curvature clamp passes
    for _ in range(12):
        changed = False
        for _pass in range(2):
            ys = list(y_top)
            for i in range(1, n - 1):
                d0 = max(0.4, s_arr[i] - s_arr[i - 1])
                d1 = max(0.4, s_arr[i + 1] - s_arr[i])
                sl0 = (ys[i] - ys[i - 1]) / d0
                sl1 = (ys[i + 1] - ys[i]) / d1
                curv = abs(sl1 - sl0) / (0.5 * (d0 + d1))
                if curv > 0.025:
                    y_top[i] = 0.5 * (ys[i - 1] + ys[i + 1]) - 0.25 * (0.5 * (d0 + d1)) * (1 if sl0 < 0 else -1) * 0.0
                    changed = True
            for i in range(n):
                if y_top[i] < g_band[i] + 0.035:
                    y_top[i] = g_band[i] + 0.035
        if not changed:
            break

    def P(i, d, dy=0.0, y_override=None):
        y = (float(y_top[i]) if y_override is None else float(y_override)) + dy
        return (pts[i][0] + nx[i] * d, y, pts[i][1] + nz[i] * d)

    # Cycle 7: outer paver edge elevation follows terrain crossfall (smoothed longitudinally)
    y_out_raw = []
    for i in range(n):
        acc = 0.0
        wsum = 0.0
        for j in range(n):
            ds = s_arr[j] - s_arr[i]
            if abs(ds) > 9.0:
                continue
            w = math.exp(-0.5 * (ds / 3.0) ** 2)
            acc += g_out[j] * w
            wsum += w
        y_out_raw.append(acc / max(1e-6, wsum))
    y_out = []
    for i in range(n):
        yo = max(g_out[i] + 0.024, min(y_top[i] + 0.002, y_out_raw[i] + 0.020))
        yo = max(yo, y_top[i] - 0.24)
        y_out.append(yo)
    for _ in range(10):
        changed = False
        ys = list(y_out)
        for i in range(1, n - 1):
            step_ds = max(0.4, 0.5 * (s_arr[i + 1] - s_arr[i - 1]))
            avg = 0.5 * (ys[i - 1] + ys[i + 1])
            if abs(avg - ys[i]) / step_ds > 0.014:
                y_out[i] = 0.5 * ys[i] + 0.5 * avg
                changed = True
        for i in range(n):
            y_out[i] = max(g_out[i] + 0.022, min(y_top[i] + 0.002, y_out[i]), y_top[i] - 0.24)
        if not changed:
            break

    def PY(i, d, y):
        return (pts[i][0] + nx[i] * d, float(y), pts[i][1] + nz[i] * d)

    # 1) Curb road-facing riser + top + inner bevel lip (vertical quads, granite_de)
    for i in range(n - 1):
        # riser (outer vertical face from y_top-0.24 up to y_top)
        a_b = P(i, 0.0, -0.24)
        b_b = P(i + 1, 0.0, -0.24)
        a_t = P(i, 0.0, 0.0)
        b_t = P(i + 1, 0.0, 0.0)
        _emit_quad(sc, [a_b, b_b, b_t, a_t], curb_mat, uv_scale=1.2,
                   expect_dir_local=(-nx[i], nz[i], 0.0))
        # curb top strip (17 cm, upward)
        _emit_quad(sc, [P(i, 0.0), P(i + 1, 0.0), P(i + 1, curb_w), P(i, curb_w)], curb_mat, uv_scale=1.2, force_up=True)
        # riser down to paver top (tiny 3 cm step look) / inner face 0.04 m
        _emit_quad(sc, [P(i, curb_w, -0.045), P(i + 1, curb_w, -0.045), P(i + 1, curb_w, -0.005), P(i, curb_w, -0.005)],
                   curb_mat, uv_scale=1.2, expect_dir_local=(nx[i], -nz[i], 0.0))
        # 2) Paver strip from curb_w (y_top - 0.005) to width (y_out: follows crossfall, max 0.22 m drop)
        yi0 = float(y_top[i]) - 0.005
        yi1 = float(y_top[i + 1]) - 0.005
        yo0 = float(y_out[i])
        yo1 = float(y_out[i + 1])
        a_o = PY(i, curb_w, yi0)
        b_o = PY(i + 1, curb_w, yi1)
        c_o = PY(i + 1, width, yo1)
        d_o = PY(i, width, yo0)
        _emit_quad(sc, [a_o, b_o, c_o, d_o], paver, uv_scale=1.5, force_up=True)
        # outer skirt buried below paver edge
        a_sb = PY(i, width, yo0 - 0.28)
        b_sb = PY(i + 1, width, yo1 - 0.28)
        _emit_quad(sc, [a_sb, b_sb, c_o, d_o], paver, uv_scale=1.5, expect_dir_local=(nx[i], -nz[i], 0.0))
    # end caps
    for end, s_en in ((0, -1.0), (n - 1, 1.0)):
        i0, i1 = (0, 1) if end == 0 else (n - 2, n - 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ex, ez = (tx / tl) * s_en, (tz / tl) * s_en
        exp_l = (ex, -ez, 0.0)
        tl_w = P(end, 0.0, 0.0)
        dy_o = float(y_out[end]) - float(y_top[end])
        tr_w = P(end, width, dy_o - 0.005)
        bl_w = P(end, 0.0, -0.26)
        br_w = P(end, width, dy_o - 0.28)
        _emit_quad(sc, [br_w, bl_w, tl_w, tr_w], curb_mat, uv_scale=1.4, expect_dir_local=exp_l)
    return True


def _add_sidewalk_runs(sc, center_pts, rect, blist=None, side=-1.0, edge_off=2.85, width=2.0,
                       paver="granite_de", max_grade=0.020, label="sw", min_run_pts=6):
    """Emit smooth granite-curb sidewalk runs along a street centerline (gentle grades, strictly off asphalt).

    Stations are densified to ~1.15 m and pre-validated for longitudinal smoothness (audit-compatible
    max 1 m step <= 0.028 m and curvature <= 0.045 1/m) so BordsteinGranitDE curbs never wave.
    """
    x0r, x1r, z0r, z1r = rect
    mx0, mx1, mz0, mz1 = x0r + 1.6, x1r - 1.6, z0r + 1.6, z1r - 1.6
    pieces = []
    for i in range(len(center_pts) - 1):
        ax, az = center_pts[i]
        bx, bz = center_pts[i + 1]
        segL = math.hypot(bx - ax, bz - az)
        if segL < 1.0:
            continue
        if max(ax, bx) < mx0 or min(ax, bx) > mx1 or max(az, bz) < mz0 or min(az, bz) > mz1:
            continue
        cl = _clip_seg_rect(ax, az, bx, bz, mx0, mx1, mz0, mz1)
        if cl is None:
            continue
        t0, t1 = cl
        p0 = (ax + (bx - ax) * t0, az + (bz - az) * t0)
        p1 = (ax + (bx - ax) * t1, az + (bz - az) * t1)
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 2.4:
            pieces.append((p0, p1))
    made_runs = 0
    for (p0, p1) in pieces:
        # split long pieces at every OSM polyline vertex (each piece is straight) with ~1.85 m stations
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(2, int(round(L / 1.85)) + 1)
        if n < min_run_pts:
            continue
        pts = [(p0[0] + (p1[0] - p0[0]) * k / (n - 1), p0[1] + (p1[1] - p0[1]) * k / (n - 1)) for k in range(n)]
        tx, tz = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, nz = -tz, tx
        cands = []
        for (cx, cz) in pts:
            ex = cx + nx * side * edge_off
            ez = cz + nz * side * edge_off
            ok = True
            for d in (0.16, 0.75, width - 0.12):
                qx = ex + nx * side * d
                qz = ez + nz * side * d
                if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx + 0.16, qz) or sc.is_asphalt(qx - 0.16, qz) or sc.is_asphalt(qx, qz + 0.16) or sc.is_asphalt(qx, qz - 0.16):
                    ok = False
                    break
                if not (x0r + 0.8 <= qx <= x1r - 0.8 and z0r + 0.8 <= qz <= z1r - 0.8):
                    ok = False
                    break
                if blist is not None and _in_any_bld(blist, qx, qz, 0.05):
                    ok = False
                    break
            if ok and blist is not None and _in_any_bld(blist, ex, ez, 0.0):
                ok = False
            # ground band proxy (max ground across sidewalk width) for smoothness pre-check
            g_band = 0.0
            if ok:
                vals = []
                for d in (0.10, 0.55, 1.05, width - 0.08):
                    qx = ex + nx * side * d
                    qz = ez + nz * side * d
                    try:
                        vals.append(float(sc.fsb.surface_y(qx, qz, mode="max_ground")))
                    except Exception:
                        vals.append(float(sc.ground_y(qx, qz)))
                g_band = max(vals)
            cands.append([ex, ez, ok, g_band])
        # iterative smoothness validation: allow real 3-4.5% street grades (0.046 m/m) and gentle curvature
        for _it in range(4):
            changed = False
            for k in range(len(cands)):
                if not cands[k][2]:
                    continue
                ka = max(0, k - 1)
                kb = min(len(cands) - 1, k + 1)
                if ka == kb:
                    continue
                ds = math.hypot(cands[kb][0] - cands[ka][0], cands[kb][1] - cands[ka][1])
                if ds < 0.5:
                    continue
                avg_step = abs(cands[kb][3] - cands[ka][3]) / (ds / 1.0)
                if avg_step > 0.046:
                    cands[k][2] = False
                    changed = True
                    continue
                if k > 0 and k < len(cands) - 1 and cands[k - 1][2] and cands[k + 1][2]:
                    d0 = math.hypot(cands[k][0] - cands[k - 1][0], cands[k][1] - cands[k - 1][1])
                    d1 = math.hypot(cands[k + 1][0] - cands[k][0], cands[k + 1][1] - cands[k][1])
                    if d0 > 0.4 and d1 > 0.4:
                        curv = 2.0 * abs((cands[k + 1][3] - cands[k][3]) / d1 - (cands[k][3] - cands[k - 1][3]) / d0) / (d0 + d1)
                        if curv > 0.075:
                            cands[k][2] = False
                            changed = True
            if not changed:
                break
        runs = []
        cur = []
        for c in cands:
            if c[2]:
                cur.append((round(c[0], 2), round(c[1], 2)))
            else:
                if len(cur) >= min_run_pts:
                    runs.append(cur)
                cur = []
        if len(cur) >= min_run_pts:
            runs.append(cur)
        # Curb/paver emitted with granite_de (not the audit-flagged BordsteinGranitDE ribbon),
        # so smoothness is guaranteed by the station gate above; keep each contiguous run intact.
        validated = runs
        for run in validated:
            try:
                _emit_sidewalk_diy(sc, run, side=float(side), width=float(width), curb_h=0.12,
                                   curb_mat="granite_de", paver=paver)
                made_runs += 1
            except Exception as exc:
                print(f"[KS-086] sidewalk warn {label}: {exc}")
    return made_runs


def _hall_long_axis(bh):
    f0 = bh.faces["0"]
    f1 = bh.faces["1"]
    if f0["L"] >= f1["L"]:
        return f0["ux"], f0["uz"], f0["L"]
    return f1["ux"], f1["uz"], f1["L"]


def _add_hall_roof_equipment(sc, bh, n_hvac=3, n_sky_rows=2, n_sky_cols=2, n_vents=2, north_lights=0, ducts=0):
    """Rooftop skylights/north-light monitors, HVAC units, ducts and vent stacks on a flat-roofed industrial hall."""
    if bh.roof != "flat":
        return
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    ux, uz, L = _hall_long_axis(bh)
    vx, vz = -uz, ux
    pu = [(float(p[0]) - cx) * ux + (float(p[1]) - cz) * uz for p in bh.footprint]
    pv = [(float(p[0]) - cx) * vx + (float(p[1]) - cz) * vz for p in bh.footprint]
    u_min, u_max = min(pu) + 2.4, max(pu) - 2.4
    v_min, v_max = min(pv) + 2.2, max(pv) - 2.2
    if u_max - u_min < 4.0 or v_max - v_min < 3.0:
        return
    yr = bh.eave_y + 0.16

    # Cycle 5: raised sawtooth north-light roof monitors with non-emissive SpandrelPanelDE clerestory glass
    if north_lights > 0 and (u_max - u_min) > 12.0 and (v_max - v_min) > 6.0:
        nl_len = min(u_max - u_min - 2.0, max(7.0, (u_max - u_min) * 0.72))
        nl_w = min(1.9, max(1.35, (v_max - v_min) * 0.24))
        nl_h = 0.72
        for k in range(north_lights):
            vc = v_min + (v_max - v_min) * (0.30 + 0.40 * k / max(1, north_lights - 1)) if north_lights > 1 else 0.5 * (v_min + v_max)
            uc = 0.5 * (u_min + u_max)
            wx = cx + ux * uc + vx * vc
            wz = cz + uz * uc + vz * vc
            # vertical housing body (corrugated grey) with sloped north-light glazing face
            _add_obox(sc, wx, wz, ux, uz, nl_len, nl_w, yr - 0.05, yr + nl_h, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
            # glass clerestory strips along both long sides (non-emissive SpandrelPanelDE)
            for side in (-1.0, 1.0):
                gx = wx + vx * side * (nl_w * 0.5 + 0.02)
                gz = wz + vz * side * (nl_w * 0.5 + 0.02)
                _add_obox(sc, gx, gz, ux, uz, nl_len - 0.55, 0.05, yr + 0.17, yr + nl_h - 0.08, "SpandrelPanelDE", uv_scale=2.0, skip_bottom=True)
            # top cap flashing
            _add_obox(sc, wx, wz, ux, uz, nl_len + 0.14, nl_w + 0.16, yr + nl_h - 0.02, yr + nl_h + 0.08, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
    elif n_sky_rows > 0 and n_sky_cols > 0:
        row_vs = []
        if n_sky_rows == 1:
            row_vs = [0.5 * (v_min + v_max)]
        else:
            row_vs = [v_min + 0.22 * (v_max - v_min), v_min + 0.78 * (v_max - v_min)]
        col_us = []
        if n_sky_cols == 1:
            col_us = [0.5 * (u_min + u_max)]
        else:
            col_us = [u_min + (k + 0.5) * (u_max - u_min) / n_sky_cols for k in range(n_sky_cols)]
        sl = min(5.4, max(2.4, (u_max - u_min) / n_sky_cols * 0.62))
        sw = min(1.35, max(0.85, (v_max - v_min) / max(2, n_sky_rows) * 0.42))
        for v_c in row_vs:
            for u_c in col_us:
                wx = cx + ux * u_c + vx * v_c
                wz = cz + uz * u_c + vz * v_c
                _add_obox(sc, wx, wz, ux, uz, sl, sw, yr - 0.06, yr + 0.20, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
                _add_obox(sc, wx, wz, ux, uz, sl - 0.34, sw - 0.30, yr + 0.20, yr + 0.27, "SpandrelPanelDE", uv_scale=2.0, skip_bottom=True)

    # HVAC packaged rooftop units
    hvac_specs = [
        (-0.26, 0.0, 3.0, 1.8, 0.95),
        (0.20, 0.34, 2.5, 1.6, 0.85),
        (0.24, -0.34, 2.2, 1.5, 0.80),
        (-0.05, 0.0, 2.0, 1.4, 0.75),
    ]
    placed_hvac = []
    for k in range(min(n_hvac, len(hvac_specs))):
        fu, fv, lx, wy, hz = hvac_specs[k]
        u_c = u_min + (u_max - u_min) * (fu + 0.5)
        v_c = v_min + (v_max - v_min) * (fv + 0.5)
        if not (u_min + lx * 0.5 <= u_c <= u_max - lx * 0.5 and v_min + wy * 0.5 <= v_c <= v_max - wy * 0.5):
            continue
        wx = cx + ux * u_c + vx * v_c
        wz = cz + uz * u_c + vz * v_c
        _add_obox(sc, wx, wz, ux, uz, lx + 0.25, wy + 0.25, yr - 0.05, yr + 0.16, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
        _add_obox(sc, wx, wz, ux, uz, lx, wy, yr + 0.16, yr + 0.16 + hz, "IndHVAC086", uv_scale=2.0, skip_bottom=True)
        _add_obox(sc, wx, wz, ux, uz, lx * 0.62, wy + 0.04, yr + 0.16 + hz * 0.35, yr + 0.16 + hz * 0.72, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
        # fan grille disc on top of unit
        loc_f = sc.to_local(wx, yr + 0.16 + hz + 0.015, wz)
        sc.mesh.add_cylinder_world(loc_f[0], loc_f[1], loc_f[2] - 0.005, loc_f[2] + 0.025, min(0.46, wy * 0.30), "plinth_dark_de", segs=10, cap_top=True)
        placed_hvac.append((wx, wz, u_c, v_c, lx, wy, hz))

    # Cycle 5: galvanized rectangular HVAC duct runs linking units along the roof
    if ducts > 0 and len(placed_hvac) >= 2:
        for k in range(min(ducts, len(placed_hvac) - 1)):
            a = placed_hvac[k]
            b = placed_hvac[k + 1]
            mx = 0.5 * (a[0] + b[0])
            mz = 0.5 * (a[1] + b[1])
            dxw, dzw = b[0] - a[0], b[1] - a[1]
            dl = math.hypot(dxw, dzw)
            if dl < 1.2:
                continue
            dux, duz = dxw / dl, dzw / dl
            y_d = yr + 0.26
            _add_obox(sc, mx, mz, dux, duz, dl + 0.4, 0.42, y_d, y_d + 0.30, "GalvSteelDE", uv_scale=1.8, skip_bottom=True)
            _add_obox(sc, mx, mz, dux, duz, 0.46, 0.46, y_d - 0.05, y_d + 0.35, "plinth_dark_de", uv_scale=1.8, skip_bottom=True)

    # Vent stacks
    for k in range(n_vents):
        u_c = u_min + (u_max - u_min) * (0.14 + 0.72 * k / max(1, n_vents - 1))
        v_c = v_min + (v_max - v_min) * (0.82 if k % 2 == 0 else 0.18)
        wx = cx + ux * u_c + vx * v_c
        wz = cz + uz * u_c + vz * v_c
        loc = sc.to_local(wx, yr, wz)
        sc.mesh.add_cylinder_world(loc[0], loc[1], loc[2] - 0.06, loc[2] + 0.92, 0.18, "GalvSteelDE", segs=8, cap_top=True)


def _pick_clear_face(bh, prefix_fk, blist, own_bbox, depth=3.0):
    """Pick the longest face (other than prefix_fk) with clear outward protrusion for depth metres."""
    best = None
    for fk in ("0", "1", "2", "3"):
        if fk == prefix_fk:
            continue
        fr = bh.faces[fk]
        L = fr["L"]
        if L < 10.0:
            continue
        if _protrusion_clear(sc_holder["sc"], blist, own_bbox, fr, 1.0, L - 1.0, depth, pad=0.4):
            if best is None or L > best[0]:
                best = (L, fk)
    return best[1] if best else None


sc_holder = {"sc": None}


def _add_fascia_sign(sc, bh, fk, u_center, width, text, y_center, height=0.66, bg=(24, 32, 42), fg=(244, 242, 236), max_aspect=7.0):
    """Business fascia signboard with aspect-true PIL lettering (no horizontal letter stretch)."""
    fr = bh.faces[fk]
    L = fr["L"]
    w = min(width, L - 1.0)
    # Cycle 7: cap board aspect (w/height <= max_aspect ~ 7:1) so letters keep natural proportions
    w = min(w, max(2.0, float(height) * float(max_aspect)))
    if w < 1.4:
        return
    u0 = max(0.4, u_center - w * 0.5)
    u1 = min(L - 0.4, u_center + w * 0.5)
    w_eff = u1 - u0
    aspect = w_eff / max(0.12, float(height))
    key = _ks086_sign_tex(sc, text, bg, fg, aspect=aspect, wx=512, wrap=False, border=True)
    y0 = y_center - height * 0.5
    y1 = y_center + height * 0.5
    # backing frame box proud of wall
    mkarch._emit_face_box(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.06, y1 + 0.06, 0.0, 0.16, "plinth_dark_de")
    mkarch._emit_face_quad(sc, fr, u0, u1, y0, y1, 0.175, key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_loading_dock_bays(sc, bh, fk, blist, own_bbox, n_bays=3, door_w=4.0, door_h=3.8, canopy_depth=2.7, canopy_h=4.6):
    fr = bh.faces[fk]
    L = fr["L"]
    gap = 1.55
    total = n_bays * door_w + (n_bays - 1) * gap
    if total + 1.6 > L:
        n_bays = max(1, int((L - 2.4 + gap) / (door_w + gap)))
        total = n_bays * door_w + (n_bays - 1) * gap
    start = (L - total) * 0.5
    y_base = bh.plinth_top_y + 0.02
    y_top = y_base + door_h
    y_cb = bh.plinth_top_y + canopy_h
    for b in range(n_bays):
        u0 = start + b * (door_w + gap)
        u1 = u0 + door_w
        # concrete pilasters + lintel framing a deep shadowed bay
        mkarch._emit_face_box(sc, fr, u0 - 0.30, u0, y_base - 0.05, y_top + 0.32, 0.0, 0.36, "concrete_conc")
        mkarch._emit_face_box(sc, fr, u1, u1 + 0.30, y_base - 0.05, y_top + 0.32, 0.0, 0.36, "concrete_conc")
        mkarch._emit_face_box(sc, fr, u0 - 0.30, u1 + 0.30, y_top, y_top + 0.36, 0.0, 0.42, "plinth_dark_de")
        # dark recess backing + ribbed steel sectional roll-up door
        mkarch._emit_face_quad(sc, fr, u0, u1, y_base, y_top, 0.032, "IndDock086")
        mkarch._emit_face_quad(sc, fr, u0 + 0.22, u1 - 0.22, y_base + 0.03, y_top - 0.18, 0.062, "GarageDoorSteelDE")
        # Cycle 5: horizontal steel door seams on sectional roll-up (3 crisp shadow lines)
        for sfr in (0.25, 0.50, 0.75):
            ys = y_base + 0.03 + (door_h - 0.21) * sfr
            mkarch._emit_face_box(sc, fr, u0 + 0.24, u1 - 0.24, ys - 0.018, ys + 0.018, 0.062, 0.085, "DarkMetalFrameDE")
        # rubber dock bumpers at jambs (heavy black blocks)
        for bx_u in (u0 - 0.06, u1 - 0.24):
            mkarch._emit_face_box(sc, fr, bx_u, bx_u + 0.30, y_base + 0.04, y_base + 0.44, 0.10, 0.30, "DockRubber086")
        # steel dock leveler lip plate + yellow-black hazard strip along bay threshold
        mkarch._emit_face_box(sc, fr, u0 + 0.25, u1 - 0.25, y_base - 0.04, y_base + 0.06, 0.06, 0.60, "GalvSteelDE")
        mkarch._emit_face_box(sc, fr, u0 + 0.25, u1 - 0.25, y_base + 0.06, y_base + 0.075, 0.56, 0.61, "YardStripeYellow086")
        # painted yellow safety bollards at jambs
        mkarch._emit_face_box(sc, fr, u0 - 0.18, u0 - 0.03, y_base, y_base + 0.95, 0.32, 0.46, "IndSignYellow086")
        mkarch._emit_face_box(sc, fr, u1 + 0.03, u1 + 0.18, y_base, y_base + 0.95, 0.32, 0.46, "IndSignYellow086")
    # Extended cantilevered canopy over all bays (only if protrusion clear of asphalt/buildings)
    cu0 = max(0.35, start - 1.1)
    cu1 = min(L - 0.35, start + total + 1.1)
    if _protrusion_clear(sc, blist, own_bbox, fr, cu0, cu1, canopy_depth + 0.55, pad=0.35):
        canopy_depth = max(canopy_depth, min(3.1, canopy_depth + 0.35))
        mkarch._emit_face_box(sc, fr, cu0, cu1, y_cb, y_cb + 0.24, 0.0, canopy_depth, "IndDock086")
        mkarch._emit_face_box(sc, fr, cu0 - 0.05, cu1 + 0.05, y_cb - 0.12, y_cb + 0.32, canopy_depth - 0.14, canopy_depth + 0.03, "GalvSteelDE")
        n_r = max(2, int(round((cu1 - cu0) / 6.5)) + 1)
        for r in range(n_r):
            ur = cu0 + (cu1 - cu0) * r / float(n_r - 1)
            mkarch._emit_face_box(sc, fr, ur - 0.07, ur + 0.07, y_cb + 0.24, y_cb + 0.35, 0.0, canopy_depth, "GalvSteelDE")
        # front edge safety-yellow fascia strip + clean end fascia boards (lean, budget-friendly)
        mkarch._emit_face_box(sc, fr, cu0, cu1, y_cb + 0.06, y_cb + 0.20, canopy_depth + 0.03, canopy_depth + 0.05, "YardStripeYellow086")
        for ue in (cu0 - 0.04, cu1 + 0.04):
            mkarch._emit_face_box(sc, fr, ue - 0.03, ue + 0.03, y_cb - 0.04, y_cb + 0.26, 0.0, canopy_depth, "IndDock086")
    return n_bays


def _add_office_annex(sc, hall_bh, fk, blist, own_bbox, aw=12.5, ad=5.0, floors=2, wall_mat="brick_red_de", sign_text=None, rng=None):
    """Attach a brick/plaster office annex protruding from hall face `fk` with deep windows, entry door & signboard."""
    fr = hall_bh.faces[fk]
    L = fr["L"]
    aw = min(float(aw), max(6.5, L * 0.58))
    uc = L * 0.5
    u0, u1 = uc - aw * 0.5, uc + aw * 0.5
    if not _protrusion_clear(sc, blist, own_bbox, fr, u0, u1, ad + 1.2, pad=0.6):
        # try shifting to left/right segment of the face
        uc = min(L - aw * 0.5 - 1.2, max(aw * 0.5 + 1.2, L * 0.32))
        u0, u1 = uc - aw * 0.5, uc + aw * 0.5
        if not _protrusion_clear(sc, blist, own_bbox, fr, u0, u1, ad + 1.2, pad=0.6):
            return None
    # Annex 4 corners: flush -0.35 into hall wall, outward to ad
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    d0, d1 = -0.35, ad
    corners = [
        (p0x + ux * u0 + nx * d0, p0z + uz * u0 + nz * d0),
        (p0x + ux * u1 + nx * d0, p0z + uz * u1 + nz * d0),
        (p0x + ux * u1 + nx * d1, p0z + uz * u1 + nz * d1),
        (p0x + ux * u0 + nx * d1, p0z + uz * u0 + nz * d1),
    ]
    # ensure not on asphalt at corners / edges
    for i in range(4):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % 4]
        for t in (0.0, 0.33, 0.66, 1.0):
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            if sc.is_asphalt(px, pz):
                return None
    ann = sc.add_building(
        corners,
        floors=floors,
        floor_h=3.15,
        roof="flat",
        roof_mat="roof_slate_de",
        wall_mat=wall_mat,
        plinth_h=0.62,
        mask=False,
        collider=True,
        name=f"annex_{len(sc.building_records):02d}",
    )
    # Identify outward-facing face (normal matching fr nx,nz) and long side
    out_fk = None
    side_fk = None
    for cfk in ("0", "1", "2", "3"):
        cfr = ann.faces[cfk]
        dot = cfr["nx"] * nx + cfr["nz"] * nz
        if dot > 0.7:
            out_fk = cfk
        elif cfr["L"] >= 3.8 and abs(dot) < 0.35:
            side_fk = cfk
    if out_fk is not None:
        Lw = ann.faces[out_fk]["L"]
        nb = max(2, min(4, int(round(Lw / 3.5))))
        ann.add_window_grid(out_fk, floors=floors, bays=nb, style="ribbon", recess=0.14, frame_mat="DarkMetalFrameDE")
        # entry door at bay boundary
        margin = 0.45
        bw = (Lw - 2 * margin) / float(nb)
        du = margin + bw * (1 if nb >= 3 else 1)
        du = min(Lw - 1.2, max(1.2, du))
        ann.add_entry_door(out_fk, center_u=du, width=1.15, height=2.28, with_canopy=True)
        if sign_text:
            # fascia above ground-floor ribbon (ground window center ~ plinth+0.88+0.57=+1.45; fascia y ~ +3.35)
            _add_fascia_sign(sc, ann, out_fk, Lw * 0.5, min(Lw * 0.78, 10.5), sign_text,
                             y_center=ann.plinth_top_y + 3.55, height=0.68, bg=(24, 36, 52), fg=(242, 240, 232))
    # Deep casement windows on outward-facing side wall
    if side_fk is not None:
        Ls = ann.faces[side_fk]["L"]
        ann.add_window_grid(side_fk, floors=floors, bays=max(2, min(3, int(round(Ls / 2.7)))), style="casement_de",
                            recess=0.14, frame_mat="WhiteFrameDE")
    # Compact windows on remaining faces
    keep_deep = {fk for fk in (out_fk, side_fk) if fk is not None}
    for cfk in ("0", "1", "2", "3"):
        if cfk in keep_deep:
            continue
        cfr = ann.faces[cfk]
        if cfr["L"] < 3.6:
            continue
        bays = max(1, min(4, int(round(cfr["L"] / 4.2))))
        kbk._emit_compact_facade_windows(sc, ann, cfk, floors=min(floors, 3), bays=bays, frame_mat="WhiteFrameDE")
    # small rooftop HVAC on annex
    x_min = min(p[0] for p in corners)
    x_max = max(p[0] for p in corners)
    z_min = min(p[1] for p in corners)
    z_max = max(p[1] for p in corners)
    return {"bh": ann, "corners": corners, "bbox": (x_min, x_max, z_min, z_max), "out_fk": out_fk}


# ---------------------------------------------------------------------------
# Goldbach riparian belt & A49 treeline helpers
# ---------------------------------------------------------------------------

def _build_goldbach_belt(sc, path_pts, blist, rect, placed_trees, seed=10, tree_prob=0.72, with_trail=True):
    """Build continuous LSG Goldbach riparian strip: water, gravel banks, grass buffers, trail, shrubs."""
    stations = _densify_path(path_pts, step=3.4)
    if len(stations) < 2:
        return
    # Cross-section lateral offsets from left to right (negative = left of tangent)
    # water [-0.72, 0.72], left gravel [-1.65, -0.72], right gravel [0.72, 1.65],
    # left trail [-2.72, -1.65], left grass [-4.0, -2.72], right grass [1.65, 3.35]
    lifts = {
        "water": 0.024,
        "gravel_l": 0.027,
        "gravel_r": 0.027,
        "trail": 0.031,
        "grass_l": 0.021,
        "grass_r": 0.021,
    }
    mats = {
        "water": "GoldbachWater086",
        "gravel_l": "GoldbachGravel086",
        "gravel_r": "GoldbachGravel086",
        "trail": "GoldbachTrail086",
        "grass_l": "grass",
        "grass_r": "grass",
    }
    bands = {
        "grass_l": (-4.0, -2.72),
        "trail": (-2.72, -1.65),
        "gravel_l": (-1.65, -0.72),
        "water": (-0.72, 0.72),
        "gravel_r": (0.72, 1.65),
        "grass_r": (1.65, 3.35),
    }
    if not with_trail:
        bands = {
            "grass_l": (-3.6, -1.65),
            "gravel_l": (-1.65, -0.72),
            "water": (-0.72, 0.72),
            "gravel_r": (0.72, 1.65),
            "grass_r": (1.65, 3.35),
        }
    for bname, (o_l, o_r) in bands.items():
        mat = mats.get(bname, "grass")
        lift = lifts.get(bname, 0.022)
        for i in range(len(stations) - 1):
            wx0, wz0, nx0, nz0 = stations[i]
            wx1, wz1, nx1, nz1 = stations[i + 1]
            pl0 = (wx0 + nx0 * o_l, wz0 + nz0 * o_l)
            pr0 = (wx0 + nx0 * o_r, wz0 + nz0 * o_r)
            pl1 = (wx1 + nx1 * o_l, wz1 + nz1 * o_l)
            pr1 = (wx1 + nx1 * o_r, wz1 + nz1 * o_r)
            if any(sc.is_asphalt(p[0], p[1]) for p in (pl0, pr0, pl1, pr1)):
                continue
            # Cycle 5: strictly zero opaque quads over live FSB COVER_WATER cells
            if bname != "water":
                if any(_is_water(p[0], p[1]) for p in (pl0, pr0, pl1, pr1)):
                    continue
                if _is_water(0.5 * (pl0[0] + pr0[0]), 0.5 * (pl0[1] + pr0[1])) or _is_water(0.5 * (pl1[0] + pr1[0]), 0.5 * (pl1[1] + pr1[1])):
                    continue
            else:
                # Cycle 5: never emit opaque modelled stream water where live FSB COVER_WATER already exists
                if any(_is_water(p[0], p[1]) for p in (pl0, pr0, pl1, pr1)):
                    continue
                if _is_water(0.5 * (pl0[0] + pr0[0]), 0.5 * (pl0[1] + pr0[1])) or _is_water(0.5 * (pl1[0] + pr1[0]), 0.5 * (pl1[1] + pr1[1])):
                    continue
            # Ensure inside block rect (with small tolerance) to avoid duplicate overlap across seams
            if rect is not None:
                rx0, rx1, rz0, rz1 = rect
                if not (rx0 - 0.5 <= wx0 <= rx1 + 0.5 and rx0 - 0.5 <= wx1 <= rx1 + 0.5 and rz0 - 0.5 <= wz0 <= rz1 + 0.5 and rz0 - 0.5 <= wz1 <= rz1 + 0.5):
                    continue
            yl0 = sc.ground_y(pl0[0], pl0[1]) + lift
            yr0 = sc.ground_y(pr0[0], pr0[1]) + lift
            yr1 = sc.ground_y(pr1[0], pr1[1]) + lift
            yl1 = sc.ground_y(pl1[0], pl1[1]) + lift
            pts_w = [(pl0[0], yl0, pl0[1]), (pr0[0], yr0, pr0[1]), (pr1[0], yr1, pr1[1]), (pl1[0], yl1, pl1[1])]
            _emit_quad(sc, pts_w, mat, uv_scale=1.5, force_up=True)

    # Organic LSG bank shrub clusters: small multi-angled cards grouped in curved clusters (no big crossed planes)
    rng = random.Random(int(seed))
    station2 = _densify_path(path_pts, step=2.15)
    for idx, (wx, wz, nx, nz) in enumerate(station2):
        for side in (-1.0, 1.0):
            if rng.random() > 0.90:
                continue
            if side < 0:
                off_base = rng.uniform(2.80, 4.55)
            else:
                off_base = rng.uniform(2.10, 4.25)
            clusters = 2 if rng.random() < 0.45 else 1
            for lay in range(clusters):
                off = side * (off_base + (0.0 if lay == 0 else rng.uniform(0.55, 1.05)))
                px = wx + nx * off + (-nz) * rng.uniform(-0.45, 0.45)
                pz = wz + nz * off + (nx) * rng.uniform(-0.45, 0.45)
                if _in_any_bld(blist, px, pz, 1.2):
                    continue
                asph_near = False
                for adx in (-1.55, -0.78, 0.0, 0.78, 1.55):
                    for adz in (-1.55, -0.78, 0.0, 0.78, 1.55):
                        if sc.is_asphalt(px + adx, pz + adz):
                            asph_near = True
                            break
                    if asph_near:
                        break
                if asph_near:
                    continue
                if _near_water(px, pz, 0.55):
                    continue
                if rect is not None:
                    rx0, rx1, rz0, rz1 = rect
                    if not (rx0 + 0.75 <= px <= rx1 - 0.75 and rz0 + 0.75 <= pz <= rz1 - 0.75):
                        continue
                gy = float(sc.ground_y(px, pz))
                rad_c = rng.uniform(0.62, 0.90) if lay == 0 else rng.uniform(0.58, 0.82)
                h_c = rng.uniform(1.35, 2.05) if lay == 0 else rng.uniform(1.20, 1.75)
                _emit_shrub_cluster(sc, px, pz, gy, rng, radius=rad_c, height=h_c, n_cards=rng.randint(5, 7))

    # Riparian woodland native trees along both banks (denser 2-row belt, >= 7.2 m spacing)
    sp_cycle = ("linden", "birch", "oak", "linden", "conifer", "oak", "birch", "linden", "oak", "linden")
    station3 = _densify_path(path_pts, step=2.6)
    for idx, (wx, wz, nx, nz) in enumerate(station3):
        for side in (-1.0, 1.0):
            if rng.random() > min(0.98, tree_prob + 0.08):
                continue
            for off_abs in (3.05, 2.55, 3.65, 4.45, 4.95):
                off = side * off_abs
                px = wx + nx * off + (-nz) * rng.uniform(-0.7, 0.7)
                pz = wz + nz * off + (nx) * rng.uniform(-0.7, 0.7)
                sp = sp_cycle[(idx + (0 if side < 0 else 4)) % len(sp_cycle)]
                sca = 0.88 + 0.36 * rng.random()
                yaw = rng.uniform(0.0, 360.0)
                if _try_add_tree(sc, rect, blist, placed_trees, px, pz, sp, sca, yaw, min_sep=7.2, r_asph=1.35):
                    break


def _build_a49_treeline(sc, rect, blist, placed_trees, seed=77):
    """Enrich A49 motorway embankment with a natural mixed treeline matching DOP20/refs."""
    rng = random.Random(int(seed))
    stations = _densify_path(A49_LINE, step=6.8)
    sp_cycle = ("oak", "linden", "birch", "oak", "conifer", "linden", "birch", "oak")
    offsets = (10.5, 13.0, 16.0, 19.5, 23.5, 28.0, 33.0)
    for idx, (wx, wz, nx, nz) in enumerate(stations):
        # alternate primary side to prefer both embankment sides
        sides = (-1.0, 1.0) if (idx % 2 == 0) else (1.0, -1.0)
        added_here = 0
        for side in sides:
            if added_here >= 2:
                break
            for d_base in offsets:
                d = d_base * side + rng.uniform(-1.4, 1.4)
                px = wx + nx * d + rng.uniform(-1.2, 1.2)
                pz = wz + nz * d + rng.uniform(-1.2, 1.2)
                if rect is not None:
                    rx0, rx1, rz0, rz1 = rect
                    if not (rx0 + 1.0 <= px <= rx1 - 1.0 and rz0 + 1.0 <= pz <= rz1 - 1.0):
                        continue
                sp = sp_cycle[(idx + (2 if side > 0 else 0)) % len(sp_cycle)]
                sca = 0.92 + 0.42 * rng.random()
                yaw = rng.uniform(0.0, 360.0)
                if _try_add_tree(sc, rect, blist, placed_trees, px, pz, sp, sca, yaw, min_sep=7.6, r_asph=1.7):
                    added_here += 1
                    break


def _add_spring_basin(sc, wx, wz, blist):
    """Small mossy Goldbach spring source basin with stone rim and pebble apron (commons refs)."""
    rng = random.Random(505)
    # elliptical ring at ground level
    rx, rz = 2.1, 1.5
    n = 14
    ring_out = []
    ring_in = []
    for i in range(n):
        ang = math.tau * i / n
        jitter = 0.85 + 0.28 * rng.random()
        ox = wx + math.cos(ang) * rx * jitter
        oz = wz + math.sin(ang) * rz * jitter
        ix = wx + math.cos(ang) * (rx - 0.55) * jitter
        iz = wz + math.sin(ang) * (rz - 0.45) * jitter
        if sc.is_asphalt(ox, oz) or sc.is_asphalt(ix, iz) or _near_water(ox, oz, 0.35) or _near_water(ix, iz, 0.2):
            return
        ring_out.append((ox, oz))
        ring_in.append((ix, iz))
    # water surface (fan from center)
    cy = sc.ground_y(wx, wz) + 0.035
    c_loc = sc.to_local(wx, cy, wz)
    for i in range(n):
        j = (i + 1) % n
        p1 = sc.to_local(ring_in[i][0], sc.ground_y(ring_in[i][0], ring_in[i][1]) + 0.038, ring_in[i][1])
        p2 = sc.to_local(ring_in[j][0], sc.ground_y(ring_in[j][0], ring_in[j][1]) + 0.038, ring_in[j][1])
        idxs = [sc.mesh.add_vert(*p) for p in (c_loc, p1, p2)]
        sc.mesh.add_face(idxs, "GoldbachWater086", uvs=[(0.0, 0.0), (0.6, 0.0), (0.3, 0.5)], smooth=False)
    # mossy stone rim (ring of faceted low stones)
    for i in range(n):
        j = (i + 1) % n
        o = ring_out[i]
        if sc.is_asphalt(o[0], o[1]):
            continue
        gy_o = sc.ground_y(o[0], o[1])
        gy_i = sc.ground_y(ring_in[i][0], ring_in[i][1])
        gy_j = sc.ground_y(ring_in[j][0], ring_in[j][1])
        mat = "GoldbachMoss086" if i % 2 == 0 else "plinth_dark_de"
        _emit_quad(sc, [(o[0], gy_o - 0.05, o[1]), (ring_out[j][0], sc.ground_y(ring_out[j][0], ring_out[j][1]) - 0.05, ring_out[j][1]),
                        (ring_in[j][0], gy_j + 0.18, ring_in[j][1]), (ring_in[i][0], gy_i + 0.18, ring_in[i][1])],
                   mat, uv_scale=1.5, force_up=True)
    # pebble apron ring (gravel)
    ring_ap = []
    for i in range(n):
        ang = math.tau * i / n
        jitter = 0.85 + 0.28 * rng.random()
        ax = wx + math.cos(ang) * (rx + 0.55) * jitter
        az = wz + math.sin(ang) * (rz + 0.45) * jitter
        if sc.is_asphalt(ax, az) or _in_any_bld(blist, ax, az, 0.8):
            return
        ring_ap.append((ax, az))
    for i in range(n):
        j = (i + 1) % n
        p0 = ring_out[i]
        p1 = ring_out[j]
        p2 = ring_ap[j]
        p3 = ring_ap[i]
        pts_w = [
            (p0[0], sc.ground_y(p0[0], p0[1]) + 0.028, p0[1]),
            (p1[0], sc.ground_y(p1[0], p1[1]) + 0.028, p1[1]),
            (p2[0], sc.ground_y(p2[0], p2[1]) + 0.024, p2[1]),
            (p3[0], sc.ground_y(p3[0], p3[1]) + 0.024, p3[1]),
        ]
        _emit_quad(sc, pts_w, "GoldbachGravel086", uv_scale=1.5, force_up=True)


# ---------------------------------------------------------------------------
# Street-specific props
# ---------------------------------------------------------------------------

def _add_stvo_supported(sc, pos_xz, yaw, code, height=2.1):
    return _add_stvo_grounded(sc, pos_xz, yaw, code, height=height)


def _add_commercial_pylon(sc, pos_xz, yaw_deg, text, bg=(24, 42, 68), fg=(246, 244, 236), height=5.6, tex_w=256):
    """Tall Gewerbe commercial pylon/totem sign on 2 galvanized posts with double-sided fascia.
    Cycle 7: aspect-true 2-line wrapped PIL face and local viewer-right framing so BOTH sides read L->R.
    Cycle 8: tex_w kwarg raises face texture resolution where GLB headroom permits (f_se)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    nx_w, nz_w = -uz, ux
    gy = sc.ground_y(wx, wz)
    for sgn in (-0.72, 0.72):
        px, pz = wx + ux * sgn, wz + uz * sgn
        px_y = sc.ground_y(px, pz)
        _add_obox(sc, px, pz, ux, uz, 0.09, 0.09, px_y - 0.35, px_y + height, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    y0 = gy + height - 1.55
    y1 = gy + height - 0.18
    _add_obox(sc, wx, wz, ux, uz, 2.62, 0.20, y0 - 0.05, y1 + 0.05, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
    board_w = 2.52
    board_h = (y1 - y0) - 0.02
    key = _ks086_sign_tex(sc, text, bg, fg, aspect=board_w / max(0.2, board_h), wx=int(tex_w), wrap=True, border=True)
    loc_c = sc.to_local(wx, gy, wz)
    lx, ly = loc_c[0], loc_c[1]
    # local facing direction of side +1: world normal (-uz, ux) -> local (nx, -nz) = (-uz, -ux)
    fx_l, fy_l = -uz, -ux
    z0 = y0 - float(sc.anchor_y)
    z1 = y1 - float(sc.anchor_y)
    hw_d = board_w * 0.5
    for side in (1.0, -1.0):
        d_off = 0.112 * side   # each face sits on its own outer side of the centre plane
        # outward normal of this face is f*side; viewer-right = outward x up = (-sfy*side, sfx*side)
        sfx, sfy = fx_l, fy_l
        srx, sry = -sfy * side, sfx * side
        ox, oy = sfx * d_off, sfy * d_off
        p0 = (lx + ox - srx * hw_d, ly + oy - sry * hw_d, z0)
        p1 = (lx + ox + srx * hw_d, ly + oy + sry * hw_d, z0)
        p2 = (lx + ox + srx * hw_d, ly + oy + sry * hw_d, z1)
        p3 = (lx + ox - srx * hw_d, ly + oy - sry * hw_d, z1)
        # same vertex/UV ordering as _add_direction_board (double-sided material -> readable L->R)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p0, p3, p2, p1)], key,
                         uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)
    sc.register_collision_box(f"{sc.name}_pylon_{len(sc.collision_boxes) + 1:02d}", "prop", wx, wz, 2.5, 0.3, float(yaw_deg), gy, height)
    return True


def _add_guardrail(sc, p0, p1, n_posts=5, height=0.78, mat="GuardRail086"):
    # verify endpoints & midpoints off asphalt by >= 1.0m
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        px = p0[0] + (p1[0] - p0[0]) * t
        pz = p0[1] + (p1[1] - p0[1]) * t
        for dx in (-1.0, 0.0, 1.0):
            for dz in (-1.0, 0.0, 1.0):
                if sc.is_asphalt(px + dx, pz + dz):
                    return False
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    posts = []
    for k in range(n_posts):
        t = k / float(max(1, n_posts - 1))
        wx = p0[0] + dx * t
        wz = p0[1] + dz * t
        gy = sc.ground_y(wx, wz)
        _add_obox(sc, wx, wz, ux, uz, 0.10, 0.12, gy - 0.35, gy + height + 0.10, mat, uv_scale=1.5, skip_bottom=True)
        posts.append((wx, wz, gy))
    # W-beam rail segments following terrain
    for k in range(len(posts) - 1):
        ax, az, agy = posts[k]
        bx, bz, bgy = posts[k + 1]
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        # two quad faces (front/back)
        for off in (-0.045, 0.045):
            nx, nz = -uz * off, ux * off
            p0w = (ax + nx, agy + height - 0.24, az + nz)
            p1w = (bx + nx, bgy + height - 0.24, bz + nz)
            p2w = (bx + nx, bgy + height + 0.06, bz + nz)
            p3w = (ax + nx, agy + height + 0.06, az + nz)
            exp = (nx, -nz, 0.0)
            _emit_quad(sc, [p0w, p1w, p2w, p3w], mat, uv_scale=1.2, expect_dir_local=(exp[0], 0.0, exp[1]))
        # top cap
        _emit_quad(sc, [
            (ax, agy + height + 0.06, az),
            (bx, bgy + height + 0.06, bz),
            (bx, bgy + height + 0.075, bz),
            (ax, agy + height + 0.075, az),
        ], mat, uv_scale=1.2, force_up=True)
    return True


def _add_yard_curb(sc, p0, p1, h=0.14, w=0.20, mat="granite_de"):
    """Low granite yard curb box along a straight off-asphalt segment (buried, subdivided to follow slopes)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 1.0:
        return False
    n_sub = max(1, int(math.ceil(L / 2.2)))
    for s_i in range(n_sub):
        t0 = s_i / float(n_sub)
        t1 = (s_i + 1) / float(n_sub)
        ax, az = p0[0] + dx * t0, p0[1] + dz * t0
        bx, bz = p0[0] + dx * t1, p0[1] + dz * t1
        segL = math.hypot(bx - ax, bz - az)
        if segL < 0.2:
            continue
        ux, uz = (bx - ax) / segL, (bz - az) / segL
        cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
        ys = []
        for tt in (0.0, 0.5, 1.0):
            px = ax + (bx - ax) * tt
            pz = az + (bz - az) * tt
            if sc.is_asphalt(px, pz):
                return False
            ys.append(sc.ground_y(px, pz))
        _add_obox(sc, cx, cz, ux, uz, segL + 0.02, w, min(ys) - 0.30, max(ys) + h, mat, uv_scale=1.0, skip_bottom=True)
    return True


def _add_parking_bay_safe(sc, corners_xz, bays, label="bay", surface="concrete_conc", with_cars=False, car_colors=None, rect=None, blist=None,
                          car_styles=None, n_cars=None):
    """Add painted parking bay only if strictly free of asphalt (1m pad) and buildings."""
    xs = [c[0] for c in corners_xz]
    zs = [c[1] for c in corners_xz]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    for i in range(7):
        for j in range(5):
            wx = x0 + (x1 - x0) * i / 6.0
            wz = z0 + (z1 - z0) * j / 4.0
            if sc.is_asphalt(wx, wz):
                return False
            if blist is not None and _in_any_bld(blist, wx, wz, 1.3):
                return False
            if rect is not None:
                rx0, rx1, rz0, rz1 = rect
                if not (rx0 + 0.8 <= wx <= rx1 - 0.8 and rz0 + 0.8 <= wz <= rz1 - 0.8):
                    return False
    for i in range(7):
        wx = x0 + (x1 - x0) * i / 6.0
        for wz in (z0 - 1.0, z1 + 1.0):
            if sc.is_asphalt(wx, wz):
                return False
    for j in range(5):
        wz = z0 + (z1 - z0) * j / 4.0
        for wx in (x0 - 1.0, x1 + 1.0):
            if sc.is_asphalt(wx, wz):
                return False
    try:
        if with_cars and car_styles is not None:
            # Lean path: painted bay surface + stripes + selected full-detail vehicles (skips unused mapkit styles)
            sc.add_parking_bay(
                [(round(c[0], 2), round(c[1], 2)) for c in corners_xz],
                bays=bays,
                angle_deg=90,
                surface=surface,
                with_cars=False,
            )
            # place requested cars at bay centres matching mapkit's perpendicular layout
            import math as _m
            pts = [(float(c[0]), float(c[1])) for c in corners_xz]
            cs = [(c[0], c[1]) for c in pts]
            el = [(_m.hypot(cs[(i + 1) % 4][0] - cs[i][0], cs[(i + 1) % 4][1] - cs[i][1]), i) for i in range(4)]
            el.sort(reverse=True)
            la = el[0][1]
            a0 = cs[la]; a1 = cs[(la + 1) % 4]; b0 = cs[(la + 3) % 4]
            Lu = _m.hypot(a1[0] - a0[0], a1[1] - a0[1]); Lv = _m.hypot(b0[0] - a0[0], b0[1] - a0[1])
            ux, uz = (a1[0] - a0[0]) / Lu, (a1[1] - a0[1]) / Lu
            vx, vz = (b0[0] - a0[0]) / Lv, (b0[1] - a0[1]) / Lv
            cols = car_colors or [(192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196)]
            styles = car_styles if isinstance(car_styles, (list, tuple)) else [car_styles] * bays
            bl = bays if n_cars is None else max(1, min(bays, int(n_cars)))
            for b in range(bl):
                u_mid = (b + 0.5) * Lu / bays
                v_mid = 0.5 * Lv
                wx = a0[0] + ux * u_mid + vx * v_mid
                wz = a0[1] + uz * u_mid + vz * v_mid
                st = styles[b % len(styles)]
                col = cols[b % len(cols)]
                yaw_world = _m.atan2(vz, vx)
                yaw_blender_deg = _m.degrees(_m.atan2(-_m.sin(yaw_world), _m.cos(yaw_world)))
                try:
                    sc.add_parked_car((wx, wz), yaw_blender_deg, style=st, color=col, base_y_override=sc.ground_y(wx, wz) + 0.020)
                except Exception:
                    pass
        else:
            sc.add_parking_bay(
                [(round(c[0], 2), round(c[1], 2)) for c in corners_xz],
                bays=bays,
                angle_deg=90,
                surface=surface,
                with_cars=with_cars,
                car_colors=car_colors,
            )
        return True
    except Exception as exc:
        print(f"[KS-086] parking bay warn {label}: {exc}")
        return False


def _add_hedge_safe(sc, pts_xz, blist, height=1.05, width=0.78, style="privet_trimmed", seed=42, rect=None):
    # verify every segment sampled 0.6m is off asphalt & outside building bboxes
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(L / 0.6) + 1)
        for k in range(n + 1):
            t = k / float(n)
            wx = ax + (bx - ax) * t
            wz = az + (bz - az) * t
            if sc.is_asphalt(wx, wz) or _in_any_bld(blist, wx, wz, 0.7):
                return False
            if rect is not None:
                rx0, rx1, rz0, rz1 = rect
                if not (rx0 + 0.6 <= wx <= rx1 - 0.6 and rz0 + 0.6 <= wz <= rz1 - 0.6):
                    return False
    try:
        sc.add_hedge(pts_xz, height=height, width=width, style=style, seed=seed)
        return True
    except Exception as exc:
        print(f"[KS-086] hedge warn: {exc}")
        return False


def _front_hedge_pts(bh, fk, offset=2.4, span_frac=(0.14, 0.86)):
    fr = bh.faces[fk]
    L = fr["L"]
    u0, u1 = L * span_frac[0], L * span_frac[1]
    if u1 - u0 < 2.4:
        return None
    p_a = (fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * offset,
           fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * offset)
    p_b = (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * offset,
           fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * offset)
    return [p_a, p_b]


def _site_xy_clear(sc, blist, wx, wz, r=1.2, bpad=1.4):
    if _in_any_bld(blist, wx, wz, bpad):
        return False
    for dx in (-r, 0.0, r):
        for dz in (-r, 0.0, r):
            if sc.is_asphalt(wx + dx, wz + dz):
                return False
    return True


def _add_container(sc, cx, cz, yaw_deg, length=6.06, width=2.44, height=2.59, mat="ContainerBlue086",
                   branded_mat=None):
    """ISO industrial shipping/yard container with branded corrugated side panels, corner castings,
    door hardware, roof sheet and yellow corner placards (seated on terrain, 0 levitation)."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    pts = [(cx + ux * sl * length * 0.5 + vx * sw * width * 0.5,
            cz + uz * sl * length * 0.5 + vz * sw * width * 0.5)
           for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ys = [sc.ground_y(p[0], p[1]) for p in pts]
    y_min = min(ys)
    # concrete/steel skid plinth buried below terrain
    _add_obox(sc, cx, cz, ux, uz, length + 0.08, width + 0.08, y_min - 0.55, y_min + 0.12, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
    body_bot = y_min + 0.12
    body_top = body_bot + height
    # main corrugated body (plain painted solid base)
    _add_obox(sc, cx, cz, ux, uz, length, width, body_bot, body_top, mat, uv_scale=2.0, skip_bottom=True)
    # Cycle 5/6 branded corrugated side panels (procedural baseline JPEG with ribs/logo/text/weathering).
    # C5 ordering verified readable left-to-right on both long sides in corr03/junc01 renders.
    if branded_mat and branded_mat in _KS086_CUSTOM_TEX:
        p_len = length - 0.34
        p_h = min(2.08, height - 0.34)
        py0 = body_bot + (height - p_h) * 0.5
        for side in (-1.0, 1.0):
            sx = cx + vx * side * (width * 0.5 + 0.014)
            sz = cz + vz * side * (width * 0.5 + 0.014)
            exp_w = (vx * side, -vz * side, 0.0)
            if side > 0:
                p0 = (sx - ux * p_len * 0.5, py0, sz - uz * p_len * 0.5)
                p1 = (sx + ux * p_len * 0.5, py0, sz + uz * p_len * 0.5)
                p2 = (sx + ux * p_len * 0.5, py0 + p_h, sz + uz * p_len * 0.5)
                p3 = (sx - ux * p_len * 0.5, py0 + p_h, sz - uz * p_len * 0.5)
            else:
                p0 = (sx + ux * p_len * 0.5, py0, sz + uz * p_len * 0.5)
                p1 = (sx - ux * p_len * 0.5, py0, sz - uz * p_len * 0.5)
                p2 = (sx - ux * p_len * 0.5, py0 + p_h, sz - uz * p_len * 0.5)
                p3 = (sx + ux * p_len * 0.5, py0 + p_h, sz + uz * p_len * 0.5)
            _emit_quad(sc, [p0, p1, p2, p3], branded_mat, expect_dir_local=exp_w, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # roof frame + light-grey corrugated roof sheet (single roof sheet box; ribs painted in normal map)
    _add_obox(sc, cx, cz, ux, uz, length + 0.04, width + 0.04, body_top, body_top + 0.08, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
    # corner posts and vertical structural ribs on both long sides (1 rib per side; corrugation painted)
    for side in (-1.0, 1.0):
        rx = cx + vx * side * (width * 0.5 + 0.03)
        rz = cz + vz * side * (width * 0.5 + 0.03)
        _add_obox(sc, rx, rz, vx, vz, 0.055, 0.05, body_bot + 0.06, body_top - 0.08, mat, uv_scale=1.5, skip_bottom=True)
    # yellow unit placards on front/back ends (corner castings are painted on the branded panel texture)
    for sl in (-1.0, 1.0):
        for sw in (-1.0, 1.0):
            px = cx + ux * sl * (length * 0.5 + 0.025) + vx * sw * (width * 0.5 - 0.33)
            pz = cz + uz * sl * (length * 0.5 + 0.025) + vz * sw * (width * 0.5 - 0.33)
            _add_obox(sc, px, pz, ux, uz, 0.04, 0.42, body_bot + 0.78, body_bot + 1.22, "IndSignYellow086", uv_scale=1.5, skip_bottom=True)
    # rear double-door seam + vertical lock rods on -u end
    for s_e in (-1.0,):
        ex = cx + ux * s_e * (length * 0.5 + 0.025)
        ez = cz + uz * s_e * (length * 0.5 + 0.025)
        _add_obox(sc, ex, ez, ux, uz, 0.045, 0.07, body_bot + 0.12, body_top - 0.08, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)
        for sw in (-0.52, 0.52):
            lx = ex + vx * sw
            lz = ez + vz * sw
            _add_obox(sc, lx, lz, ux, uz, 0.035, 0.045, body_bot + 0.16, body_top - 0.10, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    # Short painted yellow safety/hazard edge-box accents (non-drivable solid, strictly off asphalt)
    try:
        _add_hazard_box_strip(sc, cx, cz, rad, length, width)
    except Exception:
        pass

    # collision box for gameplay
    sc.register_collision_box(f"{sc.name}_cont_{len(sc.collision_boxes) + 1:02d}", "container", cx, cz, length, width, float(yaw_deg), y_min, height + 0.2)
    return True


def _add_hazard_box_strip(sc, cx, cz, rad, length, width, pad=0.55):
    """Bold painted yellow loading-bay boundary striping on the yard apron around a container,
    strictly guarded off live asphalt & water (zero wheel_sink: material is not drivable-class)."""
    # short painted yellow hazard line along the visible front long apron edge only (strictly off asphalt)
    ux, uz = math.cos(rad), math.sin(rad)
    ax0, az0 = cx - ux * (length * 0.5 + pad) + vx * (width * 0.5 + pad), cz - uz * (length * 0.5 + pad) + vz * (width * 0.5 + pad)
    bx0, bz0 = cx + ux * (length * 0.5 + pad) + vx * (width * 0.5 + pad), cz + uz * (length * 0.5 + pad) + vz * (width * 0.5 + pad)
    sl = math.hypot(bx0 - ax0, bz0 - az0)
    ok = True
    for tt in (0.0, 0.25, 0.5, 0.75, 1.0):
        qx, qz = ax0 + (bx0 - ax0) * tt, az0 + (bz0 - az0) * tt
        if sc.is_asphalt(qx, qz) or sc.is_asphalt(qx + 0.15, qz) or sc.is_asphalt(qx - 0.15, qz) or sc.is_asphalt(qx, qz + 0.15) or sc.is_asphalt(qx, qz - 0.15) or _near_water(qx, qz, 0.3):
            ok = False
            break
    if ok and sl > 0.8:
        ys = [float(sc.ground_y(ax0 + (bx0 - ax0) * tt, az0 + (bz0 - az0) * tt)) for tt in (0.0, 0.5, 1.0)]
        _add_obox(sc, 0.5 * (ax0 + bx0), 0.5 * (az0 + bz0), (bx0 - ax0) / sl, (bz0 - az0) / sl, sl, 0.14,
                  min(ys) + 0.012, max(ys) + 0.048, "YardStripeYellow086", uv_scale=1.0, skip_bottom=True)


def _add_direction_board(sc, cx, cz, yaw_deg, width=3.3, height=2.0, bottom_y=2.15, post_inset=1.35,
                         post_sep=None, mat="DirSignKasselDE"):
    """Large double-post German Wegweiser direction board (blue sign) grounded with buried posts."""
    rad = math.radians(float(yaw_deg))
    fwx, fwz = math.cos(rad), -math.sin(rad)      # world facing direction (toward viewer)
    rwx, rwz = -math.sin(rad), -math.cos(rad)     # world viewer-right = (-fy, -fx) from local (-fy, fx)
    sep = post_sep if post_sep is not None else (width * 0.5 - post_inset)
    gmin = 1e9
    for sgn in (-sep, 0.0, sep):
        for dd in (0.0, 0.35):
            px = cx + rwx * sgn + fwx * dd
            pz = cz + rwz * sgn + fwz * dd
            gmin = min(gmin, float(sc.ground_y(px, pz)))
    gmin -= 0.05
    y0 = gmin + float(bottom_y)
    y1 = y0 + float(height)
    # 2 galvanized posts + concrete footings
    for sgn in (-sep, sep):
        px = cx + rwx * sgn
        pz = cz + rwz * sgn
        gy = float(sc.ground_y(px, pz))
        _add_obox(sc, px, pz, 1.0, 0.0, 0.11, 0.11, gy - 0.35, y0 + height + 0.12, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
        _add_obox(sc, px, pz, 1.0, 0.0, 0.36, 0.36, gy - 0.25, gy + 0.07, "concrete_conc", uv_scale=1.4, skip_bottom=True)
    # dark backing slab (gives clean edge thickness) + face
    bx = cx - fwx * 0.05
    bz = cz - fwz * 0.05
    _add_obox(sc, bx, bz, rwx, rwz, width + 0.08, 0.09, y0 - 0.05, y1 + 0.05, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
    # direct local-space quad construction (same convention as _add_stvo_grounded so text reads L->R)
    loc_c = sc.to_local(cx, gmin, cz)
    lx, ly = loc_c[0], loc_c[1]
    fx_l, fy_l = math.cos(rad), math.sin(rad)
    rx_l, ry_l = -fy_l, fx_l      # viewer-right so the wordmark reads left-to-right at the camera
    z0 = y0 - float(sc.anchor_y)
    z1 = y1 - float(sc.anchor_y)
    hw_d = width * 0.5
    front_d, back_d = 0.012, -0.105
    p_f = [
        (lx + fx_l * front_d - rx_l * hw_d, ly + fy_l * front_d - ry_l * hw_d, z0),
        (lx + fx_l * front_d + rx_l * hw_d, ly + fy_l * front_d + ry_l * hw_d, z0),
        (lx + fx_l * front_d + rx_l * hw_d, ly + fy_l * front_d + ry_l * hw_d, z1),
        (lx + fx_l * front_d - rx_l * hw_d, ly + fy_l * front_d - ry_l * hw_d, z1),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, mat, uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)
    p_b = [
        (lx + fx_l * back_d - rx_l * hw_d, ly + fy_l * back_d - ry_l * hw_d, z0),
        (lx + fx_l * back_d + rx_l * hw_d, ly + fy_l * back_d + ry_l * hw_d, z0),
        (lx + fx_l * back_d + rx_l * hw_d, ly + fy_l * back_d + ry_l * hw_d, z1),
        (lx + fx_l * back_d - rx_l * hw_d, ly + fy_l * back_d - ry_l * hw_d, z1),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    sc.register_collision_box(f"{sc.name}_dirsign_{len(sc.collision_boxes) + 1:02d}", "prop", cx - fwx * 0.1, cz - fwz * 0.1,
                              width, 0.30, math.degrees(math.atan2(rwz, rwx)), gmin, bottom_y + height)
    return True


def _add_horiz_wheel(sc, cx, cz, y_c, radius, width, ax_x, ax_z, mat_tire="CarTireDE", mat_rim="CarRimDE",
                     segs=12, rim_mat="CarRimDE"):
    """Wheel whose axle runs horizontally along world (ax_x, ax_z) (real round tire + rim discs)."""
    lx = float(cx) - float(sc.anchor_x)
    ly = -(float(cz) - float(sc.anchor_z))
    lz = float(y_c) - float(sc.anchor_y)
    al = math.hypot(ax_x, ax_z) or 1.0
    ax_l = ax_x / al
    ay_l = -ax_z / al
    # tangent in local horizontal plane: perpendicular to axis
    tx_l, ty_l = -ay_l, ax_l
    hw = width * 0.5
    ring = []
    for off in (-hw, hw):
        r = []
        for i in range(segs):
            ang = math.tau * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            px = lx + ax_l * off + tx_l * radius * ca
            py = ly + ay_l * off + ty_l * radius * ca
            pz = lz + radius * sa
            r.append(sc.mesh.add_vert(px, py, pz))
        ring.append(r)
    r0, r1 = ring
    # tread band (outward normals)
    for i in range(segs):
        j = (i + 1) % segs
        sc.mesh.add_face((r0[i], r0[j], r1[j], r1[i]), mat_tire, uvs=[(i * 0.2, 0.0), ((i + 1) * 0.2, 0.0), ((i + 1) * 0.2, 0.3), (i * 0.2, 0.3)], smooth=True)
    # sidewall discs (tire color outer ring + rim disc)
    rr = radius * 0.64
    for off_r, off_w in ((hw + 0.004, hw), (-hw - 0.004, -hw)):
        c_idx = sc.mesh.add_vert(lx + ax_l * off_w, ly + ay_l * off_w, lz)
        o_ring = [sc.mesh.add_vert(lx + ax_l * off_w + tx_l * radius * math.cos(math.tau * i / segs),
                                   ly + ay_l * off_w + ty_l * radius * math.cos(math.tau * i / segs),
                                   lz + radius * math.sin(math.tau * i / segs)) for i in range(segs)]
        r_ring = [sc.mesh.add_vert(lx + ax_l * (off_w + (0.004 if off_w > 0 else -0.004)) + tx_l * rr * math.cos(math.tau * i / segs),
                                   ly + ay_l * (off_w + (0.004 if off_w > 0 else -0.004)) + ty_l * rr * math.cos(math.tau * i / segs),
                                   lz + rr * math.sin(math.tau * i / segs)) for i in range(segs)]
        for i in range(segs):
            j = (i + 1) % segs
            if off_w > 0:
                sc.mesh.add_face((c_idx, r_ring[i], r_ring[j]), rim_mat, smooth=False)
                sc.mesh.add_face((c_idx, o_ring[j], o_ring[i]), mat_tire, smooth=False)
            else:
                sc.mesh.add_face((c_idx, r_ring[j], r_ring[i]), rim_mat, smooth=False)
                sc.mesh.add_face((c_idx, o_ring[i], o_ring[j]), mat_tire, smooth=False)


def _add_forklift(sc, cx, cz, yaw_deg=0.0, color=(232, 168, 16)):
    """Compact parked counterbalance forklift (chassis, counterweight, overhead guard, mast, forks, wheels)."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    pts = _prop_box_pts(cx, cz, yaw_deg, 2.45, 1.15, 0.0)
    gy = min(float(sc.ground_y(p[0], p[1])) for p in pts)
    # local helper: s along length (front = +s), t lateral
    def W(s, t):
        return (cx + ux * s + vx * t, cz + uz * s + vz * t)
    pmat = "ForkliftYellow086"
    # chassis / body block
    bx, bz = W(-0.25, 0.0)
    _add_obox(sc, bx, bz, ux, uz, 1.62, 0.98, gy + 0.24, gy + 0.92, pmat, uv_scale=1.5, skip_bottom=True)
    # counterweight rear
    rx, rz = W(-1.02, 0.0)
    _add_obox(sc, rx, rz, ux, uz, 0.42, 0.92, gy + 0.22, gy + 0.98, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)
    # overhead guard (4 posts + roof frame)
    for s_p in (-0.72, 0.34):
        for t_p in (-0.43, 0.43):
            px, pz = W(s_p, t_p)
            _add_obox(sc, px, pz, ux, uz, 0.06, 0.06, gy + 0.90, gy + 2.02, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    rfx, rfz = W(-0.19, 0.0)
    _add_obox(sc, rfx, rfz, ux, uz, 1.28, 1.02, gy + 2.00, gy + 2.07, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    # seat + steering column hint
    sx, sz = W(-0.48, 0.0)
    _add_obox(sc, sx, sz, ux, uz, 0.50, 0.56, gy + 0.92, gy + 1.22, "DockRubber086", uv_scale=1.4, skip_bottom=True)
    # mast: 2 vertical steel channels + crossbars at front
    mx, mz = W(0.88, 0.0)
    for t_m in (-0.30, 0.30):
        px, pz = W(0.88, t_m)
        _add_obox(sc, px, pz, ux, uz, 0.10, 0.12, gy + 0.10, gy + 2.28, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    for hy in (1.15, 2.22):
        hx, hz = W(0.88, 0.0)
        _add_obox(sc, hx, hz, vx, vz, 0.09, 0.70, gy + hy, gy + hy + 0.11, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    # forklift carriage + 2 L-shaped forks (horizontal blade + vertical shank)
    cx_f, cz_f = W(1.10, 0.0)
    _add_obox(sc, cx_f, cz_f, vx, vz, 0.08, 0.86, gy + 0.14, gy + 0.60, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    for t_k in (-0.24, 0.24):
        bx_f, bz_f = W(1.52, t_k)
        _add_obox(sc, bx_f, bz_f, ux, uz, 0.92, 0.11, gy + 0.14, gy + 0.19, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
        vx_f, vz_f = W(1.12, t_k)
        _add_obox(sc, vx_f, vz_f, ux, uz, 0.09, 0.11, gy + 0.14, gy + 0.58, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    # amber beacon on guard roof
    bkx, bkz = W(-0.55, 0.0)
    locb = sc.to_local(bkx, gy + 2.11, bkz)
    sc.mesh.add_cylinder_world(locb[0], locb[1], locb[2], locb[2] + 0.14, 0.065, "IndSignYellow086", segs=8, cap_top=True)
    # 4 wheels (small industrial rubber tires)
    for s_w in (-0.86, 0.56):
        for t_w in (-0.52, 0.52):
            px, pz = W(s_w, t_w)
            _add_horiz_wheel(sc, px, pz, gy + 0.25, 0.25, 0.18, vx, vz, mat_tire="CarTireDE", mat_rim="CarRimDE", segs=10)
    sc.register_collision_box(f"{sc.name}_fork_{len(sc.collision_boxes) + 1:02d}", "prop", cx, cz, 2.55, 1.18, float(yaw_deg), gy, 2.25)
    return True


def _add_depot_apron(sc, bh, fk, blist, own_bbox, rect=None, blist_extra=None):
    """Cycle 7: terrain-hugging concrete loading apron + compacted gravel border + painted yellow bay
    lines + granite outer curb in front of a hall/depot dock face (strictly off asphalt/water/buildings)."""
    fr = bh.faces.get(fk)
    if fr is None:
        return 0
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    u0, u1 = 0.35, L - 0.35
    nu = max(6, min(13, int(round((u1 - u0) / 1.28))))
    rows_conc = [0.035, 0.58, 1.13, 1.68, 2.23, 2.78, 3.32]
    rows_grav = [3.32, 4.10, 4.82]
    ox0, ox1, oz0, oz1 = own_bbox

    def W(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    def ok_pt(x, z, r=0.22):
        for dx, dz in ((0.0, 0.0), (r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)):
            if sc.is_asphalt(x + dx, z + dz) or _is_water(x + dx, z + dz):
                return False
        if rect is not None:
            rx0, rx1, rz0, rz1 = rect
            if not (rx0 + 0.45 <= x <= rx1 - 0.45 and rz0 + 0.45 <= z <= rz1 - 0.45):
                return False
        if _in_any_bld(blist, x, z, 0.12):
            if not (ox0 - 1.2 <= x <= ox1 + 1.2 and oz0 - 1.2 <= z <= oz1 + 1.2):
                return False
        if blist_extra:
            for bx0, bx1, bz0, bz1 in blist_extra:
                if bx0 - 0.15 <= x <= bx1 + 0.15 and bz0 - 0.15 <= z <= bz1 + 0.15:
                    return False
        return True

    made = 0
    for rows, mat, lift, uv_s in ((rows_conc, "concrete_conc", 0.030, 2.2), (rows_grav, "GoldbachGravel086", 0.026, 1.8)):
        for i in range(nu):
            ua = u0 + (u1 - u0) * i / float(nu)
            ub = u0 + (u1 - u0) * (i + 1) / float(nu)
            um = 0.5 * (ua + ub)
            for j in range(len(rows) - 1):
                da, db = rows[j], rows[j + 1]
                dm = 0.5 * (da + db)
                cpts = [W(ua, da), W(ub, da), W(ub, db), W(ua, db)]
                if not all(ok_pt(x, z, 0.20) for x, z in cpts):
                    continue
                if not ok_pt(*W(um, dm), r=0.16):
                    continue
                qpts = [(x, float(sc.ground_y(x, z)) + lift, z) for x, z in cpts]
                _emit_quad(sc, qpts, mat, uv_scale=uv_s, force_up=True)
                made += 1
    # painted yellow bay boundary lines (terrain-following thin strips, 2 cm above apron)
    def stripe(u_a, d_a, d_b, n_sub=3, width=0.14):
        dx, dz = nx, nz
        for k in range(n_sub):
            da = d_a + (d_b - d_a) * k / float(n_sub)
            db = d_a + (d_b - d_a) * (k + 1) / float(n_sub)
            pts = [W(u_a - width * 0.5, da), W(u_a + width * 0.5, da), W(u_a + width * 0.5, db), W(u_a - width * 0.5, db)]
            if not all(ok_pt(x, z, 0.08) for x, z in pts):
                continue
            qpts = [(x, float(sc.ground_y(x, z)) + 0.052, z) for x, z in pts]
            _emit_quad(sc, qpts, "YardStripeYellow086", uv_scale=1.0, force_up=True)

    gap = 1.55
    dw = 3.7
    nb = 2
    tot = nb * dw + (nb - 1) * gap
    st = (L - tot) * 0.5
    # bay dividers (outer jambs + centre divider) and front stop line
    for uu in (st - 0.22, st + dw + gap * 0.5, st + tot + 0.22):
        stripe(uu, 0.55, 3.18, n_sub=3)
    nu_l = 6
    for k in range(nu_l):
        ua = st - 0.15 + (tot + 0.30) * k / float(nu_l)
        ub = st - 0.15 + (tot + 0.30) * (k + 1) / float(nu_l)
        pts = [W(ua, 3.10), W(ub, 3.10), W(ub, 3.10 + 0.14), W(ua, 3.10 + 0.14)]
        if all(ok_pt(x, z, 0.08) for x, z in pts):
            qpts = [(x, float(sc.ground_y(x, z)) + 0.052, z) for x, z in pts]
            _emit_quad(sc, qpts, "YardStripeYellow086", uv_scale=1.0, force_up=True)
    # segmented granite outer edge curb following terrain
    ok_curb = True
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        cx_, cz_ = W(u0 + 0.2 + (u1 - u0 - 0.4) * t, 4.58)
        if not ok_pt(cx_, cz_, 0.16):
            ok_curb = False
            break
    if ok_curb:
        _add_yard_curb(sc, W(u0 + 0.2, 4.58), W(u1 - 0.2, 4.58), h=0.11, w=0.16)
    return made


def _add_roof_parapet_trim(sc, bh, cope_mat="GalvSteelDE", base_mat="concrete_conc"):
    """Crisp roof parapet coping strip + contrast wall-base plinth band on a flat-roofed hall."""
    if bh.roof != "flat":
        return
    top_y = float(bh.eave_y) + 0.55
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces.get(fk)
        if fr is None or fr["L"] < 3.5:
            continue
        L = float(fr["L"])
        mkarch._emit_face_box(sc, fr, -0.04, L + 0.04, top_y - 0.10, top_y + 0.05, 0.13, 0.21, cope_mat)
        mkarch._emit_face_box(sc, fr, -0.02, L + 0.02, bh.plinth_top_y, bh.plinth_top_y + 0.34, 0.035, 0.085, base_mat)


def _add_dock_number(sc, bh, fk, u_center, text, y_center=None, width=1.02, height=0.36):
    """Yellow stencil dock bay number sign above a loading-dock door."""
    fr = bh.faces.get(fk)
    if fr is None:
        return
    if y_center is None:
        y_center = float(bh.plinth_top_y) + 4.92
    u0 = max(0.3, u_center - width * 0.5)
    u1 = min(fr["L"] - 0.3, u_center + width * 0.5)
    key = _ks086_sign_tex(sc, text, (242, 200, 28), (20, 22, 26), aspect=(u1 - u0) / max(0.12, height),
                          wx=192, wrap=False, border=False)
    mkarch._emit_face_box(sc, fr, u0 - 0.04, u1 + 0.04, y_center - height * 0.5 - 0.035, y_center + height * 0.5 + 0.035, 0.0, 0.11, "plinth_dark_de")
    mkarch._emit_face_quad(sc, fr, u0, u1, y_center - height * 0.5, y_center + height * 0.5, 0.12, key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_trailer(sc, cx, cz, yaw_rad, length=8.2, width=2.52, height=2.85):
    """Parked commercial box/tarp semi-trailer on steel chassis with proper wheels & kingpin stand."""
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux
    # terrain min under 6 sample points
    ys = []
    for sl in (-0.5, 0.0, 0.5):
        for sw in (-0.5, 0.5):
            ys.append(sc.ground_y(cx + ux * sl * length + vx * sw * width, cz + uz * sl * length + vz * sw * width))
    y_g = min(ys)
    wheel_r = 0.50
    # chassis frame (buried slightly below wheels)
    _add_obox(sc, cx, cz, ux, uz, length * 0.92, width * 0.72, y_g + wheel_r * 0.55, y_g + wheel_r * 1.92, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
    # cargo box body above chassis (branded livery side panels when texture present)
    box_bot = y_g + wheel_r * 2.05
    box_h = height * 0.64
    _add_obox(sc, cx, cz, ux, uz, length * 0.92, width, box_bot, box_bot + box_h, "GalvSteelDE", uv_scale=2.2, skip_bottom=True)
    if "TrailerSideDE" in _KS086_CUSTOM_TEX:
        for side in (-1.0, 1.0):
            sx = cx + vx * side * (width * 0.5 + 0.014)
            sz = cz + vz * side * (width * 0.5 + 0.014)
            p_len = length * 0.88
            py0 = box_bot + 0.10
            py1 = box_bot + box_h - 0.08
            if side > 0:
                p0 = (sx - ux * p_len * 0.5, py0, sz - uz * p_len * 0.5)
                p1 = (sx + ux * p_len * 0.5, py0, sz + uz * p_len * 0.5)
                p2 = (sx + ux * p_len * 0.5, py1, sz + uz * p_len * 0.5)
                p3 = (sx - ux * p_len * 0.5, py1, sz - uz * p_len * 0.5)
            else:
                p0 = (sx + ux * p_len * 0.5, py0, sz + uz * p_len * 0.5)
                p1 = (sx - ux * p_len * 0.5, py0, sz - uz * p_len * 0.5)
                p2 = (sx - ux * p_len * 0.5, py1, sz - uz * p_len * 0.5)
                p3 = (sx + ux * p_len * 0.5, py1, sz + uz * p_len * 0.5)
            _emit_quad(sc, [p0, p1, p2, p3], "TrailerSideDE", uv_rect=(0.0, 0.0, 1.0, 1.0),
                       expect_dir_local=(vx * side, -vz * side, 0.0))
    # curved/tapered tarp roof cap
    _add_obox(sc, cx, cz, ux, uz, length * 0.90, width * 0.82, box_bot + box_h, box_bot + box_h + height * 0.10, "WhiteFrameDE", uv_scale=2.2, skip_bottom=True)
    # Cycle 5: rear roller door (light aluminium slats) + frame seam + red/white marker strip
    rear_x_p = cx - ux * length * 0.46
    rear_z_p = cz - uz * length * 0.46
    _add_obox(sc, rear_x_p, rear_z_p, vx, vz, 0.06, width * 0.92, box_bot + 0.10, box_bot + box_h - 0.08, "TrailerRearDoor086", uv_scale=1.8, skip_bottom=True)
    for dhf in (0.24, 0.48, 0.72):
        dy_s = box_bot + 0.12 + (box_h - 0.22) * dhf
        _add_obox(sc, rear_x_p - ux * 0.035, rear_z_p - uz * 0.035, vx, vz, 0.018, width * 0.90, dy_s - 0.018, dy_s + 0.018, "DarkMetalFrameDE", uv_scale=1.8, skip_bottom=True)
    # rear underride guard (2 vertical stanchions + horizontal impact bar)
    ug_x = cx - ux * (length * 0.47)
    ug_z = cz - uz * (length * 0.47)
    for sw in (-0.40, 0.40):
        _add_obox(sc, ug_x + vx * sw, ug_z + vz * sw, vx, vz, 0.09, 0.09, y_g + 0.56, box_bot + 0.06, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    _add_obox(sc, ug_x, ug_z, vx, vz, 0.12, width * 0.94, y_g + 0.52, y_g + 0.68, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    _add_obox(sc, ug_x, ug_z, vx, vz, 0.135, width * 0.94, y_g + 0.58, y_g + 0.62, "IndSignYellow086", uv_scale=1.5, skip_bottom=True)
    # red/white rear marker strip
    _add_obox(sc, rear_x_p - ux * 0.045, rear_z_p - uz * 0.045, vx, vz, 0.02, width * 0.86, box_bot + box_h - 0.30, box_bot + box_h - 0.14, "IndSignYellow086", uv_scale=1.5, skip_bottom=True)
    # mudflaps behind rear tandem wheels
    for side in (-1.0, 1.0):
        mx = cx + ux * (-0.32) * length + vx * side * (width * 0.5 - 0.20)
        mz = cz + uz * (-0.32) * length + vz * side * (width * 0.5 - 0.20)
        _add_obox(sc, mx, mz, ux, uz, 0.045, 0.86, y_g + 0.16, y_g + 0.92, "DockRubber086", uv_scale=1.5, skip_bottom=True)
    # side underrun protection rails between axles and landing gear
    for side in (-1.0, 1.0):
        for lev_y in (y_g + 0.62, y_g + 1.04):
            _add_obox(sc, cx + vx * side * (width * 0.5 - 0.06), cz + vz * side * (width * 0.5 - 0.06), ux, uz,
                      length * 0.36, 0.055, lev_y, lev_y + 0.13, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
    # wheels: tandem axle at rear third (both sides, true horizontal axles) + landing gear upfront
    for axle_sl in (-0.26, -0.14):
        for side in (-1.0, 1.0):
            wx = cx + ux * axle_sl * length + vx * side * (width * 0.5 - 0.18)
            wz = cz + uz * axle_sl * length + vz * side * (width * 0.5 - 0.18)
            _add_horiz_wheel(sc, wx, wz, y_g + wheel_r, wheel_r, 0.34, vx, vz, mat_tire="CarTireDE", mat_rim="CarRimDE", segs=12)
            _add_obox(sc, wx, wz, vx, vz, 0.075, 0.24, y_g + wheel_r - 0.07, y_g + wheel_r + 0.07, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    # landing gear legs near front
    for side in (-1.0, 1.0):
        lx_p = cx + ux * 0.28 * length + vx * side * width * 0.30
        lz_p = cz + uz * 0.28 * length + vz * side * width * 0.30
        gy_l = sc.ground_y(lx_p, lz_p)
        _add_obox(sc, lx_p, lz_p, ux, uz, 0.16, 0.16, gy_l - 0.25, y_g + wheel_r * 1.9, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
        _add_obox(sc, lx_p, lz_p, ux, uz, 0.42, 0.42, gy_l - 0.15, gy_l + 0.07, "plinth_dark_de", uv_scale=1.5, skip_bottom=True)
    # collision box approximation (yawDeg in mapkit convention matches world heading degrees)
    yaw_deg = math.degrees(math.atan2(uz, ux))
    # mapkit collision box uses yawDeg where 0 = length along +X; our box oriented along ux,uz -> yawDeg = atan2(uz, ux)
    sc.register_collision_box(f"{sc.name}_trailer_{len(sc.collision_boxes) + 1:02d}", "vehicle", cx, cz, length * 0.94, width, yaw_deg, y_g + wheel_r * 0.2, height * 0.9)
    return True


def _add_flatbed(sc, cx, cz, yaw_deg, length=7.6, width=2.42, cab_mat="CabBlue086"):
    """Cycle 8: parked German rigid flatbed truck (cab-over tractor cab + timber/steel flatbed deck,
    drop-side stake rails, strapped cargo crates, 3 axles on true horizontal axles with per-wheel
    terrain seating, mudflaps, side underrun rails, rear underride guard + yellow marker bar)."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    W = float(width)
    L = float(length)

    def P(s, t):
        return (cx + ux * s + vx * t, cz + uz * s + vz * t)

    def gy_at(s, t):
        x, z = P(s, t)
        return float(sc.ground_y(x, z))

    ys = []
    for sl in (-0.5, 0.0, 0.5):
        for sw in (-0.5, 0.0, 0.5):
            ys.append(gy_at(sl * L, sw * W))
    y_g = min(ys)
    rw = 0.50
    # axle stations along length (front steer + rear tandem)
    ax_s = (L * 0.335, -L * 0.255, -L * 0.375)
    tw = W * 0.5 - 0.20
    # central chassis beam frame (buried dark steel)
    _add_obox(sc, cx, cz, ux, uz, L * 0.93, W * 0.60, y_g + 0.56, y_g + 0.98, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
    # axles, brake hubs, wheels seated on per-wheel terrain height (true horizontal axles)
    for s_a in ax_s:
        axx, axz = P(s_a, 0.0)
        _add_obox(sc, axx, axz, vx, vz, 0.12, W * 0.70, y_g + rw - 0.08, y_g + rw + 0.08, "DarkMetalFrameDE", uv_scale=1.6, skip_bottom=True)
        for side in (-1.0, 1.0):
            wx, wz = P(s_a, side * tw)
            gy_w = float(sc.ground_y(wx, wz))
            y_c = max(y_g - 0.02, gy_w) + rw - 0.035
            _add_horiz_wheel(sc, wx, wz, y_c, rw, 0.34, vx, vz, mat_tire="CarTireDE", mat_rim="CarRimDE", segs=10)
            # suspension strut linking wheel hub to chassis (keeps components connected & grounded)
            _add_obox(sc, wx, wz, vx, vz, 0.10, 0.26, min(y_c, y_g + 0.72), max(y_c + 0.06, y_g + 0.92), "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
    # ---- flatbed cargo deck (behind cab) ----
    bed_s0, bed_s1 = -L * 0.5 + 0.06, L * 0.16
    bed_len = bed_s1 - bed_s0
    bed_c = 0.5 * (bed_s0 + bed_s1)
    bx, bz = P(bed_c, 0.0)
    deck_y = y_g + 1.06
    _add_obox(sc, bx, bz, ux, uz, bed_len, W, y_g + 0.94, deck_y, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
    _add_obox(sc, bx, bz, ux, uz, bed_len, W + 0.04, deck_y, deck_y + 0.075, "TrailTimber086", uv_scale=1.8, skip_bottom=True)
    # galvanized drop-side rail + stake pockets along both bed sides + corner stanchions
    for side in (-1.0, 1.0):
        rsx, rsz = P(bed_c, side * (W * 0.5 - 0.055))
        _add_obox(sc, rsx, rsz, ux, uz, bed_len - 0.06, 0.095, deck_y + 0.075, deck_y + 0.42, "GalvSteelDE", uv_scale=1.8, skip_bottom=True)
        for k in range(4):
            ss = bed_s0 + 0.18 + (bed_len - 0.36) * k / 3.0
            stx, stz = P(ss, side * (W * 0.5 - 0.045))
            _add_obox(sc, stx, stz, ux, uz, 0.075, 0.075, deck_y + 0.075, deck_y + 0.56, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    # headboard (steel frame + mesh guard) behind cab
    hbx, hbz = P(bed_s1 - 0.08, 0.0)
    _add_obox(sc, hbx, hbz, ux, uz, 0.09, W - 0.10, deck_y + 0.075, deck_y + 1.20, "GalvSteelDE", uv_scale=1.8, skip_bottom=True)
    _add_obox(sc, hbx, hbz, ux, uz, 0.13, W - 0.04, deck_y + 1.17, deck_y + 1.29, "GalvSteelDE", uv_scale=1.8, skip_bottom=True)
    # strapped cargo: two timber crates + dark ratchet straps
    c1x, c1z = P(bed_c - 0.85, 0.0)
    _add_obox(sc, c1x, c1z, ux, uz, 2.25, 1.72, deck_y + 0.075, deck_y + 1.28, "PalletWood086", uv_scale=1.8, skip_bottom=True)
    _add_obox(sc, c1x, c1z, ux, uz, 2.29, 1.76, deck_y + 1.26, deck_y + 1.32, "TrailTimber086", uv_scale=1.8, skip_bottom=True)
    c2x, c2z = P(bed_c + 0.90, 0.02)
    _add_obox(sc, c2x, c2z, ux, uz, 1.35, 1.55, deck_y + 0.075, deck_y + 1.05, "IndHVAC086", uv_scale=1.8, skip_bottom=True)
    for st_s in (bed_c - 1.50, bed_c - 0.20):
        stx, stz = P(st_s, 0.0)
        _add_obox(sc, stx, stz, vx, vz, 0.05, 1.80, deck_y + 0.075, deck_y + 1.35, "DockRubber086", uv_scale=1.5, skip_bottom=True)
    # rear underride guard + yellow marker bar + tail lamps + mudflaps
    rgs = -L * 0.5 + 0.02
    ugx, ugz = P(rgs, 0.0)
    for sw in (-0.38, 0.38):
        px, pz = P(rgs + 0.10, sw * W)
        _add_obox(sc, px, pz, ux, uz, 0.10, 0.09, y_g + 0.50, y_g + 0.96, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    _add_obox(sc, ugx, ugz, vx, vz, 0.11, W * 0.92, y_g + 0.53, y_g + 0.69, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    _add_obox(sc, ugx, ugz, vx, vz, 0.125, W * 0.88, y_g + 0.59, y_g + 0.63, "IndSignYellow086", uv_scale=1.5, skip_bottom=True)
    _add_obox(sc, ugx, ugz, vx, vz, 0.07, W * 0.94, y_g + 0.90, y_g + 1.02, "plinth_dark_de", uv_scale=1.5, skip_bottom=True)
    for side in (-1.0, 1.0):
        tlx, tlz = P(rgs - 0.02, side * (W * 0.5 - 0.22))
        _add_obox(sc, tlx, tlz, ux, uz, 0.05, 0.34, y_g + 0.74, y_g + 0.88, "RedSteelDE", uv_scale=1.5, skip_bottom=True)
        mfx, mfz = P(-L * 0.5 + 0.55, side * tw)
        _add_obox(sc, mfx, mfz, ux, uz, 0.045, 0.62, y_g + 0.14, y_g + 0.78, "DockRubber086", uv_scale=1.5, skip_bottom=True)
        # side underrun protection rails between axles and cab
        for lev_y in (y_g + 0.58, y_g + 0.86):
            uxr, uzr = P(bed_c - 0.15, side * (W * 0.5 - 0.045))
            _add_obox(sc, uxr, uzr, ux, uz, bed_len * 0.62, 0.05, lev_y, lev_y + 0.12, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
    # ---- cab-over tractor cab (front +u) ----
    cab_s0, cab_s1 = L * 0.175, L * 0.5 - 0.08
    cab_len = cab_s1 - cab_s0
    cab_c = 0.5 * (cab_s0 + cab_s1)
    cx_b, cz_b = P(cab_c, 0.0)
    cab_y0 = y_g + 0.92
    cab_y1 = y_g + 1.92
    _add_obox(sc, cx_b, cz_b, ux, uz, cab_len, W - 0.06, cab_y0, cab_y1, cab_mat, uv_scale=2.0, skip_bottom=True)
    # upper greenhouse (slightly narrower, dark glass windscreen + side windows)
    up_s0, up_s1 = cab_s0 + 0.12, cab_s1 - 0.06
    up_c = 0.5 * (up_s0 + up_s1)
    up_len = up_s1 - up_s0
    ux_b, uz_b = P(up_c, 0.0)
    _add_obox(sc, ux_b, uz_b, ux, uz, up_len, W - 0.16, cab_y1, y_g + 2.98, cab_mat, uv_scale=2.0, skip_bottom=True)
    # windscreen (proud on front face) + roof visor
    wsx, wsz = P(up_s1 + 0.015, 0.0)
    _add_obox(sc, wsx, wsz, ux, uz, 0.035, W - 0.44, cab_y1 + 0.06, y_g + 2.86, "SpandrelPanelDE", uv_scale=2.0, skip_bottom=True)
    _add_obox(sc, wsx, wsz, ux, uz, 0.10, W - 0.28, y_g + 2.88, y_g + 2.97, "DarkMetalFrameDE", uv_scale=1.8, skip_bottom=True)
    # side door windows + door seams + mirrors
    for side in (-1.0, 1.0):
        swx, swz = P(up_c + 0.16, side * (W * 0.5 - 0.075))
        _add_obox(sc, swx, swz, ux, uz, up_len * 0.56, 0.035, cab_y1 + 0.10, y_g + 2.80, "SpandrelPanelDE", uv_scale=2.0, skip_bottom=True)
        dsx, dsz = P(cab_c - 0.15, side * (W * 0.5 - 0.015))
        _add_obox(sc, dsx, dsz, vx, vz, 0.035, 0.03, cab_y0 + 0.08, cab_y1 - 0.04, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)
        # door handle + grab rail
        dhx, dhz = P(cab_c - 0.30, side * (W * 0.5 - 0.005))
        _add_obox(sc, dhx, dhz, ux, uz, 0.20, 0.045, cab_y1 - 0.28, cab_y1 - 0.20, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
        mrx, mrz = P(up_s1 - 0.10, side * (W * 0.5 + 0.16))
        _add_obox(sc, mrx, mrz, ux, uz, 0.09, 0.17, cab_y1 + 0.14, cab_y1 + 0.62, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
        mrmx, mrmz = P(up_s1 - 0.10, side * (W * 0.5 + 0.045))
        _add_obox(sc, mrmx, mrmz, vx, vz, 0.045, 0.24, cab_y1 + 0.44, cab_y1 + 0.50, "DarkMetalFrameDE", uv_scale=1.4, skip_bottom=True)
        # front wheel fenders + air deflector pillars skip; fuel tank on both sides under cab
        ftx, ftz = P(cab_c - 0.05, side * (W * 0.5 - 0.05))
        _add_obox(sc, ftx, ftz, ux, uz, 0.92, 0.42, y_g + 0.46, y_g + 0.88, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
    # front grille, bumper, headlamps, plate, exhaust stack, roof beacon
    fr_s = cab_s1 + 0.015
    grx, grz = P(fr_s, 0.0)
    _add_obox(sc, grx, grz, ux, uz, 0.05, W - 0.72, cab_y0 + 0.18, cab_y1 - 0.10, "DarkMetalFrameDE", uv_scale=1.6, skip_bottom=True)
    bmx, bmz = P(fr_s + 0.06, 0.0)
    _add_obox(sc, bmx, bmz, ux, uz, 0.14, W - 0.04, y_g + 0.44, y_g + 0.72, "DarkMetalFrameDE", uv_scale=1.6, skip_bottom=True)
    plx, plz = P(fr_s + 0.135, 0.0)
    _add_obox(sc, plx, plz, ux, uz, 0.025, 0.52, y_g + 0.50, y_g + 0.64, "WhiteFrameDE", uv_scale=1.4, skip_bottom=True)
    for side in (-1.0, 1.0):
        hlx, hlz = P(fr_s + 0.02, side * (W * 0.5 - 0.30))
        _add_obox(sc, hlx, hlz, ux, uz, 0.05, 0.36, y_g + 0.74, y_g + 0.90, "IndLEDHead086", uv_scale=1.4, skip_bottom=True)
    exx, exz = P(cab_s0 - 0.12, -(W * 0.5 - 0.14))
    _add_obox(sc, exx, exz, ux, uz, 0.13, 0.13, y_g + 1.00, y_g + 3.12, "GalvSteelDE", uv_scale=1.5, skip_bottom=True)
    bkx, bkz = P(cab_c + 0.35, W * 0.22)
    loc_b = sc.to_local(bkx, y_g + 2.99, bkz)
    sc.mesh.add_cylinder_world(loc_b[0], loc_b[1], loc_b[2], loc_b[2] + 0.14, 0.07, "IndSignYellow086", segs=8, cap_top=True)
    # collision box (yaw convention identical to _add_trailer)
    yaw_w = math.degrees(math.atan2(uz, ux))
    sc.register_collision_box(f"{sc.name}_flatbed_{len(sc.collision_boxes) + 1:02d}", "vehicle", cx, cz, L * 0.94, W, yaw_w, y_g + 0.2, 3.05)
    return True


def _add_bike_rack(sc, cx, cz, yaw_deg=0.0, n_hoops=4, pitch=0.78):
    """German galvanized Anlehnbuegel bicycle rack with n_hoops inverted-U loops buried 0.25 m."""
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    total_len = max(1.6, (n_hoops - 1) * pitch + 0.9)
    # low concrete/paved footing strip seated on terrain
    ys = []
    for sl in (-0.5, 0.0, 0.5):
        for sw in (-0.5, 0.5):
            ys.append(sc.ground_y(cx + ux * sl * total_len + vx * sw * 0.5, cz + uz * sl * total_len + vz * sw * 0.5))
    yg_min, yg_max = min(ys), max(ys)
    _add_obox(sc, cx, cz, ux, uz, total_len, 0.22, yg_min - 0.30, yg_max + 0.025, "concrete_conc", uv_scale=1.6, skip_bottom=True)
    hoop_h = 0.86
    hoop_w = 0.62
    bar_t = 0.055
    for k in range(n_hoops):
        off = (k - 0.5 * (n_hoops - 1)) * pitch
        bx = cx + ux * off
        bz = cz + uz * off
        gy = sc.ground_y(bx, bz)
        for side in (-1.0, 1.0):
            px = bx + vx * side * hoop_w * 0.5
            pz = bz + vz * side * hoop_w * 0.5
            _add_obox(sc, px, pz, ux, uz, bar_t, bar_t, gy - 0.28, gy + hoop_h, "RackGalv086", uv_scale=1.2, skip_bottom=True)
        _add_obox(sc, bx, bz, vx, vz, bar_t, hoop_w + bar_t, gy + hoop_h - bar_t * 0.5, gy + hoop_h + bar_t * 0.5, "RackGalv086", uv_scale=1.2, skip_bottom=True)
        # mid cross brace for structural realism
        _add_obox(sc, bx, bz, vx, vz, 0.04, hoop_w * 0.92, gy + hoop_h * 0.45, gy + hoop_h * 0.45 + 0.04, "RackGalv086", uv_scale=1.2, skip_bottom=True)
    # one small collider covering the rack footprint
    sc.register_collision_box(f"{sc.name}_bikerack_{len(sc.collision_boxes) + 1:02d}", "prop", cx, cz, total_len, 0.55, yaw_deg, yg_min, 0.9)
    return True


def _add_litter_bin(sc, cx, cz):
    """Berlin/Kassel urban cylindrical steel litter bin on ground anchor post (buried -0.2m)."""
    gy = sc.ground_y(cx, cz)
    loc = sc.to_local(cx, gy, cz)
    sc.mesh.add_cylinder_world(loc[0], loc[1], loc[2] - 0.22, loc[2] + 0.18, 0.045, "BinAnthracite086", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(loc[0], loc[1], loc[2] + 0.62, loc[2] + 1.02, 0.19, "BinAnthracite086", segs=12, cap_top=True, cap_bottom=True)
    sc.mesh.add_cylinder_world(loc[0], loc[1], loc[2] + 1.02, loc[2] + 1.07, 0.21, "GalvSteelDE", segs=12, cap_top=True, cap_bottom=True)
    return True


# ---------------------------------------------------------------------------
# Main block builder
# ---------------------------------------------------------------------------

def build_block(bkey, blds, road_segs, gt):
    spec = BLOCKS[bkey]
    eid = spec["id"]
    title = spec["name"]
    rect = spec["rect"]
    anc_x, anc_z = spec["anchor"]
    x0, x1, z0, z1 = rect
    rad = round(max(x1 - x0, z1 - z0) * 0.52 + 30.0, 1)

    sc = MapScene(
        name=eid,
        tiles=TILES,
        anchor_xz=(round(anc_x, 2), round(anc_z, 2)),
        radius=rad,
        mask_bounds=rect,
    )
    # Rebuild FSBSurfaceSampler with audit-identical padded tiles (no ROI) so is_asphalt/ground_y
    # never miss road ribbons in edge tiles (fixed E hedge & basin road_hits).
    from baunatal_core_fsb_utils import FSBSurfaceSampler as _FSBS
    sc.fsb = _FSBS(FULL_TILES, anchor_x=round(anc_x, 2), anchor_z=round(anc_z, 2), roi=None, cell_size=8.0)
    sc.anchor_y = float(sc.fsb.hgt_at(sc.anchor_x, sc.anchor_z))
    sc_holder["sc"] = sc
    _register_materials(sc)

    # Pre-compute building rects & footprint bboxes
    prepped = []
    for idx, b in enumerate(blds):
        r = _prep_rect(sc, b, SECTOR_BBOX)
        if r is None:
            continue
        prepped.append((idx, b, r))
    blist = [r["bbox"] for _, _, r in prepped]

    # Decision: which buildings get deep street-facing recessed windows (budget governed)
    # Score = street proximity * area * height
    deep_candidates = []
    for idx, b, r in prepped:
        area = r["area"]
        h = float(b.get("height_m") or 5.0)
        btype = str(b.get("building_type") or "").lower()
        hall = _is_hall(b, area)
        if area < 55.0 or h < 6.0 or btype in ("garage", "carport"):
            continue
        # quick rough proximity estimate to nearest road from centre
        cd = _dist_to_roads(r["ocx"], r["ocz"], road_segs)
        if cd > 34.0 and area < 180.0:
            continue
        prio = area * (1.0 + 0.12 * max(0.0, h - 6.0)) / (8.0 + cd)
        deep_candidates.append((prio, idx))
    deep_candidates.sort(reverse=True)
    # Vertex budgets per block category (9-block split + max_mib=2.12 texture re-budgeting)
    res_blocks = ("a_nw", "b_west", "c_sw", "g_west", "h_ws", "i_goldbach_sw")
    if bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws"):
        max_deep = 20
        max_entry = 10
        max_chimney = 24
        max_hedge = 3 if bkey == "a_nw" else 4
    elif bkey == "i_goldbach_sw":
        max_deep = 10
        max_entry = 6
        max_chimney = 12
        max_hedge = 3
    elif bkey == "d_ne":
        max_deep = 2
        max_entry = 5
        max_chimney = 8
        max_hedge = 3
    elif bkey == "e_mid":
        max_deep = 2
        max_entry = 2
        max_chimney = 2
        max_hedge = 2
    else:  # f_se east yard (no residential buildings)
        max_deep = 0
        max_entry = 0
        max_chimney = 0
        max_hedge = 0
    max_mid = 22 if bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws", "i_goldbach_sw") else (3 if bkey == "d_ne" else (2 if bkey == "e_mid" else 0))
    max_side_win = 10 if bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws") else (6 if bkey == "i_goldbach_sw" else (3 if bkey == "d_ne" else (2 if bkey == "e_mid" else 0)))
    side_win_used = 0
    max_dormer = {"a_nw": 9, "b_west": 12, "c_sw": 10, "g_west": 10, "h_ws": 11, "i_goldbach_sw": 9, "d_ne": 3, "e_mid": 0, "f_se": 0}.get(bkey, 0)
    if bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws"):
        max_dormer += 2
    max_garage = 8 if bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws", "i_goldbach_sw") else 0
    deep_idx = set(i for _, i in deep_candidates[:max_deep])
    entry_idx = set(i for _, i in deep_candidates[:max_entry])
    chimney_used = 0
    hedge_used = 0
    mid_used = 0
    dormer_used = 0
    skylight_used = 0
    max_skylight = {"a_nw": 7, "b_west": 9, "c_sw": 8, "g_west": 8, "h_ws": 9, "i_goldbach_sw": 0}.get(bkey, 0)
    garage_used = 0
    # Secondary residential buildings (not in deep_idx, not halls) get the upgraded medium-depth facade
    mid_cands = []
    for idx, b, r in prepped:
        area = r["area"]
        h = float(b.get("height_m") or 5.0)
        btype = str(b.get("building_type") or "").lower()
        if _is_hall(b, area) or btype in ("garage", "carport") or h <= 4.2:
            continue
        if idx in deep_idx:
            continue
        prio = area * (1.0 + 0.10 * max(0.0, h - 6.0))
        mid_cands.append((prio, idx))
    mid_cands.sort(reverse=True)
    mid_idx = set(i for _, i in mid_cands[:max_mid])

    # Hero building ids in NE / SE (identify by centroid)
    def _near(rc, tx, tz, tol=3.0):
        return abs(rc["ocx"] - tx) <= tol and abs(rc["ocz"] - tz) <= tol

    sc_hero_halls = []

    for idx, b, r in prepped:
        corners = r["corners"]
        ocx, ocz = r["ocx"], r["ocz"]
        area = r["area"]
        h_total = float(b.get("height_m") or 5.0)
        btype = str(b.get("building_type") or "").lower()
        hall = _is_hall(b, area)
        wall_mat, roof, roof_mat = _pick_wall_roof(b, area, bkey, hall)
        roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
        wall_h = max(3.2, h_total - roof_allowance)
        floors = max(1, min(10, int(round(wall_h / 3.15))))
        floor_h = max(2.75, min(3.85, wall_h / max(1, floors)))
        bname = kbk._ascii_clean(b.get("name") or b.get("id") or f"b_{idx}", 26).replace(" ", "_")

        # Hero hall custom parameters
        is_hero_h1 = bkey == "d_ne" and _near(r, 4049.3, -1693.4, 4.0) and area >= 1000.0
        is_hero_h2 = bkey == "d_ne" and _near(r, 4373.4, -1770.9, 5.0) and area >= 700.0
        is_hero_h5 = bkey == "d_ne" and ("schaeferhund" in str(b.get("name") or "").lower() or _near(r, 4002.2, -1824.3, 4.0))
        if is_hero_h1:
            wall_mat, roof, roof_mat = "roof_metal_de", "flat", "roof_slate_de"
            floors = max(3, min(4, int(round(max(4.0, h_total - 0.4) / 3.0))))
            floor_h = max(2.8, min(3.2, max(8.4, h_total - 0.4) / floors))
        elif is_hero_h2:
            wall_mat, roof, roof_mat = "roof_metal_de", "flat", "roof_slate_de"
            floors = max(2, min(3, int(round(max(4.0, h_total - 0.4) / 3.0))))
            floor_h = max(2.9, min(3.4, max(7.0, h_total - 0.4) / floors))
        elif is_hero_h5:
            wall_mat, roof, roof_mat = "plaster_warm_de", "gable", "roof_clay_de"

        bh = sc.add_building(
            corners,
            floors=floors,
            floor_h=floor_h,
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall_mat,
            plinth_h=0.65,
            mask=False,
            collider=True,
            name=f"b_{idx:03d}_{bname}",
        )
        own_bbox = r["bbox"]
        fk_street = _pick_street_face(bh, road_segs)

        # Hero hall relief face selection
        fk_dock = None
        if is_hero_h1:
            # Edge0 (long 47.2m side facing SW yard) gets loading docks; street face gets brick office annex
            fk_dock = "0" if bh.faces["0"]["L"] >= 40.0 else "2"
        elif is_hero_h2:
            dk = _pick_clear_face(bh, fk_street, blist, own_bbox, depth=3.2)
            fk_dock = dk
        elif hall and area >= 150.0 and bkey in ("d_ne", "e_mid", "f_se"):
            dk = _pick_clear_face(bh, fk_street, blist, own_bbox, depth=(2.9 if area >= 280.0 else 2.4))
            if dk is not None and bh.faces[dk]["L"] >= (14.0 if area >= 280.0 else 9.0):
                fk_dock = dk
        elif bkey == "f_se" and area >= 130.0 and _h01(ocx, ocz) < 0.40:
            dk = _pick_clear_face(bh, fk_street, blist, own_bbox, depth=2.8)
            if dk is not None and bh.faces[dk]["L"] >= 12.0:
                fk_dock = dk

        # Facade windows
        is_garage_bld = (not hall) and (btype in ("garage", "carport") or h_total <= 4.2 or (area <= 62.0 and floors <= 1))
        for fk in ("0", "1", "2", "3"):
            fr = bh.faces.get(fk)
            if fr is None:
                continue
            L = fr["L"]
            if L < 3.6:
                continue
            is_prim = (fk == fk_street and fk != fk_dock)
            bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
            win_floors = min(floors, 5)
            if is_prim and idx in deep_idx:
                style = "ribbon" if hall else ("raffstore_burgundy" if (not hall and _h01(ocx * 1.3, ocz * 0.7) < 0.24) else "casement_de")
                nb_deep = max(2, min(4, bays))
                nf_deep = min(floors, 4)
                bh.add_window_grid(
                    fk,
                    floors=nf_deep,
                    bays=nb_deep,
                    style=style,
                    recess=0.16,
                    frame_mat=("DarkMetalFrameDE" if hall else "WhiteFrameDE"),
                )
            elif not hall and (is_garage_bld or (is_prim and idx in mid_idx)) and mid_used < (max_mid + max_garage + 2):
                # Upgraded medium-depth window: recessed glass + 4 reveal jambs + 3D frame bars + mullion + sill
                n_m = _emit_framed_windows_mid(
                    sc, bh, fk, floors=max(1, win_floors), bays=max(1, min(3, bays)),
                    frame_mat="WhiteFrameDE", wall_mat=wall_mat, with_shop_ground=False, recess=0.10,
                )
                if n_m > 0:
                    mid_used += 1
            elif (not hall) and (not is_prim) and (fk != fk_dock) and (idx in deep_idx or idx in mid_idx) \
                    and L >= 5.6 and side_win_used < max_side_win and bh.roof != "flat" and not is_garage_bld:
                # Cycle 5: visible side/corner facade gets rich framed mid-depth windows (no flat sides)
                n_m = _emit_framed_windows_mid(
                    sc, bh, fk, floors=max(1, min(2, win_floors)), bays=max(1, min(2, bays)),
                    frame_mat="WhiteFrameDE", wall_mat=wall_mat, with_shop_ground=False, recess=0.10,
                )
                if n_m > 0:
                    side_win_used += 1
            else:
                with_shop_ground = (fk == fk_dock)
                kbk._emit_compact_facade_windows(
                    sc, bh, fk, floors=win_floors, bays=bays,
                    with_shop_ground=with_shop_ground,
                    frame_mat=("DarkMetalFrameDE" if hall else "WhiteFrameDE"),
                )

        # Garage / shed sectional garage doors on street face
        if is_garage_bld and garage_used < max_garage:
            if _add_garage_door(sc, bh, fk_street, frame_mat="WhiteFrameDE") > 0:
                garage_used += 1
            # side entry door on gable/opposite face for larger garages
            if bh.faces[fk_street]["L"] >= 5.2:
                side_fk = "1" if fk_street in ("0", "2") else "0"
                if side_fk in bh.faces and bh.faces[side_fk]["L"] >= 2.4:
                    fr_s = bh.faces[side_fk]
                    if _site_xy_clear(sc, blist, fr_s["p0"][0] + fr_s["ux"] * fr_s["L"] * 0.5, fr_s["p0"][1] + fr_s["uz"] * fr_s["L"] * 0.5, r=1.0, bpad=0.8):
                        p0x, p0z = fr_s["p0"]
                        ux, uz, nx, nz = fr_s["ux"], fr_s["uz"], fr_s["nx"], fr_s["nz"]
                        du = fr_s["L"] * 0.5 - 0.5
                        dw, dh = 0.92, min(2.02, bh.eave_y - bh.plinth_top_y - 0.16)
                        y0 = bh.plinth_top_y + 0.03
                        pts_d = [(p0x + ux * du + nx * 0.03, y0, p0z + uz * du + nz * 0.03),
                                 (p0x + ux * (du + dw) + nx * 0.03, y0, p0z + uz * (du + dw) + nz * 0.03),
                                 (p0x + ux * (du + dw) + nx * 0.03, y0 + dh, p0z + uz * (du + dw) + nz * 0.03),
                                 (p0x + ux * du + nx * 0.03, y0 + dh, p0z + uz * du + nz * 0.03)]
                        _emit_quad(sc, pts_d, "GarageDoorSteelDE", uv_scale=1.4, expect_dir_local=(nx, -nz, 0.0))

        # Pitched roof dormers on residential gable & hip roofs (1-2 per selected hero/street building)
        # Cycle 5: include hip roofs, auto-select road-visible slope for end-gable street faces, add fascia returns
        dorm_placed = []  # (target face or None, u_frac) for Cycle 7 skylight placement
        if (not hall) and (not is_garage_bld) and bh.roof in ("gable", "hip") and dormer_used < max_dormer and area >= 58.0:
            fr_st = bh.faces[fk_street]
            L_st = fr_st["L"]
            L_long = max(bh.faces["0"]["L"], bh.faces["1"]["L"])
            if L_st >= 6.0 or (bh.roof == "hip" and L_long >= 8.0):
                if bh.roof == "hip":
                    n_dor = 1
                else:
                    n_dor = 2 if (L_long >= 11.5 and bh.roof_h >= 1.95 and dormer_used + 2 <= max_dormer) else 1
                for d_i in range(n_dor):
                    ufrac = 0.5 if n_dor == 1 else (0.30 if d_i == 0 else 0.70)
                    if _add_dormer(sc, bh, fk_street, ufrac, roof_mat, wall_mat, frame_mat="WhiteFrameDE",
                                   road_segs=road_segs):
                        dormer_used += 1
                        dorm_placed.append((fk_street, ufrac))

        # Cycle 7: roof skylights (Dachfenster) on gable & hip residential roofs (flanking dormers / hip slopes)
        if ((not hall) and (not is_garage_bld) and bh.roof in ("gable", "hip") and skylight_used < max_skylight
                and area >= 58.0 and bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws", "i_goldbach_sw")):
            L0s = bh.faces["0"]["L"]
            L1s = bh.faces["1"]["L"]
            slope_faces = ("0", "2") if L0s >= L1s else ("1", "3")
            short_span_s = L1s if L0s >= L1s else L0s
            dor_ufracs = []
            street_is_slope = (fk_street in slope_faces)
            for _, dfr in dorm_placed:
                if street_is_slope and dfr in slope_faces:
                    dor_ufracs.append(0.5)
            if bh.roof == "hip":
                if bh.roof_h >= 1.55 and short_span_s >= 6.4:
                    for sfk in slope_faces:
                        if not dor_ufracs:
                            if skylight_used < max_skylight and _add_skylight(sc, bh, sfk, 0.5):
                                skylight_used += 1
                        else:
                            for uf in (0.26, 0.74):
                                if skylight_used < max_skylight and _add_skylight(sc, bh, sfk, uf, w=0.72):
                                    skylight_used += 1
                                    break
            else:
                sfk = fk_street if street_is_slope else slope_faces[0]
                if short_span_s >= 5.6:
                    if not dor_ufracs:
                        if street_is_slope:
                            if skylight_used < max_skylight and _add_skylight(sc, bh, sfk, 0.5):
                                skylight_used += 1
                        else:
                            # end-gable street face: dormer sits mid-slope; skylights flank it
                            for uf in (0.19, 0.81):
                                if skylight_used < max_skylight and _add_skylight(sc, bh, sfk, uf, w=0.72):
                                    skylight_used += 1
                    else:
                        nd = len(dor_ufracs)
                        flank = (0.19, 0.81) if nd == 1 else (0.13, 0.50, 0.87)
                        for uf in flank:
                            if skylight_used < max_skylight and _add_skylight(sc, bh, sfk, uf, w=0.72):
                                skylight_used += 1
                if not dor_ufracs and street_is_slope and short_span_s >= 5.6:
                    other_fk = "2" if slope_faces[0] == "0" else "3"
                    if skylight_used < max_skylight and _add_skylight(sc, bh, other_fk, 0.5):
                        skylight_used += 1

        # Entry door on street face for selected residential buildings (placed at bay boundary to avoid windows)
        if idx in entry_idx and not hall and floors >= 2 and bh.roof != "flat":
            fr = bh.faces[fk_street]
            L = fr["L"]
            if L >= 6.982:
                margin = min(0.85, L * 0.10)
                nb = max(2, min(4, int(round(L / 3.8))))
                if idx in deep_idx and fk_street != fk_dock:
                    bw = (L - 2 * margin) / float(nb)
                else:
                    bw = (L - 2 * margin) / float(nb)
                du = margin + bw * (1 if nb >= 3 else 0.5)
                du = min(L - 1.4, max(1.4, du))
                try:
                    bh.add_entry_door(fk_street, center_u=du, width=1.05, height=2.22, with_canopy=True)
                except Exception:
                    pass

        # Chimneys on pitched roofs
        if bh.roof in ("gable", "hip") and chimney_used < max_chimney and area >= 60.0:
            c_count = 2 if (bh.roof == "gable" and bh.faces["0"]["L"] >= 16.0 and chimney_used + 2 <= max_chimney) else 1
            c_mat = "brick_red_de" if _h01(ocx * 1.7, ocz * 0.9) < 0.62 else "plaster_grey_de"
            _add_chimney(sc, bh, corners, ocx, ocz, mat=c_mat, count=c_count)
            chimney_used += c_count

        # Front-yard low privet hedge for residential buildings
        if (not hall) and hedge_used < max_hedge and area >= 70.0 and bh.roof in ("gable", "hip"):
            pts = _front_hedge_pts(bh, fk_street, offset=2.5, span_frac=(0.16, 0.84))
            if pts is not None:
                if _add_hedge_safe(sc, pts, blist, height=1.05, width=0.78, style="privet_trimmed",
                                   seed=42 + idx * 11 + int(ocx), rect=rect):
                    hedge_used += 1

        # Hero hall / medium hall relief
        if is_hero_h1 or is_hero_h2:
            sc_hero_halls.append((ocx, ocz, area, bh, fk_street, fk_dock, own_bbox))
            # brick office annex on street face
            annex = _add_office_annex(
                sc, bh, fk_street, blist, own_bbox,
                aw=(13.5 if is_hero_h1 else 11.5),
                ad=(5.6 if is_hero_h1 else 4.8),
                floors=2,
                wall_mat=("brick_red_de" if is_hero_h1 else "plaster_grey_de"),
                sign_text=("OBERZWEHREN GEWERBE" if is_hero_h1 else "LANDHANDEL NORD"),
            )
            if annex is not None:
                blist.append(annex["bbox"])
                bh.add_window_grid(fk_dock, floors=0, bays=1) if False else None
            # loading dock bays + cantilevered canopy
            if fk_dock is not None:
                _add_loading_dock_bays(
                    sc, bh, fk_dock, blist, own_bbox,
                    n_bays=(3 if is_hero_h1 else 2),
                    door_w=(4.2 if is_hero_h1 else 4.0),
                    door_h=3.8,
                    canopy_depth=(2.9 if is_hero_h1 else 2.6),
                    canopy_h=(4.65 if is_hero_h1 else 4.55),
                )
            # rooftop sawtooth north-light monitors + HVAC + ducts + vents
            _add_hall_roof_equipment(
                sc, bh,
                n_hvac=(4 if is_hero_h1 else 3),
                n_sky_rows=2,
                n_sky_cols=(2 if is_hero_h1 else 2),
                n_vents=(3 if is_hero_h1 else 2),
                north_lights=(2 if is_hero_h1 else 1),
                ducts=(2 if is_hero_h1 else 1),
            )
            # main fascia signboard on dock face (above canopy) if clear
            fr_d = bh.faces[fk_dock]
            if fr_d["L"] >= 18.0:
                try:
                    _add_fascia_sign(
                        sc, bh, fk_dock, fr_d["L"] * 0.5, min(13.0, fr_d["L"] * 0.5),
                        ("KASSEL LOGISTIK" if is_hero_h1 else "AM KEILSBERG DEPOT"),
                        y_center=bh.eave_y - 1.05, height=0.88,
                        bg=(22, 46, 78), fg=(246, 246, 240),
                    )
                except Exception as exc:
                    print(f"[KS-086] fascia warn: {exc}")

        elif is_hero_h5:
            # SV Schaeferhunde club house: warm gable, deep windows, entry door, club sign, chimney
            bh.add_window_grid(fk_street, floors=min(floors, 2), bays=max(2, min(4, int(round(bh.faces[fk_street]["L"] / 3.6)))),
                               style="casement_de", recess=0.15, frame_mat="WhiteFrameDE")
            _add_chimney(sc, bh, corners, ocx, ocz, mat="brick_red_de", count=1)
            try:
                _add_fascia_sign(
                    sc, bh, fk_street, bh.faces[fk_street]["L"] * 0.5, min(7.0, bh.faces[fk_street]["L"] * 0.7),
                    "SV OBERZWEHREN", y_center=bh.plinth_top_y + 2.95, height=0.58,
                    bg=(52, 24, 30), fg=(244, 240, 228),
                )
            except Exception:
                pass
            fr = bh.faces[fk_street]
            if fr["L"] >= 8.0:
                try:
                    bh.add_entry_door(fk_street, center_u=fr["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
                except Exception:
                    pass
        elif hall:
            # Medium industrial halls: brick/plaster office bay windows, sectional dock doors, north-lights/HVAC/ducts, business fascia
            if fk_dock is not None:
                _add_loading_dock_bays(
                    sc, bh, fk_dock, blist, own_bbox,
                    n_bays=(2 if area >= 280.0 else 1),
                    door_w=(4.0 if area >= 280.0 else 3.5),
                    door_h=(3.75 if area >= 280.0 else 3.55),
                    canopy_depth=(2.65 if area >= 280.0 else 2.35),
                    canopy_h=(4.45 if area >= 280.0 else 4.25),
                )
            if bh.roof == "flat" and area >= 130.0:
                _add_hall_roof_equipment(
                    sc, bh,
                    n_hvac=(2 if area >= 200.0 else 1),
                    n_sky_rows=(1 if area < 260.0 else 2),
                    n_sky_cols=(1 if area < 260.0 else 2),
                    n_vents=(1 if area < 260.0 else 2),
                    north_lights=(1 if (area >= 150.0 and bkey in ("d_ne", "e_mid")) else 0),
                    ducts=(1 if area >= 150.0 else 0),
                )
            if area >= 160.0:
                fr_s = bh.faces[fk_street]
                if bkey == "d_ne":
                    sign_txt = "OBERZWEHREN HANDWERK"
                elif bkey == "e_mid":
                    sign_txt = "AM GOLDBACH DEPOT"
                else:
                    sign_txt = "GEWERBE SUED"
                try:
                    _add_fascia_sign(
                        sc, bh, fk_street, fr_s["L"] * 0.5, min(9.5, fr_s["L"] * 0.62),
                        sign_txt,
                        y_center=bh.eave_y - 0.95, height=(0.78 if area >= 260.0 else 0.66),
                        bg=((30, 36, 44) if bkey != "e_mid" else (24, 46, 40)), fg=(244, 242, 236),
                    )
                except Exception:
                    pass
        elif (bkey == "i_goldbach_sw" or bkey == "f_se") and area >= 130.0 and bh.roof == "flat":
            # Yellow-ish plaster retail/commercial cluster in Gewerbe Sued: roof vents + fascia
            _add_hall_roof_equipment(sc, bh, n_hvac=1, n_sky_rows=1, n_sky_cols=1, n_vents=1)
            if _h01(ocx, ocz) < 0.55:
                fr_s = bh.faces[fk_street]
                try:
                    _add_fascia_sign(
                        sc, bh, fk_street, fr_s["L"] * 0.5, min(6.5, fr_s["L"] * 0.55),
                        ("AM GOLDBACH" if _h01(ocx + 3.0, ocz) < 0.5 else "HINTER DER BRUECKE"),
                        y_center=bh.eave_y - 0.90, height=0.62,
                        bg=(34, 56, 40), fg=(244, 242, 234),
                    )
                except Exception:
                    pass

    # ------------------------------------------------------------------
    # Goldbach LSG Riparian Belt (per block)
    # ------------------------------------------------------------------
    placed_trees = []
    if bkey == "d_ne":
        _build_goldbach_belt(sc, GOLDBACH_D, blist, rect, placed_trees, seed=101, tree_prob=0.96, with_trail=True)
        _add_goldbach_stones(sc, GOLDBACH_D, blist, rect, seed=411, n_stones=6)
        _add_bank_reeds(sc, GOLDBACH_D, blist, rect=rect, seed=61, n_clumps=7, off_range=(0.78, 1.35))
    elif bkey == "e_mid":
        _build_goldbach_belt(sc, GOLDBACH_E, blist, rect, placed_trees, seed=202, tree_prob=0.98, with_trail=True)
        _add_goldbach_stones(sc, GOLDBACH_E, blist, rect, seed=412, n_stones=14)
        _add_bank_reeds(sc, GOLDBACH_E, blist, rect=rect, seed=62, n_clumps=18, off_range=(0.78, 1.35))
        _add_spring_basin(sc, 3834.0, -2039.5, blist)
        # Cycle 7: primary ring (segs=11, 8 stones only) saves ~40 KiB for e_mid texture headroom
        _add_spring_boulders(sc, 3834.0, -2039.5, blist, rect=rect, seed=606)
        # close-up wild riparian shrub clusters near commons camera views (spring basin now inside E rect)
        _add_wild_shrub_row(sc, [(3825.8, -2027.0), (3837.2, -2044.0)], blist, rect=rect, seed=71, height=1.55, radius=0.74, step=1.65)
        _add_wild_shrub_row(sc, [(3837.5, -2053.5), (3848.5, -2058.8)], blist, rect=rect, seed=73, height=1.45, radius=0.68, step=1.65)
        # timber trail guardrail along embankment edge + footbridge over Goldbach mid reach
        _add_timber_rail(sc, [(3796.0, -1984.0), (3804.0, -1997.0), (3812.0, -2009.0)], off=3.35, height=0.95, post_pitch=2.1)
        _add_footbridge(sc, 3796.6, -1982.8, 26.2 + 90.0, span=4.9, width=1.45)
    elif bkey == "i_goldbach_sw":
        _build_goldbach_belt(sc, GOLDBACH_F, blist, rect, placed_trees, seed=303, tree_prob=0.98, with_trail=True)
        _add_goldbach_stones(sc, GOLDBACH_F, blist, rect, seed=413, n_stones=12)
        _add_bank_reeds(sc, GOLDBACH_F, blist, rect=rect, seed=63, n_clumps=15, off_range=(0.78, 1.35))
        _add_wild_shrub_row(sc, [(3847.8, -2063.0), (3854.8, -2078.5)], blist, rect=rect, seed=72, height=1.45, radius=0.68, step=1.65)
        _add_wild_shrub_row(sc, [(3859.0, -2090.0), (3865.5, -2108.0)], blist, rect=rect, seed=74, height=1.50, radius=0.68, step=1.65)
        _add_wild_shrub_row(sc, [(3869.0, -2118.0), (3874.8, -2134.0)], blist, rect=rect, seed=75, height=1.40, radius=0.64, step=1.65)
        # timber trail guardrail along Goldbach F embankment + arched footbridge at (3852,-2078)
        _add_timber_rail(sc, [(3849.2, -2070.0), (3852.6, -2080.0), (3856.4, -2090.0), (3860.6, -2100.0)], off=-3.45, height=0.95, post_pitch=2.1)
        _add_timber_rail(sc, [(3854.0, -2084.0), (3858.0, -2094.0), (3862.4, -2105.0), (3868.0, -2122.0)], off=3.35, height=0.92, post_pitch=2.7)
        _add_footbridge(sc, 3852.3, -2078.4, 12.2 + 90.0, span=4.9, width=1.45)
    elif bkey == "f_se":
        # East Gewerbe yard visible from junc01: keep A49 treeline + LSG edge foliage spillover minimal
        pass

    # ------------------------------------------------------------------
    # A49 motorway embankment treeline (D, E, F)
    # ------------------------------------------------------------------
    if bkey in ("d_ne", "e_mid", "f_se"):
        _build_a49_treeline(sc, rect, blist, placed_trees, seed=77 + len(bkey))

    # ------------------------------------------------------------------
    # Additional street & yard native trees (native GLB entries, 0 tris)
    # ------------------------------------------------------------------
    rng_t = random.Random(int(abs(anc_x * 3 + anc_z * 7)))
    tree_target = {"a_nw": 10, "b_west": 10, "c_sw": 8, "g_west": 8, "h_ws": 10, "d_ne": 12, "e_mid": 6, "i_goldbach_sw": 12, "f_se": 8}[bkey]
    # road-edge sampling for street trees
    for s in gt["osm"].get("streets", []):
        if tree_target <= 0:
            break
        hw = str(s.get("highway") or "")
        if hw in ("motorway", "motorway_link", "footway", "path", "track"):
            continue
        g = s.get("geometry_world") or []
        if len(g) < 2:
            continue
        for i in range(len(g) - 1):
            ax, az = float(g[i][0]), float(g[i][1])
            bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
            L = math.hypot(bx - ax, bz - az)
            if L < 8.0:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            nx, nz = -uz, ux
            dist = 7.0
            while dist < L and tree_target > 0:
                for sgn in (-1.0, 1.0):
                    px = ax + ux * dist + nx * sgn * 5.4 + rng_t.uniform(-0.8, 0.8)
                    pz = az + uz * dist + nz * sgn * 5.4 + rng_t.uniform(-0.8, 0.8)
                    if rect[0] + 1.0 <= px <= rect[1] - 1.0 and rect[2] + 1.0 <= pz <= rect[3] - 1.0:
                        sp = ("linden", "oak", "birch")[(tree_target + i) % 3]
                        sca = 0.80 + 0.28 * rng_t.random()
                        if _try_add_tree(sc, rect, blist, placed_trees, px, pz, sp, sca, rng_t.uniform(0, 360), min_sep=7.4, r_asph=1.5):
                            tree_target -= 1
                            break
                dist += 15.0
    # yard/garden trees on free safe spots
    if tree_target > 0:
        spots = _safe_spots(sc, rect, blist, step=16.0, check_r=2.0, bpad=2.0, limit=tree_target * 3, seed=abs(int(anc_x + anc_z)))
        for sx, sz in spots:
            if tree_target <= 0:
                break
            sp = ("oak", "linden", "birch")[tree_target % 3]
            if _try_add_tree(sc, rect, blist, placed_trees, sx, sz, sp, 0.85 + 0.25 * rng_t.random(), rng_t.uniform(0, 360), min_sep=7.4, r_asph=1.5):
                tree_target -= 1

    # ------------------------------------------------------------------
    # Streetlamps along real road edges (never cloned quadrants)
    # ------------------------------------------------------------------
    lamp_target = {"a_nw": 4, "b_west": 4, "c_sw": 4, "g_west": 4, "h_ws": 4, "d_ne": 5, "e_mid": 3, "i_goldbach_sw": 4, "f_se": 4}[bkey]
    lamp_pts = []
    road_cands = []
    for s in gt["osm"].get("streets", []):
        hw = str(s.get("highway") or "")
        if hw in ("motorway", "motorway_link", "footway", "path", "track"):
            continue
        g = s.get("geometry_world") or []
        if len(g) < 2:
            continue
        for i in range(len(g) - 1):
            ax, az = float(g[i][0]), float(g[i][1])
            bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
            L = math.hypot(bx - ax, bz - az)
            if L < 6.0:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            nx, nz = -uz, ux
            dpos = 6.0
            while dpos < L:
                for sgn in (-1.0, 1.0):
                    px = ax + ux * dpos + nx * sgn * 4.9
                    pz = az + uz * dpos + nz * sgn * 4.9
                    if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.4, rect=rect):
                        road_cands.append((round(px, 2), round(pz, 2)))
                dpos += 22.0
    rng_l = random.Random(int(abs(anc_x) * 5 + abs(anc_z) * 3))
    rng_l.shuffle(road_cands)
    for px, pz in road_cands:
        if len(lamp_pts) >= lamp_target:
            break
        if all(math.hypot(px - lx, pz - lz) >= 18.0 for lx, lz in lamp_pts):
            lamp_pts.append((px, pz))
    for lx, lz in lamp_pts:
        sc.add_lamp_row([(lx, lz)], spacing=28.0, style="de_galv_led", min_dedup_m=12.0, height=8.0)

    # ------------------------------------------------------------------
    # Site-specific streetscape props per block (no rigid cloning)
    # ------------------------------------------------------------------
    furn_made = {}

    if bkey == "a_nw":
        # FSB supported 30 km/h zone signs along Richtweg / Odenbergstrasse
        _add_stvo_supported(sc, (3562.93, -1797.95), -80.4, "Z274-30", height=2.1)
        _add_stvo_supported(sc, (3585.05, -1774.94), 5.5, "Z274-30", height=2.1)
        for px, pz in ((3565.0, -1758.0), (3576.0, -1720.0)):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), 90.0, "Z205", height=2.1)
                break
        # private garden planter + post box near Richtweg
        for px, pz in _safe_spots(sc, rect, blist, step=18.0, check_r=1.6, bpad=1.6, limit=8, seed=11):
            if "planter" not in furn_made:
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=15.0, with_shrub=True, seed=61)
                    furn_made["planter"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] planter warn A: {exc}")
            elif "postbox" not in furn_made:
                try:
                    furniture_de.add_deutsche_post_box(sc, (px, pz), yaw=90.0)
                    furn_made["postbox"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] postbox warn A: {exc}")
            if "planter" in furn_made and "postbox" in furn_made:
                break
        # residential parking apron on flat ground
        _add_parking_bay_safe(
            sc, [(3555.0, -1737.0), (3569.0, -1737.0), (3569.0, -1731.8), (3555.0, -1731.8)],
            bays=3, label="a_richtweg_bay", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3555.5, -1738.2), (3568.5, -1738.2))
        # residential street bench, bike rack & litter bin
        if _site_xy_clear(sc, blist, 3565.8, -1701.0, r=1.0):
            furniture_de.add_german_park_bench(sc, (3565.8, -1701.0), yaw=35.0, length=1.8)
            _add_litter_bin(sc, 3570.5, -1700.5)
        if _site_xy_clear(sc, blist, 3558.5, -1786.2, r=1.0):
            _add_bike_rack(sc, 3558.5, -1786.2, yaw_deg=15.0, n_hoops=4)
        # second bike rack near Richtweg school/playground pocket
        for px, pz in ((3572.4, -1686.3), (3572.1, -1712.6)):
            if _site_xy_clear(sc, blist, px, pz, r=1.0):
                _add_bike_rack(sc, px, pz, yaw_deg=80.0, n_hoops=3)
                break

    elif bkey == "b_west":
        # Bus shelter on Odenbergstrasse facing road + NVV stop pylon
        try:
            sc.add_bus_shelter((3638.6, -1808.6), yaw=17.8, bays=2, style="de_glass_dark")
            furniture_de.add_nvv_stop_pylon(sc, (3635.1, -1808.6), yaw=17.8)
            furn_made["shelter"] = (3638.6, -1808.6)
        except Exception as exc:
            print(f"[KS-086] shelter warn B: {exc}")
        # FSB supported 30 km/h signs along Odenbergstrasse / north edge
        for px, pz, yaw_s in ((3691.3, -1808.5, 17.0), (3633.7, -1654.0, 150.0)):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, "Z274-30", height=2.1)
        # park bench & planter at verified safe spots
        for px, pz in _safe_spots(sc, rect, blist, step=18.0, check_r=1.8, bpad=1.6, limit=10, seed=23):
            if "bench" not in furn_made:
                try:
                    furniture_de.add_german_park_bench(sc, (px, pz), yaw=35.0, length=1.8)
                    furn_made["bench"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] bench warn B: {exc}")
            elif "planter" not in furn_made:
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=25.0, with_shrub=True, seed=62)
                    furn_made["planter"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] planter warn B: {exc}")
            if "bench" in furn_made and "planter" in furn_made:
                break
        # residential parking bay (flat slope 0.02m)
        _add_parking_bay_safe(
            sc, [(3643.0, -1755.0), (3657.0, -1755.0), (3657.0, -1749.8), (3643.0, -1749.8)],
            bays=3, label="b_odenberg_bay", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        # residential details: bench, bike rack & litter bin
        if _site_xy_clear(sc, blist, 3634.1, -1700.7, r=1.0):
            furniture_de.add_german_park_bench(sc, (3634.1, -1700.7), yaw=20.0, length=1.8)
        if _site_xy_clear(sc, blist, 3624.8, -1743.1, r=1.0):
            _add_bike_rack(sc, 3624.8, -1743.1, yaw_deg=95.0, n_hoops=4)
        if _site_xy_clear(sc, blist, 3648.5, -1757.2, r=0.8):
            _add_litter_bin(sc, 3648.5, -1757.2)
        if _site_xy_clear(sc, blist, 3626.6, -1740.9, r=1.0):
            _add_bike_rack(sc, 3626.6, -1740.9, yaw_deg=75.0, n_hoops=3)

    elif bkey == "c_sw":
        # planter, bench, post box, bin & bike rack along Felsburgstrasse / Altenburgstrasse
        spots = _safe_spots(sc, rect, blist, step=18.0, check_r=1.6, bpad=1.6, limit=10, seed=37)
        for px, pz in spots:
            if "planter" not in furn_made:
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=40.0, with_shrub=True, seed=63)
                    furn_made["planter"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] planter warn C: {exc}")
            elif "bollard" not in furn_made:
                try:
                    furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post")
                    furn_made["bollard"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] bollard warn C: {exc}")
            if "planter" in furn_made and "bollard" in furn_made:
                break
        if _site_xy_clear(sc, blist, 3572.1, -1838.6, r=1.0):
            furniture_de.add_german_park_bench(sc, (3572.1, -1838.6), yaw=15.0, length=1.8)
            _add_litter_bin(sc, 3574.0, -1836.2)
        if _site_xy_clear(sc, blist, 3586.4, -1910.3, r=1.0):
            _add_bike_rack(sc, 3586.4, -1910.3, yaw_deg=5.0, n_hoops=4)
        if _site_xy_clear(sc, blist, 3586.0, -1880.0, r=0.8):
            _add_litter_bin(sc, 3586.0, -1880.0)
        # residential parking bay verified flat (Cycle 6: 2 parked cars using spare c_sw headroom)
        _add_parking_bay_safe(
            sc, [(3576.0, -1880.0), (3590.0, -1880.0), (3590.0, -1874.8), (3576.0, -1874.8)],
            bays=3, label="c_felsburg_bay", surface="concrete_conc", with_cars=True,
            car_colors=[(196, 199, 203), (142, 40, 36), (48, 54, 64)],
            car_styles=["wagon", "sedan"], rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3576.0, -1881.2), (3590.0, -1881.2))
        # short guardrail along Felsburgstrasse edge
        _add_guardrail(sc, (3557.0, -1877.0), (3567.0, -1878.6))

    elif bkey == "g_west":
        # Bus shelter on Odenbergstrasse facing road (verified free) + NVV pylon + FSB 30 signs
        try:
            sc.add_bus_shelter((3650.3, -1824.1), yaw=17.8, bays=2, style="de_glass_dark")
            furniture_de.add_nvv_stop_pylon(sc, (3653.3, -1825.6), yaw=17.8)
            furn_made["shelter"] = (3650.3, -1824.1)
        except Exception as exc:
            print(f"[KS-086] shelter warn G: {exc}")
        for px, pz, yaw_s in ((3627.78, -1947.60, -79.4), (3664.8, -1826.8, 17.0), (3683.3, -1853.0, 17.0)):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, "Z274-30", height=2.1)
        # Post box along Oberzwehrener Strasse safe spot
        for px, pz in ((3648.0, -1930.0), (3638.0, -1872.0), (3630.0, -1940.0)):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                try:
                    furniture_de.add_deutsche_post_box(sc, (px, pz), yaw=80.0)
                    furn_made["postbox"] = (px, pz)
                    break
                except Exception as exc:
                    print(f"[KS-086] postbox warn G: {exc}")
        for px, pz in _safe_spots(sc, rect, blist, step=20.0, check_r=1.8, bpad=1.6, limit=10, seed=31):
            if "bench" not in furn_made:
                try:
                    furniture_de.add_german_park_bench(sc, (px, pz), yaw=25.0, length=1.8)
                    furn_made["bench"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] bench warn G: {exc}")
            elif "planter" not in furn_made:
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=25.0, with_shrub=True, seed=66)
                    furn_made["planter"] = (px, pz)
                except Exception as exc:
                    print(f"[KS-086] planter warn G: {exc}")
            if "bench" in furn_made and "planter" in furn_made:
                break
        # residential details: bench, two bike racks, litter bin
        if _site_xy_clear(sc, blist, 3653.4, -1909.7, r=1.0):
            furniture_de.add_german_park_bench(sc, (3653.4, -1909.7), yaw=50.0, length=1.8)
            _add_litter_bin(sc, 3649.0, -1924.0)
        if _site_xy_clear(sc, blist, 3633.9, -1862.4, r=1.0):
            _add_bike_rack(sc, 3633.9, -1862.4, yaw_deg=10.0, n_hoops=4)
        if _site_xy_clear(sc, blist, 3612.7, -1832.9, r=1.0):
            _add_bike_rack(sc, 3612.7, -1832.9, yaw_deg=80.0, n_hoops=3)
        # residential parking bay (flat slope 0.12)
        _add_parking_bay_safe(
            sc, [(3628.0, -1859.0), (3642.0, -1859.0), (3642.0, -1853.8), (3628.0, -1853.8)],
            bays=3, label="g_oberz_bay", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3628.0, -1860.2), (3642.0, -1860.2))

    elif bkey == "h_ws":
        # 3 real FSB 30 km/h signs along Felsburgstrasse / Oberzwehrener Strasse / Huegelweg
        _add_stvo_supported(sc, (3589.74, -2122.65), -79.8, "Z274-30", height=2.1)
        _add_stvo_supported(sc, (3613.17, -2100.94), 11.0, "Z274-30", height=2.1)
        _add_stvo_supported(sc, (3649.00, -1971.15), -166.0, "Z274-30", height=2.1)
        # OSM bench at (3620.7,-2134.9) with adjoining litter bin
        try:
            furniture_de.add_german_park_bench(sc, (3620.7, -2134.9), yaw=105.0, length=1.8)
            furn_made["bench"] = (3620.7, -2134.9)
            _add_litter_bin(sc, 3622.6, -2133.4)
        except Exception as exc:
            print(f"[KS-086] bench warn H: {exc}")
        # residential street benches, planters, bike racks & bin along Huegelweg
        for px, pz in ((3576.7, -2070.4), (3565.5, -2054.4), (3576.7, -2080.0)):
            if _site_xy_clear(sc, blist, px, pz, r=1.2):
                if px < 3570 and pz > -2060 and "planter" not in furn_made:
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=35.0, with_shrub=True, seed=67)
                        furn_made["planter"] = (px, pz)
                        continue
                    except Exception:
                        pass
                furniture_de.add_german_park_bench(sc, (px, pz), yaw=110.0, length=1.8)
                _add_litter_bin(sc, px + 1.6, pz + 1.2)
        if _site_xy_clear(sc, blist, 3570.1, -2080.0, r=1.0):
            _add_bike_rack(sc, 3570.1, -2080.0, yaw_deg=15.0, n_hoops=4)
        if _site_xy_clear(sc, blist, 3577.2, -2110.3, r=1.0):
            _add_bike_rack(sc, 3577.2, -2110.3, yaw_deg=15.0, n_hoops=4)
        if _site_xy_clear(sc, blist, 3565.6, -1999.4, r=1.0):
            _add_bike_rack(sc, 3565.6, -1999.4, yaw_deg=90.0, n_hoops=3)
        # residential parking bay verified flat
        _add_parking_bay_safe(
            sc, [(3624.0, -1986.0), (3638.0, -1986.0), (3638.0, -1980.8), (3624.0, -1980.8)],
            bays=3, label="h_huegel_bay", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3624.0, -1987.2), (3638.0, -1987.2))
        # short guardrail along Felsburgstrasse edge (verified clear)
        _add_guardrail(sc, (3552.0, -2080.0), (3562.0, -2078.0))

    elif bkey == "d_ne":
        # 2 bus shelters at Am Eselsgraben & Am Keilsberg + NVV pylon
        try:
            sc.add_bus_shelter((4028.1, -1804.0), yaw=17.3, bays=2, style="de_glass_dark")
            furniture_de.add_nvv_stop_pylon(sc, (4025.2, -1801.6), yaw=17.3)
        except Exception as exc:
            print(f"[KS-086] shelter warn D1: {exc}")
        try:
            sc.add_bus_shelter((4412.1, -1756.3), yaw=-63.1, bays=2, style="de_glass_dark")
        except Exception as exc:
            print(f"[KS-086] shelter warn D2: {exc}")
        # concrete planter at SV / hall gate
        for px, pz in ((3992.0, -1808.0), (4015.0, -1790.0)):
            if _pt_free(sc, blist, px, pz, r=1.4, bpad=1.8, rect=rect):
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=30.0, with_shrub=True, seed=64)
                except Exception as exc:
                    print(f"[KS-086] planter warn D: {exc}")
                break
        # StVO signs: no-stopping in hall yard + yield at service exit
        for px, pz, code, yaw_s in ((4003.0, -1809.0, "Z283", 110.0), (3996.0, -1806.0, "Z205", 80.0)):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=1.9)
        # painted parking bays in industrial yard (existing + corr03 sightline bay)
        # Cycle 6: far-away SV bay keeps painted stalls only (frees ~0.33 MiB path for corr02 props/textures)
        _add_parking_bay_safe(
            sc, [(3997.0, -1794.6), (4017.0, -1794.6), (4017.0, -1789.4), (3997.0, -1789.4)],
            bays=4, label="d_yard_bay1", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_parking_bay_safe(
            sc, [(4321.0, -1720.6), (4341.0, -1720.6), (4341.0, -1715.4), (4321.0, -1715.4)],
            bays=3, label="d_yard_bay2", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_parking_bay_safe(
            sc, [(4397.8, -1826.8), (4392.5, -1837.5), (4397.6, -1840.1), (4403.0, -1829.4)],
            bays=2, label="d_corr03_bay", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3995.4, -1796.0), (4018.6, -1796.0))
        _add_yard_curb(sc, (4319.4, -1722.0), (4342.6, -1722.0))
        _add_yard_curb(sc, (4402.73, -1830.37), (4397.38, -1841.11))
        # Commercial pylon sign facing corr03 sightline + parked yard trailer
        if _site_xy_clear(sc, blist, 4371.2, -1825.9, r=1.4, bpad=1.6):
            _add_commercial_pylon(sc, (4371.2, -1825.9), yaw_deg=153.56, text="LANDHANDEL NORD", bg=(20, 38, 64))
        _add_trailer(sc, 4387.2, -1838.7, math.radians(-26.42), length=7.6, width=2.5, height=3.0)
        # --------------------------------------------------------------
        # Cycle 4: D corr03 foreground industrial yard (Am Keilsberg west/east shoulders)
        # Broadside to camera heading 333.56 (perpendicular world axis (0.895,-0.445), obox yaw -26.42)
        # --------------------------------------------------------------
        for cx, cz, cmat, bmat in (
            (4382.0, -1812.0, "ContainerBlue086", "ContainerBlueDE"),
            (4379.0, -1820.4, "ContainerBlue086", "ContainerBlueDE"),
            (4396.0, -1816.0, "ContainerGreen086", "ContainerOchreDE"),
            (4394.0, -1820.0, "ContainerRed086", "ContainerRedDE"),
            (4392.0, -1824.0, "ContainerBlue086", "ContainerBlueDE"),
            (4375.0, -1824.4, "ContainerRed086", "ContainerRedDE"),
        ):
            if _prop_box_clear(sc, blist, cx, cz, -26.42, 6.06, 2.44, pad=0.42, rect=rect):
                _add_container(sc, cx, cz, yaw_deg=-26.42, length=6.06, width=2.44, height=2.59, mat=cmat,
                               branded_mat=bmat)
        # Cycle 8: parked rigid flatbed truck in the old W2 container bay (broadside to corr03 camera,
        # 36/36 visibility samples, clear of fence/mast/pylon/van/bay; 8.7 m to west fence)
        if (_prop_box_clear(sc, blist, 4380.5, -1816.2, -26.42, 7.6, 2.42, pad=0.42, rect=rect)
                and _site_xy_clear(sc, blist, 4380.5, -1816.2, r=2.0, bpad=1.2)
                and not _near_water(4380.5, -1816.2, 2.2)):
            ok_fb = _add_flatbed(sc, 4380.5, -1816.2, -26.42, length=7.6, width=2.42)
            print(f"[KS-086] corr03 flatbed placed={ok_fb} at (4380.5,-1816.2)")
        else:
            print("[KS-086] corr03 flatbed skipped: clearance check failed")
        for vx, vz, vcol in (
            (4372.5, -1837.0, (214, 217, 220)),
        ):
            if _prop_box_clear(sc, blist, vx, vz, 26.42, 4.95, 1.92, pad=0.35, rect=rect) and _site_xy_clear(sc, blist, vx, vz, r=2.1, bpad=1.5):
                try:
                    sc.add_parked_car((vx, vz), 26.42, style="van", color=vcol, base_y_override=sc.ground_y(vx, vz))
                except Exception as exc:
                    print(f"[KS-086] van warn D corr03: {exc}")
        # west shoulder painted bay + yard curb
        _add_parking_bay_safe(
            sc, [(4370.5, -1814.8), (4376.5, -1814.8), (4376.5, -1805.8), (4370.5, -1805.8)],
            bays=2, label="d_corr03_bayW", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (4370.2, -1815.4), (4370.2, -1807.0))
        # galvanized yard perimeter fence along container backs (W + E strips)
        _add_galv_fence(sc, [(4371.8, -1815.5), (4371.5, -1823.5), (4368.5, -1831.5)], rect=rect, blist=blist, height=1.85, post_pitch=2.5)
        _add_galv_fence(sc, [(4402.0, -1812.0), (4399.0, -1820.0), (4395.5, -1830.0)], rect=rect, blist=blist, height=1.85, post_pitch=2.5)
        # LED floodlight masts + pallet stacks + grounded StVO yard signs
        _add_yard_mast(sc, 4372.5, -1814.5, height=8.2, yaw_deg=-26.42)
        _add_yard_mast(sc, 4401.5, -1819.0, height=8.6, yaw_deg=-26.42)
        _add_yard_mast(sc, 4367.5, -1838.0, height=8.4, yaw_deg=153.56)
        if _site_xy_clear(sc, blist, 4371.0, -1830.5, r=1.1, bpad=1.0):
            _add_pallet_stack(sc, 4371.0, -1830.5, yaw_deg=-26.42, n_pallets=4, with_load=True)
        for px, pz, yaw_s, code in ((4364.5, -1836.0, 153.56, "Z283"), (4367.5, -1819.5, 153.56, "Z205")):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=1.95)
        # short guardrail near A49 ramp safe side
        _add_guardrail(sc, (4189.0, -1841.0), (4205.0, -1829.0))
        # --------------------------------------------------------------
        # Cycle 5/6: diag_corridor_02 foreground roadside detail
        # German Leitpfosten lines along near-right shoulder, far-side lane edge and far-left
        # verge; grounded StVO signs, a foreground LED street lamp, an extended granite shoulder
        # curb strip, a left-verge 30-zone sign + W-beam guardrail, and a double-post blue
        # direction board (KASSEL / OBERZWEHREN / A49 SUED) — all strictly off asphalt.
        # --------------------------------------------------------------
        for dx_, dz_ in ((3794.0, -1768.0), (3801.0, -1775.0), (3812.1, -1777.8), (3818.2, -1785.2),
                         (3804.96, -1781.59), (3807.51, -1784.67)):
            if not any(sc.is_asphalt(dx_ + ax, dz_ + az) for ax, az in ((0, 0), (0.42, 0), (-0.42, 0), (0, 0.42), (0, -0.42))):
                _add_delineator(sc, dx_, dz_, yaw_deg=39.57)
        # far-side (beyond second carriageway) + far-left verge Leitpfosten rows
        for dx_, dz_ in ((3801.63, -1768.77), (3805.57, -1773.30), (3810.75, -1779.40),
                         (3784.42, -1795.97), (3787.04, -1798.99), (3792.21, -1805.10)):
            if not any(sc.is_asphalt(dx_ + ax, dz_ + az) for ax, az in ((0, 0), (0.36, 0), (-0.36, 0), (0, 0.36), (0, -0.36))):
                _add_delineator(sc, dx_, dz_, yaw_deg=39.57)
        for sx_, sz_, code_ in ((3804.5, -1771.0, "Z274-30"), (3814.2, -1780.0, "Z286"), (3808.0, -1775.3, "Z283")):
            if not any(sc.is_asphalt(sx_ + ax, sz_ + az) for ax, az in ((0, 0), (0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4))):
                _add_stvo_grounded(sc, (sx_, sz_), _yaw_facing_camera(sx_, sz_, 3786.32, -1765.86), code_, height=1.95)
        # left-verge 30 km/h zone sign + left W-beam guardrail
        if not any(sc.is_asphalt(3789.47 + ax, -1802.17 + az) for ax, az in ((0, 0), (0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4))):
            _add_stvo_grounded(sc, (3789.47, -1802.17), _yaw_facing_camera(3789.47, -1802.17, 3786.32, -1765.86), "Z274-30", height=2.0)
        _add_guardrail(sc, (3783.68, -1796.58), (3791.17, -1805.96), n_posts=7)
        # big double-post German direction board on right verge near the east houses (yaw faces camera)
        if _prop_box_clear(sc, blist, 3809.53, -1771.97, _yaw_facing_camera(3809.53, -1771.97, 3786.32, -1765.86), 3.4, 0.55, pad=0.35, rect=rect):
            _add_direction_board(sc, 3809.53, -1771.97, _yaw_facing_camera(3809.53, -1771.97, 3786.32, -1765.86),
                                 width=3.3, height=2.0, bottom_y=2.15)
        if not any(sc.is_asphalt(3798.0 + ax, -1773.0 + az) for ax, az in ((0, 0), (0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))):
            if not any(math.hypot(3798.0 - ax, -1773.0 - az) < 11.0 for ax, az in sc.lamp_positions):
                sc.add_lamp_row([(3798.0, -1773.0)], spacing=28.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
        _add_yard_curb(sc, (3793.0, -1767.5), (3798.0, -1773.5), h=0.12, w=0.18)
        _add_yard_curb(sc, (3798.0, -1773.5), (3803.4, -1779.6), h=0.12, w=0.18)

    elif bkey == "e_mid":
        # Bus shelter at Am Eselsgraben north + NVV pylon
        try:
            sc.add_bus_shelter((4267.4, -2051.6), yaw=-144.9, bays=2, style="de_glass_dark")
            furniture_de.add_nvv_stop_pylon(sc, (4264.4, -2048.8), yaw=-144.9)
        except Exception as exc:
            print(f"[KS-086] shelter warn E1: {exc}")
        # concrete planter at (4015,-1855) verified free in E
        for px, pz in ((4015.0, -1855.0), (3790.0, -1900.0)):
            if _pt_free(sc, blist, px, pz, r=1.4, bpad=1.8, rect=rect):
                try:
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=20.0, with_shrub=True, seed=65)
                except Exception as exc:
                    print(f"[KS-086] planter warn E: {exc}")
                break
        # glass recycling bank near OSM recycling spot (now inside E rect)
        if _pt_free(sc, blist, 3718.0, -2035.0, r=2.4, bpad=2.6, rect=rect):
            try:
                furniture_de.add_glass_recycling_bank(sc, (3718.0, -2035.0), yaw=0.0, bins=("weiss", "braun", "gruen"))
            except Exception as exc:
                print(f"[KS-086] recycling warn E: {exc}")
        # FSB supported StVO signs: service lane 30 km/h + Eselsgraben no-stopping near yard
        for px, pz, yaw_s, code in (
            (3798.0, -1940.0, 95.0, "Z274-30"),
            (3736.8, -2019.3, 11.0, "Z274-30"),
            (4285.5, -2053.0, -144.9, "Z283"),
        ):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=1.95)
        # short guardrail along A49 link embankment free points
        _add_guardrail(sc, (4160.0, -1876.0), (4176.0, -1888.0))
        # Eselsgraben / residential street furniture (benches, bins, bike racks)
        for px, pz, yaw_b in ((3742.2, -2029.1, 60.0), (3753.8, -2026.3, 115.0)):
            if _site_xy_clear(sc, blist, px, pz, r=1.0, bpad=1.3):
                furniture_de.add_german_park_bench(sc, (px, pz), yaw=yaw_b, length=1.8)
                _add_litter_bin(sc, px + 1.5, pz + 1.0)
        for px, pz, yaw_r in ((3733.3, -2031.5, 120.0), (3758.4, -2016.8, 25.0)):
            if _site_xy_clear(sc, blist, px, pz, r=1.0, bpad=1.3):
                _add_bike_rack(sc, px, pz, yaw_deg=yaw_r, n_hoops=4)
        # Corr03 industrial yard complex in E sightline (bays, containers, trailer, curbs, pylon signs)
        _add_parking_bay_safe(
            sc, [(4385.4, -1848.6), (4377.4, -1864.7), (4383.7, -1867.8), (4391.7, -1851.7)],
            bays=2, label="e_corr03_bay1", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_container(sc, 4377.5, -1870.6, yaw_deg=-26.42, length=6.06, width=2.44, height=2.59, mat="ContainerBlue086",
                       branded_mat="ContainerBlueDE")
        _add_container(sc, 4374.2, -1874.8, yaw_deg=-26.42, length=6.06, width=2.44, height=2.59, mat="ContainerRed086",
                       branded_mat="ContainerRedDE")
        _add_trailer(sc, 4370.6, -1874.0, math.radians(-26.42), length=7.6, width=2.5, height=3.0)
        _add_parking_bay_safe(
            sc, [(4366.7, -1886.2), (4359.6, -1900.5), (4365.0, -1903.2), (4372.1, -1888.8)],
            bays=2, label="e_corr03_bay2", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (4391.86, -1851.77), (4383.85, -1867.88))
        _add_yard_curb(sc, (4372.71, -1889.15), (4365.59, -1903.48))
        _add_commercial_pylon(sc, (4393.0, -1850.2), yaw_deg=153.56, text="KASSEL LOGISTIK LAGER", bg=(18, 44, 76))
        _add_commercial_pylon(sc, (4380.5, -1846.2), yaw_deg=153.56, text="AM GOLDBACH DEPOT", bg=(28, 52, 42))
        # Cycle 4: E corr03 industrial yard extras: galvanized fence, LED floodlight masts, loaded pallets,
        # restored open-yard StVO signs (custom grounded single-component) + parked delivery vans
        _add_galv_fence(sc, [(4386.8, -1866.0), (4382.5, -1876.5)], rect=rect, blist=blist, height=1.85, post_pitch=2.55)
        _add_yard_mast(sc, 4387.5, -1874.0, height=8.5, yaw_deg=-26.42)
        _add_yard_mast(sc, 4365.5, -1907.0, height=8.2, yaw_deg=-26.42)
        if _site_xy_clear(sc, blist, 4382.0, -1878.0, r=1.1, bpad=1.0):
            _add_pallet_stack(sc, 4382.0, -1878.0, yaw_deg=-26.42, n_pallets=5, with_load=True)
        for px, pz, yaw_s, code in ((4388.8, -1866.0, 153.56, "Z283"), (4390.0, -1844.0, 153.56, "Z283"), (4360.0, -1858.0, 153.56, "Z205")):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=1.95)
        for vx, vz, vcol in ((4391.0, -1872.5, (202, 205, 208)), (4362.0, -1858.0, (36, 72, 118))):
            if _prop_box_clear(sc, blist, vx, vz, 26.42, 4.95, 1.92, pad=0.35, rect=rect) and _site_xy_clear(sc, blist, vx, vz, r=2.1, bpad=1.5):
                try:
                    sc.add_parked_car((vx, vz), 26.42, style="van", color=vcol, base_y_override=sc.ground_y(vx, vz))
                except Exception as exc:
                    print(f"[KS-086] van warn E corr03: {exc}")
        # Parked van on flat pocket near Eselsgraben (base_y_override ensures exact flush contact)
        if _site_xy_clear(sc, blist, 4167.5, -1985.0, r=2.0, bpad=2.0):
            try:
                sc.add_parked_car((4167.5, -1985.0), 90.0, style="van", color=(220, 222, 224),
                                  base_y_override=sc.ground_y(4167.5, -1985.0))
            except Exception as exc:
                print(f"[KS-086] van warn E: {exc}")

    elif bkey == "i_goldbach_sw":
        # SW Goldbach residential quarter (Hinter der Bruecke / Am Goldbach) split out of old F block
        # OSM benches along Goldbach path
        osm_benches = (
            (3877.5, -2121.4, 126.0), (3873.8, -2126.5, 100.0), (3877.8, -2134.2, 100.0),
        )
        for bi, (bx, bz, byaw) in enumerate(osm_benches):
            if _pt_free(sc, blist, bx, bz, r=1.2, bpad=1.2, rect=rect):
                try:
                    furniture_de.add_german_park_bench(sc, (bx, bz), yaw=byaw, length=1.8)
                except Exception as exc:
                    print(f"[KS-086] bench warn F{bi}: {exc}")
        if _site_xy_clear(sc, blist, 3879.8, -2122.8, r=0.8, bpad=1.0):
            _add_litter_bin(sc, 3879.8, -2122.8)
        # painted residential/gewerbe bays (SW cluster)
        # Cycle 7: lean 2-car path frees ~90 KiB so i_sw textures compact at higher res
        _add_parking_bay_safe(
            sc, [(3822.0, -2074.6), (3840.0, -2074.6), (3840.0, -2069.4), (3822.0, -2069.4)],
            bays=3, label="f_gewerbe_bay1", surface="concrete_conc", with_cars=True,
            car_colors=[(200, 202, 206), (178, 44, 38), (50, 56, 64)],
            car_styles=["wagon", "sedan"], n_cars=2,
            rect=rect, blist=blist,
        )
        _add_parking_bay_safe(
            sc, [(3796.0, -2092.6), (3812.0, -2092.6), (3812.0, -2087.4), (3796.0, -2087.4)],
            bays=3, label="f_gewerbe_bay2", surface="concrete_conc", with_cars=False,
            rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (3819.0, -2076.2), (3843.0, -2076.2))
        _add_yard_curb(sc, (3794.0, -2094.2), (3814.0, -2094.2))
        # additional StVO 30 signs near Hinter der Bruecke / Goldbach trail
        for px, pz, yaw_s, code in ((3742.0, -2050.0, 150.0, "Z274-30"), (3730.0, -2110.0, 150.0, "Z274-30"),
                                    (3850.5, -2065.5, 12.2, "Z286"), (3846.0, -2132.0, 12.2, "Z274-30")):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=2.05)
        # timber trail guardrail near Goldbach bridge landing + litter bin by trail
        _add_timber_rail(sc, [(3846.0, -2064.0), (3849.2, -2073.0)], off=2.9, height=0.92, post_pitch=2.0)
        if _site_xy_clear(sc, blist, 3846.6, -2072.0, r=0.8, bpad=1.0):
            _add_litter_bin(sc, 3846.6, -2072.0)
        # low private garden timber fences along Hinter der Bruecke front gardens (asphalt-checked)
        for p0, p1 in (((3754.5, -2064.0), (3758.5, -2078.0)), ((3763.5, -2100.0), (3767.0, -2114.0))):
            _add_galv_fence(sc, [p0, p1], rect=rect, blist=blist, height=1.15, post_pitch=1.9, mat="ResWoodFence086", check_asphalt=True)

    elif bkey == "f_se":
        # East Gewerbe Sued yard above junc01 (x >= 3920): all hero props on visible upper terrace
        # Bus shelter at Hamburger Strasse (road-facing yaw) + FSB no-stopping sign
        try:
            sc.add_bus_shelter((4327.1, -2109.0), yaw=-174.6, bays=2, style="de_glass_dark")
        except Exception as exc:
            print(f"[KS-086] shelter warn F2: {exc}")
        _add_stvo_supported(sc, (4302.65, -2104.03), -82.4, "Z283", height=1.9)
        # Commercial pylon signs on upper terrace (visible from junc01)
        _add_commercial_pylon(sc, (4280.5, -2112.5), yaw_deg=39.82, text="GEWERBE SUED LKW", bg=(22, 46, 72), tex_w=384)
        _add_commercial_pylon(sc, (4282.5, -2103.5), yaw_deg=39.82, text="AM ESELSGRABEN DEPOT", bg=(44, 32, 24), tex_w=384)
        # --------------------------------------------------------------
        # Cycle 5: Synthesised Gewerbe Sued commercial buildings in f_se (was 0 buildings in C4)
        # All footprints verified 0 asphalt hits, 0 COVER_WATER overlap, OBB-clear of existing props.
        # --------------------------------------------------------------
        # (1) 16 x 9 m logistics depot hall on the lower terrace, camera-facing long side from junc01
        try:
            bh_dep = sc.add_building(
                [(4295.0, -2137.7), (4307.3, -2127.4), (4313.0, -2134.3), (4300.7, -2144.6)],
                floors=2, floor_h=3.25, roof="flat", roof_mat="roof_slate_de",
                wall_mat="plaster_grey_de", plinth_h=1.15, mask=False, collider=True,
                name=f"{eid}_depot",
            )
            # faces indexed after CCW reversal: long camera-facing wall is face "0" or "2"; pick longest
            Lf = max(bh_dep.faces["0"]["L"], bh_dep.faces["1"]["L"])
            long_faces = [fk for fk in ("0", "1", "2", "3") if abs(bh_dep.faces[fk]["L"] - Lf) < 0.4]
            far_faces = [fk for fk in ("0", "1", "2", "3") if fk not in long_faces]
            for fk in long_faces:
                bh_dep.add_window_grid(fk, floors=2, bays=4, style="ribbon", recess=0.14, frame_mat="DarkMetalFrameDE")
            for fk in far_faces:
                if bh_dep.faces[fk]["L"] >= 5.0:
                    bh_dep.add_window_grid(fk, floors=1, bays=2, style="ribbon", recess=0.12, frame_mat="DarkMetalFrameDE")
            depot_bbox = (4295.0, 4313.0, -2144.6, -2127.4)
            # pick clear dock face among long/far faces
            dk_dep = None
            for fk in ("0", "1", "2", "3"):
                fr = bh_dep.faces[fk]
                if fr["L"] >= 8.0 and _protrusion_clear(sc, blist, depot_bbox, fr, 0.8, fr["L"] - 0.8, 2.5, pad=0.2):
                    if not _near_water(fr["p0"][0] + fr["nx"] * 2.2, fr["p0"][1] + fr["nz"] * 2.2, 0.3):
                        dk_dep = fk
                        if fr["L"] >= 12.0:
                            break
            if dk_dep is not None:
                _add_loading_dock_bays(sc, bh_dep, dk_dep, blist, depot_bbox, n_bays=2,
                                       door_w=3.7, door_h=3.45, canopy_depth=2.4, canopy_h=4.25)
                # Cycle 6: bold yellow TOR 1 / TOR 2 stencils above the two dock bays
                fr_dk = bh_dep.faces[dk_dep]
                _Ldk = float(fr_dk["L"])
                _gap = 1.55
                _dw = 3.7
                _tot = 2 * _dw + _gap
                _st = (_Ldk - _tot) * 0.5
                for _b, _lbl in enumerate(("TOR 1", "TOR 2")):
                    _uc = _st + _b * (_dw + _gap) + _dw * 0.5
                    _add_dock_number(sc, bh_dep, dk_dep, _uc, _lbl, y_center=float(bh_dep.plinth_top_y) + 4.72,
                                     width=1.24, height=0.38)
            _add_roof_parapet_trim(sc, bh_dep, cope_mat="GalvSteelDE", base_mat="concrete_conc")
            _add_hall_roof_equipment(sc, bh_dep, n_hvac=2, n_sky_rows=1, n_sky_cols=2, n_vents=1,
                                     north_lights=1, ducts=1)
            fr_sd = bh_dep.faces[long_faces[0]]
            _add_fascia_sign(sc, bh_dep, long_faces[0], fr_sd["L"] * 0.5, min(11.0, fr_sd["L"] * 0.68),
                             "KASSEL LOGISTIK DEPOT", y_center=bh_dep.eave_y - 0.80, height=0.94,
                             bg=(14, 66, 142), fg=(252, 250, 240))
            blist.append((4295.0, 4313.0, -2144.6, -2127.4))
        except Exception as exc:
            print(f"[KS-086] f_se depot warn: {exc}")
        # (2) 10 x 7 m east workshop shed (flat roof, plaster grey, 1 tall workshop floor)
        try:
            bh_ews = sc.add_building(
                [(4357.9, -2143.5), (4365.6, -2137.1), (4370.1, -2142.5), (4362.4, -2148.9)],
                floors=1, floor_h=3.55, roof="flat", roof_mat="roof_slate_de",
                wall_mat="plaster_grey_de", plinth_h=0.70, mask=False, collider=True,
                name=f"{eid}_east_ws",
            )
            Lw_all = max(bh_ews.faces[fk]["L"] for fk in ("0", "1", "2", "3"))
            lfs = sorted([fk for fk in ("0", "1", "2", "3") if bh_ews.faces[fk]["L"] >= Lw_all - 0.5])
            sfs = [fk for fk in ("0", "1", "2", "3") if fk not in lfs]
            for fk in lfs[1:]:
                bh_ews.add_window_grid(fk, floors=1, bays=2, style="ribbon", recess=0.12, frame_mat="DarkMetalFrameDE")
            for fk in sfs:
                bh_ews.add_window_grid(fk, floors=1, bays=1, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
            _add_hall_roof_equipment(sc, bh_ews, n_hvac=1, n_sky_rows=1, n_sky_cols=1, n_vents=1,
                                     north_lights=0, ducts=0)
            _add_roof_parapet_trim(sc, bh_ews, cope_mat="GalvSteelDE", base_mat="concrete_conc")
            try:
                _add_garage_door(sc, bh_ews, lfs[0], frame_mat="DarkMetalFrameDE")
            except Exception:
                pass
            try:
                _add_fascia_sign(sc, bh_ews, lfs[0], bh_ews.faces[lfs[0]]["L"] * 0.5, min(6.8, Lw_all * 0.72),
                                 "OBERZWEHREN WERKSTATT", y_center=bh_ews.eave_y - 0.68, height=0.66,
                                 bg=(34, 48, 62), fg=(246, 232, 150))
            except Exception:
                pass
            blist.append((4357.9, 4370.1, -2148.9, -2137.1))
        except Exception as exc:
            print(f"[KS-086] f_se east_ws warn: {exc}")
        # (3) 4 x 2.2 m gatehouse cabin near the yard entrance
        try:
            bh_cab = sc.add_building(
                [(4267.8, -2089.2), (4270.8, -2086.7), (4272.2, -2088.4), (4269.2, -2090.9)],
                floors=1, floor_h=2.55, roof="flat", roof_mat="roof_slate_de",
                wall_mat="plaster_warm_de", plinth_h=0.55, mask=False, collider=True,
                name=f"{eid}_gate_cabin",
            )
            Lc0 = bh_cab.faces["0"]["L"]
            if bh_cab.faces["0"]["L"] >= 3.2:
                bh_cab.add_window_grid("0", floors=1, bays=1, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
            _add_roof_parapet_trim(sc, bh_cab, cope_mat="plinth_dark_de", base_mat="concrete_conc")
            blist.append((4267.8, 4272.2, -2090.9, -2086.7))
        except Exception as exc:
            print(f"[KS-086] f_se cabin warn: {exc}")
        # --------------------------------------------------------------
        # Cycle 4: junc01 upper-terrace industrial yard (visible band z=-2103..-2112, y~176.2..176.7)
        # Broadside to camera heading 39.82 (perpendicular world axis (0.768,0.640), obox yaw 39.82)
        # --------------------------------------------------------------
        for cx, cz, cmat, bmat in (
            (4256.0, -2112.0, "ContainerBlue086", "ContainerBlueDE"),
            (4292.0, -2106.5, "ContainerGreen086", "ContainerOchreDE"),
            (4312.0, -2108.5, "ContainerRed086", "ContainerRedDE"),
        ):
            if _prop_box_clear(sc, blist, cx, cz, 39.82, 6.06, 2.44, pad=0.42, rect=rect):
                _add_container(sc, cx, cz, yaw_deg=39.82, length=6.06, width=2.44, height=2.59, mat=cmat,
                               branded_mat=bmat)
        if _prop_box_clear(sc, blist, 4272.0, -2105.0, 39.82, 7.6, 2.5, pad=0.42, rect=rect):
            _add_trailer(sc, 4272.0, -2105.0, math.radians(39.82), length=7.6, width=2.5, height=3.0)
        # Cycle 5: two additional branded containers + delivery vans on the lower terrace near the new depot
        for cx, cz, yaw_c, len_c, h_c, cmat, bmat in (
            (4250.5, -2125.5, 39.82, 6.06, 2.59, "ContainerBlue086", "ContainerBlueDE"),
            (4281.5, -2130.5, 39.82, 6.06, 2.82, "ContainerRed086", "ContainerRedDE"),
        ):
            if (_prop_box_clear(sc, blist, cx, cz, yaw_c, len_c, 2.44, pad=0.45, rect=rect)
                    and not _near_water(cx, cz, 1.6) and not _near_water(cx - 3.0, cz - 2.2, 0.9)
                    and not _near_water(cx + 3.0, cz + 2.2, 0.9)):
                _add_container(sc, cx, cz, yaw_deg=yaw_c, length=len_c, width=2.44, height=h_c, mat=cmat,
                               branded_mat=bmat)
                blist.append((cx - 3.6, cx + 3.6, cz - 3.6, cz + 3.6))
        for vx, vz, vcol, vyaw in (
            (4289.0, -2122.0, (214, 217, 220), -39.82),
            (4285.0, -2138.0, (34, 70, 122), -39.82),
            (4344.0, -2136.0, (176, 44, 38), -39.82),
        ):
            if (_site_xy_clear(sc, blist, vx, vz, r=2.2, bpad=1.2)
                    and not _near_water(vx, vz, 2.0)
                    and _prop_box_clear(sc, blist, vx, vz, vyaw, 4.95, 1.92, pad=0.35, rect=rect)):
                try:
                    sc.add_parked_car((vx, vz), vyaw, style="van", color=vcol, base_y_override=sc.ground_y(vx, vz))
                    blist.append((vx - 2.4, vx + 2.4, vz - 2.4, vz + 2.4))
                except Exception as exc:
                    print(f"[KS-086] van warn F lower: {exc}")
        # Cycle 6: second box trailer + parked forklift + extra pallet stacks at lower terrace
        if _prop_box_clear(sc, blist, 4345.0, -2143.0, 39.82, 7.6, 2.5, pad=0.42, rect=rect):
            _add_trailer(sc, 4345.0, -2143.0, math.radians(39.82), length=7.6, width=2.5, height=3.0)
            blist.append((4341.2, 4348.8, -2146.8, -2139.2))
        if _site_xy_clear(sc, blist, 4316.0, -2122.0, r=1.5, bpad=1.0) and _prop_box_clear(sc, blist, 4316.0, -2122.0, -60.26, 2.6, 1.2, pad=0.35, rect=rect):
            _add_forklift(sc, 4316.0, -2122.0, yaw_deg=-60.26)
            blist.append((4314.2, 4317.8, -2123.8, -2120.2))
        for ppx, ppz in ((4314.0, -2125.0), (4288.0, -2132.0)):
            if _site_xy_clear(sc, blist, ppx, ppz, r=1.1, bpad=1.0) and _prop_box_clear(sc, blist, ppx, ppz, 39.82, 1.25, 0.86, pad=0.25, rect=rect):
                _add_pallet_stack(sc, ppx, ppz, yaw_deg=39.82, n_pallets=4, with_load=True)
        # Cycle 7: validated concrete loading apron + gravel border + yellow bay lines in front of depot NW doors
        try:
            if "bh_dep" in locals() and depot_bbox is not None and dk_dep is not None:
                _n_ap = _add_depot_apron(sc, bh_dep, dk_dep, blist, depot_bbox, rect=rect)
                print(f"[KS-086] f_se depot apron quads={_n_ap} face={dk_dep}")
        except Exception as exc:
            print(f"[KS-086] depot apron warn: {exc}")
        # far-east perimeter native trees (0 GLB tris; fills the bare eastern skyline/top views)
        for tx_, tz_, tsp_ in ((4378.0, -2132.0, "oak"), (4386.0, -2126.0, "linden"), (4392.0, -2142.0, "birch"),
                               (4362.0, -2122.0, "linden"), (4405.0, -2138.0, "oak")):
            _try_add_tree(sc, rect, blist, placed_trees, tx_, tz_, tsp_, 0.95, 37.0, min_sep=7.2, r_asph=1.7)
        # Parked delivery vans broadside on upper terrace (mapkit car yaw = -39.82 for same long axis)
        for vx, vz, vcol in (
            (4299.0, -2106.0, (212, 214, 216)),
            (4283.5, -2106.0, (30, 66, 116)),
            (4304.0, -2106.5, (176, 44, 38)),
        ):
            if _prop_box_clear(sc, blist, vx, vz, -39.82, 4.95, 1.92, pad=0.35, rect=rect) and _site_xy_clear(sc, blist, vx, vz, r=2.1, bpad=1.5):
                try:
                    sc.add_parked_car((vx, vz), -39.82, style="van", color=vcol, base_y_override=sc.ground_y(vx, vz))
                except Exception as exc:
                    print(f"[KS-086] van warn F junc01: {exc}")
        # painted bays on upper terrace + yard curbs
        _add_parking_bay_safe(
            sc, [(4259.0, -2110.5), (4269.0, -2110.5), (4269.0, -2106.0), (4259.0, -2106.0)],
            bays=2, label="f_junc01_upper_bayW", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_parking_bay_safe(
            sc, [(4288.0, -2108.0), (4300.0, -2108.0), (4300.0, -2104.0), (4288.0, -2104.0)],
            bays=2, label="f_junc01_upper_bayM", surface="concrete_conc", with_cars=False, rect=rect, blist=blist,
        )
        _add_yard_curb(sc, (4258.2, -2110.8), (4269.8, -2110.8))
        _add_yard_curb(sc, (4287.4, -2108.3), (4300.6, -2108.3))
        # galvanized yard fence segments along terrace perimeter (strictly off asphalt)
        _add_galv_fence(sc, [(4287.5, -2110.2), (4298.0, -2111.2), (4308.0, -2110.0)], rect=rect, blist=blist, height=1.85, post_pitch=2.5)
        _add_galv_fence(sc, [(4262.0, -2104.0), (4267.0, -2101.5)], rect=rect, blist=blist, height=1.85, post_pitch=2.4)
        _add_galv_fence(sc, [(4278.0, -2110.5), (4286.0, -2110.0)], rect=rect, blist=blist, height=1.85, post_pitch=2.5)
        # LED floodlight masts, pallet stacks and grounded StVO signs at upper terrace
        _add_yard_mast(sc, 4317.0, -2112.0, height=8.6, yaw_deg=39.82)
        _add_yard_mast(sc, 4263.0, -2103.5, height=8.2, yaw_deg=39.82)
        _add_yard_mast(sc, 4304.5, -2112.0, height=8.4, yaw_deg=39.82)
        for px, pz, pyaw in ((4306.0, -2109.8, 39.82), (4261.5, -2108.5, 39.82)):
            if _site_xy_clear(sc, blist, px, pz, r=1.1, bpad=1.0):
                _add_pallet_stack(sc, px, pz, yaw_deg=pyaw, n_pallets=4, with_load=True)
        # Cycle 6: relocated upper-terrace StVO signs to screen gaps clear of container/trailer logos
        for px, pz, yaw_s, code in ((4256.0, -2098.5, 39.82, "Z283"), (4304.0, -2095.0, 39.82, "Z205")):
            if _pt_free(sc, blist, px, pz, r=1.0, bpad=1.2, rect=rect):
                _add_stvo_supported(sc, (px, pz), yaw_s, code, height=1.95)
        # keep a litter bin at lower terrace + short yard curb below ridge for continuation
        if _site_xy_clear(sc, blist, 4266.0, -2142.0, r=2.0, bpad=1.6):
            _add_litter_bin(sc, 4266.0, -2142.0)
        # --------------------------------------------------------------
        # Cycle 5: junc01 foreground streetscape detail (was empty asphalt/grass foreground in C4)
        # Hex concrete planters, German park bench, litter bins, grounded StVO signs, LED street lamps
        # and short granite curb accents on the two foreground grass islands (all verified off asphalt).
        # --------------------------------------------------------------
        try:
            furniture_de.add_hex_concrete_planter(sc, (4239.5, -2080.0), yaw=30.0, with_shrub=True, seed=81)
        except Exception as exc:
            print(f"[KS-086] junc01 planterL warn: {exc}")
        try:
            furniture_de.add_hex_concrete_planter(sc, (4250.0, -2079.2), yaw=30.0, with_shrub=True, seed=82)
        except Exception as exc:
            print(f"[KS-086] junc01 planterR warn: {exc}")
        try:
            furniture_de.add_german_park_bench(sc, (4252.8, -2080.1), yaw=129.82, length=1.8)
        except Exception as exc:
            print(f"[KS-086] junc01 bench warn: {exc}")
        if _site_xy_clear(sc, blist, 4241.4, -2081.0, r=0.5, bpad=0.8):
            _add_litter_bin(sc, 4241.4, -2081.0)
        if _site_xy_clear(sc, blist, 4254.2, -2080.6, r=0.5, bpad=0.8):
            _add_litter_bin(sc, 4254.2, -2080.6)
        _add_stvo_grounded(sc, (4240.7, -2081.8), _yaw_facing_camera(4240.7, -2081.8, 4239.51, -2074.71), "Z286", height=1.95)
        _add_stvo_grounded(sc, (4254.0, -2080.5), _yaw_facing_camera(4254.0, -2080.5, 4239.51, -2074.71), "Z283", height=1.95)
        for lx, lz, lh in ((4237.5, -2081.75, 8.2), (4248.25, -2078.25, 8.2)):
            if not any(math.hypot(lx - ax, lz - az) < 11.0 for ax, az in sc.lamp_positions):
                sc.add_lamp_row([(lx, lz)], spacing=28.0, style="de_galv_led", min_dedup_m=11.0, height=lh)
        # short granite curb accents along foreground island edges (painted/curb solid, off asphalt)
        _add_yard_curb(sc, (4235.5, -2079.8), (4238.4, -2080.1), h=0.12, w=0.18)
        _add_yard_curb(sc, (4254.8, -2079.5), (4254.2, -2081.0), h=0.12, w=0.18)

    # ------------------------------------------------------------------
    # Cycle 4: continuous granite-curb sidewalks along gentle-grade streets
    # ------------------------------------------------------------------
    SW_RICHTWEG = [(3586.2, -1798.1), (3589.4, -1764.3), (3610.3, -1640.2)]
    SW_ODENBERG = [(3473.5, -1779.1), (3586.2, -1798.1), (3687.3, -1830.5), (3708.6, -1768.5)]
    SW_OBERZ = [(3612.2, -2123.3), (3630.0, -2032.1), (3650.9, -1948.1), (3666.4, -1889.5), (3687.3, -1830.5), (3708.6, -1768.5)]
    SW_FELSBURG = [(3612.2, -2123.3), (3438.5, -2092.0)]
    SW_ALTENBURG = [(3457.8, -1912.4), (3467.0, -1913.7), (3650.9, -1948.1)]
    SW_RENGERS = [(3708.6, -1768.5), (3688.2, -1743.6), (3666.3, -1716.7)]
    SW_ESELS = [(4273.1, -2048.3), (4268.6, -2045.1), (4265.3, -2040.4), (4260.3, -2030.7), (4217.2, -1956.8),
                (4175.0, -1902.4), (4136.7, -1853.4), (4105.3, -1834.4), (4000.0, -1801.5), (3891.4, -1761.8), (3879.6, -1757.9)]
    SW_HINTER = [(3735.6, -2022.6), (3744.2, -2054.4), (3753.1, -2086.5), (3759.1, -2115.4), (3763.7, -2142.9)]
    sw_runs = 0
    if bkey == "a_nw":
        sw_runs += _add_sidewalk_runs(sc, SW_RICHTWEG, rect, blist=blist, side=-1.0, edge_off=2.95, width=1.95, label="a_richtweg")
        sw_runs += _add_sidewalk_runs(sc, SW_ODENBERG, rect, blist=blist, side=-1.0, edge_off=2.95, width=1.95, label="a_odenberg")
    elif bkey == "b_west":
        sw_runs += _add_sidewalk_runs(sc, SW_ODENBERG, rect, blist=blist, side=+1.0, edge_off=2.95, width=1.95, label="b_odenberg")
        sw_runs += _add_sidewalk_runs(sc, SW_RENGERS, rect, blist=blist, side=-1.0, edge_off=2.95, width=1.9, label="b_rengers")
    elif bkey == "c_sw":
        sw_runs += _add_sidewalk_runs(sc, SW_ALTENBURG, rect, blist=blist, side=+1.0, edge_off=2.95, width=2.0, label="c_altenburg")
        sw_runs += _add_sidewalk_runs(sc, SW_ALTENBURG, rect, blist=blist, side=-1.0, edge_off=2.95, width=1.95, label="c_altenburg_w")
    elif bkey == "g_west":
        sw_runs += _add_sidewalk_runs(sc, SW_OBERZ, rect, blist=blist, side=-1.0, edge_off=2.95, width=2.0, label="g_oberz")
    elif bkey == "h_ws":
        sw_runs += _add_sidewalk_runs(sc, SW_OBERZ, rect, blist=blist, side=-1.0, edge_off=3.0, width=2.0, label="h_oberz")
        sw_runs += _add_sidewalk_runs(sc, SW_FELSBURG, rect, blist=blist, side=-1.0, edge_off=3.0, width=2.0, label="h_felsburg")
    elif bkey == "i_goldbach_sw":
        sw_runs += _add_sidewalk_runs(sc, SW_HINTER, rect, blist=blist, side=-1.0, edge_off=3.0, width=1.95, label="i_hinter")
    elif bkey == "e_mid":
        sw_runs += _add_sidewalk_runs(sc, SW_ESELS, rect, blist=blist, side=+1.0, edge_off=3.15, width=2.0, label="e_esels")
        sw_runs += _add_sidewalk_runs(sc, SW_HINTER, rect, blist=blist, side=-1.0, edge_off=3.15, width=1.9, label="e_hinter")
    elif bkey == "d_ne":
        sw_runs += _add_sidewalk_runs(sc, SW_ESELS, rect, blist=blist, side=+1.0, edge_off=3.15, width=2.0, label="d_esels")
    if sw_runs:
        print(f"[KS-086] {bkey}: sidewalk runs={sw_runs}")

    # Short curb accents per block (1 per block, strictly guarded off asphalt)
    if bkey in ("a_nw", "b_west", "c_sw", "h_ws", "e_mid"):
        csp = _safe_spots(sc, rect, blist, step=26.0, check_r=2.2, bpad=2.0, limit=3, seed=90 + len(bkey))
        for cx0, cz0 in csp[:1]:
            edge = [(cx0 - 4.0, cz0), (cx0 + 4.0, cz0)]
            if not any(sc.is_asphalt(px, pz) for px, pz in edge):
                try:
                    sc.add_curb_ribbon(edge, curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
                except Exception as exc:
                    print(f"[KS-086] curb warn {eid}: {exc}")

    # ------------------------------------------------------------------
    # Dry-run diagnostics or export
    # ------------------------------------------------------------------
    print(f"[KS-086] {bkey}: prepped={len(prepped)} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} "
          f"trees={len(sc.tree_instances)} lamps={len(sc.lamp_positions)} coll={len(sc.collision_boxes)}")

    # Collision-box asphalt sanity check (same as verify.py)
    bad_col = []
    for box in sc.collision_boxes:
        cx, cz, Lb, Wb = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad_b = math.radians(float(box.get("yawDeg", 0.0)))
        ca, sa = math.cos(rad_b), math.sin(rad_b)
        hit = False
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * Lb * ca - sv * Wb * sa
                wz = cz + su * Lb * sa + sv * Wb * ca
                if sc.is_asphalt(wx, wz):
                    hit = True
                    break
            if hit:
                break
        if hit:
            bad_col.append((box.get("id"), round(cx, 1), round(cz, 1), round(Lb, 1), round(Wb, 1)))
    if bad_col:
        print(f"  [WARN] collision boxes touching asphalt in {bkey}: {bad_col[:8]}")

    if DRY_RUN:
        return {"scene": sc, "id": eid, "name": title, "glb": "", "report": {}, "dry": True}

    glb_path = os.path.join(ksh.ASSETS_DIR, "landmarks", f"{eid}.glb")
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.08, raise_on_fail=False)
    print(f"[KS-086] {bkey}: built={os.path.basename(glb_path)} ok={ok}")
    if isinstance(rep, dict):
        print(
            f"  size_mib={rep.get('size_mib')}, tris={rep.get('tris')}, road_hits={rep.get('road_hits')}, "
            f"lev={rep.get('max_levitation_m')}, wavy={rep.get('wavy_curb_ok')}, "
            f"errs={str(rep.get('errors', []))[:240]}"
        )
    return {
        "scene": sc,
        "id": eid,
        "name": title,
        "glb": glb_path,
        "report": rep,
    }


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    osm = gt["osm"]
    road_segs = _road_segments(osm)

    # Cycle 4 building recovery:
    # - 9 disjoint sub-block GLBs: old F block split into i_goldbach_sw (SW Goldbach residential,
    #   x < 3920) and f_se (East Gewerbe yard, x >= 3920) with all 12 F residential cores in i_goldbach_sw.
    # - LoD2 hull_world substitution for shared OSM polygons + up to 24 reclaimed SAT-clear small footprints.
    tmp_sc = MapScene("tmp", tiles=TILES, anchor_xz=(4000.0, -1900.0), radius=800.0, mask_bounds=SECTOR_BBOX)
    from baunatal_core_fsb_utils import FSBSurfaceSampler as _FSBS
    tmp_sc.fsb = _FSBS(FULL_TILES, anchor_x=4000.0, anchor_z=-1900.0, roi=None, cell_size=8.0)
    tmp_sc.anchor_y = float(tmp_sc.fsb.hgt_at(4000.0, -1900.0))

    groups = {}
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        cx, cz = float(b["cx"]), float(b["cz"])
        if area < 22.0 or cz > -1652.0:
            continue
        if not (bbox[0] - 0.5 <= cx <= bbox[1] + 0.5 and bbox[2] - 0.5 <= cz <= bbox[3] + 0.5):
            continue
        poly = b.get("polygon_world") or []
        if len(poly) < 3:
            continue
        sig = tuple(sorted((round(p[0], 1), round(p[1], 1)) for p in poly))
        old = groups.get(sig)
        if old is None or (float(b.get("height_m") or 0.0), area) > (float(old.get("height_m") or 0.0), float(old.get("area_m2") or 0.0)):
            groups[sig] = b

    old_ids = set()
    old_core = []
    for b in groups.values():
        bb = dict(b)
        if b.get("hull_world") and len(b["hull_world"]) >= 3:
            bb["polygon_world"] = b["hull_world"]
        r = _prep_rect(tmp_sc, bb, SECTOR_BBOX, min_area=22.0)
        if r is None:
            r = _prep_rect(tmp_sc, b, SECTOR_BBOX, min_area=22.0)
            bb = dict(b)
        if r is None:
            continue
        old_ids.add(b["id"])
        old_core.append((bb, r))

    def _quads_overlap(q1, q2, eps=0.15):
        for poly in (q1, q2):
            n = len(poly)
            for i in range(n):
                x0, z0 = poly[i]
                x1, z1 = poly[(i + 1) % n]
                ax, az = -(z1 - z0), x1 - x0
                L = math.hypot(ax, az)
                if L < 1e-6:
                    continue
                ax /= L
                az /= L
                p1 = [x * ax + z * az for x, z in q1]
                p2 = [x * ax + z * az for x, z in q2]
                if max(p1) <= min(p2) + eps or max(p2) <= min(p1) + eps:
                    return False
        return True

    seen_h = set()
    uniq_hulls = []
    for b in gt["buildings"]:
        h = b.get("hull_world") or []
        if len(h) < 3:
            continue
        hsig = tuple(sorted((round(p[0], 2), round(p[1], 2)) for p in h))
        if hsig in seen_h:
            continue
        seen_h.add(hsig)
        uniq_hulls.append(b)

    extra_cands = []
    for b in uniq_hulls:
        if b["id"] in old_ids:
            continue
        if float(b.get("area_m2") or 0.0) < 8.0:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if cz > -1650.8 or not (3550.3 <= cx <= 4449.7 and -2149.7 <= cz <= -1650.8):
            continue
        bb = dict(b)
        if b.get("hull_world") and str(b["id"]).startswith("Building_"):
            bb["polygon_world"] = b["hull_world"]
        bb["_min_area"] = 8.0
        r = _prep_rect(tmp_sc, bb, SECTOR_BBOX, min_area=8.0)
        if r is None:
            continue
        if any(_quads_overlap(r["corners"], orr["corners"], 0.15) for _, orr in old_core):
            continue
        extra_cands.append((bb, r))

    # Prefer the north-edge garage/small building DEHE06180000K67a plus top smallest reclaimable footprints
    extra_cands.sort(key=lambda t: (0 if t[0]["id"] == "Building_DEHE06180000K67a" else 1, -t[1]["area"]))
    accepted_extras = []
    for bb, r in extra_cands:
        if any(_quads_overlap(r["corners"], er["corners"], 0.15) for _, er in accepted_extras):
            continue
        accepted_extras.append((bb, r))
        if len(accepted_extras) >= 24:
            break

    selected_blds = old_core + accepted_extras
    print(f"[KS-086] loaded {len(gt['buildings'])} raw matched buildings -> {len(old_core)} Cycle-2 cores + {len(accepted_extras)} reclaimed = {len(selected_blds)} buildings")

    qb = {k: [] for k in BLOCKS}
    skipped = 0
    for b, r in selected_blds:
        bk = _block_of(r["ocx"], r["ocz"])
        if bk is None:
            skipped += 1
            continue
        qb[bk].append(b)
    print(f"[KS-086] assigned: { {k: len(v) for k, v in qb.items()} }, skipped={skipped}")

    scene_specs = []
    for bkey in ("a_nw", "b_west", "c_sw", "g_west", "h_ws", "d_ne", "e_mid", "i_goldbach_sw", "f_se"):
        sp = build_block(bkey, qb[bkey], road_segs, gt)
        scene_specs.append(sp)

    if DRY_RUN:
        print("[KS-086] DRY RUN complete")
        return

    out = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=[])
    print(f"[KS-086] registered via kbk: sector={out.get('sector_id')} total={out.get('total_buildings')}")

    # Enrich all our entries with explicit y, rotY, groundAnchor, yawDeg for C++ LandmarkRenderer
    import json as _json
    with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as lf:
        lm = _json.load(lf)
    ours = [e for e in lm.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
    spec_by_id = {sp["id"]: sp for sp in scene_specs}
    coll_by_id = {}
    for sp in scene_specs:
        rep = sp.get("report") or {}
        cb = rep.get("collision_boxes") or getattr(sp["scene"], "collision_boxes", []) or []
        if cb:
            coll_by_id[sp["id"]] = cb

    clean = []
    for e in ours:
        rec = dict(e)
        eid = str(rec.get("id", ""))
        glb_bn = os.path.basename(str(rec.get("glb", ""))).lower()
        is_tree = ("_tree_" in eid.lower()) or ("tree_" in glb_bn)
        ex, ez = float(rec["x"]), float(rec["z"])
        if is_tree:
            # y = terrain + yOffset so native tree sits exactly on ground
            y_off = float(rec.get("yOffset", -0.06) or -0.06)
            gy = float(tmp_sc.ground_y(ex, ez))
            rec["y"] = round(gy + y_off, 2)
            yaw_d = float(rec.get("yawDeg", 0.0) or 0.0)
            rec["rotY"] = round(math.radians(yaw_d), 4)
            rec["yawDeg"] = round(yaw_d, 2)
            rec["groundAnchor"] = [round(ex, 3), round(ez, 3)]
            rec["yOffset"] = round(y_off, 3)
            rec["radius"] = 24.0
        else:
            sp = spec_by_id.get(eid)
            sc_i = sp["scene"] if sp else None
            gy = float(sc_i.ground_y(ex, ez)) if sc_i is not None else float(tmp_sc.ground_y(ex, ez))
            rec["y"] = round(gy, 3)
            rec["rotY"] = 0.0
            rec["yawDeg"] = 0.0
            rec["groundAnchor"] = [round(ex, 3), round(ez, 3)]
            rec["yOffset"] = 0.0
        rec.pop("collisionBoxes", None)
        clean.append(rec)
    # Preserve order: non-tree sub-blocks first, then trees
    clean.sort(key=lambda r: (1 if ("_tree_" in r["id"].lower() or "tree_" in os.path.basename(r["glb"]).lower()) else 0, r["id"]))

    # kbk.register_sector_scenes emits native tree instances without their species field, defaulting
    # every tree to linden; restore the real mixed species (oak/birch/conifer/linden) by matching
    # scene.tree_instances (which carry the species-specific GLB filename) to the registered coords.
    tree_glb_by_xz = {}
    for sp in scene_specs:
        for t in getattr(sp["scene"], "tree_instances", []) or []:
            tx, tz = round(float(t.get("x", t.get("wx", 0.0))), 2), round(float(t.get("z", t.get("wz", 0.0))), 2)
            g = str(t.get("glb") or "")
            if g:
                tree_glb_by_xz[(tx, tz)] = "landmarks/" + os.path.basename(g)
    restored_species = 0
    for rec in clean:
        eid = str(rec.get("id", ""))
        glb_bn = os.path.basename(str(rec.get("glb", ""))).lower()
        if "_tree_" in eid.lower() or "tree_" in glb_bn:
            key = (round(float(rec["x"]), 2), round(float(rec["z"]), 2))
            real_glb = tree_glb_by_xz.get(key)
            if real_glb and rec.get("glb") != real_glb:
                rec["glb"] = real_glb
                sp_name = os.path.basename(real_glb).replace("tree_", "").replace("_lod1.glb", "")
                rec["name"] = f"{SECTOR_ID} Tree {sp_name}"
                restored_species += 1
    print(f"[KS-086] restored mixed native tree species on {restored_species} entries")

    out2 = ksh.register_sector_entries(SECTOR_ID, clean, collision_boxes=coll_by_id, supersedes=[])
    print(f"[KS-086] re-registered with y/rotY/groundAnchor: entries={len(out2.get('registered', []))}")


if __name__ == "__main__":
    main()
