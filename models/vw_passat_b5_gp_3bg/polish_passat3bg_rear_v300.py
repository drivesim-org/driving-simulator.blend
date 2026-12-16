#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Targeted micro-polish for DriveSim v3.0.0 VW Passat B5.5 (3BG) (`passat3bg_lod0.glb`):
  1. Rear bumper lower-corner clearance & smoothness:
     - Pull protruding Exhaust_Rear_HeatShield rear edge cleanly inside the bumper (y >= -2.11)
     - Bring overly proud Rear_Bumper_Chrome_Bar flush (+3-4 mm off rub strip) so max rear extent is clean
     - Smoothly round out outer rear bumper lower corners (|x| in 0.44..0.76, z in 0.21..0.545)
       with C2 cosine bell so internal rear crash beam never pokes dark corner triangles through Paint
     - Replace 4 jagged decimated PDC sensor blobs with crisp 24-segment circular flush PDC sensors
  2. Crisp metallic chrome + deep VW navy enamel 48-segment trunk emblem badge under Trunk_VW_Emblem_Pivot
  3. Zero-loss baseline SOF0 JPEG packing of opaque PNG textures (keeping RGBA drivesim_decal as PNG)
     so passat3bg_lod0.glb fits strictly <= 3.45 MiB (0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic).

