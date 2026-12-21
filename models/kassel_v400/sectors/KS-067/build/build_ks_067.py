#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-067 — Habichtswald / Doernberg Foothills (Tier 3, Cycle 2 Builder)

Cycle 2 upgrades vs Cycle 1:
  - FIX: Use TRUE Hesse LoD2 convex hulls for every building (Cycle 1 substituted
    oversized/mismatched OSM polygons whenever multiple LoD2 houses shared one OSM
    polygon -> duplicate slabs, wrong heights/footprints).
  - FIX: Neu Holland outbuildings (z5sK/z5sL/z5sM) use their real own footprints.
  - FIX: 0.9m flat terrace hull (z5wa) excluded.
  - Split into 6 balanced GLBs (all <= 2.20 MiB): west_neu_holland, west_waldvilla,
    center_mountainpark, center_north, east_neue_drusel, north_apolloberg.
  - Dense Habichtswald mixed-species native forest: ~450 native tree_*_lod1.glb
    entries (oak/conifer/birch/linden, scale 0.84..1.32 -> 9.7..19.2 m, 0 GLB tris).
  - MountainPark Kassel hero: interlocking pitched slate roofs (gable + hip),
    roof dormers/skylights, chimneys, wide hotel entrance canopy with columns,
    balconies, stone forecourt terrace, cobble parking bay + parked cars.
  - Neu Holland hero: gabled slate-roof inn with Fachwerk half-timbered upper
    facade and gables, timber gallery balconies, GASTHAUS NEU HOLLAND shopfront +
    awning, pitched entrance porch, ridge chimneys, dormer, stone garden terrace.
  - Kleine Waldvilla hero: alpine chalet with 1.15 m deep roof overhangs, exposed
    timber purlins & bargeboards, timber gable accents, wide balcony, stone terrace.
  - Standard LoD2 hillside houses: dormers, chimneys, skylights, eave gutters,
    entry portals, apartment balconies, varied Kassel wall/roof palette.
  - Druseltal infrastructure: granite guardrail posts/steel rails along steep
    curves, dry-stone retaining walls & culvert boulders, bus boarding pads,
    street lamps, StVO signs, benches, bollards, hiking guideposts, parked cars.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

import numpy as _np  # noqa: F401
import PIL  # noqa: F401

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
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn
from mapkit.terrain_math import footprint_min_ground_y
from mapkit.props import STVO_ATLAS_UV

SID = "KS-067"
ASSETS_DIR = ksh.ASSETS_DIR

# ---------------------------------------------------------------------------
# Cycle 5: shared per-sector optimized texture cache + per-block texture caps
# ---------------------------------------------------------------------------
_OPT_TEX_READY = False


def _ensure_opt_tex_cache():
    """Create/select a KS-067-local optimized texture cache shared by all 8 GLBs.

    - STVO atlas: 512x256 LANCZOS + 48-color quantized binary-alpha PNG (~28 KB vs 54 KB).
    - Botanical leaf mask: 256x256 BOX + 32-color quantized binary-alpha PNG (~26 KB vs 40 KB).
    - Planter shrub card: 256x256 BOX + 32-color quantized binary-alpha PNG (~23 KB vs 36 KB).
    - Symlinks all other shared mapkit cache textures into the local cache (shared cache untouched).
    """
    global _OPT_TEX_READY
    opt_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex_cache_opt")
    if _OPT_TEX_READY and os.path.isdir(opt_dir):
        return opt_dir
    base_cache = os.path.join(os.path.dirname(os.path.abspath(_mk_core.__file__)), "_tex_cache")
    os.makedirs(opt_dir, exist_ok=True)

    def _bin_quant_png(src_name, dst_name, size, resample_name, n_colors, thr=112):
        import numpy as np
        from PIL import Image
        dst_p = os.path.join(opt_dir, dst_name)
        if os.path.exists(dst_p):
            return
        src_p = os.path.join(base_cache, src_name)
        if not os.path.exists(src_p):
            return
        try:
            im = Image.open(src_p).convert("RGBA").resize(size, getattr(Image.Resampling, resample_name))
            arr = np.asarray(im).copy()
            mask = arr[:, :, 3] >= thr
            a3 = np.where(mask, 255, 0).astype(np.uint8)
            rgb_arr = arr[:, :, :3].copy()
            rgb_arr[~mask] = 0
            rgb_q = Image.fromarray(rgb_arr, mode="RGB").quantize(
                colors=int(n_colors), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
            ).convert("RGB")
            out = Image.fromarray(np.dstack([np.asarray(rgb_q), a3]), mode="RGBA")
            out.save(dst_p, format="PNG", optimize=True, compress_level=9)
        except Exception as e:
            print("  [warn] opt tex:", dst_name, e)

    _bin_quant_png("mk_stvo_signs_atlas.png", "mk_stvo_signs_atlas.png", (512, 256), "LANCZOS", 48)
    _bin_quant_png("mk_botanical_privet_leaf_mask.png", "mk_botanical_privet_leaf_mask.png", (256, 256), "BOX", 32)
    _bin_quant_png("furnde_v2_planter_shrub_card.png", "furnde_v2_planter_shrub_card.png", (256, 256), "BOX", 32)

    custom_names = {
        "mk_stvo_signs_atlas.png",
        "mk_botanical_privet_leaf_mask.png",
        "furnde_v2_planter_shrub_card.png",
    }
    try:
        if os.path.isdir(base_cache):
            for fn in os.listdir(base_cache):
                if fn in custom_names:
                    continue
                src_p = os.path.join(base_cache, fn)
                dst_p = os.path.join(opt_dir, fn)
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except FileExistsError:
                        pass
    except Exception as e:
        print("  [warn] opt cache symlink:", e)

    _mk_core.TEX_CACHE_DIR = opt_dir
    _mk_furn.TEX_CACHE_DIR = opt_dir
    if isinstance(getattr(_mk_furn, "_TEX_MAT_DEFS", None), dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    _OPT_TEX_READY = True
    return opt_dir


def _cap_pbr_max_dim(sc, max_d, lamp_glass=True):
    """Cap Poly Haven PBR texture size for this block and register shared solid mats."""
    try:
        for sp in sc.mat_bank._tex_specs.values():
            if isinstance(sp, dict):
                sp["max_dim"] = min(int(sp.get("max_dim", 512)), int(max_d))
    except Exception as e:
        print("  [warn] cap pbr tex:", e)
    if lamp_glass:
        sc.mat_bank.register_solid_mat("LampGlassWarmDE", (0.96, 0.84, 0.56), roughness=0.32, metallic=0.0, spec=0.42)

# Anomalous tiny LoD2 hulls (5-18 m2 but 14-24 m height from steep DEM / chimneys)
TREE_ANOM_IDS = {"z5qR", "z5qS", "z5qT", "z5vc", "z5Bz", "z5BC", "z5By", "z5BD"}
# Hand-built hero buildings (excluded from generic pass)
BESPOKE_IDS = {"z5AU", "z5sH", "z5sK", "z5sL", "z5sM", "z5sN", "z5Bs", "z5zg", "z5Bv"}

SIGN_CODE_MAP = {
    "205": "Z205",
    "274-30": "Z274-30",
    "274-70": "Z101",
    "260": "Z350",
    "306": "Z215",
}

# ---------------------------------------------------------------------------
# Geometry & clearance helpers
# ---------------------------------------------------------------------------
def poly_area(pts):
    n = len(pts)
    a = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def poly_clear(sc, corners, pad=0.85, check_interior=True):
    """Strict check matching kbk.rect_hits_asphalt + audit interior OBB samples."""
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    pts = list(corners)
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        for t in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
            ex, ez = x0 + dx * t, z0 + dz * t
            pts.append((ex, ez))
            if pad > 0:
                vx, vz = ex - cx, ez - cz
                vl = math.hypot(vx, vz) or 1.0
                pts.append((ex + vx / vl * pad, ez + vz / vl * pad))
        if pad > 0:
            vx, vz = x0 - cx, z0 - cz
            vl = math.hypot(vx, vz) or 1.0
            pts.append((x0 + vx / vl * pad, z0 + vz / vl * pad))
    for wx, wz in pts:
        if sc.is_asphalt(wx, wz):
            return False
    if check_interior and n == 4:
        c0, c1, c2, c3 = corners
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                u = su + 0.5
                v = sv + 0.5
                wx = (1 - u) * (1 - v) * c0[0] + u * (1 - v) * c1[0] + u * v * c2[0] + (1 - u) * v * c3[0]
                wz = (1 - u) * (1 - v) * c0[1] + u * (1 - v) * c1[1] + u * v * c2[1] + (1 - u) * v * c3[1]
                if sc.is_asphalt(wx, wz):
                    return False
    return True


def safe_building_corners(sc, poly_world, bbox, pad=0.85, margin=0.8):
    c_raw, metrics = kbk.oriented_rect_from_poly(poly_world)
    cx, cz = metrics["cx"], metrics["cz"]
    for scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.62):
        cand = [
            (
                max(bbox[0] + margin, min(bbox[1] - margin, cx + (float(p[0]) - cx) * scale)),
                max(bbox[2] + margin, min(bbox[3] - margin, cz + (float(p[1]) - cz) * scale)),
            )
            for p in c_raw
        ]
        if abs(poly_area(cand)) < 10.0:
            return None
        if poly_clear(sc, cand, pad=pad):
            return cand
    return None


def face_clear_out(sc, fr, depth):
    """Check no asphalt along a face up to outward distance `depth`."""
    n = max(4, int(fr["L"] / 1.2))
    for k in range(n + 1):
        t = k / float(n)
        u = t * fr["L"]
        bx = fr["p0"][0] + fr["ux"] * u
        bz = fr["p0"][1] + fr["uz"] * u
        for d in (0.3, 0.6, depth * 0.75, depth):
            wx = bx + fr["nx"] * d
            wz = bz + fr["nz"] * d
            if sc.is_asphalt(wx, wz):
                return False
    return True


def add_wbox(sc, x0, x1, z0, z1, y_bot, y_top, mat_name, uv_scale=3.0, skip_bottom=False):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y_bot, y_top), max(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y_bot, y_top), min(z0, z1))
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_prism_world(sc, pts_xz, y_bot, y_top, mat_name, uv_scale=3.0, cap_top=True):
    """Extrude a convex world-XZ polygon prism from y_bot to y_top with outward normals."""
    loc = [sc.to_local(float(x), 0.0, float(z)) for x, z in pts_xz]
    a = 0.0
    n = len(loc)
    for i in range(n):
        a += loc[i][0] * loc[(i + 1) % n][1] - loc[(i + 1) % n][0] * loc[i][1]
    pts = list(pts_xz) if a >= 0.0 else list(reversed(pts_xz))
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        p0 = sc.to_local(x0, y_bot, z0)
        p1 = sc.to_local(x1, y_bot, z1)
        p2 = sc.to_local(x1, y_top, z1)
        p3 = sc.to_local(x0, y_top, z0)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat_name, uv_scale=uv_scale)
    if cap_top:
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        cl = sc.to_local(cx, y_top, cz)
        vl = [sc.to_local(x, y_top, z) for x, z in pts]
        for i in range(n):
            sc.mesh.add_tri_world(cl, vl[i], vl[(i + 1) % n], mat_name)


def add_quad_out(sc, p_a, p_b, p_c, p_d, away_pt, mat_name, uv_scale=2.0):
    """Emit a quad (world points) whose normal is guaranteed to point away from `away_pt`."""
    la = sc_to_local_tuple(*p_a) if False else p_a  # placeholder; see instance wrapper below


def _quad_out(sc, pa, pb, pc, pd, away_w, mat_name, uv_scale=2.0):
    """Emit world-space quad (pa,pb,pc,pd) with winding flipped if normal faces `away_w`."""
    la, lb, lc, ld = [sc.to_local(*p) for p in (pa, pb, pc, pd)]
    # Normal in Blender local
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    cw = (0.25 * (la[0] + lb[0] + lc[0] + ld[0]),
          0.25 * (la[1] + lb[1] + lc[1] + ld[1]),
          0.25 * (la[2] + lb[2] + lc[2] + ld[2]))
    aw = sc.to_local(*away_w)
    vx, vy, vz = cw[0] - aw[0], cw[1] - aw[1], cw[2] - aw[2]
    if nx * vx + ny * vy + nz * vz < 0.0:
        lb, ld = ld, lb
    sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat_name, uv_scale=uv_scale)


def _tri_out(sc, pa, pb, pc, away_w, mat_name, uv_scale=2.0):
    la, lb, lc = [sc.to_local(*p) for p in (pa, pb, pc)]
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    cw = ((la[0] + lb[0] + lc[0]) / 3.0, (la[1] + lb[1] + lc[1]) / 3.0, (la[2] + lb[2] + lc[2]) / 3.0)
    aw = sc.to_local(*away_w)
    vx, vy, vz = cw[0] - aw[0], cw[1] - aw[1], cw[2] - aw[2]
    if nx * vx + ny * vy + nz * vz < 0.0:
        lb, lc = lc, lb
    u0 = 1.0 / float(uv_scale)
    e_u = math.hypot(lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]) * u0
    e_v = math.hypot(lc[0] - lb[0], lc[1] - lb[1], lc[2] - lb[2]) * u0
    sc.mesh.add_tri_world(la, lb, lc, mat_name, uvs=[(0.0, 0.0), (e_u, 0.0), (e_u * 0.5, e_v)], smooth=False)


def add_face_box(sc, fr, u0, u1, y0, y1, d0, d1, mat_name, uv_scale=2.5, skip_outer=False):
    """Oriented box in a building face's local (u, y, out_d) frame with outward normals."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def wpt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    c = {}
    for iu, u in enumerate((u0, u1)):
        for iy, y in enumerate((y0, y1)):
            for id_, d in enumerate((d0, d1)):
                c[(iu, iy, id_)] = sc.to_local(*wpt(u, y, d))

    def quad(a, b, cc, dd):
        sc.mesh.add_quad_auto_uv(c[a], c[b], c[cc], c[dd], mat_name, uv_scale=uv_scale)

    if not skip_outer:
        quad((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))
    if d0 > 0.02:
        quad((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0))
    quad((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))
    quad((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1))
    quad((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0))
    if d0 > 0.02:
        quad((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))


def add_face_quad(sc, fr, u0, u1, y0, y1, d, mat_name, uv_scale=2.0):
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def wpt(u, y):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    sc.mesh.add_quad_auto_uv(wpt(u0, y0), wpt(u1, y0), wpt(u1, y1), wpt(u0, y1), mat_name, uv_scale=uv_scale)


# ---------------------------------------------------------------------------
# Compact 6-tri framed windows with optional skip floors / center bay
# ---------------------------------------------------------------------------
def emit_compact_windows_ks(sc, bh, floors_cap=4, hero=False, skip_ground_face=None, tiny=False,
                            bays_scale=1.0, skip_floors_by_face=None, door_faces=None, min_face_L=3.6):
    """Compact framed THA7WindowAtlasDE windows + sills on all 4 faces.

    skip_floors_by_face: {face_key: set(floors)} - skip compact windows on those floors (balconies).
    door_faces: set(face_keys) - skip the center bay (when bays is odd) to clear entry doors.
    tiny: skip windows (used only for garages/sheds).
    """
    skip_floors_by_face = skip_floors_by_face or {}
    door_faces = door_faces or set()
    faces = [str(i) for i in range(4)]
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"])
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < min_face_L or tiny:
            continue
        is_prim = (fk == longest)
        bay_div = (3.4 if (is_prim and hero) else (4.6 if not is_prim else 3.8)) / bays_scale
        max_bays = (6 if hero else 5) if is_prim else (4 if hero else 3)
        if L < 4.2:
            max_bays = 2
            bay_div = 3.0
        bays = max(1, min(max_bays, int(round(L / bay_div))))
        wf = min(bh.floors, floors_cap if not hero else max(floors_cap, min(bh.floors, 6)))
        ws_ground = (fk == skip_ground_face)
        start_fl = 1 if ws_ground else 0
        y_base = float(fr["y_base"])
        y_top = float(fr["y_top"])
        fl_h = (y_top - y_base) / max(1, wf)
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]

        def pt_l(u, y, out_d):
            return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

        margin = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * margin)
        bay_w = span / max(1, bays)
        win_w = min(1.55, bay_w * 0.56)
        win_h = min(1.55, fl_h * 0.54)
        skip_fls = skip_floors_by_face.get(fk, set())
        do_door_skip = (fk in door_faces)
        for fl in range(start_fl, wf):
            if fl in skip_fls:
                continue
            cy = y_base + fl * fl_h + fl_h * 0.54
            y0 = max(y_base + 0.35, cy - win_h * 0.5)
            y1 = min(y_top - 0.28, cy + win_h * 0.5)
            if y1 - y0 < 0.45:
                continue
            for b in range(bays):
                if do_door_skip and bays % 2 == 1 and b == bays // 2:
                    continue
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
                    pt_l(u0, y0, 0.042), pt_l(u1, y0, 0.042),
                    pt_l(u1, y1, 0.042), pt_l(u0, y1, 0.042),
                    "THA7WindowAtlasDE", uv_scale=1.6,
                )
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.11, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.11, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.11, y0 - 0.06, 0.095),
                    pt_l(u0 - 0.11, y0 - 0.06, 0.095),
                    "WhiteFrameDE", uv_scale=2.0, force_up=True,
                )
    return longest


# ---------------------------------------------------------------------------
# Roof detail helpers (all winding-safe via _quad_out)
# ---------------------------------------------------------------------------
def ridge_axis_from_footprint(corners):
    c0, c1, c2, c3 = corners
    l01 = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
    l12 = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
    if l01 >= l12:
        return (c1[0] - c0[0]) / max(1e-6, l01), (c1[1] - c0[1]) / max(1e-6, l01), l01, l12
    return (c2[0] - c1[0]) / max(1e-6, l12), (c2[1] - c1[1]) / max(1e-6, l12), l12, l01


def add_roof_dormer(sc, bh, rx, rz, slope_sign, along_u, wall_mat, roof_mat,
                    win_mat="WhiteFrameDE", dw=None):
    """Gabled roof dormer perched on a pitched roof slope of building handle `bh`."""
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    L_long = max(bh.faces["0"]["L"], bh.faces["1"]["L"])
    L_short = min(bh.faces["0"]["L"], bh.faces["1"]["L"])
    half_span = 0.5 * L_short
    if half_span < 1.9:
        return False
    px, pz = -rz * slope_sign, rx * slope_sign   # down-slope horizontal

    y_eave = bh.eave_y - 0.10
    y_ridge = bh.eave_y + bh.roof_h
    d_off = 0.42 * half_span
    y_base = y_ridge - bh.roof_h * (d_off / half_span) + 0.10
    dw_use = dw if dw is not None else min(1.60, max(1.15, L_long * 0.062))
    dh_body = max(1.10, min(1.70, bh.roof_h * 0.58))
    dh_roof = 0.60
    depth = 1.80

    bx = cx + rx * along_u + px * d_off
    bz = cz + rz * along_u + pz * d_off

    def wpt(su, y, sd):
        return (bx + rx * su + px * sd, y, bz + rz * su + pz * sd)

    hw = dw_use * 0.5
    sd_back = -0.60
    sd_front = depth * 0.55
    y0 = y_base - 0.35
    y1 = y_base + dh_body
    inside = wpt(0.0, y_base + 0.4, -0.3)
    below = wpt(0.0, y0 - 1.0, 0.2)

    # Front wall
    _quad_out(sc, wpt(-hw, y0, sd_front), wpt(hw, y0, sd_front),
              wpt(hw, y1, sd_front), wpt(-hw, y1, sd_front), inside, wall_mat, uv_scale=2.0)
    # Cheeks
    _quad_out(sc, wpt(-hw, y0, sd_back), wpt(-hw, y0, sd_front),
              wpt(-hw, y1, sd_front), wpt(-hw, y1, sd_back), inside, wall_mat, uv_scale=2.0)
    _quad_out(sc, wpt(hw, y0, sd_front), wpt(hw, y0, sd_back),
              wpt(hw, y1, sd_back), wpt(hw, y1, sd_front), inside, wall_mat, uv_scale=2.0)
    # Dormer roof slopes
    y_peak = y1 + dh_roof
    sd_ov = 0.22
    _quad_out(sc, wpt(-hw - 0.12, y1 + 0.04, sd_back), wpt(-hw - 0.12, y1 + 0.04, sd_front + sd_ov),
              wpt(0.0, y_peak, sd_front + sd_ov), wpt(0.0, y_peak, sd_back), below, roof_mat, uv_scale=1.6)
    _quad_out(sc, wpt(hw + 0.12, y1 + 0.04, sd_front + sd_ov), wpt(hw + 0.12, y1 + 0.04, sd_back),
              wpt(0.0, y_peak, sd_back), wpt(0.0, y_peak, sd_front + sd_ov), below, roof_mat, uv_scale=1.6)
    # Gable triangle
    _tri_out(sc, wpt(-hw, y1, sd_front), wpt(hw, y1, sd_front), wpt(0.0, y_peak, sd_front),
             inside, wall_mat)
    # Dormer window (frame + glass + sill)
    gw = min(0.85, dw_use * 0.52)
    gh = min(0.88, dh_body * 0.70)
    gy0 = y_base + 0.18
    gy1 = gy0 + gh
    _quad_out(sc, wpt(-gw / 2 - 0.07, gy0 - 0.05, sd_front + 0.025), wpt(gw / 2 + 0.07, gy0 - 0.05, sd_front + 0.025),
              wpt(gw / 2 + 0.07, gy1 + 0.05, sd_front + 0.025), wpt(-gw / 2 - 0.07, gy1 + 0.05, sd_front + 0.025),
              inside, win_mat, uv_scale=2.0)
    _quad_out(sc, wpt(-gw / 2, gy0, sd_front + 0.042), wpt(gw / 2, gy0, sd_front + 0.042),
              wpt(gw / 2, gy1, sd_front + 0.042), wpt(-gw / 2, gy1, sd_front + 0.042),
              inside, "THA7WindowAtlasDE", uv_scale=1.6)
    _quad_out(sc, wpt(-gw / 2 - 0.09, gy0 - 0.06, sd_front + 0.03), wpt(gw / 2 + 0.09, gy0 - 0.06, sd_front + 0.03),
              wpt(gw / 2 + 0.09, gy0 - 0.06, sd_front + 0.10), wpt(-gw / 2 - 0.09, gy0 - 0.06, sd_front + 0.10),
              below, win_mat, uv_scale=2.0)
    return True


def add_chimney(sc, bh, rx, rz, along_u, perp_off, mat_name="stone_wall_de", width=0.62):
    """Masonry chimney stack piercing the roof with cap."""
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    px, pz = -rz, rx
    wx = cx + rx * along_u + px * perp_off
    wz = cz + rz * along_u + pz * perp_off
    y_top = bh.eave_y + bh.roof_h
    y_base = y_top - 1.15
    hw = width * 0.5

    def wpt(su, y, sd):
        return (wx + rx * su + px * sd, y, wz + rz * su + pz * sd)

    ctr = wpt(0.0, y_top - 0.4, 0.0)
    pts_lo = [wpt(-hw, y_base, -hw), wpt(hw, y_base, -hw), wpt(hw, y_base, hw), wpt(-hw, y_base, hw)]
    pts_hi = [wpt(-hw, y_top + 0.85, -hw), wpt(hw, y_top + 0.85, -hw),
              wpt(hw, y_top + 0.85, hw), wpt(-hw, y_top + 0.85, hw)]
    for i in range(4):
        j = (i + 1) % 4
        _quad_out(sc, pts_lo[i], pts_lo[j], pts_hi[j], pts_hi[i], ctr, mat_name, uv_scale=1.4)
    _quad_out(sc, pts_hi[0], pts_hi[1], pts_hi[2], pts_hi[3], wpt(0.0, y_base, 0.0), mat_name, uv_scale=1.4)
    # Crown cap
    cw = hw + 0.11
    yc = y_top + 0.85
    cap_lo = [wpt(-cw, yc, -cw), wpt(cw, yc, -cw), wpt(cw, yc, cw), wpt(-cw, yc, cw)]
    cap_hi = [wpt(-cw, yc + 0.16, -cw), wpt(cw, yc + 0.16, -cw),
              wpt(cw, yc + 0.16, cw), wpt(-cw, yc + 0.16, cw)]
    ctr_c = wpt(0.0, yc, 0.0)
    for i in range(4):
        j = (i + 1) % 4
        _quad_out(sc, cap_lo[i], cap_lo[j], cap_hi[j], cap_hi[i], ctr_c, "plinth_dark_de", uv_scale=1.4)
    _quad_out(sc, cap_hi[0], cap_hi[1], cap_hi[2], cap_hi[3], cap_lo[0], "plinth_dark_de", uv_scale=1.4)


def add_skylight(sc, bh, rx, rz, along_u, perp_off, w=0.85, h=1.05):
    """Flat glass rooflight seated on the roof slope."""
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    px, pz = -rz, rx
    L_short = min(bh.faces["0"]["L"], bh.faces["1"]["L"])
    y_ridge = bh.eave_y + bh.roof_h
    y_eave = bh.eave_y - 0.10
    slope = (y_ridge - y_eave) / max(0.5, 0.5 * L_short)
    d_frac = abs(perp_off) / max(0.5, 0.5 * L_short)
    if d_frac > 0.90:
        return
    wx = cx + rx * along_u + px * perp_off
    wz = cz + rz * along_u + pz * perp_off
    y = y_ridge - bh.roof_h * min(1.0, d_frac) + 0.10
    dy_along = slope * 0.5 * h

    def wpt(su, yv, sd):
        return (wx + rx * su + px * sd, yv, wz + rz * su + pz * sd)

    below = wpt(0.0, y - 0.8, 0.0)
    _quad_out(sc, wpt(-w / 2, y - dy_along, -h / 2), wpt(w / 2, y - dy_along, -h / 2),
              wpt(w / 2, y + dy_along, h / 2), wpt(-w / 2, y + dy_along, h / 2),
              below, "plinth_dark_de", uv_scale=2.0)
    _quad_out(sc, wpt(-w / 2 + 0.09, y - dy_along * 0.85 + 0.05, -h / 2 + 0.09),
              wpt(w / 2 - 0.09, y - dy_along * 0.85 + 0.05, -h / 2 + 0.09),
              wpt(w / 2 - 0.09, y + dy_along * 0.85 + 0.05, h / 2 - 0.09),
              wpt(-w / 2 + 0.09, y + dy_along * 0.85 + 0.05, h / 2 - 0.09),
              below, "THA7WindowAtlasDE", uv_scale=1.6)


def add_eave_gutter(sc, bh, rx, rz, half_len):
    """Galvanized rain gutter along both eaves + corner downspouts."""
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    px, pz = -rz, rx
    L_short = min(bh.faces["0"]["L"], bh.faces["1"]["L"])
    y_e = bh.eave_y - 0.12
    ctr = (cx, y_e, cz)
    for sgn in (-1.0, 1.0):
        d = sgn * (0.5 * L_short + 0.30)

        def wpt(su, y):
            return (cx + rx * su + px * d, y, cz + rz * su + pz * d)

        # Front strip + top lip
        _quad_out(sc, wpt(-half_len, y_e - 0.11), wpt(half_len, y_e - 0.11),
                  wpt(half_len, y_e), wpt(-half_len, y_e), ctr, "GalvSteelDE", uv_scale=3.0)
        _quad_out(sc, wpt(-half_len, y_e), wpt(half_len, y_e),
                  wpt(half_len, y_e + 0.10), wpt(-half_len, y_e + 0.10), ctr, "GalvSteelDE", uv_scale=3.0)
        # Downspout boxes near both ends
        for su_end in (half_len - 0.25, -half_len + 0.25):
            gx = cx + rx * su_end + px * (d + sgn * 0.10)
            gz = cz + rz * su_end + pz * (d + sgn * 0.10)
            l0 = sc.to_local(gx, bh.plinth_top_y - 0.1, gz)
            l1 = sc.to_local(gx, y_e - 0.05, gz)
            sc.mesh.add_box_world((l0[0] - 0.045, l0[1] - 0.045, l0[2] - 0.045),
                                  (l1[0] + 0.045, l1[1] + 0.045, l1[2] + 0.045),
                                  "GalvSteelDE", uv_scale=2.0)


def add_timber_accent(sc, fr, y0, y1, posts=4, rail=True):
    """Dark timber Fachwerk posts + diagonal braces + horizontal beam on a facade face."""
    L = float(fr["L"])
    if L < 3.6:
        return
    d = 0.075
    frame_mat = "plinth_dark_de"
    for yy in (y0, y1 - 0.16):
        add_face_box(sc, fr, 0.05, L - 0.05, yy, yy + 0.16, 0.0, d, frame_mat, uv_scale=1.5)
    for i in range(posts):
        u = 0.10 + (L - 0.20) * i / max(1, posts - 1)
        add_face_box(sc, fr, max(0.05, u - 0.08), min(L - 0.05, u + 0.08), y0, y1, 0.0, d + 0.01, frame_mat, uv_scale=1.5)
    if rail and posts >= 2 and (y1 - y0) > 1.1:
        bay = (L - 0.20) / max(1, posts - 1)
        h_span = min(bay * 0.75, (y1 - y0) * 0.55)
        bw = 0.09
        for side in (0, 1):
            if side == 0:
                x_a, y_a = 0.16, y0 + 0.16
                x_b, y_b = 0.16 + h_span, y0 + 0.16 + h_span
            else:
                x_a, y_a = L - 0.16, y0 + 0.16
                x_b, y_b = L - 0.16 - h_span, y0 + 0.16 + h_span
            p0 = sc.to_local(fr["p0"][0] + fr["ux"] * x_a + fr["nx"] * (d + 0.015), y_a,
                             fr["p0"][1] + fr["uz"] * x_a + fr["nz"] * (d + 0.015))
            p1 = sc.to_local(fr["p0"][0] + fr["ux"] * x_b + fr["nx"] * (d + 0.015), y_b,
                             fr["p0"][1] + fr["uz"] * x_b + fr["nz"] * (d + 0.015))
            dx, dz = p1[0] - p0[0], p1[2] - p0[2]
            bl = math.hypot(dx, dz) or 1.0
            ox, oz = dz / bl * bw * 0.5, -dx / bl * bw * 0.5
            ra = (p0[0] - ox, p0[1], p0[2] - oz)
            rb = (p1[0] - ox, p1[1], p1[2] - oz)
            rc = (p1[0] + ox, p1[1], p1[2] + oz)
            rd = (p0[0] + ox, p0[1], p0[2] + oz)
            sc.mesh.add_quad_auto_uv(ra, rb, rc, rd, frame_mat, uv_scale=1.5)
            sc.mesh.add_quad_auto_uv(rd, rc, rb, ra, frame_mat, uv_scale=1.5)


def add_custom_sign_mat(sc, text, bg_rgb=(72, 12, 12), fg_rgb=(248, 240, 220), border_rgb=(206, 168, 92), w=768, h=96):
    """Crisp PIL-rendered bold fascia texture (baseline SOF0 JPEG) registered on scene.mat_bank."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_Inn_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}|{border_rgb}|{w}x{h}".encode("utf-8")).hexdigest()[:8]
    cache_dir = getattr(sc.mat_bank, "cache_dir", "/tmp")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        im = Image.new("RGB", (w, h), bg_rgb)
        dr = ImageDraw.Draw(im)
        # Double gold-cream border
        dr.rectangle([4, 4, w - 5, h - 5], outline=border_rgb, width=5)
        dr.rectangle([13, 13, w - 14, h - 14], outline=fg_rgb, width=2)
        font = None
        for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                   "/usr/share/fonts/noto/NotoSerif-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font = ImageFont.truetype(fp, 50 if len(text) <= 22 else 40)
                    break
                except Exception:
                    pass
        if font is None:
            font = ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((w - tw) // 2 - bb[0], (h - th) // 2 - bb[1]), text, font=font, fill=fg_rgb)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_valley_box_gutter(sc, p0, p1, y_top, half_width=0.55, height=0.36, mat="GalvSteelDE"):
    """Linear galvanized roof valley gutter/flashing box running from world (x,z) p0 -> p1."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 0.5:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = float(half_width)
    hh = float(height)
    y0 = y_top - hh * 0.55
    y1 = y_top + hh * 0.45
    # Build box segments along the line (supports slight slope in y via per-segment quads)
    nseg = max(1, int(math.ceil(L / 4.0)))
    for s in range(nseg):
        ta, tb = s / float(nseg), (s + 1) / float(nseg)
        xa, za = p0[0] + dx * ta, p0[1] + dz * ta
        xb, zb = p0[0] + dx * tb, p0[1] + dz * tb
        # 4 bottom corners + 4 top corners
        ab = [(xa - nx * hw, y0, za - nz * hw), (xa + nx * hw, y0, za + nz * hw),
              (xb + nx * hw, y0, zb + nz * hw), (xb - nx * hw, y0, zb - nz * hw)]
        at = [(p[0], y1, p[2]) for p in ab]
        ctr = (0.5 * (xa + xb), (y0 + y1) * 0.5, 0.5 * (za + zb))
        # bottom (faces down)
        _quad_out(sc, ab[0], ab[1], ab[2], ab[3], (ctr[0], y1 + 2.0, ctr[2]), "plinth_dark_de", uv_scale=2.0)
        # top trough (galvanized)
        _quad_out(sc, at[0], at[1], at[2], at[3], (ctr[0], y0 - 2.0, ctr[2]), mat, uv_scale=2.0)
        # 4 sides (galvanized outer, dark upstands on inner sides)
        _quad_out(sc, ab[0], ab[3], at[3], at[0], ctr, "plinth_dark_de", uv_scale=2.0)
        _quad_out(sc, ab[1], ab[2], at[2], at[1], ctr, "plinth_dark_de", uv_scale=2.0)
        _quad_out(sc, ab[0], ab[1], at[1], at[0], ctr, mat, uv_scale=2.0)
        _quad_out(sc, ab[3], ab[2], at[2], at[3], ctr, mat, uv_scale=2.0)
    # Raised side flashing upstands (dark lead/anthracite) along both edges
    for sgn in (-1.0, 1.0):
        wx0 = ((0.5 * L) * ux) + (sgn * (hw + 0.05)) * nx
        wz0 = ((0.5 * L) * uz) + (sgn * (hw + 0.05)) * nz
        mx, mz = p0[0] + wx0, p0[1] + wz0
        # axis-aligned small upstand segments along length
        for s in range(nseg):
            ta, tb = s / float(nseg), (s + 1) / float(nseg)
            xa, za = p0[0] + dx * ta + sgn * (hw + 0.05) * nx, p0[1] + dz * ta + sgn * (hw + 0.05) * nz
            xb, zb = p0[0] + dx * tb + sgn * (hw + 0.05) * nx, p0[1] + dz * tb + sgn * (hw + 0.05) * nz
            px, pz = -nz * 0.06, nx * 0.06
            lo = [(xa - px, y1 - 0.06, za - pz), (xa + px, y1 - 0.06, za + pz),
                  (xb + px, y1 - 0.06, zb + pz), (xb - px, y1 - 0.06, zb - pz)]
            hi = [(p[0], y1 + 0.24, p[2]) for p in lo]
            cc = ((xa + xb) * 0.5, y1, (za + zb) * 0.5)
            _quad_out(sc, lo[0], lo[1], hi[1], hi[0], cc, "plinth_dark_de", uv_scale=1.8)
            _quad_out(sc, lo[1], lo[2], hi[2], hi[1], cc, "plinth_dark_de", uv_scale=1.8)
            _quad_out(sc, lo[2], lo[3], hi[3], hi[2], cc, "plinth_dark_de", uv_scale=1.8)
            _quad_out(sc, lo[3], lo[0], hi[0], hi[3], cc, "plinth_dark_de", uv_scale=1.8)
            _quad_out(sc, hi[0], hi[1], hi[2], hi[3], (cc[0], y1 - 2.0, cc[2]), "plinth_dark_de", uv_scale=1.8)
    return True


def add_front_yard_fence(sc, p0, p1, height=1.02, post_step=2.4, pad=0.35):
    """Low German garden timber-slat/picket fence with concrete posts along a clear yard line."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    n = max(3, int(L / 0.8))
    for k in range(n + 1):
        t = k / float(n)
        x = p0[0] + dx * t
        z = p0[1] + dz * t
        if not (bbox[0] + 1.5 <= x <= bbox[1] - 1.5 and bbox[2] + 1.5 <= z <= bbox[3] - 1.5):
            return False
        if sc.is_asphalt(x, z) or sc.is_asphalt(x + uz * pad, z - ux * pad) or sc.is_asphalt(x - uz * pad, z + ux * pad):
            return False
    # posts + rails + vertical slats (compact boxes in world)
    n_posts = max(2, int(round(L / post_step)) + 1)
    for i in range(n_posts):
        t = i / float(max(1, n_posts - 1))
        x = p0[0] + dx * t
        z = p0[1] + dz * t
        gy = sc.ground_y(x, z)
        l0 = sc.to_local(x, gy - 0.25, z)
        l1 = sc.to_local(x, gy + height + 0.08, z)
        sc.mesh.add_box_world((l0[0] - 0.07, min(l0[1], l1[1]), l0[2] - 0.07),
                              (l0[0] + 0.07, max(l0[1], l1[1]), l0[2] + 0.07), "plinth_dark_de", uv_scale=1.8)
    # horizontal timber rails (2)
    n_seg = max(1, int(math.ceil(L / 3.0)))
    for s in range(n_seg):
        ta, tb = s / float(n_seg), (s + 1) / float(n_seg)
        xa, za = p0[0] + dx * ta, p0[1] + dz * ta
        xb, zb = p0[0] + dx * tb, p0[1] + dz * tb
        ga, gb = sc.ground_y(xa, za), sc.ground_y(xb, zb)
        for yr, thk in ((0.84, 0.09), (0.34, 0.09)):
            pa = sc.to_local(xa, ga + yr, za)
            pb = sc.to_local(xb, gb + yr, zb)
            # use cylinder or thin quad-ribbon box: add_prism_world along 4 corners
            wx0, wz0 = -uz * 0.045, ux * 0.045
            pts = [(xa - wx0, za - wz0), (xb - wx0, zb - wz0), (xb + wx0, zb + wz0), (xa + wx0, za + wz0)]
            # note: non-planar if ga!=gb; emit two quads (outer + top)
            y_a = ga + yr
            y_b = gb + yr
            qa0 = sc.to_local(xa - wx0, y_a - thk * 0.5, za - wz0)
            qa1 = sc.to_local(xa + wx0, y_a - thk * 0.5, za + wz0)
            qa2 = sc.to_local(xa - wx0, y_a + thk * 0.5, za - wz0)
            qa3 = sc.to_local(xa + wx0, y_a + thk * 0.5, za + wz0)
            qb0 = sc.to_local(xb - wx0, y_b - thk * 0.5, zb - wz0)
            qb1 = sc.to_local(xb + wx0, y_b - thk * 0.5, zb + wz0)
            qb2 = sc.to_local(xb - wx0, y_b + thk * 0.5, zb - wz0)
            qb3 = sc.to_local(xb + wx0, y_b + thk * 0.5, zb + wz0)
            for q in ((qa0, qa1, qb1, qb0), (qa2, qa3, qb3, qb2), (qa0, qb0, qb2, qa2), (qa1, qb1, qb3, qa3)):
                sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "plinth_dark_de", uv_scale=1.5)
                sc.mesh.add_quad_auto_uv(q[3], q[2], q[1], q[0], "plinth_dark_de", uv_scale=1.5)
    # vertical picket slats every 0.85 m (compact)
    n_slats = max(2, int(L / 0.85))
    for i in range(1, n_slats):
        t = i / float(n_slats)
        x = p0[0] + dx * t
        z = p0[1] + dz * t
        gy = sc.ground_y(x, z)
        l0 = sc.to_local(x, gy + 0.08, z)
        l1 = sc.to_local(x, gy + height - 0.04, z)
        sc.mesh.add_box_world((l0[0] - 0.035, min(l0[1], l1[1]), l0[2] - 0.035),
                              (l0[0] + 0.035, max(l0[1], l1[1]), l0[2] + 0.035), "plinth_dark_de", uv_scale=1.5)
    return True


