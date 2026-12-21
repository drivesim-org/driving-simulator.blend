#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY) - East Towers & North Carl-Bantzer Sector Upgrade.
Rebuilds BOTH remaining Z5 sector GLBs so ALL 14 Z5 landmarks pass 100% of hard gates:
  1. zob_sector_east_towers.glb        (<= 3.35 MiB, ZERO baked 3D trees, Poly Haven PBR, THA7WindowAtlasDE, organic alpha-MASK hedges!)
  2. zob_sector_north_carl_bantzer.glb (<= 3.35 MiB, removes all 15 v6 baked flat-card trees, Poly Haven PBR, THA7WindowAtlasDE, organic alpha-MASK hedges!)

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python build_z5_east_north_v11.py
"""

import os
import sys
import math
import random
import types
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
SHARED_DIR = os.path.join(BLEND_ROOT, "models", "shared")
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
os.makedirs(EXPORT_DIR, exist_ok=True)

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, ZOB_V7_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _local_make_packed_img_mat(name, img_path, roughness=0.58, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next((n for n in mn if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        if img_path and os.path.isfile(img_path):
            tex = mn.new("ShaderNodeTexImage")
            img = bpy.data.images.load(img_path, check_existing=True)
            try:
                img.pack()
            except Exception:
                pass
            tex.image = img
            ml.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


_stub_rd = types.ModuleType("build_corridor_rudolf_diesel")
_stub_rd.make_packed_img_mat = _local_make_packed_img_mat
_stub_rd.add_surface_grid_window = lambda *a, **kw: None
sys.modules["build_corridor_rudolf_diesel"] = _stub_rd

import redzone_common as rc
import ultra_pbr_kit as upk

_orig_upk_add_gutter_downspout = upk.add_gutter_and_downspout


def _grounded_add_gutter_downspout(bm, uv_layer, p0_xy, p1_xy, z_eave, z_ground, mat_idx, downspout_end=1):
    """Extends gutter downspouts deep below local terrain so no downpipe floats on FSB slopes."""
    return _orig_upk_add_gutter_downspout(
        bm, uv_layer, p0_xy, p1_xy, z_eave, min(float(z_ground), -5.0), mat_idx, downspout_end=downspout_end
    )


upk.add_gutter_and_downspout = _grounded_add_gutter_downspout

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import zob_v6_archkit as archkit
import build_zob_v7_kirche_surroundings as ks
import build_z5_surroundings_v11 as s11
from build_baunatal_buildings import (
    ArchBuilder,
    clear_scene,
    make_solid_mat,
    MAT_CONCRETE,
    MAT_ANTHRACITE,
    MAT_WHITE,
    MAT_BRICK,
    MAT_GALV,
    MAT_DARKGLASS,
)
from build_baunatal_stadtmitte_zob import extend_palette_with_custom, make_packed_img_mat
from zob_v6_archkit import (
    TerrainSampler400,
    add_3d_pitched_hero_building as _orig_archkit_pitched,
    add_3d_flat_hero_tower as add_3d_flat_hero_tower_orig,
    add_garage_row_world,
    add_terrain_surface_patch,
    add_parking_stripes_world,
    add_modern_streetlamp as _orig_add_modern_streetlamp,
    add_wood_privacy_fence_world,
)


def add_3d_pitched_hero_building(ab, ts, *args, **kwargs):
    """Pitched hero building with extended plinth skirt, deep buried downspout rods, and
    building-local c.z anchor on open balconies/flowerboxes (consistent on sloped terrain)."""
    kwargs["z_skirt"] = min(float(kwargs.get("z_skirt", -2.8)), -6.5)
    z_sk_val = float(kwargs["z_skirt"])
    _orig_balc = archkit.add_3d_open_balcony
    def _balc_slope(ab_i, cow, ud, w_b, d_b, zf, *a, **kw):
        return _orig_balc(ab_i, cow, ud, w_b, d_b, float(zf) + float(cow.z), *a, **kw)
    archkit.add_3d_open_balcony = _balc_slope
    try:
        res = _orig_archkit_pitched(ab, ts, *args, **kwargs)
    finally:
        archkit.add_3d_open_balcony = _orig_balc
    if len(args) >= 9:
        wx, wz, length, depth, yaw_deg = args[0], args[1], args[2], args[3], args[6]
        c = ts.to_local(wx, wz)
        ya = math.radians(yaw_deg)
        u = Vector((math.cos(ya), math.sin(ya), 0.0))
        v = Vector((-math.sin(ya), math.cos(ya), 0.0))
        hl, hd = length * 0.5, depth * 0.5
        z_join = z_sk_val * 0.3
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                dp = c + u * (sx * (hl + 0.08)) + v * (sy * (hd + 0.08))
                ab.add_cyl(dp + Vector((0.0, 0.0, z_join - 4.2)),
                           dp + Vector((0.0, 0.0, z_join)), 0.052, 0.052, 6, MAT_GALV)
    return res

_orig_ks_terraced_rowhouses_2 = ks.add_v7_terraced_rowhouses


def _grounded_v7_terraced_rowhouses_2(ab, ts, wx, wz, length, depth, n_units, h_eave, h_ridge, yaw_deg, *args, **kwargs):
    res = _orig_ks_terraced_rowhouses_2(ab, ts, wx, wz, length, depth, n_units, h_eave, h_ridge, yaw_deg, *args, **kwargs)
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    v = Vector((-math.sin(ya), math.cos(ya), 0.0))
    unit_l = length / float(n_units)
    for ui in range(n_units):
        uo = -length * 0.5 + (ui + 0.5) * unit_l
        stag = 0.42 if (ui % 2 == 0) else -0.22
        off = u * uo + v * stag
        uc = ts.to_local(wx + off.x, wz - off.y)
        if ui % 2 == 0:
            for sd in (1.0, -1.0):
                dp = uc + u * (unit_l * 0.45) + v * (sd * (depth * 0.5 + 0.06))
                ab.add_cyl(dp - Vector((0.0, 0.0, 2.40)), dp - Vector((0.0, 0.0, 0.40)), 0.045, 0.045, 5, MAT_GALV)
        if kwargs.get("add_porches", True):
            for ps_f in (-0.33, 0.33):
                pp = uc + u * (unit_l * ps_f) - v * (depth * 0.5 + 2.18)
                ab.add_cyl(pp - Vector((0.0, 0.0, 7.00)), pp - Vector((0.0, 0.0, 0.35)), 0.048, 0.048, 5, MAT_ANTHRACITE)
    return res


ks.add_v7_terraced_rowhouses = _grounded_v7_terraced_rowhouses_2


def add_3d_flat_hero_tower(ab, ts, *args, **kwargs):
    """Flat hero tower with extended plinth skirt and grounded entrance door/step support.
    Anchors open-balcony z_floor to building-local terrain offset (c.z) so balconies and
    flowerboxes never detach/float on sloped terrain (fixes +17.9 m ET11_FlowerMix on 1023,-63)."""
    kwargs["z_skirt"] = min(float(kwargs.get("z_skirt", -2.8)), -6.5)
    _orig_balc = archkit.add_3d_open_balcony
    def _balc_slope(ab_i, cow, ud, w_b, d_b, zf, *a, **kw):
        return _orig_balc(ab_i, cow, ud, w_b, d_b, float(zf) + float(cow.z), *a, **kw)
    archkit.add_3d_open_balcony = _balc_slope
    try:
        res = add_3d_flat_hero_tower_orig(ab, ts, *args, **kwargs)
    finally:
        archkit.add_3d_open_balcony = _orig_balc
    if kwargs.get("add_entrance_canopy", True) and len(args) >= 6:
        wx, wz, depth, yaw_deg = args[0], args[1], args[3], args[5]
        c = ts.to_local(wx, wz)
        ya = math.radians(yaw_deg)
        v = Vector((-math.sin(ya), math.cos(ya), 0.0))
        ec = c + v * (depth * 0.5)
        ab.add_oriented_box(ec + v * 0.06 + Vector((0, 0, (0.195 - 3.60) * 0.5)),
                            Vector((2.60, 0.14, 0.195 + 3.60)), (0.0, 0.0, ya), MAT_ANTHRACITE)
        ab.add_oriented_box(ec + v * 0.80 + Vector((0, 0, -1.80)),
                            Vector((3.60, 1.65, 3.60)), (0.0, 0.0, ya), MAT_CONCRETE)
    return res


def add_modern_streetlamp(ab, ts, wx, wz, lamp_led_mat, height=6.4, twin=False, yaw_deg=0.0):
    """Grounded modern streetlamp with hidden underground footing skirt."""
    c = ts.to_local(wx, wz, 0.02)
    up = Vector((0, 0, 1))
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    ab.add_cyl(c - up * 5.00, c + up * height, 0.085, 0.055, 6, MAT_GALV)
    if twin:
        ab.add_cyl(c - u * 0.95 + up * (height - 0.06), c + u * 0.95 + up * (height - 0.06), 0.042, 0.042, 6, MAT_GALV)
        for sgn in (-1.0, 1.0):
            lp = c + u * (sgn * 0.95) + up * (height - 0.10)
            ab.add_oriented_box(lp, Vector((0.55, 0.28, 0.10)), (0.0, 0.0, ya), MAT_ANTHRACITE)
            ab.add_oriented_box(lp - up * 0.06, Vector((0.46, 0.22, 0.03)), (0.0, 0.0, ya), lamp_led_mat)
    else:
        ab.add_cyl(c + up * (height - 0.08), c + u * 0.85 + up * (height + 0.04), 0.042, 0.042, 6, MAT_GALV)
        lp = c + u * 0.85 + up * (height + 0.02)
        ab.add_oriented_box(lp, Vector((0.58, 0.28, 0.10)), (0.0, 0.0, ya), MAT_ANTHRACITE)
        ab.add_oriented_box(lp - up * 0.06, Vector((0.48, 0.22, 0.03)), (0.0, 0.0, ya), lamp_led_mat)


def _add_clean_balcony_window_facade(
    ab, origin, u_dir, width, z_bot, z_top, n_floors, n_cols,
    wall_mat, reveal_mat, frame_mat, glass_mat, sill_mat=MAT_GALV, blind_mat=MAT_WHITE,
    recess=0.22, win_w_frac=0.56, win_h_frac=0.54, uv_scale=3.2,
    skip_ground_floor=False, seed=101, tha7_win_mat=None,
    balcony_cols=None,
):
    """Recessed 3D pier-and-spandrel facade where balcony bays on upper floors replace
    high-sill apartment windows with full-height recessed French balcony doors
    (z = floor_z + 0.04 .. floor_z + 2.15) + dark reveal + flush threshold + off-white frames."""
    u, n, up = archkit._wall_frame(u_dir)
    rng = random.Random(seed)
    h_tot = z_top - z_bot
    fh = h_tot / float(max(1, n_floors))
    col_w = width / float(max(1, n_cols))
    balcony_cols = set() if balcony_cols is None else set(balcony_cols)

    eff_tha7 = tha7_win_mat if tha7_win_mat is not None else archkit._DEFAULT_THA7_WIN_MAT
    start_fi = 1 if skip_ground_floor else 0
    if skip_ground_floor:
        archkit._add_face_quad(ab, origin, u, n, up, 0.0, width, z_bot, z_bot + fh, 0.0, wall_mat, uv_scale)

    for fi in range(start_fi, n_floors):
        zf0 = z_bot + fi * fh
        zf1 = zf0 + fh
        wz0 = zf0 + fh * 0.24
        wz1 = min(zf1 - 0.24, wz0 + fh * win_h_frac)
        dz0 = zf0 + 0.04
        dz1 = min(zf1 - 0.24, zf0 + 2.15)

        for ci in range(n_cols):
            cx0 = ci * col_w
            cx1 = cx0 + col_w
            ww = min(col_w - 0.52, max(0.95, col_w * win_w_frac))
            wx0 = cx0 + 0.5 * (col_w - ww)
            wx1 = wx0 + ww

            is_balc_bay = (fi >= 1) and (ci in balcony_cols)
            oz0 = dz0 if is_balc_bay else wz0
            oz1 = dz1 if is_balc_bay else wz1

            # Masonry piers flanking this bay + spandrel/lintel above & below the opening
            if wx0 > cx0 + 0.01:
                archkit._add_face_quad(ab, origin, u, n, up, cx0, wx0, zf0, zf1, 0.0, wall_mat, uv_scale)
            if cx1 > wx1 + 0.01:
                archkit._add_face_quad(ab, origin, u, n, up, wx1, cx1, zf0, zf1, 0.0, wall_mat, uv_scale)
            archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, zf0, oz0, 0.0, wall_mat, uv_scale)
            archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, oz1, zf1, 0.0, wall_mat, uv_scale)

            # 4 TRUE 3D REVEAL FACES (Laibung, depth = recess)
            # Left jamb (+u)
            ab.add_quad(
                origin + u * wx0 + up * oz0,
                origin + u * wx0 + up * oz0 - n * recess,
                origin + u * wx0 + up * oz1 - n * recess,
                origin + u * wx0 + up * oz1,
                [(0, 0), (0.3, 0), (0.3, 1), (0, 1)], reveal_mat,
            )
            # Right jamb (-u)
            ab.add_quad(
                origin + u * wx1 + up * oz0 - n * recess,
                origin + u * wx1 + up * oz0,
                origin + u * wx1 + up * oz1,
                origin + u * wx1 + up * oz1 - n * recess,
                [(0, 0), (0.3, 0), (0.3, 1), (0, 1)], reveal_mat,
            )
            # Top lintel soffit (-up)
            ab.add_quad(
                origin + u * wx0 + up * oz1 - n * recess,
                origin + u * wx1 + up * oz1 - n * recess,
                origin + u * wx1 + up * oz1,
                origin + u * wx0 + up * oz1,
                [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], reveal_mat,
            )
            if is_balc_bay:
                # Flush threshold stepping from balcony deck (zf0) into recessed French door (zf0 + 0.04)
                ab.add_quad(
                    origin + u * (wx0 - 0.02) + up * (zf0 + 0.012) + n * 0.02,
                    origin + u * (wx1 + 0.02) + up * (zf0 + 0.012) + n * 0.02,
                    origin + u * (wx1 + 0.02) + up * oz0 - n * recess,
                    origin + u * (wx0 - 0.02) + up * oz0 - n * recess,
                    [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], sill_mat,
                )
            else:
                # Bottom recessed sill shelf + protruding aluminum Fensterbank (+up)
                ab.add_quad(
                    origin + u * (wx0 - 0.04) + up * (wz0 - 0.03) + n * 0.07,
                    origin + u * (wx1 + 0.04) + up * (wz0 - 0.03) + n * 0.07,
                    origin + u * (wx1 + 0.04) + up * wz0 - n * recess,
                    origin + u * (wx0 - 0.04) + up * wz0 - n * recess,
                    [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], sill_mat,
                )

            if eff_tha7 is not None:
                if is_balc_bay:
                    v_key = "win_balcony"
                else:
                    v_key = twk.pick_tha7_variant(seed, fi, ci, width=ww, height=(oz1 - oz0), kind="residential")
                archkit._add_face_quad(
                    ab, origin, u, n, up, wx0, wx1, oz0, oz1, -recess + 0.018, eff_tha7,
                    uv_rect=twk.THA7_CELL_UVS[v_key],
                )
            else:
                fw = 0.085
                archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, oz0, oz1, -recess + 0.012, frame_mat, 1.0)
                archkit._add_face_quad(ab, origin, u, n, up, wx0 + fw, wx1 - fw, oz0 + fw, oz1 - fw, -recess + 0.030, glass_mat, 1.0)
                if ww >= 1.55 and fi <= 3:
                    xm = 0.5 * (wx0 + wx1)
                    archkit._add_face_quad(ab, origin, u, n, up, xm - 0.032, xm + 0.032, oz0 + fw, oz1 - fw, -recess + 0.046, frame_mat, 1.0)
                if (not is_balc_bay) and rng.random() < 0.28:
                    drop = rng.uniform(0.28, 0.52) * (oz1 - oz0)
                    archkit._add_face_quad(ab, origin, u, n, up, wx0 + fw, wx1 - fw, oz1 - drop, oz1 - fw, -recess + 0.048, blind_mat, 1.0)

            # Crisp 3D off-white PVC French balcony door frame & transom/mullions on balcony bays
            if is_balc_bay:
                df = 0.055
                d_in = -recess + 0.048
                xm = 0.5 * (wx0 + wx1)
                archkit._add_face_quad(ab, origin, u, n, up, wx0, wx0 + df, oz0, oz1, d_in, frame_mat, 1.0)
                archkit._add_face_quad(ab, origin, u, n, up, wx1 - df, wx1, oz0, oz1, d_in, frame_mat, 1.0)
                archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, oz1 - df, oz1, d_in, frame_mat, 1.0)
                archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, oz0, oz0 + df, d_in, frame_mat, 1.0)
                archkit._add_face_quad(ab, origin, u, n, up, xm - 0.04, xm + 0.04, oz0, oz1, d_in, frame_mat, 1.0)
                trans_z = min(oz1 - 0.22, oz0 + 1.82)
                if trans_z > oz0 + 0.40:
                    archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, trans_z - 0.035, trans_z + 0.035, d_in, frame_mat, 1.0)


def add_3d_pitched_hero_building_clean_balconies(
    ab, ts, wx, wz, length, depth, h_eave, h_ridge, yaw_deg,
    wall_mat, reveal_mat, roof_mat, plinth_mat, frame_mat=MAT_WHITE, glass_mat=MAT_DARKGLASS,
    n_floors=3, add_dormers=False, dormer_mat=MAT_ANTHRACITE, dormer_roof_mat=None,
    add_balconies=False, balc_parapet_mat=MAT_WHITE, balc_flower_mat=None,
    balcony_sides="+v", balcony_every=2,
    shop_front_side=None, shop_interior_mat=MAT_ANTHRACITE, shop_awning_mat=None,
    shop_sign_mat=None, shop_sign_uv=None, add_chimneys=True, add_skylights=False,
    z_skirt=-2.80, uv_scale=3.2, seed=42,
):
    """Full 3D hero pitched-roof German building with clean recessed French balcony doors
    (no projecting balconies ever pasted over high-sill windows!)."""
    c = ts.to_local(wx, wz)
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    v = Vector((-math.sin(ya), math.cos(ya), 0.0))
    up = Vector((0.0, 0.0, 1.0))
    z_skirt = min(float(z_skirt), -6.5)

    # Solid core plinth skirt from z_skirt to +0.55 m (watertight base on sloped terrain)
    ab.add_oriented_box(c + up * ((0.55 + z_skirt) * 0.5), Vector((length + 0.06, depth + 0.06, 0.55 - z_skirt)),
                        (0.0, 0.0, ya), plinth_mat)
    # Recessed dark interior core box (-0.28 m inset on all 4 sides) sealing any tiny reveal gaps!
    ab.add_oriented_box(c + up * ((h_eave + 0.45) * 0.5), Vector((max(1.0, length - 0.56), max(1.0, depth - 0.56), h_eave - 0.45)),
                        (0.0, 0.0, ya), reveal_mat)

    z_wall0 = 0.55
    n_cols_long = max(3, int(round(length / 4.4)))
    n_cols_end = max(2, int(round(depth / 5.0)))
    h_shop = min(3.75, (h_eave - z_wall0) / float(max(2, n_floors)) + 0.55)

    if not add_balconies:
        b_sides = set()
    elif isinstance(balcony_sides, str):
        b_sides = {balcony_sides}
    else:
        b_sides = set(balcony_sides)

    # 4 outer 3D recessed-window facades:
    sides = [
        ("+v", c + u * (length * 0.5) + v * (depth * 0.5), -u, length, n_cols_long),
        ("-v", c - u * (length * 0.5) - v * (depth * 0.5),  u, length, n_cols_long),
        ("+u", c + u * (length * 0.5) - v * (depth * 0.5),  v, depth,  n_cols_end),
        ("-u", c - u * (length * 0.5) + v * (depth * 0.5), -v, depth,  n_cols_end),
    ]
    for s_tag, orig_s, ud_s, w_s, nc_s in sides:
        has_shop = (shop_front_side == s_tag)
        bal_cols = list(range(0, nc_s, balcony_every)) if (s_tag in b_sides and n_floors >= 2) else []
        if has_shop:
            archkit.add_3d_shopfront_colonnade(
                ab, orig_s, ud_s, w_s, z_wall0, h_shop, max(2, int(w_s / 4.8)),
                wall_mat, glass_mat, shop_interior_mat, frame_mat=MAT_ANTHRACITE,
                awning_mat=shop_awning_mat, sign_mat=shop_sign_mat, sign_uv=shop_sign_uv,
            )
            _add_clean_balcony_window_facade(
                ab, orig_s, ud_s, w_s, z_wall0 + h_shop, h_eave, max(1, n_floors - 1), nc_s,
                wall_mat, reveal_mat, frame_mat, glass_mat, uv_scale=uv_scale, seed=seed + hash(s_tag) % 97,
                balcony_cols=bal_cols,
            )
        else:
            _add_clean_balcony_window_facade(
                ab, orig_s, ud_s, w_s, z_wall0, h_eave, n_floors, nc_s,
                wall_mat, reveal_mat, frame_mat, glass_mat, uv_scale=uv_scale, seed=seed + hash(s_tag) % 97,
                balcony_cols=bal_cols,
            )
        # 3D open-cavity balconies aligned flush at floor_z below recessed French balcony doors
        if s_tag in b_sides and n_floors >= 2:
            fh_b = (h_eave - (z_wall0 + h_shop if has_shop else z_wall0)) / float(max(1, n_floors - (1 if has_shop else 0)))
            zb0 = (z_wall0 + h_shop) if has_shop else (z_wall0 + fh_b)
            n_bf = n_floors - 1
            for bfi in range(n_bf):
                zb = zb0 + bfi * fh_b
                for ci in range(0, nc_s, balcony_every):
                    bx_u = (ci + 0.5) * (w_s / nc_s)
                    archkit.add_3d_open_balcony(
                        ab, orig_s + ud_s * bx_u, ud_s, min(3.1, (w_s / nc_s) * 0.86), 1.25, zb + c.z,
                        MAT_CONCRETE, balc_parapet_mat, MAT_GALV, side_wall_mat=balc_parapet_mat,
                        add_flowerbox=(balc_flower_mat is not None and (bfi + ci) % 2 == 0),
                        flower_mat=balc_flower_mat,
                    )

    # End gable triangles (+u and -u)
    hl, hd = length * 0.5, depth * 0.5
    ab.add_poly([c - u * hl + v * hd + up * h_eave, c - u * hl - v * hd + up * h_eave, c - u * hl + up * h_ridge],
                [(0, 0), (3, 0), (1.5, 2)], wall_mat)
    ab.add_poly([c + u * hl - v * hd + up * h_eave, c + u * hl + v * hd + up * h_eave, c + u * hl + up * h_ridge],
                [(0, 0), (3, 0), (1.5, 2)], wall_mat)

    # Overhanging (+0.58 m) pitched clay-tile roof slopes + dark underside soffit fascia + galvanized gutters & downspouts!
    ov_l = hl + 0.50
    ov_d = hd + 0.60
    z_ov = h_eave - 0.28
    p_fl = c - u * ov_l + v * ov_d + up * z_ov
    p_fr = c + u * ov_l + v * ov_d + up * z_ov
    p_bl = c - u * ov_l - v * ov_d + up * z_ov
    p_br = c + u * ov_l - v * ov_d + up * z_ov
    p_rl = c - u * ov_l + up * h_ridge
    p_rr = c + u * ov_l + up * h_ridge
    tu, tv = max(3.0, length / 3.0), max(2.5, depth / 3.0)
    ab.add_quad(p_fr, p_fl, p_rl, p_rr, [(0, 0), (tu, 0), (tu, tv), (0, tv)], roof_mat)
    ab.add_quad(p_bl, p_br, p_rr, p_rl, [(0, 0), (tu, 0), (tu, tv), (0, tv)], roof_mat)
    ab.add_quad(c - u * ov_l + v * hd + up * z_ov, c + u * ov_l + v * hd + up * z_ov, p_fr, p_fl, [(0, 0), (4, 0), (4, 1), (0, 1)], MAT_ANTHRACITE)
    ab.add_quad(p_bl, p_br, c + u * ov_l - v * hd + up * z_ov, c - u * ov_l - v * hd + up * z_ov, [(0, 0), (4, 0), (4, 1), (0, 1)], MAT_ANTHRACITE)
    ab.add_cyl(p_rl + up * 0.05, p_rr + up * 0.05, 0.10, 0.10, 5, roof_mat)
    ab.add_cyl(p_fl - up * 0.06, p_fr - up * 0.06, 0.075, 0.075, 6, MAT_GALV)
    ab.add_cyl(p_bl - up * 0.06, p_br - up * 0.06, 0.075, 0.075, 6, MAT_GALV)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            dp = c + u * (sx * (hl + 0.08)) + v * (sy * (hd + 0.08))
            ab.add_cyl(dp + up * (z_skirt - 3.5), dp + up * (z_ov - 0.04), 0.052, 0.052, 6, MAT_GALV)

    # 3D Gabled timber roof dormers (Gauben) & roof skylights (Dachflaechenfenster)
    if add_dormers:
        n_d = max(2, int(length / 6.2))
        d_rf = dormer_roof_mat if dormer_roof_mat is not None else roof_mat
        for di in range(n_d):
            uo = -length * 0.40 + (di + 0.5) / n_d * (length * 0.80)
            for sd in (1.0, -1.0):
                dc = c + u * uo + v * (sd * depth * 0.25) + up * (h_eave + (h_ridge - h_eave) * 0.42)
                ab.add_oriented_box(dc, Vector((2.05, 1.95, 1.50)), (0.0, 0.0, ya), dormer_mat)
                d_w, d_d, d_h = 1.22, 1.15, 0.58
                ab.add_quad(dc - u * d_w + v * d_d + up * 0.70, dc - u * d_w - v * d_d + up * 0.70,
                            dc - v * d_d + up * (0.70 + d_h), dc + v * d_d + up * (0.70 + d_h),
                            [(0, 0), (2, 0), (2, 1), (0, 1)], d_rf)
                ab.add_quad(dc + u * d_w - v * d_d + up * 0.70, dc + u * d_w + v * d_d + up * 0.70,
                            dc + v * d_d + up * (0.70 + d_h), dc - v * d_d + up * (0.70 + d_h),
                            [(0, 0), (2, 0), (2, 1), (0, 1)], d_rf)
                w_dir = (-u) if sd > 0 else u
                w_o = dc + v * (sd * 0.99) - up * 0.48 - w_dir * 0.68
                if archkit._DEFAULT_THA7_WIN_MAT is not None:
                    dv_key = twk.pick_tha7_variant(seed + 53, 4, di + (0 if sd > 0 else 7), width=1.36, height=0.96, kind="residential")
                    archkit._add_face_quad(ab, w_o, w_dir, v * sd, up, 0.0, 1.36, 0.0, 0.96, 0.025, archkit._DEFAULT_THA7_WIN_MAT,
                                           uv_rect=twk.THA7_CELL_UVS[dv_key])
                else:
                    archkit._add_face_quad(ab, w_o, w_dir, v * sd, up, 0.0, 1.36, 0.0, 0.96, 0.02, frame_mat, 1.0)
                    archkit._add_face_quad(ab, w_o, w_dir, v * sd, up, 0.08, 1.28, 0.08, 0.88, 0.04, glass_mat, 1.0)
    if add_skylights:
        n_sk = max(2, int(length / 8.0))
        slope_ang = math.atan2(h_ridge - h_eave, hd)
        for si in range(n_sk):
            uo = -length * 0.36 + (si + 0.5) / n_sk * (length * 0.72)
            sc = c + u * uo + v * (hd * 0.48) + up * (h_eave + (h_ridge - h_eave) * 0.52 + 0.08)
            ab.add_oriented_box(sc, Vector((1.15, 1.35, 0.08)), (slope_ang, 0.0, ya), MAT_ANTHRACITE)
            ab.add_oriented_box(sc + up * 0.03, Vector((0.98, 1.18, 0.06)), (slope_ang, 0.0, ya), glass_mat)
    if add_chimneys:
        n_ch = max(1, int(length / 10.5))
        for ci in range(n_ch):
            uo = -length * 0.36 + (ci + 0.5) / n_ch * (length * 0.72)
            ch_c = c + u * uo + v * 0.72 + up * (h_ridge + 0.55)
            ab.add_oriented_box(ch_c, Vector((0.72, 0.72, 1.55)), (0.0, 0.0, ya), MAT_BRICK)
            ab.add_oriented_box(ch_c + up * 0.80, Vector((0.86, 0.86, 0.10)), (0.0, 0.0, ya), MAT_ANTHRACITE)



def add_parking_garage_east(ab, ts, wx, wz, length, depth, yaw_deg, M):
    """Multi-storey open-deck public car park (OSM 202271618 building=parking multi-storey)
    replacing the generic 2-storey residential tower at (956.0, -70.5): split-level concrete
    decks, recessed dark parking aisles, perimeter columns & spandrel parapets, rooftop gravel
    deck, glazed corner stair core and blue 'P' entrance portal band."""
    c = ts.to_local(wx, wz)
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    v = Vector((-math.sin(ya), math.cos(ya), 0.0))
    up = Vector((0.0, 0.0, 1.0))
    L, D = float(length), float(depth)
    hl, hd = 0.5 * L, 0.5 * D
    conc = M["LightGrey"]
    dark = M["RevealAO"]
    grav = M["FlatGravel"]
    z_bot = -6.5
    deck_h = 3.05
    n_decks = 2
    h_top = n_decks * deck_h + 0.35

    def box(cen, sx, sz_along_u, sz_along_v, y0, y1, mat):
        ab.add_oriented_box(cen + up * (0.5 * (y0 + y1)),
                            Vector((sz_along_u, sz_along_v, y1 - y0)), (0.0, 0.0, ya), mat)

    # Foundation plinth + recessed dark ground-floor parking hall core
    box(c, 0, L + 0.22, D + 0.22, z_bot, 0.30, conc)
    box(c, 0, L - 2.6, D - 2.6, 0.30, deck_h - 0.30, dark)
    # Upper deck recessed dark parking aisle core
    box(c, 0, L - 2.9, D - 2.9, deck_h + 0.25, h_top - 0.35, dark)

    # Deck slabs (cantilevered 0.42m past column line) + perimeter parapet spandrel bands
    for k in range(1, n_decks + 1):
        zs = k * deck_h
        box(c, 0, L + 0.84, D + 0.84, zs - 0.42, zs, conc)
        for sgn in (-1.0, 1.0):
            box(c + u * (sgn * (hl + 0.21)), 0, 0.42, D + 0.84, zs, zs + 1.02, conc)
            box(c + v * (sgn * (hd + 0.21)), 0, L + 0.84, 0.42, zs, zs + 1.02, conc)
            box(c + u * (sgn * (hl + 0.21)) + up * 0.0, 0, 0.50, D + 0.92, zs + 1.02, zs + 1.12, MAT_ANTHRACITE)
            box(c + v * (sgn * (hd + 0.21)), 0, L + 0.92, 0.50, zs + 1.02, zs + 1.12, MAT_ANTHRACITE)
    # Rooftop gravel deck surface
    box(c, 0, L - 0.5, D - 0.5, h_top + 0.10, h_top + 0.18, grav)

    # Concrete column grid along both long sides (8 bays) + short ends
    n_bay = 7
    bay = L / float(n_bay)
    for i in range(n_bay + 1):
        xu = -hl + i * bay
        for sgn in (-1.0, 1.0):
            cv = c + u * xu + v * (sgn * (hd - 0.18))
            box(cv, 0, 0.46, 0.46, z_bot, h_top + 0.08, conc)
    for sgn in (-1.0, 1.0):
        cv = c + u * (sgn * (hl - 0.18))
        for j in (-1, 0, 1):
            box(cv + v * (j * (hd - 0.9)), 0, 0.46, 0.46, z_bot, h_top + 0.08, conc)

    # Glazed corner stair/office core (SE corner) + entrance portal & blue P sign band
    sc = c + u * (hl - 2.5) + v * (-hd + 2.2)
    box(sc, 0, 4.6, 4.1, z_bot, 7.30, M["WhiteStucco"])
    box(sc, 0, 4.9, 4.4, 7.30, 7.52, MAT_ANTHRACITE)
    box(sc + v * (-2.06), 0, 2.1, 0.10, 2.2, 6.1, M["BlueGlass"])
    box(sc + v * (-2.12), 0, 4.2, 0.08, 1.15, 1.30, MAT_ANTHRACITE)
    # Ground-floor entrance opening frame facing west (-v side)
    ec = c + u * (hl - 2.5) + v * (-hd - 0.12)
    box(ec, 0, 5.6, 0.22, 2.35, 2.95, MAT_ANTHRACITE)
    box(ec, 0, 5.6, 0.22, 0.0, 0.18, MAT_ANTHRACITE)
    # Blue public parking sign bands along west long facade parapet (both decks)
    for k in (0, 1):
        zs = k * deck_h + 0.52
        pv = c + v * (-hd - 0.44)
        for u0, uw, mat_b in ((-hl + 1.2, 10.5, M["BrightBlue"]), (-hl + 13.0, 10.5, MAT_WHITE), (-hl + 27.0, 7.0, M["BrightBlue"])):
            box(pv + u * (u0 + 0.5 * uw), 0, uw, 0.08, zs - 0.36, zs + 0.36, mat_b)
    # Roof-top HVAC / stair bulkhead
    box(c + u * (-hl + 6.0) + v * (hd - 4.0), 0, 6.5, 4.2, h_top + 0.18, h_top + 2.25, conc)
    box(c + u * (-hl + 6.0) + v * (hd - 4.0), 0, 6.9, 4.6, h_top + 2.25, h_top + 2.45, MAT_ANTHRACITE)
    # Galvanized corner downpipes
    for sgn_u in (-1.0, 1.0):
        for sgn_v in (-1.0, 1.0):
            dp = c + u * (sgn_u * (hl + 0.46)) + v * (sgn_v * (hd + 0.46))
            ab.add_cyl(dp + up * z_bot, dp + up * (n_decks * deck_h + 1.14), 0.065, 0.065, 6, MAT_GALV)
    # Sprinkler / ventilation galvanized roof louvres
    for iu in (-hl + 14.0, -hl + 22.0, -hl + 30.0):
        box(c + u * iu + v * (-hd + 4.2), 0, 2.6, 2.2, h_top + 0.18, h_top + 1.15, MAT_GALV)


def build_east_towers_v11(T):
    src_path = os.path.join(V300_DIR, "build_zob_v7_kirche_surroundings.py")
    lines = open(src_path, "r", encoding="utf-8").readlines()
    s_idx = next(i for i, l in enumerate(lines) if l.startswith("def build_v7_east_towers(T):"))
    e_idx = next(i for i in range(s_idx + 1, len(lines)) if lines[i].startswith("def main():"))
    fn_lines = lines[s_idx:e_idx]

    out_lines = []
    skip_tower_956 = False
    skip_until_seed = None
    for ln in fn_lines:
        if skip_until_seed is not None:
            if skip_until_seed in ln:
                skip_until_seed = None
            continue
        if skip_tower_956:
            skip_tower_956 = False
            if "seed=9216" in ln:
                continue
        # Remove road-overlapping rectangular parking patch & stripes over curved FSB Maximilian-Kolbe Parking loop
        if ("add_terrain_surface_patch(ab, ts, 806.0, -66.0, 864.0, -44.0" in ln
                or "add_parking_stripes_world(ab, ts, 810.0, -63.0," in ln
                or "add_parking_stripes_world(ab, ts, 810.0, -52.0," in ln
                or "add_terrain_surface_patch(ab, ts, 868.0, -108.0, 898.0, -56.0" in ln
                or "add_parking_stripes_world(ab, ts, 871.0, -104.0," in ln):
            continue
        # Trim northern courtyard paving & southern parking patches off live FSB access roads
        if "add_terrain_surface_patch(ab, ts, 896.0, -138.0, 948.0, -50.0" in ln:
            ln = ln.replace("896.0, -138.0, 948.0, -50.0", "896.0, -112.0, 946.0, -52.0")
        if "add_terrain_surface_patch(ab, ts, 846.0, 44.0, 932.0, 114.0" in ln:
            continue
        if "add_parking_stripes_world(ab, ts, 854.0, 48.0," in ln or "add_parking_stripes_world(ab, ts, 854.0, 58.0," in ln:
            continue
        if "add_terrain_surface_patch(ab, ts, 842.0, 14.0, 944.0, 24.0" in ln:
            continue
        # Move tower_916_-124 off north access road onto real OSM north & NE wings of U-block (0% asphalt!)
        if "add_3d_flat_hero_tower(ab, ts, 916.0, -124.0," in ln:
            out_lines.append('    add_3d_flat_hero_tower(ab, ts, 921.5, -104.5, 34.0, 12.2, 16.8, 0.0, M["WhiteStucco"], M["RevealAO"], M["FlatGravel"], M["TealBalc"], MAT_CONCRETE,\n')
            out_lines.append('                           frame_mat=MAT_WHITE, glass_mat=MAT_DARKGLASS, n_floors=5, balcony_mat=M["TealBalc"], balcony_sides=("+v", "-v"),\n')
            out_lines.append('                           balcony_flower_mat=M["FlowerMix"], balcony_every=2, add_penthouse=True, add_entrance_canopy=True, seed=9210)\n')
            out_lines.append('    add_3d_flat_hero_tower(ab, ts, 939.0, -123.5, 24.0, 10.2, 16.8, 90.0, M["WhiteStucco"], M["RevealAO"], M["FlatGravel"], M["TealBalc"], MAT_CONCRETE,\n')
            out_lines.append('                           frame_mat=MAT_WHITE, glass_mat=MAT_DARKGLASS, n_floors=5, balcony_mat=M["TealBalc"], balcony_sides=("+v", "-v"),\n')
            out_lines.append('                           balcony_flower_mat=M["FlowerMix"], balcony_every=2, add_penthouse=False, add_entrance_canopy=False, seed=9213)\n')
            skip_until_seed = "seed=9210"
            continue
        if "add_3d_flat_hero_tower(ab, ts, 956.0, -70.5," in ln:
            out_lines.append('    add_parking_garage_east(ab, ts, 956.0, -70.5, 36.0, 16.8, 88.0, M)\n')
            skip_tower_956 = True
            continue
        # Align Shell shop onto OSM cx=976.3 away from Kirchbaunaer carriageway
        if "c10 = ts.to_local(982.0, -189.0)" in ln:
            ln = ln.replace("982.0, -189.0", "977.0, -189.0")
        # Trim duerer_816_38 and garages off live FSB road asphalt (fix flipped garage yaws to match OSM!)
        if "add_3d_pitched_hero_building(ab, ts, 816.5, 38.0, 42.0, 13.4," in ln:
            ln = ln.replace("816.5, 38.0, 42.0, 13.4,", "815.5, 37.5, 38.0, 12.4,")
        if "add_garage_row_world(ab, ts, 782.5, 47.5, 25.0, 6.4," in ln:
            ln = ln.replace("782.5, 47.5, 25.0, 6.4,", "782.2, 47.5, 24.5, 5.6,")
        if "add_garage_row_world(ab, ts, 885.5, 73.0, 21.0, 6.8, -12.0," in ln:
            ln = ln.replace("885.5, 73.0, 21.0, 6.8, -12.0,", "885.5, 73.2, 20.0, 6.0, 14.0,")
        if "add_garage_row_world(ab, ts, 890.0, 86.5, 18.0, 6.8, -18.0," in ln:
            ln = ln.replace("890.0, 86.5, 18.0, 6.8, -18.0,", "890.0, 86.4, 17.5, 6.0, 18.7,")
        if "add_garage_row_world(ab, ts, 846.5, 91.5, 17.0, 6.2," in ln:
            ln = ln.replace("846.5, 91.5, 17.0, 6.2,", "846.7, 91.5, 16.5, 5.6,")
        if "add_garage_row_world(ab, ts, 862.0, 109.5, 18.0, 6.4,  6.0," in ln:
            ln = ln.replace("862.0, 109.5, 18.0, 6.4,  6.0,", "861.5, 109.7, 17.5, 5.8, -8.4,")
        if "add_garage_row_world(ab, ts, 1020.0, -89.0, 26.0, 6.8," in ln:
            ln = ln.replace("1020.0, -89.0, 26.0, 6.8,", "1020.0, -89.5, 25.0, 6.0,")
        # Fix east_1034_1 off Kirchbaunaer road onto exact OSM L-building wings (0% road hit!)
        if "add_3d_pitched_hero_building(ab, ts, 1034.0, 1.0, 38.0, 14.5," in ln:
            out_lines.append('    add_3d_pitched_hero_building(ab, ts, 1040.0, 2.0, 32.0, 13.5, 9.6, 13.4, 13.5, M["SoftOchre"], M["RevealAO"], M["TerraRoof"], MAT_CONCRETE,\n')
            out_lines.append('                                 n_floors=3, add_balconies=True, balc_parapet_mat=MAT_WHITE, add_chimneys=True, seed=9244)\n')
            out_lines.append('    add_3d_pitched_hero_building(ab, ts, 1028.0, 2.0, 34.0, 12.5, 9.6, 13.4, 103.5, M["SoftOchre"], M["RevealAO"], M["TerraRoof"], MAT_CONCRETE,\n')
            out_lines.append('                                 n_floors=3, add_balconies=False, add_chimneys=True, seed=9245)\n')
            skip_until_seed = "seed=9244"
            continue
        # Trim road-crossing hedges off live asphalt
        if "add_sculpted_3d_hedge(ab, ts, 806.0, -43.2, 864.0, -43.2," in ln:
            out_lines.append('    add_organic_formhecke_world(ab, ts, 806.0, -43.2, 840.0, -43.2, M["HedgeDark"], M["HedgeLit"], h=1.20, w=0.78, seed=9251, card_sz=1.10)\n')
            continue
        if "add_sculpted_3d_hedge(ab, ts, 848.0, 14.0, 938.0, 14.0," in ln:
            out_lines.append('    add_organic_formhecke_world(ab, ts, 848.0, 14.0, 868.0, 14.0, M["HedgeDark"], M["HedgeLit"], h=1.15, w=0.75, seed=9252, card_sz=1.10)\n')
            out_lines.append('    add_organic_formhecke_world(ab, ts, 918.0, 14.0, 938.0, 14.0, M["HedgeDark"], M["HedgeLit"], h=1.15, w=0.75, seed=9254, card_sz=1.10)\n')
            continue
        if ln.startswith("def build_v7_east_towers(T):"):
            out_lines.append("def build_east_towers_v11_exec(T):\n")
            continue
        if 'mats, M = _make_v7_sector_mats("ET7", T)' in ln:
            out_lines.append('    mats, M = _make_ultra_sector_mats("ET11", T, max_dim=256)\n')
            continue
        if '("Asphalt",    make_packed_img_mat(' in ln:
            out_lines.append('        ("Asphalt",    upk.make_polyhaven_pbr_mat("ET11_AsphaltPH", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", tint=(0.90, 0.91, 0.94), roughness=0.86, normal_strength=0.68, max_dim=256)),\n')
            continue
        if '("HPave",      make_packed_img_mat(' in ln:
            out_lines.append('        ("HPave",      upk.make_polyhaven_pbr_mat("ET11_HPavePH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", tint=(0.86, 0.87, 0.89), roughness=0.84, normal_strength=0.72, max_dim=256)),\n')
            continue
        if '("ShellYel",' in ln:
            out_lines.append(ln)
            out_lines.append('        ("THA7",       twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24))),\n')
            out_lines.append('        ("Spandrel",   twk.make_spandrel_material("SpandrelPanelDE", color=(0.08, 0.09, 0.11), roughness=0.48, metallic=0.12)),\n')
            continue
        if "ab = ArchBuilder()" in ln:
            out_lines.append('    archkit.set_default_tha7_materials(M["THA7"], M["Spandrel"])\n')
            out_lines.append('    activate_ultra_3d_window_style(M["WinOffWhite"], M["StoneSill"], M["RedBrick"], M["BrickLintel"])\n')
            out_lines.append(ln)
            continue
        if "add_sculpted_3d_hedge(" in ln:
            ln = ln.replace("add_sculpted_3d_hedge(", "add_organic_formhecke_world(").replace(")", ", card_sz=1.10)")
        if "add_balconies=True" in ln and any(s in ln for s in ("seed=9221", "seed=9222", "seed=9223")):
            # Duererstrasse north/west tram-facing facades have clean apartment windows (per LoD2 & Satellite refs):
            # move balconies to the sunny garden/courtyard (-v) side!
            ln = ln.replace("add_balconies=True,", 'add_balconies=True, balcony_sides=("-v",),')
        if "return export_v7_glb(" in ln:
            out_lines.append('    activate_ultra_3d_window_style(None, None, None, None)\n')
            out_lines.append('    archkit.set_default_tha7_materials(None, None)\n')
            out_lines.append('    return _export_compacted_glb(ab, mats, "ZOB_Sector_East_Towers_v11", "zob_sector_east_towers", max_mib=3.36, max_opaque=192, jpeg_q=68)\n')
            continue
        out_lines.append(ln)

    ns = dict(ks.__dict__)
    ns["upk"] = upk
    ns["twk"] = twk
    ns["archkit"] = archkit
    ns["add_3d_pitched_hero_building"] = add_3d_pitched_hero_building_clean_balconies
    ns["add_3d_flat_hero_tower"] = add_3d_flat_hero_tower
    ns["add_parking_garage_east"] = add_parking_garage_east
    ns["add_3d_shopfront_colonnade"] = s11.add_3d_shopfront_colonnade
    ns["_make_ultra_sector_mats"] = s11._make_ultra_sector_mats
    ns["activate_ultra_3d_window_style"] = s11.activate_ultra_3d_window_style
    ns["add_organic_formhecke_world"] = s11.add_organic_formhecke_world
    ns["add_modern_streetlamp"] = add_modern_streetlamp
    ns["_export_compacted_glb"] = s11._export_compacted_glb
    exec("".join(out_lines), ns)
    return ns["build_east_towers_v11_exec"](T)


def build_north_carl_bantzer_v11(T):
    """Rebuilds zob_sector_north_carl_bantzer.glb cleanly with ZERO baked 3D trees,
    Poly Haven PBR materials, THA7WindowAtlasDE windows & organic alpha-MASK trimmed hedges!"""
    clear_scene()
    ts = TerrainSampler400(645.0, 20.0)
    mats, M = s11._make_ultra_sector_mats("NC11", T, max_dim=256)
    extra = [
        ("DiagFence", make_packed_img_mat("NC11_DiagFence", T["woodfence"], roughness=0.86, spec=0.14)),
        ("HPave",     upk.make_polyhaven_pbr_mat("NC11_HPavePH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", tint=(0.86, 0.87, 0.89), roughness=0.84, normal_strength=0.72, max_dim=256)),
        ("Asphalt",   upk.make_polyhaven_pbr_mat("NC11_AsphaltPH", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", tint=(0.90, 0.91, 0.94), roughness=0.86, normal_strength=0.68, max_dim=256)),
        ("KerbStone", upk.make_polyhaven_pbr_mat("NC11_KerbPH", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", tint=(0.84, 0.85, 0.87), roughness=0.80, normal_strength=0.68, max_dim=256)),
        ("SoilDark",  upk.make_polyhaven_pbr_mat("NC11_SoilDarkPH", "park_dirt_diff.jpg", "park_dirt_nor.jpg", tint=(0.56, 0.48, 0.40), roughness=0.95, normal_strength=0.70, max_dim=256)),
        ("THA7",      twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24))),
        ("Spandrel",  twk.make_spandrel_material("SpandrelPanelDE", color=(0.08, 0.09, 0.11), roughness=0.48, metallic=0.12)),
    ]
    eidx = extend_palette_with_custom(mats, [m for _, m in extra])
    for (k, _), i in zip(extra, eidx):
        M[k] = i

    archkit.set_default_tha7_materials(M["THA7"], M["Spandrel"])
    s11.activate_ultra_3d_window_style(M["WinOffWhite"], M["StoneSill"], M["RedBrick"], M["BrickLintel"])
    ab = ArchBuilder()

    # 1. EAM Brunnen 7-story modernist tower (B14) + B5/B6/B15 + courtyard planters (0 baked trees!)
    add_terrain_surface_patch(ab, ts, 656.0, -198.0, 706.0, -122.0, M["HPave"], uv_tile=2.4, step=4.0, z_lift=0.04, skirt=-0.35, border_kerb_mat=M["KerbStone"])
    add_3d_flat_hero_tower(
        ab, ts, 678.0, -147.0, 38.0, 18.0, 25.0, 92.0,
        M["WhiteStucco"], M["RevealAO"], M["FlatGravel"], MAT_ANTHRACITE, MAT_CONCRETE,
        frame_mat=MAT_ANTHRACITE, glass_mat=M["THA7"], n_floors=7,
        floor_band_mat=MAT_WHITE, add_penthouse=True, add_entrance_canopy=True, seed=6310,
    )
    add_3d_flat_hero_tower(
        ab, ts, 676.0, -178.0, 26.0, 16.5, 17.8, 92.0,
        M["WhiteStucco"], M["RevealAO"], M["FlatGravel"], MAT_ANTHRACITE, MAT_CONCRETE,
        frame_mat=MAT_ANTHRACITE, glass_mat=M["THA7"], n_floors=5,
        floor_band_mat=MAT_WHITE, add_penthouse=False, add_entrance_canopy=False, seed=6311,
    )
    s11.add_organic_planter_world(ab, ts, 696.0, -146.0, 4.2, 4.2, M["KerbStone"], M["SoilDark"], M["HedgeDark"], M["HedgeLit"], seed=6312)
    s11.add_organic_planter_world(ab, ts, 696.0, -172.0, 4.2, 4.2, M["KerbStone"], M["SoilDark"], M["HedgeDark"], M["HedgeLit"], seed=6313)
    c_b5 = ts.to_local(686.0, -220.0)
    ab.add_box((c_b5.x - 19.0, c_b5.y - 14.0, c_b5.z - 2.6), (c_b5.x + 19.0, c_b5.y + 14.0, c_b5.z + 3.2), MAT_CONCRETE, skip_faces=("bottom",))
    ab.add_box((c_b5.x - 19.2, c_b5.y - 14.2, c_b5.z + 3.2), (c_b5.x + 19.2, c_b5.y + 14.2, c_b5.z + 3.55), MAT_ANTHRACITE)
    add_garage_row_world(ab, ts, 610.0, -233.0, 19.0, 7.5, 0.0, M["WarmCream"], MAT_WHITE, n_bays=6)
    c_b15 = ts.to_local(638.5, -168.5)
    ab.add_box((c_b15.x - 4.2, c_b15.y - 2.6, c_b15.z - 1.8), (c_b15.x + 4.2, c_b15.y + 2.6, c_b15.z + 3.1), M["WarmCream"], skip_faces=("bottom",))
    ab.add_box((c_b15.x - 4.4, c_b15.y - 2.8, c_b15.z + 3.1), (c_b15.x + 4.4, c_b15.y + 2.8, c_b15.z + 3.4), MAT_ANTHRACITE)

    # 2. Carl-Bantzer-Strasse & Gustav-Heinemann-Allee terraced rowhouses & residential blocks
    add_terrain_surface_patch(ab, ts, 594.0, 16.0, 608.0, 110.0, M["HPave"], uv_tile=2.0, step=4.0, z_lift=0.04, skirt=-0.35, border_kerb_mat=M["KerbStone"])
    add_parking_stripes_world(ab, ts, 596.0, 20.0, 605.0, 60.0, horizontal=True, pitch=2.65)
    add_terrain_surface_patch(ab, ts, 600.0, 68.0, 646.0, 118.0, M["HPave"], uv_tile=2.2, step=4.0, z_lift=0.04, skirt=-0.35, border_kerb_mat=M["KerbStone"])
    add_terrain_surface_patch(ab, ts, 712.0, 74.0, 766.0, 108.0, M["HPave"], uv_tile=2.2, step=4.0, z_lift=0.04, skirt=-0.35, border_kerb_mat=M["KerbStone"])

    ks.add_v7_terraced_rowhouses(ab, ts, 585.0, 38.5, 45.0, 13.0, 6, 6.4, 10.6, 90.0, M["WarmCream"], M["RevealAO"], M["TerraRoof"], M["TimberBrown"], M["DarkRoof"], add_porches=True, seed=6320)
    ks.add_v7_terraced_rowhouses(ab, ts, 586.5, 90.0, 36.5, 12.8, 5, 6.6, 11.0, 90.0, M["WhiteStucco"], M["RevealAO"], M["DarkRoof"], M["TimberBrown"], M["DarkRoof"], add_porches=True, seed=6321)
    ks.add_v7_terraced_rowhouses(ab, ts, 613.5, 74.0, 24.0, 11.5, 3, 6.8, 11.2, 16.0, M["WarmCream"], M["RevealAO"], M["TerraRoof"], M["TimberBrown"], M["DarkRoof"], add_porches=True, seed=6322)
    add_garage_row_world(ab, ts, 618.0, 91.0, 24.0, 6.4, 46.0, M["WarmCream"], MAT_WHITE, n_bays=8)
    add_3d_pitched_hero_building(ab, ts, 636.5, 98.0, 46.0, 12.8, 12.8, 17.6, 44.0, M["WarmCream"], M["RevealAO"], M["DarkRoof"], MAT_CONCRETE, n_floors=4,
                                 add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["DarkRoof"],
                                 add_balconies=True, balc_parapet_mat=MAT_WHITE, balc_flower_mat=M["FlowerMix"], add_chimneys=True, seed=6325)
    add_3d_pitched_hero_building(ab, ts, 682.0, 74.0, 30.0, 12.6, 12.2, 16.8, 56.0, M["WarmCream"], M["RevealAO"], M["TerraRoof"], MAT_CONCRETE, n_floors=4,
                                 add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["DarkRoof"],
                                 add_balconies=True, balc_parapet_mat=MAT_WHITE, balc_flower_mat=M["FlowerMix"], add_chimneys=True, seed=6326)
    add_3d_pitched_hero_building(ab, ts, 668.0, 102.0, 30.0, 12.4, 12.0, 16.5, 40.0, M["RedBrick"], M["BrickAO"], M["TerraRoof"], MAT_CONCRETE, n_floors=4,
                                 add_balconies=True, balc_parapet_mat=MAT_WHITE, add_chimneys=True, seed=6327)
    ks.add_v7_terraced_rowhouses(ab, ts, 652.0, 134.0, 30.0, 12.0, 4, 6.4, 10.6, 36.0, M["WarmCream"], M["RevealAO"], M["TerraRoof"], M["TimberBrown"], M["DarkRoof"], add_porches=True, seed=6328)
    add_3d_pitched_hero_building(ab, ts, 742.0, 88.5, 40.0, 14.5, 5.4, 8.6, -8.0, M["WarmCream"], M["RevealAO"], M["TerraRoof"], MAT_CONCRETE, n_floors=2,
                                 add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["DarkRoof"], add_skylights=True, seed=6330)
    add_3d_pitched_hero_building(ab, ts, 728.0, 130.0, 30.0, 13.0, 5.6, 8.8, 88.0, M["SoftOchre"], M["RevealAO"], M["DarkRoof"], MAT_CONCRETE, n_floors=2, add_chimneys=True, seed=6331)
    add_garage_row_world(ab, ts, 664.0, 143.0, 22.0, 6.6, 4.0, M["WarmCream"], MAT_WHITE, n_bays=7)

    # 3. Diagonal wood privacy fences, multi-layer ORGANIC ALPHA-MASK hedges & streetlamps (ZERO baked trees!)
    add_wood_privacy_fence_world(ab, ts, 575.0, 14.2, 595.5, 14.2, M["DiagFence"], M["TimberBrown"], h=1.84)
    add_wood_privacy_fence_world(ab, ts, 595.8, 14.2, 595.8, 63.0, M["DiagFence"], M["TimberBrown"], h=1.80)
    add_wood_privacy_fence_world(ab, ts, 577.0, 70.0, 595.5, 70.0, M["DiagFence"], M["TimberBrown"], h=1.78)
    add_wood_privacy_fence_world(ab, ts, 596.0, 70.0, 596.0, 110.0, M["DiagFence"], M["TimberBrown"], h=1.78)
    s11.add_organic_formhecke_world(ab, ts, 575.5, 15.0, 595.0, 15.0, M["HedgeDark"], M["HedgeLit"], h=1.40, w=0.80, seed=6340, card_sz=0.82)
    s11.add_organic_formhecke_world(ab, ts, 718.0, 75.0, 764.0, 75.0, M["HedgeDark"], M["HedgeLit"], h=1.32, w=0.76, seed=6341, card_sz=0.82)
    s11.add_organic_formhecke_world(ab, ts, 692.0, 96.0, 718.0, 118.0, M["HedgeDark"], M["HedgeLit"], h=1.32, w=0.80, seed=6342, card_sz=0.82)

    for lx, lz, lyaw in [
        (600.0, 24.0, 180.0), (600.0, 52.0, 180.0), (600.0, 82.0, 180.0),
        (648.0, 78.0, 45.0), (696.0, 96.0, 0.0), (740.0, 74.0, 90.0),
        (696.0, -134.0, 180.0), (696.0, -162.0, 180.0),
    ]:
        add_modern_streetlamp(ab, ts, lx, lz, M["LampLED"], height=5.8, twin=False, yaw_deg=lyaw)

    s11.activate_ultra_3d_window_style(None, None, None, None)
    archkit.set_default_tha7_materials(None, None)
    return s11._export_compacted_glb(ab, mats, "ZOB_Sector_North_Carl_Bantzer_v11", "zob_sector_north_carl_bantzer", max_mib=3.36, max_opaque=256, jpeg_q=72)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set()
    if "--all" in argv:
        only = {"east", "north"}
    for i, tok in enumerate(argv):
        if tok == "--only" and i + 1 < len(argv):
            only = {x.strip().lower() for x in argv[i + 1].split(",") if x.strip()}
    if not only:
        # Default keeps zob_sector_north_carl_bantzer.glb untouched; pass --all or --only north to rebuild north too.
        only = {"east"}
    T = ks._v7_tex_paths()
    print("=== BUILDING Z5 ULTRA-FIDELITY EAST TOWERS & NORTH CARL-BANTZER ===")
    if "east" in only:
        build_east_towers_v11(T)
    if "north" in only:
        build_north_carl_bantzer_v11(T)


if __name__ == "__main__":
    main()