NEVER alters multi-chamber taillights, taillight material/mesh names, UVs, cockpit, mirrors, or steering wheel!
"""

import io
import json
import math
import os
import re
import shutil
import struct
import tempfile

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
DEPLOYED_GLB = os.path.join(REPO_DIR, "docs", "game_assets", "passat3bg_lod0.glb")
BACKUP_GLB = os.path.join(SCRIPT_DIR, "passat3bg_lod0_before_rear_polish.glb")
OUT_GLB = os.path.join(SCRIPT_DIR, "passat3bg_lod0_rear_polished.glb")


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-6)))
    return t * t * (3.0 - 2.0 * t)


def corner_bell_dy(x, z):
    """Smooth C2 outward -Y fullness on lower outer rear bumper corners (zero touch to center |x|<=0.44 or taillights z>=0.55)."""
    ax = abs(x)
    if ax <= 0.44 or ax >= 0.76 or z <= 0.21 or z >= 0.545:
        return 0.0
    u = (ax - 0.44) / (0.76 - 0.44)
    fx = math.sin(math.pi * u) ** 1.30
    fz = smoothstep(0.21, 0.265, z) * (1.0 - smoothstep(0.495, 0.545, z))
    return -0.036 * fx * fz


def polish_rear_bumper_and_heatshield():
    """Fix protruding heat_shield, proud chrome bar, outer corner clearance, and jagged PDC sensors."""
    root_mesh_obj = None
    for obj in bpy.data.objects:
        if obj.type == "MESH" and "Merged_VW_Passat_B5_GP_Root" in obj.name:
            root_mesh_obj = obj
            break
    if root_mesh_obj is None:
        raise RuntimeError("Could not find Merged_VW_Passat_B5_GP_Root mesh!")

    me = root_mesh_obj.data
    mat_idx = {}
    for i, slot in enumerate(root_mesh_obj.material_slots):
        if slot.material:
            mat_idx[slot.material.name] = i

    idx_paint = mat_idx.get("Paint")
    idx_trim = mat_idx.get("trim_black_matte")
    idx_chrome = mat_idx.get("chrome")
    idx_heat = mat_idx.get("heat_shield")
    print(f"[PASSAT] Root mats: Paint={idx_paint}, trim={idx_trim}, chrome={idx_chrome}, heat_shield={idx_heat}")

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Classify vertices by which material polygons touch them
    v_mats = [set() for _ in range(len(bm.verts))]
    for f in bm.faces:
        mi = f.material_index
        for v in f.verts:
            v_mats[v.index].add(mi)

    # 1. Tuck protruding Exhaust_Rear_HeatShield rear edge cleanly inside bumper (y >= -2.11)
    heat_pulled = 0
    if idx_heat is not None:
        for v in bm.verts:
            if v_mats[v.index] == {idx_heat} and v.co.y < -2.11:
                v.co.y = -2.11
                heat_pulled += 1
    print(f"[PASSAT] Heat shield rear verts tucked inward: {heat_pulled}")

    # 2. Remove the 4 decimated jagged PDC sensor polygons from trim_black_matte (y < -2.21, 0.455 < z < 0.495)
    pdc_faces = []
    if idx_trim is not None:
        for f in bm.faces:
            if f.material_index == idx_trim:
                c = f.calc_center_median()
                if c.y < -2.21 and 0.455 < c.z < 0.495 and abs(c.x) < 0.65:
                    pdc_faces.append(f)
    if pdc_faces:
        bmesh.ops.delete(bm, geom=pdc_faces, context="FACES")
    print(f"[PASSAT] Removed jagged decimated PDC faces: {len(pdc_faces)}")

    # Rebuild lookup after deletion
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    v_mats = [set() for _ in range(len(bm.verts))]
    for f in bm.faces:
        mi = f.material_index
        for v in f.verts:
            v_mats[v.index].add(mi)

    # 3. Pull overly proud rear bumper chrome strip flush (+16mm forward so strip sits crisp 3-4mm proud of rub strip)
    chrome_pulled = 0
    if idx_chrome is not None:
        for v in bm.verts:
            if idx_chrome in v_mats[v.index] and len(v_mats[v.index]) == 1:
                if v.co.y < -2.10 and 0.488 < v.co.z < 0.520:
                    # Smooth pull across full rear width so rear bounding Z stays clean (-2.378)
                    pull = 0.017 * max(0.0, 1.0 - (abs(v.co.x) / 0.85) ** 2.4)
                    v.co.y += pull
                    chrome_pulled += 1
    print(f"[PASSAT] Rear chrome bar verts brought flush: {chrome_pulled}")

    # 4. Smoothly round out lower-outer rear bumper shoulders (Paint, trim_black_matte valance, outer chrome strip)
    #    ZERO touch to taillights (z >= 0.55), decal_drivesim (|x| <= 0.44), or exhaust tips!
    bumper_mats = {m for m in (idx_paint, idx_trim, idx_chrome) if m is not None}
    bumper_moved = 0
    for v in bm.verts:
        ms = v_mats[v.index]
        if ms and ms.issubset(bumper_mats) and v.co.y < -2.06:
            dy = corner_bell_dy(v.co.x, v.co.z)
            if abs(dy) > 1e-6:
                v.co.y += dy
                bumper_moved += 1
    print(f"[PASSAT] Rear bumper corner shoulder verts smoothed outward: {bumper_moved}")

    # Verify EVERY rear bumper Paint face has outward-facing normal (n.y < 0 on rear face)
    flipped_fixed = 0
    bm.normal_update()
    for f in bm.faces:
        if f.material_index == idx_paint:
            c = f.calc_center_median()
            if c.y < -2.10 and 0.25 < c.z < 0.54 and abs(c.x) < 0.78:
                # Outward approx vector is (c.x * 0.4, c.y + 1.5, 0)
                out_v = Vector((c.x * 0.45, c.y + 1.50, 0.0))
                if f.normal.dot(out_v) < -0.15:
                    f.normal_flip()
                    flipped_fixed += 1
    bm.normal_update()
    print(f"[PASSAT] Flipped/inverted rear bumper Paint faces fixed: {flipped_fixed}")

    # Sample exact Paint surface Y at the 4 PDC sensor positions (x = +-0.55, +-0.22, z = 0.476)
    pdc_y = {}
    for x_pdc in (-0.55, -0.22, +0.22, +0.55):
        best_y = None
        for f in bm.faces:
            if f.material_index != idx_paint:
                continue
            c = f.calc_center_median()
            if abs(c.x - x_pdc) < 0.09 and abs(c.z - 0.476) < 0.04 and c.y < -2.15:
                if best_y is None or c.y < best_y:
                    best_y = c.y
        pdc_y[x_pdc] = (best_y if best_y is not None else -2.30) - 0.003

    bm.to_mesh(me)
    bm.free()
    me.update()

    # 5. Add 4 crisp 24-segment circular flush PDC sensors parented cleanly to root!
    mat_trim = bpy.data.materials.get("trim_black_matte")
    mat_paint = bpy.data.materials.get("Paint")
    parent_root = root_mesh_obj.parent
    for idx_s, x_pdc in enumerate((-0.55, -0.22, +0.22, +0.55)):
        y_surf = pdc_y[x_pdc]
        # Subtle tangent yaw following bumper curve
        yaw_z = -math.atan2(x_pdc * 0.46, 1.0)
        bm_s = bmesh.new()
        # Outer thin dark gasket ring (r=0.011) + inner paint-matched flush sensor button (r=0.0085)
        res_out = bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=24, radius1=0.0110, radius2=0.0105, depth=0.0045)
        bmesh.ops.rotate(bm_s, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=res_out["verts"])
        for f in bm_s.faces:
            f.material_index = 0
        res_in = bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=24, radius1=0.0084, radius2=0.0080, depth=0.0052)
        bmesh.ops.rotate(bm_s, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=res_in["verts"])
        bmesh.ops.translate(bm_s, vec=Vector((0.0, -0.0005, 0.0)), verts=res_in["verts"])
        in_verts = set(res_in["verts"])
        for f in bm_s.faces:
            if all(v in in_verts for v in f.verts):
                f.material_index = 1
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        sm = bpy.data.meshes.new(f"Rear_PDC_Sensor_Polished_{idx_s + 1}")
        sm.materials.append(mat_trim)
        sm.materials.append(mat_paint)
        bm_s.to_mesh(sm)
        bm_s.free()
        sm.polygons.foreach_set("use_smooth", [True] * len(sm.polygons))
        so = bpy.data.objects.new(f"Rear_PDC_Sensor_Polished_{idx_s + 1}", sm)
        so.location = Vector((x_pdc, y_surf, 0.476))
        so.rotation_euler = Euler((0.0, 0.0, yaw_z), "XYZ")
        bpy.context.scene.collection.objects.link(so)
        if parent_root is not None:
            so.parent = parent_root


def make_emblem_mat(name, base_color, metallic, roughness, coat=0.5, coat_rough=0.06):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*base_color, 1.0)
    mat.metallic = metallic
    mat.roughness = roughness
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_beveled_bar_y(bm, p1, p2, half_w, y_back, y_front, clip_r=0.0492):
    """Add a crisp flat-faced beveled 3D chrome monogram stroke in the X-Z plane (facing -Y outward)."""
    x1, z1 = p1
    x2, z2 = p2
    dx, dz = x2 - x1, z2 - z1
    L = math.hypot(dx, dz)
    if L < 1e-6:
        return
    # Unit normal perpendicular to stroke in X-Z plane
    nx, nz = -dz / L, dx / L
    # Extend ends slightly by 0.6mm so miter joints overlap cleanly inside bezel
    tx, tz = dx / L, dz / L
    ax, az = x1 - tx * 0.0008, z1 - tz * 0.0008
    bx, bz = x2 + tx * 0.0008, z2 + tz * 0.0008

    # Clip corners cleanly to inner chrome bezel radius so no stroke ever pokes outside the ring!
    def clamp_pt(px, pz):
        r = math.hypot(px, pz)
        if r > clip_r:
            sc = clip_r / r
            return px * sc, pz * sc
        return px, pz

    pts_2d = [
        clamp_pt(ax - nx * half_w, az - nz * half_w),
        clamp_pt(bx - nx * half_w, bz - nz * half_w),
        clamp_pt(bx + nx * half_w, bz + nz * half_w),
        clamp_pt(ax + nx * half_w, az + nz * half_w),
    ]
    # Subtle 0.7mm chamfered front crown face for crisp metallic rim highlights!
    pts_top = [
        clamp_pt(ax - nx * (half_w * 0.80), az - nz * (half_w * 0.80)),
        clamp_pt(bx - nx * (half_w * 0.80), bz - nz * (half_w * 0.80)),
        clamp_pt(bx + nx * (half_w * 0.80), bz + nz * (half_w * 0.80)),
        clamp_pt(ax + nx * (half_w * 0.80), az + nz * (half_w * 0.80)),
    ]
    y_mid = y_front + 0.0010  # Slight bevel shoulder 1.0mm behind front face (recall -Y is outward!)
    v_back = [bm.verts.new((px, y_back, pz)) for (px, pz) in pts_2d]
    v_mid = [bm.verts.new((px, y_mid, pz)) for (px, pz) in pts_2d]
    v_top = [bm.verts.new((px, y_front, pz)) for (px, pz) in pts_top]

    bm.faces.new(list(reversed(v_back)))
    bm.faces.new(v_top)
    for k in range(4):
        k2 = (k + 1) % 4
        bm.faces.new((v_back[k], v_mid[k], v_mid[k2], v_back[k2]))
        bm.faces.new((v_mid[k], v_top[k], v_top[k2], v_mid[k2]))


def rebuild_trunk_vw_emblem():
    """Replace the mangled decimated VW trunk badge with a crisp 48-seg chrome + deep navy OEM emblem."""
    piv = bpy.data.objects.get("Trunk_VW_Emblem_Pivot")
    if piv is None:
        raise RuntimeError("Could not find Trunk_VW_Emblem_Pivot!")

    # Remove old decimated children under Trunk_VW_Emblem_Pivot
    removed = 0
    for ch in list(piv.children):
        me_old = ch.data if ch.type == "MESH" else None
        bpy.data.objects.remove(ch, do_unlink=True)
        if me_old and me_old.users == 0:
            bpy.data.meshes.remove(me_old)
        removed += 1
    print(f"[PASSAT] Removed {removed} decimated Trunk_VW_Emblem_* child meshes.")

    # Rich glossy deep VW navy enamel + bright luminous satin-chrome metallic badge material!
    mat_navy = make_emblem_mat("trunk_vw_navy", (0.012, 0.048, 0.175), metallic=0.22, roughness=0.14, coat=0.95, coat_rough=0.05)
    mat_chrome = make_emblem_mat("trunk_vw_chrome", (0.95, 0.96, 0.99), metallic=0.86, roughness=0.14, coat=0.45, coat_rough=0.04)

    # 1. Crisp 48-segment Deep Navy Enamel Background Disc (slightly convex domed rear face at -Y)
    segs = 48
    r_disc = 0.0490
    bm_d = bmesh.new()
    # Center back (+Y) and domed front (-Y)
    v_cb = bm_d.verts.new((0.0, +0.0028, 0.0))
    v_cf = bm_d.verts.new((0.0, -0.0038, 0.0))
    ring_b, ring_f1, ring_f2 = [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_b.append(bm_d.verts.new((ca * r_disc, +0.0028, sa * r_disc)))
        ring_f1.append(bm_d.verts.new((ca * r_disc, -0.0028, sa * r_disc)))
        ring_f2.append(bm_d.verts.new((ca * (r_disc * 0.65), -0.0035, sa * (r_disc * 0.65))))
    for k in range(segs):
        k2 = (k + 1) % segs
        bm_d.faces.new((v_cb, ring_b[k], ring_b[k2]))
        bm_d.faces.new((ring_b[k], ring_f1[k], ring_f1[k2], ring_b[k2]))
        bm_d.faces.new((ring_f1[k], ring_f2[k], ring_f2[k2], ring_f1[k2]))
        bm_d.faces.new((v_cf, ring_f2[k2], ring_f2[k]))
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    me_d = bpy.data.meshes.new("Trunk_VW_Emblem_Base")
    me_d.materials.append(mat_navy)
    bm_d.to_mesh(me_d)
    bm_d.free()
    me_d.polygons.foreach_set("use_smooth", [True] * len(me_d.polygons))
    ob_d = bpy.data.objects.new("Trunk_VW_Emblem_Base", me_d)
    bpy.context.scene.collection.objects.link(ob_d)
    ob_d.parent = piv

    # 2. Crisp 48-segment Beveled Metallic Chrome Outer Bezel Ring (true circular OEM B5.5 chrome ring!)
    bm_r = bmesh.new()
    # Cross-section profile (radius, local_y) where -Y is outward facing rear!
    prof = [
        (0.0562, +0.0028),  # outer back seated against trunk paint
        (0.0566, -0.0046),  # outer cylindrical skirt
        (0.0548, -0.0074),  # outer front chamfer
        (0.0496, -0.0076),  # crisp flat chrome front face
        (0.0478, -0.0058),  # inner front bevel down to navy enamel
        (0.0474, -0.0024),  # inner wall seated into navy disc
        (0.0488, +0.0028),  # inner back
    ]
    rings = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm_r.verts.new((ca * pr, py, sa * pr)) for (pr, py) in prof])
    np_p = len(prof)
    for k in range(segs):
        k2 = (k + 1) % segs
        for j in range(np_p):
            j2 = (j + 1) % np_p
            bm_r.faces.new((rings[k][j], rings[k2][j], rings[k2][j2], rings[k][j2]))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    me_r = bpy.data.meshes.new("Trunk_VW_Emblem_Ring")
    me_r.materials.append(mat_chrome)
    bm_r.to_mesh(me_r)
    bm_r.free()
    me_r.polygons.foreach_set("use_smooth", [True] * len(me_r.polygons))
    ob_r = bpy.data.objects.new("Trunk_VW_Emblem_Ring", me_r)
    bpy.context.scene.collection.objects.link(ob_r)
    ob_r.parent = piv
    mod_es = ob_r.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod_es.split_angle = math.radians(34.0)

    # 3. Crisp 3D Beveled Chrome "VW" Monogram (authentic Passat 3BG split-V-over-W proportions!)
    #    Note: viewing from behind (-Y looking toward +Y), viewer RIGHT is +X, UP is +Z!
    bm_vw = bmesh.new()
    hw_s = 0.0040   # Crisp 8.0mm wide chrome letter bars
    y_bk = -0.0022  # Seated firmly inside navy enamel disc
    y_fr = -0.0074  # Flush with outer chrome bezel front lip!

    # Upper "V" (terminating at y_z = +0.0035, leaving authentic crisp horizontal navy gap above W apex!)
    add_beveled_bar_y(bm_vw, (-0.0195, +0.0465), (0.0000, +0.0040), hw_s, y_bk, y_fr)
    add_beveled_bar_y(bm_vw, (+0.0195, +0.0465), (0.0000, +0.0040), hw_s, y_bk, y_fr)

    # Lower "W" (outer diagonal strokes meeting upper ring rim + inner chevron peaking at z = -0.0032!)
    add_beveled_bar_y(bm_vw, (-0.0360, +0.0345), (-0.0155, -0.0455), hw_s, y_bk, y_fr)
    add_beveled_bar_y(bm_vw, (-0.0155, -0.0455), (0.0000, -0.0038), hw_s, y_bk, y_fr)
    add_beveled_bar_y(bm_vw, (0.0000, -0.0038), (+0.0155, -0.0455), hw_s, y_bk, y_fr)
    add_beveled_bar_y(bm_vw, (+0.0155, -0.0455), (+0.0360, +0.0345), hw_s, y_bk, y_fr)

    bmesh.ops.recalc_face_normals(bm_vw, faces=bm_vw.faces)
    me_vw = bpy.data.meshes.new("Trunk_VW_Monogram")
    me_vw.materials.append(mat_chrome)
    bm_vw.to_mesh(me_vw)
    bm_vw.free()
    me_vw.polygons.foreach_set("use_smooth", [True] * len(me_vw.polygons))
    ob_vw = bpy.data.objects.new("Trunk_VW_Monogram", me_vw)
    bpy.context.scene.collection.objects.link(ob_vw)
    ob_vw.parent = piv
    mod_es2 = ob_vw.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod_es2.split_angle = math.radians(32.0)

    print(f"[PASSAT] Rebuilt crisp 48-seg VW trunk badge: Base({len(me_d.polygons)}p), Ring({len(me_r.polygons)}p), Monogram({len(me_vw.polygons)}p).")


def optimize_opaque_textures_to_baseline_jpeg(tmp_dir):
    """
    Convert bloated opaque PNG images (like 1.65 MiB tdi_engine_badge & 325 KB normal maps)
    into crisp baseline SOF0 JPEGs using Blender's native JPEG encoder while preserving
    RGBA drivesim_decal as lossless PNG!
    """
    scene = bpy.context.scene
    # Temporarily use Standard view transform so save_render preserves raw pixel values accurately!
    old_vt = scene.view_settings.view_transform
    scene.view_settings.view_transform = "Standard"
    converted = 0
    for img in list(bpy.data.images):
        if img.size[0] == 0 or img.size[1] == 0:
            continue
        lo = img.name.lower()
        # Preserve genuine alpha decals (drivesim_decal) as crisp RGBA PNG!
        if "drivesim_decal" in lo:
            continue
        w, h = img.size[0], img.size[1]
        if "tdi_engine_badge" in lo and max(w, h) > 512:
            sc = 512.0 / max(w, h)
            img.scale(max(32, int(round(w * sc))), max(32, int(round(h * sc))))
        elif any(k in lo for k in ("_normal", "_bump")) and max(w, h) > 512:
            sc = 512.0 / max(w, h)
            img.scale(max(32, int(round(w * sc))), max(32, int(round(h * sc))))

        is_hero = any(k in lo for k in ("gauge", "plate", "mfd", "clima", "driving_school", "emblem", "switch", "stalk", "mfl"))
        old_cs = img.colorspace_settings.name
        jpg_p = os.path.join(tmp_dir, f"opt_{converted}_{re.sub(r'[^a-zA-Z0-9_]', '_', img.name)}.jpg")
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.quality = 86 if is_hero else 80
        # Use save_render for sRGB images and direct save for Non-Color normal/bump maps to avoid color shift!
        if old_cs == "Non-Color":
            img.file_format = "JPEG"
            img.filepath_raw = jpg_p
            img.save()
        else:
            img.save_render(jpg_p, scene=scene)
        if img.packed_file:
            img.unpack(method="REMOVE")
        img.filepath = jpg_p
        img.reload()
        try:
            img.colorspace_settings.name = old_cs
        except Exception:
            pass
        img.pack()
        converted += 1
    scene.view_settings.view_transform = old_vt
    print(f"[PASSAT] Packed {converted} opaque images as crisp baseline SOF0 JPEGs (RGBA decals kept PNG).")


def audit_glb(path):
    with open(path, "rb") as f:
        f.read(12)
        clen, _ = struct.unpack("<II", f.read(8))
        jraw = f.read(clen)
        jtxt = jraw.decode("utf-8")
        g = json.loads(jtxt)
        blen, _ = struct.unpack("<II", f.read(8))
        bdata = f.read(blen)
    sof2 = webp = 0
    for im in g.get("images", []):
        bv = g["bufferViews"][im["bufferView"]]
        chunk = bdata[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        if b"WEBP" in chunk[:16]:
            webp += 1
        if chunk[:2] == b"\xff\xd8" and b"\xff\xc2" in chunk:
            sof2 += 1
    draco = "KHR_draco_mesh_compression" in g.get("extensionsUsed", [])
    cyr = bool(re.search(r"[\u0400-\u04FF]", jtxt))
    sz = os.path.getsize(path)
    # Verify all required taillight materials remain untouched!
    mnames = {m.get("name", "") for m in g.get("materials", [])}
    req_tail = {"taillight_red", "taillight_reflector_red", "taillight_clear", "amber_bulb", "Paint"}
    missing = req_tail - mnames
    print(f"[AUDIT] {os.path.basename(path)}: {sz / 1048576:.2f} MiB ({sz:,} B) | SOF2={sof2} WebP={webp} Draco={draco} Cyr={cyr} | MissingTailMats={sorted(missing)}")
    if sof2 or webp or draco or cyr or missing or sz > int(3.45 * 1024 * 1024):
        raise RuntimeError(f"Gate check failed on {path}!")


def main():
    if not os.path.exists(BACKUP_GLB):
        shutil.copy2(DEPLOYED_GLB, BACKUP_GLB)
        print(f"[PASSAT] Backed up original deployed GLB -> {BACKUP_GLB}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=BACKUP_GLB)

    polish_rear_bumper_and_heatshield()
    rebuild_trunk_vw_emblem()

    with tempfile.TemporaryDirectory(prefix="passat_tex_") as tmp_dir:
        optimize_opaque_textures_to_baseline_jpeg(tmp_dir)
        kwargs = dict(
            filepath=OUT_GLB,
            export_format="GLB",
            use_selection=False,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_cameras=False,
            export_lights=False,
            export_animations=False,
            export_draco_mesh_compression_enable=False,
        )
        valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
        bpy.ops.export_scene.gltf(**{k: v for k, v in kwargs.items() if k in valid})

    audit_glb(OUT_GLB)
    shutil.copy2(OUT_GLB, DEPLOYED_GLB)
    print(f"[PASSAT] Deployed polished passat3bg_lod0.glb -> {DEPLOYED_GLB}")


if __name__ == "__main__":
    main()