def add_waste_bin(sc, x, z, yaw_deg=0.0):
    """Cylindrical German municipal waste bin (anthracite body + galvanized lid) on a clear verge spot."""
    spot = find_prop_spot(sc, x, z, hl=0.30, hw=0.30, max_r=8.0)
    if spot is None:
        return False
    wx, wz = spot
    gy = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.35)
    l0 = sc.to_local(wx, gy - 0.10, wz)
    l_mid = sc.to_local(wx, gy + 0.82, wz)
    l_top = sc.to_local(wx, gy + 0.96, wz)
    # main body cylinder
    sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l_mid[2], 0.27, "plinth_dark_de", segs=10, cap_top=False)
    # lid slightly wider
    sc.mesh.add_cylinder_world(l_mid[0], l_mid[1], l_mid[2], l_top[2], 0.30, "GalvSteelDE", segs=10, cap_top=True)
    # dark opening slot collar
    l_m2 = sc.to_local(wx, gy + 0.77, wz)
    sc.mesh.add_cylinder_world(l_m2[0], l_m2[1], l_m2[2], l_mid[2] + 0.01, 0.24, "DarkMetalFrameDE", segs=10, cap_top=True)
    return True


def add_bay_window(sc, fr, u_center, y0, y1, width=1.7, out_d=0.52, wall_mat="plaster_cream_de", roof_mat="roof_slate_de"):
    """Proud 3D German Erker / bay window + mini pitched cap on a facade face."""
    L = float(fr["L"])
    hw = width * 0.5
    u0, u1 = u_center - hw, u_center + hw
    # 3D bay box (sides + front + top cap slope)
    add_face_box(sc, fr, u0 + 0.08, u1 - 0.08, y0, y1, 0.0, out_d, wall_mat, uv_scale=2.0)
    # Window panes (front face + both angled sides)
    win_h = y1 - y0 - 0.55
    wy0 = y0 + 0.35
    wy1 = wy0 + win_h
    # front frame + glass sitting on outer bay face
    add_face_box(sc, fr, u0 + 0.16, u1 - 0.16, wy0 - 0.08, wy1 + 0.08, out_d, out_d + 0.03, "WhiteFrameDE", uv_scale=2.0)
    add_face_box(sc, fr, u0 + 0.24, u1 - 0.24, wy0, wy1, out_d + 0.03, out_d + 0.05, "THA7WindowAtlasDE", uv_scale=1.6)
    # sill
    add_face_box(sc, fr, u0 + 0.10, u1 - 0.10, wy0 - 0.10, wy0 - 0.04, out_d, out_d + 0.10, "granite_de", uv_scale=2.0)
    # mini hipped/pitched slate hood over bay
    add_face_box(sc, fr, u0 - 0.12, u1 + 0.12, y1, y1 + 0.10, 0.0, out_d + 0.12, roof_mat, uv_scale=1.8)
    add_face_box(sc, fr, u0 - 0.02, u1 + 0.02, y1 + 0.10, y1 + 0.34, 0.0, out_d * 0.55, roof_mat, uv_scale=1.8)
    return True


# ---------------------------------------------------------------------------
# Cycle 4: yard/garage/roof/prop detail helpers
# ---------------------------------------------------------------------------
def add_small_box_rot(sc, cx, cz, y0, y1, sx, sz, yaw_deg, mat_name, uv_scale=1.8):
    """Compact rotated 3D box (5 faces, skip bottom) centered at (cx, cz)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    hx, hz = sx * 0.5, sz * 0.5

    def pw(lx, lz, y):
        return (cx + lx * c - lz * s, y, cz + lx * s + lz * c)

    bot = [pw(-hx, -hz, y0), pw(hx, -hz, y0), pw(hx, hz, y0), pw(-hx, hz, y0)]
    top = [pw(-hx, -hz, y1), pw(hx, -hz, y1), pw(hx, hz, y1), pw(-hx, hz, y1)]
    ctr = (cx, 0.5 * (y0 + y1), cz)
    for i in range(4):
        j = (i + 1) % 4
        _quad_out(sc, bot[i], bot[j], top[j], top[i], ctr, mat_name, uv_scale=uv_scale)
    _quad_out(sc, top[0], top[1], top[2], top[3], (cx, y0 - 1.0, cz), mat_name, uv_scale=uv_scale)


def add_letterbox(sc, x, z, yaw_deg=0.0):
    """Compact German roadside Briefkasten on pedestal (buried skirt, 0 road hits)."""
    if sc.is_asphalt(x, z):
        return False
    if not (bbox[0] + 1.0 <= x <= bbox[1] - 1.0 and bbox[2] + 1.0 <= z <= bbox[3] - 1.0):
        return False
    for ox, oz in ((0.38, 0), (-0.38, 0), (0, 0.38), (0, -0.38)):
        if sc.is_asphalt(x + ox, z + oz):
            return False
    gmin = footprint_min_ground_y(sc.fsb, x, z, footprint_r=0.35)
    y0 = gmin - 0.35
    # Dark pedestal post + concrete foot collar
    add_small_box_rot(sc, x, z, y0, gmin + 0.72, 0.16, 0.16, yaw_deg, "plinth_dark_de", uv_scale=1.6)
    add_small_box_rot(sc, x, z, gmin + 0.72, gmin + 1.04, 0.38, 0.28, yaw_deg, "DarkMetalFrameDE", uv_scale=1.6)
    # Pitched hood cap
    add_small_box_rot(sc, x, z, gmin + 1.04, gmin + 1.10, 0.44, 0.34, yaw_deg, "plinth_dark_de", uv_scale=1.6)
    # Mail slot lip + red collection flag
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    fx, fz = x + (-0.195 * s), z + (0.195 * c)  # rotated -Z face offset
    add_small_box_rot(sc, fx, fz, gmin + 0.93, gmin + 0.965, 0.24, 0.03, yaw_deg, "RedSteelDE", uv_scale=1.4)
    add_small_box_rot(sc, x + 0.17 * c, z + 0.17 * s, gmin + 0.84, gmin + 1.02, 0.055, 0.14, yaw_deg, "RedSteelDE", uv_scale=1.4)
    return True


def add_garden_bench_compact(sc, x, z, yaw_deg=0.0, length=1.65):
    """Compact hillside timber garden bench: 2 dark steel frame legs + 3 warm timber slats + 2 back slats.
    (~170 verts vs ~1,344 for the full street bench — used where GLB headroom is tight.)"""
    spot = find_prop_spot(sc, x, z, hl=length * 0.5, hw=0.40, pad=0.30, max_r=6.0)
    if spot is None:
        return False
    wx, wz = spot
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.75)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def wpt(lx, ly):
        return (wx + lx * c - ly * s, wz + lx * s + ly * c)

    hl = length * 0.5
    # 2 steel side frames (buried skirts) + 2 legs each side
    for fx in (-hl + 0.14, hl - 0.14):
        for fy in (-0.24, 0.20):
            px, pz = wpt(fx, fy)
            gy = sc.ground_y(px, pz)
            add_small_box_rot(sc, px, pz, gy - 0.25, gy + 0.44, 0.07, 0.07, yaw_deg, "GalvSteelDE", uv_scale=1.6)
        # side seat rail
        px, pz = wpt(fx, 0.0)
        gy = sc.ground_y(px, pz)
        add_small_box_rot(sc, px, pz, gy + 0.40, gy + 0.46, 0.06, 0.56, yaw_deg, "GalvSteelDE", uv_scale=1.6)
        # angled back upright (stepped 2 boxes)
        px, pz = wpt(fx, 0.29)
        gy = sc.ground_y(px, pz)
        add_small_box_rot(sc, px, pz, gy + 0.44, gy + 0.90, 0.055, 0.075, yaw_deg, "GalvSteelDE", uv_scale=1.6)
    # 3 timber seat slats + 2 backrest slats
    cx, cz = wpt(0.0, 0.0)
    gy_c = sc.ground_y(cx, cz)
    for fy, wdt in ((-0.16, 0.12), (0.0, 0.12), (0.16, 0.12)):
        px, pz = wpt(0.0, fy)
        gy = sc.ground_y(px, pz)
        add_small_box_rot(sc, px, pz, max(gy_c, gy) + 0.455, max(gy_c, gy) + 0.50, length, wdt, yaw_deg, "block_warm_de", uv_scale=1.4)
    for y_off, fy in ((0.62, 0.30), (0.78, 0.30)):
        px, pz = wpt(0.0, fy)
        add_small_box_rot(sc, px, pz, gy_c + y_off, gy_c + y_off + 0.11, length, 0.045, yaw_deg, "block_warm_de", uv_scale=1.4)
    return True


# ---------------------------------------------------------------------------
# Cycle 5: monument sign, garden planter beds, bollard lamps & hip roof vents
# ---------------------------------------------------------------------------
def add_monument_sign_mat(sc, line1="SCHLOSSHOTEL", line2="MOUNTAINPARK", w=768, h=256):
    """Crisp PIL two-line dark-stone / brushed-steel hotel monument sign texture (baseline SOF0 JPEG)."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_Monument_" + hashlib.md5(f"{line1}|{line2}|{w}x{h}".encode("utf-8")).hexdigest()[:8]
    cache_dir = getattr(sc.mat_bank, "cache_dir", "/tmp")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        bg = (24, 30, 37)
        steel = (168, 174, 180)
        cream = (244, 238, 220)
        gold = (214, 178, 104)
        im = Image.new("RGB", (w, h), bg)
        dr = ImageDraw.Draw(im)
        # Brushed-steel outer frame + fine gold inner rule
        dr.rectangle([2, 2, w - 3, h - 3], outline=steel, width=10)
        dr.rectangle([18, 18, w - 19, h - 19], outline=gold, width=3)

        def _font(sz, bold=True):
            for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
                       "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                       "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        return ImageFont.truetype(fp, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        def _text_tracked(y, text, font, fill, tracking):
            widths = []
            for ch in text:
                bb = dr.textbbox((0, 0), ch, font=font)
                widths.append(bb[2] - bb[0])
            total = sum(widths) + tracking * (len(text) - 1)
            x = (w - total) * 0.5
            bb0 = dr.textbbox((0, 0), text, font=font)
            for ch, cw in zip(text, widths):
                dr.text((x, y - bb0[1]), ch, font=font, fill=fill)
                x += cw + tracking

        _text_tracked(42, line1, _font(50, True), gold, 14)
        # Thin divider rule with center diamond
        dr.line([(w * 0.22, 118), (w * 0.5 - 16, 118)], fill=steel, width=3)
        dr.line([(w * 0.5 + 16, 118), (w * 0.78, 118)], fill=steel, width=3)
        dr.polygon([(w * 0.5, 108), (w * 0.5 + 10, 118), (w * 0.5, 128), (w * 0.5 - 10, 118)], fill=gold)
        _text_tracked(136, line2, _font(78, True), cream, 6)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_nd_wayfinding_mat(sc, w=384, h=384):
    """Crisp PIL wayfinding stele texture for Neu Drusel / Habichtswaldsteig / Bergpark."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_ND_Stele_" + hashlib.md5(b"ks067_nd_stele_v1_384").hexdigest()[:8]
    cache_dir = getattr(sc.mat_bank, "cache_dir", "/tmp")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        bg = (26, 58, 48)
        cream = (246, 240, 222)
        gold = (224, 184, 104)
        im = Image.new("RGB", (w, h), bg)
        dr = ImageDraw.Draw(im)

        def _font(sz, bold=True):
            for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
                       "/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
                       "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        return ImageFont.truetype(fp, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        def txt_c(x0, y0, x1, y1, txt, font, fill):
            bb = dr.textbbox((0, 0), txt, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), txt, font=font, fill=fill)

        dr.rectangle([2, 2, w - 3, h - 3], outline=(18, 34, 28), width=8)
        dr.rectangle([14, 14, w - 15, h - 15], outline=gold, width=3)
        txt_c(18, 22, w - 18, 68, "HABICHTSWALDSTEIG", _font(27, True), gold)
        txt_c(18, 66, w - 18, 104, "Neue Drusel  ·  Im Druseltal", _font(19, True), cream)
        dr.line([(26, 114), (w - 26, 114)], fill=(160, 190, 168), width=2)
        rows = [
            ("Bergpark Wilhelmshöhe", "UNESCO Weltkultur- & Naturerbe", "2,4 km"),
            ("Herkules  /  Löwenburg", "Oktogon  ·  Wasserachse", "4,1 km"),
            ("Schlosshotel MountainPark", "Hotel & Restaurant", "1,6 km"),
            ("Alte Drusel  ·  Bus 110 / 114", "NVV Haltestelle", "900 m"),
            ("Hohes Gras  ·  Bismarckturm", "Habichtswaldsteig", "7,8 km"),
        ]
        y = 126
        for t1, t2, dist in rows:
            dr.rectangle([22, y, w - 23, y + 44], fill=(34, 72, 58), outline=(120, 156, 132))
            dr.rectangle([22, y, 32, y + 44], fill=gold)
            dr.text((42, y + 4), t1, font=_font(16, True), fill=cream)
            dr.text((42, y + 24), t2, font=_font(12, False), fill=(196, 216, 200))
            dr.text((w - 92, y + 12), dist, font=_font(14, True), fill=gold)
            y += 48
        dr.rectangle([22, h - 44, w - 23, h - 20], fill=(16, 38, 30))
        txt_c(22, h - 44, w - 23, h - 21, "KASSEL  ·  BAD WILHELMSHÖHE", _font(14, True), cream)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_wayfinding_stele(sc, x, z, yaw_deg=0.0, height=2.10):
    """Grounded dark-steel & brushed-steel German wayfinding stele with double-sided map panel."""
    probe = ((x, z), (x + 0.45, z), (x - 0.45, z), (x, z + 0.25), (x, z - 0.25))
    for qx, qz in probe:
        if sc.is_asphalt(qx, qz):
            return False
    if not (bbox[0] + 1.2 <= x <= bbox[1] - 1.2 and bbox[2] + 1.2 <= z <= bbox[3] - 1.2):
        return False
    gmin = footprint_min_ground_y(sc.fsb, x, z, footprint_r=0.6)
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def wpt(lx, lz):
        return (x + lx * c - lz * s, z + lx * s + lz * c)

    # Concrete plinth + dark steel pylon body (buried skirt) + brushed-steel cap
    add_small_box_rot(sc, x, z, gmin - 0.35, gmin + 0.22, 1.02, 0.34, yaw_deg, "granite_de", uv_scale=1.8)
    add_small_box_rot(sc, x, z, gmin + 0.22, gmin + height, 0.88, 0.20, yaw_deg, "plinth_dark_de", uv_scale=1.8)
    add_small_box_rot(sc, x, z, gmin + height, gmin + height + 0.08, 0.96, 0.26, yaw_deg, "GalvSteelDE", uv_scale=1.8)
    mat_key = add_nd_wayfinding_mat(sc)
    hw, h0, h1 = 0.40, 0.36, height - 0.10

    def lpt(lx, lz, yv):
        wx, wz = wpt(lx, lz)
        return (wx, yv, wz)

    for sgn in (1.0, -1.0):  # front + back faces
        off = 0.106 * sgn
        p_bl = lpt(-hw * sgn, off, gmin + h0)
        p_br = lpt(hw * sgn, off, gmin + h0)
        p_tr = lpt(hw * sgn, off, gmin + h1)
        p_tl = lpt(-hw * sgn, off, gmin + h1)
        add_flat_panel(sc, p_bl, p_br, p_tr, p_tl, (0.0, 0.0, 1.0, 1.0), mat_key)
    return True


def add_garden_planter(sc, p0, p1, width=0.85, wall_h=0.46, wall_mat="stone_wall_de",
                       shrub_h=0.50, top_y=None, seed=1, avoid_boxes=None, with_shrub=True, card_scale=1.0):
    """Low raised stone/ granite garden planter bed with dark soil cap and ornamental shrub cards."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 0.9 or width < 0.45:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = width * 0.5
    corners = [
        (p0[0] + nx * hw, p0[1] + nz * hw), (p1[0] + nx * hw, p1[1] + nz * hw),
        (p1[0] - nx * hw, p1[1] - nz * hw), (p0[0] - nx * hw, p0[1] - nz * hw),
    ]
    pts = corners + [(p0[0], p0[1]), (p1[0], p1[1]),
                     (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))]
    for wx, wz in pts:
        if not (bbox[0] + 1.0 <= wx <= bbox[1] - 1.0 and bbox[2] + 1.0 <= wz <= bbox[3] - 1.0):
            return False
        if sc.is_asphalt(wx, wz):
            return False
        if avoid_boxes:
            for bx0, bx1, bz0, bz1 in avoid_boxes:
                if bx0 - 0.12 <= wx <= bx1 + 0.12 and bz0 - 0.12 <= wz <= bz1 + 0.12:
                    return False
    gs = [sc.ground_y(x, z) for x, z in corners] + [sc.ground_y(p0[0], p0[1]), sc.ground_y(p1[0], p1[1])]
    gmin, gmax = min(gs), max(gs)
    y_top = (float(top_y) + float(wall_h)) if top_y is not None else (gmax + float(wall_h))
    if (y_top - gmin > 1.65) or (y_top - gmax > 0.90) or (y_top < gmax + 0.18):
        return False
    y_bot = gmin - 0.35
    cx, cz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    yaw = math.degrees(math.atan2(uz, ux))
    add_small_box_rot(sc, cx, cz, y_bot, y_top, L, width, yaw, wall_mat, uv_scale=1.8)
    # Granite coping lip + dark soil bed
    add_small_box_rot(sc, cx, cz, y_top, y_top + 0.055, L + 0.08, width + 0.08, yaw, "granite_de", uv_scale=1.8)
    add_small_box_rot(sc, cx, cz, y_top + 0.055, y_top + 0.085, L - 0.22, width - 0.22, yaw, "plinth_dark_de", uv_scale=1.6)
    if with_shrub:
        rng = random.Random(int(seed))
        n_st = max(2, int(round(L / 0.62)))
        for i in range(n_st + 1):
            su = -0.5 * L + 0.24 + (L - 0.48) * i / max(1, n_st)
            for k in range(2):
                du = rng.uniform(-0.18, 0.18) * (width / 0.85)
                wx = cx + ux * su + nx * du
                wz = cz + uz * su + nz * du
                ang = rng.uniform(0.0, math.pi)
                u_vec = (math.cos(ang), math.sin(ang), 0.0)
                v_vec = (0.0, 0.0, 1.0)
                ch = float(shrub_h) * rng.uniform(0.84, 1.10)
                c_loc = sc.to_local(wx, y_top + 0.09 + ch * 0.44, wz)
                mat_c = "BotanicalLeafMaskDE" if ((i + k) % 3 != 0) else "BotanicalLeafDarkDE"
                sc.add_foliage_card(c_loc, u_vec, v_vec, max(0.34 * card_scale, ch * 0.62 * card_scale),
                                    max(0.30 * card_scale, ch * 0.52 * card_scale), mat_name=mat_c)
    return True


def add_terrace_planter(sc, p0, p1, width=0.64, wall_h=0.34, top_y=None, wall_mat="stone_wall_de",
                        shrub_h=0.40, seed=1):
    """Low raised weathered-stone planter kerb seated directly ON an elevated stone terrace deck.
    (Cycle 7: the standard add_garden_planter terrain-gap check rejected upper-deck beds.)"""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 0.9 or width < 0.45:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = width * 0.5
    corners = [
        (p0[0] + nx * hw, p0[1] + nz * hw), (p1[0] + nx * hw, p1[1] + nz * hw),
        (p1[0] - nx * hw, p1[1] - nz * hw), (p0[0] - nx * hw, p0[1] - nz * hw),
    ]
    for wx, wz in corners + [(p0[0], p0[1]), (p1[0], p1[1]), (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))]:
        if sc.is_asphalt(wx, wz):
            return False
    y0 = float(top_y) if top_y is not None else max(sc.ground_y(x, z) for x, z in corners)
    y_top = y0 + float(wall_h)
    cx, cz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    yaw = math.degrees(math.atan2(uz, ux))
    # Box skirts 0.26 m down into the terrace slab so it is structurally seated on the deck
    add_small_box_rot(sc, cx, cz, y0 - 0.26, y_top, L, width, yaw, wall_mat, uv_scale=1.8)
    add_small_box_rot(sc, cx, cz, y_top, y_top + 0.05, L + 0.08, width + 0.08, yaw, "granite_de", uv_scale=1.8)
    add_small_box_rot(sc, cx, cz, y_top + 0.05, y_top + 0.078, L - 0.22, width - 0.22, yaw, "plinth_dark_de", uv_scale=1.6)
    rng = random.Random(int(seed))
    n_st = max(2, int(round(L / 0.62)))
    for i in range(n_st + 1):
        su = -0.5 * L + 0.24 + (L - 0.48) * i / max(1, n_st)
        for k in range(2):
            du = rng.uniform(-0.18, 0.18) * (width / 0.85)
            wx = cx + ux * su + nx * du
            wz = cz + uz * su + nz * du
            ang = rng.uniform(0.0, math.pi)
            u_vec = (math.cos(ang), math.sin(ang), 0.0)
            v_vec = (0.0, 0.0, 1.0)
            ch = float(shrub_h) * rng.uniform(0.84, 1.10)
            c_loc = sc.to_local(wx, y_top + 0.08 + ch * 0.44, wz)
            mat_c = "BotanicalLeafMaskDE" if ((i + k) % 3 != 0) else "BotanicalLeafDarkDE"
            sc.add_foliage_card(c_loc, u_vec, v_vec, max(0.24, ch * 0.44), max(0.21, ch * 0.38), mat_name=mat_c)
    return True


def add_mp_directory_mat(sc, w=512, h=512):
    """Crisp PIL framed MountainPark hotel directory / site-plan board texture (baseline SOF0 JPEG)."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_MP_Directory_" + hashlib.md5(b"ks067_mp_dir_v1_512").hexdigest()[:8]
    cache_dir = getattr(sc.mat_bank, "cache_dir", "/tmp")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        bg = (24, 30, 37)
        steel = (168, 174, 180)
        cream = (244, 238, 220)
        gold = (214, 178, 104)
        green = (24, 62, 48)
        im = Image.new("RGB", (w, h), bg)
        dr = ImageDraw.Draw(im)

        def _font(sz, bold=True):
            for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
                       "/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
                       "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        return ImageFont.truetype(fp, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        def txt(x, y, s, font, fill):
            bb = dr.textbbox((0, 0), s, font=font)
            dr.text((x - bb[0], y - bb[1]), s, font=font, fill=fill)

        def txt_c(x0, y0, x1, y1, s, font, fill):
            bb = dr.textbbox((0, 0), s, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), s, font=font, fill=fill)

        # Brushed-steel outer frame + fine gold inner rule (matches monument sign family)
        dr.rectangle([2, 2, w - 3, h - 3], outline=steel, width=10)
        dr.rectangle([16, 16, w - 17, h - 17], outline=gold, width=3)
        # Header band
        dr.rectangle([22, 22, w - 23, 112], fill=green)
        txt_c(22, 24, w - 23, 68, "SCHLOSSHOTEL MOUNTAINPARK", _font(34, True), cream)
        txt_c(22, 66, w - 23, 104, "LAGEPLAN  ·  HOTEL & HINWEISE", _font(21, True), gold)
        # ---- Left: site plan panel ----
        px0, py0, px1, py1 = 26, 122, 318, 456
        dr.rectangle([px0, py0, px1, py1], fill=(232, 236, 226), outline=(44, 54, 62), width=3)
        # meadow / woodland background patches
        dr.ellipse([px0 + 6, py0 + 190, px0 + 132, py1 - 6], fill=(196, 216, 180))
        dr.ellipse([px0 + 190, py0 + 8, px1 - 8, py0 + 108], fill=(196, 216, 180))
        # approach road + parking strip
        dr.line([(px0 + 150, py1 - 8), (px0 + 168, py0 + 180), (px0 + 196, py0 + 96)], fill=(168, 170, 166), width=14)
        dr.line([(px0 + 150, py1 - 8), (px0 + 168, py0 + 180), (px0 + 196, py0 + 96)], fill=(242, 240, 232), width=2)
        # forecourt / terrace slabs
        dr.polygon([(px0 + 70, py0 + 186), (px0 + 212, py0 + 142), (px0 + 228, py0 + 178), (px0 + 86, py0 + 222)], fill=(214, 208, 196))
        # 3 interlocking hotel wings: NW, Mid, East (gold-ochre blocks with slate-dark outlines)
        wings = [
            [(px0 + 62, py0 + 150), (px0 + 102, py0 + 132), (px0 + 124, py0 + 84), (px0 + 84, py0 + 102)],   # NW wing
            [(px0 + 108, py0 + 128), (px0 + 168, py0 + 106), (px0 + 190, py0 + 58), (px0 + 130, py0 + 80)],   # Mid link
            [(px0 + 174, py0 + 102), (px0 + 216, py0 + 86), (px0 + 238, py0 + 38), (px0 + 196, py0 + 54)],   # East wing
        ]
        for wp in wings:
            dr.polygon(wp, fill=(204, 170, 104), outline=(46, 42, 36))
        txt_c(px0 + 86, py0 + 108, px0 + 124, py0 + 132, "NW", _font(13, True), (36, 30, 22))
        txt_c(px0 + 136, py0 + 86, px0 + 172, py0 + 108, "HOTEL", _font(13, True), (36, 30, 22))
        txt_c(px0 + 196, py0 + 62, px0 + 230, py0 + 86, "OST", _font(13, True), (36, 30, 22))
        # entrance arrow + red "Standort" dot at the forecourt/monument sign
        dr.ellipse([px0 + 118, py0 + 162, px0 + 140, py0 + 184], fill=(190, 34, 30), outline=(250, 248, 240), width=3)
        dr.line([(px0 + 129, py0 + 148), (px0 + 129, py0 + 130)], fill=(190, 34, 30), width=6)
        dr.polygon([(px0 + 129, py0 + 122), (px0 + 119, py0 + 136), (px0 + 139, py0 + 136)], fill=(190, 34, 30))
        txt(px0 + 10, py0 + 8, "P  Parkplatz", _font(14, True), (30, 74, 122))
        txt(px0 + 10, py0 + 26, "Gäste / Besucher", _font(12, False), (44, 54, 62))
        txt(px0 + 224, py0 + 214, "Bergpark", _font(13, True), (26, 82, 54))
        txt(px0 + 224, py0 + 230, "Herkules", _font(12, False), (44, 54, 62))
        dr.line([(px0 + 16, py1 - 20), (px0 + 46, py1 - 26)], fill=(190, 34, 30), width=6)
        txt(px0 + 54, py1 - 30, "Standort / Eingang", _font(13, True), (36, 42, 48))
        # ---- Right: legend panel ----
        lx0, ly0, lx1, ly1 = 328, 122, w - 26, 456
        dr.rectangle([lx0, ly0, lx1, ly1], fill=(30, 38, 46), outline=(120, 128, 136), width=2)
        txt(lx0 + 10, ly0 + 10, "HINWEISE", _font(18, True), gold)
        dr.line([(lx0 + 10, ly0 + 34), (lx1 - 10, ly0 + 34)], fill=steel, width=2)
        rows = [
            ((198, 160, 88), "Rezeption & Lobby", "HOTEL EINGANG"),
            ((118, 152, 112), "Restaurant & Bar", "Tagesküche 12–22 Uhr"),
            ((104, 126, 158), "Tagungsräume", "Konferenz · Seminare"),
            ((156, 118, 142), "Sauna & Wellness", "Ruhebereich Ost"),
            ((84, 104, 120), "Parkplatz Gäste", "Schlosshotel / Besucher"),
            ((52, 104, 78), "Bushaltestelle", "Alte Drusel · Linien 110/114"),
            ((168, 132, 64), "Bergpark Welterbe", "Herkules · Löwenburg"),
            ((150, 62, 54), "Aussichtspunkt", "Habichtswaldsteig"),
        ]
        ry = ly0 + 44
        for col, t1, t2 in rows:
            dr.rectangle([lx0 + 10, ry + 2, lx0 + 26, ry + 18], fill=col, outline=(210, 214, 218))
            txt(lx0 + 34, ry, t1, _font(14, True), cream)
            txt(lx0 + 34, ry + 17, t2, _font(11, False), (182, 190, 196))
            ry += 35
        # Footer strip
        dr.rectangle([26, 464, w - 27, 492], fill=(16, 22, 28), outline=(90, 98, 104))
        txt_c(26, 466, w - 27, 491, "WILLKOMMEN IM SCHLOSSHOTEL MOUNTAINPARK KASSEL", _font(15, True), gold)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_compact_bollard(sc, x, z, height=0.86, mat_post="GalvSteelDE"):
    """Compact grounded galvanized curbside bollard with anthracite base collar & reflective ring."""
    for ox, oz in ((0.0, 0.0), (0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22)):
        if sc.is_asphalt(x + ox, z + oz):
            return False
    if not (bbox[0] + 1.0 <= x <= bbox[1] - 1.0 and bbox[2] + 1.0 <= z <= bbox[3] - 1.0):
        return False
    gmin = footprint_min_ground_y(sc.fsb, x, z, footprint_r=0.30)
    l0 = sc.to_local(x, gmin - 0.30, z)
    lb = sc.to_local(x, gmin + 0.085, z)
    lt = sc.to_local(x, gmin + height, z)
    sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], lb[2], 0.072, "plinth_dark_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lb[0], lb[1], lb[2], lt[2], 0.048, mat_post, segs=8, cap_top=True)
    lr0 = sc.to_local(x, gmin + height - 0.19, z)
    lr1 = sc.to_local(x, gmin + height - 0.11, z)
    sc.mesh.add_cylinder_world(lr0[0], lr0[1], lr0[2], lr1[2], 0.054, "WhiteStripeDE", segs=8, cap_top=False)
    sc.prop_anchors.append({
        "kind": "bollard_galv",
        "pos_xz": (round(x, 2), round(z, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(gmin - 0.30, 3),
        "bottom_y": round(gmin - 0.30, 3),
        "embed_m": 0.30,
    })
    return True


def add_bollard_lamp(sc, x, z, height=0.98, base_y=None):
    """Subtle dark anthracite entrance bollard lamp with brushed-steel collar & warm lantern glass."""
    for ox, oz in ((0.0, 0.0), (0.24, 0), (-0.24, 0), (0, 0.24), (0, -0.24)):
        if sc.is_asphalt(x + ox, z + oz):
            return False
    if not (bbox[0] + 1.0 <= x <= bbox[1] - 1.0 and bbox[2] + 1.0 <= z <= bbox[3] - 1.0):
        return False
    gmin = float(base_y) if base_y is not None else footprint_min_ground_y(sc.fsb, x, z, footprint_r=0.35)
    l0 = sc.to_local(x, gmin - 0.30, z)
    lc0 = sc.to_local(x, gmin + height - 0.36, z)
    lc1 = sc.to_local(x, gmin + height - 0.30, z)
    lc2 = sc.to_local(x, gmin + height - 0.10, z)
    lc3 = sc.to_local(x, gmin + height, z)
    # Dark anthracite post
    sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], lc0[2], 0.062, "plinth_dark_de", segs=8, cap_top=True)
    # Brushed-steel collar under lantern
    sc.mesh.add_cylinder_world(lc0[0], lc0[1], lc0[2], lc1[2], 0.088, "GalvSteelDE", segs=8, cap_top=True)
    # Warm frosted lantern glass cylinder
    sc.mesh.add_cylinder_world(lc1[0], lc1[1], lc1[2], lc2[2], 0.072, "LampGlassWarmDE", segs=8, cap_top=False)
    # Dark lantern hood cap
    sc.mesh.add_cylinder_world(lc2[0], lc2[1], lc2[2], lc3[2], 0.095, "plinth_dark_de", segs=8, cap_top=True)
    sc.prop_anchors.append({
        "kind": "bollard_lamp",
        "pos_xz": (round(x, 2), round(z, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(gmin - 0.30, 3),
        "bottom_y": round(gmin - 0.30, 3),
        "embed_m": 0.30,
    })
    return True


def add_hip_roof_vents(sc, bh, rx, rz, l_long, l_short):
    """Two small louvered attic vents seated on the long hip-roof slopes near the ridge."""
    if bh.roof_h < 1.35 or l_short < 4.0:
        return False
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    px, pz = -rz, rx
    half_span = 0.5 * l_short + 0.32
    y_ridge = bh.eave_y + bh.roof_h
    y_eave = bh.eave_y - 0.08
    slope_dy = (y_ridge - y_eave) / max(0.5, half_span)
    hw = 0.23          # half width along ridge
    hl = 0.20          # half height along slope
    sd = max(0.55, min(0.20 * l_short, 0.42 * half_span))
    for sgn in (-1.0, 1.0):
        sc_s = sgn * sd
        y_c = y_ridge - slope_dy * abs(sc_s)
        # Points on slope plane at along +/- hw and slope +/- hl
        def wp(su, off_sd, lift):
            yv = y_ridge - slope_dy * abs(sc_s + off_sd) + lift
            return (cx + rx * su + px * (sc_s + off_sd), yv, cz + rz * su + pz * (sc_s + off_sd))
        out_dir = wp(0.0, sgn * 0.6, 1.0)   # point above slope for winding reference
        below = wp(0.0, 0.0, -1.0)
        lv = 0.045
        # Dark anthracite louver frame plate seated 4.5 cm proud of slate
        a0 = wp(-hw, -hl, lv); a1 = wp(hw, -hl, lv); a2 = wp(hw, hl, lv); a3 = wp(-hw, hl, lv)
        _quad_out(sc, a0, a1, a2, a3, below, "plinth_dark_de", uv_scale=1.6)
        # 3 galvanized louver slats
        for frac in (-0.55, 0.0, 0.55):
            s_lo = frac * hl - 0.045
            s_hi = frac * hl + 0.045
            b0 = wp(-hw + 0.035, s_lo, lv + 0.014); b1 = wp(hw - 0.035, s_lo, lv + 0.014)
            b2 = wp(hw - 0.035, s_hi, lv + 0.020); b3 = wp(-hw + 0.035, s_hi, lv + 0.020)
            _quad_out(sc, b0, b1, b2, b3, below, "GalvSteelDE", uv_scale=1.8)
    return True


def add_gable_louver_vent(sc, bh, fk, y_frac=0.36, vw=1.05, vh=0.78):
    """Cycle 6: small dark anthracite attic louver vent seated in a gable wall triangle."""
    if bh.roof != "gable":
        return False
    fr = bh.faces.get(str(fk))
    if fr is None or float(fr["L"]) < 4.2 or bh.roof_h < 1.4:
        return False
    L = float(fr["L"])
    uc = 0.5 * L
    yc = float(bh.eave_y) + float(bh.roof_h) * float(y_frac)
    # must fit inside gable triangle at this height
    half_allow = 0.5 * L * (1.0 - float(y_frac)) - 0.35
    vw = min(float(vw), max(0.6, half_allow * 2.0))
    add_face_box(sc, fr, uc - vw * 0.5, uc + vw * 0.5, yc - vh * 0.5, yc + vh * 0.5,
                 0.0, 0.035, "plinth_dark_de", uv_scale=1.6)
    # 3 galvanized horizontal louver slats + thin surround rails
    for frac in (-0.56, 0.0, 0.56):
        sy = yc + frac * vh * 0.5
        add_face_box(sc, fr, uc - vw * 0.44, uc + vw * 0.44, sy - 0.055, sy + 0.055,
                     0.035, 0.072, "GalvSteelDE", uv_scale=1.8)
    add_face_box(sc, fr, uc - vw * 0.5, uc + vw * 0.5, yc + vh * 0.5, yc + vh * 0.5 + 0.07,
                 0.035, 0.085, "plinth_dark_de", uv_scale=1.6)
    return True


def _prop_xf(wx, wz, base_y, yaw_deg, lx, ly, lz):
    """Local prop coords (lx along +X, ly left, lz up) -> world (wx, y, wz)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    dx = lx * c - ly * s
    dz = -(lx * s + ly * c)
    return (wx + dx, base_y + lz, wz + dz)


