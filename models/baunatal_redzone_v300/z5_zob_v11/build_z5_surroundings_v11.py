#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY) - Surrounding Buildings & Plaza Hedges.
Forensic 1:1 upgrades matching compare_03, compare_04, compare_05, and Wikimedia references:
  1. zob_carl_bantzer_south.glb:
     - 4-story pale-yellow gabled apartment (wx=729.6): subtle horizontal eave stringcourse
       cornice, central vertical stairwell strip w/ 4 stacked 3-part white-framed stairwell
       windows (crisp 3D white PVC outer frames + 2 vertical mullions: narrow-wide-narrow)
       alternating w/ muted olive-green / moss-khaki SpandrelPanelDE spandrels (linear
       (0.16, 0.17, 0.085), strictly 0 emission), and small narrow single-pane white-framed
       flanking windows (~0.86 x 1.15 m) positioned symmetrically on left & right fields.
     - 2.5-story dark red-brick gabled house (wx=716.9): clean deep red-brown NF Klinker brick
       (z5_nf_dark_red_klinker.jpg, zero black polka-dot speckles) + dark anthracite/black tile
       roof & 3D verge boards (Ortgang); North Gable features two tiny dark square attic vents
       (0.32 x 0.32 m) in the peak, corbelled/stepped dark brick blind-arch & diamond relief,
       two stacked bright-white-framed 2-leaf casement windows w/ upper transom bars near the
       RIGHT (West, x0) edge, and tall segmental-arched recessed brick window bay on 1.OG + EG
       window on the LEFT/CENTER (East, toward x1).
  2. zob_sector_marktplatz_civic.glb:
     - Removes bright white south-side cafe parasols facing the tracks and tones south-facing
       Hirschhausen apartment plaster, balconies & shutter trim to muted natural warm grey so
       nothing glares behind the park trees in compare_04.
  3. baunatal_kirche_christus_erloeser.glb:
     - Weathered dark red-brown clay roof tiles (tint=(0.50, 0.34, 0.28)), dark red-brown brick
       lower parish walls w/ dark-framed subtle windows facing Kundenzentrum (zero bright grey
       stucco box or glowing white frames), and steep dark red-brown pyramid/hipped west chapel
       roof peak w/ slim finial spire visible just right of the (H) arch in compare_04.