def add_uv_panel_world(sc, bl, br, tr, tl, uv_rect, mat_key):
    """Emit a textured panel with exact atlas UV rect (u0,v0,u1,v1), normal away from behind."""
    u0, v0, u1, v1 = uv_rect
    la, lb, lc, ld = sc.to_local(*bl), sc.to_local(*br), sc.to_local(*tr), sc.to_local(*tl)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    nl = math.hypot(nx, ny, nz) or 1.0
    nx /= nl; ny /= nl; nz /= nl
    # Expected outward normal from quad winding (bl->br->tr): in Blender local
    # world (x, y_up, z) -> local (x, -z, y); quad normal check via geometric cross is
    # verified below by comparing against caller convention.
    # We accept a `mat_key` that is double-sided OR caller passes correctly ordered
    # BL,BR,TR,TL for the standard local frame where normal = cross(br-bl, tl-bl).
    # To make this deterministic regardless of world/Blender handedness, we build
    # face order and verify normal points away from a point behind the panel.
    return la, lb, lc, ld


def add_flat_panel(sc, bl, br, tr, tl, uv_rect, mat_key, double_sided=False):
    """Emit flat textured quad in world coords with exact UV rect; outward normal = cross(br-bl, tl-bl)."""
    u0, v0, u1, v1 = uv_rect
    la, lb, lc, ld = sc.to_local(*bl), sc.to_local(*br), sc.to_local(*tr), sc.to_local(*tl)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * e1[0] + ny * e1[1] + nz * e1[2] < 0.0:
        # never expected; guard
        pass
    idxs = [sc.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
    sc.mesh.add_face(idxs, mat_key, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    if double_sided:
        idxs_b = [sc.mesh.add_vert(*p) for p in (la, ld, lc, lb)]
        sc.mesh.add_face(idxs_b, mat_key, uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)


def add_nvv_poster_atlas(sc):
    """Create one 512x512 baseline SOF0 atlas with 4 crisp NVV Neu Holland / Bergpark / Habichtswald panels."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    key = "ShopSign_NVV_NH_Atlas_" + hashlib.md5(b"ks067_nvv_v4").hexdigest()[:8]
    cache_dir = getattr(sc.mat_bank, "cache_dir", "/tmp")
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        W, H = 512, 512
        im = Image.new("RGB", (W, H), (244, 244, 240))
        dr = ImageDraw.Draw(im)

        def get_font(sz, bold=True):
            for fp in ("/usr/share/fonts/liberation/LiberationSans-Bold.ttf" if bold else
                       "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
                       "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        return ImageFont.truetype(fp, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        def txt_c(box, s, font, fill):
            bb = dr.textbbox((0, 0), s, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((box[0] + (box[2] - box[0] - tw) * 0.5 - bb[0],
                     box[1] + (box[3] - box[1] - th) * 0.5 - bb[1]), s, font=font, fill=fill)

        def rr(box, rad, fill, outline=None, width=1):
            dr.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=width)

        # ---- Panel TL (0..256, 0..256 in PIL -> V 0.5..1.0, U 0..0.5): NVV Fahrplan timetable ----
        px0, py0 = 0, 0
        dr.rectangle([px0, py0, px0 + 256, py0 + 256], fill=(248, 248, 244))
        dr.rectangle([px0, py0, px0 + 256, py0 + 46], fill=(14, 68, 152))
        dr.text((px0 + 10, py0 + 6), "NVV Fahrplan", fill=(252, 252, 250), font=get_font(21))
        dr.ellipse([px0 + 212, py0 + 6, px0 + 250, py0 + 40], fill=(18, 126, 52))
        dr.ellipse([px0 + 219, py0 + 12, px0 + 243, py0 + 34], fill=(248, 204, 24))
        txt_c((px0 + 219, py0 + 11, px0 + 243, py0 + 35), "H", get_font(16), (18, 112, 46))
        dr.text((px0 + 10, py0 + 52), "Neu Holland  |  Habichtswald", fill=(22, 30, 42), font=get_font(14))
        for i, (ln, col) in enumerate((("110", (22, 90, 178)), ("114", (186, 32, 30)), ("117", (24, 128, 56)))):
            x0 = px0 + 12 + i * 78
            rr([x0, py0 + 76, x0 + 68, py0 + 102], 5, col)
            txt_c((x0, py0 + 76, x0 + 68, py0 + 102), ln, get_font(16), (254, 254, 250))
        dr.rectangle([px0 + 10, py0 + 110, px0 + 246, py0 + 134], fill=(216, 229, 246))
        dr.text((px0 + 18, py0 + 113), "Stunde", fill=(16, 54, 118), font=get_font(13))
        dr.text((px0 + 96, py0 + 113), "Abfahrt", fill=(16, 54, 118), font=get_font(13))
        rows = [("06", "12  42"), ("07", "08  24  41  56"), ("08", "14  29  44"),
                ("09", "02  18  34  52"), ("10", "08  24  40  56"), ("11", "12  28  44"),
                ("12", "04  20  36  52"), ("13", "08  24  40  56"), ("14", "12  28  46"),
                ("15", "04  22  40  54"), ("16", "10  26  42  58"), ("17", "12  28  44"),
                ("18", "06  24  42"), ("19", "12  32  52")]
        for i, (hh, mm) in enumerate(rows):
            yy = py0 + 140 + i * 8
            if i % 2 == 1:
                dr.rectangle([px0 + 10, yy - 1, px0 + 246, yy + 7], fill=(236, 242, 248))
            dr.text((px0 + 18, yy - 2), hh, fill=(22, 30, 42), font=get_font(7, False))
            dr.text((px0 + 96, yy - 2), mm, fill=(22, 30, 42), font=get_font(7, False))
        dr.rectangle([px0, py0 + 256, px0 + 256, py0 + 256], outline=(30, 38, 48), width=2)

        # ---- Panel TR (256..512, 0..256 -> V 0.5..1.0, U 0.5..1.0): NVV route map ----
        px0 = 256
        dr.rectangle([px0, py0, px0 + 256, py0 + 256], fill=(232, 238, 224))
        dr.rectangle([px0, py0, px0 + 256, py0 + 44], fill=(14, 68, 152))
        dr.text((px0 + 10, py0 + 6), "NVV Linien 110 / 114", fill=(252, 252, 250), font=get_font(19))
        dr.rectangle([px0, py0 + 44, px0 + 256, py0 + 68], fill=(216, 229, 246))
        txt_c((px0, py0 + 44, px0 + 256, py0 + 68), "Kassel  -  Neu Holland  -  Habichtswald", get_font(13), (16, 54, 118))
        dr.ellipse([px0 + 22, py0 + 84, px0 + 98, py0 + 150], fill=(178, 208, 158))
        dr.ellipse([px0 + 150, py0 + 150, px0 + 230, py0 + 224], fill=(168, 200, 148))
        for pts, col, wd in (
            ([(px0 + 16, py0 + 198), (px0 + 92, py0 + 168), (px0 + 176, py0 + 150), (px0 + 244, py0 + 118)], (22, 90, 178), 6),
            ([(px0 + 16, py0 + 216), (px0 + 96, py0 + 186), (px0 + 182, py0 + 172), (px0 + 244, py0 + 142)], (186, 32, 30), 5),
        ):
            dr.line(pts, fill=col, width=wd)
        for cx_, cy_ in ((92, 168), (176, 150), (92, 186), (182, 172)):
            dr.ellipse([px0 + cx_ - 6, py0 + cy_ - 6, px0 + cx_ + 6, py0 + cy_ + 6], fill=(248, 248, 244), outline=(20, 28, 38), width=2)
        rr([px0 + 124, py0 + 186, px0 + 232, py0 + 232], 6, (14, 68, 152))
        txt_c((px0 + 124, py0 + 186, px0 + 232, py0 + 208), "Neu Holland", get_font(14), (252, 252, 250))
        txt_c((px0 + 124, py0 + 206, px0 + 232, py0 + 230), "Bushaltestelle", get_font(12), (248, 204, 24))
        dr.rectangle([px0, py0, px0 + 256, py0 + 256], outline=(30, 38, 48), width=2)

        # ---- Panel BL (0..256, 256..512 -> V 0..0.5, U 0..0.5): Bergpark Wilhelmshoehe poster ----
        py0 = 256
        dr.rectangle([px0 * 0, py0, 256, py0 + 256], fill=(20, 58, 44))
        dr.rectangle([0, py0, 256, py0 + 54], fill=(14, 46, 36))
        txt_c((0, py0 + 2, 256, py0 + 32), "BERGPARK", get_font(26), (244, 236, 206))
        txt_c((0, py0 + 28, 256, py0 + 52), "WILHELMSHÖHE  ·  UNESCO", get_font(13), (218, 188, 112))
        dr.ellipse([156, py0 + 62, 232, py0 + 138], fill=(240, 216, 154))
        dr.polygon([(0, py0 + 176), (58, py0 + 112), (124, py0 + 148), (188, py0 + 104), (256, py0 + 158), (256, py0 + 256), (0, py0 + 256)], fill=(28, 82, 56))
        dr.polygon([(0, py0 + 208), (86, py0 + 152), (164, py0 + 190), (256, py0 + 164), (256, py0 + 256), (0, py0 + 256)], fill=(18, 62, 44))
        # Herkules octagon silhouette on west ridge
        dr.polygon([(62, py0 + 162), (78, py0 + 150), (98, py0 + 150), (114, py0 + 162), (108, py0 + 198), (68, py0 + 198)], fill=(214, 194, 150))
        dr.polygon([(66, py0 + 148), (80, py0 + 128), (96, py0 + 128), (110, py0 + 148)], fill=(186, 164, 122))
        dr.rectangle([82, py0 + 112, 94, py0 + 132], fill=(214, 194, 150))
        dr.rectangle([0, py0 + 226, 256, py0 + 256], fill=(12, 38, 28))
        txt_c((0, py0 + 228, 256, py0 + 254), "UNESCO Weltkultur- & Naturerbe", get_font(13), (244, 236, 206))

        # ---- Panel BR (256..512, 256..512 -> V 0..0.5, U 0.5..1.0): Habichtswaldsteig poster ----
        px0 = 256
        dr.rectangle([px0, py0, px0 + 256, py0 + 256], fill=(34, 66, 86))
        dr.rectangle([px0, py0, px0 + 256, py0 + 54], fill=(18, 44, 62))
        txt_c((px0, py0 + 2, px0 + 256, py0 + 32), "HABICHTSWALD", get_font(24), (248, 244, 228))
        txt_c((px0, py0 + 28, px0 + 256, py0 + 52), "STEIG  ·  WANDERN & NATUR", get_font(13), (242, 172, 70))
        dr.polygon([(px0, py0 + 172), (px0 + 66, py0 + 126), (px0 + 132, py0 + 142), (px0 + 210, py0 + 96), (px0 + 256, py0 + 124), (px0 + 256, py0 + 256), (px0, py0 + 256)], fill=(40, 92, 66))
        dr.polygon([(px0, py0 + 212), (px0 + 90, py0 + 168), (px0 + 170, py0 + 190), (px0 + 256, py0 + 162), (px0 + 256, py0 + 256), (px0, py0 + 256)], fill=(26, 72, 52))
        # Pine silhouette row
        for tx_ in (30, 74, 122, 168, 214):
            by_ = py0 + 178 if tx_ < 140 else py0 + 168
            dr.polygon([(px0 + tx_ - 12, by_), (px0 + tx_, by_ - 36), (px0 + tx_ + 12, by_)], fill=(14, 52, 42))
            dr.polygon([(px0 + tx_ - 9, by_ + 14), (px0 + tx_, by_ - 18), (px0 + tx_ + 9, by_ + 14)], fill=(14, 52, 42))
        dr.line([(px0 + 10, py0 + 236), (px0 + 82, py0 + 216), (px0 + 160, py0 + 226), (px0 + 244, py0 + 202)], fill=(242, 172, 70), width=6)
        dr.rectangle([px0, py0 + 240, px0 + 256, py0 + 256], fill=(14, 38, 32))
        txt_c((px0, py0 + 239, px0 + 256, py0 + 256), "Dörnberg  ·  Bismarckturm  ·  Hohes Gras", get_font(11), (248, 244, 228))

        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_cycle_rack(sc, cx, cz, yaw_deg=158.0, n_hoops=4, with_bike=True):
    """German galvanized Anlehnbuegel bicycle rack row on concrete strip (buried footings)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    total_l = (n_hoops - 1) * 0.68 + 0.42
    # check strip clear of asphalt
    for du in (-total_l * 0.5, 0.0, total_l * 0.5):
        for dv in (-0.36, 0.0, 0.36):
            px = cx + du * c - dv * s
            pz = cz - (du * s + dv * c)
            if sc.is_asphalt(px, pz):
                return False
    pts_g = []
    for du in (-total_l * 0.42, 0.0, total_l * 0.42):
        for dv in (-0.32, 0.0, 0.32):
            px = cx + du * c - dv * s
            pz = cz - (du * s + dv * c)
            pts_g.append(sc.ground_y(px, pz))
    gmin, gmax = min(pts_g), max(pts_g)
    # Concrete pad (buried skirt, flush top)
    add_small_box_rot(sc, cx, cz, gmin - 0.28, gmax + 0.05, total_l + 0.15, 0.78,
                      yaw_deg, "concrete_conc", uv_scale=2.0)
    # Row of 4 inverted-U hoops (plane across local Z, spaced along local X)
    for i in range(n_hoops):
        du = (i - (n_hoops - 1) * 0.5) * 0.68
        for dv in (-0.27, 0.27):
            px = cx + du * c - dv * s
            pz = cz - (du * s + dv * c)
            gy = sc.ground_y(px, pz)
            l0 = sc.to_local(px, gy - 0.15, pz)
            l1 = sc.to_local(px, gy + 0.78, pz)
            sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.026, "GalvSteelDE", segs=6, cap_top=False)
        # Top cross-bar of hoop along local Z
        bx = cx + du * c
        bz = cz - du * s
        gy_b = sc.ground_y(bx, bz)
        add_small_box_rot(sc, bx, bz, gy_b + 0.76, gy_b + 0.82, 0.055, 0.60, yaw_deg + 90.0,
                          "GalvSteelDE", uv_scale=1.6)
        # Small ground mounting flange
        add_small_box_rot(sc, bx, bz, gy_b + 0.03, gy_b + 0.08, 0.11, 0.64, yaw_deg + 90.0,
                          "plinth_dark_de", uv_scale=1.4)
    # Optional parked bicycle leaning at the rack
    if with_bike:
        bx = cx + (-0.68) * c - (0.10) * s
        bz = cz - ((-0.68) * s + (0.10) * c)
        gyb = sc.ground_y(bx, bz)
        add_parked_bicycle(sc, bx, bz, yaw_deg + 90.0, gyb)
    return True


def add_parked_bicycle(sc, cx, cz, yaw_deg=0.0, gy=0.0):
    """Simple grounded German city bicycle silhouette (2 wheels, frame, bars, saddle)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def pw(lx, ly, lz):
        return (cx + lx * c - ly * s, gy + lz, cz - (lx * s + ly * c))

    # Wheels: 10-gon thin vertical rings in local X-Y plane (bike axis along local X)
    w_r = 0.33
    for wx_l in (-0.54, 0.54):
        segs = 10
        inner_r = w_r - 0.055
        for k in range(segs):
            a0 = math.tau * k / segs
            a1 = math.tau * (k + 1) / segs
            for rr_ in (w_r, inner_r):
                pass
            # tire outer/inner band (two quads per segment)
            p0o = pw(wx_l, math.cos(a0) * w_r, w_r + math.sin(a0) * w_r)
            p1o = pw(wx_l, math.cos(a1) * w_r, w_r + math.sin(a1) * w_r)
            p0i = pw(wx_l, math.cos(a0) * inner_r, w_r + math.sin(a0) * inner_r)
            p1i = pw(wx_l, math.cos(a1) * inner_r, w_r + math.sin(a1) * inner_r)
            away = pw(wx_l, 0.0, w_r)
            _quad_out(sc, p0o, p1o, p1i, p0i, away, "DarkMetalFrameDE", uv_scale=1.5)
            _quad_out(sc, p0o, p1o, p1i, p0i, pw(wx_l - 1.0, 0.0, w_r), "DarkMetalFrameDE", uv_scale=1.5)
            _quad_out(sc, p0o, p1o, p1i, p0i, pw(wx_l + 1.0, 0.0, w_r), "DarkMetalFrameDE", uv_scale=1.5)
    # Frame tubes (simple oriented boxes between key joints)
    def tube(pa, pb, thk=0.032, mat="RedSteelDE"):
        la = sc.to_local(*pa)
        lb = sc.to_local(*pb)
        sc.mesh.add_box_world((min(la[0], lb[0]) - thk, min(la[1], lb[1]) - thk, min(la[2], lb[2]) - thk),
                              (max(la[0], lb[0]) + thk, max(la[1], lb[1]) + thk, max(la[2], lb[2]) + thk),
                              mat, uv_scale=1.6)
    rear_hub = pw(-0.54, 0.0, w_r)
    front_hub = pw(0.54, 0.0, w_r)
    bb = pw(-0.08, 0.0, 0.30)
    seat_top = pw(-0.22, 0.0, 0.86)
    head_top = pw(0.36, 0.0, 0.88)
    head_bot = pw(0.40, 0.0, 0.64)
    tube(bb, seat_top, 0.025)
    tube(seat_top, head_top, 0.025)
    tube(bb, head_bot, 0.028)
    tube(head_bot, head_top, 0.028)
    tube(bb, rear_hub, 0.024)
    tube(seat_top, rear_hub, 0.022)
    tube(head_bot, front_hub, 0.024)
    # Handlebar T (crossbar along local Y)
    tube(pw(0.36, -0.26, 0.94), pw(0.36, 0.26, 0.94), 0.022, "DarkMetalFrameDE")
    tube(head_top, pw(0.36, 0.0, 0.94), 0.024, "DarkMetalFrameDE")
    # Saddle
    add_small_box_rot(sc, seat_top[0], seat_top[2], gy + 0.86, gy + 0.92, 0.26, 0.15, yaw_deg, "plinth_dark_de", uv_scale=1.4)
    # Rear rack & kickstand
    tube(pw(-0.52, 0.0, 0.68), pw(-0.82, 0.0, 0.68), 0.02, "GalvSteelDE")
    tube(pw(-0.36, 0.0, 0.44), pw(-0.46, 0.0, 0.02), 0.022, "GalvSteelDE")
    return True


def add_timetable_board(sc, cx, cz, yaw_deg, atlas_key, uv_rect_tt, uv_rect_map):
    """German NVV two-post glazed timetable & route-map display case (buried posts, rain hood)."""
    if sc.is_asphalt(cx, cz):
        return False
    for du in (-0.60, 0.60):
        for dv in (-0.20, 0.20):
            px = cx + du * math.cos(math.radians(yaw_deg)) - dv * math.sin(math.radians(yaw_deg))
            pz = cz - (du * math.sin(math.radians(yaw_deg)) + dv * math.cos(math.radians(yaw_deg)))
            if sc.is_asphalt(px, pz):
                return False
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # world points: local +X along board width, local +Y = north (-z), outward normal = local -Y (toward road/viewer)
    # Compute ground min under board
    gs = []
    for du in (-0.56, 0.0, 0.56):
        for dv in (-0.22, 0.0, 0.22):
            px = cx + du * c - dv * s
            pz = cz - (du * s + dv * c)
            gs.append(sc.ground_y(px, pz))
    gy = min(gs)
    # Two galvanized support posts
    for du in (-0.54, 0.54):
        px = cx + du * c
        pz = cz - du * s
        gp = sc.ground_y(px, pz)
        l0 = sc.to_local(px, gp - 0.35, pz)
        l1 = sc.to_local(px, gp + 2.38, pz)
        sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.038, "GalvSteelDE", segs=8, cap_top=True)
    # Anthracite glazed case body (facing -Y local = toward road)
    # local -Y direction in world: dx = -(-1)*s? Wait _prop_xf: dx = lx*c - ly*s; for ly=-1: dx = +s; dz = -(lx*s + ly*c) = +c
    # => local -Y points (sin(yaw), cos(yaw)) in (x, z), matching bus shelter open-front convention!
    fx, fz = s, c  # outward front direction (world x,z)
    tx, tz = c, -s  # local +X direction (world x,z)
    # casing center at y gy+1.58
    cy_body = gy + 1.56
    # Build casing as thin rotated box using add_small_box_rot (sx=1.14 width along X, sz=0.10 thickness)
    add_small_box_rot(sc, cx, cz, gy + 0.80, gy + 2.34, 1.14, 0.10, yaw_deg, "plinth_dark_de", uv_scale=1.8)
    # rain hood cap (slightly wider, sloped look via 2 stacked boxes)
    add_small_box_rot(sc, cx + fx * 0.04, cz + fz * 0.04, gy + 2.34, gy + 2.40, 1.24, 0.26,
                      yaw_deg, "DarkMetalFrameDE", uv_scale=1.8)
    add_small_box_rot(sc, cx + fx * 0.02, cz + fz * 0.02, gy + 2.40, gy + 2.45, 1.20, 0.18,
                      yaw_deg, "GalvSteelDE", uv_scale=1.8)
    # Front & back display panels with exact atlas UVs (timetable front, route map back)
    d_out = 0.055
    hw = 0.525
    y0, y1 = gy + 0.86, gy + 2.30

    def wp_front(su, y, d):
        # center + tangential*su + outward*d
        return (cx + tx * su + fx * d, y, cz + tz * su + fz * d)

    # Front face (outward normal = +f): BL(-t), BR(+t), TR(+t), TL(-t)
    bl = wp_front(-hw, y0, d_out)
    br = wp_front(hw, y0, d_out)
    tr = wp_front(hw, y1, d_out)
    tl = wp_front(-hw, y1, d_out)
    add_flat_panel(sc, bl, br, tr, tl, uv_rect_tt, atlas_key)
    # Back face (outward normal = -f): from behind, left is +t
    bl_b = wp_front(hw, y0, -d_out)
    br_b = wp_front(-hw, y0, -d_out)
    tr_b = wp_front(-hw, y1, -d_out)
    tl_b = wp_front(hw, y1, -d_out)
    add_flat_panel(sc, bl_b, br_b, tr_b, tl_b, uv_rect_map, atlas_key)
    # Thin pale bezel frame strips front (top/bottom/sides)
    for su0, su1, yy0, yy1 in ((-hw - 0.045, -hw, y0 - 0.03, y1 + 0.03),
                               (hw, hw + 0.045, y0 - 0.03, y1 + 0.03),
                               (-hw - 0.045, hw + 0.045, y1, y1 + 0.055),
                               (-hw - 0.045, hw + 0.045, y0 - 0.055, y0)):
        p_bl = wp_front(su0, yy0, d_out + 0.02)
        p_br = wp_front(su1, yy0, d_out + 0.02)
        p_tr = wp_front(su1, yy1, d_out + 0.02)
        p_tl = wp_front(su0, yy1, d_out + 0.02)
        add_flat_panel(sc, p_bl, p_br, p_tr, p_tl, (0.0, 0.0, 1.0, 1.0), "GalvSteelDE")
    return True


def add_shelter_poster_frames(sc, cx, cz, yaw_deg, gmin, atlas_key, uv_p1, uv_p2):
    """Glazed transit advertising vitrines mounted inside/outside the Neu Holland glass bus shelter."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # In shelter local coords: +X length, +Y back wall (north-ish at yaw=0), -Y open front.
    # _prop_xf maps local (lx, ly) -> world.
    def lp(lx, ly, lz):
        return _prop_xf(cx, cz, gmin, yaw_deg, lx, ly, lz)

    # Poster cases at local x = -1.28 and +1.02 (clear of built-in lightbox at x=+2.1)
    # Back wall glass sits at ly = +0.70..0.73; mount vitrines just inside at ly=0.62 facing -Y (inward)
    # and an exterior case on back wall at ly=0.77 facing +Y (outward toward passing road traffic).
    for idx, (lx_c, uv_rect) in enumerate(((-1.28, uv_p1), (1.02, uv_p2))):
        y0, y1 = gmin + 1.12, gmin + 2.14
        hw = 0.43
        ly_f = 0.62
        # Local frame +X tangent, local -Y normal (inward front)
        # world tangent along +X: (c, -s); world inward normal (-Y): (-s, -c)? check: _prop_xf lx=0, ly=-1 -> dx = +s, dz = +c? Wait
        # _prop_xf: dx = lx*c - ly*s, dz = -(lx*s + ly*c). For ly=-1: dx=+s, dz=+c -> inward (away from back wall at +Y).
        # So tangential right when looking from inside? Let's just use explicit points via lp(lx, ly, lz).
        bl = lp(lx_c - hw, ly_f, y0 - gmin)
        br = lp(lx_c + hw, ly_f, y0 - gmin)
        tr = lp(lx_c + hw, ly_f, y1 - gmin)
        tl = lp(lx_c - hw, ly_f, y1 - gmin)
        add_flat_panel(sc, bl, br, tr, tl, uv_rect, atlas_key)
        # Dark frame backing plate (slightly larger, behind poster at ly_f+0.025)
        bl_b = lp(lx_c - hw - 0.055, ly_f + 0.022, y0 - gmin - 0.055)
        br_b = lp(lx_c + hw + 0.055, ly_f + 0.022, y0 - gmin - 0.055)
        tr_b = lp(lx_c + hw + 0.055, ly_f + 0.022, y1 - gmin + 0.055)
        tl_b = lp(lx_c - hw - 0.055, ly_f + 0.022, y1 - gmin + 0.055)
        add_flat_panel(sc, bl_b, br_b, tr_b, tl_b, (0.0, 0.0, 1.0, 1.0), "DarkMetalFrameDE")
        # Frame lips around poster (front)
        for su0, su1, zz0, zz1 in (
            (lx_c - hw - 0.04, lx_c - hw, y0 - gmin - 0.04, y1 - gmin + 0.04),
            (lx_c + hw, lx_c + hw + 0.04, y0 - gmin - 0.04, y1 - gmin + 0.04),
            (lx_c - hw - 0.04, lx_c + hw + 0.04, y1 - gmin, y1 - gmin + 0.045),
            (lx_c - hw - 0.04, lx_c + hw + 0.04, y0 - gmin - 0.045, y0 - gmin),
        ):
            p_bl = lp(su0, ly_f - 0.015, zz0)
            p_br = lp(su1, ly_f - 0.015, zz0)
            p_tr = lp(su1, ly_f - 0.015, zz1)
            p_tl = lp(su0, ly_f - 0.015, zz1)
            add_flat_panel(sc, p_bl, p_br, p_tr, p_tl, (0.0, 0.0, 1.0, 1.0), "GalvSteelDE")
    # Exterior poster case visible from road on back glass wall (facing +Y local = outward north)
    lx_e = 1.02
    hw_e = 0.40
    ly_e = 0.765
    y0e, y1e = gmin + 1.20, gmin + 2.08
    # Facing +Y: from +Y side looking toward -Y, right is -X; so BL at lx+hw, BR at lx-hw
    bl_e = lp(lx_e + hw_e, ly_e, y0e - gmin)
    br_e = lp(lx_e - hw_e, ly_e, y0e - gmin)
    tr_e = lp(lx_e - hw_e, ly_e, y1e - gmin)
    tl_e = lp(lx_e + hw_e, ly_e, y1e - gmin)
    # Backing plate slightly behind
    add_flat_panel(sc, lp(lx_e + hw_e + 0.05, ly_e - 0.02, y0e - gmin - 0.05),
                   lp(lx_e - hw_e - 0.05, ly_e - 0.02, y0e - gmin - 0.05),
                   lp(lx_e - hw_e - 0.05, ly_e - 0.02, y1e - gmin + 0.05),
                   lp(lx_e + hw_e + 0.05, ly_e - 0.02, y1e - gmin + 0.05),
                   (0.0, 0.0, 1.0, 1.0), "DarkMetalFrameDE")
    add_flat_panel(sc, bl_e, br_e, tr_e, tl_e, uv_p2, atlas_key)
    return True


def add_footpath_ribbon(sc, p_start, p_dir, length, width, mat="granite_de", lift=0.055,
                        skirt=0.32, avoid_boxes=None, check_bbox=True):
    """Grounded paver/granite driveway or walkway conforming to live terrain (buried side skirts)."""
    ux, uz = p_dir
    l_ = math.hypot(ux, uz)
    if l_ < 1e-6 or length < 0.4:
        return False
    ux /= l_
    uz /= l_
    nx, nz = -uz, ux
    hw = width * 0.5
    n_st = max(2, int(math.ceil(length / 1.25)))
    stations = []
    for i in range(n_st + 1):
        d = length * i / float(n_st)
        cx, cz = p_start[0] + ux * d, p_start[1] + uz * d
        for du in (-hw, 0.0, hw):
            px, pz = cx + nx * du, cz + nz * du
            if check_bbox and not (bbox[0] + 1.0 <= px <= bbox[1] - 1.0 and bbox[2] + 1.0 <= pz <= bbox[3] - 1.0):
                return False
            if sc.is_asphalt(px, pz):
                return False
            for m in (-0.26, 0.26):
                if sc.is_asphalt(px + nx * m, pz + nz * m) or sc.is_asphalt(px + ux * m, pz + uz * m):
                    return False
            if avoid_boxes:
                for bx0, bx1, bz0, bz1 in avoid_boxes:
                    if bx0 - 0.15 <= px <= bx1 + 0.15 and bz0 - 0.15 <= pz <= bz1 + 0.15:
                        return False
        y_l = sc.ground_y(cx - nx * hw, cz - nz * hw)
        y_c = sc.ground_y(cx, cz)
        y_r = sc.ground_y(cx + nx * hw, cz + nz * hw)
        stations.append(((cx - nx * hw, cz - nz * hw, y_l),
                         (cx, cz, y_c),
                         (cx + nx * hw, cz + nz * hw, y_r)))
    for i in range(n_st):
        aL, aC, aR = stations[i]
        bL, bC, bR = stations[i + 1]
        for (pA, pB, pC_, pD) in (
            ((aL[0], aL[2] + lift, aL[1]), (bL[0], bL[2] + lift, bL[1]),
             (bC[0], bC[2] + lift, bC[1]), (aC[0], aC[2] + lift, aC[1])),
            ((aC[0], aC[2] + lift, aC[1]), (bC[0], bC[2] + lift, bC[1]),
             (bR[0], bR[2] + lift, bR[1]), (aR[0], aR[2] + lift, aR[1])),
        ):
            la, lb, lc, ld = sc.to_local(*pA), sc.to_local(*pB), sc.to_local(*pC_), sc.to_local(*pD)
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=2.0, force_up=True)
        for sgn, aS, bS in ((-1.0, aL, bL), (1.0, aR, bR)):
            pA = (aS[0], aS[2] + lift, aS[1])
            pB = (bS[0], bS[2] + lift, bS[1])
            pC_ = (bS[0], bS[2] - skirt, bS[1])
            pD = (aS[0], aS[2] - skirt, aS[1])
            away = (0.5 * (aS[0] + bS[0]) - sgn * nx * 1.5,
                    0.5 * (aS[2] + bS[2]) - skirt,
                    0.5 * (aS[1] + bS[1]) - sgn * nz * 1.5)
            _quad_out(sc, pA, pB, pC_, pD, away, mat, uv_scale=2.0)
    aL, aC, aR = stations[-1]
    end_away = (aC[0] + ux * 1.5, aC[2] - 0.2, aC[1] + uz * 1.5)
    _quad_out(sc, (aL[0], aL[2] + lift, aL[1]), (aR[0], aR[2] + lift, aR[1]),
              (aR[0], aR[2] - skirt, aR[1]), (aL[0], aL[2] - skirt, aL[1]),
              end_away, mat, uv_scale=2.0)
    return True


def add_garage_details(sc, bh, corners, area, idx, bbox, bld_boxes=None, own_aabb=None):
    """Cycle 4: authentic German garage — sectional steel door(s), frame, canopy, fascia/gutter,
    ridge cap tiles, side vent & concrete driveway apron (no residential windows)."""
    faces = [str(i) for i in range(4)]
    L_max = max(bh.faces[fk]["L"] for fk in faces)
    # Pick road-facing / longest clear face for garage door(s)
    door_fk = None
    for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
        if bh.faces[fk]["L"] >= 3.2 and face_clear_out(sc, bh.faces[fk], 1.8):
            door_fk = fk
            break
    if door_fk is None:
        door_fk = max(faces, key=lambda k: bh.faces[k]["L"])
    fr = bh.faces[door_fk]
    Ld = float(fr["L"])
    y_pl = float(bh.plinth_top_y)
    door_h = min(2.12, max(1.95, bh.eave_y - y_pl - 0.30))
    # Realistic German garage door widths (~2.1-2.8 m); large garage courts get up to 5 bays
    n_doors = max(1, min(5, int(round(Ld / 2.75))))
    margin = 0.30 if n_doors > 1 else 0.36
    span = Ld - 2.0 * margin
    pil = 0.22 if n_doors > 1 else 0.0
    dw = (span - pil * (n_doors - 1)) / n_doors
    for k in range(n_doors):
        du0 = margin + k * (dw + pil)
        du1 = du0 + dw
        # Anthracite steel frame surround (proud 0.075)
        add_face_box(sc, fr, du0 - 0.09, du0, y_pl, y_pl + door_h + 0.10, 0.0, 0.085, "plinth_dark_de", uv_scale=1.8)
        add_face_box(sc, fr, du1, du1 + 0.09, y_pl, y_pl + door_h + 0.10, 0.0, 0.085, "plinth_dark_de", uv_scale=1.8)
        add_face_box(sc, fr, du0 - 0.10, du1 + 0.10, y_pl + door_h, y_pl + door_h + 0.13, 0.0, 0.11, "plinth_dark_de", uv_scale=1.8)
        # Sectional ribbed steel garage door (GarageDoorSteelDE, emissive 0)
        add_face_box(sc, fr, du0, du1, y_pl + 0.02, y_pl + door_h, 0.0, 0.055, "GarageDoorSteelDE", uv_scale=2.2, skip_outer=False)
        # Bottom rubber threshold strip
        add_face_box(sc, fr, du0 + 0.02, du1 - 0.02, y_pl, y_pl + 0.07, 0.02, 0.075, "DarkMetalFrameDE", uv_scale=1.6)
        # Small steel handle / lock plate
        hc = 0.5 * (du0 + du1)
        add_face_box(sc, fr, hc - 0.10, hc + 0.10, y_pl + 0.92, y_pl + 1.00, 0.055, 0.085, "plinth_dark_de", uv_scale=1.5)
    # Small pitched canopy eave ledge over doors + dark timber fascia
    add_face_box(sc, fr, 0.08, Ld - 0.08, y_pl + door_h + 0.17, y_pl + door_h + 0.25, 0.0, 0.38, "plinth_dark_de", uv_scale=1.8)
    add_face_box(sc, fr, 0.05, Ld - 0.05, y_pl + door_h + 0.25, y_pl + door_h + 0.31, 0.0, 0.44, "roof_slate_de", uv_scale=1.8)
    # Corner timber eave brackets under canopy
    for su in (0.22, Ld - 0.22):
        add_face_box(sc, fr, su - 0.05, su + 0.05, y_pl + door_h - 0.28, y_pl + door_h + 0.17, 0.0, 0.10, "plinth_dark_de", uv_scale=1.5)
        add_face_box(sc, fr, su - 0.05, su + 0.05, y_pl + door_h - 0.28, y_pl + door_h - 0.20, 0.0, 0.34, "plinth_dark_de", uv_scale=1.5)
    # Side louver vent grille + small utility side door on a secondary face
    side_fk = max([fk for fk in faces if fk != door_fk], key=lambda k: bh.faces[k]["L"])
    fr_s = bh.faces[side_fk]
    Ls = float(fr_s["L"])
    if Ls >= 1.8:
        vc = Ls * 0.5
        vw = min(0.62, Ls * 0.36)
        add_face_box(sc, fr_s, vc - vw * 0.5 - 0.05, vc + vw * 0.5 + 0.05,
                     y_pl + 0.55, y_pl + 0.55 + 0.72, 0.0, 0.05, "DarkMetalFrameDE", uv_scale=1.6)
        for sl in range(4):
            sy = y_pl + 0.64 + sl * 0.16
            add_face_box(sc, fr_s, vc - vw * 0.5, vc + vw * 0.5, sy, sy + 0.075, 0.05, 0.075, "plinth_dark_de", uv_scale=1.4)
    # Roof detail: ridge cap tiles, eave gutters & downspouts
    rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
    if bh.roof_h >= 0.8 and l_short >= 2.2:
        cx_r = float(bh.footprint[:, 0].mean())
        cz_r = float(bh.footprint[:, 1].mean())
        y_r = bh.eave_y + bh.roof_h
        n_caps = max(3, int(round(l_long / 0.75)))
        for k in range(n_caps):
            sa_ = -0.5 * l_long + l_long * k / n_caps
            sb_ = -0.5 * l_long + l_long * (k + 1) / n_caps
            hw_r = 0.14
            px, pz = -rz, rx
            def wpt_r(su, y, sd):
                return (cx_r + rx * su + px * sd, y, cz_r + rz * su + pz * sd)
            ins = wpt_r(0.5 * (sa_ + sb_), y_r - 0.6, 0.0)
            t0 = wpt_r(sa_, y_r + 0.10, 0.0)
            t1 = wpt_r(sb_, y_r + 0.10, 0.0)
            b0 = wpt_r(sa_, y_r - 0.06, -hw_r)
            b1 = wpt_r(sb_, y_r - 0.06, -hw_r)
            b2 = wpt_r(sb_, y_r - 0.06, hw_r)
            b3 = wpt_r(sa_, y_r - 0.06, hw_r)
            _quad_out(sc, b0, b1, t1, t0, ins, "plinth_dark_de", uv_scale=1.8)
            _quad_out(sc, b2, b3, t0, t1, ins, "plinth_dark_de", uv_scale=1.8)
        add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.06)
    # Concrete driveway apron extending out from the doors
    p0 = (fr["p0"][0] + fr["ux"] * Ld * 0.5 + fr["nx"] * 0.14,
          fr["p0"][1] + fr["uz"] * Ld * 0.5 + fr["nz"] * 0.14)
    avoid = [b for b in (_check_boxes or bld_boxes or []) if b != own_aabb]
    add_footpath_ribbon(sc, p0, (fr["nx"], fr["nz"]), 2.6, min(Ld - 0.35, 4.8),
                        mat="concrete_conc", lift=0.05, skirt=0.30, avoid_boxes=avoid)


def add_articulated_window_mullions(sc, bh, floors_cap=4, hero=False, face_keys=None,
                                    bays_scale=1.0, min_face_L=3.6, min_floor=1):
    """Overlay crisp 3D vertical + transom mullions on upper-floor compact windows."""
    faces = [str(i) for i in range(4)]
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"])
    fk_allow = set(face_keys) if face_keys is not None else set(faces)
    added = 0
    for fk in faces:
        if fk not in fk_allow:
            continue
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < min_face_L:
            continue
        is_prim = (fk == longest)
        bay_div = (3.4 if (is_prim and hero) else (4.6 if not is_prim else 3.8)) / bays_scale
        max_bays = (6 if hero else 5) if is_prim else (4 if hero else 3)
        if L < 4.2:
            max_bays = 2
            bay_div = 3.0
        bays = max(1, min(max_bays, int(round(L / bay_div))))
        wf = min(bh.floors, floors_cap if not hero else max(floors_cap, min(bh.floors, 6)))
        y_base = float(fr["y_base"])
        y_top = float(fr["y_top"])
        fl_h = (y_top - y_base) / max(1, wf)
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]

        def pt_l(u, y, out_d):
            return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

        margin = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * margin)
        bay_w = span / max(1, bays)
        win_w = min(1.55, bay_w * 0.56)
        win_h = min(1.55, fl_h * 0.54)
        for fl in range(max(0, min_floor), wf):
            cy = y_base + fl * fl_h + fl_h * 0.54
            y0 = max(y_base + 0.35, cy - win_h * 0.5)
            y1 = min(y_top - 0.28, cy + win_h * 0.5)
            if y1 - y0 < 0.50:
                continue
            yt = y0 + (y1 - y0) * 0.66  # transom height (upper casement)
            for b in range(bays):
                cu = margin + (b + 0.5) * bay_w
                u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
                mw = 0.055
                # Vertical center muntin
                sc.mesh.add_quad_auto_uv(
                    pt_l(cu - mw * 0.5, y0, 0.060), pt_l(cu + mw * 0.5, y0, 0.060),
                    pt_l(cu + mw * 0.5, y1, 0.060), pt_l(cu - mw * 0.5, y1, 0.060),
                    "WhiteFrameDE", uv_scale=1.6,
                )
                # Horizontal transom bar
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0, yt - mw * 0.45, 0.060), pt_l(u1, yt - mw * 0.45, 0.060),
                    pt_l(u1, yt + mw * 0.45, 0.060), pt_l(u0, yt + mw * 0.45, 0.060),
                    "WhiteFrameDE", uv_scale=1.6,
                )
                # Small upper vent/transom divider mullion (upper third)
                sc.mesh.add_quad_auto_uv(
                    pt_l(cu - mw * 0.35, yt, 0.060), pt_l(cu + mw * 0.35, yt, 0.060),
                    pt_l(cu + mw * 0.35, y1, 0.060), pt_l(cu - mw * 0.35, y1, 0.060),
                    "WhiteFrameDE", uv_scale=1.6,
                )
                added += 1
    return added


def add_roof_finial(sc, x, y, z, height=0.62, mat="GalvSteelDE"):
    """Turned metal roof finial (base collar + spire + ball)."""
    l0 = sc.to_local(x, y - 0.12, z)
    l1 = sc.to_local(x, y + height, z)
    sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.036, "plinth_dark_de", segs=6, cap_top=False)
    lm = sc.to_local(x, y + height * 0.62, z)
    lt = sc.to_local(x, y + height * 0.80, z)
    sc.mesh.add_cylinder_world(lm[0], lm[1], lm[2], lt[2], 0.085, mat, segs=8, cap_top=True)
    lb = sc.to_local(x, y + height * 0.86, z)
    sc.mesh.add_cylinder_world(lt[0], lt[1], lt[2], lb[2], 0.045, "plinth_dark_de", segs=6, cap_top=True)


def add_scalloped_valance(sc, awpt, au0, au1, aw_y, aw_drop, aw_depth, mat="RedSteelDE"):
    """Cycle 4: authentic scalloped/pleated red fabric awning valance with cream trim."""
    span = au1 - au0
    if span < 0.8:
        return
    n_sc = max(3, int(round(span / 0.42)))
    sw_ = span / float(n_sc)
    aw_out = awpt(0.5 * (au0 + au1), aw_y - aw_drop - 0.12, aw_depth + 2.0)
    for k in range(n_sc):
        sa = au0 + k * sw_
        sb = sa + sw_
        sm = 0.5 * (sa + sb)
        vt_l = awpt(sa, aw_y - aw_drop + 0.01, aw_depth - 0.01)
        vt_m = awpt(sm, aw_y - aw_drop + 0.01, aw_depth - 0.01)
        vt_r = awpt(sb, aw_y - aw_drop + 0.01, aw_depth - 0.01)
        va_l = awpt(sa, aw_y - aw_drop - 0.07, aw_depth)
        va_m = awpt(sm, aw_y - aw_drop - 0.25, aw_depth + 0.02)
        va_r = awpt(sb, aw_y - aw_drop - 0.07, aw_depth)
        # two-quad curved scallop tab
        _quad_out(sc, vt_l, vt_m, va_m, va_l, aw_out, mat, uv_scale=2.0)
        _quad_out(sc, vt_m, vt_r, va_r, va_m, aw_out, mat, uv_scale=2.0)
        # cream trim ribbon along scallop bottom edge
        tr = 0.034
        tb_l = awpt(sa, aw_y - aw_drop - 0.07 - tr, aw_depth + 0.02)
        tb_m = awpt(sm, aw_y - aw_drop - 0.25 - tr, aw_depth + 0.04)
        tb_r = awpt(sb, aw_y - aw_drop - 0.07 - tr, aw_depth + 0.02)
        _quad_out(sc, va_l, va_m, tb_m, tb_l, aw_out, "WhiteFrameDE", uv_scale=2.0)
        _quad_out(sc, va_m, va_r, tb_r, tb_m, aw_out, "WhiteFrameDE", uv_scale=2.0)
        # pleat fold ridge at each tab boundary
        if k > 0:
            pt0 = awpt(sa, aw_y - aw_drop + 0.01, aw_depth + 0.01)
            pt1 = awpt(sa, aw_y - aw_drop - 0.14, aw_depth + 0.045)
            sc_out = awpt(sa, aw_y - aw_drop - 0.07, aw_depth + 0.16)
            _quad_out(sc, pt0, sc_out, pt1, pt1, aw_out, mat, uv_scale=2.0)


def add_roof_monitor(sc, cx, cz, rx, rz, L_long, L_short, y_eave, roof_h, wall_mat, roof_mat):
    """Raised ridge roof-monitor lantern (cupola) running along the ridge of a hip/pitched roof.
    Cycle 4: authentic slate ridge cap tiles, turned finials, vent stacks, gable louvers,
    and articulated upper window mullions on every monitor bay."""
    y_ridge = y_eave + roof_h
    mh = 1.35            # monitor side wall height
    m_half_w = 0.95      # half width perpendicular to ridge
    m_half_l = max(2.4, min(4.4, L_long * 0.24))
    px, pz = -rz, rx
    y_b = y_ridge - 0.55
    y_t = y_ridge + 0.15 + mh

    def wpt(su, y, sd):
        return (cx + rx * su + px * sd, y, cz + rz * su + pz * sd)

    ins = wpt(0.0, y_ridge, 0.0)
    # Monitor side walls (long sides)
    for sd in (-m_half_w, m_half_w):
        _quad_out(sc, wpt(-m_half_l, y_b, sd), wpt(m_half_l, y_b, sd),
                  wpt(m_half_l, y_t, sd), wpt(-m_half_l, y_t, sd), ins, wall_mat, uv_scale=2.0)
    # Monitor end walls
    for su in (-m_half_l, m_half_l):
        _quad_out(sc, wpt(su, y_b, -m_half_w), wpt(su, y_b, m_half_w),
                  wpt(su, y_t, m_half_w), wpt(su, y_t, -m_half_w), ins, wall_mat, uv_scale=2.0)
    # Monitor pitched cap roof
    y_a = y_t + 0.95
    ov = 0.28
    bel = wpt(0.0, y_b - 0.6, 0.0)
    for sd in (-1.0, 1.0):
        _quad_out(sc, wpt(-m_half_l - ov, y_t, sd * (m_half_w + ov)),
                  wpt(m_half_l + ov, y_t, sd * (m_half_w + ov)),
                  wpt(m_half_l + ov, y_a, 0.0), wpt(-m_half_l - ov, y_a, 0.0), bel, roof_mat, uv_scale=1.8)
    # Gable triangles on monitor ends
    for su in (-m_half_l, m_half_l):
        _tri_out(sc, wpt(su, y_t, -m_half_w), wpt(su, y_t, m_half_w), wpt(su, y_a, 0.0), ins, wall_mat)
    # Monitor windows: 4 louvered/glass bays on each long side + articulated mullions & sills
    n_mw = max(3, int(round((2.0 * m_half_l) / 1.65)))
    for sd in (-1.0, 1.0):
        for k in range(n_mw):
            u_c = -m_half_l + (2.0 * m_half_l) * (k + 0.5) / n_mw
            ww = min(0.95, (2.0 * m_half_l / n_mw) * 0.60)
            # Frame
            _quad_out(sc, wpt(u_c - ww * 0.5 - 0.06, y_t - 1.02, sd * (m_half_w + 0.025)),
                      wpt(u_c + ww * 0.5 + 0.06, y_t - 1.02, sd * (m_half_w + 0.025)),
                      wpt(u_c + ww * 0.5 + 0.06, y_t - 0.20, sd * (m_half_w + 0.025)),
                      wpt(u_c - ww * 0.5 - 0.06, y_t - 0.20, sd * (m_half_w + 0.025)),
                      ins, "WhiteFrameDE", uv_scale=2.0)
            # Glass
            _quad_out(sc, wpt(u_c - ww * 0.5, y_t - 0.96, sd * (m_half_w + 0.04)),
                      wpt(u_c + ww * 0.5, y_t - 0.96, sd * (m_half_w + 0.04)),
                      wpt(u_c + ww * 0.5, y_t - 0.26, sd * (m_half_w + 0.04)),
                      wpt(u_c - ww * 0.5, y_t - 0.26, sd * (m_half_w + 0.04)),
                      ins, "THA7WindowAtlasDE", uv_scale=1.6)
            # Articulated vertical center mullion + horizontal transom + sill ledge
            dm = sd * (m_half_w + 0.058)
            _quad_out(sc, wpt(u_c - 0.03, y_t - 0.96, dm), wpt(u_c + 0.03, y_t - 0.96, dm),
                      wpt(u_c + 0.03, y_t - 0.26, dm), wpt(u_c - 0.03, y_t - 0.26, dm),
                      ins, "WhiteFrameDE", uv_scale=1.6)
            yt_ = y_t - 0.56
            _quad_out(sc, wpt(u_c - ww * 0.5, yt_ - 0.03, dm), wpt(u_c + ww * 0.5, yt_ - 0.03, dm),
                      wpt(u_c + ww * 0.5, yt_ + 0.03, dm), wpt(u_c - ww * 0.5, yt_ + 0.03, dm),
                      ins, "WhiteFrameDE", uv_scale=1.6)
            _quad_out(sc, wpt(u_c - 0.02, yt_, dm), wpt(u_c + 0.02, yt_, dm),
                      wpt(u_c + 0.02, y_t - 0.26, dm), wpt(u_c - 0.02, y_t - 0.26, dm),
                      ins, "WhiteFrameDE", uv_scale=1.6)
            # Sill ledge
            _quad_out(sc, wpt(u_c - ww * 0.5 - 0.09, y_t - 1.05, sd * (m_half_w + 0.02)),
                      wpt(u_c + ww * 0.5 + 0.09, y_t - 1.05, sd * (m_half_w + 0.02)),
                      wpt(u_c + ww * 0.5 + 0.09, y_t - 1.05, sd * (m_half_w + 0.12)),
                      wpt(u_c - ww * 0.5 - 0.09, y_t - 1.05, sd * (m_half_w + 0.12)),
                      bel, "granite_de", uv_scale=2.0)
    # --- Cycle 4: authentic slate ridge tiles along monitor cap ridge ---
    rl = m_half_l + ov
    n_rt = max(7, int(round((2.0 * rl) / 0.58)))
    for k in range(n_rt):
        sa = -rl + (2.0 * rl) * k / n_rt
        sb = -rl + (2.0 * rl) * (k + 1) / n_rt
        sm = 0.5 * (sa + sb)
        hw_r = 0.15
        y_top_r = y_a + 0.17
        y_bot_r = y_a - 0.04
        ctr_r = wpt(sm, y_a - 0.5, 0.0)
        a0 = wpt(sa, y_bot_r, -hw_r * 1.15)
        a1 = wpt(sa, y_top_r - 0.03, 0.0)
        a2 = wpt(sa, y_bot_r, hw_r * 1.15)
        b0 = wpt(sb, y_bot_r, -hw_r * 1.15)
        b1 = wpt(sb, y_top_r, -hw_r * 0.72)
        b2 = wpt(sb, y_top_r, hw_r * 0.72)
        b3 = wpt(sb, y_bot_r, hw_r * 1.15)
        _quad_out(sc, a0, b0, b1, a1, ctr_r, "roof_slate_de", uv_scale=1.8)
        _quad_out(sc, a2, b3, b2, a1, ctr_r, "roof_slate_de", uv_scale=1.8)
        # Raised overlap joint lip between tiles
        if k > 0:
            ja = wpt(sa, y_top_r + 0.05, 0.0)
            jl = wpt(sa, y_top_r - 0.05, -hw_r * 0.85)
            jr = wpt(sa, y_top_r - 0.05, hw_r * 0.85)
            _quad_out(sc, jl, jr, ja, ja, ctr_r, "plinth_dark_de", uv_scale=1.8)
    # End ridge caps
    for su_e in (-rl, rl):
        e_pts = [wpt(su_e, y_a - 0.04, -0.17), wpt(su_e, y_a - 0.04, 0.17),
                 wpt(su_e, y_a + 0.20, 0.0)]
        _tri_out(sc, e_pts[0], e_pts[1], e_pts[2], ins, "plinth_dark_de")
    # --- Turned ridge finials at both ends of monitor ---
    for su_f in (-(rl - 0.08), (rl - 0.08)):
        fx, _, fz = wpt(su_f, y_a, 0.0)
        add_roof_finial(sc, fx, y_a + 0.10, fz, height=0.72, mat="GalvSteelDE")
    # --- Galvanized roof vent stacks on monitor cap slopes ---
    for (su_v, sd_v) in ((-2.55, 0.48), (-0.90, -0.46), (0.90, 0.48), (2.55, -0.46)):
        if abs(su_v) > m_half_l - 0.35:
            continue
        frac = abs(sd_v) / (m_half_w + ov)
        y_srf = y_a - (y_a - y_t) * frac
        vx, _, vz = wpt(su_v, 0.0, sd_v)
        l0 = sc.to_local(vx, y_srf - 0.15, vz)
        l1 = sc.to_local(vx, y_srf + 0.56, vz)
        sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.095, "GalvSteelDE", segs=8, cap_top=False)
        l2 = sc.to_local(vx, y_srf + 0.66, vz)
        sc.mesh.add_cylinder_world(l1[0], l1[1], l1[2], l2[2], 0.155, "plinth_dark_de", segs=8, cap_top=True)
    # --- Louver vent slats in both monitor gable triangles ---
    for su_g in (-m_half_l, m_half_l):
        n_g = 1.0 if su_g > 0 else -1.0
        g_out = (ins[0] - n_g * 1.2, y_t + 0.2, ins[2])
        for lv in range(3):
            yl = y_t + 0.18 + lv * 0.14
            wl = 0.42 - lv * 0.08
            a_ = wpt(su_g, yl, -wl)
            b_ = wpt(su_g, yl, wl)
            c_ = wpt(su_g, yl + 0.085, wl * 0.85)
            d_ = wpt(su_g, yl + 0.085, -wl * 0.85)
            _quad_out(sc, a_, b_, c_, d_, g_out, "plinth_dark_de", uv_scale=1.6)
    return True


# ---------------------------------------------------------------------------
# Standard LoD2 hillside building builder
# ---------------------------------------------------------------------------
_check_boxes = None  # optional precomputed list of building AABBs for cross-building clearance checks


def add_standard_building(sc, b, bbox, idx, corners=None, light=False, bld_boxes=None, extra_detail=False, yard_detail=False):
    if corners is None:
        corners = safe_building_corners(sc, b["polygon_world"], bbox, pad=0.85, margin=0.8)
    if corners is None:
        return None
    area = float(b.get("area_m2") or 100.0)
    btype = str(b.get("building_type") or "yes").lower()
    h_target = float(b.get("height_m") or 9.0)
    area_eff = 0.0 if light else area

    wall_palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de",
                    "plaster_grey_de", "brick_sand_de", "plaster_warm_de", "brick_red_de"]
    w_mat = wall_palette[idx % len(wall_palette)]
    if btype in ("detached", "house", "chalet"):
        w_mat = ("plaster_warm_de", "plaster_cream_de", "brick_sand_de", "plaster_grey_de")[idx % 4]
    if btype == "garage":
        w_mat = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
    if btype == "ruins":
        w_mat = "stone_wall_de"

    tiny = area < (13.0 if extra_detail else 24.0)
    if btype == "garage" and area < 30.0:
        roof = "flat" if area < 20.0 else "gable"
        floors = 1
        floor_h = 2.75
    elif tiny:
        roof = "gable"
        floors = 1
        floor_h = max(2.7, min(3.2, h_target - 1.4))
    else:
        rsel = idx % 4
        if h_target >= 13.0:
            roof = "hip" if rsel % 2 == 0 else "gable"
        else:
            roof = "gable" if rsel != 0 else "hip"
        if btype == "apartments" and h_target >= 10.0:
            roof = "hip" if rsel % 2 == 0 else "gable"
        roof_allow = 2.7 if roof in ("gable", "hip") else 0.5
        wall_h = max(3.0, h_target - roof_allow - 0.65)
        floors = max(1, min(6, int(round(wall_h / 3.0))))
        floor_h = max(2.75, min(3.3, wall_h / floors))

    if roof == "flat":
        r_mat = "concrete_conc"
    elif h_target < 8.0 and idx % 2 == 0:
        r_mat = "roof_clay_de"
    else:
        r_mat = "roof_slate_de" if (idx % 3 != 1 or h_target >= 12.0) else "roof_clay_de"

    bh = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=r_mat, wall_mat=w_mat, plinth_h=0.68 if not tiny else 0.45,
        mask=False, collider=True, name=f"b_{idx:03d}",
    )
    faces = [str(i) for i in range(4)]
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"])

    # --- Cycle 4: authentic garages (sectional steel doors, frames, canopy, ridge caps, apron) ---
    if btype == "garage":
        # Keep structured garage roof / wall finish, then emit true garage hardware & apron
        own_aabb_g = _bld_aabb(b["polygon_world"])
        add_garage_details(sc, bh, corners, area, idx, bbox, bld_boxes=bld_boxes, own_aabb=own_aabb_g)
        return bh

    # Decide entry portal face (medium/tall houses) and balcony face (taller apartments)
    door_fk = None
    if extra_detail:
        do_portal = (not tiny) and area_eff >= 15.0
        portal_side_idx = idx % 3
    else:
        do_portal = (not tiny) and area_eff >= 55.0 and floors >= 2 and (idx % 3 == 0)
        portal_side_idx = None
    if do_portal:
        min_door_L = 2.4 if (extra_detail and floors == 1) else (4.4 if extra_detail else 5.2)
        others = [fk for fk in faces if fk != longest and bh.faces[fk]["L"] >= min_door_L]
        if others:
            first_c = others[portal_side_idx % len(others)] if extra_detail else others[0]
            cand_list = [first_c] + [fk for fk in others if fk != first_c] if extra_detail else [others[0]]
            for cand_fk in cand_list:
                if face_clear_out(sc, bh.faces[cand_fk], 1.15):
                    door_fk = cand_fk
                    bh.add_entry_door(door_fk, width=1.02, height=2.16, with_canopy=(bh.faces[cand_fk]["L"] >= 4.0))
                    break

    skip_fls = {}
    tail = str(b.get("tail") or "")
    if tail in ("z5w0", "z5w8"):
        # Dedicated hillside apartment block upgrades: 2 balcony stacks + flower boxes per block (budget-tuned)
        own_aabb = _bld_aabb(b["polygon_world"])
        long_faces = sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True)
        added_stacks = 0
        for fk in long_faces:
            fr_ = bh.faces[fk]
            Lk = float(fr_["L"])
            if Lk < 11.0 or fk == door_fk:
                continue
            # verify depth 1.15 is clear of asphalt AND other nearby building boxes
            clear_b = True
            for ui in range(3, 10):
                u = Lk * ui / 10.0
                wx_ = fr_["p0"][0] + fr_["ux"] * u + fr_["nx"] * 1.15
                wz_ = fr_["p0"][1] + fr_["uz"] * u + fr_["nz"] * 1.15
                if sc.is_asphalt(wx_, wz_):
                    clear_b = False
                    break
                for ob in (_check_boxes or bld_boxes or []):
                    if ob == own_aabb:
                        continue
                    if ob[0] - 0.25 <= wx_ <= ob[1] + 0.25 and ob[2] - 0.25 <= wz_ <= ob[3] + 0.25:
                        clear_b = False
                        break
                if not clear_b:
                    break
            if not clear_b:
                continue
            nb = max(3, min(5, int(round(Lk / 5.4))))
            if Lk >= 20.0 and added_stacks == 0:
                # Primary long face: 2 lush flower balcony bays on floors 1-2 + 1 chamfered planter bay on floor 2
                bh.add_balcony_stack(fk, bay_indices=[1, nb - 2] if nb >= 4 else [1],
                                     floors=[1, 2], depth=1.05, style="metal_railing",
                                     parapet_h=1.03, flowers="lush")
                skip_fls[fk] = {1, 2}
                bh.add_balcony_stack(fk, bay_indices=[0], floors=[2], depth=1.08,
                                     style="chamfered_concrete", parapet_h=1.02, flowers="planters")
                skip_fls[fk].update({2})
                added_stacks += 1
            elif Lk >= 11.0 and added_stacks >= 1 and (bld_boxes or _check_boxes):
                # Second face: compact single lush bay balcony on floor 1
                bh.add_balcony_stack(fk, bay_indices=[1], floors=[1], depth=1.0,
                                     style="metal_railing", parapet_h=1.02, flowers="lush")
                skip_fls[fk] = {1}
                added_stacks += 1
            if added_stacks >= 2:
                break
    elif extra_detail and (not tiny) and floors >= 2 and area_eff >= 55.0:
        # Extra-detail houses (Z1/Z8): one compact lush balcony stack on a clear long face
        for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
            if bh.faces[fk]["L"] >= 8.0 and fk != door_fk and face_clear_out(sc, bh.faces[fk], 1.35):
                fls = [1]
                bh.add_balcony_stack(fk, bay_indices=[1], floors=fls,
                                     depth=0.95, style="metal_railing", parapet_h=1.0, flowers="lush")
                skip_fls[fk] = set(fls)
                break
    elif (not tiny) and floors >= 3 and area_eff >= 115.0 and idx % 2 == 0:
        for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
            if bh.faces[fk]["L"] >= 10.5 and fk != door_fk and face_clear_out(sc, bh.faces[fk], 1.5):
                nb = max(3, min(4, int(round(bh.faces[fk]["L"] / 5.2))))
                bays_idx = [1, nb - 2] if nb >= 4 else [1]
                bh.add_balcony_stack(fk, bay_indices=bays_idx, floors=[1, 2],
                                     depth=1.0, style="metal_railing", parapet_h=1.02, flowers="lush")
                skip_fls[fk] = {1, 2}
                break

    emit_compact_windows_ks(
        sc, bh, floors_cap=4, hero=False, skip_ground_face=door_fk,
        tiny=(btype == "garage" and area < (20.0 if extra_detail else 26.0)),
        bays_scale=1.0, skip_floors_by_face=skip_fls, door_faces=set(),
        min_face_L=(2.2 if extra_detail else 3.6),
    )

    # Roof articulation: chimney, dormer, skylight, gutter (budget-aware)
    if roof in ("gable", "hip") and not tiny and max(bh.faces["0"]["L"], bh.faces["1"]["L"]) >= 6.5:
        rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
        if l_short >= 4.4:
            if idx % 10 < 7 or extra_detail:
                off_u = (0.26 if idx % 2 == 0 else -0.25) * l_long
                perp = 0.0 if roof == "gable" else 0.18 * l_short
                add_chimney(sc, bh, rx, rz, off_u, perp,
                            mat_name=("stone_wall_de" if idx % 3 == 0 else "brick_red_de"),
                            width=0.62 if area >= 85 else 0.52)
            if area >= 85.0 and bh.roof_h >= 2.0 and l_long >= 8.5 and (idx % 3 != 2 or extra_detail):
                side = 1.0 if idx % 2 == 0 else -1.0
                along = (0.18 if idx % 4 < 2 else -0.18) * l_long
                add_roof_dormer(sc, bh, rx, rz, side, along, w_mat, r_mat)
                if extra_detail and area >= 125.0 and l_long >= 12.0:
                    add_roof_dormer(sc, bh, rx, rz, -side, -along, w_mat, r_mat, dw=1.35)
            elif area >= 55.0 and bh.roof_h >= 1.55 and idx % 2 == 1:
                side = 1.0 if idx % 4 == 1 else -1.0
                add_skylight(sc, bh, rx, rz, 0.0, side * 0.24 * l_short)
            if area >= 65.0 and (idx % 2 == 0 or extra_detail):
                add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
        # Cycle 13: small louvered attic vents in gable triangles of Z4/Z7 hillside houses (budget-aware every 2nd house)
        if (roof == "gable" and (not tiny) and area >= 55.0 and idx % 2 == 0 and bh.roof_h >= 1.65
                and sc.name in ("ks067_center_north", "ks067_south_village_east", "ks067_south_village_west", "ks067_west_waldvilla")):
            _gfaces = sorted(faces, key=lambda k: bh.faces[k]["L"])
            _vents = 0
            for _fk in _gfaces[:2]:
                if abs(bh.faces[_fk]["L"] - l_short) < 1.2 and bh.faces[_fk]["L"] >= 4.6:
                    if add_gable_louver_vent(sc, bh, _fk, y_frac=0.34, vw=0.92, vh=0.68):
                        _vents += 1
                        if _vents >= 2:
                            break
        # Cycle 5: small louvered attic vents on remaining hip roofs (blocks lacking dormer/skylight)
        if roof == "hip":
            has_dormer = (area >= 85.0 and bh.roof_h >= 2.0 and l_long >= 8.5 and (idx % 3 != 2 or extra_detail))
            has_sky = (not has_dormer) and area >= 55.0 and bh.roof_h >= 1.55 and idx % 2 == 1
            if not has_dormer and not has_sky:
                add_hip_roof_vents(sc, bh, rx, rz, l_long, l_short)
            elif area >= 90.0 and l_short >= 6.5:
                add_hip_roof_vents(sc, bh, rx, rz, l_long, l_short)

    # --- Cycle 4: Z1/Z8 full-detail houses: paver driveway/walkway, letterbox,
    # articulated window mullions & raised eave/fascia trim ---
    if extra_detail and (not tiny):
        own_aabb = _bld_aabb(b["polygon_world"])
        avoid = [bb for bb in (_check_boxes or bld_boxes or []) if bb != own_aabb and bb != _bld_aabb(b["polygon_world"])]
        # choose portal face if available, otherwise longest clear face
        drive_fk = door_fk
        if drive_fk is None:
            for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
                if bh.faces[fk]["L"] >= 4.2 and face_clear_out(sc, bh.faces[fk], 2.0):
                    drive_fk = fk
                    break
        if drive_fk is not None:
            fr_d = bh.faces[drive_fk]
            Ld = float(fr_d["L"])
            # Paver walkway from portal steps (or wall) out to garden/road edge
            walk_start_d = 0.78 if drive_fk == door_fk else 0.35
            p_walk = (fr_d["p0"][0] + fr_d["ux"] * Ld * 0.5 + fr_d["nx"] * walk_start_d,
                      fr_d["p0"][1] + fr_d["uz"] * Ld * 0.5 + fr_d["nz"] * walk_start_d)
            add_footpath_ribbon(sc, p_walk, (fr_d["nx"], fr_d["nz"]), 2.8, 1.15,
                                mat="granite_de", lift=0.065, skirt=0.30, avoid_boxes=avoid)
            # Cobble/stone paver driveway bay beside the walkway for larger houses
            if area_eff >= 60.0 and Ld >= 7.0:
                u_drv = Ld * (0.72 if drive_fk == door_fk else 0.5)
                p_drv = (fr_d["p0"][0] + fr_d["ux"] * u_drv + fr_d["nx"] * 0.22,
                         fr_d["p0"][1] + fr_d["uz"] * u_drv + fr_d["nz"] * 0.22)
                add_footpath_ribbon(sc, p_drv, (fr_d["nx"], fr_d["nz"]), 3.4, 2.55,
                                    mat="granite_de", lift=0.045, skirt=0.28, avoid_boxes=avoid)
            # Roadside letterbox at outer edge of front yard (strictly off asphalt)
            lb_u = Ld * (0.18 if drive_fk == door_fk else 0.82)
            for lb_d in (3.45, 3.0, 2.55):
                lx = fr_d["p0"][0] + fr_d["ux"] * lb_u + fr_d["nx"] * lb_d
                lz = fr_d["p0"][1] + fr_d["uz"] * lb_u + fr_d["nz"] * lb_d
                yaw_lb = math.degrees(math.atan2(-fr_d["uz"], fr_d["ux"]))
                if add_letterbox(sc, lx, lz, yaw_deg=yaw_lb):
                    break
        # Articulated upper-floor window mullions on large houses (2-3 storey)
        if area_eff >= 80.0 and floors >= 2 and max(bh.faces[fk]["L"] for fk in faces) >= 9.0:
            prim_fk = max(faces, key=lambda k: bh.faces[k]["L"])
            add_articulated_window_mullions(sc, bh, floors_cap=4, hero=False, face_keys={prim_fk},
                                            bays_scale=1.0, min_face_L=8.5, min_floor=1)
        # Raised eave fascia/bargeboard trim on gable roofs
        if roof == "gable" and bh.roof_h >= 1.6:
            rx2, rz2, ll2, ls2 = ridge_axis_from_footprint(corners)
            cx2 = float(bh.footprint[:, 0].mean())
            cz2 = float(bh.footprint[:, 1].mean())
            px2, pz2 = -rz2, rx2
            y_e2 = bh.eave_y - 0.06
            half_ov = 0.5 * ls2 + 0.24
            for sgn in (-1.0, 1.0):
                w_a = (cx2 - rx2 * (ll2 * 0.5 + 0.22) + px2 * sgn * half_ov,
                       y_e2, cz2 - rz2 * (ll2 * 0.5 + 0.22) + pz2 * sgn * half_ov)
                w_b = (cx2 + rx2 * (ll2 * 0.5 + 0.22) + px2 * sgn * half_ov,
                       y_e2, cz2 + rz2 * (ll2 * 0.5 + 0.22) + pz2 * sgn * half_ov)
                top_a = (w_a[0], y_e2 + 0.15, w_a[2])
                top_b = (w_b[0], y_e2 + 0.15, w_b[2])
                _quad_out(sc, w_a, w_b, top_b, top_a, (cx2, y_e2 + 0.7, cz2), "plinth_dark_de", uv_scale=2.0)

    # --- Cycle 5: hillside houses in Z2/Z4/Z7: grounded paver walkway, apron & roadside letterbox ---
    if yard_detail and (not tiny):
        own_aabb = _bld_aabb(b["polygon_world"])
        avoid = [bb for bb in (_check_boxes or bld_boxes or []) if bb != own_aabb and bb != _bld_aabb(b["polygon_world"])]
        drive_fk = door_fk
        if drive_fk is None:
            for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
                if bh.faces[fk]["L"] >= 4.2 and face_clear_out(sc, bh.faces[fk], 2.0):
                    drive_fk = fk
                    break
        if drive_fk is not None:
            fr_d = bh.faces[drive_fk]
            Ld = float(fr_d["L"])
            walk_start_d = 0.78 if drive_fk == door_fk else 0.35
            p_walk = (fr_d["p0"][0] + fr_d["ux"] * Ld * 0.5 + fr_d["nx"] * walk_start_d,
                      fr_d["p0"][1] + fr_d["uz"] * Ld * 0.5 + fr_d["nz"] * walk_start_d)
            add_footpath_ribbon(sc, p_walk, (fr_d["nx"], fr_d["nz"]), 2.6, 1.10,
                                mat="granite_de", lift=0.06, skirt=0.28, avoid_boxes=avoid)
            if area_eff >= 70.0 and Ld >= 7.5:
                u_drv = Ld * (0.72 if drive_fk == door_fk else 0.5)
                p_drv = (fr_d["p0"][0] + fr_d["ux"] * u_drv + fr_d["nx"] * 0.22,
                         fr_d["p0"][1] + fr_d["uz"] * u_drv + fr_d["nz"] * 0.22)
                add_footpath_ribbon(sc, p_drv, (fr_d["nx"], fr_d["nz"]), 3.2, 2.35,
                                    mat="granite_de", lift=0.045, skirt=0.26, avoid_boxes=avoid)
            lb_u = Ld * (0.18 if drive_fk == door_fk else 0.82)
            for lb_d in (3.35, 2.95, 2.55):
                lx = fr_d["p0"][0] + fr_d["ux"] * lb_u + fr_d["nx"] * lb_d
                lz = fr_d["p0"][1] + fr_d["uz"] * lb_u + fr_d["nz"] * lb_d
                if any(bb[0] - 0.25 <= lx <= bb[1] + 0.25 and bb[2] - 0.25 <= lz <= bb[3] + 0.25 for bb in avoid):
                    continue
                yaw_lb = math.degrees(math.atan2(-fr_d["uz"], fr_d["ux"]))
                if add_letterbox(sc, lx, lz, yaw_deg=yaw_lb):
                    break
        # Subtle raised eave fascia/bargeboard trim on gable roofs (area-gated)
        if roof == "gable" and bh.roof_h >= 1.6 and area_eff >= 55.0:
            rx2, rz2, ll2, ls2 = ridge_axis_from_footprint(corners)
            cx2 = float(bh.footprint[:, 0].mean())
            cz2 = float(bh.footprint[:, 1].mean())
            px2, pz2 = -rz2, rx2
            y_e2 = bh.eave_y - 0.06
            half_ov = 0.5 * ls2 + 0.24
            for sgn in (-1.0, 1.0):
                w_a = (cx2 - rx2 * (ll2 * 0.5 + 0.22) + px2 * sgn * half_ov,
                       y_e2, cz2 - rz2 * (ll2 * 0.5 + 0.22) + pz2 * sgn * half_ov)
                w_b = (cx2 + rx2 * (ll2 * 0.5 + 0.22) + px2 * sgn * half_ov,
                       y_e2, cz2 + rz2 * (ll2 * 0.5 + 0.22) + pz2 * sgn * half_ov)
                top_a = (w_a[0], y_e2 + 0.14, w_a[2])
                top_b = (w_b[0], y_e2 + 0.14, w_b[2])
                _quad_out(sc, w_a, w_b, top_b, top_a, (cx2, y_e2 + 0.7, cz2), "plinth_dark_de", uv_scale=2.0)

    return bh