Strictly 0 Cyrillic anywhere in code, comments, object names, or material names.
"""

import math
import os
import sys
import types
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
SHARED_DIR = os.path.join(BLEND_ROOT, "models", "shared")
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
TEX_Z5 = os.path.join(BASE_DIR, "textures")
TEX_V10 = os.path.join(ZOB_V7_DIR, "textures_v10")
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
import z5_hedge_utils as z5h
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import zob_v6_archkit as archkit
import build_zob_v7_kirche_surroundings as ks

_orig_ks_terraced_rowhouses = ks.add_v7_terraced_rowhouses


def _grounded_v7_terraced_rowhouses(ab, ts, wx, wz, length, depth, n_units, h_eave, h_ridge, yaw_deg, *args, **kwargs):
    """Calls original terraced rowhouses and extends every downspout with a hidden buried grounding rod."""
    res = _orig_ks_terraced_rowhouses(ab, ts, wx, wz, length, depth, n_units, h_eave, h_ridge, yaw_deg, *args, **kwargs)
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    v = Vector((-math.sin(ya), math.cos(ya), 0.0))
    unit_l = length / float(n_units)
    z_ov = h_eave - 0.24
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


ks.add_v7_terraced_rowhouses = _grounded_v7_terraced_rowhouses

_orig_upk_add_gutter_downspout = upk.add_gutter_and_downspout


def _grounded_add_gutter_downspout(bm, uv_layer, p0_xy, p1_xy, z_eave, z_ground, mat_idx, downspout_end=1):
    """Extends gutter downspouts deep below local terrain so no downpipe floats on FSB slopes."""
    return _orig_upk_add_gutter_downspout(
        bm, uv_layer, p0_xy, p1_xy, z_eave, min(float(z_ground), -5.0), mat_idx, downspout_end=downspout_end
    )


upk.add_gutter_and_downspout = _grounded_add_gutter_downspout
from build_baunatal_buildings import (
    ArchBuilder,
    clear_scene,
    create_material_palette,
    make_solid_mat,
    MAT_BRICK,
    MAT_CONCRETE,
    MAT_ANTHRACITE,
    MAT_WHITE,
    MAT_DARKGLASS,
    MAT_GALV,
)
from build_baunatal_stadtmitte_zob import extend_palette_with_custom, make_packed_img_mat
from zob_v6_archkit import (
    TerrainSampler400,
    add_3d_pitched_hero_building as _orig_add_3d_pitched_hero_building,
    add_3d_flat_hero_tower as _orig_add_3d_flat_hero_tower,
    add_3d_shopfront_colonnade as _orig_add_3d_shopfront_colonnade,
    add_modern_streetlamp as _orig_add_modern_streetlamp,
    add_terrain_surface_patch,
    add_cafe_umbrella_set,
    add_wood_privacy_fence_world,
)


def add_3d_pitched_hero_building(ab, ts, *args, **kwargs):
    """Wrapper extending house plinth skirts & downspouts below sloped terrain and anchoring
    open balconies to building-local terrain offset (fixes sunken/high balcony flowerboxes)."""
    kwargs["z_skirt"] = min(float(kwargs.get("z_skirt", -2.8)), -6.5)
    z_sk_val = float(kwargs["z_skirt"])
    _orig_balc = archkit.add_3d_open_balcony
    def _balc_on_slope(ab_i, cow, ud, w_b, d_b, zf, *a, **kw):
        return _orig_balc(ab_i, cow, ud, w_b, d_b, float(zf) + float(cow.z), *a, **kw)
    archkit.add_3d_open_balcony = _balc_on_slope
    try:
        res = _orig_add_3d_pitched_hero_building(ab, ts, *args, **kwargs)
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


def add_modern_streetlamp(ab, ts, wx, wz, lamp_led_mat, height=6.4, twin=False, yaw_deg=0.0):
    """Modern streetlamp with hidden buried underground footing skirt."""
    res = _orig_add_modern_streetlamp(ab, ts, wx, wz, lamp_led_mat, height=height, twin=twin, yaw_deg=yaw_deg)
    c = ts.to_local(wx, wz, 0.02)
    ab.add_cyl(c - Vector((0, 0, 2.20)), c - Vector((0, 0, 0.15)), 0.085, 0.085, 6, MAT_GALV)
    return res


def add_3d_flat_hero_tower(ab, ts, *args, **kwargs):
    """Wrapper extending flat-tower plinth skirts and grounding entrance door thresholds and steps."""
    kwargs["z_skirt"] = min(float(kwargs.get("z_skirt", -2.8)), -6.5)
    _orig_balc = archkit.add_3d_open_balcony
    def _balc_on_slope(ab_i, cow, ud, w_b, d_b, zf, *a, **kw):
        return _orig_balc(ab_i, cow, ud, w_b, d_b, float(zf) + float(cow.z), *a, **kw)
    archkit.add_3d_open_balcony = _balc_on_slope
    try:
        res = _orig_add_3d_flat_hero_tower(ab, ts, *args, **kwargs)
    finally:
        archkit.add_3d_open_balcony = _orig_balc
    if kwargs.get("add_entrance_canopy", True) and len(args) >= 6:
        wx, wz, depth, yaw_deg = args[0], args[1], args[3], args[5]
        c = ts.to_local(wx, wz)
        ya = math.radians(yaw_deg)
        v = Vector((-math.sin(ya), math.cos(ya), 0.0))
        ec = c + v * (depth * 0.5)
        # Threshold box shares exact top corner ring with entrance door box (z 0.195) and reaches deep below grade.
        ab.add_oriented_box(ec + v * 0.06 + Vector((0, 0, (0.195 - 3.60) * 0.5)),
                            Vector((2.60, 0.14, 0.195 + 3.60)), (0.0, 0.0, ya), MAT_ANTHRACITE)
        # Concrete step support shares exact top corner ring with step slab bottom (z = 0.0) and reaches deep below grade.
        ab.add_oriented_box(ec + v * 0.80 + Vector((0, 0, -1.80)),
                            Vector((3.60, 1.65, 3.60)), (0.0, 0.0, ya), MAT_CONCRETE)
    return res


def add_3d_shopfront_colonnade(ab, origin, u_dir, width, z0, h_shop, n_bays, pier_mat, glass_mat, interior_mat, frame_mat=MAT_ANTHRACITE, awning_mat=None, sign_mat=None, sign_uv=None, recess=0.68):
    """Grounded arcade colonnade: piers and storefront mullions buried 0.70 m below ground."""
    u, n, up = archkit._wall_frame(u_dir)
    yaw = math.atan2(u.y, u.x)
    bay_w = width / float(max(1, n_bays))
    ab.add_oriented_box(origin + u * (width * 0.5) - n * (recess * 0.45) + up * (z0 + h_shop - 0.36),
                        Vector((width + 0.08, recess + 0.16, 0.72)), (0.0, 0.0, yaw), pier_mat)
    archkit._add_face_quad(ab, origin, u, n, up, 0.08, width - 0.08, z0, z0 + h_shop - 0.72, -recess, interior_mat, 2.0)
    archkit._add_face_quad(ab, origin, u, n, up, 0.08, width - 0.08, z0 + 0.35, z0 + h_shop - 0.76, -recess + 0.16, glass_mat, 2.0)
    ab.add_quad(
        origin + up * (z0 + h_shop - 0.72) - n * recess,
        origin + u * width + up * (z0 + h_shop - 0.72) - n * recess,
        origin + u * width + up * (z0 + h_shop - 0.72),
        origin + up * (z0 + h_shop - 0.72),
        [(0, 0), (n_bays, 0), (n_bays, 1), (0, 1)], pier_mat,
    )
    for bi in range(n_bays + 1):
        px = bi * bay_w
        pier_h = (h_shop - 0.72) + 2.60
        pier_zc = (z0 - 2.60) + 0.5 * pier_h
        ab.add_oriented_box(origin + u * px - n * (recess * 0.35) + up * pier_zc,
                            Vector((0.46, recess * 0.76, pier_h)), (0.0, 0.0, yaw), pier_mat)
        if bi < n_bays:
            ab.add_oriented_box(origin + u * (px + bay_w * 0.5) - n * (recess - 0.18) + up * (z0 + 0.18),
                                Vector((bay_w - 0.44, 0.10, 0.36)), (0.0, 0.0, yaw), frame_mat)
            for mf in (0.33, 0.67):
                mul_h = (h_shop - 0.74) + 2.60
                mul_zc = (z0 - 2.60) + 0.5 * mul_h
                ab.add_oriented_box(origin + u * (px + bay_w * mf) - n * (recess - 0.20) + up * mul_zc,
                                    Vector((0.08, 0.10, mul_h)), (0.0, 0.0, yaw), frame_mat)
            if awning_mat is not None and (bi % 2 == 0 or n_bays <= 3):
                a0 = origin + u * (px + 0.28) + up * (z0 + h_shop - 0.74) + n * 0.04
                a1 = origin + u * (px + bay_w - 0.28) + up * (z0 + h_shop - 0.74) + n * 0.04
                a2 = a1 + n * 1.35 - up * 0.42
                a3 = a0 + n * 1.35 - up * 0.42
                ab.add_quad(a3, a2, a1, a0, [(0, 0), (2, 0), (2, 1), (0, 1)], awning_mat)
                ab.add_quad(a3 - up * 0.20, a2 - up * 0.20, a2, a3, [(0, 0), (2, 0), (2, 0.25), (0, 0.25)], awning_mat)
    if sign_mat is not None and sign_uv is not None:
        sw = min(width * 0.65, 9.5)
        sx0 = 0.5 * (width - sw)
        archkit._add_face_quad(ab, origin, u, n, up, sx0, sx0 + sw, z0 + h_shop - 0.66, z0 + h_shop - 0.06, 0.12, sign_mat, uv_rect=sign_uv)



def _export_compacted_glb(ab, mats, obj_name, stem, max_mib=3.38, max_opaque=512, jpeg_q=78):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(EXPORT_DIR, f"{stem}.blend")
    raw_glb = os.path.join(EXPORT_DIR, f"{stem}_raw.glb")
    final_glb = os.path.join(LANDMARKS_DIR, f"{stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=max_mib, max_opaque_side=max_opaque, max_alpha_side=1024, jpeg_quality=jpeg_q,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"[Z5 {stem:32s} ULTRA] {tris:,} tris | {rep['size_mib']:.3f} MiB (raw {orig_b/1048576:.2f} MiB) | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}")
    assert ok, f"Hard gate failure for {stem}: {rep['errors']}"
    return tris, rep["size_mib"]


# Glass-only interior sub-rectangles inside each 4x2 cell of THA7WindowAtlasDE (window_atlas_de.jpg),
# trimmed past the printed outer PVC border so our true 3.8-4.2 cm 3D weathered off-white Dreh-Kipp
# casement frames sit cleanly in front of real curtains, blinds, houseplants & sky reflections!
_THA7_PANE_GLASS_UVS = [
    # 0: win_2pane (sheer curtains + sky/building reflection)
    ((0.021, 0.564, 0.110, 0.962), (0.140, 0.564, 0.229, 0.962)),
    # 1: win_2pane_warm (warm golden evening reflection + sheer curtains)
    ((0.021, 0.064, 0.110, 0.462), (0.140, 0.064, 0.229, 0.462)),
    # 2: win_balcony (draped white curtains + subtle sky gradient)
    ((0.270, 0.060, 0.358, 0.466), (0.392, 0.060, 0.480, 0.466)),
    # 3: win_2pane_blinds (horizontal venetian blinds + lower blue curtain)
    ((0.771, 0.064, 0.860, 0.462), (0.890, 0.064, 0.979, 0.462)),
    # 4: win_rollladen (half-lowered German Rollladen shutter + dark room depth)
    ((0.518, 0.562, 0.612, 0.956), (0.638, 0.562, 0.732, 0.956)),
    # 5: win_3pane (dark room depth + potted green houseplant!)
    ((0.266, 0.564, 0.324, 0.962), (0.344, 0.564, 0.406, 0.962), (0.426, 0.564, 0.484, 0.962)),
    # 6: win_3pane_mirror (deep room interior + houseplant + subtle glass sheen)
    ((0.516, 0.064, 0.574, 0.462), (0.594, 0.064, 0.656, 0.462), (0.676, 0.064, 0.734, 0.462)),
    # 7: win_bath (frosted textured privacy glass)
    ((0.793, 0.568, 0.957, 0.954),),
]


def _pick_glass_panes_uv(seed, idx_a, idx_b, n_panes=2, allow_rollladen=True):
    """Selects high-contrast deep dark interior glass cells of THA7WindowAtlasDE (dark rooms w/ potted
    plants, dark venetian blinds, half-lowered Rollladen shutters & crisp curtain edges) so bright-white
    3D PVC casement frames pop with realistic depth from 5 m to 60 m!"""
    h = ((int(seed) * 73856093) ^ (int(idx_a) * 19349663) ^ (int(idx_b) * 83492791)) & 0x7FFFFFFF
    if n_panes == 1:
        pool = [
            _THA7_PANE_GLASS_UVS[5][0],
            _THA7_PANE_GLASS_UVS[6][2],
            _THA7_PANE_GLASS_UVS[3][0],
            _THA7_PANE_GLASS_UVS[5][1],
            _THA7_PANE_GLASS_UVS[7][0],
        ]
        return [pool[h % len(pool)]]
    if n_panes == 3:
        tri = _THA7_PANE_GLASS_UVS[5 if (h % 2 == 0) else 6]
        return [tri[0], tri[1], tri[2]]
    # Prioritize deep dark room & blind/Rollladen cells (5, 6, 3, 4) + dark-tinted curtain cell (2)
    dark_pairs = [
        (_THA7_PANE_GLASS_UVS[5][0], _THA7_PANE_GLASS_UVS[5][1]),
        (_THA7_PANE_GLASS_UVS[6][1], _THA7_PANE_GLASS_UVS[6][2]),
        (_THA7_PANE_GLASS_UVS[3][0], _THA7_PANE_GLASS_UVS[3][1]),
        (_THA7_PANE_GLASS_UVS[2][0], _THA7_PANE_GLASS_UVS[2][1]),
    ]
    if allow_rollladen:
        dark_pairs.append((_THA7_PANE_GLASS_UVS[4][0], _THA7_PANE_GLASS_UVS[4][1]))
    p0, p1 = dark_pairs[h % len(dark_pairs)]
    return [p0, p1]


def _add_sloped_stone_or_brick_sill_3d(ab, orig, u, n, up, x0, x1, z0, recess, sill_mat, proj=0.044, th=0.032, compact=False):
    """Angled stone/brick/metal Fensterbank projecting +4.4 cm proud of facade with crisp drip shadow."""
    ov = 0.026
    xa, xb = x0 - ov, x1 + ov
    p_bl = orig + u * xa + up * (z0 + 0.018) - n * (recess - 0.012)
    p_br = orig + u * xb + up * (z0 + 0.018) - n * (recess - 0.012)
    p_fl = orig + u * xa + up * (z0 - 0.004) + n * proj
    p_fr = orig + u * xb + up * (z0 - 0.004) + n * proj
    p_fl_b = p_fl - up * th
    p_fr_b = p_fr - up * th
    p_bl_b = orig + u * xa + up * (z0 - 0.004 - th)
    p_br_b = orig + u * xb + up * (z0 - 0.004 - th)
    uv_s = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)]
    ab.add_quad(p_bl, p_fl, p_fr, p_br, uv_s, sill_mat)
    ab.add_quad(p_fl_b, p_fr_b, p_fr, p_fl, uv_s, sill_mat)
    ab.add_quad(p_bl_b, p_br_b, p_fr_b, p_fl_b, uv_s, sill_mat)
    if not compact:
        ab.add_quad(p_bl_b, p_fl_b, p_fl, p_bl, uv_s, sill_mat)
        ab.add_quad(p_fr_b, p_br_b, p_br, p_fr, uv_s, sill_mat)


def _add_soldier_course_brick_lintel_3d(ab, orig, u, n, up, x0, x1, z1, lintel_mat, h_lin=0.14, proj=0.009, compact=False):
    """Subtle proud brick soldier-course lintel (Rollschicht, 90-deg rotated vertical brick UV!) above opening."""
    xa, xb = x0 - 0.024, x1 + 0.024
    za, zb = z1, z1 + h_lin
    p0 = orig + u * xa + up * za + n * proj
    p1 = orig + u * xb + up * za + n * proj
    p2 = orig + u * xb + up * zb + n * proj
    p3 = orig + u * xa + up * zb + n * proj
    w_v = max(0.3, (xb - xa) / 1.8)
    # 90-deg rotated UV so NF brick courses stand vertically as authentic German Rollschicht!
    ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (0.0, w_v), (0.14, w_v), (0.14, 0.0)], lintel_mat)
    if not compact:
        q0 = orig + u * xa + up * za
        q1 = orig + u * xb + up * za
        ab.add_quad(q0, q1, p1, p0, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], lintel_mat)


def add_true_3d_drehkipp_window_in_reveal(
    ab, orig, u_dir, x0, x1, z0, z1,
    tha7_mat, reveal_mat, frame_mat, sill_mat,
    recess=0.165, style="asymmetric_2leaf", lintel_mat=None,
    seed=101, floor_idx=0, col_idx=0, uv_scale=2.0, compact=False,
):
    """Builds a TRUE 3D recessed German architectural window (15-18 cm deep inside masonry Laibung):
      - 4 real 3D recessed masonry/plaster reveal jambs, lintel soffit & sill shelf
      - Angled stone/brick Fensterbank projecting 4.4 cm w/ drip shadow
      - Optional proud 90-deg soldier-course brick lintel above opening
      - Slim (3.8-4.2 cm), slightly weathered off-white (sRGB ~ 213,215,217, roughness ~ 0.45) 3D casement
        frames & asymmetric/2-leaf Dreh-Kipp 3D vertical mullions (ZERO cartoon '+' crosshairs!)
      - Deeply recessed glass panes mapped to varied THA7WindowAtlasDE curtains/blinds/rooms!"""
    u, n, up = archkit._wall_frame(u_dir)
    w = x1 - x0
    h = z1 - z0
    if w < 0.16 or h < 0.16:
        return
    ds = recess / max(0.4, uv_scale)
    # 1. 4 genuine inward 3D masonry reveals (Laibung: 0.0 -> -recess)
    ab.add_quad(orig + u * x0 + up * z0, orig + u * x0 + up * z0 - n * recess,
                orig + u * x0 + up * z1 - n * recess, orig + u * x0 + up * z1,
                [(0, z0 / uv_scale), (ds, z0 / uv_scale), (ds, z1 / uv_scale), (0, z1 / uv_scale)], reveal_mat)
    ab.add_quad(orig + u * x1 + up * z0 - n * recess, orig + u * x1 + up * z0,
                orig + u * x1 + up * z1, orig + u * x1 + up * z1 - n * recess,
                [(0, z0 / uv_scale), (ds, z0 / uv_scale), (ds, z1 / uv_scale), (0, z1 / uv_scale)], reveal_mat)
    ab.add_quad(orig + u * x0 + up * z1 - n * recess, orig + u * x1 + up * z1 - n * recess,
                orig + u * x1 + up * z1, orig + u * x0 + up * z1,
                [(x0 / uv_scale, 0), (x1 / uv_scale, 0), (x1 / uv_scale, ds), (x0 / uv_scale, ds)], reveal_mat)
    ab.add_quad(orig + u * x0 + up * z0, orig + u * x1 + up * z0,
                orig + u * x1 + up * z0 - n * recess, orig + u * x0 + up * z0 - n * recess,
                [(x0 / uv_scale, 0), (x1 / uv_scale, 0), (x1 / uv_scale, ds), (x0 / uv_scale, ds)], reveal_mat)

    # 2. Angled projecting Fensterbank sill (+4.4 cm) + optional brick soldier-course lintel
    if sill_mat is not None:
        _add_sloped_stone_or_brick_sill_3d(ab, orig, u, n, up, x0, x1, z0, recess, sill_mat, compact=compact)
    if lintel_mat is not None:
        _add_soldier_course_brick_lintel_3d(ab, orig, u, n, up, x0, x1, z1, lintel_mat, compact=compact)

    # 3. Crisp bright-white 3D PVC outer casement frame (5.8 cm!) + 4.4 cm Dreh-Kipp sash mullion/oberlicht!
    fw = 0.058 if min(w, h) >= 0.68 else 0.046
    d_fr_f = -recess + 0.042
    d_gl = -recess + 0.010
    uv_f = [(0, 0), (1, 0), (1, 1), (0, 1)]

    # 4 outer perimeter crisp 5.8 cm white PVC casement frame bars
    archkit._add_face_quad(ab, orig, u, n, up, x0, x1, z0, z0 + fw, d_fr_f, frame_mat, 1.0)
    archkit._add_face_quad(ab, orig, u, n, up, x0, x1, z1 - fw, z1, d_fr_f, frame_mat, 1.0)
    archkit._add_face_quad(ab, orig, u, n, up, x0, x0 + fw, z0 + fw, z1 - fw, d_fr_f, frame_mat, 1.0)
    archkit._add_face_quad(ab, orig, u, n, up, x1 - fw, x1, z0 + fw, z1 - fw, d_fr_f, frame_mat, 1.0)
    if not compact:
        ab.add_quad(orig + u * (x0 + fw) + up * (z0 + fw) + n * d_gl,
                    orig + u * (x1 - fw) + up * (z0 + fw) + n * d_gl,
                    orig + u * (x1 - fw) + up * (z0 + fw) + n * d_fr_f,
                    orig + u * (x0 + fw) + up * (z0 + fw) + n * d_fr_f, uv_f, frame_mat)

    def _mullion_3d(xa, xb, za, zb, horiz=False):
        df = d_fr_f + 0.005
        pf0 = orig + u * xa + up * za + n * df
        pf1 = orig + u * xb + up * za + n * df
        pf2 = orig + u * xb + up * zb + n * df
        pf3 = orig + u * xa + up * zb + n * df
        ab.add_quad(pf0, pf1, pf2, pf3, uv_f, frame_mat)
        if not compact:
            pb0 = orig + u * xa + up * za + n * d_gl
            pb1 = orig + u * xb + up * za + n * d_gl
            pb2 = orig + u * xb + up * zb + n * d_gl
            pb3 = orig + u * xa + up * zb + n * d_gl
            if horiz:
                ab.add_quad(pf0, pf1, pb1, pb0, uv_f, frame_mat)
                ab.add_quad(pb3, pb2, pf2, pf3, uv_f, frame_mat)
            else:
                ab.add_quad(pf0, pb0, pb3, pf3, uv_f, frame_mat)
                ab.add_quad(pb1, pf1, pf2, pb2, uv_f, frame_mat)

    gx0, gx1 = x0 + fw, x1 - fw
    gz0, gz1 = z0 + fw, z1 - fw
    gw = max(0.05, gx1 - gx0)
    gh = max(0.05, gz1 - gz0)

    eff_style = style
    if eff_style == "auto":
        if w < 0.92:
            eff_style = "single_leaf"
        elif w >= 2.05:
            eff_style = "stairwell_3part"
        else:
            eff_style = "asymmetric_2leaf" if ((seed + floor_idx + col_idx) % 2 == 0) else "equal_2leaf"

    if eff_style == "single_leaf":
        splits = [gx0, gx1]
        uvs_list = _pick_glass_panes_uv(seed, floor_idx, col_idx, n_panes=1)
    elif eff_style == "stairwell_3part":
        m1 = gx0 + 0.25 * gw
        m2 = gx0 + 0.75 * gw
        mw = 0.022  # 4.4 cm crisp white PVC stairwell mullion!
        _mullion_3d(m1 - mw, m1 + mw, gz0, gz1)
        _mullion_3d(m2 - mw, m2 + mw, gz0, gz1)
        splits = [gx0, m1 - mw, m1 + mw, m2 - mw, m2 + mw, gx1]
        uvs_list = _pick_glass_panes_uv(seed, floor_idx, col_idx, n_panes=3)
    elif eff_style == "oberlicht_2leaf":
        # Authentic Carl-Bantzer tall casement w/ upper Oberlicht transom at 68% height + 2 lower Dreh-Kipp leaves!
        z_ob = gz0 + 0.67 * gh
        mw = 0.022  # 4.4 cm crisp white PVC bar!
        xm = gx0 + 0.42 * gw
        _mullion_3d(gx0, gx1, z_ob - mw, z_ob + mw, horiz=True)
        _mullion_3d(xm - mw, xm + mw, gz0, z_ob - mw, horiz=False)
        splits = [gx0, xm, xm, gx1]
        uvs_list = _pick_glass_panes_uv(seed, floor_idx, col_idx, n_panes=2, allow_rollladen=False)
    else:
        frac_m = 0.61 if eff_style == "asymmetric_2leaf" else (0.39 if eff_style == "asymmetric_2leaf_rev" else 0.50)
        xm = gx0 + frac_m * gw
        mw = 0.022  # 4.4 cm crisp white PVC Dreh-Kipp mullion!
        _mullion_3d(xm - mw, xm + mw, gz0, gz1)
        splits = [gx0, xm - mw, xm + mw, gx1]
        uvs_list = _pick_glass_panes_uv(seed, floor_idx, col_idx, n_panes=2, allow_rollladen=(eff_style != "erker_front"))

    # Emit recessed THA7WindowAtlasDE glass panes at d_gl (-15.3 cm deep inside reveal!)
    if len(splits) == 2:
        panes_x = [(splits[0], splits[1])]
    elif len(splits) == 4:
        panes_x = [(splits[0], splits[1]), (splits[2], splits[3])]
    else:
        panes_x = [(splits[0], splits[1]), (splits[2], splits[3]), (splits[4], splits[5])]

    for pi, (pxa, pxb) in enumerate(panes_x):
        if pxb <= pxa + 0.01:
            continue
        u0_c, v0_c, u1_c, v1_c = uvs_list[min(pi, len(uvs_list) - 1)]
        archkit._add_face_quad(ab, orig, u, n, up, pxa, pxb, gz0, gz1, d_gl, tha7_mat,
                               uv_rect=(u0_c, v0_c, u1_c, v1_c))


def _build_cut_facade_rect_with_3d_windows(
    ab, orig, u_dir, width, z_bot, z_top, wall_mat, uv_scale, openings,
):
    """Watertight grid-decomposed masonry/plaster wall with genuine cut-out holes for arbitrary
    (even staggered/stairwell) window openings, populating each opening with true 16-18 cm 3D reveals!
    Each item in `openings` is a dict:
      {x0, x1, z0, z1, kind='window'|'spandrel'|'hole', tha7_mat, reveal_mat, frame_mat, sill_mat,
       lintel_mat, recess, style, seed, fi, ci, spandrel_mat}
    """
    u, n, up = archkit._wall_frame(u_dir)
    xs = sorted(set([0.0, float(width)] + [max(0.0, min(float(width), float(op["x0"]))) for op in openings]
                    + [max(0.0, min(float(width), float(op["x1"]))) for op in openings]))
    zs = sorted(set([float(z_bot), float(z_top)] + [max(float(z_bot), min(float(z_top), float(op["z0"]))) for op in openings]
                    + [max(float(z_bot), min(float(z_top), float(op["z1"]))) for op in openings]))

    for ix in range(len(xs) - 1):
        xa, xb = xs[ix], xs[ix + 1]
        if xb - xa < 1e-4:
            continue
        xc = 0.5 * (xa + xb)
        for iz in range(len(zs) - 1):
            za, zb = zs[iz], zs[iz + 1]
            if zb - za < 1e-4:
                continue
            zc = 0.5 * (za + zb)
            inside = any((op["x0"] - 1e-4 <= xc <= op["x1"] + 1e-4 and op["z0"] - 1e-4 <= zc <= op["z1"] + 1e-4)
                         for op in openings)
            if not inside:
                archkit._add_face_quad(ab, orig, u, n, up, xa, xb, za, zb, 0.0, wall_mat, uv_scale)

    for idx_o, op in enumerate(openings):
        k = op.get("kind", "window")
        ox0, ox1, oz0, oz1 = float(op["x0"]), float(op["x1"]), float(op["z0"]), float(op["z1"])
        rec = float(op.get("recess", 0.165))
        rev_m = op["reveal_mat"]
        if k == "hole":
            continue
        if k == "spandrel":
            ds = rec / max(0.4, uv_scale)
            ab.add_quad(orig + u * ox0 + up * oz0, orig + u * ox0 + up * oz0 - n * rec,
                        orig + u * ox0 + up * oz1 - n * rec, orig + u * ox0 + up * oz1,
                        [(0, 0), (ds, 0), (ds, 1), (0, 1)], rev_m)
            ab.add_quad(orig + u * ox1 + up * oz0 - n * rec, orig + u * ox1 + up * oz0,
                        orig + u * ox1 + up * oz1, orig + u * ox1 + up * oz1 - n * rec,
                        [(0, 0), (ds, 0), (ds, 1), (0, 1)], rev_m)
            archkit._add_face_quad(ab, orig, u, n, up, ox0, ox1, oz0, oz1, -rec + 0.015, op["spandrel_mat"], 1.0)
        else:
            add_true_3d_drehkipp_window_in_reveal(
                ab, orig, u_dir, ox0, ox1, oz0, oz1,
                tha7_mat=op["tha7_mat"], reveal_mat=rev_m, frame_mat=op["frame_mat"],
                sill_mat=op.get("sill_mat"), recess=rec, style=op.get("style", "auto"),
                lintel_mat=op.get("lintel_mat"), seed=op.get("seed", 101 + idx_o * 17),
                floor_idx=op.get("fi", idx_o), col_idx=op.get("ci", idx_o), uv_scale=uv_scale,
                compact=bool(op.get("compact", False)),
            )


_ORIG_ARCHKIT_RECESSED_FACADE = archkit.add_3d_recessed_window_facade


def _upgraded_3d_recessed_window_facade(
    ab, origin, u_dir, width, z_bot, z_top, n_floors, n_cols,
    wall_mat, reveal_mat, frame_mat, glass_mat, sill_mat=MAT_GALV, blind_mat=MAT_WHITE,
    recess=0.175, win_w_frac=0.55, win_h_frac=0.54, uv_scale=3.2,
    skip_ground_floor=False, seed=101, tha7_win_mat=None,
):
    """Lean strip-meshed 3D recessed window facade for multi-building sectors (Marktplatz, East Towers,
    North Carl-Bantzer): continuous floor spandrel strips + genuine 17.5 cm 3D Laibung reveals + angled
    projecting 4.4 cm Fensterbank w/ drip fascia + brick soldier-course lintel + slim 3.8 cm weathered
    off-white Dreh-Kipp 3D casement mullion/rail over varied THA7WindowAtlasDE interior cells!"""
    eff_tha7 = tha7_win_mat if tha7_win_mat is not None else archkit._DEFAULT_THA7_WIN_MAT
    if eff_tha7 is None:
        return _ORIG_ARCHKIT_RECESSED_FACADE(
            ab, origin, u_dir, width, z_bot, z_top, n_floors, n_cols,
            wall_mat, reveal_mat, frame_mat, glass_mat, sill_mat=sill_mat, blind_mat=blind_mat,
            recess=recess, win_w_frac=win_w_frac, win_h_frac=win_h_frac, uv_scale=uv_scale,
            skip_ground_floor=skip_ground_floor, seed=seed, tha7_win_mat=tha7_win_mat,
        )
    eff_frame = _ACTIVE_OFFWHITE_FRAME_MAT if _ACTIVE_OFFWHITE_FRAME_MAT is not None else frame_mat
    eff_sill = _ACTIVE_STONE_SILL_MAT if _ACTIVE_STONE_SILL_MAT is not None else sill_mat
    eff_lintel = _ACTIVE_BRICK_LINTEL_MAT if (wall_mat == _ACTIVE_REDBRICK_WALL_MAT and _ACTIVE_BRICK_LINTEL_MAT is not None) else None

    u, n, up = archkit._wall_frame(u_dir)
    rec = min(0.18, max(0.15, recess))
    ds = rec / max(0.4, uv_scale)
    h_tot = z_top - z_bot
    fh = h_tot / float(max(1, n_floors))
    col_w = width / float(max(1, n_cols))
    start_fi = 1 if skip_ground_floor else 0
    if skip_ground_floor:
        archkit._add_face_quad(ab, origin, u, n, up, 0.0, width, z_bot, z_bot + fh, 0.0, wall_mat, uv_scale)

    uv_s = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)]
    for fi in range(start_fi, n_floors):
        zf0 = z_bot + fi * fh
        zf1 = zf0 + fh
        wz0 = zf0 + fh * 0.24
        wz1 = min(zf1 - 0.24, wz0 + fh * win_h_frac)
        archkit._add_face_quad(ab, origin, u, n, up, 0.0, width, zf0, wz0, 0.0, wall_mat, uv_scale)
        archkit._add_face_quad(ab, origin, u, n, up, 0.0, width, wz1, zf1, 0.0, wall_mat, uv_scale)

        prev_x = 0.0
        for ci in range(n_cols):
            cx0 = ci * col_w
            ww = min(col_w - 0.54, max(0.92, col_w * win_w_frac))
            wx0 = cx0 + 0.5 * (col_w - ww)
            wx1 = wx0 + ww
            if wx0 > prev_x + 0.02:
                archkit._add_face_quad(ab, origin, u, n, up, prev_x, wx0, wz0, wz1, 0.0, wall_mat, uv_scale)
            prev_x = wx1

            # 4 true 17.5 cm inward 3D reveals (Laibung)
            ab.add_quad(origin + u * wx0 + up * wz0, origin + u * wx0 + up * wz0 - n * rec,
                        origin + u * wx0 + up * wz1 - n * rec, origin + u * wx0 + up * wz1,
                        [(0, 0), (ds, 0), (ds, 1), (0, 1)], reveal_mat)
            ab.add_quad(origin + u * wx1 + up * wz0 - n * rec, origin + u * wx1 + up * wz0,
                        origin + u * wx1 + up * wz1, origin + u * wx1 + up * wz1 - n * rec,
                        [(0, 0), (ds, 0), (ds, 1), (0, 1)], reveal_mat)
            ab.add_quad(origin + u * wx0 + up * wz1 - n * rec, origin + u * wx1 + up * wz1 - n * rec,
                        origin + u * wx1 + up * wz1, origin + u * wx0 + up * wz1,
                        [(0, 0), (1, 0), (1, ds), (0, ds)], reveal_mat)

            # Angled stone/metal Fensterbank projecting +4.4 cm with front drip fascia
            sxa, sxb = wx0 - 0.025, wx1 + 0.025
            p_bl = origin + u * sxa + up * (wz0 + 0.015) - n * (rec - 0.012)
            p_br = origin + u * sxb + up * (wz0 + 0.015) - n * (rec - 0.012)
            p_fl = origin + u * sxa + up * (wz0 - 0.005) + n * 0.044
            p_fr = origin + u * sxb + up * (wz0 - 0.005) + n * 0.044
            ab.add_quad(p_bl, p_fl, p_fr, p_br, uv_s, eff_sill)
            ab.add_quad(p_fl - up * 0.030, p_fr - up * 0.030, p_fr, p_fl, uv_s, eff_sill)

            if eff_lintel is not None:
                _add_soldier_course_brick_lintel_3d(ab, origin, u, n, up, wx0, wx1, wz1, eff_lintel, compact=True)

            # 3-quad zero-bloat 3D PVC casement: 1 full bright-white PVC backing quad + 1 inset (5.6 cm) deep dark
            # THA7WindowAtlasDE interior glass quad + 1 crisp 4.4 cm bright-white Dreh-Kipp 3D vertical mullion!
            dark_keys = ("win_3pane", "win_3pane_mirror", "win_2pane_blinds", "win_rollladen")
            v_key = dark_keys[(seed + fi * 5 + ci * 3) % len(dark_keys)] if ww >= 0.92 else "win_3pane_mirror"
            u0_k, v0_k, u1_k, v1_k = twk.THA7_CELL_UVS[v_key]
            fw_c = 0.056
            archkit._add_face_quad(ab, origin, u, n, up, wx0, wx1, wz0, wz1, -rec + 0.012, eff_frame, 1.0)
            archkit._add_face_quad(ab, origin, u, n, up, wx0 + fw_c, wx1 - fw_c, wz0 + fw_c, wz1 - fw_c, -rec + 0.022, eff_tha7,
                                   uv_rect=(u0_k + 0.018, v0_k + 0.056, u1_k - 0.018, v1_k - 0.036))
            if ww >= 0.96:
                frac_m = 0.58 if ((seed + fi + ci) % 2 == 0) else 0.50
                xm = wx0 + frac_m * ww
                archkit._add_face_quad(ab, origin, u, n, up, xm - 0.022, xm + 0.022, wz0 + fw_c, wz1 - fw_c, -rec + 0.032, eff_frame, 1.0)

        if width > prev_x + 0.02:
            archkit._add_face_quad(ab, origin, u, n, up, prev_x, width, wz0, wz1, 0.0, wall_mat, uv_scale)


_ACTIVE_OFFWHITE_FRAME_MAT = None
_ACTIVE_STONE_SILL_MAT = None
_ACTIVE_REDBRICK_WALL_MAT = None
_ACTIVE_BRICK_LINTEL_MAT = None
archkit.add_3d_recessed_window_facade = _upgraded_3d_recessed_window_facade
ks.add_3d_recessed_window_facade = _upgraded_3d_recessed_window_facade


def activate_ultra_3d_window_style(offwhite_frame_mat, stone_sill_mat, redbrick_wall_mat=None, brick_lintel_mat=None):
    global _ACTIVE_OFFWHITE_FRAME_MAT, _ACTIVE_STONE_SILL_MAT, _ACTIVE_REDBRICK_WALL_MAT, _ACTIVE_BRICK_LINTEL_MAT
    _ACTIVE_OFFWHITE_FRAME_MAT = offwhite_frame_mat
    _ACTIVE_STONE_SILL_MAT = stone_sill_mat
    _ACTIVE_REDBRICK_WALL_MAT = redbrick_wall_mat
    _ACTIVE_BRICK_LINTEL_MAT = brick_lintel_mat


def _make_clean_nf_klinker_mat(name, tint=(1.0, 1.0, 1.0)):
    """Clean deep red-brown 24cm x 7.1cm German NF Klinker brick PBR material (2.0m x 2.0m tile,
    zero repeating black polka-dot speckles!)."""
    import build_zob_v7_plaza_buildings as pb
    return pb.make_pbr_mat(
        name,
        diff_path=os.path.join(TEX_Z5, "z5_nf_dark_red_klinker.jpg"),
        nor_path=os.path.join(TEX_Z5, "z5_nf_dark_red_klinker_nor.jpg"),
        tint=tint if tint is not None else (1.0, 1.0, 1.0),
        roughness=0.86,
        spec=0.16,
        normal_str=0.80,
    )


def _make_ultra_sector_mats(prefix, T, max_dim=512):
    """Poly Haven + clean NF-calibrated PBR material palette."""
    mats = create_material_palette(include_shopfronts=False)
    customs = [
        ("WhiteStucco", upk.make_polyhaven_pbr_mat(f"{prefix}_WhiteStuccoPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.94, 0.94, 0.92), roughness=0.86, normal_strength=0.68, max_dim=max_dim)),
        ("WarmCream",   upk.make_polyhaven_pbr_mat(f"{prefix}_WarmCreamPH",   "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.94, 0.89, 0.77), roughness=0.86, normal_strength=0.68, max_dim=max_dim)),
        ("SoftOchre",   upk.make_polyhaven_pbr_mat(f"{prefix}_SoftOchrePH",   "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.90, 0.77, 0.52), roughness=0.86, normal_strength=0.68, max_dim=max_dim)),
        ("LightGrey",   upk.make_polyhaven_pbr_mat(f"{prefix}_LightGreyPH",   "concrete_wall_008_diff.jpg",    "concrete_wall_008_nor.jpg",    "concrete_wall_008_rough.jpg",    tint=(1.04, 1.08, 1.18), roughness=0.84, normal_strength=0.62, max_dim=max_dim)),
        ("RevealAO",    make_solid_mat(f"{prefix}_RevealAO",   (0.38, 0.37, 0.35), roughness=0.92, spec=0.08)),
        ("RedBrick",    _make_clean_nf_klinker_mat(f"{prefix}_NFRedBrick")),
        ("BrickAO",     make_solid_mat(f"{prefix}_BrickAO",    (0.11, 0.058, 0.046), roughness=0.92, spec=0.08)),
        ("TerraRoof",   upk.make_polyhaven_pbr_mat(f"{prefix}_TerraRoofPH",   "clay_roof_tiles_02_diff.jpg",   "clay_roof_tiles_02_nor.jpg",   "clay_roof_tiles_02_rough.jpg",   tint=(0.76, 0.56, 0.46), roughness=0.82, normal_strength=0.82, max_dim=max_dim)),
        ("DarkRoof",    upk.make_polyhaven_pbr_mat(f"{prefix}_DarkRoofPH",    "clay_roof_tiles_02_diff.jpg",   "clay_roof_tiles_02_nor.jpg",   "clay_roof_tiles_02_rough.jpg",   tint=(0.24, 0.22, 0.22), roughness=0.78, normal_strength=0.80, max_dim=max_dim)),
        ("FlatGravel",  upk.make_polyhaven_pbr_mat(f"{prefix}_FlatGravelPH",  "concrete_wall_006_diff.jpg",    "concrete_wall_006_nor.jpg",    tint=(0.76, 0.75, 0.72), roughness=0.92, normal_strength=0.72, max_dim=max_dim)),
        ("TimberBrown", make_solid_mat(f"{prefix}_TimberBrown",(0.22, 0.15, 0.10), roughness=0.82, spec=0.16)),
        ("BlueGlass",   make_solid_mat(f"{prefix}_BlueGlass",  (0.14, 0.24, 0.35), roughness=0.18, metallic=0.22, spec=0.78)),
        ("ShopWarmInt", make_solid_mat(f"{prefix}_ShopWarmInt",(0.30, 0.26, 0.20), roughness=0.85, spec=0.12)),
        ("LampLED",     make_solid_mat(f"{prefix}_LampLED",    (0.96, 0.94, 0.84), roughness=0.24, spec=0.55)),
        ("HedgeDark",   upk.make_polyhaven_pbr_mat(f"{prefix}_HedgeCorePH",   "park_dirt_diff.jpg", "park_dirt_nor.jpg", tint=(0.24, 0.35, 0.19), roughness=0.96, normal_strength=0.65, max_dim=max_dim)),
        ("HedgeLit",    upk.make_organic_hedge_foliage_mat(f"{prefix}_HedgeLeafMask", tint=(0.94, 1.02, 0.90))),
        ("FlowerMix",   make_solid_mat(f"{prefix}_FlowerMix",  (0.72, 0.16, 0.22), roughness=0.78, spec=0.14)),
        # Crisp bright-white German PVC casement frame (sRGB ~ 250, 251, 253 -> linear (0.955, 0.962, 0.975), roughness=0.32!)
        ("WinOffWhite", make_solid_mat(f"{prefix}_WinOffWhite",(0.955, 0.962, 0.975), roughness=0.32, spec=0.40)),
        # Angled stone/precast concrete window sill (Fensterbank, weathered warm light grey)
        ("StoneSill",   make_solid_mat(f"{prefix}_StoneSill",  (0.46, 0.45, 0.43), roughness=0.74, spec=0.18)),
        # Proud soldier-course brick lintel tone (zero duplicate JPEG images in GLB!)
        ("BrickLintel", make_solid_mat(f"{prefix}_NFBrickLintel", (0.215, 0.098, 0.074), roughness=0.86, spec=0.12)),
    ]
    idxs = extend_palette_with_custom(mats, [m for _, m in customs])
    return mats, {k: i for (k, _), i in zip(customs, idxs)}


def add_organic_formhecke_world(ab, ts, wx0, wz0, wx1, wz1, core_mat, leaf_mat, h=1.15, w=0.82, seed=1, card_sz=0.50):
    p0 = ts.to_local(wx0, wz0)
    p1 = ts.to_local(wx1, wz1)
    anc_wx = wx0 - p0.x
    anc_wz = wz0 + p0.y

    def z_local_fn(lx, ly):
        return ts.to_local(anc_wx + lx, anc_wz - ly).z

    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (p0.x, p0.y), (p1.x, p1.y), z_local_fn,
        width=w, height=h, core_mat_idx=core_mat, leaf_mat_idx=leaf_mat,
        seed=seed, leaf_card_size=card_sz,
    )


def add_organic_planter_world(ab, ts, wx, wz, pw, pd, rim_mat, soil_mat, core_mat, leaf_mat, flower_mat=None, seed=1):
    c = ts.to_local(wx, wz)
    hw, hd = pw * 0.5, pd * 0.5
    ab.add_box((c.x - hw, c.y - hd, c.z - 0.55), (c.x + hw, c.y + hd, c.z + 0.48), rim_mat)
    ab.add_box((c.x - hw - 0.06, c.y - hd - 0.06, c.z + 0.46), (c.x + hw + 0.06, c.y + hd + 0.06, c.z + 0.56), rim_mat)
    ab.add_box((c.x - hw + 0.18, c.y - hd + 0.18, c.z + 0.44), (c.x + hw - 0.18, c.y + hd - 0.18, c.z + 0.50), soil_mat)
    ihw, ihd = max(0.35, hw - 0.34), max(0.35, hd - 0.34)
    if pw >= pd:
        p0_h, p1_h, w_h = (c.x - ihw + 0.2, c.y), (c.x + ihw - 0.2, c.y), max(0.65, ihd * 1.85)
    else:
        p0_h, p1_h, w_h = (c.x, c.y - ihd + 0.2), (c.x, c.y + ihd - 0.2), max(0.65, ihw * 1.85)
    upk.add_organic_trimmed_hedge(
        ab.bm, ab.uv, p0_h, p1_h, lambda x, y: c.z + 0.48,
        width=w_h, height=0.68, core_mat_idx=core_mat, leaf_mat_idx=leaf_mat,
        seed=seed, leaf_card_size=0.40,
    )


def _add_gabled_building_ns(ab, ts, wx_c, wz_c, width_x, depth_z, h_eave, h_ridge,
                            wall_mat, roof_mat, trim_mat, galv_mat, z_skirt=-2.4, add_verge=True,
                            north_openings=None, west_openings=None, east_openings=None,
                            south_openings=None, core_mat=None):
    """Builds a north-south gabled German house (triangular gables facing North toward ZOB & South)
    with TRUE cut-out 16-18 cm deep 3D recessed window reveals on any specified walls, overhanging
    roof slopes, 3D angled verge boards (Ortgang), gutters, downspouts & rear chimney."""
    c = ts.to_local(wx_c, wz_c)
    hx, hy = width_x * 0.5, depth_z * 0.5
    x0, x1 = c.x - hx, c.x + hx
    y0, y1 = c.y - hy, c.y + hy
    zb = c.z + z_skirt
    ze = c.z + h_eave
    zr = c.z + h_ridge

    # Recessed dark interior core box (-0.26 m inset) guaranteeing 100% airtight deep window reveals
    ab.add_box((x0 + 0.26, y0 + 0.26, zb), (x1 - 0.26, y1 - 0.26, ze - 0.12),
               core_mat if core_mat is not None else trim_mat, skip_faces=("bottom",))

    # 4 main rectangular walls (z = zb .. ze), using true grid-cut 3D reveals wherever openings are provided!
    # North wall (+Y outward => origin=(x1, y1, c.z), u_dir=(-1, 0, 0), u_coord = x1 - x):
    if north_openings is not None:
        _build_cut_facade_rect_with_3d_windows(
            ab, Vector((x1, y1, c.z)), Vector((-1.0, 0.0, 0.0)), width_x, z_skirt, h_eave, wall_mat, 2.0, north_openings,
        )
    else:
        archkit._add_face_quad(ab, Vector((x1, y1, c.z)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                               0.0, width_x, z_skirt, h_eave, 0.0, wall_mat, 2.0)

    # South wall (-Y outward => origin=(x0, y0, c.z), u_dir=(+1, 0, 0)):
    if south_openings is not None:
        _build_cut_facade_rect_with_3d_windows(
            ab, Vector((x0, y0, c.z)), Vector((1.0, 0.0, 0.0)), width_x, z_skirt, h_eave, wall_mat, 2.0, south_openings,
        )
    else:
        archkit._add_face_quad(ab, Vector((x0, y0, c.z)), Vector((1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                               0.0, width_x, z_skirt, h_eave, 0.0, wall_mat, 2.0)

    # West wall (-X outward => origin=(x0, y1, c.z), u_dir=(0, -1, 0)):
    if west_openings is not None:
        _build_cut_facade_rect_with_3d_windows(
            ab, Vector((x0, y1, c.z)), Vector((0.0, -1.0, 0.0)), depth_z, z_skirt, h_eave, wall_mat, 2.0, west_openings,
        )
    else:
        archkit._add_face_quad(ab, Vector((x0, y1, c.z)), Vector((0.0, -1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                               0.0, depth_z, z_skirt, h_eave, 0.0, wall_mat, 2.0)

    # East wall (+X outward => origin=(x1, y0, c.z), u_dir=(0, +1, 0)):
    if east_openings is not None:
        _build_cut_facade_rect_with_3d_windows(
            ab, Vector((x1, y0, c.z)), Vector((0.0, 1.0, 0.0)), depth_z, z_skirt, h_eave, wall_mat, 2.0, east_openings,
        )
    else:
        archkit._add_face_quad(ab, Vector((x1, y0, c.z)), Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                               0.0, depth_z, z_skirt, h_eave, 0.0, wall_mat, 2.0)

    ab.add_poly([Vector((x1, y1, ze)), Vector((x0, y1, ze)), Vector((c.x, y1, zr))],
                [(0, 0), (width_x / 2.0, 0), (width_x / 4.0, (h_ridge - h_eave) / 2.0)], wall_mat)
    ab.add_poly([Vector((x0, y0, ze)), Vector((x1, y0, ze)), Vector((c.x, y0, zr))],
                [(0, 0), (width_x / 2.0, 0), (width_x / 4.0, (h_ridge - h_eave) / 2.0)], wall_mat)

    ov = 0.52
    z_ov = ze - 0.34
    u_r = (depth_z + 2.0 * ov) / 2.4
    v_r = math.hypot(hx + ov, zr - z_ov) / 2.4
    ab.add_quad(
        Vector((x0 - ov, y1 + ov, z_ov)), Vector((x0 - ov, y0 - ov, z_ov)),
        Vector((c.x, y0 - ov, zr)), Vector((c.x, y1 + ov, zr)),
        [(0, 0), (u_r, 0), (u_r, v_r), (0, v_r)], roof_mat,
    )
    ab.add_quad(
        Vector((x1 + ov, y0 - ov, z_ov)), Vector((x1 + ov, y1 + ov, z_ov)),
        Vector((c.x, y1 + ov, zr)), Vector((c.x, y0 - ov, zr)),
        [(0, 0), (u_r, 0), (u_r, v_r), (0, v_r)], roof_mat,
    )
    # Underside soffits under North & South gable overhangs + 3D Ortgang verge boards
    for y_in, y_out, flip in ((y1, y1 + ov, False), (y0, y0 - ov, True)):
        p_l_in = Vector((x0 - ov, y_in, z_ov - 0.04))
        p_l_out = Vector((x0 - ov, y_out, z_ov - 0.04))
        p_t_in = Vector((c.x, y_in, zr - 0.04))
        p_t_out = Vector((c.x, y_out, zr - 0.04))
        p_r_in = Vector((x1 + ov, y_in, z_ov - 0.04))
        p_r_out = Vector((x1 + ov, y_out, z_ov - 0.04))
        if not flip:
            ab.add_quad(p_l_in, p_l_out, p_t_out, p_t_in, [(0, 0), (1, 0), (1, 2), (0, 2)], trim_mat)
            ab.add_quad(p_t_in, p_t_out, p_r_out, p_r_in, [(0, 0), (1, 0), (1, 2), (0, 2)], trim_mat)
        else:
            ab.add_quad(p_l_out, p_l_in, p_t_in, p_t_out, [(0, 0), (1, 0), (1, 2), (0, 2)], trim_mat)
            ab.add_quad(p_t_out, p_t_in, p_r_in, p_r_out, [(0, 0), (1, 0), (1, 2), (0, 2)], trim_mat)
        if add_verge:
            for pa, pb_v in ((Vector((x0 - ov, y_out, z_ov)), Vector((c.x, y_out, zr))),
                             (Vector((c.x, y_out, zr)), Vector((x1 + ov, y_out, z_ov)))):
                ab.add_quad(pa - Vector((0, 0, 0.14)), pb_v - Vector((0, 0, 0.14)),
                            pb_v + Vector((0, 0, 0.04)), pa + Vector((0, 0, 0.04)),
                            [(0, 0), (2, 0), (2, 0.3), (0, 0.3)], trim_mat)

    ab.add_box((c.x - 0.13, y0 - ov, zr - 0.07), (c.x + 0.13, y1 + ov, zr + 0.09), trim_mat)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (x0 - ov, y0 - ov), (x0 - ov, y1 + ov), z_ov - 0.04, c.z - 0.4, galv_mat, downspout_end=1)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (x1 + ov, y0 - ov), (x1 + ov, y1 + ov), z_ov - 0.04, c.z - 0.4, galv_mat, downspout_end=1)
    # Rear masonry chimney set back on south half so north gable silhouette stays clean
    ab.add_box((c.x + 1.1, c.y - 3.2, zr - 0.9), (c.x + 1.85, c.y - 2.45, zr + 0.92), MAT_BRICK)
    ab.add_box((c.x + 1.03, c.y - 3.27, zr + 0.92), (c.x + 1.92, c.y - 2.38, zr + 1.02), trim_mat)
    return c, x0, x1, y0, y1, ze, zr


def _add_north_3part_stairwell_window(ab, cx, y_face, z_base, w, z0, z1, tha7_mat, white_mat, reveal_mat):
    """Builds a crisp 3-part white-framed stairwell window on a +Y-facing north wall:
    left narrow casement (24%) + wide center pane (52%) + right narrow casement (24%),
    with real 3D white PVC outer frame & 2 vertical 3D white PVC mullions!"""
    xa, xb = cx - w * 0.5, cx + w * 0.5
    za, zb = z_base + z0, z_base + z1
    # Recessed dark reflective THA7 glass pane (mapped to clean dark glass interior of win_3pane_mirror)
    u0, v0, u1, v1 = (0.594, 0.055, 0.654, 0.445)
    y_gl = y_face + 0.025
    ab.add_quad(
        Vector((xb - 0.05, y_gl, za + 0.05)), Vector((xa + 0.05, y_gl, za + 0.05)),
        Vector((xa + 0.05, y_gl, zb - 0.05)), Vector((xb - 0.05, y_gl, zb - 0.05)),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
    )
    # Crisp 3D white PVC outer frame
    ft = 0.072
    y_fr = y_face + 0.074
    ab.add_box((xa, y_face + 0.004, za), (xb, y_fr, za + ft), white_mat)
    ab.add_box((xa, y_face + 0.004, zb - ft), (xb, y_fr, zb), white_mat)
    ab.add_box((xa, y_face + 0.004, za + ft), (xa + ft, y_fr, zb - ft), white_mat)
    ab.add_box((xb - ft, y_face + 0.004, za + ft), (xb, y_fr, zb - ft), white_mat)
    # 2 crisp 3D vertical white PVC mullions dividing window into left narrow | wide center | right narrow!
    for frac in (0.25, 0.75):
        xm = xa + w * frac
        ab.add_box((xm - 0.034, y_gl, za + ft), (xm + 0.034, y_fr + 0.008, zb - ft), white_mat)


def _add_north_compact_wc_window(ab, cx, y_face, z_base, w, z0, z1,
                                 tha7_mat, white_mat, reveal_mat, recess_y=0.07):
    """Builds a compact single-pane white-framed WC window (~0.64 x 0.78 m) on an uncut +Y
    north wall using proud 3D shadow-reveal geometry (zero central mullion, crisp white PVC frame)."""
    xlo, xhi = cx - w * 0.5, cx + w * 0.5
    za, zb = z_base + z0, z_base + z1
    y_gl = y_face + 0.024
    y_fr = y_face + 0.072
    y_rv = y_face + 0.086
    if recess_y > 0.015:
        rm = 0.024
        ab.add_box((xlo - rm, y_face + 0.004, za), (xlo, y_rv, zb + rm), reveal_mat)
        ab.add_box((xhi, y_face + 0.004, za), (xhi + rm, y_rv, zb + rm), reveal_mat)
        ab.add_box((xlo, y_face + 0.004, zb), (xhi, y_rv, zb + rm), reveal_mat)

    ft = 0.068
    ab.add_box((xlo, y_face + 0.006, za), (xhi, y_fr, za + ft), white_mat)
    ab.add_box((xlo, y_face + 0.006, zb - ft), (xhi, y_fr, zb), white_mat)
    ab.add_box((xlo, y_face + 0.006, za + ft), (xlo + ft, y_fr, zb - ft), white_mat)
    ab.add_box((xhi - ft, y_face + 0.006, za + ft), (xhi, y_fr, zb - ft), white_mat)
    ab.add_box((xlo - 0.028, y_face + 0.004, za - 0.036), (xhi + 0.028, y_rv + 0.022, za + 0.004), white_mat)

    u0, v0, u1, v1 = (0.598, 0.075, 0.650, 0.425)
    ab.add_quad(
        Vector((xhi - ft + 0.004, y_gl, za + ft - 0.004)),
        Vector((xlo + ft - 0.004, y_gl, za + ft - 0.004)),
        Vector((xlo + ft - 0.004, y_gl, zb - ft + 0.004)),
        Vector((xhi - ft + 0.004, y_gl, zb - ft + 0.004)),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
    )


def _add_north_2pane_horiz_window(ab, cx, y_face, z_base, w, z0, z1,
                                  tha7_mat, white_mat, reveal_mat, recess_y=0.08):
    """Builds a wider 2-pane horizontal white apartment window (1.34 x 1.14 m, 2-leaf white PVC
    outer frame with central vertical mullion) on an uncut +Y north wall."""
    xlo, xhi = cx - w * 0.5, cx + w * 0.5
    za, zb = z_base + z0, z_base + z1
    y_gl = y_face + 0.026
    y_fr = y_face + 0.078
    y_rv = y_face + 0.092
    if recess_y > 0.015:
        rm = 0.026
        ab.add_box((xlo - rm, y_face + 0.004, za), (xlo, y_rv, zb + rm), reveal_mat)
        ab.add_box((xhi, y_face + 0.004, za), (xhi + rm, y_rv, zb + rm), reveal_mat)
        ab.add_box((xlo, y_face + 0.004, zb), (xhi, y_rv, zb + rm), reveal_mat)

    ft = 0.076
    ab.add_box((xlo, y_face + 0.008, za), (xhi, y_fr, za + ft), white_mat)
    ab.add_box((xlo, y_face + 0.008, zb - ft), (xhi, y_fr, zb), white_mat)
    ab.add_box((xlo, y_face + 0.008, za + ft), (xlo + ft, y_fr, zb - ft), white_mat)
    ab.add_box((xhi - ft, y_face + 0.008, za + ft), (xhi, y_fr, zb - ft), white_mat)
    ab.add_box((xlo - 0.034, y_face + 0.004, za - 0.040), (xhi + 0.034, y_rv + 0.024, za + 0.004), white_mat)

    # Central vertical 3D white PVC mullion dividing window into 2 equal leaves
    xm = 0.5 * (xlo + xhi)
    ab.add_box((xm - 0.034, y_gl, za + ft), (xm + 0.034, y_fr + 0.006, zb - ft), white_mat)

    u0, v0, u1, v1 = (0.594, 0.055, 0.654, 0.445)
    ab.add_quad(
        Vector((xhi - ft + 0.004, y_gl, za + ft - 0.004)),
        Vector((xlo + ft - 0.004, y_gl, za + ft - 0.004)),
        Vector((xlo + ft - 0.004, y_gl, zb - ft + 0.004)),
        Vector((xhi - ft + 0.004, y_gl, zb - ft + 0.004)),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
    )


def _add_north_white_transom_casement(ab, x_east, x_west, y_face, z_base, z0, z1,
                                      tha7_mat, frame_mat, reveal_mat, recess_y=0.0,
                                      style="two_leaf_transom", split_upper=False, ft=0.080):
    """Builds a crisp 3D proud shadow-reveal German casement window on an uncut +Y-facing north brick gable:
      - style='two_leaf_transom': 2-leaf lower casements + upper transom light (optional split_upper)
      - style='muntin_2x2':       2x2 cross muntin bars (for EG window behind garden shrub)
    Never buries geometry behind y_face!"""
    xlo, xhi = min(x_east, x_west), max(x_east, x_west)
    za, zb = z_base + z0, z_base + z1
    y_gl = y_face + 0.025
    y_fr = y_gl + max(0.052, ft * 0.72)
    if recess_y > 0.02:
        y_rv = y_fr + min(0.055, recess_y * 0.35)
        rm = 0.032
        ab.add_box((xlo - rm, y_face + 0.004, za), (xlo, y_rv, zb + rm), reveal_mat)
        ab.add_box((xhi, y_face + 0.004, za), (xhi + rm, y_rv, zb + rm), reveal_mat)
        ab.add_box((xlo, y_face + 0.004, zb), (xhi, y_rv, zb + rm), reveal_mat)
    else:
        y_rv = y_fr
        ab.add_box((xlo - 0.03, y_face + 0.004, za - 0.025), (xhi + 0.03, y_face + 0.035, za), reveal_mat)

    u0, v0, u1, v1 = (0.594, 0.055, 0.654, 0.445)
    ab.add_quad(
        Vector((xhi - ft + 0.01, y_gl, za + ft - 0.01)),
        Vector((xlo + ft - 0.01, y_gl, za + ft - 0.01)),
        Vector((xlo + ft - 0.01, y_gl, zb - ft + 0.01)),
        Vector((xhi - ft + 0.01, y_gl, zb - ft + 0.01)),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
    )
    ab.add_box((xlo, y_face + 0.008, za), (xhi, y_fr, za + ft), frame_mat)
    ab.add_box((xlo, y_face + 0.008, zb - ft), (xhi, y_fr, zb), frame_mat)
    ab.add_box((xlo, y_face + 0.008, za + ft), (xlo + ft, y_fr, zb - ft), frame_mat)
    ab.add_box((xhi - ft, y_face + 0.008, za + ft), (xhi, y_fr, zb - ft), frame_mat)
    ab.add_box((xlo - 0.038, y_face + 0.004, za - 0.042), (xhi + 0.038, y_rv + 0.032, za + 0.005), frame_mat)

    xm = 0.5 * (xlo + xhi)
    if style == "muntin_2x2":
        zm = 0.5 * (za + zb)
        ab.add_box((xlo + ft, y_gl - 0.003, zm - 0.032), (xhi - ft, y_fr + 0.006, zm + 0.032), frame_mat)
        ab.add_box((xm - 0.032, y_gl - 0.003, za + ft), (xm + 0.032, y_fr + 0.006, zb - ft), frame_mat)
    elif style == "asymmetric_2pane":
        # Authentic Carl-Bantzer Erker casement (#23/#47): wide left pane + narrower right casement, ZERO horizontal transom!
        xm_a = xlo + 0.37 * (xhi - xlo)
        ab.add_box((xm_a - 0.036, y_gl - 0.003, za + ft), (xm_a + 0.036, y_fr + 0.008, zb - ft), frame_mat)
    elif style == "two_pane_vert":
        ab.add_box((xm - 0.034, y_gl - 0.003, za + ft), (xm + 0.034, y_fr + 0.007, zb - ft), frame_mat)
    elif style == "two_leaf_transom":
        # Taller upper transom light (upper 39% height) + 2-leaf lower casements!
        z_tr = za + 0.61 * (zb - za)
        ab.add_box((xlo + ft, y_gl - 0.003, z_tr - 0.038), (xhi - ft, y_fr + 0.008, z_tr + 0.038), frame_mat)
        ab.add_box((xm - 0.038, y_gl - 0.003, za + ft), (xm + 0.038, y_fr + 0.008, z_tr - 0.038), frame_mat)
        if split_upper:
            ab.add_box((xm - 0.028, y_gl - 0.003, z_tr + 0.038), (xm + 0.028, y_fr + 0.006, zb - ft), frame_mat)


def _add_north_projecting_erker_window(ab, x_east, x_west, y_face, z_base, z0, z1,
                                       proj_y, tha7_mat, white_mat):
    """Builds a shallow 0.24 m projecting white-framed rectangular bay/box window (Erker) on a +Y north wall
    (1:1 compare_03 right-edge & compare_05 left):
      - Bright-white PVC front casement + divided upper transom frame at y_face + proj_y
      - 0.24 m white-framed East (+X) and West (-X) side cheeks with narrow THA7WindowAtlasDE glass panes
      - Flat white horizontal top cap (ZERO black triangle roof!) & white underside apron slab."""
    xlo, xhi = min(x_east, x_west), max(x_east, x_west)
    za, zb = z_base + z0, z_base + z1
    yf = y_face + proj_y
    ft = 0.082
    z_tr = za + 0.61 * (zb - za)
    xm = 0.5 * (xlo + xhi)

    # Flat white horizontal top cap (ZERO black triangle roof!) & white bottom soffit apron
    ab.add_box((xlo - 0.032, y_face - 0.01, zb), (xhi + 0.032, yf + 0.034, zb + 0.072), white_mat)
    ab.add_box((xlo - 0.024, y_face - 0.01, za - 0.062), (xhi + 0.024, yf + 0.024, za), white_mat)

    # Front corner vertical PVC posts & horizontal bottom/top/transom white bars
    ab.add_box((xlo, yf - ft, za), (xlo + ft, yf + 0.006, zb), white_mat)
    ab.add_box((xhi - ft, yf - ft, za), (xhi, yf + 0.006, zb), white_mat)
    ab.add_box((xlo, y_face, za), (xlo + 0.048, y_face + 0.052, zb), white_mat)
    ab.add_box((xhi - 0.048, y_face, za), (xhi, y_face + 0.052, zb), white_mat)
    # Front horizontal & vertical white casement/transom bars
    ab.add_box((xlo, yf - 0.045, za), (xhi, yf + 0.006, za + ft), white_mat)
    ab.add_box((xlo, yf - 0.045, zb - ft), (xhi, yf + 0.006, zb), white_mat)
    ab.add_box((xlo + ft, yf - 0.038, z_tr - 0.036), (xhi - ft, yf + 0.008, z_tr + 0.036), white_mat)
    ab.add_box((xm - 0.038, yf - 0.038, za + ft), (xm + 0.038, yf + 0.008, z_tr - 0.036), white_mat)
    ab.add_box((xm - 0.028, yf - 0.038, z_tr + 0.036), (xm + 0.028, yf + 0.006, zb - ft), white_mat)

    # Side cheek top, bottom & transom white frame rails (0.24 m deep along Y)
    for x_c0, x_c1 in ((xlo, xlo + 0.048), (xhi - 0.048, xhi)):
        ab.add_box((x_c0, y_face + 0.01, za), (x_c1, yf, za + ft), white_mat)
        ab.add_box((x_c0, y_face + 0.01, zb - ft), (x_c1, yf, zb), white_mat)
        ab.add_box((x_c0, y_face + 0.04, z_tr - 0.030), (x_c1, yf - 0.04, z_tr + 0.030), white_mat)

    # Front dark reflective THA7WindowAtlasDE glass (+Y normal)
    u0, v0, u1, v1 = (0.594, 0.055, 0.654, 0.445)
    y_gl = yf - 0.022
    ab.add_quad(
        Vector((xhi - ft + 0.01, y_gl, za + ft - 0.01)),
        Vector((xlo + ft - 0.01, y_gl, za + ft - 0.01)),
        Vector((xlo + ft - 0.01, y_gl, zb - ft + 0.01)),
        Vector((xhi - ft + 0.01, y_gl, zb - ft + 0.01)),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
    )
    # Narrow side cheek THA7WindowAtlasDE glass panes: East (+X normal) & West (-X normal)
    yb_c = y_face + 0.045
    yf_c = yf - ft + 0.005
    if yf_c > yb_c + 0.02:
        x_ge = xhi - 0.018
        ab.add_quad(
            Vector((x_ge, yb_c, za + ft - 0.01)),
            Vector((x_ge, yf_c, za + ft - 0.01)),
            Vector((x_ge, yf_c, zb - ft + 0.01)),
            Vector((x_ge, yb_c, zb - ft + 0.01)),
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
        )
        x_gw = xlo + 0.018
        ab.add_quad(
            Vector((x_gw, yf_c, za + ft - 0.01)),
            Vector((x_gw, yb_c, za + ft - 0.01)),
            Vector((x_gw, yb_c, zb - ft + 0.01)),
            Vector((x_gw, yf_c, zb - ft + 0.01)),
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], tha7_mat,
        )


def _add_carl_bantzer_klinker_house(ab, ts, wx_c, wz_c, width_x, depth_z, h_eave, h_ridge, M, seed=5580):
    """Builds a dark red-brown Klinker brick gabled house along Carl-Bantzer-Str. with genuine 16.5 cm
    deep 3D recessed brick window reveals (Laibung), angled projecting sills, proud brick soldier-course
    lintels, slim off-white Dreh-Kipp casements & varied THA7WindowAtlasDE interior panes."""
    fl_specs = [0.94, 3.88] if h_eave >= 7.2 else [0.94]
    n_ops = []
    for fi, zf_w in enumerate(fl_specs):
        for ci, sgn_x in enumerate((-1.0, 1.0)):
            ux_mid = width_x * (0.5 - sgn_x * 0.26)
            n_ops.append({
                "x0": ux_mid - 0.76, "x1": ux_mid + 0.76, "z0": zf_w, "z1": zf_w + 1.56,
                "kind": "window", "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"],
                "frame_mat": M["WinOffWhite"], "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"],
                "recess": 0.165, "style": "asymmetric_2leaf", "seed": seed, "fi": fi, "ci": ci,
            })
    n_side_cols = 3 if depth_z >= 15.0 else 2
    w_ops, e_ops = [], []
    for fi, zf in enumerate(fl_specs):
        for ci in range(n_side_cols):
            ux0 = 1.85 + ci * 4.4
            for lst, sd in ((w_ops, seed + 11), (e_ops, seed + 23)):
                lst.append({
                    "x0": ux0, "x1": ux0 + 1.56, "z0": zf, "z1": zf + 1.52,
                    "kind": "window", "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"],
                    "frame_mat": M["WinOffWhite"], "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"],
                    "recess": 0.165, "style": "auto", "seed": sd, "fi": fi, "ci": ci,
                })
    c_b, x0_b, x1_b, y0_b, y1_b, ze_b, zr_b = _add_gabled_building_ns(
        ab, ts, wx_c, wz_c, width_x, depth_z, h_eave, h_ridge,
        M["DarkKlinker"], M["DarkRoof"], MAT_ANTHRACITE, MAT_GALV, add_verge=True,
        north_openings=n_ops, west_openings=w_ops, east_openings=e_ops, core_mat=M["GableSubtleAO"],
    )
    return c_b


# ==============================================================================
# 1. ZOB CARL-BANTZER-STRASSE SOUTH v11 ULTRA (Comments #3, #4 & #17!)
# ==============================================================================
def build_carl_bantzer_south_v11(T):
    clear_scene()
    ts = TerrainSampler400(723.2, 22.6)
    mats, M = _make_ultra_sector_mats("CB11", T, max_dim=512)
    extra = [
        ("DiagWoodFence", make_packed_img_mat("CB11_DiagWoodFence", T["woodfence"], roughness=0.86, spec=0.14)),
        ("EntryPaver",    upk.make_polyhaven_pbr_mat("CB11_EntryPaverPH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg", tint=(0.82, 0.83, 0.85), roughness=0.86, normal_strength=0.76, max_dim=512)),
        ("GardenGrass",   upk.make_polyhaven_pbr_mat("CB11_GardenGrassPH", "park_grass_diff.jpg", "park_grass_nor.jpg", tint=(0.82, 0.92, 0.72), roughness=0.94, normal_strength=0.68, max_dim=512)),
        ("PaleYellow",    upk.make_polyhaven_pbr_mat("CB11_PaleYellowPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg", tint=(0.98, 0.92, 0.73), roughness=0.87, normal_strength=0.58, max_dim=512)),
        ("WarmBrownClay", upk.make_polyhaven_pbr_mat("CB11_WarmBrownClayPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.48, 0.28, 0.21), roughness=0.82, normal_strength=0.84, max_dim=512)),
        ("WarmEaveWood",  make_solid_mat("CB11_WarmEaveWood",   (0.46, 0.27, 0.14), roughness=0.78, spec=0.16)),
        ("DarkKlinker",   _make_clean_nf_klinker_mat("CB11_NFKlinkerBrick", tint=(0.92, 0.87, 0.84))),
        # Subtle red-brown brick relief + deep recessed diamond-lattice shadow material
        ("DarkReliefBrk", make_solid_mat("CB11_DarkReliefBrick", (0.20, 0.092, 0.070), roughness=0.88, spec=0.12)),
        ("ErkerSpandrel", make_solid_mat("CB11_ErkerSpandrel",   (0.18, 0.115, 0.088), roughness=0.88, spec=0.10)),
        ("LatticeHoleAO", make_solid_mat("CB11_LatticeHoleAO",   (0.048, 0.022, 0.018), roughness=0.95, spec=0.05)),
        ("GableSubtleAO", make_solid_mat("CB11_GableSubtleAO",   (0.165, 0.074, 0.056), roughness=0.90, spec=0.10)),
        ("DarkWinFrame",  make_solid_mat("CB11_MutedDarkFrame",  (0.135, 0.120, 0.112), roughness=0.56, spec=0.24)),
        ("RollladenGrey", make_solid_mat("CB11_RollladenSlate",  (0.088, 0.096, 0.110), roughness=0.60, spec=0.22)),
        ("RetainWallBrk", _make_clean_nf_klinker_mat("CB11_NFRetainBrick")),
        ("CBAsphalt",     upk.make_polyhaven_pbr_mat("CB11_RoadAsphaltPH", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg", tint=(0.36, 0.38, 0.42), roughness=0.88, normal_strength=0.85, max_dim=384)),
        ("CBCurbLight",   upk.make_polyhaven_pbr_mat("CB11_SegmentedCurbPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", tint=(1.02, 1.05, 1.12), roughness=0.82, normal_strength=0.68, max_dim=384)),
        ("CBCurbJoint",   make_solid_mat("CB11_CurbJointDark",   (0.09, 0.09, 0.088), roughness=0.92, spec=0.08)),
        # Deep dark charcoal-navy interior glass contrast (low spec=0.16 & roughness=0.36 prevents unoccluded EEVEE sky-dome washout!)
        ("THA7",          twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24))),
        # Authentic muted olive-khaki SpandrelPanelDE matching 02_booth_closeup_sw.png yellow house stairwell!
        ("Spandrel",      twk.make_spandrel_material("SpandrelPanelDE", color=(0.17, 0.19, 0.11), roughness=0.66, metallic=0.03)),
        ("GarageDoor",    make_packed_img_mat("GarageDoorSteelDE", os.path.join(TEX_Z5, "z5_garage_door_steel.jpg"), roughness=0.50, spec=0.38)),
    ]
    eidx = extend_palette_with_custom(mats, [m for _, m in extra])
    for (k, _), i in zip(extra, eidx):
        M[k] = i

    archkit.set_default_tha7_materials(M["THA7"], M["Spandrel"])
    activate_ultra_3d_window_style(M["WinOffWhite"], M["StoneSill"], M["RedBrick"], M["RedBrick"])
    ab = ArchBuilder()

    # Exact live .fsb elevation sampler so CBAsphalt & GardenGrass sit +4.8..+5.8 cm ABOVE actual .fsb parking
    # polygons & +2.5 cm white mark_pos stall stripes (TerrainSampler400 was ~22 cm lower here!)
    fsb_cb = fsu.FSBSurfaceSampler([(401, 399), (401, 400), (402, 399), (402, 400)], 723.2, 22.6, roi=(638.0, 780.0, 1.0, 35.0))

    def _fsb_local(wx_p, wz_p, dz_lift=0.0):
        return Vector((wx_p - ts.anc_wx, -(wz_p - ts.anc_wz), (fsb_cb.hgt_at(wx_p, wz_p) - ts.anc_y) + dz_lift))

    # Exact .fsb-conforming green front-garden lawn across wx = 678..748.4, wz = 7.95..16.5
    # PLUS trackside-to-lane grass verge across wx = 678..748.4, wz = -4.6..0.95 (#47: ZERO grey parking stalls!)
    gx_lawn = [float(x) for x in range(678, 750, 2)]
    gz_lawn = [7.95, 9.2, 10.6, 12.2, 14.2, 16.5]
    for ix_l in range(len(gx_lawn) - 1):
        for iz_l in range(len(gz_lawn) - 1):
            xa_l, xb_l = gx_lawn[ix_l], gx_lawn[ix_l + 1]
            za_l, zb_l = gz_lawn[iz_l], gz_lawn[iz_l + 1]
            q00 = _fsb_local(xa_l, za_l, 0.058)
            q10 = _fsb_local(xb_l, za_l, 0.058)
            q11 = _fsb_local(xb_l, zb_l, 0.058)
            q01 = _fsb_local(xa_l, zb_l, 0.058)
            ab.add_quad(q01, q11, q10, q00,
                        [(xa_l / 2.4, zb_l / 2.4), (xb_l / 2.4, zb_l / 2.4),
                         (xb_l / 2.4, za_l / 2.4), (xa_l / 2.4, za_l / 2.4)], M["GardenGrass"])

    gz_verge_n = [-4.60, -2.80, -1.00, 0.94]
    for ix_vn in range(len(gx_lawn) - 1):
        for iz_vn in range(len(gz_verge_n) - 1):
            xa_v, xb_v = gx_lawn[ix_vn], gx_lawn[ix_vn + 1]
            za_v, zb_v = gz_verge_n[iz_vn], gz_verge_n[iz_vn + 1]
            q00 = _fsb_local(xa_v, za_v, 0.046)
            q10 = _fsb_local(xb_v, za_v, 0.046)
            q11 = _fsb_local(xb_v, zb_v, 0.046)
            q01 = _fsb_local(xa_v, zb_v, 0.046)
            ab.add_quad(q01, q11, q10, q00,
                        [(xa_v / 2.4, zb_v / 2.4), (xb_v / 2.4, zb_v / 2.4),
                         (xb_v / 2.4, za_v / 2.4), (xa_v / 2.4, za_v / 2.4)], M["GardenGrass"])

    # Rear courtyard paving strictly behind houses (wz >= 22.5); use 1.0 m step so sloped
    # landscape transitions (z=49..56, x=704..708) never produce >4 cm paver steps.
    add_terrain_surface_patch(ab, ts, 704.0, 22.5, 736.5, 34.5, M["EntryPaver"], uv_tile=2.2, step=1.0, z_lift=0.032, skirt=-0.50, border_kerb_mat=None)
    add_terrain_surface_patch(ab, ts, 732.0, 35.0, 761.0, 56.0, M["EntryPaver"], uv_tile=2.2, step=1.0, z_lift=0.035, skirt=-0.60, border_kerb_mat=MAT_CONCRETE)

    # Real .fsb-conforming dark-asphalt Carl-Bantzer-Strasse carriageway & footpath (wz = 0.92 .. 8.05, +4.8 cm above .fsb!)
    # Dense 0.5 m sampling across x=759..771 (FAHRBAHN drops 0.88 m over 10 m grade into Fitness apron) prevents
    # curb ribbon step artifacts; the rest stays 2 m.
    cb_xs = [float(x) for x in range(642, 759)] + [759.0 + 0.5 * k for k in range(0, 25)] + [float(x) for x in range(772, 777, 2)]
    z_rd_edge = 0.92
    z_curb_n = 6.35
    z_curb_s = 6.52
    z_path_s = 8.05
    for i in range(len(cb_xs) - 1):
        xa, xb = cb_xs[i], cb_xs[i + 1]
        p_r0 = _fsb_local(xa, z_rd_edge, 0.044)
        p_r1 = _fsb_local(xb, z_rd_edge, 0.044)
        p_cn0 = _fsb_local(xa, z_curb_n, 0.048)
        p_cn1 = _fsb_local(xb, z_curb_n, 0.048)
        ab.add_quad(p_cn0, p_cn1, p_r1, p_r0,
                    [(xa * 0.35, 0.0), (xb * 0.35, 0.0), (xb * 0.35, 0.55), (xa * 0.35, 0.55)], M["CBAsphalt"])
        p_ct0 = _fsb_local(xa, z_curb_n, 0.112)
        p_ct1 = _fsb_local(xb, z_curb_n, 0.112)
        p_cs0 = _fsb_local(xa, z_curb_s, 0.115)
        p_cs1 = _fsb_local(xb, z_curb_s, 0.115)
        ab.add_quad(p_ct0, p_ct1, p_cn1, p_cn0, [(0, 0), ((xb - xa) * 0.6, 0), ((xb - xa) * 0.6, 0.12), (0, 0.12)], M["CBCurbLight"])
        ab.add_quad(p_cs0, p_cs1, p_ct1, p_ct0, [(0, 0), ((xb - xa) * 0.6, 0), ((xb - xa) * 0.6, 0.18), (0, 0.18)], M["CBCurbLight"])
        p_ps0 = _fsb_local(xa, z_path_s, 0.118)
        p_ps1 = _fsb_local(xb, z_path_s, 0.118)
        ab.add_quad(p_ps0, p_ps1, p_cs1, p_cs0,
                    [(xa * 0.35, 0.0), (xb * 0.35, 0.0), (xb * 0.35, 0.55), (xa * 0.35, 0.55)], M["CBAsphalt"])
        ab.add_quad(p_cn0 - Vector((0, 0, 0.38)), p_cn1 - Vector((0, 0, 0.38)), p_cn1, p_cn0,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["CBCurbJoint"])
    jx_cb = 643.0
    while jx_cb <= 774.5:
        jc_n = _fsb_local(jx_cb, z_curb_n, 0.114)
        jc_s = _fsb_local(jx_cb, z_curb_s, 0.117)
        jc_b = _fsb_local(jx_cb, z_curb_n - 0.004, 0.044)
        # Clamp vertical joint cap to the actual nearby ribbon surface (fsb hgt already sampled at wx)
        # so horizontal joint bars never bridge across sloped curb transitions at x=759..771.
        y_top_n = _fsb_local(jx_cb, z_curb_n, 0.112).z
        y_top_s = _fsb_local(jx_cb, z_curb_s, 0.115).z
        jc_n.z = min(jc_n.z, y_top_n + 0.003)
        jc_s.z = min(jc_s.z, y_top_s + 0.003)
        jc_b.z = min(jc_b.z, y_top_n - 0.06)
        ab.add_quad(jc_s - Vector((0.009, 0, 0)), jc_s + Vector((0.009, 0, 0)),
                    jc_n + Vector((0.009, 0, 0)), jc_n - Vector((0.009, 0, 0)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["CBCurbJoint"])
        ab.add_quad(jc_n - Vector((0.009, 0, 0)), jc_n + Vector((0.009, 0, 0)),
                    jc_b + Vector((0.009, 0, 0)), jc_b - Vector((0.009, 0, 0)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["CBCurbJoint"])
        ab.add_box((jc_s.x - 0.010, min(jc_s.y, jc_b.y) - 0.02, min(y_top_s, y_top_n) - 0.38),
                   (jc_s.x + 0.010, max(jc_n.y, jc_b.y) + 0.02, min(jc_s.z, jc_n.z) - 0.002), M["CBCurbJoint"])
        jx_cb += 1.00

    # Low red-brick garden wall strictly in front of Yellow 4F house (wx = 723.8 .. 736.5)
    rw_p0 = _fsb_local(723.8, 8.55)
    rw_p1 = _fsb_local(736.5, 8.60)
    ab.add_box((rw_p0.x, rw_p0.y - 0.15, rw_p0.z - 0.65), (rw_p1.x, rw_p0.y + 0.15, rw_p0.z + 0.68), M["RetainWallBrk"], uv_scale=1.6)
    ab.add_box((rw_p0.x - 0.03, rw_p0.y - 0.18, rw_p0.z + 0.68), (rw_p1.x + 0.03, rw_p0.y + 0.18, rw_p0.z + 0.75), MAT_CONCRETE)

    # ------------------------------------------------------------------
    # A1. 4-STORY CREAM-YELLOW GABLED APARTMENT BUILDING (wx = 724.0..736.4, wz = 10.6..26.6)
    #     Upgraded w/ TRUE 16.5 cm deep 3D recessed plaster reveals (Laibung), angled projecting sills,
    #     slim 4 cm weathered off-white Dreh-Kipp casements & varied THA7WindowAtlasDE interiors!
    # ------------------------------------------------------------------
    w_yel, d_yel = 12.4, 16.0
    sw_w = 2.18
    sw_u0, sw_u1 = (w_yel - sw_w) * 0.5, (w_yel + sw_w) * 0.5
    yel_n_ops = []
    # Central recessed stairwell spandrels & 3-part slim off-white stairwell windows (u along North wall from East x1 -> West x0)
    for z_sp0, z_sp1 in [(2.28, 3.38), (4.66, 6.20), (7.50, 9.02), (10.22, 11.04)]:
        pass
    for idx_sp, (z_sp0, z_sp1) in enumerate([(0.65, 2.05), (3.38, 4.66), (6.20, 7.50), (9.02, 10.22)]):
        yel_n_ops.append({
            "x0": sw_u0, "x1": sw_u1, "z0": z_sp0, "z1": z_sp1, "kind": "spandrel",
            "reveal_mat": M["RevealAO"], "spandrel_mat": M["Spandrel"], "recess": 0.13,
        })
    for fi_sw, (z_w0, z_w1) in enumerate([(2.05, 3.38), (4.66, 6.20), (7.50, 9.02), (10.22, 11.04)]):
        yel_n_ops.append({
            "x0": sw_u0, "x1": sw_u1, "z0": z_w0, "z1": z_w1, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["RevealAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"] if fi_sw == 0 else None, "recess": 0.155,
            "style": "stairwell_3part", "seed": 5501, "fi": fi_sw, "ci": 1,
        })
    # East column (u_c = 2.65 from East edge x1_y -> left of stairwell in compare_03): 2-leaf Dreh-Kipp recessed 16.5 cm!
    for fi_e, (zw_apt, wh_apt) in enumerate(((3.72, 1.14), (6.48, 1.14), (9.22, 1.08))):
        yel_n_ops.append({
            "x0": 2.65 - 0.68, "x1": 2.65 + 0.68, "z0": zw_apt, "z1": zw_apt + wh_apt, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["RevealAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "recess": 0.165, "style": "asymmetric_2leaf",
            "seed": 5503, "fi": fi_e + 1, "ci": 0,
        })
    # West column (u_c = w_yel - 2.48 = 9.92 from East edge -> right of stairwell in compare_03): staggered WC windows!
    for fi_w, zw_wc in enumerate((4.02, 6.75, 9.40)):
        yel_n_ops.append({
            "x0": (w_yel - 2.48) - 0.34, "x1": (w_yel - 2.48) + 0.34, "z0": zw_wc, "z1": zw_wc + 0.80,
            "kind": "window", "tha7_mat": M["THA7"], "reveal_mat": M["RevealAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "recess": 0.165, "style": "single_leaf",
            "seed": 5507, "fi": fi_w + 1, "ci": 2,
        })
    # Side (West & East) true 17 cm recessed 3D window lists for Yellow 4F
    yel_w_ops, yel_e_ops = [], []
    for fi_s in range(1, 4):
        zf_s = 1.05 + fi_s * 2.80
        for ci_s in range(4):
            ux0 = 1.5 + ci_s * 3.55
            for lst_s, sd_s in ((yel_w_ops, 5510), (yel_e_ops, 5520)):
                lst_s.append({
                    "x0": ux0, "x1": ux0 + 1.72, "z0": zf_s, "z1": zf_s + 1.32, "kind": "window",
                    "tha7_mat": M["THA7"], "reveal_mat": M["RevealAO"], "frame_mat": M["WinOffWhite"],
                    "sill_mat": M["StoneSill"], "recess": 0.17, "style": "asymmetric_2leaf",
                    "seed": sd_s, "fi": fi_s, "ci": ci_s,
                })

    c_y, x0_y, x1_y, y0_y, y1_y, ze_y, zr_y = _add_gabled_building_ns(
        ab, ts, 730.0, 16.9, w_yel, d_yel, 11.75, 15.85,
        M["PaleYellow"], M["WarmBrownClay"], M["DarkWinFrame"], MAT_GALV,
        north_openings=yel_n_ops, west_openings=yel_w_ops, east_openings=yel_e_ops, core_mat=M["RevealAO"],
    )
    # Warm ochre-wood eave soffit trim along West overhang (1:1 zoom_real_c3_houses.png between yellow & red houses!)
    ab.add_box((x0_y - 0.54, y0_y - 0.45, ze_y - 0.42), (x0_y + 0.02, y1_y + 0.48, ze_y - 0.24), M["WarmEaveWood"])
    # Red-brown Klinker brick ground-floor Sockel/EG (z = -1.5 .. 2.28 m) w/ true cut-out 16.5 cm 3D recessed EG windows!
    sock_ops = [
        {"x0": 2.65 - 0.68, "x1": 2.65 + 0.68, "z0": 0.85, "z1": 1.98, "kind": "window",
         "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
         "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.165,
         "style": "asymmetric_2leaf", "seed": 5509, "fi": 0, "ci": 0},
        {"x0": (w_yel - 2.48) - 0.34, "x1": (w_yel - 2.48) + 0.34, "z0": 1.24, "z1": 2.02, "kind": "window",
         "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
         "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.165,
         "style": "single_leaf", "seed": 5511, "fi": 0, "ci": 2},
    ]
    _build_cut_facade_rect_with_3d_windows(
        ab, Vector((x1_y + 0.02, y1_y + 0.024, c_y.z)), Vector((-1.0, 0.0, 0.0)),
        w_yel + 0.04, -1.5, 2.28, M["DarkKlinker"], 2.0, sock_ops,
    )
    ab.add_box((x0_y - 0.02, y0_y - 0.02, c_y.z - 1.5), (x0_y + 0.02, y1_y + 0.024, c_y.z + 2.28), M["DarkKlinker"], uv_scale=2.0)
    ab.add_box((x1_y - 0.02, y0_y - 0.02, c_y.z - 1.5), (x1_y + 0.02, y1_y + 0.024, c_y.z + 2.28), M["DarkKlinker"], uv_scale=2.0)

    # Projecting light-grey concrete side balconies + rear ochre wing along East long facade (zoom_real_c3_houses.png left!)
    for zb_fl in (3.48, 6.24, 9.00):
        ab.add_box((x1_y, y1_y - 4.6, c_y.z + zb_fl), (x1_y + 1.08, y1_y - 1.5, c_y.z + zb_fl + 0.18), M["LightGrey"])
        ab.add_box((x1_y + 0.96, y1_y - 4.6, c_y.z + zb_fl + 0.18), (x1_y + 1.08, y1_y - 1.5, c_y.z + zb_fl + 1.02), M["LightGrey"])
        ab.add_box((x1_y, y1_y - 1.62, c_y.z + zb_fl + 0.18), (x1_y + 1.08, y1_y - 1.5, c_y.z + zb_fl + 1.02), M["LightGrey"])
    ab.add_box((x1_y - 0.2, y0_y - 4.2, c_y.z - 1.5), (x1_y + 2.6, y0_y + 3.5, c_y.z + 9.2), M["SoftOchre"], skip_faces=("bottom",))
    ab.add_box((c_y.x - 1.32, y1_y, c_y.z + 1.88), (c_y.x + 1.32, y1_y + 0.92, c_y.z + 2.03), MAT_CONCRETE)

    # ------------------------------------------------------------------
    # A2. STEPPED-BACK RED-BRICK GABLE HOUSE + TALLER REAR TILED ROOF (#23 & #47!)
    #     1:1 Cross-Camera Triangulated Alignment (compare_03 & compare_05 simultaneously!) +
    #     TRUE 16.5-18 cm 3D recessed brick reveals (Laibung), angled projecting stone/brick sills,
    #     proud brick soldier-course lintels, slim 4 cm weathered off-white Dreh-Kipp casements &
    #     varied THA7WindowAtlasDE interior curtains/blinds/rooms:
    #     - Spans wx = 705.0 .. 724.0 (w = 19.0 m, meeting Yellow 4F West wall cleanly at wx = 724.0!)
    #     - Gable ridge at wx_ridge = 716.75, Erker at wx = 716.25, Rautengitter at wx = 716.50 ->
    #       BOTH fully visible inside compare_03 right edge (#23) AND centered left of tram in compare_05 (#47)!
    # ------------------------------------------------------------------
    wx_rb_w, wx_rb_e = 702.8, 723.8
    wx_rb_c = 0.5 * (wx_rb_w + wx_rb_e)  # 713.3
    wz_rb_n, wz_rb_s = 11.6, 27.6
    wz_rb_c = 0.5 * (wz_rb_n + wz_rb_s)  # 19.6
    w_rb = wx_rb_e - wx_rb_w             # 21.0 m
    d_rb = wz_rb_s - wz_rb_n             # 16.0 m
    h_eave_rb = 7.65
    h_ridge_rb = 12.45

    c_r = ts.to_local(wx_rb_c, wz_rb_c)
    x0_r, x1_r = c_r.x - w_rb * 0.5, c_r.x + w_rb * 0.5
    y0_r, y1_r = c_r.y - d_rb * 0.5, c_r.y + d_rb * 0.5
    zb_r = c_r.z - 2.4
    ze_r = c_r.z + h_eave_rb
    zr_r = c_r.z + h_ridge_rb
    x_ridge_r = ts.to_local(715.60, wz_rb_c).x

    # Helper converting world wx on North red-brick facade (+Y outward, origin at East corner x1_r, u_dir=(-1,0,0))
    def _u_rb(wx_val):
        return x1_r - ts.to_local(wx_val, wz_rb_c).x

    # Build list of TRUE 16.5-18 cm deep cut-out 3D window openings on the North Red-Brick Facade:
    rb_n_ops = []
    # 1) Ground-floor (EG) 2-leaf Dreh-Kipp window directly beneath Erker (wx = 715.10)
    u_erk = _u_rb(715.10)
    rb_n_ops.append({
        "x0": u_erk - 0.68, "x1": u_erk + 0.68, "z0": 0.92, "z1": 2.34, "kind": "window",
        "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
        "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.165,
        "style": "asymmetric_2leaf", "seed": 5541, "fi": 0, "ci": 1,
    })
    # 2) ONE column of compact single-leaf recessed off-white WC windows just East of Erker (wx = 717.45, EG/1.OG/2.OG!)
    u_nar = _u_rb(717.45)
    for fi_nw, (z0_nw, z1_nw) in enumerate(((1.20, 2.16), (3.84, 4.82), (6.28, 7.22))):
        rb_n_ops.append({
            "x0": u_nar - 0.31, "x1": u_nar + 0.31, "z0": z0_nw, "z1": z1_nw, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.165,
            "style": "single_leaf", "seed": 5543, "fi": fi_nw, "ci": 0,
        })
    # 3) EAST FIELD: ZERO 2.OG windows (clean solid NF brick under east roof slope!); one lower EG/1.OG column at wx = 720.8!
    u_ec = _u_rb(720.80)
    for fi_ec, (z0_ec, z1_ec) in enumerate(((0.95, 2.22), (3.62, 4.86))):
        rb_n_ops.append({
            "x0": u_ec - 0.56, "x1": u_ec + 0.56, "z0": z0_ec, "z1": z1_ec, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.17,
            "style": "asymmetric_2leaf", "seed": 5545, "fi": fi_ec, "ci": 3,
        })
    # 4) WEST FIELD (right of Erker in compare_05, wx = 709.95 & 706.15): Deeply recessed 18 cm 2-leaf Oberlicht Dreh-Kipp windows!
    u_w1 = _u_rb(709.95)
    for fi_w1, (z0_w1, z1_w1) in enumerate(((0.95, 2.24), (3.54, 4.90), (5.92, 7.16))):
        rb_n_ops.append({
            "x0": u_w1 - 0.72, "x1": u_w1 + 0.72, "z0": z0_w1, "z1": z1_w1, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.18,
            "style": "oberlicht_2leaf", "seed": 5547, "fi": fi_w1, "ci": 2,
        })
    u_w2 = _u_rb(706.15)
    for fi_w2, (z0_w2, z1_w2) in enumerate(((0.95, 2.22), (3.54, 4.86))):
        rb_n_ops.append({
            "x0": u_w2 - 0.62, "x1": u_w2 + 0.62, "z0": z0_w2, "z1": z1_w2, "kind": "window",
            "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
            "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.17,
            "style": "oberlicht_2leaf", "seed": 5549, "fi": fi_w2, "ci": 4,
        })

    # Recessed dark brick interior core + true grid-cut North, West, East & South brick walls!
    ab.add_box((x0_r + 0.26, y0_r + 0.26, zb_r), (x1_r - 0.26, y1_r - 0.26, ze_r - 0.10),
               M["GableSubtleAO"], skip_faces=("bottom",))
    _build_cut_facade_rect_with_3d_windows(
        ab, Vector((x1_r, y1_r, c_r.z)), Vector((-1.0, 0.0, 0.0)), w_rb, -2.4, h_eave_rb, M["DarkKlinker"], 2.0, rb_n_ops,
    )
    rb_w_ops, rb_e_ops = [], []
    for fi_rs, zf_rs in enumerate([0.95, 3.54, 6.00]):
        for ci_rs in range(3):
            ux_rs = 1.8 + ci_rs * 4.2
            for lst_rs, sd_rs in ((rb_w_ops, 5550), (rb_e_ops, 5560)):
                lst_rs.append({
                    "x0": ux_rs, "x1": ux_rs + 1.48, "z0": zf_rs, "z1": zf_rs + 1.36, "kind": "window",
                    "tha7_mat": M["THA7"], "reveal_mat": M["GableSubtleAO"], "frame_mat": M["WinOffWhite"],
                    "sill_mat": M["StoneSill"], "lintel_mat": M["BrickLintel"], "recess": 0.17,
                    "style": "asymmetric_2leaf", "seed": sd_rs, "fi": fi_rs, "ci": ci_rs,
                })
    _build_cut_facade_rect_with_3d_windows(
        ab, Vector((x0_r, y1_r, c_r.z)), Vector((0.0, -1.0, 0.0)), d_rb, -2.4, h_eave_rb, M["DarkKlinker"], 2.0, rb_w_ops,
    )
    _build_cut_facade_rect_with_3d_windows(
        ab, Vector((x1_r, y0_r, c_r.z)), Vector((0.0, 1.0, 0.0)), d_rb, -2.4, h_eave_rb, M["DarkKlinker"], 2.0, rb_e_ops,
    )
    archkit._add_face_quad(
        ab, Vector((x0_r, y0_r, c_r.z)), Vector((1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)),
        0.0, w_rb, -2.4, h_eave_rb, 0.0, M["DarkKlinker"], 2.0,
    )

    u_ridge_frac = (x_ridge_r - x0_r) / 2.0
    ab.add_poly(
        [Vector((x1_r, y1_r, ze_r)), Vector((x0_r, y1_r, ze_r)), Vector((x_ridge_r, y1_r, zr_r))],
        [(w_rb / 2.0, 0.0), (0.0, 0.0), (u_ridge_frac, (h_ridge_rb - h_eave_rb) / 2.0)],
        M["DarkKlinker"],
    )
    ab.add_poly(
        [Vector((x0_r, y0_r, ze_r)), Vector((x1_r, y0_r, ze_r)), Vector((x_ridge_r, y0_r, zr_r))],
        [(0.0, 0.0), (w_rb / 2.0, 0.0), (u_ridge_frac, (h_ridge_rb - h_eave_rb) / 2.0)],
        M["DarkKlinker"],
    )

    # Warm dark reddish-brown clay roof slopes + slim dark brown verge trim (1:1 zoom_real_c3_houses.png!)
    ov_r = 0.44
    z_ov_w = ze_r - 0.28
    z_ov_e = ze_r - 0.28
    u_roof_rb = (d_rb + 2.0 * ov_r) / 2.4
    v_roof_w = math.hypot((x_ridge_r - (x0_r - ov_r)), zr_r - z_ov_w) / 2.4
    v_roof_e = math.hypot(((x1_r + ov_r) - x_ridge_r), zr_r - z_ov_e) / 2.4
    ab.add_quad(
        Vector((x0_r - ov_r, y1_r + ov_r, z_ov_w)), Vector((x0_r - ov_r, y0_r - ov_r, z_ov_w)),
        Vector((x_ridge_r, y0_r - ov_r, zr_r)), Vector((x_ridge_r, y1_r + ov_r, zr_r)),
        [(0, 0), (u_roof_rb, 0), (u_roof_rb, v_roof_w), (0, v_roof_w)], M["WarmBrownClay"],
    )
    ab.add_quad(
        Vector((x1_r + ov_r, y0_r - ov_r, z_ov_e)), Vector((x1_r + ov_r, y1_r + ov_r, z_ov_e)),
        Vector((x_ridge_r, y1_r + ov_r, zr_r)), Vector((x_ridge_r, y0_r - ov_r, zr_r)),
        [(0, 0), (u_roof_rb, 0), (u_roof_rb, v_roof_e), (0, v_roof_e)], M["WarmBrownClay"],
    )
    for y_in_g, y_out_g, flip_g in ((y1_r, y1_r + ov_r, False), (y0_r, y0_r - ov_r, True)):
        p_li = Vector((x0_r - ov_r, y_in_g, z_ov_w - 0.03))
        p_lo = Vector((x0_r - ov_r, y_out_g, z_ov_w - 0.03))
        p_ti = Vector((x_ridge_r, y_in_g, zr_r - 0.03))
        p_to = Vector((x_ridge_r, y_out_g, zr_r - 0.03))
        p_ri = Vector((x1_r + ov_r, y_in_g, z_ov_e - 0.03))
        p_ro = Vector((x1_r + ov_r, y_out_g, z_ov_e - 0.03))
        if not flip_g:
            ab.add_quad(p_li, p_lo, p_to, p_ti, [(0, 0), (1, 0), (1, 3), (0, 3)], M["DarkWinFrame"])
            ab.add_quad(p_ti, p_to, p_ro, p_ri, [(0, 0), (1, 0), (1, 2), (0, 2)], M["DarkWinFrame"])
        else:
            ab.add_quad(p_lo, p_li, p_ti, p_to, [(0, 0), (1, 0), (1, 3), (0, 3)], M["DarkWinFrame"])
            ab.add_quad(p_to, p_ti, p_ri, p_ro, [(0, 0), (1, 0), (1, 2), (0, 2)], M["DarkWinFrame"])
        for pa_v, pb_v in ((Vector((x0_r - ov_r, y_out_g, z_ov_w)), Vector((x_ridge_r, y_out_g, zr_r))),
                           (Vector((x_ridge_r, y_out_g, zr_r)), Vector((x1_r + ov_r, y_out_g, z_ov_e)))):
            ab.add_quad(pa_v - Vector((0, 0, 0.11)), pb_v - Vector((0, 0, 0.11)),
                        pb_v + Vector((0, 0, 0.03)), pa_v + Vector((0, 0, 0.03)),
                        [(0, 0), (3, 0), (3, 0.3), (0, 0.3)], M["DarkWinFrame"])
    ab.add_box((x_ridge_r - 0.11, y0_r - ov_r, zr_r - 0.06), (x_ridge_r + 0.11, y1_r + ov_r, zr_r + 0.07), M["WarmBrownClay"])
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (x0_r - ov_r, y0_r - ov_r), (x0_r - ov_r, y1_r + ov_r), z_ov_w - 0.03, c_r.z - 0.4, MAT_GALV, downspout_end=1)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (x1_r + ov_r, y0_r - ov_r), (x1_r + ov_r, y1_r + ov_r), z_ov_e - 0.03, c_r.z - 0.4, MAT_GALV, downspout_end=1)

    # Taller rear stepped dark brown-red clay-tiled roof block behind front red-brick gable (1:1 zoom_real_c3_houses.png & .fsb h=17.89m!)
    c_rr, x0_rr, x1_rr, y0_rr, y1_rr, ze_rr, zr_rr = _add_gabled_building_ns(
        ab, ts, 717.4, 23.4, 11.4, 10.6, 12.4, 17.85,
        M["DarkKlinker"], M["WarmBrownClay"], M["DarkWinFrame"], MAT_GALV, core_mat=M["GableSubtleAO"],
    )
    for dy_sk in (1.4, 3.3):
        ab.add_box((c_rr.x - 3.0, y1_rr - dy_sk - 0.45, ze_rr + 2.45),
                   (c_rr.x - 2.0, y1_rr - dy_sk + 0.45, ze_rr + 3.15), M["DarkWinFrame"])

    # 1. Crisp 9x7 rectangular brick Rautengitter (1.52 x 0.98 m, ZERO attic vent squares above it!)
    #    Centered at wx = 715.35, z = 8.85..9.83 m directly above the Erker's clay-tiled hipped hood!
    rg_cx = ts.to_local(715.35, wz_rb_c).x
    rg_cz = c_r.z + 9.35
    for dr_i in range(-3, 4):
        for dc_i in range(-4, 5):
            if (dr_i + dc_i) % 2 == 0:
                vx_g = rg_cx + dc_i * 0.172
                vz_g = rg_cz + dr_i * 0.145
                ab.add_box((vx_g - 0.066, y1_r + 0.002, vz_g - 0.054),
                           (vx_g + 0.066, y1_r + 0.026, vz_g + 0.054), M["DarkReliefBrk"])
                ab.add_quad(
                    Vector((vx_g + 0.054, y1_r + 0.031, vz_g - 0.044)),
                    Vector((vx_g - 0.054, y1_r + 0.031, vz_g - 0.044)),
                    Vector((vx_g - 0.054, y1_r + 0.031, vz_g + 0.044)),
                    Vector((vx_g + 0.054, y1_r + 0.031, vz_g + 0.044)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["LatticeHoleAO"],
                )

    # 2. PROMINENT 2-STORY 3-FACETED POLYGONAL BAY WINDOW (ERKER) at wx = 715.10
    #    Upgraded w/ slim 4.2 cm weathered off-white Dreh-Kipp casements & realistic THA7WindowAtlasDE
    #    sheer curtains & sky reflection gradient (1:1 10_tram_crossing_feb2022.png & compare_03 right!)
    erk_cx = ts.to_local(715.10, wz_rb_c).x
    ew0, ef0, ef1, ew1 = erk_cx - 1.06, erk_cx - 0.66, erk_cx + 0.66, erk_cx + 1.06
    y_ef = y1_r + 0.48
    z_e_base = c_r.z
    m_ewin = M["WinOffWhite"]

    ab.add_poly(
        [Vector((ew1 + 0.03, y1_r, z_e_base + 3.46)), Vector((ef1 + 0.02, y_ef + 0.02, z_e_base + 3.46)),
         Vector((ef0 - 0.02, y_ef + 0.02, z_e_base + 3.46)), Vector((ew0 - 0.03, y1_r, z_e_base + 3.46))],
        [(0, 0), (0.3, 0.5), (1.7, 0.5), (2.0, 0)], M["ErkerSpandrel"],
    )
    # Dark interior backing inside 2-story Erker so recessed panes have true interior depth
    ab.add_box((ef0 + 0.04, y1_r + 0.02, z_e_base + 3.50), (ef1 - 0.04, y_ef - 0.10, z_e_base + 7.62), M["GableSubtleAO"])

    for mx_e, my_e in ((ew0 + 0.03, y1_r + 0.03), (ef0, y_ef - 0.025), (ef1, y_ef - 0.025), (ew1 - 0.03, y1_r + 0.03)):
        ab.add_box((mx_e - 0.028, my_e - 0.028, z_e_base + 3.46), (mx_e + 0.028, my_e + 0.028, z_e_base + 5.04), m_ewin)
        ab.add_box((mx_e - 0.028, my_e - 0.028, z_e_base + 5.04), (mx_e + 0.028, my_e + 0.028, z_e_base + 5.98), M["ErkerSpandrel"])
        ab.add_box((mx_e - 0.028, my_e - 0.028, z_e_base + 5.98), (mx_e + 0.028, my_e + 0.028, z_e_base + 7.66), m_ewin)

    # Front facet of Erker (+Y outward => origin=(ef1, y_ef, z_e_base), u_dir=(-1,0,0)):
    # 7 cm recessed slim 4 cm off-white asymmetric Dreh-Kipp casements w/ real THA7 curtains & sky sheen!
    fw_ef = ef1 - ef0
    for fi_ef, (zf0_e, zf1_e) in enumerate(((3.46, 5.04), (5.98, 7.66))):
        add_true_3d_drehkipp_window_in_reveal(
            ab, Vector((ef1, y_ef, z_e_base)), Vector((-1.0, 0.0, 0.0)),
            0.03, fw_ef - 0.03, zf0_e, zf1_e,
            tha7_mat=M["THA7"], reveal_mat=m_ewin, frame_mat=m_ewin, sill_mat=M["StoneSill"],
            recess=0.075, style="oberlicht_2leaf", lintel_mat=None, seed=5571, floor_idx=fi_ef + 1, col_idx=1,
        )

    facets_3 = [
        ((ew0, y1_r), (ef0, y_ef)),
        ((ef0, y_ef), (ef1, y_ef)),
        ((ef1, y_ef), (ew1, y1_r)),
    ]
    for fi_e, ((fxa, fya), (fxb, fyb)) in enumerate(facets_3):
        ab.add_quad(
            Vector((fxb, fyb, z_e_base + 5.04)), Vector((fxa, fya, z_e_base + 5.04)),
            Vector((fxa, fya, z_e_base + 5.98)), Vector((fxb, fyb, z_e_base + 5.98)),
            [(0, 0), (1, 0), (1, 0.6), (0, 0.6)], M["ErkerSpandrel"],
        )
        if fi_e in (0, 2):
            seg_v = Vector((fxb - fxa, fyb - fya, 0.0))
            seg_L = seg_v.length
            # Outward normal for facets_3 goes +Y; u_dir = (fxa->fxb) reversed so u_dir x Z_up points outward (+Y)!
            u_fc = Vector((fxa - fxb, fya - fyb, 0.0)).normalized()
            orig_fc = Vector((fxb, fyb, z_e_base))
            for idx_sf, (zf0_e, zf1_e) in enumerate(((3.46, 5.04), (5.98, 7.66))):
                add_true_3d_drehkipp_window_in_reveal(
                    ab, orig_fc, u_fc, 0.03, seg_L - 0.03, zf0_e, zf1_e,
                    tha7_mat=M["THA7"], reveal_mat=m_ewin, frame_mat=m_ewin, sill_mat=M["StoneSill"],
                    recess=0.065, style="single_leaf", lintel_mat=None, seed=5575 + fi_e, floor_idx=idx_sf + 1, col_idx=fi_e,
                )

    # Sloped warm reddish-brown clay-tiled 3-sided hipped hood capping the 2-story Erker (z = 7.66..8.32 m)
    ov_eh = 0.14
    zh0, zh1 = z_e_base + 7.76, z_e_base + 8.32
    for (fxa, fya), (fxb, fyb) in facets_3:
        ab.add_quad(
            Vector((fxb, fyb, z_e_base + 7.66)), Vector((fxa, fya, z_e_base + 7.66)),
            Vector((fxa, fya, zh0)), Vector((fxb, fyb, zh0)),
            [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["DarkWinFrame"],
        )
    hw0 = Vector((ew0 - ov_eh, y1_r - 0.02, zh0))
    hf0 = Vector((ef0 - ov_eh * 0.7, y_ef + ov_eh, zh0))
    hf1 = Vector((ef1 + ov_eh * 0.7, y_ef + ov_eh, zh0))
    hw1 = Vector((ew1 + ov_eh, y1_r - 0.02, zh0))
    hr0 = Vector((ef0 + 0.14, y1_r + 0.01, zh1))
    hr1 = Vector((ef1 - 0.14, y1_r + 0.01, zh1))
    ab.add_quad(hf1, hf0, hr0, hr1, [(0, 0), (1.3, 0), (1.0, 0.6), (0.3, 0.6)], M["WarmBrownClay"])
    ab.add_poly([hf0, hw0, hr0], [(0, 0), (0.6, 0), (0.3, 0.6)], M["WarmBrownClay"])
    ab.add_poly([hw1, hf1, hr1], [(0, 0), (0.6, 0), (0.3, 0.6)], M["WarmBrownClay"])
    ab.add_poly([hw0, hf0, hf1, hw1], [(0, 0), (0.3, 0.5), (1.7, 0.5), (2.0, 0)], M["DarkWinFrame"])
    for pa_h, pb_h in ((hw0, hf0), (hf0, hf1), (hf1, hw1)):
        ab.add_quad(pb_h - Vector((0, 0, 0.07)), pa_h - Vector((0, 0, 0.07)), pa_h, pb_h,
                    [(0, 0), (1, 0), (1, 0.15), (0, 0.15)], M["DarkWinFrame"])

    # Slim French-balcony safety guardrail across recessed West loggia windows (wx = 709.95, 1.OG & 2.OG)
    xm_w1 = ts.to_local(709.95, wz_rb_c).x
    for z0_w1 in (3.54, 5.92):
        ab.add_box((xm_w1 - 0.74, y1_r - 0.03, z_e_base + z0_w1 + 0.34),
                   (xm_w1 + 0.74, y1_r + 0.03, z_e_base + z0_w1 + 0.39), M["StoneSill"])

    # Modern curved dark streetlamp on Carl-Bantzer-Strasse sidewalk in front of west half (wx = 708.6, wz = 7.35, 1:1 compare_05!)
    p_sl = _fsb_local(708.6, 7.35, 0.11)
    ab.add_cyl(p_sl - Vector((0, 0, 1.20)), p_sl + Vector((0, 0, 4.95)), 0.052, 0.040, 8, MAT_ANTHRACITE)
    ab.add_cyl(p_sl + Vector((0, 0, 4.95)), p_sl + Vector((0.0, 0.62, 5.20)), 0.036, 0.028, 8, MAT_ANTHRACITE)
    ab.add_box((p_sl.x - 0.10, p_sl.y + 0.52, p_sl.z + 5.16), (p_sl.x + 0.10, p_sl.y + 1.15, p_sl.z + 5.24), MAT_GALV)
    ab.add_box((p_sl.x - 0.08, p_sl.y + 0.56, p_sl.z + 5.14), (p_sl.x + 0.08, p_sl.y + 1.10, p_sl.z + 5.165), M["LampLED"])

    # ------------------------------------------------------------------
    # B. CARL-BANTZER-STRASSE EAST & FAR-SOUTH SETBACK RESIDENTIAL HOUSES
    #    - Setback bungalow kept low & far south (wx=685.5, wz=42.5, h_ridge=4.6 m) so ZERO dark roof
    #      or chimney intrudes into the open tree corridor left of the tram in compare_05 (#47)!
    # ------------------------------------------------------------------
    _add_carl_bantzer_klinker_house(ab, ts, 764.0, 32.5, 11.2, 13.0, 5.4, 8.3, M, seed=5580)
    _add_carl_bantzer_klinker_house(ab, ts, 685.5, 42.5, 9.2, 9.8, 3.0, 4.6, M, seed=5592)

    # Rear south-row residential buildings
    add_3d_pitched_hero_building(
        ab, ts, 746.6, 49.5, 26.0, 17.5, 11.8, 16.2, 0.0,
        M["RedBrick"], M["BrickAO"], M["WarmBrownClay"], MAT_CONCRETE, n_floors=4,
        add_balconies=True, balc_parapet_mat=MAT_WHITE, balc_flower_mat=M["FlowerMix"],
        add_chimneys=True, uv_scale=2.0, seed=5124,
    )
    ks.add_v7_terraced_rowhouses(
        ab, ts, 618.2, 36.6, 39.2, 12.8, 6, 6.4, 10.6, 90.0,
        M["WarmCream"], M["RevealAO"], M["TerraRoof"], M["TimberBrown"], M["DarkRoof"], add_porches=True, seed=5119,
    )
    ks.add_v7_terraced_rowhouses(
        ab, ts, 642.0, 58.0, 28.0, 11.2, 4, 4.8, 7.4, 44.0,
        M["RedBrick"], M["BrickAO"], M["DarkRoof"], M["DarkReliefBrk"], M["DarkRoof"], add_porches=False, seed=5122,
    )

    # Comment #47: Lush multi-layered natural front-garden hedgerow & tall shrubs (h = 1.65 .. 3.15 m,
    # strictly alpha-MASK organic shrub foliage, ZERO forbidden baked tree mats!) screening the ground floor
    # of the red-brick house & filling the open garden corridor wx = 692..705 right beside the tram!
    add_organic_formhecke_world(ab, ts, 610.0, 15.7, 627.5, 15.7, M["HedgeDark"], M["HedgeLit"], h=1.18, w=0.80, seed=5601)
    add_organic_formhecke_world(ab, ts, 643.0, 8.9, 693.0, 8.9, M["HedgeDark"], M["HedgeLit"], h=1.65, w=1.18, seed=5602, card_sz=0.48)
    # Multi-tier tall organic front-garden shrub clusters right behind sidewalk (z = 8.4..11.2) across wx = 692.5 .. 723.6 (#47!)
    add_organic_formhecke_world(ab, ts, 692.5, 8.5, 723.6, 8.5, M["HedgeDark"], M["HedgeLit"], h=2.10, w=1.55, seed=5603, card_sz=0.55)
    add_organic_formhecke_world(ab, ts, 693.0, 10.2, 702.6, 11.4, M["HedgeDark"], M["HedgeLit"], h=3.20, w=2.45, seed=5604, card_sz=0.62)
    add_organic_formhecke_world(ab, ts, 703.2, 10.1, 713.6, 10.5, M["HedgeDark"], M["HedgeLit"], h=2.65, w=1.80, seed=5606, card_sz=0.55)
    add_organic_formhecke_world(ab, ts, 716.6, 10.1, 723.4, 10.5, M["HedgeDark"], M["HedgeLit"], h=2.65, w=1.80, seed=5607, card_sz=0.55)
    add_organic_formhecke_world(ab, ts, 723.8, 8.4, 774.5, 8.4, M["HedgeDark"], M["HedgeLit"], h=1.45, w=1.02, seed=5605, card_sz=0.46)

    activate_ultra_3d_window_style(None, None, None, None)
    archkit.set_default_tha7_materials(None, None)
    return _export_compacted_glb(ab, mats, "ZOB_Carl_Bantzer_South_v11", "zob_carl_bantzer_south",
                                 max_mib=3.35, max_opaque=384, jpeg_q=76)


# ==============================================================================
# 2. ZOB SECTOR MARKTPLATZ CIVIC v11 ULTRA (Comments #25 & #35!)
# ==============================================================================
def _add_krueppelwalmdach_hero(ab, ts, wx_c, wz_c, length, depth, h_eave, h_ridge, yaw_deg,
                               wall_mat, reveal_mat, roof_mat, trim_mat, tha7_mat, white_mat):
    """Builds a distinctive German pitched half-hipped (Krueppelwalmdach) terracotta-roofed gable
    building (Comment #35: 1:1 with compare_04 left & 18_kirche_tower_full.png right of church tower!)."""
    ya = math.radians(yaw_deg)
    u = Vector((math.cos(ya), math.sin(ya), 0.0))
    v = Vector((-math.sin(ya), math.cos(ya), 0.0))
    up = Vector((0.0, 0.0, 1.0))
    c = ts.to_local(wx_c, wz_c)
    hl, hd = length * 0.5, depth * 0.5
    z_sk = -2.4
    ab.add_oriented_box(c + up * ((h_eave + z_sk) * 0.5), Vector((length, depth, h_eave - z_sk)), (0.0, 0.0, ya), wall_mat)

    # Half-hipped (Krueppelwalmdach) upper walls (trapezoid up to z_hip = 55% of gable height, then hipped roof!)
    z_hip = h_eave + 0.54 * (h_ridge - h_eave)
    w_hip = hd * (1.0 - 0.54)
    ov_l, ov_d = 0.45, 0.52
    hl_r = hl + ov_l
    hd_r = hd + ov_d
    l_ridge = max(2.0, hl_r - 2.35)
    z_ov = h_eave - 0.28

    for sgn in (-1.0, 1.0):
        pe = c + u * (sgn * hl)
        p0 = pe - v * hd + up * h_eave
        p1 = pe + v * hd + up * h_eave
        p2 = pe + v * w_hip + up * z_hip
        p3 = pe - v * w_hip + up * z_hip
        if sgn > 0:
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (3, 0), (2, 1.5), (1, 1.5)], wall_mat)
        else:
            ab.add_quad(p1, p0, p3, p2, [(0, 0), (3, 0), (2, 1.5), (1, 1.5)], wall_mat)
        # Attic windows on half-hipped gable end
        for sv in (-0.36 * hd, 0.36 * hd):
            wc = pe + u * (sgn * 0.05) + v * sv + up * (h_eave + 1.15)
            ab.add_oriented_box(wc, Vector((0.10, 1.05, 1.25)), (0.0, 0.0, ya), white_mat)
            ab.add_oriented_box(wc + u * (sgn * 0.03), Vector((0.06, 0.88, 1.08)), (0.0, 0.0, ya), tha7_mat)

    # 2 main terracotta roof slopes + 2 half-hipped Krueppelwalm end slopes + solid dark soffit
    c_pp = c + u * hl_r + v * hd_r + up * z_ov
    c_pm = c + u * hl_r - v * hd_r + up * z_ov
    c_mp = c - u * hl_r + v * hd_r + up * z_ov
    c_mm = c - u * hl_r - v * hd_r + up * z_ov
    h_pp = c + u * hl_r + v * w_hip + up * z_hip
    h_pm = c + u * hl_r - v * w_hip + up * z_hip
    h_mp = c - u * hl_r + v * w_hip + up * z_hip
    h_mm = c - u * hl_r - v * w_hip + up * z_hip
    r_p = c + u * l_ridge + up * h_ridge
    r_m = c - u * l_ridge + up * h_ridge

    # +v slope & -v slope
    ab.add_poly([c_pp, c_mp, h_mp, r_m, r_p, h_pp], [(0, 0), (6, 0), (6, 1.6), (5, 3.2), (1, 3.2), (0, 1.6)], roof_mat)
    ab.add_poly([c_mm, c_pm, h_pm, r_p, r_m, h_mm], [(0, 0), (6, 0), (6, 1.6), (5, 3.2), (1, 3.2), (0, 1.6)], roof_mat)
    # Half-hipped Krueppelwalm end triangles at +u and -u
    ab.add_poly([h_pm, h_pp, r_p], [(0, 0), (2.4, 0), (1.2, 1.8)], roof_mat)
    ab.add_poly([h_mp, h_mm, r_m], [(0, 0), (2.4, 0), (1.2, 1.8)], roof_mat)
    # Underside eave soffit (airtight from eye level) + ridge cap
    ab.add_quad(c_mm, c_mp, c_pp, c_pm, [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_cyl(r_m, r_p, 0.11, 0.11, 6, roof_mat)

    # Pitched roof dormers (Gauben) on both slopes + white-framed facade windows
    for sd in (1.0, -1.0):
        for du_f in (-0.26, 0.26):
            dc = c + u * (du_f * length) + v * (sd * hd * 0.48) + up * (h_eave + 1.85)
            ab.add_oriented_box(dc, Vector((2.35, 2.10, 1.62)), (0.0, 0.0, ya), wall_mat)
            ab.add_oriented_box(dc + up * 0.86, Vector((2.55, 2.30, 0.16)), (0.0, 0.0, ya), roof_mat)
            ab.add_oriented_box(dc + v * (sd * 1.06), Vector((1.55, 0.08, 1.12)), (0.0, 0.0, ya), white_mat)
            ab.add_oriented_box(dc + v * (sd * 1.09), Vector((1.35, 0.05, 0.94)), (0.0, 0.0, ya), tha7_mat)
        f_orig = c - u * (sd * hl) + v * (sd * hd)
        archkit.add_3d_recessed_window_facade(
            ab, f_orig, u * sd, length, 0.65, h_eave, 5, 3,
            wall_mat, reveal_mat, white_mat, tha7_mat, recess=0.18, uv_scale=3.0, seed=8121 + int(sd + 2),
        )


def _add_compare04_skyline_roofs_marktplatz(ab, ts, M):
    """Real .fsb LoD2 (401_399.fsb) 3-wing steep-pitched Platz des Friedens / Marktplatz houses
    east of Platz des Friedens and north of Maximilian-Kolbe-Strasse:
      1. BLDG12 (root 11452 south, X=[790.8..806.9], Z=[-92.0..-71.3], yaw=18.55 deg,
         FSB eave Y=217.44 m, ridge Y=221.14 m / cross-wing 219.66 m): Santorini south house.
      2. BLDG10 (root 11452 north, X=[796.5..812.5], Z=[-74.6..-54.3], yaw=18.55 deg,
         FSB eave Y=217.44 m, ridge Y=221.14 m / cross-wing 219.66 m): middle house.
      3. BLDG5  (root 4383, X=[803.9..824.2], Z=[-57.9..-38.7], yaw=37.33 deg,
         FSB eave Y=219.83 m, ridge Y=223.17 m / SW cross-wing 221.68 m): left-front corner house
         replacing the former fake 18 m grey flat-roof slab & shoulder.
    Strictly 0 road_hits against live .fsb GM_ASPHALT.
    """
    # 1. BLDG12 - South Platz des Friedens 8 (Santorini row south block), 3-wing steep clay roof
    add_3d_pitched_hero_building(
        ab, ts, 798.90, -81.60, 10.4, 7.8, 11.42, 15.12, 18.55,
        M["WarmCream"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8123,
    )
    add_3d_pitched_hero_building(
        ab, ts, 796.61, -86.84, 7.8, 10.4, 11.81, 14.03, 108.55,
        M["WarmCream"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8124,
    )
    add_3d_pitched_hero_building(
        ab, ts, 800.21, -76.45, 7.8, 10.4, 10.66, 12.88, 108.55,
        M["WarmCream"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        shop_front_side="-v", shop_interior_mat=M["ShopWarmInt"], shop_awning_mat=M["AwnRed"],
        shop_sign_mat=M["ShopSigns"], shop_sign_uv=ks.V7_SHOP_UVS["santorini"],
        add_chimneys=False, seed=8125,
    )

    # 2. BLDG10 - Middle Platz des Friedens house, 3-wing steep clay roof
    add_3d_pitched_hero_building(
        ab, ts, 803.84, -64.22, 11.8, 7.8, 10.91, 14.61, 18.55,
        M["SoftOchre"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8126,
    )
    add_3d_pitched_hero_building(
        ab, ts, 802.25, -69.59, 7.8, 10.4, 10.60, 12.82, 108.55,
        M["SoftOchre"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=False, seed=8127,
    )
    add_3d_pitched_hero_building(
        ab, ts, 805.72, -59.58, 7.6, 10.4, 10.84, 13.06, 108.55,
        M["SoftOchre"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=3,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=False, seed=8128,
    )

    # 3. BLDG5 - Left-front corner house east of Platz des Friedens (exact FSB root 4383 footprint & roof)
    add_3d_pitched_hero_building(
        ab, ts, 812.82, -48.36, 13.8, 9.4, 13.61, 16.95, 37.33,
        M["WarmCream"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=4,
        add_dormers=True, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8129,
    )
    add_3d_pitched_hero_building(
        ab, ts, 809.60, -52.95, 7.6, 8.2, 13.63, 15.48, 113.06,
        M["SoftOchre"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=4,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8130,
    )
    add_3d_pitched_hero_building(
        ab, ts, 816.50, -43.30, 10.2, 5.6, 13.29, 16.63, 47.00,
        M["WarmCream"], M["RevealAO"], M["WarmTerraRoof"], MAT_CONCRETE, n_floors=4,
        add_dormers=False, dormer_mat=M["TimberBrown"], dormer_roof_mat=M["WarmTerraRoof"],
        add_chimneys=True, add_skylights=False, seed=8131,
    )


def _add_flat_parapet_box_world(ab, ts, wx0, wz0, wx1, wz1, h_roof, wall_mat, roof_mat, parapet_mat, coping_mat,
                                par_h=0.44, par_t=0.38, z_sk=-2.2):
    """Builds a terrain-grounded flat-roofed architectural wing in world (wx0..wx1, wz0..wz1)
    with recessed gravel/concrete roof deck, 3D perimeter parapet walls, and metal coping rim."""
    p_sw = ts.to_local(wx0, wz1)
    p_ne = ts.to_local(wx1, wz0)
    x0, x1 = min(p_sw.x, p_ne.x), max(p_sw.x, p_ne.x)
    y0, y1 = min(p_sw.y, p_ne.y), max(p_sw.y, p_ne.y)
    zb = 0.5 * (p_sw.z + p_ne.z)
    zr = zb + h_roof
    zp = zr + par_h
    ab.add_box((x0, y0, zb + z_sk), (x1, y1, zr), wall_mat, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_quad(
        Vector((x0 + par_t, y0 + par_t, zr + 0.02)), Vector((x1 - par_t, y0 + par_t, zr + 0.02)),
        Vector((x1 - par_t, y1 - par_t, zr + 0.02)), Vector((x0 + par_t, y1 - par_t, zr + 0.02)),
        [(0, 0), ((x1 - x0) / 3.2, 0), ((x1 - x0) / 3.2, (y1 - y0) / 3.2), (0, (y1 - y0) / 3.2)], roof_mat,
    )
    for bx0, by0, bx1, by1 in [
        (x0, y0, x1, y0 + par_t),
        (x0, y1 - par_t, x1, y1),
        (x0, y0 + par_t, x0 + par_t, y1 - par_t),
        (x1 - par_t, y0 + par_t, x1, y1 - par_t),
    ]:
        ab.add_box((bx0, by0, zr), (bx1, by1, zp), parapet_mat, uv_scale=2.4)
        ab.add_box((bx0 - 0.03, by0 - 0.03, zp), (bx1 + 0.03, by1 + 0.03, zp + 0.07), coping_mat)
    return x0, x1, y0, y1, zb, zr


def _add_north_pavilion_and_hirschhaus_u(ab, ts, M):
    """Top-Right Aerial Corner of compare_02 (step_338_shot_1_sat_zob_parkhaus_95m.png):
      1. North-center white square flat-roofed pavilion (wx=666.5..686.5, wz=-150.0..-131.5 + south
         pavilion wing wz=-131.5..-121.8) with light-grey gravel roof & crisp white parapet.
      2. U-shaped light-grey flat-roofed Hirschhaus commercial complex (east of Johann-Siegmund-Schuckert-Str.,
         strictly clear of live .fsb GM_ASPHALT x=[705.82..710.48, z=-116.82..-94.46] -> 0 road_hits!)
         with central glazed atrium skylight grid, crisp parapet walls, THA7WindowAtlasDE recessed windows,
         and south terrace paving (Platz des Friedens north edge) with 3 small white cafe parasols!
    """
    # 1. North-center white square flat-roofed pavilion (wx=666.5..686.5, wz=-150.0..-121.8)
    px0, px1, py0, py1, pzb, pzr = _add_flat_parapet_box_world(
        ab, ts, 666.5, -150.0, 686.5, -121.8, 5.6,
        M["WhiteStucco"], M["PaleFlatRoof"], M["WhiteStucco"], MAT_GALV, par_h=0.46, par_t=0.42,
    )
    # Small rooftop technical access hatch at SE corner (1:1 step_338 top-center pavilion roof!)
    ab.add_box((px1 - 3.2, py0 + 1.6, pzr + 0.02), (px1 - 1.3, py0 + 3.4, pzr + 0.78), MAT_CONCRETE)
    ab.add_box((px1 - 3.26, py0 + 1.54, pzr + 0.78), (px1 - 1.24, py0 + 3.46, pzr + 0.88), MAT_GALV)
    for fi_p, zf_p in enumerate((0.95, 3.35)):
        for ci_p in range(4):
            ux_p = 2.0 + ci_p * 4.3
            twk.add_tha7_recessed_window(
                ab, Vector((px0, py0, pzb)), Vector((1.0, 0.0, 0.0)), ux_p, ux_p + 2.1, zf_p, zf_p + 1.45,
                M["THA7"], M["RevealAO"], MAT_WHITE, seed=8160, floor_idx=fi_p, col_idx=ci_p,
                mode="surface", depth=0.18, has_sill=True, frame_mat=MAT_WHITE,
            )

    # 2. U-shaped light-grey flat-roofed Hirschhaus commercial complex
    #    - North E-W wing: wx=708.6..741.2, wz=-137.5..-128.0 (north of z=-117.5 -> 0 asphalt overlap!)
    #    - West N-S wing:  wx=711.2..720.8, wz=-128.0..-103.5 (strictly wx >= 711.2 > 710.48 asphalt!)
    #    - East N-S wing:  wx=731.6..741.2, wz=-128.0..-103.5
    #    - South lower retail/bistro podium: wx=711.2..741.2, wz=-115.2..-103.5 (h=6.4 m)
    nx0, nx1, ny0, ny1, nzb, nzr = _add_flat_parapet_box_world(
        ab, ts, 708.6, -137.5, 741.2, -128.0, 9.8,
        M["CrispLightFacade"], M["PaleFlatRoof"], M["CrispLightFacade"], MAT_GALV, par_h=0.44, par_t=0.38,
    )
    # 3 small square skylights on North E-W wing roof (1:1 zoom_338_topright.png!)
    for sk_dx in (14.5, 18.8, 23.1):
        ab.add_box((nx0 + sk_dx, ny0 + 3.4, nzr + 0.02), (nx0 + sk_dx + 1.75, ny0 + 5.15, nzr + 0.36), MAT_GALV)
        ab.add_box((nx0 + sk_dx + 0.14, ny0 + 3.54, nzr + 0.36), (nx0 + sk_dx + 1.61, ny0 + 5.01, nzr + 0.48), M["BlueGlass"])

    wx0_h, wx1_h, wy0_h, wy1_h, wzb_h, wzr_h = _add_flat_parapet_box_world(
        ab, ts, 711.2, -128.0, 720.8, -103.5, 9.4,
        M["CrispLightFacade"], M["PaleFlatRoof"], M["CrispLightFacade"], MAT_GALV, par_h=0.42, par_t=0.36,
    )
    ex0_h, ex1_h, ey0_h, ey1_h, ezb_h, ezr_h = _add_flat_parapet_box_world(
        ab, ts, 731.6, -128.0, 741.2, -103.5, 9.4,
        M["CrispLightFacade"], M["PaleFlatRoof"], M["CrispLightFacade"], MAT_GALV, par_h=0.42, par_t=0.36,
    )
    sx0_h, sx1_h, sy0_h, sy1_h, szb_h, szr_h = _add_flat_parapet_box_world(
        ab, ts, 720.8, -115.2, 731.6, -103.5, 6.5,
        M["MutedSouthGrey"], M["PaleFlatRoof"], M["CrispLightFacade"], MAT_GALV, par_h=0.40, par_t=0.36,
    )

    # Central glazed atrium skylight grid over U-courtyard (wx=720.8..731.6, wz=-128.0..-115.2)
    ax0, ax1 = wx1_h - 0.05, ex0_h + 0.05
    ay0, ay1 = sy1_h - 0.05, ny0 + 0.05
    axm = 0.5 * (ax0 + ax1)
    za_eave = wzb_h + 6.70
    za_ridge = wzb_h + 7.65
    ab.add_box((ax0, ay0, wzb_h - 1.5), (ax1, ay1, za_eave), M["CrispLightFacade"], skip_faces=("bottom",))
    ab.add_quad(Vector((ax0, ay1, za_eave)), Vector((ax0, ay0, za_eave)),
                Vector((axm, ay0, za_ridge)), Vector((axm, ay1, za_ridge)),
                [(0, 0), (4, 0), (4, 2), (0, 2)], M["BlueGlass"])
    ab.add_quad(Vector((ax1, ay0, za_eave)), Vector((ax1, ay1, za_eave)),
                Vector((axm, ay1, za_ridge)), Vector((axm, ay0, za_ridge)),
                [(0, 0), (4, 0), (4, 2), (0, 2)], M["BlueGlass"])
    ab.add_poly([Vector((ax0, ay0, za_eave)), Vector((ax1, ay0, za_eave)), Vector((axm, ay0, za_ridge))],
                [(0, 0), (2, 0), (1, 0.5)], M["BlueGlass"])
    ab.add_poly([Vector((ax1, ay1, za_eave)), Vector((ax0, ay1, za_eave)), Vector((axm, ay1, za_ridge))],
                [(0, 0), (2, 0), (1, 0.5)], M["BlueGlass"])
    # 7 crisp N-S galvanized aluminum skylight rafters + ridge beam + 2 E-W purlins per slope
    for k_r in range(8):
        yr = ay0 + (ay1 - ay0) * (k_r / 7.0)
        ab.add_cyl(Vector((ax0, yr, za_eave + 0.03)), Vector((axm, yr, za_ridge + 0.04)), 0.055, 0.055, 5, MAT_GALV)
        ab.add_cyl(Vector((ax1, yr, za_eave + 0.03)), Vector((axm, yr, za_ridge + 0.04)), 0.055, 0.055, 5, MAT_GALV)
    ab.add_box((axm - 0.08, ay0 - 0.05, za_ridge - 0.02), (axm + 0.08, ay1 + 0.05, za_ridge + 0.09), MAT_GALV)
    for frac_p in (0.36, 0.70):
        zp_l = za_eave + frac_p * (za_ridge - za_eave) + 0.03
        xl_p = ax0 + frac_p * (axm - ax0)
        xr_p = ax1 - frac_p * (ax1 - axm)
        ab.add_box((xl_p - 0.04, ay0, zp_l - 0.03), (xl_p + 0.04, ay1, zp_l + 0.04), MAT_GALV)
        ab.add_box((xr_p - 0.04, ay0, zp_l - 0.03), (xr_p + 0.04, ay1, zp_l + 0.04), MAT_GALV)

    # THA7WindowAtlasDE recessed windows on West (Schuckert-Str.), North, East, and muted South facades
    for fi_w, zf_w in enumerate((1.0, 3.9, 6.7)):
        for ci_w in range(5):
            uw = 1.6 + ci_w * 4.4
            twk.add_tha7_recessed_window(
                ab, Vector((wx0_h, wy1_h, wzb_h)), Vector((0.0, -1.0, 0.0)), uw, uw + 2.1, zf_w, zf_w + 1.55,
                M["THA7"], M["RevealAO"], MAT_WHITE, seed=8171, floor_idx=fi_w, col_idx=ci_w,
                mode="surface", depth=0.20, has_sill=True, frame_mat=MAT_WHITE,
            )
            twk.add_tha7_recessed_window(
                ab, Vector((ex1_h, ey0_h, ezb_h)), Vector((0.0, 1.0, 0.0)), uw, uw + 2.1, zf_w, zf_w + 1.55,
                M["THA7"], M["RevealAO"], MAT_WHITE, seed=8175, floor_idx=fi_w, col_idx=ci_w,
                mode="surface", depth=0.20, has_sill=True, frame_mat=MAT_WHITE,
            )
        for ci_n in range(6):
            un = 1.8 + ci_n * 5.0
            twk.add_tha7_recessed_window(
                ab, Vector((nx1, ny1, nzb)), Vector((-1.0, 0.0, 0.0)), un, un + 2.2, zf_w, zf_w + 1.55,
                M["THA7"], M["RevealAO"], MAT_WHITE, seed=8179, floor_idx=fi_w, col_idx=ci_n,
                mode="surface", depth=0.20, has_sill=True, frame_mat=MAT_WHITE,
            )
    for fi_s, zf_s in enumerate((0.95, 3.85)):
        for ci_s in range(6):
            us = 1.6 + ci_s * 4.6
            twk.add_tha7_recessed_window(
                ab, Vector((wx0_h, wy0_h, wzb_h)), Vector((1.0, 0.0, 0.0)), us, us + 2.1, zf_s, zf_s + 1.50,
                M["THA7SouthMuted"], M["RevealAO"], M["MutedTrimGrey"], seed=8183, floor_idx=fi_s, col_idx=ci_s,
                mode="surface", depth=0.20, has_sill=True, frame_mat=M["MutedTrimGrey"],
            )
    ab.add_quad(
        Vector((ex1_h + 0.03, ey0_h + 3.4, ezb_h + 0.05)), Vector((ex1_h + 0.03, ey0_h + 1.0, ezb_h + 0.05)),
        Vector((ex1_h + 0.03, ey0_h + 1.0, ezb_h + 2.35)), Vector((ex1_h + 0.03, ey0_h + 3.4, ezb_h + 2.35)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["GarageDoor"],
    )
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (wx0_h - 0.04, wy0_h), (wx0_h - 0.04, wy1_h), wzr_h, wzb_h - 0.3, MAT_GALV, downspout_end=1)

    # South terrace paving (Platz des Friedens north edge, wx=711.2..741.2, wz=-103.5..-94.6, 0 road_hits!)
    # + 3 small white cafe parasols (1:1 zoom_338_topright.png!)
    add_terrain_surface_patch(ab, ts, 711.2, -103.5, 741.2, -94.6, M["MarktPave"],
                              uv_tile=2.8, step=3.0, z_lift=0.042, skirt=-0.38, border_kerb_mat=M["StoneRim"])
    for ux_h, uz_h in ((717.0, -99.2), (722.6, -98.6), (728.2, -99.2)):
        _add_cafe_umbrella_set_grounded(ab, ts, ux_h, uz_h, M["UmbWhite"], M["TimberBrown"])
    add_organic_formhecke_world(ab, ts, 742.4, -124.0, 742.4, -98.5, M["HedgeDark"], M["HedgeLit"], h=1.18, w=0.88, seed=8149)


def _add_visible_interior_bay_grounded(ab, origin, u_dir, depth_dir, length, z0, z1, m_wall, m_shelf, m_led, n_bays=4):
    """Recessed retail interior bay with grounded shelf counters and buried mullion toes."""
    u = u_dir.normalized()
    d = depth_dir.normalized()
    up = Vector((0, 0, 1))
    p_back = origin + d * 2.15
    ab.add_quad(p_back + up * z0, p_back + u * length + up * z0,
                p_back + u * length + up * z1, p_back + up * z1,
                [(0, 0), (length / 3.0, 0), (length / 3.0, (z1 - z0) / 3.0), (0, (z1 - z0) / 3.0)], m_wall)
    ab.add_quad(origin + up * (z0 + 0.04), origin + u * length + up * (z0 + 0.04),
                p_back + u * length + up * (z0 + 0.04), p_back + up * (z0 + 0.04),
                [(0, 0), (length / 2.5, 0), (length / 2.5, 1), (0, 1)], MAT_CONCRETE)
    for k in range(n_bays):
        t0 = (k + 0.12) / n_bays
        t1 = (k + 0.88) / n_bays
        bl = (t1 - t0) * length
        c_led = origin + u * ((t0 + t1) * 0.5 * length) + d * 1.10 + up * (z1 - 0.14)
        ab.add_oriented_box(c_led, Vector((bl * 0.82, 0.42, 0.10)), (0.0, 0.0, math.atan2(u.y, u.x)), m_led)
        c_sh = origin + u * ((t0 + t1) * 0.5 * length) + d * 1.60 + up * (z0 + 0.4625)
        ab.add_oriented_box(c_sh, Vector((bl * 0.72, 0.65, 2.625)), (0.0, 0.0, math.atan2(u.y, u.x)), m_shelf)
        m_p = origin + u * (t0 * length) + d * 0.08
        ab.add_cyl(m_p + up * (z0 - 1.20), m_p + up * z1, 0.05, 0.05, 6, MAT_ANTHRACITE)


def _add_cafe_umbrella_set_grounded(ab, ts, wx, wz, canopy_mat, wood_mat=None):
    """Outdoor cafe umbrella, table and bistro chairs with hidden buried pedestal skirts (grounded on FSB)."""
    if wood_mat is None:
        wood_mat = archkit.MAT_ANTHRACITE
    c = ts.to_local(wx, wz, 0.05)
    up = Vector((0, 0, 1))
    ab.add_cyl(c - up * 0.85, c + up * 0.74, 0.05, 0.05, 6, archkit.MAT_ANTHRACITE)
    ab.add_cyl(c + up * 0.72, c + up * 0.77, 0.58, 0.58, 10, archkit.MAT_WHITE)
    ab.add_cyl(c + up * 0.74, c + up * 2.55, 0.032, 0.028, 6, archkit.MAT_GALV)
    ab.add_cyl(c + up * 2.15, c + up * 2.58, 1.55, 0.06, 8, canopy_mat)
    for ci in range(4):
        ang = ci * (math.pi * 0.5) + 0.35
        cp = c + Vector((math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.0))
        ab.add_box((cp.x - 0.18, cp.y - 0.18, cp.z + 0.39), (cp.x + 0.18, cp.y + 0.18, cp.z + 0.47), wood_mat)
        ab.add_cyl(cp - up * 0.85, cp + up * 0.44, 0.03, 0.03, 5, archkit.MAT_ANTHRACITE)
        ab.add_box((cp.x - 0.06, cp.y - 0.06, cp.z + 0.32), (cp.x + 0.06, cp.y + 0.06, cp.z + 0.41), archkit.MAT_ANTHRACITE)


def build_marktplatz_civic_v11(T):
    src_path = os.path.join(V300_DIR, "build_zob_v7_kirche_surroundings.py")
    lines = open(src_path, "r", encoding="utf-8").readlines()
    s_idx = next(i for i, l in enumerate(lines) if l.startswith("def build_v7_marktplatz_civic(T):"))
    e_idx = next(i for i in range(s_idx + 1, len(lines)) if lines[i].startswith("def build_v7_carl_bantzer_south"))
    fn_lines = lines[s_idx:e_idx]

    out_lines = []
    skip_courtyard = False
    skip_santorini = False
    for ln in fn_lines:
        if ln.startswith("def build_v7_marktplatz_civic(T):"):
            out_lines.append("def build_marktplatz_civic_v11_exec(T):\n")
            continue

        if 'mats, M = _make_v7_sector_mats("MK7", T)' in ln:
            out_lines.append('    mats, M = _make_ultra_sector_mats("MK11", T, max_dim=384)\n')
            continue

        if '("MarktPave",  make_packed_img_mat(' in ln or '("MarktPave",    make_packed_img_mat(' in ln:
            out_lines.append('        ("MarktPave",    upk.make_polyhaven_pbr_mat("MK11_MarktPavePH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", tint=(0.86, 0.85, 0.82), roughness=0.86, normal_strength=0.72, max_dim=384)),\n')
            continue
        if '("BogenPave",    make_packed_img_mat(' in ln:
            out_lines.append('        ("BogenPave",    upk.make_polyhaven_pbr_mat("MK11_BogenPavePH", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", tint=(0.84, 0.84, 0.82), roughness=0.85, normal_strength=0.72, max_dim=384)),\n')
            continue

        if '("LitShopGlass", make_packed_img_mat(' in ln:
            out_lines.append(ln)
            out_lines.append('        ("RoofTilesDarkSlateDE", upk.make_polyhaven_pbr_mat("RoofTilesDarkSlateDE", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", tint=(0.44, 0.46, 0.50), roughness=0.78, normal_strength=0.78, max_dim=384)),\n')
            out_lines.append('        ("WarmTerraRoof",        upk.make_polyhaven_pbr_mat("MK11_WarmTerraRoofPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.56, 0.34, 0.24), roughness=0.82, normal_strength=0.84, max_dim=384)),\n')
            out_lines.append('        ("WarmTerraPenthouse",   make_solid_mat("MK11_WarmTerraPenthouse", (0.45, 0.24, 0.14), roughness=0.84, spec=0.12)),\n')
            out_lines.append('        ("CrispLightFacade",     upk.make_polyhaven_pbr_mat("MK11_CrispLightFacadePH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", tint=(0.76, 0.77, 0.78), roughness=0.88, normal_strength=0.56, max_dim=384)),\n')
            out_lines.append('        ("PaleFlatRoof",         upk.make_polyhaven_pbr_mat("MK11_PaleFlatRoofPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", tint=(1.14, 1.16, 1.20), roughness=0.88, normal_strength=0.62, max_dim=384)),\n')
            out_lines.append('        ("UmbWhite",             make_solid_mat("MK11_UmbrellaWhite", (0.94, 0.93, 0.90), roughness=0.80, spec=0.14)),\n')
            out_lines.append('        ("MutedSouthGrey",       upk.make_polyhaven_pbr_mat("MK11_MutedSouthGreyPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", tint=(0.56, 0.55, 0.53), roughness=0.90, normal_strength=0.62, max_dim=384)),\n')
            out_lines.append('        ("MutedTrimGrey",        make_solid_mat("MK11_MutedTrimGrey", (0.15, 0.15, 0.14), roughness=0.90, spec=0.08)),\n')
            out_lines.append('        ("THA7",                 twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24))),\n')
            out_lines.append('        ("THA7SouthMuted",       twk.make_tha7_window_material("THA7WindowAtlasDE_South", roughness=0.38, spec=0.14, tint=(0.16, 0.18, 0.21))),\n')
            out_lines.append('        ("Spandrel",             twk.make_spandrel_material("SpandrelPanelDE", color=(0.07, 0.08, 0.10), roughness=0.50, metallic=0.12)),\n')
            out_lines.append('        ("GarageDoor",           make_packed_img_mat("GarageDoorSteelDE", os.path.join(TEX_Z5, "z5_garage_door_steel.jpg"), roughness=0.50, spec=0.38)),\n')
            continue

        if "ab = ArchBuilder()" in ln:
            out_lines.append('    archkit.set_default_tha7_materials(M["THA7"], M["Spandrel"])\n')
            out_lines.append('    activate_ultra_3d_window_style(M["WinOffWhite"], M["StoneSill"], M["RedBrick"], M["RedBrick"])\n')
            out_lines.append(ln)
            continue

        if 'add_terrain_surface_patch(ab, ts, 774.0,  -96.0, 814.0,  -45.5, M["MarktPave"]' in ln:
            out_lines.append('    add_terrain_surface_patch(ab, ts, 773.5,  -96.0, 783.0,  -59.0, M["MarktPave"], uv_tile=3.6, step=4.0, z_lift=0.055, skirt=-0.45, border_kerb_mat=M["StoneRim"])\n')
            out_lines.append('    add_terrain_surface_patch(ab, ts, 787.0,  -94.0, 814.0,  -45.0, M["MarktPave"], uv_tile=3.6, step=4.0, z_lift=0.075, skirt=-0.45, border_kerb_mat=M["StoneRim"])\n')
            continue

        # Shift E-Center Herkules north & shorten so its south facade ends at Z=-94.0 (strictly north of BLDG12!)
        if 'ec_xy = ts.to_local(821.0, -116.0)' in ln:
            out_lines.append('    ec_xy = ts.to_local(825.0, -128.0)\n')
            continue
        if 'ec_w, ec_d, ec_h = 66.0, 84.0, 9.8' in ln:
            out_lines.append('    ec_w, ec_d, ec_h = 66.0, 68.0, 9.8\n')
            continue
        if 'ab.add_box((ec.x - ec_w * 0.5, ec.y + 30.0, ec.z - 5.6)' in ln:
            out_lines.append(ln.replace('ec.y + 30.0', 'ec.y + 22.0'))
            continue
        if 'ab.add_box((ec.x - ec_w * 0.5, ec.y - ec_d * 0.5, ec.z - 5.6), (ec.x - ec_w * 0.5 + 1.1, ec.y - 30.0' in ln:
            out_lines.append(ln.replace('ec.y - 30.0', 'ec.y - 22.0'))
            continue
        if 'ab, ec + Vector((-ec_w * 0.5, 30.0, 0.0)), Vector((0, -1, 0)), 60.0, 0.04, 4.40, 9,' in ln:
            out_lines.append(ln.replace('30.0, 0.0)), Vector((0, -1, 0)), 60.0', '22.0, 0.0)), Vector((0, -1, 0)), 44.0'))
            continue

        # Omit south-edge white/blue cafe parasols at z = -58..-71 facing the tracks/church & old Hirschhaus grass patch
        if '(782.0, -58.0, M["UmbCream"])' in ln or '722.0, -126.0, 734.0, -110.0' in ln or '(728.0, -118.0, 4.2, 4.2)' in ln:
            continue

        # Replace old dark-slate Santorini blocks & fake grey slabs with exact FSB LoD2 Platz des Friedens wing houses (BLDG12/10/5)!
        if '# 4. CURVED RESTAURANT SANTORINI ROW' in ln:
            skip_santorini = True
            out_lines.append('    _add_compare04_skyline_roofs_marktplatz(ab, ts, M)\n')
            continue
        if skip_santorini:
            if '# 5. MARKTPLATZ RETAIL ARCADE SPINE' in ln:
                skip_santorini = False
                out_lines.append(ln)
            continue
        if 'M["SoftOchre"], M["RevealAO"], M["TerraRoof"], MAT_ANTHRACITE, n_floors=4,' in ln:
            ln = ln.replace('M["TerraRoof"]', 'M["RoofTilesDarkSlateDE"]').replace('balc_parapet_mat=MAT_WHITE', 'balc_parapet_mat=M["MutedTrimGrey"]')
            out_lines.append(ln)
            continue
        if 'balcony_mat=MAT_WHITE, balcony_sides=("+v", "-v"), balcony_flower_mat=M["FlowerMix"],' in ln:
            ln = ln.replace('balcony_mat=MAT_WHITE', 'balcony_mat=M["MutedTrimGrey"]')
            out_lines.append(ln)
            continue
        if 'M["WarmCream"], M["RevealAO"], M["FlatGravel"], MAT_ANTHRACITE, MAT_ANTHRACITE,' in ln:
            ln = ln.replace('M["WarmCream"]', 'M["MutedSouthGrey"]')
            out_lines.append(ln)
            continue

        if 'for hx_c, hz_c, hl_c, hd_c, hyaw in [' in ln:
            skip_courtyard = True
            out_lines.append('    _add_north_pavilion_and_hirschhaus_u(ab, ts, M)\n\n')
            continue
        if skip_courtyard:
            if '# 6. MARKTSTRASSE 10-STORY' in ln:
                skip_courtyard = False
                out_lines.append(ln)
            continue

        if 'add_sculpted_3d_hedge(ab, ts, 946.0' in ln:
            out_lines.append('    add_organic_formhecke_world(ab, ts, 946.0, -216.0, 946.0, -166.0, M["HedgeDark"], M["HedgeLit"], h=1.28, w=0.88, seed=8190)\n')
            continue

        if 'return export_v7_glb(' in ln:
            out_lines.append('    activate_ultra_3d_window_style(None, None, None, None)\n')
            out_lines.append('    archkit.set_default_tha7_materials(None, None)\n')
            out_lines.append('    return _export_compacted_glb(ab, mats, "ZOB_Sector_Marktplatz_Civic_v11", "zob_sector_marktplatz_civic", max_mib=3.36, max_opaque=256, jpeg_q=74)\n')
            continue

        out_lines.append(ln)

    ns = dict(ks.__dict__)
    ns["TEX_V10"] = TEX_V10
    ns["TEX_Z5"] = TEX_Z5
    ns["upk"] = upk
    ns["twk"] = twk
    ns["archkit"] = archkit
    ns["_make_ultra_sector_mats"] = _make_ultra_sector_mats
    ns["activate_ultra_3d_window_style"] = activate_ultra_3d_window_style
    ns["add_organic_formhecke_world"] = add_organic_formhecke_world
    ns["add_sculpted_planter_world"] = add_organic_planter_world
    ns["_add_compare04_skyline_roofs_marktplatz"] = _add_compare04_skyline_roofs_marktplatz
    ns["_add_north_pavilion_and_hirschhaus_u"] = _add_north_pavilion_and_hirschhaus_u
    ns["add_cafe_umbrella_set"] = _add_cafe_umbrella_set_grounded
    ns["add_visible_interior_bay"] = _add_visible_interior_bay_grounded
    ns["add_3d_pitched_hero_building"] = add_3d_pitched_hero_building
    ns["add_3d_flat_hero_tower"] = add_3d_flat_hero_tower
    ns["add_3d_shopfront_colonnade"] = add_3d_shopfront_colonnade
    ns["add_modern_streetlamp"] = add_modern_streetlamp
    ns["_export_compacted_glb"] = _export_compacted_glb
    exec("".join(out_lines), ns)
    return ns["build_marktplatz_civic_v11_exec"](T)


# ==============================================================================
# 3. BAUNATAL KIRCHE CHRISTUS ERLOESER & PLATZ DES FRIEDENS v11 ULTRA (Comments #24, #26 & #36!)
# ==============================================================================
def _build_rotated_airtight_kirche_tower(ab, mats, M, tx, ty, tz0, UV_BRK):
    """Comments #24 & #36 (1:1 with 18_kirche_tower_full.png & compare_04 left):
      - Rotates the brick bell tower counter-clockwise by ~16 deg (matching ENE tram-track grid)
        so from compare_04 Wikimedia POV its WSW clock face looks almost squarely toward the camera
        (~85% WSW front clock face, ~15% narrow right SSE side sliver)!
      - Seals dark-slate spire & crown 100% airtight (double-sided matte dark-anthracite slate,
        solid dark interior masonry/slate core + eave soffit, ZERO sky-colored gap line!)
      - Models 4 red-brick corner pilasters framing 4 recessed vertical dark-anthracite slate
        belfry/clock bays, crowned by 4 steep dark-slate triangular corner gablets (Wimperge)
        seamlessly welded into the tall dark-slate needle spire + gold cross!
    """
    # Ensure zero backface culling or bright specular sky-glare on dark slate crown & spire
    for mk_s in ("MSL", "MSPIR"):
        m_s = mats[M[mk_s]]
        m_s.use_backface_culling = False
        bsdf_s = next((n for n in m_s.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_s is not None:
            bsdf_s.inputs["Roughness"].default_value = 0.72
            if "Specular IOR Level" in bsdf_s.inputs:
                bsdf_s.inputs["Specular IOR Level"].default_value = 0.16

    yaw_t = math.radians(15.5)  # ENE grid rotation -> ~85% WSW clock face / ~15% SSE sliver in compare_04!
    ut = Vector((math.cos(yaw_t), math.sin(yaw_t), 0.0))
    vt = Vector((-math.sin(yaw_t), math.cos(yaw_t), 0.0))
    up = Vector((0.0, 0.0, 1.0))
    tc_xy = Vector((tx, ty, 0.0))

    def tp(du, dv, z):
        return tc_xy + ut * du + vt * dv + up * z

    # 1. Rotated 6.60 x 6.60 m Ground-Floor Brick Base Podium (z_sk_t .. tz0 + 8.20)
    z_sk_t = tz0 - 2.20
    hb = 3.30
    tower_sides = [
        (tp(-hb, -hb, z_sk_t),  ut, -vt),  # 0: SSE face
        (tp( hb, -hb, z_sk_t),  vt,  ut),  # 1: ENE face
        (tp( hb,  hb, z_sk_t), -ut,  vt),  # 2: NNW face
        (tp(-hb,  hb, z_sk_t), -vt, -ut),  # 3: WSW face (faces compare_04!)
    ]
    niche_op = [{
        "x0": 1.72, "x1": 4.88, "z0": (tz0 + 0.35) - z_sk_t, "z1": (tz0 + 6.55) - z_sk_t,
        "depth": 0.46, "mat": M["MNBR"], "uv_dict": {"niche_brick": (0.0, 0.0, 3.16 / UV_BRK, 6.20 / UV_BRK)},
        "key": "niche_brick", "sill": False, "reveal_mat": M["MNBR"],
    }]
    for idx_s, (orig, u_d, n_d) in enumerate(tower_sides):
        yaw_s = math.atan2(u_d.y, u_d.x)
        ab.add_wall_with_openings(orig, u_d, 2.0 * hb, (tz0 + 8.20) - z_sk_t, wall_mat=M["MBR"], uv_scale=UV_BRK, openings=niche_op)
        c_lin = orig + u_d * hb + up * ((tz0 + 6.67) - z_sk_t) - n_d * 0.14
        ab.add_oriented_box(c_lin, Vector((3.26, 0.38, 0.24)), (0.0, 0.0, yaw_s), M["MCOP"])
        if idx_s in (0, 1):
            p_base = orig + u_d * hb - n_d * 0.34 + up * (tz0 - z_sk_t)
            ab.add_oriented_box(p_base + up * 1.55, Vector((2.65, 0.18, 3.10)), (0.0, 0.0, yaw_s), M["MMUL"])
            ab.add_oriented_box(p_base + n_d * 0.04 + up * 1.35, Vector((2.35, 0.14, 2.60)), (0.0, 0.0, yaw_s), M["MDOOR"])
            ab.add_oriented_box(p_base + n_d * 0.06 + up * 2.86, Vector((2.35, 0.12, 0.42)), (0.0, 0.0, yaw_s), M["MPINT"])
            ab.add_oriented_box(p_base + n_d * 0.42 + up * 0.08, Vector((3.16, 0.72, 0.28)), (0.0, 0.0, yaw_s), M["MSTN"])
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            pc_pil = tp(su * 2.72, sv * 2.72, 0.5 * (z_sk_t + tz0 + 8.18))
            ab.add_oriented_box(pc_pil, Vector((1.32, 1.32, (tz0 + 8.18) - z_sk_t)), (0.0, 0.0, yaw_t), M["MBR"])
    ab.add_oriented_box(tp(0.0, 0.0, tz0 + 8.26), Vector((6.76, 6.76, 0.16)), (0.0, 0.0, yaw_t), M["MCOP"])

    # 2. Main Rotated Brick Shaft (8.32 .. 22.40 m, 5.24 x 5.24 m -> hs = 2.62)
    hs = 2.62
    z_bel0 = tz0 + 22.40
    z_bel_top = tz0 + 32.15
    ab.add_oriented_box(tp(0.0, 0.0, 0.5 * (tz0 + 8.32 + z_bel0)),
                        Vector((2.0 * hs, 2.0 * hs, z_bel0 - (tz0 + 8.32))), (0.0, 0.0, yaw_t), M["MBR"])
    # Brick sill ledge at base of recessed belfry bays
    ab.add_oriented_box(tp(0.0, 0.0, z_bel0 - 0.06), Vector((2.0 * hs + 0.04, 2.0 * hs + 0.04, 0.14)), (0.0, 0.0, yaw_t), M["MBR"])

    # 3. Upper Belfry Zone (22.40 .. 32.15 m):
    #    - Solid dark-anthracite slate interior core (hs_bay = 2.42, extending up to tz0 + 34.40 -> ZERO sky gaps!)
    #    - 4 red-brick corner pilasters (0.76 x 0.76 m at each corner (±2.24, ±2.24), framing 3.72 m wide recessed
    #      dark-anthracite slate belfry/clock bays on all 4 faces -- 1:1 with 18_kirche_tower_full.png!)
    hs_bay = 2.42
    ab.add_oriented_box(tp(0.0, 0.0, 0.5 * (z_bel0 - 0.10 + tz0 + 34.10)),
                        Vector((2.0 * hs_bay, 2.0 * hs_bay, (tz0 + 34.10) - (z_bel0 - 0.10))), (0.0, 0.0, yaw_t), M["MSL"])
    pil_w = 0.76
    pil_off = hs - pil_w * 0.5
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            ab.add_oriented_box(tp(su * pil_off, sv * pil_off, 0.5 * (z_bel0 + z_bel_top)),
                                Vector((pil_w, pil_w, z_bel_top - z_bel0)), (0.0, 0.0, yaw_t), M["MBR"])

    # Belfry louvers & circular black-and-gold clock face inside each of the 4 recessed dark-slate bays
    face_axes = [
        ( ut, -vt),  # SSE
        ( vt,  ut),  # ENE
        (-ut,  vt),  # NNW
        (-vt, -ut),  # WSW (faces compare_04!)
    ]
    for u_s, n_s in face_axes:
        p_c = tc_xy + n_s * (hs_bay + 0.015) + up * z_bel0
        yaw_f = math.atan2(u_s.y, u_s.x)
        # Vertical dark slate standing-seam cladding panel inside recessed bay
        ab.add_quad(p_c - u_s * 1.86, p_c + u_s * 1.86,
                    p_c + u_s * 1.86 + up * 10.10, p_c - u_s * 1.86 + up * 10.10,
                    [(0, 0), (1.4, 0), (1.4, 3.5), (0, 3.5)], M["MSL"])
        # Lower 2x2 dark belfry louver + slim dark 3D mullion cross
        l0 = p_c + n_s * 0.025 + up * 1.65
        ks.add_zob_quad(ab, l0 - u_s * 0.88, l0 + u_s * 0.88,
                        l0 + u_s * 0.88 + up * 2.05, l0 - u_s * 0.88 + up * 2.05,
                        "belfry_louver", M["MATL"])
        ab.add_oriented_box(l0 + up * 1.025, Vector((1.84, 0.05, 0.08)), (0.0, 0.0, yaw_f), M["MMUL"])
        ab.add_oriented_box(l0 + up * 1.025, Vector((0.08, 0.05, 2.12)), (0.0, 0.0, yaw_f), M["MMUL"])
        # Circular black-and-gold tower clock (diameter 2.08 m)
        c0 = p_c + n_s * 0.045 + up * 4.45
        ks.add_zob_quad(ab, c0 - u_s * 1.04, c0 + u_s * 1.04,
                        c0 + u_s * 1.04 + up * 2.08, c0 - u_s * 1.04 + up * 2.08,
                        "clock_face", M["MATL"])
        # Upper dark 2-opening belfry louver above clock
        u_louv = p_c + n_s * 0.025 + up * 7.15
        ks.add_zob_quad(ab, u_louv - u_s * 0.74, u_louv + u_s * 0.74,
                        u_louv + u_s * 0.74 + up * 1.55, u_louv - u_s * 0.74 + up * 1.55,
                        "belfry_louver", M["MATL"])
        ab.add_oriented_box(u_louv + up * 0.775, Vector((0.08, 0.05, 1.60)), (0.0, 0.0, yaw_f), M["MMUL"])

    # 4. Airtight Dark-Slate Crown, 4 Steep Triangular Corner Gablets (Wimperge) & Concave Needle Spire
    #    (1:1 with 18_kirche_tower_full.png: 4 corner gablets rise over the 4 brick corner pilasters while
    #    the 4 face mid-valleys sit cleanly above the recessed dark-slate clock bays -- ZERO sky gap!)
    h_ov = hs + 0.07          # 2.69 m slight corner eave drip overhang
    h_mid = hs_bay + 0.14     # 2.56 m face mid-valley over recessed slate bay
    z_eave_base = z_bel_top - 0.04
    z_valley = z_bel_top + 0.18
    z_corner_peak = tz0 + 34.65
    z_ring1 = tz0 + 37.55
    z_ring2 = tz0 + 41.20
    z_tip = tz0 + 45.45

    # Solid airtight dark-slate horizontal collar slab sealing brick pilasters & core to outer eave!
    ab.add_oriented_box(tp(0.0, 0.0, z_eave_base + 0.08), Vector((2.0 * h_ov, 2.0 * h_ov, 0.20)), (0.0, 0.0, yaw_t), M["MSL"])

    # 4 corner base points, 4 corner gablet apexes (Wimperge!), and 4 face mid-valley points
    c_signs = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    m_dirs = [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
    c_bases = [tp(su * h_ov, sv * h_ov, z_eave_base) for su, sv in c_signs]
    c_peaks = [tp(su * (hs - 0.06), sv * (hs - 0.06), z_corner_peak) for su, sv in c_signs]
    m_vals = [tp(mu * h_mid, mv * h_mid, z_valley) for mu, mv in m_dirs]

    # Outer steep dark-slate cheek triangles of the 4 corner gablets (Wimperge) along all 4 tower faces!
    for idx_f in range(4):
        cL = c_bases[idx_f]
        pL = c_peaks[idx_f]
        mV = m_vals[idx_f]
        cR = c_bases[(idx_f + 1) % 4]
        pR = c_peaks[(idx_f + 1) % 4]
        # Left corner gablet outer cheek + Right corner gablet outer cheek on this face
        ab.add_poly([cL, mV, pL], [(0, 0), (1.2, 0), (0.2, 1.4)], M["MSL"])
        ab.add_poly([mV, cR, pR], [(0, 0), (1.2, 0), (1.0, 1.4)], M["MSL"])

    # 8-point crown ring alternating [Corner0_Peak, Face0_Valley, Corner1_Peak, Face1_Valley, ...]
    crown_ring = []
    for idx_f in range(4):
        crown_ring.append(c_peaks[idx_f])
        crown_ring.append(m_vals[idx_f])

    # Matching rotated 8-gon rings for the concave dark-slate needle spire (-135, -90, -45, 0, +45, +90, +135, 180 deg in (ut, vt))
    angs8 = [math.radians(-135.0 + 45.0 * k) for k in range(8)]
    ring1 = [tp(1.36 * math.cos(a), 1.36 * math.sin(a), z_ring1) for a in angs8]
    ring2 = [tp(0.54 * math.cos(a), 0.54 * math.sin(a), z_ring2) for a in angs8]
    tip_pt = tp(0.0, 0.0, z_tip)

    for k in range(8):
        kn = (k + 1) % 8
        ab.add_quad(crown_ring[k], crown_ring[kn], ring1[kn], ring1[k], [(0, 0), (1, 0), (1, 2), (0, 2)], M["MSL"])
        ab.add_quad(ring1[k], ring1[kn], ring2[kn], ring2[k], [(0, 0), (0.8, 0), (0.8, 2), (0, 2)], M["MSL"])
        ab.add_poly([ring2[k], ring2[kn], tip_pt], [(0, 0), (0.6, 0), (0.3, 2.5)], M["MSPIR"])

    # Gleaming gold cross atop needle spire (aligned with rotated tower ut/vt axes!)
    ab.add_cyl(tp(0.0, 0.0, z_tip - 0.15), tp(0.0, 0.0, z_tip + 0.25), 0.14, 0.14, 10, M["MGLD"])
    ab.add_cyl(tp(0.0, 0.0, z_tip + 0.15), tp(0.0, 0.0, z_tip + 3.45), 0.072, 0.055, 8, M["MGLD"])
    ab.add_cyl(tp(-0.82, 0.0, z_tip + 2.42), tp(0.82, 0.0, z_tip + 2.42), 0.062, 0.062, 8, M["MGLD"])
    ab.add_cyl(tp(0.0, -0.32, z_tip + 2.42), tp(0.0, 0.32, z_tip + 2.42), 0.048, 0.048, 8, M["MGLD"])


def _build_pfarramt_lwing_and_courtyard(ab, ts, lxy_to_ts, M, UV_BRK):
    """Bottom-Right Aerial Corner of compare_02 (step_338_shot_1_sat_zob_parkhaus_95m.png) & c4:
      - Complete L-shaped / courtyard terracotta-hipped-roof Katholisches Pfarramt parish wings
        (strictly east of Johann-Siegmund-Schuckert-Str. -> 0 road_hits!):
          * N-S west wing along wx = 707.4 .. 719.2, wz = -82.5 .. -38.0 (local lx = -37.0 .. -25.2,
            ly = -27.5 .. +17.0), including north gable pavilion + NW light-grey flat-roofed stair bay
          * E-W south wing along wx = 707.4 .. 748.6, wz = -48.6 .. -38.0 (local lx = -37.0 .. +4.2,
            ly = -27.5 .. -16.9) with 45-deg mitered hipped L-corner & hipped east end (ridge ~7.55 m)
      - Encloses the warm reddish-terracotta brick-paved Platz des Friedens courtyard (wx = 719.0..750.5,
        wz = -74.0..-48.4) west of the Kirche nave.
      - Preserves steep dark red-brown pyramid west chapel peak w/ slim finial spire right of (H) arch in c4.
    """
    # 1. Warm reddish-terracotta brick-paved Platz des Friedens inner courtyard west of Kirche nave
    add_terrain_surface_patch(ab, ts, 722.5, -74.0, 750.5, -48.2, M["MCOURTPAV"],
                              uv_tile=2.2, step=2.8, z_lift=0.044, skirt=-0.36, border_kerb_mat=M["MCOP"])
    add_terrain_surface_patch(ab, ts, 713.6, -38.4, 755.5, -36.4, M["MBOG"],
                              uv_tile=2.4, step=3.0, z_lift=0.036, skirt=-0.36, border_kerb_mat=M["MSTN"])

    pz0 = lxy_to_ts(-25.0, -18.0).z
    z_sk = pz0 - 2.20
    ze = pz0 + 4.25
    zr = pz0 + 7.55
    ov = 0.52
    z_ov = ze - 0.32

    # 2. L-shaped brick masonry walls calibrated 1:1 to step_338 sat & mask minX=713.5 (#17):
    #    N-S West Wing lx=-30.4..-20.6 (wx=714.0..723.8) + E-W South Wing lx=-30.4..+4.2
    wx0, wx1 = -30.4, -20.6
    wxm = 0.5 * (wx0 + wx1)        # -25.5 (wx = 718.9)
    sy0, sy1 = -27.5, -16.9
    sym = 0.5 * (sy0 + sy1)        # -22.2 (wz = -43.3)
    ny1 = 1.0                      # main N-S pitched wing meets NW flat-roofed stair bay at ly = +1.0 (wz = -66.5)
    sx1 = 4.2                      # wx = 748.6

    ab.add_box((wx0, sy0, z_sk), (wx1, ny1, ze), M["MBR"], uv_scale=UV_BRK, skip_faces=("bottom",))
    ab.add_box((wx1 - 0.1, sy0, z_sk), (sx1, sy1, ze), M["MBR"], uv_scale=UV_BRK, skip_faces=("bottom",))

    # Mitered hipped L-corner terracotta roof:
    # Outer corner (-37.0-ov, -27.5-ov), inner corner (-25.2+ov, -16.9+ov), L-ridge vertex (-31.1, -22.2, zr)
    p_out_sw = Vector((wx0 - ov, sy0 - ov, z_ov))
    p_in_ne  = Vector((wx1 + ov, sy1 + ov, z_ov))
    p_w_n    = Vector((wx0 - ov, ny1 + ov, z_ov))
    p_e_n    = Vector((wx1 + ov, ny1 + ov, z_ov))
    p_s_e    = Vector((sx1 + ov, sy0 - ov, z_ov))
    p_n_e    = Vector((sx1 + ov, sy1 + ov, z_ov))
    r_elbow  = Vector((wxm, sym, zr))
    r_ns_n   = Vector((wxm, ny1 - 2.6, zr))
    r_ew_e   = Vector((sx1 - 3.6, sym, zr))

    # N-S West Wing: West outer slope, East courtyard slope, North hip triangle + airtight soffit
    ab.add_poly([p_w_n, p_out_sw, r_elbow, r_ns_n], [(0, 0), (10, 0), (8.5, 2.8), (1.5, 2.8)], M["MPFRF"])
    ab.add_poly([p_in_ne, p_e_n, r_ns_n, r_elbow], [(0, 0), (6.5, 0), (5.5, 2.8), (0.8, 2.8)], M["MPFRF"])
    ab.add_poly([p_e_n, p_w_n, r_ns_n], [(0, 0), (4.2, 0), (2.1, 2.6)], M["MPFRF"])
    ab.add_box((wx0 - ov, sy0 - ov, z_ov - 0.10), (wx1 + ov, ny1 + ov, z_ov + 0.02), MAT_ANTHRACITE)

    # E-W South Wing: South outer slope, North courtyard slope, East hip triangle + airtight soffit
    ab.add_poly([p_out_sw, p_s_e, r_ew_e, r_elbow], [(0, 0), (13, 0), (11.5, 2.8), (1.5, 2.8)], M["MPFRF"])
    ab.add_poly([p_n_e, p_in_ne, r_elbow, r_ew_e], [(0, 0), (10, 0), (9.0, 2.8), (1.2, 2.8)], M["MPFRF"])
    ab.add_poly([p_s_e, p_n_e, r_ew_e], [(0, 0), (4.0, 0), (2.0, 2.6)], M["MPFRF"])
    ab.add_box((wx1, sy0 - ov, z_ov - 0.10), (sx1 + ov, sy1 + ov, z_ov + 0.02), MAT_ANTHRACITE)

    # Ridge & hip tile caps + galvanized gutters
    for ra, rb in ((r_elbow, r_ns_n), (r_elbow, r_ew_e), (p_out_sw, r_elbow), (p_in_ne, r_elbow)):
        ab.add_cyl(ra, rb, 0.09, 0.09, 6, M["MPFRF"])
    ab.add_cyl(Vector((wx0 - ov - 0.04, sy0 - ov, z_ov - 0.04)), Vector((wx0 - ov - 0.04, ny1 + ov, z_ov - 0.04)), 0.07, 0.07, 6, MAT_GALV)
    ab.add_cyl(Vector((wx0 - ov, sy0 - ov - 0.04, z_ov - 0.04)), Vector((sx1 + ov, sy0 - ov - 0.04, z_ov - 0.04)), 0.07, 0.07, 6, MAT_GALV)

    # 2 small dark flush skylights + small terracotta cross-gable dormer on N-S West Wing (1:1 zoom_338_botright.png!)
    for sk_y in (-13.5, -5.8):
        ab.add_box((wx0 + 1.8, sk_y - 0.55, ze + 1.15), (wx0 + 2.9, sk_y + 0.55, ze + 1.75), MAT_ANTHRACITE)
    dy_dm = -9.6
    ab.add_box((wx0 - 0.05, dy_dm - 1.35, ze - 0.2), (wxm, dy_dm + 1.35, ze + 1.55), M["MBR"])
    ab.add_poly([Vector((wx0 - ov, dy_dm + 1.5, ze + 0.2)), Vector((wx0 - ov, dy_dm - 1.5, ze + 0.2)),
                 Vector((wx0 - ov, dy_dm, ze + 2.15))], [(0, 0), (1.5, 0), (0.75, 1.0)], M["MPFRF"])
    ab.add_quad(Vector((wx0 - ov, dy_dm - 1.5, ze + 0.2)), Vector((wxm, dy_dm - 1.5, ze + 1.55)),
                Vector((wxm, dy_dm, ze + 2.25)), Vector((wx0 - ov, dy_dm, ze + 2.15)), [(0, 0), (2, 0), (2, 1), (0, 1)], M["MPFRF"])
    ab.add_quad(Vector((wxm, dy_dm + 1.5, ze + 1.55)), Vector((wx0 - ov, dy_dm + 1.5, ze + 0.2)),
                Vector((wx0 - ov, dy_dm, ze + 2.15)), Vector((wxm, dy_dm, ze + 2.25)), [(0, 0), (2, 0), (2, 1), (0, 1)], M["MPFRF"])

    # 3. NW square light-grey flat-roofed link/stair bay (wx=713.8..721.4 -> lx=-30.6..-23.0, ly=+0.8..+8.6)
    fx0, fx1, fy0, fy1 = -30.6, -23.0, 0.8, 8.6
    zf_top = pz0 + 5.45
    ab.add_box((fx0, fy0, z_sk), (fx1, fy1, zf_top), M["MBR"], uv_scale=UV_BRK, skip_faces=("bottom",))
    ab.add_box((fx0 - 0.14, fy0 - 0.14, zf_top), (fx1 + 0.14, fy1 + 0.14, zf_top + 0.24), MAT_ANTHRACITE)
    ab.add_quad(Vector((fx0 + 0.25, fy0 + 0.25, zf_top + 0.26)), Vector((fx1 - 0.25, fy0 + 0.25, zf_top + 0.26)),
                Vector((fx1 - 0.25, fy1 - 0.25, zf_top + 0.26)), Vector((fx0 + 0.25, fy1 - 0.25, zf_top + 0.26)),
                [(0, 0), (2.5, 0), (2.5, 2.5), (0, 2.5)], M["MSLP"])

    # 4. North terracotta gable pavilion wing (wx=715.2..723.4 -> lx=-29.2..-21.0, ly=+7.4..+17.0)
    nx0_p, nx1_p, ny0_p, ny1_p = -29.2, -21.0, 7.4, 17.0
    nxm_p = 0.5 * (nx0_p + nx1_p)
    zn_e, zn_r = pz0 + 4.15, pz0 + 7.15
    ab.add_box((nx0_p, ny0_p, z_sk), (nx1_p, ny1_p, zn_e), M["MBR"], uv_scale=UV_BRK, skip_faces=("bottom",))
    ab.add_poly([Vector((nx1_p, ny1_p, zn_e)), Vector((nx0_p, ny1_p, zn_e)), Vector((nxm_p, ny1_p, zn_r))],
                [(0, 0), (3, 0), (1.5, 1.5)], M["MBR"])
    ab.add_poly([Vector((nx0_p, ny0_p, zn_e)), Vector((nx1_p, ny0_p, zn_e)), Vector((nxm_p, ny0_p, zn_r))],
                [(0, 0), (3, 0), (1.5, 1.5)], M["MBR"])
    ab.add_quad(Vector((nx0_p - 0.45, ny1_p + 0.45, zn_e - 0.24)), Vector((nx0_p - 0.45, ny0_p - 0.45, zn_e - 0.24)),
                Vector((nxm_p, ny0_p - 0.45, zn_r)), Vector((nxm_p, ny1_p + 0.45, zn_r)),
                [(0, 0), (3.5, 0), (3.5, 2.2), (0, 2.2)], M["MPFRF"])
    ab.add_quad(Vector((nx1_p + 0.45, ny0_p - 0.45, zn_e - 0.24)), Vector((nx1_p + 0.45, ny1_p + 0.45, zn_e - 0.24)),
                Vector((nxm_p, ny1_p + 0.45, zn_r)), Vector((nxm_p, ny0_p - 0.45, zn_r)),
                [(0, 0), (3.5, 0), (3.5, 2.2), (0, 2.2)], M["MPFRF"])
    ab.add_box((nx0_p - 0.45, ny0_p - 0.45, zn_e - 0.32), (nx1_p + 0.45, ny1_p + 0.45, zn_e - 0.22), MAT_ANTHRACITE)

    # 5. Subtle dark-framed recessed parish windows on West, South & Courtyard walls + dark Schaukasten
    for wy_w in (-23.0, -17.5, -12.0, -6.5, -1.5, 4.5):
        xw_f = (fx0 if wy_w > 1.0 else wx0) - 0.02
        ab.add_quad(Vector((xw_f, wy_w + 0.72, pz0 + 1.18)), Vector((xw_f, wy_w - 0.72, pz0 + 1.18)),
                    Vector((xw_f, wy_w - 0.72, pz0 + 2.82)), Vector((xw_f, wy_w + 0.72, pz0 + 2.82)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["MGLS"])
        ab.add_box((xw_f - 0.04, wy_w - 0.78, pz0 + 1.10), (xw_f + 0.03, wy_w + 0.78, pz0 + 1.20), M["MSTN"])
        ab.add_box((xw_f - 0.04, wy_w - 0.03, pz0 + 1.18), (xw_f + 0.02, wy_w + 0.03, pz0 + 2.82), M["MMUL"])
    for lx_s in (-27.2, -21.4, -15.6, -9.8, -4.0, 1.2):
        ab.add_quad(Vector((lx_s - 0.85, sy0 - 0.02, pz0 + 1.18)), Vector((lx_s + 0.85, sy0 - 0.02, pz0 + 1.18)),
                    Vector((lx_s + 0.85, sy0 - 0.02, pz0 + 2.82)), Vector((lx_s - 0.85, sy0 - 0.02, pz0 + 2.82)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["MGLS"])
        ab.add_box((lx_s - 0.92, sy0 - 0.05, pz0 + 1.10), (lx_s + 0.92, sy0 + 0.03, pz0 + 1.20), M["MSTN"])
        ab.add_box((lx_s - 0.03, sy0 - 0.05, pz0 + 1.18), (lx_s + 0.03, sy0 + 0.02, pz0 + 2.82), M["MMUL"])
    for lx_c in (-17.5, -12.0, -6.5):
        ab.add_quad(Vector((lx_c + 0.85, sy1 + 0.02, pz0 + 1.10)), Vector((lx_c - 0.85, sy1 + 0.02, pz0 + 1.10)),
                    Vector((lx_c - 0.85, sy1 + 0.02, pz0 + 2.88)), Vector((lx_c + 0.85, sy1 + 0.02, pz0 + 2.88)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["MGLS"])
        ab.add_box((lx_c - 0.92, sy1 - 0.02, pz0 + 1.02), (lx_c + 0.92, sy1 + 0.05, pz0 + 1.12), M["MSTN"])
    # Courtyard parish oak portal & dark-anthracite Schaukasten noticeboard
    ab.add_box((-2.2, sy1 - 0.02, pz0 + 0.05), (-0.3, sy1 + 0.14, pz0 + 2.48), M["MDOOR"])
    ab.add_box((-2.4, sy1, pz0 + 2.48), (-0.1, sy1 + 0.95, pz0 + 2.64), MAT_ANTHRACITE)
    ab.add_box((0.85, sy1 + 0.02, pz0 + 1.10), (3.45, sy1 + 0.20, pz0 + 2.38), MAT_ANTHRACITE)
    ks.add_v4_sign_quad(ab, (3.36, sy1 + 0.22, pz0 + 1.18), (0.94, sy1 + 0.22, pz0 + 1.18),
                        (0.94, sy1 + 0.22, pz0 + 2.30), (3.36, sy1 + 0.22, pz0 + 2.30), "schaukasten", M["MS4"])

    # Comment #43: Steep dark red-brown pyramid/hipped west chapel roof peak + anti-aliased dark metal finial spire
    # Centered at (lx=-20.4, ly=-3.3 -> world wx=724.0, wz=-62.2 -> exact u=266 px, y_sheet=281..305 px in compare_04!)
    cx_wc, cy_wc = -20.4, -3.3
    hw_wc = 6.25
    z_wc0 = lxy_to_ts(cx_wc, cy_wc).z
    z_wc_eave = z_wc0 + 8.85
    z_wc_apex = z_wc0 + 18.15
    ab.add_box((cx_wc - hw_wc + 0.45, cy_wc - hw_wc + 0.45, z_wc0 - 1.5),
               (cx_wc + hw_wc - 0.45, cy_wc + hw_wc - 0.45, z_wc_eave + 0.12),
               M["MBR"], uv_scale=2.0, skip_faces=("bottom",))
    wc_corners = [
        Vector((cx_wc - hw_wc, cy_wc - hw_wc, z_wc_eave)),
        Vector((cx_wc + hw_wc, cy_wc - hw_wc, z_wc_eave)),
        Vector((cx_wc + hw_wc, cy_wc + hw_wc, z_wc_eave)),
        Vector((cx_wc - hw_wc, cy_wc + hw_wc, z_wc_eave)),
    ]
    wc_apex_pt = Vector((cx_wc, cy_wc, z_wc_apex))
    for k_wc in range(4):
        pa_wc = wc_corners[k_wc]
        pb_wc = wc_corners[(k_wc + 1) % 4]
        ab.add_poly([pa_wc, pb_wc, wc_apex_pt], [(0, 0), (4.5, 0), (2.25, 4.2)], M["MRF"])
        ab.add_cyl(pa_wc - Vector((0, 0, 0.05)), pb_wc - Vector((0, 0, 0.05)), 0.065, 0.065, 6, MAT_ANTHRACITE)
    ab.add_quad(wc_corners[3], wc_corners[2], wc_corners[1], wc_corners[0],
                [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
    # Anti-aliased ~2.4 m dark slate/iron finial spire + orb + crossbars so EEVEE renders crisp 2px spirelet at 92 m!
    ab.add_cyl(Vector((cx_wc, cy_wc, z_wc_apex - 0.18)), Vector((cx_wc, cy_wc, z_wc_apex + 0.30)), 0.18, 0.12, 8, M["MSL"])
    ab.add_cyl(Vector((cx_wc, cy_wc, z_wc_apex + 0.25)), Vector((cx_wc, cy_wc, z_wc_apex + 2.40)), 0.115, 0.046, 8, M["MSPIR"])
    ab.add_cyl(Vector((cx_wc, cy_wc, z_wc_apex + 1.18)), Vector((cx_wc, cy_wc, z_wc_apex + 1.38)), 0.13, 0.13, 8, M["MSPIR"])
    ab.add_cyl(Vector((cx_wc - 0.42, cy_wc, z_wc_apex + 1.82)), Vector((cx_wc + 0.42, cy_wc, z_wc_apex + 1.82)), 0.044, 0.044, 6, M["MSPIR"])
    ab.add_cyl(Vector((cx_wc, cy_wc - 0.42, z_wc_apex + 1.82)), Vector((cx_wc, cy_wc + 0.42, z_wc_apex + 1.82)), 0.044, 0.044, 6, M["MSPIR"])

    add_organic_formhecke_world(ab, ts, 713.6, -37.1, 749.0, -37.1, M["MHGD"], M["MHGL"], h=1.05, w=0.88, seed=7440)
    add_organic_formhecke_world(ab, ts, 712.8, -63.0, 712.8, -38.8, M["MHGD"], M["MHGL"], h=1.22, w=0.90, seed=7441)
    add_organic_formhecke_world(ab, ts, 750.2, -41.0, 750.2, -48.5, M["MHGD"], M["MHGL"], h=0.90, w=0.84, seed=7442)


def build_kirche_platz_v11(T):
    src_path = os.path.join(V300_DIR, "build_zob_v7_kirche_surroundings.py")
    lines = open(src_path, "r", encoding="utf-8").readlines()
    s_idx = next(i for i, l in enumerate(lines) if l.startswith("def build_v7_kirche_christus_erloeser(T):"))
    e_idx = next(i for i in range(s_idx + 1, len(lines)) if lines[i].startswith("def build_v7_marktplatz_civic"))
    fn_lines = lines[s_idx:e_idx]

    out_lines = []
    in_pfarramt = False
    skip_tower = False
    for ln in fn_lines:
        if ln.startswith("def build_v7_kirche_christus_erloeser(T):"):
            out_lines.append("def build_kirche_platz_v11_exec(T):\n")
            continue

        # Replace entire old axis-aligned tower (# A.) with rotated 1:1 airtight corner-gablet tower!
        if "# A. 41.4 m FREE-STANDING SQUARE CLINKER BELL TOWER" in ln:
            skip_tower = True
            out_lines.append(ln)
            out_lines.append("    _build_rotated_airtight_kirche_tower(ab, mats, M, 14.0, -10.0, lxy_to_ts(14.0, -10.0).z, UV_BRK)\n\n")
            continue
        if skip_tower:
            if "# B. OCTAGONAL RED-BRICK NAVE" in ln:
                skip_tower = False
                out_lines.append(ln)
            continue

        # Comment #26: Clean dark red-brown Hessian NF Klinker brick + weathered dark red-brown clay roof tiles!
        if '("MBR",   _make_kirche_pbr_mat("Kirche_HessianBrick"' in ln:
            out_lines.append('        ("MBR",   _make_clean_nf_klinker_mat("Kirche_HessianBrick", tint=(0.88, 0.84, 0.82))),\n')
            continue
        if '("MNBR",  _make_kirche_pbr_mat("Kirche_NicheBrickAO"' in ln:
            out_lines.append('        ("MNBR",  _make_clean_nf_klinker_mat("Kirche_NicheBrickAO", tint=(0.56, 0.52, 0.50))),\n')
            continue
        if '("MRF",   _make_kirche_pbr_mat("Kirche_TerracottaRoof"' in ln:
            out_lines.append('        ("MRF",   upk.make_polyhaven_pbr_mat("Kirche_WeatheredClayRoofPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.56, 0.36, 0.28), roughness=0.82, normal_strength=0.80, max_dim=512)),\n')
            out_lines.append('        ("MPFRF", upk.make_polyhaven_pbr_mat("Pfarramt_TerraRoofPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg", tint=(0.74, 0.43, 0.31), roughness=0.80, normal_strength=0.82, max_dim=512)),\n')
            out_lines.append('        ("MCOURTPAV", upk.make_polyhaven_pbr_mat("Platz_TerraCourtBrickPH", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", "cobblestone_02_rough.jpg", tint=(0.74, 0.52, 0.44), roughness=0.84, normal_strength=0.78, max_dim=512)),\n')
            continue
        if '("MSTN",  make_solid_mat("Kirche_LightStoneSill"' in ln:
            out_lines.append('        ("MSTN",  make_solid_mat("Kirche_DarkStoneSill", (0.28, 0.27, 0.26), roughness=0.86, spec=0.12)),\n')
            continue
        if '("MPINT", make_solid_mat("Pfarramt_WarmInterior"' in ln:
            out_lines.append('        ("MPINT", make_solid_mat("Pfarramt_ShadedInterior", (0.14, 0.14, 0.13), roughness=0.82, spec=0.14)),\n')
            continue
        if '("MCOP",  make_solid_mat("Kirche_StoneCoping"' in ln:
            out_lines.append('        ("MCOP",  upk.make_polyhaven_pbr_mat("Kirche_StoneCopingPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", tint=(0.52, 0.52, 0.52), roughness=0.86, normal_strength=0.68, max_dim=512)),\n')
            continue
        if '("MBOG",  make_packed_img_mat("Platz_Bogenpflaster"' in ln:
            out_lines.append('        ("MBOG",  upk.make_polyhaven_pbr_mat("Platz_BogenpflasterPH", "cobblestone_02_diff.jpg", "cobblestone_02_nor.jpg", "cobblestone_02_rough.jpg", tint=(0.82, 0.82, 0.80), roughness=0.85, normal_strength=0.78, max_dim=512)),\n')
            continue
        if '("MSLP",  make_packed_img_mat("Platz_SlateForecourt"' in ln:
            out_lines.append('        ("MSLP",  upk.make_polyhaven_pbr_mat("Platz_SlateForecourtPH", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg", tint=(0.56, 0.58, 0.62), roughness=0.78, normal_strength=0.72, max_dim=512)),\n')
            continue
        if '("MHGD",  make_solid_mat("Kirche_BoxwoodDark"' in ln:
            out_lines.append('        ("MHGD",  upk.make_polyhaven_pbr_mat("Kirche_HedgeCorePH", "park_dirt_diff.jpg", "park_dirt_nor.jpg", tint=(0.24, 0.35, 0.19), roughness=0.96, normal_strength=0.65, max_dim=512)),\n')
            continue
        if '("MHGL",  make_solid_mat("Kirche_BoxwoodLit"' in ln:
            out_lines.append('        ("MHGL",  upk.make_organic_hedge_foliage_mat("Kirche_HedgeLeafMask", tint=(0.90, 0.98, 0.86))),\n')
            continue

        # Steepen main octagonal nave pyramid slightly + crisp slim finial spire
        if 'n_apex = Vector((nx, ny, nz0 + 20.95))' in ln:
            out_lines.append('    n_apex = Vector((nx, ny, nz0 + 22.10))\n')
            continue
        if 'ab.add_cyl(Vector((nx, ny, nz0 + 20.7)), Vector((nx, ny, nz0 + 22.55))' in ln:
            out_lines.append('    ab.add_cyl(Vector((nx, ny, nz0 + 21.85)), Vector((nx, ny, nz0 + 24.45)), 0.12, 0.048, 8, M["MSPIR"])\n')
            continue

        if '728.0, -63.5, 749.5, -50.8' in ln or '715.0, -45.5, 756.5, -36.5' in ln:
            continue
        if 'add_sculpted_3d_hedge(ab, ts, 718.5, -37.2' in ln:
            continue

        if '# C. DETAILED L-SHAPED KATHOLISCHES PFARRAMT' in ln:
            in_pfarramt = True
            out_lines.append(ln)
            out_lines.append('    _build_pfarramt_lwing_and_courtyard(ab, ts, lxy_to_ts, M, UV_BRK)\n')
            continue

        if '# D. EXACT TERRAIN-GROUNDED PLATZ DES FRIEDENS PODIUM' in ln:
            out_lines.append('''    # Curved red-brick retaining wall & raised planters on Platz des Friedens
    rw_pts = [(756.5, -62.5), (761.0, -64.5), (765.5, -69.0), (767.5, -75.0), (766.0, -82.0)]
    for ri in range(len(rw_pts) - 1):
        xa, za = rw_pts[ri]
        xb, zb = rw_pts[ri + 1]
        pa = ts.to_local(xa, za)
        pb_w = ts.to_local(xb, zb)
        dv = pb_w - pa
        L_w = math.hypot(dv.x, dv.y)
        yaw_w = math.atan2(dv.y, dv.x)
        pm = (pa + pb_w) * 0.5
        ab.add_oriented_box(pm + Vector((0, 0, 0.25)), Vector((L_w + 0.12, 0.36, 0.95)), (0.0, 0.0, yaw_w), M["MBR"])
        ab.add_oriented_box(pm + Vector((0, 0, 0.76)), Vector((L_w + 0.16, 0.44, 0.09)), (0.0, 0.0, yaw_w), M["MCOP"])
    for pl_i, (pl_x, pl_z, pl_w, pl_d) in enumerate([(766.8, -86.2, 5.2, 2.2), (762.4, -90.6, 5.2, 2.2)]):
        pc = ts.to_local(pl_x, pl_z)
        ab.add_box((pc.x - pl_w * 0.5, pc.y - pl_d * 0.5, pc.z - 0.45), (pc.x + pl_w * 0.5, pc.y + pl_d * 0.5, pc.z + 0.50), M["MCOP"], uv_scale=1.6)
        ab.add_box((pc.x - pl_w * 0.46, pc.y - pl_d * 0.5 - 0.16, pc.z + 0.46), (pc.x + pl_w * 0.46, pc.y - pl_d * 0.5 + 0.20, pc.z + 0.54), M["MPLK"])
        ab.add_box((pc.x - pl_w * 0.44, pc.y - pl_d * 0.42, pc.z + 0.44), (pc.x + pl_w * 0.44, pc.y + pl_d * 0.42, pc.z + 0.48), M["MSOIL"])
        upk.add_organic_trimmed_hedge(
            ab.bm, ab.uv, (pc.x - pl_w * 0.38, pc.y), (pc.x + pl_w * 0.38, pc.y), lambda x, y, _z=pc.z + 0.48: _z,
            width=pl_d * 0.72, height=0.62, core_mat_idx=M["MHGD"], leaf_mat_idx=M["MHGL"],
            seed=7460 + pl_i, leaf_card_size=0.38,
        )

''')
            in_pfarramt = False
            out_lines.append(ln)
            continue

        if in_pfarramt:
            continue

        if 'return export_v7_glb(' in ln:
            ln = '    return _export_compacted_glb(ab, mats, "Baunatal_Kirche_Christus_Erloeser_v11", "baunatal_kirche_christus_erloeser", max_mib=3.36, max_opaque=512, jpeg_q=78)\n'
        out_lines.append(ln)

    ns = dict(ks.__dict__)
    ns["TEX_Z5"] = TEX_Z5
    ns["upk"] = upk
    ns["twk"] = twk
    ns["_make_clean_nf_klinker_mat"] = _make_clean_nf_klinker_mat
    ns["add_organic_formhecke_world"] = add_organic_formhecke_world
    ns["_build_rotated_airtight_kirche_tower"] = _build_rotated_airtight_kirche_tower
    ns["_build_pfarramt_lwing_and_courtyard"] = _build_pfarramt_lwing_and_courtyard
    ns["_export_compacted_glb"] = _export_compacted_glb
    exec("".join(out_lines), ns)
    return ns["build_kirche_platz_v11_exec"](T)


def build_se_carl_bantzer_fitness_v11(T):
    """Rebuilds zob_se_carl_bantzer_fitness.glb from build_zob_v10_surroundings.py's
    build_zob_se_carl_bantzer_fitness_v10 with add_balconies=False on seed=10821 so the
    north/west apartment facade has clean recessed windows without balconies pasted over
    regular windows (All-time Fitness brick base, panoramic glazing, canopy & sign intact)."""
    src_path = os.path.join(ZOB_V7_DIR, "build_zob_v10_surroundings.py")
    lines = open(src_path, "r", encoding="utf-8").readlines()
    s_idx = next(i for i, l in enumerate(lines) if l.startswith("def build_zob_se_carl_bantzer_fitness_v10(T):"))
    e_idx = next(i for i in range(s_idx + 1, len(lines)) if lines[i].startswith("def main():"))
    fn_lines = lines[s_idx:e_idx]

    from zob_v6_archkit import (
        add_3d_recessed_window_facade,
        add_parking_stripes_world,
        add_modern_streetlamp,
    )
    import zob_v9_layout as lay

    out_lines = []
    in_doc = False
    for ln in fn_lines:
        if ln.startswith("def build_zob_se_carl_bantzer_fitness_v10(T):"):
            out_lines.append("def build_se_carl_bantzer_fitness_v11_exec(T):\n")
            if '"""' in ln:
                in_doc = True
            continue
        if in_doc:
            if '"""' in ln:
                in_doc = False
            continue
        # Strip non-ASCII comments inherited from v10 source to keep rewritten code ASCII-only.
        if "#" in ln and any(ord(ch) > 127 for ch in ln):
            ln = ln.split("#", 1)[0].rstrip() + "\n"
        if '("StripeWht",  make_solid_mat("SE10_StripeWhite"' in ln:
            out_lines.append(ln)
            out_lines.append('        ("THA7",       twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24))),\n')
            continue
        if "ab = ArchBuilder()" in ln:
            out_lines.append('    archkit.set_default_tha7_materials(M["THA7"], None)\n')
            out_lines.append(ln)
            continue
        if "add_balconies=True" in ln:
            ln = ln.replace("add_balconies=True", "add_balconies=False")
        if "return export_v10_glb(" in ln:
            out_lines.append('    archkit.set_default_tha7_materials(None, None)\n')
            out_lines.append('    return _export_compacted_glb(ab, mats, "ZOB_SE_Carl_Bantzer_Fitness_v11", "zob_se_carl_bantzer_fitness", max_mib=3.35, max_opaque=512, jpeg_q=82)\n')
            continue
        out_lines.append(ln)

    ns = dict(ks.__dict__)
    ns["ks"] = ks
    ns["upk"] = upk
    ns["twk"] = twk
    ns["archkit"] = archkit
    ns["TEX_V9"] = os.path.join(ZOB_V7_DIR, "textures_v9")
    ns["TEX_V10"] = TEX_V10
    ns["TEX_V7_ZOB"] = os.path.join(V300_DIR, "textures_zob_v7")
    ns["FSBSurfaceSampler"] = fsu.FSBSurfaceSampler
    ns["lay"] = lay
    ns["add_3d_recessed_window_facade"] = add_3d_recessed_window_facade
    ns["add_parking_stripes_world"] = add_parking_stripes_world
    ns["add_modern_streetlamp"] = add_modern_streetlamp
    ns["_export_compacted_glb"] = _export_compacted_glb
    exec("".join(out_lines), ns)
    return ns["build_se_carl_bantzer_fitness_v11_exec"](T)


def clean_se_carl_bantzer_fitness_west_parking():
    """Comment #47: Strips the 12 legacy raised perpendicular concrete/asphalt parking stalls, curbs,
    white divider stripes & wheelstops protruding west of groundMask (wx < 748.4, local x < -17.6)
    inside zob_se_carl_bantzer_fitness.glb while keeping All-time Fitness (wx = 748.5..788.0) 100% intact!"""
    import bmesh
    clear_scene()
    final_glb = os.path.join(LANDMARKS_DIR, "zob_se_carl_bantzer_fitness.glb")
    if not os.path.isfile(final_glb):
        return
    bpy.ops.import_scene.gltf(filepath=final_glb)
    removed_faces = 0
    kept_tris = 0
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.data is None:
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted_safe()
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_del = []
        for f in bm.faces:
            cw = mw @ f.calc_center_median()
            # Blender X matches glTF local X (anchor wx = 766.0 -> x < -17.6 means wx < 748.4)
            if cw.x < -17.6:
                to_del.append(f)
        if to_del:
            removed_faces += len(to_del)
            bmesh.ops.delete(bm, geom=to_del, context="FACES")
            loose_v = [v for v in bm.verts if not v.link_faces]
            if loose_v:
                bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
            bm.to_mesh(obj.data)
            obj.data.update()
        kept_tris += sum(len(f.verts) - 2 for f in bm.faces)
        bm.free()

    raw_glb = os.path.join(EXPORT_DIR, "zob_se_carl_bantzer_fitness_trimmed_raw.glb")
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.35, max_opaque_side=512, max_alpha_side=1024, jpeg_quality=82,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(
        f"[Z5 zob_se_carl_bantzer_fitness  TRIM] {kept_tris:,} tris (removed_west_stall_faces={removed_faces}) | "
        f"{rep['size_mib']:.3f} MiB | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}"
    )
    assert ok, f"Hard gate failure for zob_se_carl_bantzer_fitness: {rep['errors']}"


def main():
    only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
    targets = set(only[0].split(",")) if only else {"all"}
    T = ks._v7_tex_paths()
    print(f"=== BUILDING Z5 (ZOB v11 ULTRA-FIDELITY) SURROUNDING BUILDINGS & PLAZA HEDGES (only={sorted(targets)}) ===")
    if "all" in targets or "carl_bantzer" in targets:
        build_carl_bantzer_south_v11(T)
    if "all" in targets or "carl_bantzer" in targets or "fitness" in targets:
        build_se_carl_bantzer_fitness_v11(T)
        clean_se_carl_bantzer_fitness_west_parking()
    if "all" in targets or "marktplatz" in targets:
        build_marktplatz_civic_v11(T)
    if "all" in targets or "kirche" in targets:
        build_kirche_platz_v11(T)


if __name__ == "__main__":
    main()