# ---------------------------------------------------------------------------
# Stone walls, guardrails, pads, props, cars, trees
# ---------------------------------------------------------------------------
def add_wall_segment_stone(sc, p0, p1, thickness=0.55, height=0.8, clearance=1.6, step=3.2,
                           mat_name="stone_wall_de", register_collider=True):
    """Grounded dry-stone retaining wall / culvert parapet along p0->p1 (skips if asphalt too close)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hl = 0.5 * thickness
    n_seg = max(1, int(round(L / step)))
    added = 0
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        ax, az = p0[0] + dx * t0, p0[1] + dz * t0
        bx, bz = p0[0] + dx * t1, p0[1] + dz * t1
        corners = [
            (ax + nx * hl, az + nz * hl),
            (bx + nx * hl, bz + nz * hl),
            (bx - nx * hl, bz - nz * hl),
            (ax - nx * hl, az - nz * hl),
        ]
        if not poly_clear(sc, corners, pad=clearance, check_interior=False):
            continue
        gs = [sc.ground_y(x, z) for x, z in corners] + [sc.ground_y(ax, az), sc.ground_y(bx, bz)]
        y_bot = min(gs) - 1.35
        y_top = max(gs) + height
        add_prism_world(sc, corners, y_bot, y_top, mat_name, uv_scale=2.2, cap_top=True)
        add_prism_world(sc, [
            (ax + nx * (hl + 0.05), az + nz * (hl + 0.05)),
            (bx + nx * (hl + 0.05), bz + nz * (hl + 0.05)),
            (bx - nx * (hl + 0.05), bz - nz * (hl + 0.05)),
            (ax - nx * (hl + 0.05), az - nz * (hl + 0.05)),
        ], y_top, y_top + 0.11, "granite_de", uv_scale=2.0, cap_top=True)
        if register_collider:
            mcx, mcz = 0.5 * (ax + bx), 0.5 * (az + bz)
            seg_len = math.hypot(bx - ax, bz - az)
            yaw_deg = math.degrees(math.atan2(-(bz - az), bx - ax))
            sc.register_collision_box(
                f"{sc.name}_wall_{len(sc.collision_boxes):03d}", "wall", mcx, mcz, seg_len, thickness, yaw_deg,
                min(gs), (y_top - min(gs)),
            )
        added += 1
    return added


def add_guardrail_along(sc, pts_xz, offset=5.2, post_step=4.2, height=0.82, side=1.0):
    """Granite guardrail posts + steel rail along a road polyline, strictly off asphalt."""
    added = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1.5:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz * side, ux * side
        n_posts = max(1, int(round(L / post_step)))
        prev_pt = None
        for k in range(n_posts + 1):
            t = k / float(n_posts)
            mx, mz = x0 + dx * t, z0 + dz * t
            placed_here = False
            for off in (offset + 1.2, offset + 2.4, offset + 0.2, offset + 3.6, offset - 0.8):
                px, pz = mx + nx * off, mz + nz * off
                if sc.is_asphalt(px, pz):
                    continue
                clear = True
                for ox, oz in ((0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
                    if sc.is_asphalt(px + ox, pz + oz):
                        clear = False
                        break
                if not clear:
                    continue
                gy = sc.ground_y(px, pz)
                l0 = sc.to_local(px, gy - 0.35, pz)
                l1 = sc.to_local(px, gy + height, pz)
                sc.mesh.add_box_world((l0[0] - 0.14, l0[1] - 0.14, l0[2]),
                                      (l1[0] + 0.14, l1[1] + 0.14, l1[2] + 0.14),
                                      "granite_de", uv_scale=1.6, skip_bottom=True)
                lb0 = sc.to_local(px, gy + height - 0.16, pz)
                lb1 = sc.to_local(px, gy + height - 0.04, pz)
                sc.mesh.add_box_world((lb0[0] - 0.15, lb0[1] - 0.15, lb0[2]),
                                      (lb1[0] + 0.15, lb1[1] + 0.15, lb1[2] + 0.15),
                                      "WhiteStripeDE", uv_scale=1.4, skip_bottom=True)
                if prev_pt is not None:
                    p_prev, y_prev = prev_pt
                    seg_l = math.hypot(px - p_prev[0], pz - p_prev[1])
                    if 1.0 <= seg_l <= 8.0:
                        steps = max(1, int(round(seg_l / 2.5)))
                        for s_i in range(steps):
                            ta, tb = s_i / steps, (s_i + 1) / steps
                            ax = p_prev[0] + (px - p_prev[0]) * ta
                            az = p_prev[1] + (pz - p_prev[1]) * ta
                            bx = p_prev[0] + (px - p_prev[0]) * tb
                            bz = p_prev[1] + (pz - p_prev[1]) * tb
                            ya = y_prev + (gy - y_prev) * ta + height - 0.14
                            yb = y_prev + (gy - y_prev) * tb + height - 0.14
                            if sc.is_asphalt(0.5 * (ax + bx), 0.5 * (az + bz)):
                                continue
                            la = sc.to_local(ax, ya, az)
                            lb = sc.to_local(bx, yb, bz)
                            sdx, sdz = lb[0] - la[0], lb[2] - la[2]
                            sl = math.hypot(sdx, sdz) or 1.0
                            hx, hz = -sdz / sl * 0.045, sdx / sl * 0.045
                            if hx == 0 and hz == 0:
                                hx = 0.045
                            # 4-sided compact rail beam (front, back, top, bottom)
                            f_pts = [(la[0] - hx, la[1], la[2] - hz), (lb[0] - hx, lb[1], lb[2] - hz)]
                            b_pts = [(la[0] + hx, la[1], la[2] + hz), (lb[0] + hx, lb[1], lb[2] + hz)]
                            sc.mesh.add_quad_auto_uv(f_pts[0], f_pts[1], (f_pts[1][0], f_pts[1][1] + 0.14, f_pts[1][2]),
                                                     (f_pts[0][0], f_pts[0][1] + 0.14, f_pts[0][2]), "GalvSteelDE", uv_scale=2.0)
                            sc.mesh.add_quad_auto_uv(b_pts[1], b_pts[0], (b_pts[0][0], b_pts[0][1] + 0.14, b_pts[0][2]),
                                                     (b_pts[1][0], b_pts[1][1] + 0.14, b_pts[1][2]), "GalvSteelDE", uv_scale=2.0)
                            sc.mesh.add_quad_auto_uv((f_pts[0][0], f_pts[0][1] + 0.14, f_pts[0][2]),
                                                     (f_pts[1][0], f_pts[1][1] + 0.14, f_pts[1][2]),
                                                     (b_pts[1][0], b_pts[1][1] + 0.14, b_pts[1][2]),
                                                     (b_pts[0][0], b_pts[0][1] + 0.14, b_pts[0][2]),
                                                     "GalvSteelDE", uv_scale=2.0, force_up=True)
                            sc.mesh.add_quad_auto_uv(b_pts[0], b_pts[1], f_pts[1], f_pts[0], "GalvSteelDE", uv_scale=2.0)
                prev_pt = ((px, pz), gy)
                placed_here = True
                added += 1
                break
            if not placed_here:
                prev_pt = None
    return added


def add_bus_pad(sc, cx, cz, length=5.8, depth=2.2, yaw_deg=0.0):
    """Raised granite paver bus boarding pad strictly off asphalt."""
    ang = math.radians(yaw_deg)
    ux, uz = math.cos(ang), -math.sin(ang)
    vx, vz = -uz, ux
    hl, hw = length * 0.5, depth * 0.5
    corners = [
        (cx - ux * hl - vx * hw, cz - uz * hl - vz * hw),
        (cx + ux * hl - vx * hw, cz + uz * hl - vz * hw),
        (cx + ux * hl + vx * hw, cz + uz * hl + vz * hw),
        (cx - ux * hl + vx * hw, cz - uz * hl + vz * hw),
    ]
    if not poly_clear(sc, corners, pad=0.15, check_interior=True):
        corners = [(cx + (p[0] - cx) * 0.78, cz + (p[1] - cz) * 0.78) for p in corners]
        if not poly_clear(sc, corners, pad=0.10, check_interior=True):
            return False
    gs = [sc.ground_y(x, z) for x, z in corners]
    add_prism_world(sc, corners, min(gs) - 0.35, max(gs) + 0.06, "granite_de", uv_scale=2.0, cap_top=True)
    return True


def find_prop_spot(sc, x0, z0, hl=0.45, hw=0.35, pad=0.35, max_r=12.0, step=1.0):
    def clear(x, z):
        if not (bbox[0] + 1.0 <= x <= bbox[1] - 1.0 and bbox[2] + 1.0 <= z <= bbox[3] - 1.0):
            return False
        for du in (-hl, 0.0, hl):
            for dv in (-hw, 0.0, hw):
                for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                    if sc.is_asphalt(x + du + ox, z + dv + oz):
                        return False
        return True

    if clear(x0, z0):
        return (round(x0, 2), round(z0, 2))
    r = step
    while r <= max_r:
        n = max(12, int(r * 2))
        for k in range(n):
            a = math.tau * k / n
            x, z = x0 + math.cos(a) * r, z0 + math.sin(a) * r
            if clear(x, z):
                return (round(x, 2), round(z, 2))
        r += step
    return None


def prop_base_y(sc, x, z, hl=0.5, hw=0.5, yaw=0.0):
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    pts = [(x, z)]
    for du in (-hl, 0.0, hl):
        for dv in (-hw, 0.0, hw):
            pts.append((x + du * c - dv * s, z - (du * s + dv * c)))
    ys = [sc.fsb.surface_y(float(px), float(pz), mode="max_ground") for px, pz in pts]
    return (min(ys) if ys else sc.anchor_y) - 0.03


def add_stvo_sign_grounded(sc, pos_xz, yaw_deg, code="Z205", height=2.2):
    """World-space grounded German StVO sign (avoids mapkit clamp offset bug far from anchor)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if sc.is_asphalt(wx, wz):
        return False
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.70)
    anchor = gmin - 0.30
    ux, uz = math.cos(math.radians(yaw_deg)), -math.sin(math.radians(yaw_deg))
    tx, tz = -uz, ux
    cl = sc.to_local(wx, anchor, wz)
    tl = sc.to_local(wx, gmin + height + 0.08, wz)
    sc.mesh.add_cylinder_world(cl[0], cl[1], cl[2], tl[2], 0.032, "GalvSteelDE", segs=8, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = STVO_ATLAS_UV[code]
    cy = gmin + height - 0.42
    hw, hh = pw * 0.5, ph * 0.5
    front_d, back_d = 0.028, 0.010

    def wpt(lat, dy, off):
        return sc.to_local(wx + ux * off + tx * lat, cy + dy, wz + uz * off + tz * lat)

    f_pts = [wpt(-hw, -hh, front_d), wpt(hw, -hh, front_d), wpt(hw, hh, front_d), wpt(-hw, hh, front_d)]
    f_idx = [sc.mesh.add_vert(*p) for p in (f_pts[0], f_pts[3], f_pts[2], f_pts[1])]
    sc.mesh.add_face(f_idx, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    b_pts = [wpt(-hw, -hh, back_d), wpt(hw, -hh, back_d), wpt(hw, hh, back_d), wpt(-hw, hh, back_d)]
    b_idx = [sc.mesh.add_vert(*p) for p in b_pts]
    sc.mesh.add_face(b_idx, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        ri = [sc.mesh.add_vert(*p) for p in (b_pts[i], b_pts[j], f_pts[j], f_pts[i])]
        sc.mesh.add_face(ri, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for dz in (-0.14, 0.14):
        bl = sc.to_local(wx, cy + dz, wz)
        sc.mesh.add_box_world((bl[0] - 0.04, bl[1] - 0.04, bl[2] - 0.04),
                              (bl[0] + 0.04, bl[1] + 0.04, bl[2] + 0.04), "GalvSteelDE", uv_scale=1.0)
    sc.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor, 3),
        "bottom_y": round(anchor, 3),
        "embed_m": 0.30,
    })
    return True


def add_guidepost(sc, x0, z0, yaw_deg=0.0):
    """Habichtswald hiking trail guidepost (Wanderwegweiser) with directional blades."""
    spot = find_prop_spot(sc, x0, z0, hl=0.4, hw=0.4, max_r=8.0)
    if spot is None:
        return False
    wx, wz = spot
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5)
    l0 = sc.to_local(wx, gmin - 0.35, wz)
    l1 = sc.to_local(wx, gmin + 2.45, wz)
    sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.042, "plinth_dark_de", segs=8, cap_top=True)
    capl = sc.to_local(wx, gmin + 2.52, wz)
    sc.mesh.add_cylinder_world(l0[0], l0[1], l1[2], capl[2], 0.058, "GalvSteelDE", segs=8, cap_top=True)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), -math.sin(yaw)
    for k, (dy, off, bw) in enumerate(((2.12, 0.26, 0.55), (1.86, -0.24, 0.48))):
        cx_b = wx + ux * off
        cz_b = wz + uz * off
        ang = yaw + (0.35 if k == 0 else -0.42)
        tx, tz = math.cos(ang) * bw * 0.5, -math.sin(ang) * bw * 0.5
        p0 = sc.to_local(cx_b - tx, gmin + dy, cz_b - tz)
        p1 = sc.to_local(cx_b + tx, gmin + dy, cz_b + tz)
        p2 = sc.to_local(cx_b + tx, gmin + dy + 0.16, cz_b + tz)
        p3 = sc.to_local(cx_b - tx, gmin + dy + 0.16, cz_b - tz)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "WhiteStripeDE", uv_scale=1.5)
        sc.mesh.add_quad_auto_uv(p3, p2, p1, p0, "WhiteStripeDE", uv_scale=1.5)
    sc.prop_anchors.append({
        "kind": "guidepost",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(gmin - 0.35, 3),
        "bottom_y": round(gmin - 0.35, 3),
        "embed_m": 0.35,
    })
    return True


def add_hedge_if_clear(sc, pts, height=1.15, width=0.8, style="privet_trimmed", seed=1, max_shift=14.0):
    """Place organic MASK-leaf hedge along pts; shift perpendicular if needed to stay clear of asphalt."""
    p0, p1 = pts[0], pts[-1]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    nx, nz = -dz / L, dx / L
    clearance = 0.5 * width * 1.25 + 1.15

    def line_clear(q0, q1):
        n = max(3, int(math.hypot(q1[0] - q0[0], q1[1] - q0[1]) / 1.1))
        for k in range(n + 1):
            t = k / float(n)
            x = q0[0] + (q1[0] - q0[0]) * t
            z = q0[1] + (q1[1] - q0[1]) * t
            if sc.is_asphalt(x, z):
                return False
            for d in (-clearance, -clearance * 0.5, clearance * 0.5, clearance):
                if sc.is_asphalt(x + nx * d, z + nz * d):
                    return False
        return True

    shifts = [0.0]
    k = 1
    while k * 2.5 <= max_shift:
        shifts.append(k * 2.5)
        shifts.append(-k * 2.5)
        k += 1
    for sh in shifts:
        q0 = (p0[0] + nx * sh, p0[1] + nz * sh)
        q1 = (p1[0] + nx * sh, p1[1] + nz * sh)
        if line_clear(q0, q1):
            sc.add_hedge([q0, q1], height=height, width=width, style=style, seed=seed)
            return True
    return False


def _car_ok(sc, x, z, yaw_bl):
    """Check car body footprint is strictly off asphalt and clear of building colliders."""
    rad = math.radians(yaw_bl)
    c, s = math.cos(rad), math.sin(rad)
    for lx in (-2.45, -1.6, -0.8, 0.0, 0.8, 1.6, 2.45):
        for ly in (-1.10, -0.55, 0.0, 0.55, 1.10):
            wx_p = x + lx * c - ly * s
            wz_p = z - (lx * s + ly * c)
            if sc.is_asphalt(wx_p, wz_p):
                return False
            for cb in sc.collision_boxes:
                if cb["kind"] in ("building", "wall", "vehicle"):
                    if cb["kind"] == "vehicle":
                        if math.hypot(wx_p - cb["cx"], wz_p - cb["cz"]) < 2.9:
                            return False
                    else:
                        half = 0.5 * max(cb["length"], cb["width"])
                        if abs(wx_p - cb["cx"]) < half + 0.85 and abs(wz_p - cb["cz"]) < half + 0.85:
                            return False
    return True


def add_parked_car_safe(sc, x, z, yaw_bl, style="sedan", color=(192, 195, 198)):
    if not _car_ok(sc, x, z, yaw_bl):
        return False
    rad = math.radians(yaw_bl)
    c, s = math.cos(rad), math.sin(rad)
    ys = []
    for lx in (-2.2, 0.0, 2.2):
        for ly in (-0.85, 0.0, 0.85):
            ys.append(sc.ground_y(x + lx * c - ly * s, z - (lx * s + ly * c)))
    if max(ys) - min(ys) > 1.05:
        return False
    gy = min(ys) + 0.022
    sc.add_parked_car((x, z), yaw_bl, style=style, color=color, base_y_override=gy)
    return True


def add_trees_safe(sc, bbox, bld_boxes, spots, min_sep=7.2):
    placed = []
    for x, z, sp, scl in spots:
        if not (bbox[0] + 2.0 <= x <= bbox[1] - 2.0 and bbox[2] + 2.0 <= z <= bbox[3] - 2.0):
            continue
        blocked = False
        for r in (0.0, 1.6, 2.8):
            for a in range(0, 360, 45 if r > 0 else 360):
                ang = math.radians(a)
                if sc.is_asphalt(x + math.cos(ang) * r, z + math.sin(ang) * r):
                    blocked = True
                    break
            if blocked:
                break
        if blocked:
            continue
        for bx0, bx1, bz0, bz1 in bld_boxes:
            if bx0 - 1.8 <= x <= bx1 + 1.8 and bz0 - 1.8 <= z <= bz1 + 1.8:
                blocked = True
                break
        if blocked:
            continue
        if any(math.hypot(x - px, z - pz) < min_sep for px, pz in placed):
            continue
        entry = sc.add_tree((x, z), species=sp, scale=scl, yaw_deg=float((int(abs(x) * 7 + abs(z) * 3)) % 360))
        if entry is not None:
            entry["species"] = sp
            placed.append((x, z))
    return len(placed)


def make_spots_ring(rng, cx, cz, r_min, r_max, count, species_list, scale_range=(0.84, 1.32)):
    out = []
    for i in range(count):
        ang = rng.uniform(0.0, math.tau)
        r = rng.uniform(r_min, r_max)
        out.append((cx + math.cos(ang) * r, cz + math.sin(ang) * r,
                    species_list[i % len(species_list)], round(rng.uniform(scale_range[0], scale_range[1]), 2)))
    return out


def make_spots_box(rng, cx, cz, rx, rz, count, species_list, scale_range=(0.84, 1.32), yaw_hint=0.0):
    out = []
    ca, sa = math.cos(math.radians(yaw_hint)), math.sin(math.radians(yaw_hint))
    for i in range(count):
        u = rng.uniform(-rx, rx)
        v = rng.uniform(-rz, rz)
        out.append((cx + u * ca - v * sa, cz + u * sa + v * ca, species_list[i % len(species_list)],
                    round(rng.uniform(scale_range[0], scale_range[1]), 2)))
    return out


# ---------------------------------------------------------------------------
# Global data prep (TRUE LoD2 convex hulls + matched OSM metadata)
# ---------------------------------------------------------------------------
def poly_area_abs(pts):
    return abs(poly_area(pts))


def prepare_buildings(gt, terr_sc):
    sdir = gt["sdir"]
    lod2_raw = json.load(open(os.path.join(sdir, "refs", "lod2_ground_truth.json"), "r", encoding="utf-8")).get("buildings", [])
    osm_raw = json.load(open(os.path.join(sdir, "refs", "osm_ground_truth.json"), "r", encoding="utf-8")).get("buildings", [])

    raw = []
    for lb in lod2_raw:
        tail = lb["id"][-4:]
        if tail in TREE_ANOM_IDS or tail in BESPOKE_IDS:
            continue
        cw = lb.get("center_world")
        if not cw or len(cw) < 2:
            continue
        cx, cz = float(cw[0]), float(cw[1])
        if not (bbox[0] + 0.5 <= cx <= bbox[1] - 0.5 and bbox[2] + 0.5 <= cz <= bbox[3] - 0.5):
            continue
        hull = lb.get("convex_hull_world") or []
        if len(hull) < 3:
            continue
        area = float(lb.get("footprint_area_m2") or poly_area_abs(hull))
        h = float(lb.get("height_above_ground_m") or 9.0)
        if lb.get("roof_z_m") is not None:
            gy = terr_sc.ground_y(cx, cz)
            rh = float(lb["roof_z_m"]) - gy
            if rh >= 2.5 and (h - rh) > 4.0:
                h = max(2.6, rh)
        if h < 1.9:
            continue
        if area < 10.0 and not (str(lb.get("building_type") or "").lower() == "garage" and area >= 6.0):
            continue
        h = max(2.8, min(16.0, h))

        best_osm = None
        best_d = 10.5
        for ob in osm_raw:
            oc = ob.get("center_world")
            if not oc or len(oc) < 2:
                continue
            d = math.hypot(float(oc[0]) - cx, float(oc[1]) - cz)
            if d < best_d:
                op = ob.get("polygon_world") or []
                if len(op) >= 3:
                    oa = poly_area_abs(op)
                    if abs(oa - area) / max(area, 1.0) <= 0.38:
                        best_d = d
                        best_osm = ob
        btype = str((best_osm or {}).get("building") or lb.get("building_type") or "yes")
        raw.append({
            "id": lb["id"],
            "tail": tail,
            "cx": cx,
            "cz": cz,
            "height_m": round(h, 2),
            "area_m2": round(area, 2),
            "polygon_world": [[float(p[0]), float(p[1])] for p in hull],
            "building_type": btype,
            "levels": (best_osm or {}).get("levels"),
            "roof_shape": str((best_osm or {}).get("roof_shape") or ""),
            "roof_colour": str((best_osm or {}).get("roof_colour") or ""),
            "building_colour": str((best_osm or {}).get("building_colour") or ""),
            "building_material": str((best_osm or {}).get("building_material") or ""),
        })

    raw.sort(key=lambda x: -x["area_m2"])
    kept = []
    for b in raw:
        if any(math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 5.0 and b["area_m2"] < 0.55 * k["area_m2"] for k in kept):
            continue
        kept.append(b)
    return kept


def get_hero_building(gt):
    sdir = gt["sdir"]
    lod2_raw = json.load(open(os.path.join(sdir, "refs", "lod2_ground_truth.json"), "r", encoding="utf-8")).get("buildings", [])
    out = {}
    for lb in lod2_raw:
        tail = lb["id"][-4:]
        cx, cz = float(lb["center_world"][0]), float(lb["center_world"][1])
        out[tail] = {
            "id": lb["id"],
            "tail": tail,
            "cx": cx,
            "cz": cz,
            "area_m2": float(lb["footprint_area_m2"]),
            "height_m": float(lb.get("height_above_ground_m") or 10.0),
            "ground_y": terr_sc_ref.ground_y(cx, cz),
            "roof_z": lb.get("roof_z_m"),
            "polygon_world": [[float(p[0]), float(p[1])] for p in (lb.get("convex_hull_world") or [])],
        }
    return out


def subzone_of(cx, cz):
    if cz >= -5500.0:
        return "Z6"      # Apolloberg / Zeche-Marie-Weg (north)
    if cx >= -180.0:
        return "Z5"      # Neue Drusel / Im Druseltal east
    if cx >= -576.0:
        if cz >= -6055.0:
            return "Z4"  # Center North hillside
        return "Z3"      # MountainPark + Im Druseltal 97
    # West sector (x < -576)
    if cz >= -6245.0:
        return "Z2"      # West North: Kleine Waldvilla + Druseltal west slope
    if cz >= -6310.0:
        return "Z1"      # Neu Holland historic inn core + surrounding village houses
    if cx >= -750.0:
        return "Z7"      # Kraehhahnstrasse village east (toward Alte Drusel)
    return "Z8"          # Kraehhahnstrasse / Huettenbergstrasse west residential


def _bld_aabb(poly_world):
    xs = [float(p[0]) for p in poly_world]
    zs = [float(p[1]) for p in poly_world]
    return (min(xs), max(xs), min(zs), max(zs))


# ---------------------------------------------------------------------------
# HERO BUILDERS
# ---------------------------------------------------------------------------
def build_hero_mountainpark(sc, heros, bld_boxes):
    """MountainPark Kassel: 3 real UV-axis wings with pitched slate roofs, dormers,
    skylights, chimneys, wide entrance porte-cochere canopy, balconies, forecourt terrace."""
    mp = heros.get("z5AU")
    if mp is None:
        return False
    O = (-396.5, -6033.9)
    Lref = math.hypot(4.9, 11.3)
    Ux, Uz = -4.9 / Lref, 11.3 / Lref
    Vx, Vz = -Uz, Ux

    def uv2w(u, v):
        return (O[0] + u * Ux + v * Vx, O[1] + u * Uz + v * Vz)

    wing_defs = [
        ("mp_nw_wing", [(-21.5, -7.3), (-9.4, -7.3), (-9.4, 15.2), (-21.5, 15.2)],
         2, 3.30, "plaster_cream_de", "gable", None),
        ("mp_mid_link", [(-9.4, -0.1), (10.9, -0.1), (11.2, 10.0), (-9.3, 10.1)],
         2, 3.30, "plaster_warm_de", "gable", "MOUNTAINPARK KASSEL"),
        ("mp_east_wing", [(10.9, -17.1), (21.1, -17.1), (21.1, 6.8), (10.9, 6.8)],
         2, 3.30, "plaster_cream_de", "hip", None),
    ]
    for wname, uvpoly, fl, fh, wmat, rtype, sign_txt in wing_defs:
        wpoly = [uv2w(u, v) for u, v in uvpoly]
        if not poly_clear(sc, wpoly, pad=0.85):
            cx = sum(p[0] for p in wpoly) / 4.0
            cz = sum(p[1] for p in wpoly) / 4.0
            wpoly = [(cx + (p[0] - cx) * 0.94, cz + (p[1] - cz) * 0.94) for p in wpoly]
            if not poly_clear(sc, wpoly, pad=0.85):
                continue
        bh = sc.add_building(
            wpoly, floors=fl, floor_h=fh, roof=rtype,
            roof_mat="roof_slate_de", wall_mat=wmat,
            plinth_h=0.85, mask=False, collider=True, name=wname,
        )
        faces = [str(i) for i in range(4)]
        skip_fls = {}
        prim = None
        if sign_txt:
            prim = max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.92 + bh.faces[fk]["nz"] * 0.40)
            aw_ok = face_clear_out(sc, bh.faces[prim], 1.35)
            bh.add_shopfront(
                prim, ground_h=3.35, sign_text=sign_txt,
                awning_color=(24, 54, 40) if aw_ok else None, frame_mat="DarkMetalFrameDE",
            )
        # Balcony on clear upper face of NW & East wings
        if wname in ("mp_nw_wing", "mp_east_wing"):
            for fk in sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True):
                if fk != prim and bh.faces[fk]["L"] >= 12.0 and face_clear_out(sc, bh.faces[fk], 1.6):
                    nb = max(3, min(4, int(round(bh.faces[fk]["L"] / 5.2))))
                    bh.add_balcony_stack(fk, bay_indices=[1, nb - 2] if nb >= 4 else [1],
                                         floors=[1], depth=1.05, style="metal_railing",
                                         parapet_h=1.02, flowers="lush")
                    skip_fls[fk] = {1}
                    break
        # Cycle 6: glazed hotel-lobby ground floor + HOTEL EINGANG fascia on NW-wing SE gable
        # facing the forecourt (replaces plain cream gable wall / dark ground windows)
        skip_ground = prim
        if wname == "mp_nw_wing":
            if face_clear_out(sc, bh.faces["2"], 1.05):
                bh.add_shopfront(
                    "2", ground_h=3.08, sign_text="HOTEL EINGANG",
                    awning_color=None, frame_mat="DarkMetalFrameDE",
                )
                skip_ground = "2"
        emit_compact_windows_ks(
            sc, bh, floors_cap=3, hero=True,
            skip_ground_face=skip_ground, tiny=False, bays_scale=1.15,
            skip_floors_by_face=skip_fls,
        )
        # Cycle 4: articulated upper-floor window mullions on east wing & mid-link
        if wname in ("mp_east_wing", "mp_mid_link"):
            add_articulated_window_mullions(
                sc, bh, floors_cap=3, hero=True, bays_scale=1.15,
                min_face_L=4.6, min_floor=1,
            )
        # Cycle 6: articulated upper-floor mullions on NW-wing SE gable (visible above lobby)
        if wname == "mp_nw_wing":
            add_articulated_window_mullions(
                sc, bh, floors_cap=3, hero=True, bays_scale=1.15,
                min_face_L=4.6, min_floor=1, face_keys={"2"},
            )

        rx, rz, l_long, l_short = ridge_axis_from_footprint(wpoly)
        if l_short >= 5.0:
            if wname == "mp_mid_link":
                for along in (-4.4, 4.4):
                    add_roof_dormer(sc, bh, rx, rz, 1.0, along, wmat, "roof_slate_de")
                add_chimney(sc, bh, rx, rz, -1.0, 0.0, mat_name="stone_wall_de", width=0.72)
                add_chimney(sc, bh, rx, rz, 5.5, 0.0, mat_name="stone_wall_de", width=0.56)
                add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
            elif wname == "mp_nw_wing":
                add_roof_dormer(sc, bh, rx, rz, 1.0, -5.5, wmat, "roof_slate_de")
                add_roof_dormer(sc, bh, rx, rz, -1.0, 4.5, wmat, "roof_slate_de")
                add_skylight(sc, bh, rx, rz, 0.0, 2.0, 0.9, 1.1)
                add_chimney(sc, bh, rx, rz, 6.5, 0.0, mat_name="stone_wall_de", width=0.62)
                add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
                # Cycle 6: small attic louver vents in both gable triangles (SE plaza + NW rear)
                add_gable_louver_vent(sc, bh, "2", y_frac=0.34, vw=1.08, vh=0.80)
                add_gable_louver_vent(sc, bh, "0", y_frac=0.34, vw=1.08, vh=0.80)
            else:
                add_skylight(sc, bh, rx, rz, 0.0, -3.5, 0.9, 1.1)
                add_skylight(sc, bh, rx, rz, 0.0, 4.5, 0.9, 1.1)
                add_chimney(sc, bh, rx, rz, 0.5, 0.0, mat_name="stone_wall_de", width=0.68)
                cx_r = bh.footprint[:, 0].mean()
                cz_r = bh.footprint[:, 1].mean()
                # Roof monitor / lantern running along the east hip ridge (replaces plain box)
                add_roof_monitor(sc, cx_r, cz_r, rx, rz, l_long, l_short,
                                 bh.eave_y, bh.roof_h, wmat, "roof_slate_de")
                # Extra dormers on east hip wing slopes flanking the monitor
                add_roof_dormer(sc, bh, rx, rz, 1.0, -7.2, wmat, "roof_slate_de", dw=1.45)
                add_roof_dormer(sc, bh, rx, rz, -1.0, 7.0, wmat, "roof_slate_de", dw=1.45)
                add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
                # East wing has richer architectural window rhythm: add recessed balcony band on long face
            # (extra bay rhythm handled below)

        # Wide entrance porte-cochere canopy on mid-link
        if wname == "mp_mid_link":
            fr_m = bh.faces[max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.92 + bh.faces[fk]["nz"] * 0.40)]
            u_c = fr_m["L"] * 0.5
            add_face_box(sc, fr_m, u_c - 3.2, u_c + 3.2, bh.plinth_top_y + 2.66, bh.plinth_top_y + 2.94,
                         0.0, 2.45, "plinth_dark_de", uv_scale=2.0)
            # Fascia edge strip
            add_face_box(sc, fr_m, u_c - 3.25, u_c + 3.25, bh.plinth_top_y + 2.60, bh.plinth_top_y + 2.96,
                         2.38, 2.50, "roof_slate_de", uv_scale=2.0)
            for su in (u_c - 2.85, u_c + 2.85):
                px_w = fr_m["p0"][0] + fr_m["ux"] * su + fr_m["nx"] * 2.15
                pz_w = fr_m["p0"][1] + fr_m["uz"] * su + fr_m["nz"] * 2.15
                gy_p = footprint_min_ground_y(sc.fsb, px_w, pz_w, footprint_r=0.6)
                l0 = sc.to_local(px_w, gy_p - 0.45, pz_w)
                l1 = sc.to_local(px_w, bh.plinth_top_y + 2.68, pz_w)
                sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.075, "plinth_dark_de", segs=10, cap_top=False)
            # Extra accent dormer + skylights on mid-link for richer roof pattern
            add_skylight(sc, bh, rx, rz, 0.0, -2.6, 0.9, 1.05)
            add_skylight(sc, bh, rx, rz, 0.0, 2.6, 0.9, 1.05)

        bld_boxes.append(_bld_aabb(wpoly))

    # --- Roof valley flashings / box gutters at the 2 wing junctions ---
    # Seam A: NW wing east eave (u=-9.4) meets Mid link west gable, v=-0.1..10.0, y ~ eave 416.35
    # Seam B: Mid link east gable (u=10.95) meets East wing west eave, v=-0.1..6.8, y ~ eave 416.80
    junc_segments = [
        (uv2w(-9.4, -0.1), uv2w(-9.4, 10.0), 416.35),
        (uv2w(10.95, -0.1), uv2w(10.95, 6.8), 416.80),
    ]
    for jp0, jp1, jy in junc_segments:
        add_valley_box_gutter(sc, jp0, jp1, jy, half_width=0.65, height=0.40, mat="GalvSteelDE")

    # --- Cycle 5: MountainPark hotel entrance forecourt, planter walls & SCHLOSSHOTEL monument sign ---
    # Rebuilt strictly inside the open SE plaza in front of NW wing face 2 (verified clear of all wings,
    # adjacent buildings and GM_ASPHALT). Two-tier weathered granite terrace + paver approach walkway.
    nw_bh = None
    for _brec in sc.building_records:
        if getattr(_brec, "name", "") == "mp_nw_wing":
            nw_bh = _brec
            break
    if nw_bh is not None:
        fr2 = nw_bh.faces["2"]
        p0_2 = (float(fr2["p0"][0]), float(fr2["p0"][1]))
        ux2, uz2 = float(fr2["ux"]), float(fr2["uz"])
        nx2, nz2 = float(fr2["nx"]), float(fr2["nz"])

        def _fpt(uu, dd):
            return (p0_2[0] + ux2 * uu + nx2 * dd, p0_2[1] + uz2 * uu + nz2 * dd)

        tr_hi = [_fpt(0.40, 0.50), _fpt(11.10, 0.50), _fpt(11.10, 4.15), _fpt(0.40, 4.15)]
        tr_lo = [_fpt(0.40, 4.15), _fpt(11.10, 4.15), _fpt(11.10, 7.55), _fpt(0.40, 7.55)]
        terr_ok = poly_clear(sc, tr_hi, pad=0.10, check_interior=True) and poly_clear(sc, tr_lo, pad=0.10, check_interior=True)
        if terr_ok:
            g_hi = [sc.ground_y(x, z) for x, z in tr_hi]
            g_lo = [sc.ground_y(x, z) for x, z in tr_lo]
            y_hi = max(g_hi) + 0.42
            y_lo = max(g_lo) + 0.20
            add_prism_world(sc, tr_hi, min(g_hi) - 0.55, y_hi, "granite_de", uv_scale=2.0, cap_top=True)
            add_prism_world(sc, tr_lo, min(g_lo) - 0.55, y_lo, "granite_de", uv_scale=2.0, cap_top=True)
            # Weathered granite riser strip between upper & lower terrace decks
            add_prism_world(sc, [_fpt(0.42, 4.16), _fpt(11.08, 4.16), _fpt(11.08, 4.24), _fpt(0.42, 4.24)],
                            y_lo - 0.20, y_hi + 0.015, "stone_wall_de", uv_scale=2.0, cap_top=True)
            # Granite paver approach walkway from lower terrace out toward the parking / road side
            p_walk0 = _fpt(5.75, 7.62)
            add_footpath_ribbon(sc, p_walk0, (nx2, nz2), 8.0, 2.35, mat="granite_de", lift=0.06, skirt=0.30)
            # Low weathered-granite planter walls filled with ornamental shrubs (seated on decks)
            planter_specs = (
                (_fpt(1.00, 3.62), _fpt(4.05, 3.62), 0.64, 0.44, 0.48, 501, y_hi),
                (_fpt(7.45, 3.62), _fpt(10.50, 3.62), 0.64, 0.44, 0.48, 502, y_hi),
                (_fpt(1.00, 7.12), _fpt(4.15, 7.12), 0.64, 0.42, 0.46, 503, y_lo),
                (_fpt(7.35, 7.12), _fpt(10.50, 7.12), 0.64, 0.42, 0.46, 504, y_lo),
            )
            for (pp0, pp1, pw_, ph_, sh_, sd_, yref_) in planter_specs:
                add_garden_planter(sc, pp0, pp1, width=pw_, wall_h=ph_, wall_mat="stone_wall_de",
                                   shrub_h=sh_, top_y=yref_, seed=sd_)
            # Crisp dark-stone & brushed-steel SCHLOSSHOTEL / MOUNTAINPARK entrance monument sign
            su_m, sd_m = 8.85, 5.30
            mx, mz = _fpt(su_m, sd_m)
            if (not sc.is_asphalt(mx, mz)) and poly_clear(
                sc, [_fpt(su_m - 1.25, sd_m - 0.30), _fpt(su_m + 1.25, sd_m - 0.30),
                     _fpt(su_m + 1.25, sd_m + 0.30), _fpt(su_m - 1.25, sd_m + 0.30)],
                pad=0.12, check_interior=False,
            ):
                gy_m = y_lo
                yaw_m = math.degrees(math.atan2(uz2, ux2))
                add_small_box_rot(sc, mx, mz, gy_m - 0.45, gy_m + 0.34, 2.50, 0.56, yaw_m, "stone_wall_de", uv_scale=1.8)
                add_small_box_rot(sc, mx, mz, gy_m + 0.34, gy_m + 0.42, 2.38, 0.46, yaw_m, "granite_de", uv_scale=1.8)
                add_small_box_rot(sc, mx, mz, gy_m + 0.42, gy_m + 1.64, 2.28, 0.22, yaw_m, "plinth_dark_de", uv_scale=1.8)
                add_small_box_rot(sc, mx, mz, gy_m + 1.64, gy_m + 1.74, 2.36, 0.30, yaw_m, "GalvSteelDE", uv_scale=1.8)
                sign_key_m = add_monument_sign_mat(sc, "SCHLOSSHOTEL", "MOUNTAINPARK")
                for sgn_f in (1.0, -1.0):
                    hw_s, h0_s, h1_s = 1.06, 0.50, 1.56
                    off_s = 0.118 * sgn_f
                    bl_w = _fpt(su_m - hw_s * sgn_f, sd_m + off_s)
                    br_w = _fpt(su_m + hw_s * sgn_f, sd_m + off_s)
                    bl_w3 = (bl_w[0], gy_m + h0_s, bl_w[1])
                    br_w3 = (br_w[0], gy_m + h0_s, br_w[1])
                    tr_w = (br_w[0], gy_m + h1_s, br_w[1])
                    tl_w = (bl_w[0], gy_m + h1_s, bl_w[1])
                    add_flat_panel(sc, bl_w3, br_w3, tr_w, tl_w, (0.0, 0.0, 1.0, 1.0), sign_key_m)
            # Subtle dark anthracite & brushed-steel entrance bollard lamps along approach path & terrace
            for (lu_, ld_, base_l) in (
                (4.25, 9.20, None), (7.25, 9.20, None), (4.25, 13.20, None), (7.25, 13.20, None),
                (4.55, 0.85, y_hi), (6.90, 0.85, y_hi),
            ):
                bx_, bz_ = _fpt(lu_, ld_)
                add_bollard_lamp(sc, bx_, bz_, height=0.98, base_y=base_l)

            # --- Cycle 7: visitor cars & decorative planters along approach walkway + framed hotel directory board ---
            yaw_car_mp = math.degrees(math.atan2(-nz2, nx2)) % 360.0
            for (cu_, cd_, st_, col_) in (
                (1.9, 17.4, "wagon", (192, 195, 198)),
                (9.6, 17.4, "sedan", (38, 42, 48)),
            ):
                cx_m, cz_m = _fpt(cu_, cd_)
                add_parked_car_safe(sc, cx_m, cz_m, yaw_car_mp, style=st_, color=col_)
            for (u0_, u1_, d0_, d1_, sd_) in (
                (3.25, 3.25, 9.1, 11.3, 701),
                (8.25, 8.25, 12.5, 14.7, 702),
            ):
                pa_, pb_ = _fpt(u0_, d0_), _fpt(u1_, d1_)
                add_garden_planter(sc, pa_, pb_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                                   shrub_h=0.44, seed=sd_, card_scale=0.68)
            # Framed SCHLOSSHOTEL MOUNTAINPARK directory / site-plan board beside the entrance monument sign
            # (lower terrace left of monument: u 6.07..7.03, clear of monument u 7.60..10.10 & walkway)
            db_u, db_d = 6.55, 5.30
            db_x, db_z = _fpt(db_u, db_d)
            db_yaw = math.degrees(math.atan2(uz2, ux2))
            gy_db = y_lo
            # 2 galvanized posts (buried into terrace slab) + concrete foot collars
            for sgn_u in (-0.44, 0.44):
                px_p, pz_p = _fpt(db_u + sgn_u, db_d)
                add_small_box_rot(sc, px_p, pz_p, gy_db - 0.30, gy_db + 2.12, 0.075, 0.075, db_yaw, "GalvSteelDE", uv_scale=1.6)
                add_small_box_rot(sc, px_p, pz_p, gy_db - 0.05, gy_db + 0.14, 0.15, 0.15, db_yaw, "concrete_conc", uv_scale=1.6)
            # Dark metal display case frame + rain hood cap
            add_small_box_rot(sc, db_x, db_z, gy_db + 0.96, gy_db + 2.02, 1.06, 0.14, db_yaw, "plinth_dark_de", uv_scale=1.8)
            add_small_box_rot(sc, db_x, db_z, gy_db + 2.02, gy_db + 2.10, 1.18, 0.24, db_yaw, "GalvSteelDE", uv_scale=1.8)
            add_small_box_rot(sc, db_x, db_z, gy_db + 0.90, gy_db + 0.96, 1.12, 0.20, db_yaw, "granite_de", uv_scale=1.8)
            dir_key_m = add_mp_directory_mat(sc, 512, 512)
            hw_d = 0.46
            h0_d, h1_d = 1.00, 1.98
            for sgn_f in (1.0, -1.0):
                off_d = 0.074 * sgn_f
                bl_d = _fpt(db_u - hw_d * sgn_f, db_d + off_d)
                br_d = _fpt(db_u + hw_d * sgn_f, db_d + off_d)
                bl_d3 = (bl_d[0], gy_db + h0_d, bl_d[1])
                br_d3 = (br_d[0], gy_db + h0_d, br_d[1])
                tr_d = (br_d[0], gy_db + h1_d, br_d[1])
                tl_d = (bl_d[0], gy_db + h1_d, bl_d[1])
                add_flat_panel(sc, bl_d3, br_d3, tr_d, tl_d, (0.0, 0.0, 1.0, 1.0), dir_key_m)
    return True


def build_hero_neu_holland(sc, heros, bld_boxes):
    """Neu Holland historic guesthouse/inn: gabled slate roof, Fachwerk half-timbered
    upper facade & gables, timber gallery balconies, bold road-facing GASTHAUS NEU HOLLAND
    sign fascia + red fabric awnings, pitched entrance porch with granite steps,
    stone garden terrace, ridge chimneys, dormer, gutter/downspouts."""
    nh = heros.get("z5sH")
    if nh is None:
        return False
    corners = safe_building_corners(sc, nh["polygon_world"], bbox, pad=1.0, margin=1.0)
    if corners is None:
        return False
    bh = sc.add_building(
        corners, floors=3, floor_h=3.55, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, mask=False, collider=True, name="nh_inn",
    )
    faces = [str(i) for i in range(4)]
    # True street-facing facade: face 3 (normal -0.56,+0.83 -> only ~3 m from the road!)
    street_fk = "3"
    fr_p = bh.faces[street_fk]
    Lst = float(fr_p["L"])
    y_pl = float(bh.plinth_top_y)

    # Glazed restaurant ground floor on the road-facing facade (no built-in tiny sign/awning)
    bh.add_shopfront(
        street_fk, ground_h=3.35, sign_text=None, awning_color=None,
        frame_mat="DarkMetalFrameDE", margin_ratio=0.045,
    )

    skip_fls = {}
    # Two-tier timber gallery balcony + lush flower boxes on clear NW gable side (face 2)
    balc_fk = None
    for fk in ("2", "0", "1"):
        if fk != street_fk and bh.faces[fk]["L"] >= 9.5 and face_clear_out(sc, bh.faces[fk], 1.65):
            bh.add_balcony_stack(fk, bay_indices=[0, 1], floors=[1, 2], depth=1.05,
                                 style="metal_railing", parapet_h=1.02, flowers="lush")
            skip_fls[fk] = {1, 2}
            balc_fk = fk
            break
    emit_compact_windows_ks(
        sc, bh, floors_cap=3, hero=True, skip_ground_face=street_fk, tiny=False,
        bays_scale=1.10, skip_floors_by_face=skip_fls,
    )

    # Half-timber Fachwerk accents on road-facing upper floors + both gable triangles + rear
    add_timber_accent(sc, fr_p, y_pl + 3.58, bh.eave_y - 0.15, posts=6)
    rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
    for fk in faces:
        fr_g = bh.faces[fk]
        if fk != street_fk and fr_g["L"] >= 10.0:
            add_timber_accent(sc, fr_g, y_pl + 3.58, bh.eave_y - 0.15,
                              posts=5 if fk in ("0", "1") else 4, rail=True)
        if abs(fr_g["L"] - l_short) < 0.8 and fr_g["L"] >= 5.6:
            y_e = bh.eave_y
            y_r = bh.eave_y + bh.roof_h
            Lg = fr_g["L"]
            add_face_box(sc, fr_g, 0.12, Lg - 0.12, y_e + 0.15, y_e + 0.32, 0.0, 0.08, "plinth_dark_de", uv_scale=1.5)
            add_face_box(sc, fr_g, Lg * 0.5 - 0.09, Lg * 0.5 + 0.09, y_e + 0.2, y_r - 0.15, 0.0, 0.08, "plinth_dark_de", uv_scale=1.5)
            for k in range(1, 4):
                frac = k / 4.0
                hw_k = (Lg * 0.5) * (1.0 - frac)
                yk = y_e + (y_r - y_e) * frac
                if hw_k > 0.6:
                    add_face_box(sc, fr_g, Lg * 0.5 - hw_k, Lg * 0.5 + hw_k, yk, yk + 0.14, 0.0, 0.07, "plinth_dark_de", uv_scale=1.5)

    add_chimney(sc, bh, rx, rz, -2.8, 0.0, mat_name="stone_wall_de", width=0.68)
    add_chimney(sc, bh, rx, rz, 2.8, 0.0, mat_name="stone_wall_de", width=0.68)
    add_roof_dormer(sc, bh, rx, rz, 1.0, 0.0, "plaster_cream_de", "roof_slate_de", dw=1.65)
    add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)

    # --- BOLD ROAD-FACING SIGN FASCIA (3D projecting dark-anthracite sign box + crisp PIL text) ---
    fascia_u0, fascia_u1 = 0.42, Lst - 0.42
    fascia_y0, fascia_y1 = y_pl + 3.44, y_pl + 4.24
    # Dark metal sign box sitting 0.16 m proud of the wall
    add_face_box(sc, fr_p, fascia_u0, fascia_u1, fascia_y0, fascia_y1, 0.0, 0.20, "plinth_dark_de", uv_scale=2.0)
    # Upper & lower moulded cornice borders
    add_face_box(sc, fr_p, fascia_u0 - 0.05, fascia_u1 + 0.05, fascia_y1 - 0.04, fascia_y1 + 0.07, 0.0, 0.28, "plinth_dark_de", uv_scale=2.0)
    add_face_box(sc, fr_p, fascia_u0 - 0.05, fascia_u1 + 0.05, fascia_y0 - 0.06, fascia_y0 + 0.04, 0.0, 0.27, "granite_de", uv_scale=2.0)
    # Crisp bold fascia texture quad facing outward (+0.21 m proud)
    sign_key = add_custom_sign_mat(sc, "GASTHAUS NEU HOLLAND", bg_rgb=(70, 12, 12),
                                   fg_rgb=(250, 242, 220), border_rgb=(210, 170, 88), w=1200, h=84)
    p_a = (fr_p["p0"][0] + fr_p["ux"] * fascia_u0 + fr_p["nx"] * 0.215, fascia_y0 + 0.05,
           fr_p["p0"][1] + fr_p["uz"] * fascia_u0 + fr_p["nz"] * 0.215)
    p_b = (fr_p["p0"][0] + fr_p["ux"] * fascia_u1 + fr_p["nx"] * 0.215, fascia_y0 + 0.05,
           fr_p["p0"][1] + fr_p["uz"] * fascia_u1 + fr_p["nz"] * 0.215)
    p_c = (fr_p["p0"][0] + fr_p["ux"] * fascia_u1 + fr_p["nx"] * 0.215, fascia_y1 - 0.04,
           fr_p["p0"][1] + fr_p["uz"] * fascia_u1 + fr_p["nz"] * 0.215)
    p_d = (fr_p["p0"][0] + fr_p["ux"] * fascia_u0 + fr_p["nx"] * 0.215, fascia_y1 - 0.04,
           fr_p["p0"][1] + fr_p["uz"] * fascia_u0 + fr_p["nz"] * 0.215)
    # Ensure quad normal faces outward (+n)
    la, lb, lc, ld = sc.to_local(*p_a), sc.to_local(*p_b), sc.to_local(*p_c), sc.to_local(*p_d)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nxq = e1[1] * e2[2] - e1[2] * e2[1]
    nyq = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = fr_p["nx"], -fr_p["nz"]
    if nxq * onx + nyq * ony >= 0.0:
        pts_s, uvs_s = (la, lb, lc, ld), [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    else:
        pts_s, uvs_s = (la, ld, lc, lb), [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_s], sign_key, uvs=uvs_s, smooth=False)
    # Gooseneck sign spot lamps above the fascia
    for su in (fascia_u0 + 1.6, (fascia_u0 + fascia_u1) * 0.5, fascia_u1 - 1.6):
        sx_w = fr_p["p0"][0] + fr_p["ux"] * su + fr_p["nx"] * 0.34
        sz_w = fr_p["p0"][1] + fr_p["uz"] * su + fr_p["nz"] * 0.34
        yl = fascia_y1 + 0.42
        l0 = sc.to_local(sx_w, yl, sz_w)
        l1 = sc.to_local(sx_w, yl + 0.28, sz_w)
        sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.045, "plinth_dark_de", segs=8, cap_top=False)
        sc.mesh.add_cylinder_world(l1[0], l1[1], l1[2], l1[2] + 0.03, 0.085, "DarkMetalFrameDE", segs=8, cap_top=True)

    # --- BOLD RED FABRIC AWNINGS (2 wide sections left & right of central porch) ---
    uc = Lst * 0.5
    porch_hw = 1.35
    aw_y = y_pl + 3.16
    aw_drop = 0.46
    aw_depth = 1.42
    aw_wall_d = 0.06
    for (au0, au1) in ((0.55, uc - porch_hw - 0.35), (uc + porch_hw + 0.35, Lst - 0.55)):
        if au1 - au0 < 1.6:
            continue

        def awpt(u, y, d):
            return (fr_p["p0"][0] + fr_p["ux"] * u + fr_p["nx"] * d, y,
                    fr_p["p0"][1] + fr_p["uz"] * u + fr_p["nz"] * d)

        t0 = awpt(au0, aw_y, aw_wall_d)
        t1 = awpt(au1, aw_y, aw_wall_d)
        b0 = awpt(au0, aw_y - aw_drop, aw_depth)
        b1 = awpt(au1, aw_y - aw_drop, aw_depth)
        # Underside reference for outward winding
        under = awpt((au0 + au1) * 0.5, aw_y - aw_drop - 0.6, 0.55)
        # Top & bottom faces of red fabric slope
        _quad_out(sc, t0, t1, b1, b0, under, "RedSteelDE", uv_scale=2.2)
        _quad_out(sc, t0, t1, b1, b0, awpt((au0 + au1) * 0.5, aw_y + 1.5, 0.55), "RedSteelDE", uv_scale=2.2)
        # Cycle 4: scalloped & pleated red fabric valance with cream trim ribbon
        add_scalloped_valance(sc, awpt, au0, au1, aw_y, aw_drop, aw_depth, mat="RedSteelDE")
        # Dark steel support arms under awning (3 brackets)
        for u_arm in (au0 + 0.25, (au0 + au1) * 0.5, au1 - 0.25):
            wa = awpt(u_arm, aw_y - 0.14, 0.04)
            wb = awpt(u_arm, aw_y - aw_drop - 0.02, aw_depth - 0.04)
            la_ = sc.to_local(*wa)
            lb_ = sc.to_local(*wb)
            sc.mesh.add_box_world((min(la_[0], lb_[0]) - 0.025, min(la_[1], lb_[1]) - 0.025, min(la_[2], lb_[2]) - 0.025),
                                  (max(la_[0], lb_[0]) + 0.025, max(la_[1], lb_[1]) + 0.025, max(la_[2], lb_[2]) + 0.025),
                                  "plinth_dark_de", uv_scale=2.0)

    # Side-hanging robust wrought-iron inn sign bracket (classic German Wirtshausschild) at street corner
    u_br = 0.85
    bx_w = fr_p["p0"][0] + fr_p["ux"] * u_br + fr_p["nx"] * 0.0
    bz_w = fr_p["p0"][1] + fr_p["uz"] * u_br + fr_p["nz"] * 0.0
    by_hi = y_pl + 4.55
    arm_end_x = bx_w + fr_p["nx"] * 1.05
    arm_end_z = bz_w + fr_p["nz"] * 1.05
    # horizontal arm bar
    for (pa, pb) in (((bx_w, by_hi, bz_w), (arm_end_x, by_hi, arm_end_z)),
                     ((bx_w, by_hi - 0.75, bz_w), (arm_end_x - fr_p["nx"] * 0.18, by_hi, arm_end_z - fr_p["nz"] * 0.18))):
        la_ = sc.to_local(*pa); lb_ = sc.to_local(*pb)
        sc.mesh.add_box_world((min(la_[0], lb_[0]) - 0.035, min(la_[1], lb_[1]) - 0.035, min(la_[2], lb_[2]) - 0.035),
                              (max(la_[0], lb_[0]) + 0.035, max(la_[1], lb_[1]) + 0.035, max(la_[2], lb_[2]) + 0.035),
                              "plinth_dark_de", uv_scale=2.0)
    # projecting sign board (0.95 m x 0.68 m) double-sided perpendicular to facade
    sg_u0, sg_u1 = u_br - 0.44, u_br + 0.44
    sg_y0, sg_y1 = by_hi - 0.86, by_hi - 0.14
    sg_d = 0.98
    q_pts = [
        (fr_p["p0"][0] + fr_p["ux"] * sg_u0 + fr_p["nx"] * sg_d, sg_y0, fr_p["p0"][1] + fr_p["uz"] * sg_u0 + fr_p["nz"] * sg_d),
        (fr_p["p0"][0] + fr_p["ux"] * sg_u1 + fr_p["nx"] * sg_d, sg_y0, fr_p["p0"][1] + fr_p["uz"] * sg_u1 + fr_p["nz"] * sg_d),
        (fr_p["p0"][0] + fr_p["ux"] * sg_u1 + fr_p["nx"] * sg_d, sg_y1, fr_p["p0"][1] + fr_p["uz"] * sg_u1 + fr_p["nz"] * sg_d),
        (fr_p["p0"][0] + fr_p["ux"] * sg_u0 + fr_p["nx"] * sg_d, sg_y1, fr_p["p0"][1] + fr_p["uz"] * sg_u0 + fr_p["nz"] * sg_d),
    ]
    lq = [sc.to_local(*p) for p in q_pts]
    sign_mat_side = add_custom_sign_mat(sc, "NEU HOLLAND", bg_rgb=(70, 12, 12),
                                        fg_rgb=(250, 242, 220), border_rgb=(210, 170, 88), w=512, h=320)
    for flip in (False, True):
        if flip:
            idx_q = [sc.mesh.add_vert(*p) for p in (lq[0], lq[3], lq[2], lq[1])]
            uvs_q = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        else:
            idx_q = [sc.mesh.add_vert(*p) for p in (lq[0], lq[1], lq[2], lq[3])]
            uvs_q = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        sc.mesh.add_face(idx_q, sign_mat_side, uvs=uvs_q, smooth=False)

    # --- PITCHED ENTRANCE PORCH ON 2 TIMBER POSTS + CLEAN GRANITE STEPS ---
    uc = Lst * 0.5
    y_wall = y_pl + 3.05
    y_out = y_pl + 2.60
    porch_d = 1.85

    def f2w(u, y, d):
        return (fr_p["p0"][0] + fr_p["ux"] * u + fr_p["nx"] * d, y,
                fr_p["p0"][1] + fr_p["uz"] * u + fr_p["nz"] * d)

    a = f2w(uc - 2.1, y_wall, 0.05)
    b = f2w(uc + 2.1, y_wall, 0.05)
    c = f2w(uc + 2.1, y_out, porch_d)
    d_ = f2w(uc - 2.1, y_out, porch_d)
    inside = f2w(uc, y_out - 0.7, 0.6)
    _quad_out(sc, a, b, c, d_, inside, "roof_slate_de", uv_scale=1.8)
    _quad_out(sc, d_, c, b, a, inside, "plinth_dark_de", uv_scale=1.8)
    # Gable pediment triangle on porch front
    _tri_out(sc, d_, c, f2w(uc, y_wall - 0.35, porch_d * 0.5), inside, "plaster_cream_de")
    # Cycle 4: half-timber Fachwerk brackets, struts & bargeboards in the porch gable
    y_peak = y_wall - 0.35
    # Horizontal tie-beam across porch gable base
    add_face_box(sc, fr_p, uc - 2.06, uc + 2.06, y_out - 0.02, y_out + 0.14, porch_d - 0.06, porch_d + 0.05,
                 "plinth_dark_de", uv_scale=1.6)
    # King post + diagonal struts in the gable pediment
    add_face_box(sc, fr_p, uc - 0.08, uc + 0.08, y_out + 0.12, y_peak - 0.06, porch_d - 0.04, porch_d + 0.055,
                 "plinth_dark_de", uv_scale=1.6)
    for sgn_b in (-1.0, 1.0):
        pa_b = f2w(uc + sgn_b * 0.12, y_out + 0.14, porch_d)
        pb_b = f2w(uc + sgn_b * 1.45, y_out + 0.14, porch_d)
        pc_b = f2w(uc + sgn_b * 1.45, y_out + 0.22, porch_d)
        _quad_out(sc, f2w(uc + sgn_b * 0.10, y_out + 1.42, porch_d), f2w(uc + sgn_b * 0.18, y_out + 1.42, porch_d),
                  f2w(uc + sgn_b * 1.52, y_out + 0.14, porch_d), f2w(uc + sgn_b * 1.40, y_out + 0.14, porch_d),
                  inside, "plinth_dark_de", uv_scale=1.6)
    # Bargeboards along both porch roof raking edges + carved timber knaggen brackets at the 2 posts
    y_edge0 = y_wall + 0.04
    for sgn_p in (-1.0, 1.0):
        u_side = uc + sgn_p * 2.10
        # Raking bargeboard under gable verge (outer edges)
        for sd_off in (porch_d - 0.09, porch_d + 0.07):
            bq_a = f2w(u_side, y_out - 0.02, sd_off)
            bq_b = f2w(uc, y_peak + 0.05, sd_off)
            bq_c = f2w(uc, y_peak - 0.12, sd_off)
            bq_d = f2w(u_side, y_out - 0.19, sd_off)
            _quad_out(sc, bq_a, bq_b, bq_c, bq_d, inside, "plinth_dark_de", uv_scale=1.6)
    for sgn_k in (-1.0, 1.0):
        su_k = uc + sgn_k * 1.95
        # Curved German Kopfband bracket from post to porch beam
        k0 = f2w(su_k, y_out - 0.55, porch_d - 0.13)
        k1 = f2w(su_k, y_out - 0.55, porch_d - 0.60)
        k2 = f2w(su_k, y_out - 0.05, porch_d - 0.13)
        k3 = f2w(su_k, y_out + 0.02, porch_d - 0.85)
        for dxk in (-0.045, 0.045):
            _quad_out(sc, (k0[0], k0[1], k0[2]), (k1[0], k1[1], k1[2]), (k3[0], k3[1], k3[2]), (k2[0], k2[1], k2[2]),
                      inside, "plinth_dark_de", uv_scale=1.5)
    for su in (uc - 1.95, uc + 1.95):
        px_w, _, pz_w = f2w(su, 0.0, porch_d - 0.13)
        gy_p = footprint_min_ground_y(sc.fsb, px_w, pz_w, footprint_r=0.5)
        l0 = sc.to_local(px_w, gy_p - 0.45, pz_w)
        l1 = sc.to_local(px_w, y_out + 0.04, pz_w)
        sc.mesh.add_cylinder_world(l0[0], l0[1], l0[2], l1[2], 0.085, "plinth_dark_de", segs=8, cap_top=False)

    # Clean 3-step granite entrance steps extending from porch threshold down to forecourt
    step_min_gy = min(sc.ground_y(f2w(uc + du, 0.0, dd)[0], f2w(uc + du, 0.0, dd)[2])
                      for du in (-1.4, 0.0, 1.4) for dd in (0.2, 0.9, 1.6))
    step_y_base = step_min_gy - 0.35
    steps_def = (
        (0.00, 0.42, y_pl - 0.02),
        (0.42, 0.84, y_pl - 0.24),
        (0.84, 1.26, y_pl - 0.46),
    )
    for (sd0, sd1, sy_top) in steps_def:
        if sy_top <= step_min_gy + 0.03:
            continue
        p_a_ = f2w(uc - 1.42, step_y_base, sd0)
        p_b_ = f2w(uc + 1.42, step_y_base, sd0)
        p_c_ = f2w(uc + 1.42, step_y_base, sd1)
        p_d_ = f2w(uc - 1.42, step_y_base, sd1)
        # Build as 3D prism-like box via outer quads
        ctr = f2w(uc, (step_y_base + sy_top) * 0.5, (sd0 + sd1) * 0.5)
        to_w = lambda u, y, dd: f2w(u, y, dd)
        # top face
        _quad_out(sc, to_w(uc - 1.42, sy_top, sd0), to_w(uc + 1.42, sy_top, sd0),
                  to_w(uc + 1.42, sy_top, sd1), to_w(uc - 1.42, sy_top, sd1), to_w(uc, step_y_base, sd0), "granite_de", uv_scale=2.0)
        # front riser
        _quad_out(sc, to_w(uc - 1.42, step_y_base, sd1), to_w(uc + 1.42, step_y_base, sd1),
                  to_w(uc + 1.42, sy_top, sd1), to_w(uc - 1.42, sy_top, sd1), ctr, "granite_de", uv_scale=2.0)
        # side cheeks
        _quad_out(sc, to_w(uc - 1.42, step_y_base, sd0), to_w(uc - 1.42, step_y_base, sd1),
                  to_w(uc - 1.42, sy_top, sd1), to_w(uc - 1.42, sy_top, sd0), ctr, "granite_de", uv_scale=2.0)
        _quad_out(sc, to_w(uc + 1.42, step_y_base, sd0), to_w(uc + 1.42, step_y_base, sd1),
                  to_w(uc + 1.42, sy_top, sd1), to_w(uc + 1.42, sy_top, sd0), ctr, "granite_de", uv_scale=2.0)

    # --- STONE FORECOURT / GARDEN TERRACE APRON ALONG STREET FACE (strictly off asphalt) ---
    ter_pts = [f2w(0.40, 0.0, 0.22), f2w(Lst - 0.40, 0.0, 0.22),
               f2w(Lst - 0.40, 0.0, 2.35), f2w(0.40, 0.0, 2.35)]
    ter_xz = [(p[0], p[2]) for p in ter_pts]
    if poly_clear(sc, ter_xz, pad=0.12, check_interior=True):
        gs_t = [sc.ground_y(x, z) for x, z in ter_xz]
        add_prism_world(sc, ter_xz, min(gs_t) - 0.55, y_pl - 0.06, "granite_de", uv_scale=2.0, cap_top=True)

    bld_boxes.append(_bld_aabb(nh["polygon_world"]))
    return True


def build_hero_neu_holland_outbuildings(sc, heros, bld_boxes):
    """Real small footprints for z5sK, z5sL, z5sM (Cycle 1 mistakenly used parent polygon)."""
    specs = [
        ("z5sK", 2, 2.85, "gable", "plaster_warm_de", "roof_slate_de"),
        ("z5sL", 2, 2.85, "gable", "plaster_cream_de", "roof_slate_de"),
        ("z5sM", 1, 2.90, "gable", "plaster_warm_de", "roof_clay_de"),
    ]
    for tail, fl, fh, rt, wm, rm in specs:
        hb = heros.get(tail)
        if hb is None:
            continue
        corners = safe_building_corners(sc, hb["polygon_world"], bbox, pad=0.9, margin=1.0)
        if corners is None:
            continue
        bh = sc.add_building(
            corners, floors=fl, floor_h=fh, roof=rt,
            roof_mat=rm, wall_mat=wm,
            plinth_h=0.55, mask=False, collider=True, name=f"nh_{tail}",
        )
        emit_compact_windows_ks(sc, bh, floors_cap=2, hero=False, tiny=False, bays_scale=1.1)
        rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
        if l_short >= 2.0:
            add_chimney(sc, bh, rx, rz, 0.25 * l_long, 0.0, mat_name="stone_wall_de", width=0.46)
        if tail == "z5sK":
            add_timber_accent(sc, bh.faces["0"], bh.plinth_top_y + 0.3, bh.eave_y - 0.1, posts=4, rail=False)
            add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.05)
            add_roof_dormer(sc, bh, rx, rz, 1.0, 0.0, wm, rm, dw=1.2)
        elif tail == "z5sL":
            add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.05)
            add_skylight(sc, bh, rx, rz, 0.0, 1.0, 0.8, 0.95)
        elif tail == "z5sM":
            add_timber_accent(sc, bh.faces["1"], bh.plinth_top_y + 0.25, bh.eave_y - 0.08, posts=3, rail=False)
        bld_boxes.append(_bld_aabb(hb["polygon_world"]))


def build_hero_waldvilla(sc, heros, bld_boxes):
    """Kleine Waldvilla alpine chalet: deep 1.15m roof overhangs, exposed purlins,
    timber gable accents, wide chalet balcony, stone plinth terrace."""
    kv = heros.get("z5Bs")
    if kv is None:
        return False
    corners = safe_building_corners(sc, kv["polygon_world"], bbox, pad=1.0, margin=1.0)
    if corners is None:
        return False
    bh = sc.add_building(
        corners, floors=1, floor_h=3.10, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, mask=False, collider=True, name="kleine_waldvilla",
    )
    faces = [str(i) for i in range(4)]
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"])
    skip_fls = {}
    # Wide timber chalet balcony on the open east-facing long side
    east_long = max(faces, key=lambda k: bh.faces[k]["L"] * (1.0 + 0.4 * bh.faces[k]["nx"]))
    for fk in (east_long,) + tuple(sorted(faces, key=lambda k: bh.faces[k]["L"], reverse=True)):
        if bh.faces[fk]["L"] >= 8.5 and face_clear_out(sc, bh.faces[fk], 1.5):
            bh.add_balcony_stack(fk, bay_indices=[0, 1], floors=[0], depth=1.15,
                                 style="metal_railing", parapet_h=1.00, flowers="lush")
            skip_fls[fk] = {0}
            break
    emit_compact_windows_ks(
        sc, bh, floors_cap=2, hero=True, tiny=False, bays_scale=1.1,
        skip_floors_by_face=skip_fls,
    )

    rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
    px, pz = -rz, rx
    cx = float(bh.footprint[:, 0].mean())
    cz = float(bh.footprint[:, 1].mean())
    y_ridge = bh.eave_y + bh.roof_h + 0.06
    y_eave = bh.eave_y - 0.10 + 0.06
    half_s = 0.5 * l_short + 0.32
    half_l = 0.5 * l_long + 0.08
    ov_eave = 0.85
    ov_gable = 0.80
    below = (cx, y_eave - 1.2, cz)

    def wpt(su, y, sd):
        return (cx + rx * su + px * sd, y, cz + rz * su + pz * sd)

    th = 0.15
    for sgn in (-1.0, 1.0):
        d_out = sgn * (half_s + ov_eave)
        r0 = wpt(-(half_l + 0.25), y_ridge, 0.0)
        r1 = wpt(+(half_l + 0.25), y_ridge, 0.0)
        e0 = wpt(-(half_l + ov_gable), y_eave + 0.02, d_out)
        e1 = wpt(+(half_l + ov_gable), y_eave + 0.02, d_out)
        e0b = wpt(-(half_l + ov_gable), y_eave + 0.02 - th, d_out)
        e1b = wpt(+(half_l + ov_gable), y_eave + 0.02 - th, d_out)
        r0b = wpt(-(half_l + 0.25), y_ridge - th, 0.0)
        r1b = wpt(+(half_l + 0.25), y_ridge - th, 0.0)
        _quad_out(sc, r0, r1, e1, e0, below, "roof_slate_de", uv_scale=1.6)
        _quad_out(sc, e0b, e1b, r1b, r0b, (cx, y_ridge + 1.0, cz), "plinth_dark_de", uv_scale=1.6)
        # Fascia board along eave
        _quad_out(sc, e0, e1, e1b, e0b, (cx, y_eave, cz), "plinth_dark_de", uv_scale=1.8)

    # Exposed timber purlins under gable overhang
    inside_b = (cx, y_eave - 0.4, cz)
    for purlin_sd in (0.0, 0.45 * half_s, 0.88 * half_s):
        for sgn in (-1.0, 1.0):
            if purlin_sd == 0.0 and sgn < 0:
                continue
            sd_p = sgn * purlin_sd
            y_p = y_ridge - bh.roof_h * (abs(sd_p) / max(0.5, half_s))
            ext = half_l + ov_gable * 0.85
            p_a0 = wpt(-ext, y_p - 0.20, sd_p - 0.08)
            p_a1 = wpt(-ext, y_p - 0.02, sd_p - 0.08)
            p_a2 = wpt(-ext, y_p - 0.02, sd_p + 0.08)
            p_a3 = wpt(-ext, y_p - 0.20, sd_p + 0.08)
            p_b0 = wpt(+ext, y_p - 0.20, sd_p - 0.08)
            p_b1 = wpt(+ext, y_p - 0.02, sd_p - 0.08)
            p_b2 = wpt(+ext, y_p - 0.02, sd_p + 0.08)
            p_b3 = wpt(+ext, y_p - 0.20, sd_p + 0.08)
            ctr_p = wpt(0.0, y_p - 0.11, sd_p)
            _quad_out(sc, p_a0, p_b0, p_b1, p_a1, ctr_p, "plinth_dark_de", uv_scale=1.5)
            _quad_out(sc, p_b3, p_a3, p_a2, p_b2, ctr_p, "plinth_dark_de", uv_scale=1.5)
            _quad_out(sc, p_b0, p_a0, p_a3, p_b3, (cx, y_p + 0.4, cz), "plinth_dark_de", uv_scale=1.5)
            _quad_out(sc, p_a0, p_b0, p_b1, p_a1, inside_b, "plinth_dark_de", uv_scale=1.5)

    for fk in faces:
        fr = bh.faces[fk]
        if abs(fr["L"] - l_short) < 0.9 and fr["L"] >= 5.8:
            add_timber_accent(sc, fr, bh.plinth_top_y + 0.3, bh.eave_y - 0.1, posts=4, rail=True)

    tr_c = [(-757.2, -6069.4), (-749.0, -6071.6), (-750.0, -6075.2), (-758.2, -6073.0)]
    if poly_clear(sc, tr_c, pad=0.15, check_interior=True):
        gs = [sc.ground_y(x, z) for x, z in tr_c]
        add_prism_world(sc, tr_c, min(gs) - 0.55, max(gs) + 0.08, "stone_wall_de", uv_scale=2.0, cap_top=True)

    bld_boxes.append(_bld_aabb(kv["polygon_world"]))
    return True


def build_hero_druseltal97(sc, heros, bld_boxes):
    """Im Druseltal 97 hillside apartment block (z5Bv, 322 m2, 20.6 m): hip slate roof,
    6 floors, full corner apartment balconies, chimneys, retaining wall."""
    bv = heros.get("z5Bv")
    if bv is None:
        return False
    corners = safe_building_corners(sc, bv["polygon_world"], bbox, pad=1.0, margin=1.0)
    if corners is None:
        return False
    bh = sc.add_building(
        corners, floors=6, floor_h=2.86, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, mask=False, collider=True, name="druseltal_97",
    )
    faces = [str(i) for i in range(4)]
    skip_fls = {}
    prim = max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.43 - bh.faces[fk]["nz"] * 0.90)
    if face_clear_out(sc, bh.faces[prim], 1.45):
        bays_n = max(3, int(round(bh.faces[prim]["L"] / 5.2)))
        bh.add_balcony_stack(prim, bay_indices=[1, bays_n - 2], floors=[1, 2, 3, 4],
                             depth=1.05, style="metal_railing", parapet_h=1.02, flowers="lush")
        skip_fls[prim] = {1, 2, 3, 4}
    side = max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.90 + bh.faces[fk]["nz"] * 0.43)
    if side != prim and face_clear_out(sc, bh.faces[side], 1.45):
        bh.add_balcony_stack(side, bay_indices=[1], floors=[1, 2, 3, 4],
                             depth=1.0, style="metal_railing", parapet_h=1.02, flowers="lush")
        skip_fls[side] = {1, 2, 3, 4}
    emit_compact_windows_ks(sc, bh, floors_cap=6, hero=True, tiny=False,
                            bays_scale=1.05, skip_floors_by_face=skip_fls)
    rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
    add_chimney(sc, bh, rx, rz, -3.0, 0.0, mat_name="stone_wall_de", width=0.72)
    add_chimney(sc, bh, rx, rz, 3.2, 0.0, mat_name="stone_wall_de", width=0.72)
    add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
    # Cycle 5: small louvered attic vents on the hip roof slopes
    add_hip_roof_vents(sc, bh, rx, rz, l_long, l_short)
    add_wall_segment_stone(sc, (-462.0, -6085.0), (-441.0, -6077.0), thickness=0.65, height=1.5, clearance=1.3)
    bld_boxes.append(_bld_aabb(bv["polygon_world"]))
    return True


def build_hero_apolloberg(sc, heros, bld_boxes):
    """Apolloberg hillside lodge (z5zg, 202 m2, 14.9 m): hip slate roof, wide balconies,
    chimneys, eave gutter."""
    zg = heros.get("z5zg")
    if zg is None:
        return False
    corners = safe_building_corners(sc, zg["polygon_world"], bbox, pad=1.0, margin=1.0)
    if corners is None:
        return False
    bh = sc.add_building(
        corners, floors=4, floor_h=3.10, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, mask=False, collider=True, name="apolloberg_lodge",
    )
    faces = [str(i) for i in range(4)]
    skip_fls = {}
    prim = max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.95 - bh.faces[fk]["nz"] * 0.32)
    if face_clear_out(sc, bh.faces[prim], 1.45):
        bh.add_balcony_stack(prim, bay_indices=[1, 2], floors=[1, 2], depth=1.05,
                             style="metal_railing", parapet_h=1.02, flowers="lush")
        skip_fls[prim] = {1, 2}
    side = max(faces, key=lambda fk: bh.faces[fk]["nx"] * 0.32 + bh.faces[fk]["nz"] * 0.95)
    if side != prim and face_clear_out(sc, bh.faces[side], 1.45):
        bh.add_balcony_stack(side, bay_indices=[1], floors=[1, 2], depth=1.0,
                             style="metal_railing", parapet_h=1.02, flowers="lush")
        skip_fls[side] = {1, 2}
    emit_compact_windows_ks(sc, bh, floors_cap=4, hero=True, tiny=False,
                            bays_scale=1.1, skip_floors_by_face=skip_fls)
    rx, rz, l_long, l_short = ridge_axis_from_footprint(corners)
    add_chimney(sc, bh, rx, rz, -2.2, 0.0, mat_name="stone_wall_de", width=0.62)
    add_chimney(sc, bh, rx, rz, 2.6, 0.0, mat_name="stone_wall_de", width=0.62)
    add_eave_gutter(sc, bh, rx, rz, l_long * 0.5 + 0.1)
    # Cycle 5: small louvered attic vents on the hip roof slopes
    add_hip_roof_vents(sc, bh, rx, rz, l_long, l_short)
    bld_boxes.append(_bld_aabb(zg["polygon_world"]))
    return True


# ---------------------------------------------------------------------------
# Shared zone helpers
# ---------------------------------------------------------------------------
def add_zone_standard_buildings(sc, blds, bbox, idx_offset, bld_boxes, light_from=0, extra_detail=False, yard_detail=False):
    global _check_boxes
    _check_boxes = list(bld_boxes) + [_bld_aabb(x["polygon_world"]) for x in blds]
    added = 0
    skipped = []
    for i, b in enumerate(blds):
        bh = add_standard_building(sc, b, bbox, idx_offset + i,
                                   light=(light_from > 0 and i >= light_from),
                                   bld_boxes=bld_boxes, extra_detail=extra_detail, yard_detail=yard_detail)
        if bh is not None:
            added += 1
            bld_boxes.append(_bld_aabb(b["polygon_world"]))
        else:
            skipped.append(b.get("tail", b["id"][-4:]))
    return added, skipped


def add_zone_signs(sc, gt, zone_key):
    signs_added = 0
    for s in gt["fsb"].get("signs", []):
        sx, sz = float(s["x"]), float(s["z"])
        if subzone_of(sx, sz) != zone_key:
            continue
        code = None
        for c in s.get("codes", []):
            if c in SIGN_CODE_MAP:
                code = SIGN_CODE_MAP[c]
                break
        if code is None:
            continue
        spot = find_prop_spot(sc, sx, sz, hl=0.65, hw=0.65, pad=0.35, max_r=8.0)
        if spot is not None:
            if add_stvo_sign_grounded(sc, spot, yaw_deg=math.degrees(float(s.get("yaw", 0.0))) % 360.0, code=code, height=2.2):
                signs_added += 1
    return signs_added


def add_bus_stop_pylons(sc, stops):
    pylons = 0
    for (px, pz, yw) in stops:
        spot = find_prop_spot(sc, px, pz, hl=0.5, hw=0.4, max_r=10.0)
        if spot is not None:
            furniture_de.add_nvv_stop_pylon(
                sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], 0.45, 0.35, yw)
            )
            pylons += 1
    return pylons


def add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes):
    spots = list(explicit)
    for (cx, cz, rx, rz, cnt, sp_list, yaw_hint) in boxes:
        spots += make_spots_box(rng, cx, cz, rx, rz, cnt, sp_list, scale_range=(0.84, 1.32), yaw_hint=yaw_hint)
    return add_trees_safe(sc, bbox, bld_boxes, spots, min_sep=7.2)


# ===========================================================================
# Z1: Neu Holland village + SW Habichtswald ridge
# ===========================================================================
def build_zone_z1(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-770.0, -6280.0)
    sc = MapScene(name="ks067_west_neu_holland", tiles=tiles, anchor_xz=anchor, radius=360.0)
    # Cycle 5 headroom finish: Z1 still > 2.14 MiB after added hedges/planter geometry; cap shared PBR at 172 px (C7)
    _cap_pbr_max_dim(sc, 128)
    bld_boxes = []

    build_hero_neu_holland(sc, heros, bld_boxes)
    build_hero_neu_holland_outbuildings(sc, heros, bld_boxes)
    # Sort by area descending: full portals, balconies, dormers, cupolas on ALL Z1 village houses
    blds_sorted = sorted(blds, key=lambda x: -x["area_m2"])
    added, skipped = add_zone_standard_buildings(sc, blds_sorted, bbox, 100, bld_boxes, light_from=0, extra_detail=True)

    add_bus_pad(sc, -668.4, -6201.6, length=6.2, depth=2.2, yaw_deg=155.0)
    # Cycle 4: rotate shelter ~158 deg so its open front faces the road (asphalt is NE of the stop)
    sc.add_bus_shelter((-668.4, -6199.9), yaw=158.0, bays=2, style="de_glass_dark")
    pylons = add_bus_stop_pylons(sc, ((-673.6, -6198.2, 0.0), (-753.3, -6252.5, 180.0)))

    # Cycle 4: Neu Holland kerbside detail — 4-panel NVV/Bergpark/Habichtswald poster atlas,
    # glazed shelter poster vitrines, two-post timetable display case, 4-hoop cycle rack + bicycle
    nvv_atlas = add_nvv_poster_atlas(sc)
    uv_tl = (0.0, 0.5, 0.5, 1.0)   # timetable
    uv_tr = (0.5, 0.5, 1.0, 1.0)   # route map
    uv_bl = (0.0, 0.0, 0.5, 0.5)   # Bergpark poster
    uv_br = (0.5, 0.0, 1.0, 0.5)   # Habichtswaldsteig poster
    sh_gmin = footprint_min_ground_y(sc.fsb, -668.4, -6199.9, footprint_r=2.85)
    add_shelter_poster_frames(sc, -668.4, -6199.9, 158.0, sh_gmin, nvv_atlas, uv_bl, uv_br)
    tt_ok = add_timetable_board(sc, -674.5, -6195.2, 158.0, nvv_atlas, uv_tl, uv_tr)
    rack_ok = add_cycle_rack(sc, -676.5, -6200.2, yaw_deg=158.0, n_hoops=4, with_bike=True)
    # Cycle 7: Neu Holland bus-stop waiting area — bench, privet hedge & 2 stone garden planters east/south of shelter
    nh_bench_ok = False
    spot_nh_b = find_prop_spot(sc, -656.0, -6197.5, hl=1.10, hw=0.55, max_r=10.0)
    if spot_nh_b is not None:
        furniture_de.add_german_park_bench(
            sc, spot_nh_b, yaw=20.0,
            base_y=prop_base_y(sc, spot_nh_b[0], spot_nh_b[1], 1.1, 0.55, 20.0), length=1.8,
        )
        nh_bench_ok = True
    nh_hedge_ok = add_hedge_if_clear(sc, [(-667.5, -6194.6), (-663.0, -6191.6)],
                                     height=1.08, width=0.86, style="privet_trimmed", seed=631)
    nh_planters = 0
    for p0_nh, p1_nh, sd_nh in (
        ((-665.0, -6192.8), (-662.2, -6192.8), 631),
        ((-660.5, -6192.2), (-657.7, -6192.2), 632),
    ):
        if add_garden_planter(sc, p0_nh, p1_nh, width=0.75, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.48, seed=sd_nh, card_scale=0.80):
            nh_planters += 1
    print(f"  [KS-067 Z1] bus stop upgrades: timetable={tt_ok} cycle_rack={rack_ok} bench={nh_bench_ok} hedge={nh_hedge_ok} planters={nh_planters}")

    for (fx, fz, fn, hl, hw, yw) in (
        (-792.5, -6268.5, furniture_de.add_glass_recycling_bank, 1.9, 0.7, 0.0),
        (-793.3, -6274.4, furniture_de.add_deutsche_post_box, 0.35, 0.35, 0.0),
    ):
        spot = find_prop_spot(sc, fx, fz, hl=hl, hw=hw, max_r=12.0)
        if spot is not None:
            fn(sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], hl, hw, yw))
    for bx, bz, yw in ((-659.0, -6208.0, 0.0), (-777.0, -6274.0, 90.0)):
        spot = find_prop_spot(sc, bx, bz, hl=1.15, hw=0.55, max_r=12.0)
        if spot is not None:
            furniture_de.add_german_park_bench(
                sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], 1.1, 0.55, yw), length=1.8
            )
    add_guidepost(sc, -792.6, -6272.8, yaw_deg=30.0)
    # Cycle 9: extra Habichtswaldsteig waymark post along Neu Holland street edge
    add_guidepost(sc, -781.0, -6246.0, yaw_deg=95.0)
    # Cycle 10: compact trailside timber bench near village edge (clear of asphalt, cars & guidepost)
    add_garden_bench_compact(sc, -762.0, -6264.0, yaw_deg=75.0, length=1.65)
    for (bx, bz) in ((-788.2, -6262.8), (-786.5, -6266.4)):
        spot = find_prop_spot(sc, bx, bz, hl=0.25, hw=0.25, max_r=6.0)
        if spot is not None:
            furniture_de.add_stvo_bollard(sc, spot, yaw=0.0, base_y=prop_base_y(sc, spot[0], spot[1], 0.2, 0.2, 0.0), style="drop_post")

    signs = add_zone_signs(sc, gt, "Z1")

    walls = 0
    for p0, p1 in (
        ((-766.0, -6062.0), (-748.0, -6058.5)),
        ((-787.0, -6294.0), (-774.0, -6300.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.85, clearance=1.4)

    gr = add_guardrail_along(sc, [(-747.0, -6243.0), (-761.7, -6248.6), (-790.3, -6258.6)], offset=5.4, side=1.0)

    # Organic hedges & wild shrubs (front-yard privet hedges + roadside shrub belt; cycle 4 trims
    # hedge lengths slightly to keep Z1 under 2.20 MiB while adding bus-stop & yard props)
    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-782.0, -6274.5), (-777.5, -6267.0)], 1.15, 0.85, "privet_trimmed", 67),
        ([(-746.0, -6216.0), (-736.0, -6210.0)], 1.35, 1.1, "wild_shrub_slope", 68),
        ([(-687.0, -6261.0), (-678.0, -6257.0)], 1.15, 0.88, "privet_trimmed", 611),
        ([(-719.0, -6257.0), (-712.0, -6254.5)], 1.10, 0.85, "privet_trimmed", 612),
        ([(-751.0, -6292.0), (-743.0, -6289.5)], 1.15, 0.88, "privet_trimmed", 614),
        # Cycle 5: varied-height rear-garden privet hedges behind village homes
        ([(-673.5, -6266.4), (-669.5, -6266.4)], 1.08, 0.84, "privet_trimmed", 615),
        ([(-732.2, -6285.6), (-728.2, -6285.6)], 1.12, 0.86, "privet_trimmed", 616),
        ([(-703.6, -6263.2), (-699.6, -6263.2)], 1.05, 0.82, "privet_trimmed", 617),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    # Cycle 5: low stone garden planter bed behind b_100 (weathered coping + ornamental shrubs)
    planters = 0
    if add_garden_planter(sc, (-795.1, -6309.3), (-792.1, -6309.3), width=0.72, wall_h=0.42,
                          wall_mat="stone_wall_de", shrub_h=0.46, seed=621):
        planters += 1

    # Front-yard timber garden fences around residential houses
    # (keep Cycle 3 long spans > 8.2 m so sloped terrain-following rails stay grounded per audit gate)
    fences = 0
    for p0, p1 in (
        ((-700.0, -6258.0), (-688.0, -6254.0)),
        ((-718.0, -6272.0), (-706.0, -6276.0)),
        ((-796.0, -6303.0), (-786.0, -6308.0)),
    ):
        if add_front_yard_fence(sc, p0, p1, height=0.96):
            fences += 1

    # Extra parked car + bus-stop waste bin
    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-778, -6268, 145, "wagon", (38, 42, 48)),
        (-778, -6248, 55, "van", (134, 36, 34)),
        (-772, -6264, 145, "sedan", (36, 68, 122)),
        (-792, -6256, 120, "sedan", (212, 208, 196)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    bins = 0
    for bx, bz in ((-662.0, -6205.0), (-753.5, -6248.5), (-788.5, -6265.0)):
        if add_waste_bin(sc, bx, bz):
            bins += 1

    lamps = sc.add_lamp_row([(-668.0, -6200.0), (-755.0, -6252.0), (-788.0, -6262.0)], spacing=28.0, height=7.6, min_dedup_m=18.0)

    rng = random.Random(6701)
    explicit = [
        (-787.0, -6248.0, "oak", 1.15), (-780.0, -6232.0, "linden", 1.05),
        (-742.0, -6240.0, "oak", 1.10), (-735.0, -6215.0, "conifer", 1.15),
        (-696.0, -6210.0, "linden", 1.05), (-652.0, -6215.0, "oak", 1.10),
        (-742.0, -6060.0, "conifer", 1.20), (-764.0, -6052.0, "conifer", 1.10),
        (-775.0, -6088.0, "oak", 1.15), (-730.0, -6082.0, "conifer", 1.25),
        (-710.0, -6105.0, "conifer", 1.15), (-688.0, -6090.0, "oak", 1.10),
    ]
    boxes = [
        (-740, -6330, 85, 68, 40, ["conifer", "oak", "birch", "linden"], 12.0),
        (-660, -6140, 78, 82, 40, ["conifer", "oak", "birch"], -28.0),
        (-610, -6330, 42, 62, 20, ["conifer", "oak", "linden"], 5.0),
        (-795, -6350, 22, 48, 14, ["conifer", "oak", "birch"], 20.0),
        # Cycle 3: fill remaining far W/SW Habichtswald ridge woodland gaps
        (-700, -5800, 95, 130, 46, ["conifer", "oak", "birch", "linden"], 8.0),
        (-650, -5530, 120, 140, 46, ["conifer", "oak", "birch"], -14.0),
        (-695, -5200, 80, 115, 24, ["conifer", "oak", "birch", "linden"], 0.0),
        (-795, -5680, 24, 170, 16, ["conifer", "oak", "birch"], 0.0),
        # Cycle 4: densify far NW/SW Habichtswald slopes & far north-west corner
        (-755, -5620, 58, 180, 60, ["conifer", "oak", "birch"], 0.0),
        (-640, -5150, 170, 140, 90, ["conifer", "oak", "birch", "linden"], -8.0),
        (-720, -4650, 95, 160, 80, ["conifer", "oak", "birch", "linden"], 10.0),
        (-560, -4650, 90, 120, 55, ["conifer", "oak", "birch"], 12.0),
    ]
    # Cycle 5: small orchard/linden garden trees softening slope transitions behind village houses
    explicit += [
        (-727.6, -6263.2, "linden", 0.86), (-629.7, -6264.1, "linden", 0.84),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z1] blds={added+4} skip={skipped} signs={signs} pylon={pylons} walls={walls} gr={gr} cars={cars} bins={bins} fences={fences} planters={planters} lamps={lamps} hedges={hedges} trees={trees}")
    return sc


# ===========================================================================
# Z7: Kraehhahnstrasse village south (toward Alte Drusel)
# ===========================================================================
def build_zone_z7(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-660.0, -6365.0)
    sc = MapScene(name="ks067_south_village_east", tiles=tiles, anchor_xz=anchor, radius=300.0)
    _cap_pbr_max_dim(sc, 256)
    bld_boxes = []
    blds_sorted = sorted(blds, key=lambda x: -x["area_m2"])
    added, skipped = add_zone_standard_buildings(sc, blds_sorted, bbox, 700, bld_boxes, light_from=6, yard_detail=True)
    signs = add_zone_signs(sc, gt, "Z7")
    walls = 0
    for p0, p1 in (
        ((-742.0, -6348.0), (-722.0, -6380.0)),
        ((-650.0, -6360.0), (-676.0, -6374.0)),
        ((-608.0, -6372.0), (-586.0, -6384.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.85, clearance=1.4)
    for bx, bz, yw in ((-655.0, -6378.0, 0.0), (-560.0, -6375.0, 90.0)):
        spot = find_prop_spot(sc, bx, bz, hl=1.15, hw=0.55, max_r=14.0)
        if spot is not None:
            furniture_de.add_german_park_bench(sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], 1.1, 0.55, yw), length=1.8)
    for bx, bz in ((-555.0, -6380.5), (-553.5, -6383.0), (-536.0, -6380.0)):
        spot = find_prop_spot(sc, bx, bz, hl=0.25, hw=0.25, max_r=6.0)
        if spot is not None:
            furniture_de.add_stvo_bollard(sc, spot, yaw=0.0, base_y=prop_base_y(sc, spot[0], spot[1], 0.2, 0.2, 0.0), style="drop_post")
    add_guidepost(sc, -636.2, -6370.0, yaw_deg=120.0)
    gr = add_guardrail_along(sc, [(-628.8, -6191.0), (-659.4, -6206.1), (-680.9, -6216.1)], offset=5.2, side=1.0)
    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-697, -6370, 15, "sedan", (192, 195, 198)),
        (-693, -6366, 15, "wagon", (38, 42, 48)),
        (-618, -6378, 20, "van", (134, 36, 34)),
        (-663, -6368, 15, "sedan", (36, 68, 122)),
        (-645, -6372, 15, "wagon", (212, 208, 196)),
        # Cycle 5: verified road-aligned curbside cars along Krähhahnstraße
        (-727, -6361, 0, "wagon", (192, 195, 198)),
        (-628, -6364, 10, "sedan", (38, 42, 48)),
        (-691, -6370, 90, "van", (134, 36, 34)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    bins = 0
    for bx, bz in ((-658.0, -6375.0), (-564.0, -6377.0), (-700.0, -6365.0)):
        if add_waste_bin(sc, bx, bz):
            bins += 1
    lamps = sc.add_lamp_row([(-730.0, -6368.0), (-660.0, -6382.0), (-596.0, -6388.0)], spacing=30.0, height=7.4, min_dedup_m=18.0)
    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-726.0, -6345.0), (-700.0, -6348.0)], 1.3, 1.05, "wild_shrub_slope", 68),
        ([(-640.0, -6362.0), (-616.0, -6354.0)], 1.35, 1.1, "wild_shrub_slope", 72),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    # Cycle 6: tidy village front-yard privet hedges along Kraehhahnstrasse
    for pts, hgt, wid, sty, sd in (
        ([(-751.18, -6392.73), (-746.38, -6392.73)], 1.10, 0.86, "privet_trimmed", 73),
        ([(-721.54, -6361.07), (-716.74, -6361.07)], 1.12, 0.86, "privet_trimmed", 74),
        ([(-587.22, -6353.15), (-582.42, -6353.15)], 1.10, 0.86, "privet_trimmed", 75),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    # Cycle 6: low stone garden planters beside Z7 village houses
    planters = 0
    for p0_, p1_, sd_ in (
        ((-728.14, -6352.27), (-728.14, -6349.87), 71),
        ((-575.82, -6364.35), (-575.82, -6361.95), 72),
        # Cycle 7: village-front planters beside 9RMP (north & west sides)
        ((-750.07, -6373.34), (-747.87, -6373.34), 76),
        ((-758.92, -6365.71), (-758.92, -6363.51), 77),
        # Cycle 13: extra village front-yard stone planter beside z5v5
        ((-690.0, -6360.0), (-684.0, -6359.0), 78),
    ):
        if add_garden_planter(sc, p0_, p1_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.46, seed=sd_):
            planters += 1
    # Cycle 10: extra Habichtswaldsteig waymark post along Kraehhahnstrasse south edge
    add_guidepost(sc, -618.0, -6395.0, yaw_deg=25.0)
    z7_fences9 = 0
    for p0_, p1_ in (
        ((-665.40, -6387.10), (-657.00, -6387.10)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z7_fences9 += 1
    # Cycle 7: hillside yard timber garden benches & fences around 9RMP / z5vd / 9RMQ
    z7_benches = 0
    for (bx_, bz_, yw_) in ((-735.93, -6346.03, 180.0), (-726.72, -6365.20, 270.0)):
        spot_b = find_prop_spot(sc, bx_, bz_, hl=1.05, hw=0.45, pad=0.30, max_r=3.0)
        if spot_b is not None:
            if add_garden_bench_compact(sc, spot_b[0], spot_b[1], yaw_deg=yw_, length=1.65):
                z7_benches += 1
    z7_fences = 0
    for p0_, p1_ in (
        ((-758.80, -6394.55), (-750.40, -6394.55)),
        ((-666.37, -6386.50), (-657.97, -6386.50)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z7_fences += 1
    rng = random.Random(6707)
    explicit = [
        (-720.0, -6340.0, "oak", 1.20), (-690.0, -6355.0, "conifer", 1.25),
        (-640.0, -6348.0, "linden", 1.10), (-610.0, -6362.0, "oak", 1.15),
    ]
    boxes = [
        (-665, -6340, 62, 34, 46, ["conifer", "oak", "birch", "linden"], 8.0),
        (-590, -6310, 28, 30, 26, ["conifer", "oak"], -18.0),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z7] blds={added} skip={skipped} signs={signs} walls={walls} gr={gr} cars={cars} bins={bins} lamps={lamps} hedges={hedges} planters={planters} yardBenches={z7_benches} yardFences={z7_fences} yardFences9={z7_fences9} trees={trees}")
    return sc


# ===========================================================================
# Z8: Huettenbergstrasse west residential / SW ridge edge
# ===========================================================================
def build_zone_z8(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-795.0, -6355.0)
    sc = MapScene(name="ks067_south_village_west", tiles=tiles, anchor_xz=anchor, radius=240.0)
    _cap_pbr_max_dim(sc, 256)
    bld_boxes = []
    blds_sorted = sorted(blds, key=lambda x: -x["area_m2"])
    # Cycle 3: full detail (portals, balconies, dormers, gutters, fences) on EVERY house in Z8
    added, skipped = add_zone_standard_buildings(sc, blds_sorted, bbox, 800, bld_boxes, light_from=0, extra_detail=True)
    signs = add_zone_signs(sc, gt, "Z8")
    walls = 0
    for p0, p1 in (
        ((-785.0, -6315.0), (-770.0, -6335.0)),
        ((-818.0, -6348.0), (-802.0, -6366.0)),
        ((-796.0, -6382.0), (-778.0, -6392.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.85, clearance=1.4)
    # Organic hedges & wild shrubs (front-yard privet hedges + roadside shrub belt;
    # Cycle 4: slightly shorter lines so Z8 keeps full detail + garage/driveway upgrades under 2.20 MiB)
    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-813.0, -6328.0), (-795.0, -6323.0)], 1.35, 1.1, "wild_shrub_slope", 80),
        ([(-802.0, -6375.0), (-783.0, -6381.0)], 1.3, 1.05, "wild_shrub_slope", 81),
        # Cycle 3: residential front-yard privet hedges (Cycle 5: subtle height variety)
        ([(-801.0, -6367.0), (-801.0, -6360.0)], 1.18, 0.88, "privet_trimmed", 811),
        ([(-767.5, -6385.5), (-771.0, -6381.5)], 1.10, 0.88, "privet_trimmed", 812),
        ([(-810.0, -6317.0), (-808.5, -6309.0)], 1.14, 0.85, "privet_trimmed", 813),
        ([(-787.0, -6385.0), (-793.5, -6384.2)], 1.22, 0.88, "privet_trimmed", 814),
        # Cycle 5: rear-garden privet hedges behind hillside homes
        ([(-782.0, -6392.2), (-778.2, -6391.2)], 1.06, 0.84, "privet_trimmed", 815),
        ([(-800.9, -6363.4), (-796.9, -6363.4)], 1.12, 0.86, "privet_trimmed", 816),
        ([(-761.7, -6392.7), (-757.7, -6392.7)], 1.06, 0.84, "privet_trimmed", 817),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    planters = 0
    if add_garden_planter(sc, (-801.4, -6357.0), (-798.6, -6357.0), width=0.72, wall_h=0.42,
                          wall_mat="stone_wall_de", shrub_h=0.46, seed=821):
        planters += 1
    # Cycle 11: compact timber garden benches at z5sx & z5sA village fronts
    z8_benches11 = 0
    for (bx_, bz_, yw_) in ((-793.19, -6385.66, 180.0), (-818.34, -6341.88, 0.0)):
        if add_garden_bench_compact(sc, bx_, bz_, yaw_deg=yw_, length=1.65):
            z8_benches11 += 1
    # Cycle 9: extra village front-yard privet hedge beside z5sA & timber fence beside z5sx
    z8_hedges9 = 0
    for pts, hgt, wid, sty, sd in (
        ([(-814.29, -6370.94), (-810.69, -6370.94)], 1.12, 0.84, "privet_trimmed", 987),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            z8_hedges9 += 1
    z8_fences9 = 0
    for p0_, p1_ in (
        ((-796.50, -6384.16), (-788.10, -6384.16)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z8_fences9 += 1
    add_guidepost(sc, -806.0, -6338.0, yaw_deg=135.0)
    # Garden timber fences & parked cars along residential yards (compact)
    fences = 0
    for p0, p1 in (
        ((-802.0, -6388.0), (-794.0, -6385.0)),
        ((-776.0, -6397.0), (-768.0, -6397.0)),
        ((-814.0, -6304.0), (-806.0, -6301.0)),
    ):
        if add_front_yard_fence(sc, p0, p1, height=0.94):
            fences += 1
    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-792.0, -6377.0, 10, "wagon", (192, 195, 198)),
        (-782.0, -6374.0, 10, "sedan", (38, 42, 48)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    lamps = sc.add_lamp_row([(-808.0, -6302.0), (-792.0, -6346.0), (-778.0, -6380.0)], spacing=28.0, height=7.4, min_dedup_m=18.0)
    rng = random.Random(6708)
    explicit = [
        (-812.0, -6318.0, "conifer", 1.25), (-795.0, -6338.0, "oak", 1.20),
        (-780.0, -6360.0, "conifer", 1.25), (-800.0, -6388.0, "oak", 1.15),
    ]
    boxes = [
        (-805, -6360, 32, 45, 40, ["conifer", "oak", "birch", "linden"], 15.0),
        (-765, -6320, 30, 26, 20, ["conifer", "oak", "birch"], -15.0),
    ]
    explicit += [
        (-815.8, -6383.1, "linden", 0.86), (-808.1, -6343.7, "linden", 0.84),
        (-767.0, -6376.8, "linden", 0.86),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z8] blds={added} skip={skipped} signs={signs} walls={walls} cars={cars} fences={fences} planters={planters} lamps={lamps} hedges={hedges} trees={trees}")
    return sc


# ===========================================================================
# Z2: Kleine Waldvilla + West Druseltal slope woods
# ===========================================================================
def build_zone_z2(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-630.0, -6160.0)
    sc = MapScene(name="ks067_west_waldvilla", tiles=tiles, anchor_xz=anchor, radius=420.0)
    _cap_pbr_max_dim(sc, 256)
    bld_boxes = []

    build_hero_waldvilla(sc, heros, bld_boxes)
    added, skipped = add_zone_standard_buildings(sc, blds, bbox, 200, bld_boxes, yard_detail=True)

    add_guidepost(sc, -650.0, -6220.0, yaw_deg=40.0)

    gr = add_guardrail_along(sc, [(-415.8, -6087.6), (-459.3, -6105.7), (-537.5, -6143.6), (-628.8, -6191.0)], offset=5.4, side=-1.0)

    walls = 0
    for p0, p1 in (
        ((-618.0, -6125.0), (-596.0, -6114.0)),
        ((-642.0, -6160.0), (-620.0, -6148.0)),
        ((-660.0, -6255.0), (-635.0, -6245.0)),
        ((-585.0, -6180.0), (-566.0, -6195.0)),
        # Cycle 12: extra granite-capped hillside retaining wall segment near Waldvilla slope
        ((-615.0, -6175.0), (-602.0, -6169.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.85, clearance=1.4)

    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-615.0, -6140.0), (-590.0, -6125.0)], 1.35, 1.1, "wild_shrub_slope", 140),
        ([(-645.0, -6225.0), (-618.0, -6238.0)], 1.4, 1.15, "wild_shrub_slope", 141),
        ([(-578.0, -6118.0), (-562.0, -6110.0)], 1.25, 0.95, "privet_trimmed", 142),
        # Cycle 6: tidy front-yard privet hedges along Waldvilla slope houses
        ([(-624.90, -6257.78), (-620.10, -6257.78)], 1.10, 0.86, "privet_trimmed", 145),
        ([(-606.16, -6158.79), (-601.36, -6158.79)], 1.12, 0.86, "privet_trimmed", 146),
        ([(-593.58, -6144.00), (-596.98, -6140.60)], 1.10, 0.86, "privet_trimmed", 147),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    # Cycle 6: low stone garden planter beds beside Waldvilla slope houses
    planters = 0
    for p0_, p1_, sd_ in (
        ((-591.97, -6242.31), (-591.97, -6239.91), 145),
        ((-579.22, -6115.50), (-576.81, -6115.50), 146),
        # Cycle 7: additional hillside yard planters on north/south fronts of z5vt
        ((-620.13, -6259.21), (-617.93, -6259.21), 147),
        ((-627.07, -6231.95), (-624.87, -6231.95), 148),
    ):
        if add_garden_planter(sc, p0_, p1_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.46, seed=sd_):
            planters += 1
    # Cycle 9: hillside front-yard privacy hedge & extra timber fence near z5zP / z5vJ
    z2_hedges9 = 0
    for pts, hgt, wid, sty, sd in (
        ([(-597.0, -6134.5), (-593.4, -6134.5)], 1.10, 0.84, "privet_trimmed", 917),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            z2_hedges9 += 1
    z2_fences9 = 0
    for p0_, p1_ in (
        ((-594.31, -6135.13), (-585.91, -6135.13)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z2_fences9 += 1
    add_guidepost(sc, -650.0, -6180.0, yaw_deg=200.0)
    # Cycle 10: extra weathered-stone shrub planter beside Druseltal valley roadside near (-647.5,-6207)
    z2_planters9 = 0
    if add_garden_planter(sc, (-649.0, -6207.0), (-646.0, -6207.0), width=0.78, wall_h=0.44,
                          wall_mat="stone_wall_de", shrub_h=0.46, seed=1001):
        z2_planters9 += 1
    # Cycle 7: hillside yard timber garden benches & fences around z5vt / z5vJ
    z2_benches = 0
    for (bx_, bz_, yw_) in ((-626.39, -6259.11, 0.0), (-618.61, -6232.75, 180.0)):
        spot_b = find_prop_spot(sc, bx_, bz_, hl=1.05, hw=0.45, pad=0.30, max_r=3.0)
        if spot_b is not None:
            if add_garden_bench_compact(sc, spot_b[0], spot_b[1], yaw_deg=yw_, length=1.65):
                z2_benches += 1
    z2_fences = 0
    for p0_, p1_ in (
        ((-607.62, -6253.11), (-599.22, -6253.11)),
        ((-609.62, -6229.11), (-601.22, -6229.11)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z2_fences += 1

    lamps = sc.add_lamp_row([(-439.7, -6091.6), (-500.8, -6119.7), (-562.9, -6150.6), (-608.5, -6174.3)], spacing=30.0, height=7.4, min_dedup_m=20.0)

    # Cycle 3/5: extra street furniture & road-aligned curbside cars along the Druseltal valley road
    # (all 3 verified 0 asphalt hits under both vertex and verify collision-box sampling)
    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-656, -6232, 153.3, "wagon", (192, 195, 198)),
        (-638, -6166, 153.3, "sedan", (38, 42, 48)),
        (-626, -6106, 153.3, "van", (134, 36, 34)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    # extra valley trailside waste bins & guided bollards near Kleine Waldvilla woods
    bins = 0
    for bx, bz in ((-426.0, -6079.0), (-650.0, -6224.0)):
        if add_waste_bin(sc, bx, bz):
            bins += 1
    for bx, bz in ((-736.0, -6072.0), (-738.0, -6075.5)):
        spot = find_prop_spot(sc, bx, bz, hl=0.25, hw=0.25, max_r=6.0)
        if spot is not None:
            furniture_de.add_stvo_bollard(sc, spot, yaw=0.0, base_y=prop_base_y(sc, spot[0], spot[1], 0.2, 0.2, 0.0), style="drop_post")
    add_guidepost(sc, -747.0, -6082.0, yaw_deg=250.0)

    rng = random.Random(6702)
    explicit = [
        (-742.0, -6065.0, "conifer", 1.25), (-763.0, -6060.0, "conifer", 1.15),
        (-770.0, -6092.0, "oak", 1.20), (-730.0, -6088.0, "conifer", 1.25),
        (-695.0, -6110.0, "conifer", 1.20), (-675.0, -6088.0, "oak", 1.15),
        (-665.0, -6165.0, "conifer", 1.30), (-645.0, -6120.0, "linden", 1.10),
        (-600.0, -6220.0, "oak", 1.15), (-565.0, -6150.0, "conifer", 1.25),
    ]
    boxes = [
        (-665, -6135, 75, 78, 62, ["conifer", "oak", "birch", "linden"], 18.0),
        (-560, -6290, 58, 62, 30, ["conifer", "oak", "birch"], -8.0),
        (-710, -6220, 45, 40, 22, ["conifer", "oak", "linden"], 15.0),
        # Cycle 3: far W/SW ridge woodland gaps
        (-560, -5880, 75, 120, 44, ["conifer", "oak", "birch", "linden"], 6.0),
        (-720, -5900, 92, 120, 46, ["conifer", "oak", "birch"], -10.0),
        # Cycle 6: close remaining W/SW Habichtswald slope DOP gaps (x -720..-620, z -5900..-5700)
        (-680, -5835, 55, 95, 72, ["conifer", "oak", "birch", "linden"], 10.0),
        (-680, -5720, 50, 70, 44, ["conifer", "oak", "birch"], -10.0),
    ]
    explicit += [
        (-588.8, -6150.8, "linden", 0.86), (-564.1, -6107.7, "linden", 0.84),
        (-653.8, -6162.5, "linden", 0.86),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z2] blds={added+1} skip={skipped} cars={cars} bins={bins} walls={walls} gr={gr} lamps={lamps} hedges={hedges} planters={planters} yardBenches={z2_benches} yardFences={z2_fences} yardFences9={z2_fences9} hedges9={z2_hedges9} trees={trees}")
    return sc


# ===========================================================================
# Z3: MountainPark hotel + Im Druseltal 97 + valley ruins/retaining walls
# ===========================================================================
def build_zone_z3(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-400.0, -6040.0)
    sc = MapScene(name="ks067_center_mountainpark", tiles=tiles, anchor_xz=anchor, radius=380.0)
    _cap_pbr_max_dim(sc, 156)
    bld_boxes = []

    build_hero_mountainpark(sc, heros, bld_boxes)
    build_hero_druseltal97(sc, heros, bld_boxes)
    blds_sorted = sorted(blds, key=lambda x: -x["area_m2"])
    added, skipped = add_zone_standard_buildings(sc, blds_sorted, bbox, 300, bld_boxes, light_from=5)

    add_guidepost(sc, -433.0, -6086.0, yaw_deg=105.0)
    # Cycle 10: Im Druseltal trailside waymark post near valley ruins/creek
    add_guidepost(sc, -540.0, -6135.0, yaw_deg=65.0)
    add_bus_pad(sc, -424.0, -6082.0, length=5.6, depth=2.2, yaw_deg=85.0)
    sc.add_bus_shelter((-425.7, -6076.8), yaw=90.0, bays=2, style="de_glass_dark")
    pylons = add_bus_stop_pylons(sc, ((-423.26, -6097.88, 0.0), (-427.6, -6076.8, 240.0)))

    for bx, bz, yw in ((-416.0, -6084.0, 90.0), (-430.0, -6082.0, 90.0)):
        spot = find_prop_spot(sc, bx, bz, hl=1.15, hw=0.55, max_r=12.0)
        if spot is not None:
            furniture_de.add_german_park_bench(
                sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], 1.1, 0.55, yw), length=1.8
            )
    signs = add_zone_signs(sc, gt, "Z3")

    # Cobble parking bay at MountainPark lot (verified strictly off asphalt)
    mp_park_ok = False
    try:
        sc.add_parking_bay([(-391.5, -5993.0), (-385.0, -5992.0), (-385.5, -5979.0), (-392.0, -5980.0)],
                           bays=3, angle_deg=85, surface="cobble_cool_de", with_cars=False, depth=4.6)
        mp_park_ok = True
    except Exception as e:
        print("  [Z3] add_parking_bay warn:", e)

    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-416, -6001, 20, "wagon", (192, 195, 198)),
        (-416, -5993, 20, "sedan", (38, 42, 48)),
        (-416, -5977, 110, "van", (134, 36, 34)),
        (-402, -6056, 45, "wagon", (36, 68, 122)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1

    walls = 0
    for p0, p1 in (
        ((-392.0, -6056.0), (-379.0, -6059.0)),
        ((-540.0, -6160.0), (-520.0, -6154.0)),
        ((-510.0, -6090.0), (-492.0, -6104.0)),
        ((-463.0, -6098.0), (-442.0, -6089.0)),
        ((-430.0, -6046.0), (-418.0, -6034.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.60, height=0.95, clearance=1.3)
    culvert_ok = 0
    for (bx, bz) in ((-509.0, -6096.0), (-506.5, -6098.2), (-504.0, -6100.4), (-520.0, -6104.0)):
        if not sc.is_asphalt(bx, bz):
            gy = sc.ground_y(bx, bz)
            add_wbox(sc, bx - 0.65, bx + 0.65, bz - 0.55, bz + 0.55, gy - 0.60, gy + 0.45, "stone_wall_de", uv_scale=1.6)
            culvert_ok += 1

    lamps = sc.add_lamp_row([(-423.0, -6098.0), (-425.7, -6077.0), (-420.0, -6020.0)], spacing=28.0, height=7.8, min_dedup_m=18.0)

    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-520.0, -6058.0), (-500.0, -6052.0)], 1.35, 1.1, "wild_shrub_slope", 168),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1

    rng = random.Random(6703)
    explicit = [
        (-378.0, -6066.0, "conifer", 1.20), (-416.0, -6062.0, "oak", 1.15),
        (-434.0, -6092.0, "conifer", 1.25), (-492.0, -6040.0, "conifer", 1.20),
        (-508.0, -6088.0, "oak", 1.15), (-548.0, -6116.0, "conifer", 1.25),
        (-462.0, -6126.0, "oak", 1.15), (-374.0, -5936.0, "linden", 1.05),
        (-342.0, -5952.0, "conifer", 1.15), (-276.0, -5960.0, "oak", 1.10),
        (-328.0, -6088.0, "oak", 1.10), (-564.0, -6136.0, "conifer", 1.20),
        (-530.0, -6220.0, "conifer", 1.25), (-486.0, -6220.0, "oak", 1.15),
        (-448.0, -6210.0, "conifer", 1.25), (-406.0, -6176.0, "oak", 1.15),
    ]
    boxes = [
        (-320, -6120, 80, 85, 54, ["conifer", "oak", "birch", "linden"], 12.0),
        (-470, -6180, 72, 92, 50, ["conifer", "oak", "birch"], -12.0),
        (-520, -6130, 45, 50, 24, ["conifer", "oak"], 10.0),
        # Cycle 3: north Druseltal valley wall woodland gaps
        (-420, -5760, 115, 135, 52, ["conifer", "oak", "birch", "linden"], -8.0),
        (-270, -5730, 125, 130, 50, ["conifer", "oak", "birch"], 12.0),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z3] blds={added+2} skip={skipped} signs={signs} pylon={pylons} parkBay={mp_park_ok} cars={cars} walls={walls} culv={culvert_ok} lamps={lamps} hedges={hedges} trees={trees}")
    return sc


# ===========================================================================
# Z4: Center North hillside (z5zW / z5BI / z5zu / z5B5 / z5zx)
# ===========================================================================
def build_zone_z4(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-340.0, -5990.0)
    sc = MapScene(name="ks067_center_north", tiles=tiles, anchor_xz=anchor, radius=300.0)
    _cap_pbr_max_dim(sc, 256)
    bld_boxes = []
    added, skipped = add_zone_standard_buildings(sc, blds, bbox, 400, bld_boxes, yard_detail=True)

    signs = add_zone_signs(sc, gt, "Z4")
    walls = 0
    for p0, p1 in (
        ((-445.0, -6008.0), (-420.0, -5998.0)),
        ((-312.0, -5990.0), (-290.0, -5974.0)),
        ((-275.0, -5938.0), (-250.0, -5928.0)),
        ((-390.0, -6036.0), (-365.0, -6030.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.55, height=0.85, clearance=1.3)
    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-418.0, -6010.0), (-396.0, -6002.0)], 1.3, 1.05, "wild_shrub_slope", 240),
        ([(-318.0, -5992.0), (-295.0, -5978.0)], 1.35, 1.1, "wild_shrub_slope", 241),
        ([(-272.0, -5930.0), (-248.0, -5924.0)], 1.25, 0.95, "privet_trimmed", 242),
        # Cycle 6: tidy hillside front-yard hedges around center-north houses
        ([(-259.84, -5950.01), (-255.04, -5950.01)], 1.10, 0.86, "privet_trimmed", 245),
        ([(-292.02, -5995.90), (-287.22, -5995.90)], 1.12, 0.86, "privet_trimmed", 246),
        ([(-429.88, -6038.49), (-425.08, -6038.49)], 1.10, 0.86, "privet_trimmed", 247),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1
    # Cycle 6: low weathered-stone garden planter beds for Z4 hillside houses
    planters = 0
    for p0_, p1_, sd_ in (
        ((-436.48, -6029.69), (-436.48, -6027.29), 245),
        ((-276.93, -5947.34), (-276.93, -5944.94), 246),
        # Cycle 7: paired front/side yard planters on z5zu
        ((-245.11, -5933.56), (-245.11, -5931.36), 248),
        ((-269.77, -5933.56), (-269.77, -5931.36), 249),
        # Cycle 13: extra hillside stone garden planter beside z5B5
        ((-278.0, -6006.0), (-271.0, -6003.0), 250),
    ):
        if add_garden_planter(sc, p0_, p1_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.46, seed=sd_):
            planters += 1
    # Cycle 9: extra hillside front-yard privet hedge & timber fence near z5zu
    z4_hedges9 = 0
    for pts, hgt, wid, sty, sd in (
        ([(-243.5, -5945.4), (-243.5, -5941.8)], 1.12, 0.84, "privet_trimmed", 947),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            z4_hedges9 += 1
    z4_fences9 = 0
    for p0_, p1_ in (
        ((-265.57, -5922.41), (-257.17, -5922.41)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z4_fences9 += 1
    add_guidepost(sc, -452.0, -6010.0, yaw_deg=15.0)
    # Cycle 7: hillside yard timber garden benches & fences around z5zu / z5B5 / z5zW
    z4_benches = 0
    for (bx_, bz_, yw_) in ((-245.11, -5944.23, 270.0), (-294.32, -6018.92, 0.0)):
        spot_b = find_prop_spot(sc, bx_, bz_, hl=1.05, hw=0.45, pad=0.30, max_r=3.0)
        if spot_b is not None:
            ok_b = add_garden_bench_compact(sc, spot_b[0], spot_b[1], yaw_deg=yw_, length=1.65)
            if ok_b:
                z4_benches += 1
    z4_fences = 0
    for p0_, p1_ in (
        ((-297.62, -5992.69), (-289.22, -5992.69)),
        ((-437.06, -6040.04), (-428.66, -6040.04)),
    ):
        if add_front_yard_fence(sc, p0_, p1_, height=0.94):
            z4_fences += 1
    lamps = sc.add_lamp_row([(-448.0, -6022.0), (-360.0, -6000.0), (-270.0, -5938.0)], spacing=32.0, height=7.6, min_dedup_m=18.0)

    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-396, -6008, 90, "sedan", (38, 42, 48)),
        (-316, -5992, 0, "van", (134, 36, 34)),
        (-244, -5920, 0, "sedan", (36, 68, 122)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1

    rng = random.Random(6704)
    explicit = [
        (-432.0, -6044.0, "conifer", 1.25), (-416.0, -5952.0, "oak", 1.15),
        (-318.0, -6038.0, "conifer", 1.20), (-242.0, -5982.0, "birch", 1.15),
        # Cycle 5: garden linden trees softening hillside transitions behind center-north houses
        (-463.3, -6023.7, "linden", 0.86), (-317.1, -6015.2, "linden", 0.84),
        (-338.3, -5996.9, "linden", 0.86), (-285.3, -5982.5, "linden", 0.84),
    ]
    boxes = [
        (-330, -5980, 95, 58, 54, ["conifer", "oak", "birch", "linden"], -10.0),
        (-475, -5905, 65, 42, 26, ["conifer", "oak", "linden"], 18.0),
        (-225, -6040, 40, 40, 18, ["conifer", "oak", "birch"], 0.0),
        # Cycle 4: thicken north-central valley wall & far N Habichtswald slopes
        (-120, -5760, 180, 170, 95, ["conifer", "oak", "birch", "linden"], 8.0),
        (-440, -5650, 150, 115, 70, ["conifer", "oak", "birch"], -10.0),
        # Cycle 5: close remaining mid-north Habichtswald ridge canopy (x -350..-50, z -5400..-4900)
        (-285, -5320, 60, 60, 55, ["conifer", "oak", "birch", "linden"], 10.0),
        (-195, -5340, 70, 55, 62, ["conifer", "oak", "birch", "linden"], -8.0),
        (-95, -5330, 50, 60, 52, ["conifer", "oak", "birch"], 12.0),
        (-90, -5170, 50, 62, 65, ["conifer", "oak", "birch", "linden"], -10.0),
        (-270, -5215, 50, 50, 50, ["conifer", "oak", "birch"], 6.0),
        (-275, -4945, 45, 36, 42, ["conifer", "oak", "linden"], -8.0),
        (-100, -4960, 48, 52, 52, ["conifer", "oak", "birch", "linden"], 8.0),
        (-70, -5070, 28, 45, 28, ["conifer", "oak", "birch"], 4.0),
        # Cycle 9: fill mid-south valley band x[-430,-170] z[-5600,-5400]
        (-330, -5510, 72, 68, 200, ["conifer", "oak", "birch", "linden"], 6.0),
        (-205, -5560, 68, 55, 140, ["conifer", "oak", "birch"], -8.0),
        (-300, -5430, 70, 50, 120, ["conifer", "oak", "birch", "linden"], 10.0),
        (-165, -5470, 55, 55, 95, ["conifer", "oak", "birch"], -4.0),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z4] blds={added} skip={skipped} signs={signs} cars={cars} walls={walls} lamps={lamps} hedges={hedges} planters={planters} yardBenches={z4_benches} yardFences={z4_fences} yardFences9={z4_fences9} hedges9={z4_hedges9} trees={trees}")
    return sc


# ===========================================================================
# Z5: Neue Drusel / Im Druseltal east (apartment blocks z5w0, z5w8, z5w4)
# ===========================================================================
def build_zone_z5(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (30.0, -5900.0)
    sc = MapScene(name="ks067_east_neue_drusel", tiles=tiles, anchor_xz=anchor, radius=340.0)
    _cap_pbr_max_dim(sc, 164)
    bld_boxes = []

    blds_sorted = sorted(blds, key=lambda x: -x["area_m2"])
    added, skipped = add_zone_standard_buildings(sc, blds_sorted, bbox, 500, bld_boxes, light_from=2)
    # Cycle 14: attic gable louver vents on Z5 large gable houses (z5w8 & z5w4 gable ends)
    z5_vents14 = 0
    for _bi, _bh in enumerate(sc.building_records):
        if getattr(_bh, "roof", "") != "gable" or getattr(_bh, "roof_h", 0.0) < 2.1:
            continue
        _fks = sorted(str(i) for i in range(4) if str(i) in _bh.faces)
        for _fk in _fks:
            _fr = _bh.faces[_fk]
            _L = float(_fr["L"])
            if 4.5 <= _L <= 12.5 and abs(_bh.faces[_fk]["L"] - min(_bh.faces[k]["L"] for k in _fks)) < 1.2 and _L >= 4.6:
                if add_gable_louver_vent(sc, _bh, _fk, y_frac=0.34, vw=0.92, vh=0.68):
                    z5_vents14 += 1
                    if z5_vents14 >= 4:
                        break
        if z5_vents14 >= 4:
            break

    add_bus_pad(sc, 58.6, -5880.5, length=5.4, depth=2.1, yaw_deg=28.0)
    pylons = add_bus_stop_pylons(sc, ((58.13, -5883.23, 0.0), (90.84, -5864.89, 180.0)))

    for (fx, fz, fn, hl, hw, yw) in (
        (76.2, -5898.3, furniture_de.add_deutsche_post_box, 0.35, 0.35, 0.0),
    ):
        spot = find_prop_spot(sc, fx, fz, hl=hl, hw=hw, max_r=12.0)
        if spot is not None:
            fn(sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], hl, hw, yw))
    for bx, bz, yw in ((180.1, -6113.0, 0.0), (244.8, -6053.1, 0.0), (-174.7, -6075.4, 0.0),
                       (280.6, -5974.5, 0.0), (42.0, -5890.0, 30.0)):
        spot = find_prop_spot(sc, bx, bz, hl=1.15, hw=0.55, max_r=12.0)
        if spot is not None:
            furniture_de.add_german_park_bench(
                sc, spot, yaw=yw, base_y=prop_base_y(sc, spot[0], spot[1], 1.1, 0.55, yw), length=1.8
            )
    for (px, pz) in ((222.2, -6068.8), (252.8, -5970.2), (196.0, -6121.0)):
        add_guidepost(sc, px, pz, yaw_deg=(abs(px) * 3.0) % 360.0)

    signs = add_zone_signs(sc, gt, "Z5")

    gr = add_guardrail_along(sc, [(129.6, -5792.1), (96.7, -5850.4), (71.6, -5880.1)], offset=5.2, side=-1.0)

    walls = 0
    for p0, p1 in (
        ((130.0, -5920.0), (136.0, -5904.0)),
        ((88.0, -5908.0), (114.0, -5904.0)),
        ((116.0, -5862.0), (132.0, -5860.0)),
        ((38.0, -5904.0), (52.0, -5914.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.90, clearance=1.3)

    cars = 0
    # Cycle 4: painted parking stall markings (4 parallel bays on granite strip strictly off asphalt)
    # — replaces loose cars with bays seated flush on the bay surface (zero wheel sink)
    bay_q = [(49.4, -5889.4), (53.8, -5889.4), (53.8, -5863.6), (49.4, -5863.6)]
    try:
        bay_corners = sc.add_parking_bay(
            bay_q, bays=4, angle_deg=90, surface="granite_de", with_cars=False, depth=4.35
        )
        # Compute bay centers & place 3 parked cars seated on bay y_fn
        e_len = [(math.hypot(bay_corners[(i + 1) % 4][0] - bay_corners[i][0],
                             bay_corners[(i + 1) % 4][1] - bay_corners[i][1]), i) for i in range(4)]
        e_len.sort(reverse=True)
        la = e_len[0][1]
        a0, a1, b0 = bay_corners[la], bay_corners[(la + 1) % 4], bay_corners[(la + 3) % 4]
        Lu = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
        Lv = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
        ux_b, uz_b = (a1[0] - a0[0]) / Lu, (a1[1] - a0[1]) / Lu
        vx_b, vz_b = (b0[0] - a0[0]) / Lv, (b0[1] - a0[1]) / Lv
        yfn_b = sc.parking_surfaces[-1]["y_fn"]
        bay_styles = (("sedan", (38, 42, 48)), ("wagon", (192, 195, 198)),
                      ("van", (134, 36, 34)), ("sedan", (36, 68, 122)))
        for ib in (0, 1, 2, 3):
            u_b = (ib + 0.5) * Lu / 4.0
            v_b = 0.5 * Lv
            cx_b, cz_b = a0[0] + ux_b * u_b + vx_b * v_b, a0[1] + uz_b * u_b + vz_b * v_b
            # nose parallel to kerb (N-S along road 53373) facing south/north alternately
            yaw_b = 95.0 if ib % 2 == 0 else 275.0
            st_b, col_b = bay_styles[ib]
            if _car_ok(sc, cx_b, cz_b, yaw_b):
                sc.add_parked_car((cx_b, cz_b), yaw_b, style=st_b, color=col_b,
                                  base_y_override=yfn_b(cx_b, cz_b) + 0.002)
                cars += 1
    except Exception as e:
        print("  [Z5] add_parking_bay warn:", e)
    # StVO Z286 restricted parking sign beside the Neue Drusel bay
    for (sx_b, sz_b) in ((48.4, -5862.8), (48.4, -5890.4)):
        spot_s = find_prop_spot(sc, sx_b, sz_b, hl=0.35, hw=0.35, pad=0.3, max_r=5.0)
        if spot_s is not None:
            add_stvo_sign_grounded(sc, spot_s, yaw_deg=30.0, code="Z286", height=2.15)
            break
    # Cycle 5: neat galvanized curbside bollards framing the ends of the 4-bay Neue Drusel parking strip
    bay_bollards = 0
    for (bx_b, bz_b) in ((48.85, -5889.15), (54.35, -5889.15), (48.85, -5863.85), (54.35, -5863.85)):
        if add_compact_bollard(sc, bx_b, bz_b, height=0.86):
            bay_bollards += 1
    # Retain the original two roadside cars outside the bay strip
    for (cx, cz, yaw, style, col) in (
        (38, -5898, 115, "wagon", (134, 36, 34)),
        (60, -5874, 25, "wagon", (38, 42, 48)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    bins = 0
    for bx, bz in ((55.0, -5884.5), (88.5, -5868.0), (73.0, -5895.5)):
        if add_waste_bin(sc, bx, bz):
            bins += 1

    lamps = sc.add_lamp_row([(58.1, -5883.2), (90.8, -5864.9), (140.0, -5930.0)], spacing=30.0, height=7.8, min_dedup_m=18.0)

    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(122.0, -5915.0), (136.0, -5900.0)], 1.2, 0.9, "privet_trimmed", 267),
        ([(41.0, -5909.0), (52.0, -5917.0)], 1.35, 1.1, "wild_shrub_slope", 268),
        ([(142.0, -5875.0), (148.0, -5898.0)], 1.4, 1.15, "wild_shrub_slope", 269),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1

    add_guidepost(sc, -164.0, -6068.0, yaw_deg=330.0)
    # Cycle 11: wayfinding stele beside Neue Drusel parking bay (Habichtswaldsteig / Bergpark / Hotel)
    nd_stele_ok = add_wayfinding_stele(sc, 55.5, -5877.0, yaw_deg=323.0, height=2.10)
    # Cycle 12: second courtyard/trailside timber bench near Neue Drusel clearing (clear of parking bay)
    z5_bench12 = 1 if add_garden_bench_compact(sc, 46.0, -5870.0, yaw_deg=180.0, length=1.65) else 0
    # Cycle 8: mid-hill apartment-yard benches & stone planters around z5w0 / z5w8
    z5_benches = 0
    for (bx_, bz_, yw_) in ((118.68, -5903.74, 270.0), (84.49, -5903.74, 90.0)):
        spot_b = find_prop_spot(sc, bx_, bz_, hl=1.05, hw=0.45, pad=0.30, max_r=3.0)
        if spot_b is not None:
            if add_garden_bench_compact(sc, spot_b[0], spot_b[1], yaw_deg=yw_, length=1.65):
                z5_benches += 1
    z5_planters = 0
    for p0_, p1_, sd_ in (
        ((126.64, -5859.56), (128.84, -5859.56), 801),
        ((138.13, -5884.31), (138.13, -5882.11), 802),
    ):
        if add_garden_planter(sc, p0_, p1_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.46, seed=sd_):
            z5_planters += 1
    rng = random.Random(6705)
    explicit = [
        (142.0, -5888.0, "oak", 1.20), (138.0, -5932.0, "conifer", 1.25),
        (76.0, -5928.0, "linden", 1.10), (52.0, -5862.0, "oak", 1.15),
        (18.0, -5896.0, "conifer", 1.20), (-44.0, -5904.0, "conifer", 1.25),
        (-92.0, -5912.0, "oak", 1.15), (-134.0, -5932.0, "linden", 1.10),
        (166.0, -5942.0, "conifer", 1.20), (204.0, -5894.0, "oak", 1.15),
    ]
    boxes = [
        (55, -5930, 88, 72, 64, ["conifer", "oak", "birch", "linden"], 16.0),
        (210, -5820, 82, 95, 52, ["conifer", "oak", "birch", "linden"], -14.0),
        (-80, -5940, 65, 60, 34, ["conifer", "oak", "birch"], 8.0),
        # Cycle 4: thicken far SE / east Habichtswald slopes
        (80, -6320, 260, 75, 96, ["conifer", "oak", "birch", "linden"], -6.0),
        (320, -5720, 95, 240, 72, ["conifer", "oak", "birch"], 4.0),
        # Cycle 9: fill bare SE meadow seam x[-160,400] z[-6220,-6000] (DOP continuous woodland)
        (-85, -6060, 85, 55, 150, ["conifer", "oak", "birch", "linden"], 4.0),
        (240, -6070, 130, 65, 260, ["conifer", "oak", "birch", "linden"], -6.0),
        (355, -6160, 42, 80, 120, ["conifer", "oak", "birch"], 8.0),
        (80, -6180, 62, 60, 120, ["conifer", "oak", "birch", "linden"], 0.0),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z5] blds={added} skip={skipped} signs={signs} pylon={pylons} gr={gr} cars={cars} bayBollards={bay_bollards} bins={bins} walls={walls} lamps={lamps} hedges={hedges} yardBenches={z5_benches} yardPlanters={z5_planters} trees={trees}")
    return sc


# ===========================================================================
# Z6: Apolloberg / Zeche-Marie-Weg (north)
# ===========================================================================
def build_zone_z6(gt, blds, terr_sc, bbox, tiles, heros):
    anchor = (-235.0, -4835.0)
    sc = MapScene(name="ks067_north_apolloberg", tiles=tiles, anchor_xz=anchor, radius=420.0)
    _cap_pbr_max_dim(sc, 320)
    bld_boxes = []

    build_hero_apolloberg(sc, heros, bld_boxes)
    added, skipped = add_zone_standard_buildings(sc, blds, bbox, 600, bld_boxes)

    signs = add_zone_signs(sc, gt, "Z6")

    spot = find_prop_spot(sc, -246.7, -4774.5, hl=1.15, hw=0.55, max_r=12.0)
    if spot is not None:
        furniture_de.add_german_park_bench(sc, spot, yaw=90.0, base_y=prop_base_y(sc, spot[0], spot[1], 1.1, 0.55, 90.0), length=1.8)
    spot = find_prop_spot(sc, -238.0, -4772.0, hl=0.85, hw=0.85, max_r=12.0)
    if spot is not None:
        furniture_de.add_hex_concrete_planter(sc, spot, yaw=0.0, base_y=prop_base_y(sc, spot[0], spot[1], 0.85, 0.85, 0.0))
    add_guidepost(sc, -208.6, -4617.3, yaw_deg=20.0)

    cars = 0
    for (cx, cz, yaw, style, col) in (
        (-261, -4790, 20, "wagon", (192, 195, 198)),
        (-261, -4782, 20, "sedan", (38, 42, 48)),
        (-255, -4786, 20, "van", (134, 36, 34)),
        (-255, -4778, 20, "sedan", (212, 208, 196)),
        (-267, -4796, 20, "sedan", (36, 68, 122)),
        (-264, -4774, 20, "wagon", (134, 36, 34)),
        (-246, -4782, 20, "wagon", (192, 195, 198)),
    ):
        if add_parked_car_safe(sc, cx, cz, yaw, style=style, color=col):
            cars += 1
    bins = 0
    for bx, bz in ((-250.0, -4771.0), (-242.0, -4778.0), (-215.0, -4618.0)):
        if add_waste_bin(sc, bx, bz):
            bins += 1
    # Trailhead kiosk / info board & extra bollards at Apolloberg trailhead
    add_guidepost(sc, -249.5, -4775.5, yaw_deg=55.0)
    for bx, bz in ((-252.0, -4776.5), (-250.5, -4773.2)):
        spot = find_prop_spot(sc, bx, bz, hl=0.25, hw=0.25, max_r=6.0)
        if spot is not None:
            furniture_de.add_stvo_bollard(sc, spot, yaw=0.0, base_y=prop_base_y(sc, spot[0], spot[1], 0.2, 0.2, 0.0), style="drop_post")

    walls = 0
    for p0, p1 in (
        ((-250.0, -4825.0), (-230.0, -4830.0)),
        ((-232.0, -4862.0), (-214.0, -4855.0)),
        ((-282.0, -4812.0), (-262.0, -4802.0)),
        # Cycle 12: extra granite-capped stone terrace wall beside Apolloberg lodge
        ((-266.0, -4866.0), (-254.0, -4872.0)),
    ):
        walls += add_wall_segment_stone(sc, p0, p1, thickness=0.58, height=0.95, clearance=1.3)

    lamps = sc.add_lamp_row([(-202.0, -4792.0), (-238.0, -4818.0), (-228.0, -4862.0)], spacing=26.0, height=7.2, min_dedup_m=16.0)

    hedges = 0
    for pts, hgt, wid, sty, sd in (
        ([(-246.0, -4822.0), (-222.0, -4828.0)], 1.35, 1.1, "wild_shrub_slope", 268),
        ([(-282.0, -4836.0), (-266.0, -4826.0)], 1.4, 1.15, "wild_shrub_slope", 269),
        ([(-236.0, -4864.0), (-212.0, -4856.0)], 1.3, 1.05, "wild_shrub_slope", 270),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            hedges += 1

    # Cycle 10: extra trailside waymark post near Apolloberg picnic site
    add_guidepost(sc, -248.0, -4770.0, yaw_deg=140.0)
    # Cycle 9: lodge front-yard privet hedge beside z5z6
    z6_hedges9 = 0
    for pts, hgt, wid, sty, sd in (
        ([(-248.5, -4864.2), (-244.9, -4864.2)], 1.10, 0.84, "privet_trimmed", 967),
    ):
        if add_hedge_if_clear(sc, pts, height=hgt, width=wid, style=sty, seed=sd):
            z6_hedges9 += 1
    # Cycle 8: Apolloberg / z5z6 lodge yard benches & stone planters
    z6_benches = 0
    for (bx_, bz_, yw_) in ((-246.72, -4842.33, 180.0), (-254.20, -4849.01, 90.0)):
        spot_b = find_prop_spot(sc, bx_, bz_, hl=1.05, hw=0.45, pad=0.30, max_r=3.0)
        if spot_b is not None:
            if add_garden_bench_compact(sc, spot_b[0], spot_b[1], yaw_deg=yw_, length=1.65):
                z6_benches += 1
    z6_planters = 0
    for p0_, p1_, sd_ in (
        ((-240.45, -4863.04), (-238.25, -4863.04), 811),
        ((-240.45, -4841.93), (-238.25, -4841.93), 812),
    ):
        if add_garden_planter(sc, p0_, p1_, width=0.80, wall_h=0.44, wall_mat="stone_wall_de",
                              shrub_h=0.46, seed=sd_):
            z6_planters += 1
    rng = random.Random(6706)
    explicit = [
        (-262.0, -4838.0, "conifer", 1.25), (-208.0, -4872.0, "oak", 1.20),
        (-282.0, -4808.0, "conifer", 1.30), (-256.0, -4790.0, "linden", 1.10),
        (-226.0, -4800.0, "conifer", 1.20), (-196.0, -4834.0, "oak", 1.15),
    ]
    boxes = [
        (-250, -4840, 72, 68, 58, ["conifer", "oak", "birch", "linden"], 20.0),
        (-200, -4660, 118, 120, 74, ["conifer", "oak", "birch"], -12.0),
        (-240, -5050, 80, 85, 40, ["conifer", "oak", "linden"], 6.0),
        # Cycle 4: thicken far N/NE Habichtswald slopes (180..480 m radius from Apolloberg anchor)
        (180, -5480, 210, 290, 120, ["conifer", "oak", "birch", "linden"], 15.0),
        (260, -4920, 130, 260, 100, ["conifer", "oak", "birch"], -12.0),
        (140, -4560, 190, 130, 70, ["conifer", "oak", "birch", "linden"], 6.0),
        (-240, -4600, 150, 120, 60, ["conifer", "oak", "birch"], -8.0),
        # Cycle 6: close remaining N/NE & east Habichtswald DOP forest cells
        (-470, -4890, 55, 105, 70, ["conifer", "oak", "birch", "linden"], 8.0),
        (230, -5450, 60, 70, 40, ["conifer", "oak", "birch"], -6.0),
        (330, -5350, 60, 70, 36, ["conifer", "oak", "birch", "linden"], 10.0),
        (360, -4960, 38, 80, 36, ["conifer", "oak", "linden"], -4.0),
        (30, -4850, 60, 55, 34, ["conifer", "oak", "birch"], 6.0),
        # Cycle 7: close remaining far-east x380..400 z-5000..-4880 & N x180..280 z-5200..-5100 DOP pockets
        (388, -4945, 11, 56, 190, ["conifer", "oak", "birch", "linden"], 3.0),
        (387, -4880, 10, 30, 65, ["conifer", "oak", "birch"], -5.0),
        (230, -5155, 50, 55, 230, ["conifer", "oak", "birch", "linden"], 0.0),
        (228, -5270, 48, 40, 80, ["conifer", "oak", "birch"], 8.0),
        (350, -4915, 20, 30, 40, ["conifer", "oak", "birch"], 0.0),
        # Cycle 8: close far-east meadow seam x350..400 z-5300..-5050 & far-N boundary belt z-4500..-4300
        (395, -5180, 42, 120, 200, ["conifer", "oak", "birch", "linden"], 0.0),
        (395, -5395, 38, 70, 80, ["conifer", "oak", "birch"], -8.0),
        (180, -4380, 560, 95, 170, ["conifer", "oak", "birch", "linden"], 0.0),
        # Cycle 12: fill far NE corner x350..400 z-4600..-4300
        (385, -4460, 20, 150, 120, ["conifer", "oak", "birch"], 0.0),
    ]
    trees = add_zone_trees(sc, bbox, bld_boxes, rng, explicit, boxes)
    print(f"[KS-067 Z6] blds={added+1} skip={skipped} signs={signs} cars={cars} bins={bins} walls={walls} lamps={lamps} hedges={hedges} yardBenches={z6_benches} yardPlanters={z6_planters} hedges9={z6_hedges9} trees={trees}")
    return sc


# ===========================================================================
# Main
# ===========================================================================
def main():
    global bbox, terr_sc_ref
    gt = kbk.load_sector_gt(SID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = [(int(t[0]), int(t[1])) for t in gt["sector"]["tiles"]]
    _ensure_opt_tex_cache()

    terr_sc_ref = MapScene(name="ks067_terr_q", tiles=tiles, anchor_xz=(-210.0, -5350.0), radius=1500.0)
    terr_sc = terr_sc_ref
    heros = get_hero_building(gt)

    all_blds = prepare_buildings(gt, terr_sc)
    zones = {z: [] for z in ("Z1", "Z2", "Z3", "Z4", "Z5", "Z6", "Z7", "Z8")}
    for b in all_blds:
        zones[subzone_of(b["cx"], b["cz"])].append(b)
    print(f"[KS-067] prepared LoD2 buildings: total={len(all_blds)} " +
          " ".join(f"{k}={len(v)}" for k, v in zones.items()))

    builders = [
        ("Z1", build_zone_z1, ("ks067_west_neu_holland", "KS-067 Neu Holland Village Core")),
        ("Z2", build_zone_z2, ("ks067_west_waldvilla", "KS-067 Kleine Waldvilla & West Druseltal")),
        ("Z3", build_zone_z3, ("ks067_center_mountainpark", "KS-067 MountainPark & Im Druseltal")),
        ("Z4", build_zone_z4, ("ks067_center_north", "KS-067 Druseltal Center North")),
        ("Z5", build_zone_z5, ("ks067_east_neue_drusel", "KS-067 Neue Drusel & Im Druseltal East")),
        ("Z6", build_zone_z6, ("ks067_north_apolloberg", "KS-067 Apolloberg & Zeche-Marie-Weg")),
        ("Z7", build_zone_z7, ("ks067_south_village_east", "KS-067 Kraehhahnstrasse Village East")),
        ("Z8", build_zone_z8, ("ks067_south_village_west", "KS-067 Kraehhahnstrasse Village West")),
    ]

    out_dir = os.path.join(ASSETS_DIR, "landmarks")
    os.makedirs(out_dir, exist_ok=True)

    specs = []
    for zkey, fn, (eid, ename) in builders:
        sc = fn(gt, zones[zkey], terr_sc, bbox, tiles, heros)
        glb = os.path.join(out_dir, f"{eid}.glb")
        ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
        print(f"[KS-067] Built {eid}: ok={ok} size={rep.get('size_mib', 0):.3f} MiB "
              f"tris={rep.get('tris', 0)} verts={rep.get('verts', 0)} "
              f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
              f"wheel_sink={rep.get('wheel_sink_m')} errs={rep.get('errors', [])[:4]}")
        specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep if isinstance(rep, dict) else {},
        })

    reg = kbk.register_sector_scenes(SID, specs, supersedes=[])
    print(f"[KS-067] Registered: {reg}")

    # Cycle 6: write curated custom hero/aerial cameras JSON for real-engine QA render
    qa_dir = os.path.join(gt["sdir"], "qa")
    os.makedirs(qa_dir, exist_ok=True)
    cdir = os.path.join(gt["sdir"], "renders", "cycle_14")
    os.makedirs(cdir, exist_ok=True)

    def _aim(px, pz, tx, tz):
        return round((math.degrees(math.atan2(tx - px, -(tz - pz))) + 360.0) % 360.0, 2)

    hero_targets = [
        # (id, cam_x, cam_z, tgt_x, tgt_z, eye_h, pitch_deg, vfov_deg, kind)
        ("ks067_hero_neu_holland", -777.5, -6263.5, -766.0, -6280.0, 2.6, -2.0, 68.0, "diagnostic_hero"),
        ("ks067_check_nh_road", -772.5, -6267.5, -768.0, -6277.5, 2.4, 2.0, 70.0, "diagnostic_hero"),
        ("ks067_aerial_neuholland", -700.0, -6170.0, -766.0, -6280.0, 190.0, -28.0, 60.0, "diagnostic_aerial"),
        ("ks067_hero_waldvilla", -732.7, -6076.1, -752.6, -6074.4, 2.6, 2.0, 66.0, "diagnostic_hero"),
        # Cycle 5 FIX: hero camera relocated to the open SE plaza in front of the NW wing (was inside/blocked by the wing)
        ("ks067_hero_mountainpark", -371.14, -6046.08, -384.0, -6045.32, 2.8, 4.5, 72.0, "diagnostic_hero"),
        ("ks067_check_mp_plaza", -373.79, -6042.98, -381.5, -6044.9, 2.4, 1.5, 68.0, "diagnostic_hero"),
        ("ks067_aerial_mountainpark", -350.0, -6095.0, -397.0, -6034.0, 115.0, -26.0, 60.0, "diagnostic_aerial"),
        ("ks067_hero_druseltal97", -424.0, -6088.0, -450.0, -6074.5, 2.6, 8.0, 68.0, "diagnostic_hero"),
        ("ks067_valley_druseltal", -500.0, -6125.0, -560.0, -6152.0, 2.6, -2.0, 68.0, "diagnostic_corridor"),
        # Cycle 6 FIX: relocated to the clear forest-clearing vista toward Neue Drusel block z5w0 (old cams blocked by conifer/linden)
        ("ks067_hero_neuedrusel", 46.0, -5871.5, 100.3, -5898.8, 3.2, 10.0, 72.0, "diagnostic_hero"),
        # Cycle 6 FIX: relocated to open SE lawn facing Apolloberg lodge east balconies (old cam in dense woods, 88% dark)
        ("ks067_hero_apolloberg", -201.7, -4858.5, -224.4, -4850.8, 2.6, 8.0, 68.0, "diagnostic_hero"),
        ("ks067_aerial_forest", -340.0, -5620.0, -500.0, -5950.0, 420.0, -38.0, 62.0, "diagnostic_aerial"),
        ("ks067_check_nh_steps", -766.5, -6273.5, -769.6, -6275.2, 2.2, -4.0, 68.0, "diagnostic_hero"),
        ("ks067_check_mp_east_roof", -402.5, -6008.5, -398.0, -6017.0, 22.0, -6.0, 58.0, "diagnostic_hero"),
        ("ks067_aerial_west_ridge", -560.0, -5200.0, -640.0, -5760.0, 360.0, -32.0, 62.0, "diagnostic_aerial"),
        # Cycle 4 diagnostic cameras
        # Cycle 7 FIX: relocated check_nh_busstop from shadowed SW woods (-681,-6193, 49% dark) across the open road
        # to (-660,-6215) facing 209 deg so the bus shelter front, timetable board, cycle rack and new bench/hedge/planters are sunlit
        ("ks067_check_nh_busstop", -660.0, -6215.0, -671.5, -6198.8, 2.3, 3.0, 68.0, "diagnostic_hero"),
        # Cycle 7 new diagnostics: MountainPark forecourt visitor cars/planters/directory board & Z2 hillside yard benches/planters
        ("ks067_check_mp_forecourt", -367.5, -6047.0, -377.5, -6041.5, 2.6, 2.5, 70.0, "diagnostic_hero"),
        ("ks067_check_z2_yard", -606.0, -6268.0, -624.0, -6255.0, 2.5, 2.0, 68.0, "diagnostic_hero"),
        # Cycle 8 new diagnostic: Neue Drusel / z5w0-z5w8 mid-hill apartment yards & far-east meadow canopy
        ("ks067_check_z5_yard", 129.0, -5910.0, 116.0, -5898.0, 2.5, 2.0, 68.0, "diagnostic_hero"),
        ("ks067_aerial_far_east", 360.0, -5000.0, 300.0, -5250.0, 320.0, -36.0, 64.0, "diagnostic_aerial"),
        # Cycle 9 new diagnostics: filled SE Habichtswald woodland & Z8 yard hedge/fence
        ("ks067_aerial_se_forest", 110.0, -6020.0, 150.0, -6180.0, 290.0, -34.0, 64.0, "diagnostic_aerial"),
        ("ks067_check_z8_yard", -802.0, -6378.0, -804.0, -6384.0, 2.4, 4.0, 68.0, "diagnostic_hero"),
        # Cycle 10 new diagnostic: Druseltal valley trailside planter & waymark post
        ("ks067_check_z2_planter", -642.0, -6212.0, -647.5, -6207.0, 2.2, 4.0, 68.0, "diagnostic_hero"),
        # Cycle 11 new diagnostic: Neue Drusel wayfinding stele, parking bay & bus stop environs
        ("ks067_check_nd_stele", 52.5, -5889.0, 55.5, -5877.0, 2.6, 3.0, 68.0, "diagnostic_hero"),
        # Cycle 12 new diagnostic: Apolloberg stone terrace wall + z5z6 yard
        ("ks067_check_z6_wall", -256.0, -4876.0, -262.0, -4866.0, 2.4, 3.0, 68.0, "diagnostic_hero"),
        # Cycle 13 new diagnostic: Z4 hillside house gable vents, planter & street front
        ("ks067_check_z4_gable", -240.0, -5944.0, -262.1, -5946.7, 2.5, 6.0, 68.0, "diagnostic_hero"),
        # Cycle 14 new diagnostic: Neue Drusel gable apartments with attic louver vents
        ("ks067_check_z5_vents", 150.0, -5928.0, 124.2, -5872.4, 24.0, -8.0, 64.0, "diagnostic_hero"),
        ("ks067_check_neuedrusel_parking", 44.5, -5899.0, 52.0, -5876.0, 3.0, 10.0, 68.0, "diagnostic_hero"),
        ("ks067_check_z8_garage", -803.0, -6330.0, -819.5, -6336.5, 2.4, 2.0, 68.0, "diagnostic_hero"),
        ("ks067_aerial_east_slopes", 380.0, -5200.0, 180.0, -5650.0, 430.0, -34.0, 64.0, "diagnostic_aerial"),
        # Cycle 5 new diagnostic cameras: mid-north ridge canopy, hillside yards & Neue Drusel bay bollards
        ("ks067_aerial_north_ridge", -190.0, -4990.0, -190.0, -5300.0, 290.0, -36.0, 64.0, "diagnostic_aerial"),
        # Cycle 6 diagnostic cameras: MountainPark hotel lobby facade & Neue Drusel hillside hero
        ("ks067_check_mp_lobby", -375.2, -6041.2, -384.2, -6045.3, 2.0, 3.0, 66.0, "diagnostic_hero"),
        ("ks067_check_neuedrusel_hero", 46.0, -5868.0, 100.3, -5898.8, 3.0, 10.0, 70.0, "diagnostic_hero"),
    ]
    cams_out = []
    for cid, px, pz, tx, tz, eye, pitch, vfov, kind in hero_targets:
        cams_out.append({
            "id": cid,
            "kind": kind,
            "out": os.path.join(cdir, f"{cid.replace('ks067_', '')}.jpg"),
            "x": px, "z": pz,
            "eyeHeight": eye,
            "headingDeg": _aim(px, pz, tx, tz),
            "pitchDeg": pitch,
            "vfovDeg": vfov,
            "width": 1280, "height": 800,
            "hour": 11.5,
        })
    cam_json_p = os.path.join(qa_dir, "custom_cameras_cycle_14.json")
    with open(cam_json_p, "w", encoding="utf-8") as _f:
        json.dump({"sector_id": SID, "cameras": cams_out}, _f, indent=2)
    print(f"[KS-067] Wrote {len(cams_out)} custom cameras -> {cam_json_p}")


if __name__ == "__main__":
    main()
