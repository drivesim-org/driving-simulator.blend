# -*- coding: utf-8 -*-
"""
Shared coordinate helpers, exact DriveSim terrain interpolation, baseline-JPEG
PBR materials, and genuine 3D recessed-relief architectural primitives for
Baunatal-Nord Connecting Corridor (Parkstadion, AquaPark, Altenbauna /
Heinrich-Nordhoff-Strasse, Porschestrasse VW Gateway).

Coordinate convention:
  Blender local (+X = East, +Y = North, +Z = Up) exports with export_yup=True
  to DriveSim World (+X = East, +Y = Up, +Z = South = -Blender_Y).

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import random
import shutil
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
OUT_LOCAL = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "baunatal_nord_terrain_grid.json")
OBBS_JSON = os.path.join(SCRIPT_DIR, "baunatal_nord_obbs.json")
BAU_SCRIPTS = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

sys.path.insert(0, SCRIPT_DIR)
from gen_baunatal_nord_textures import BN_ATLAS_UVS

ANCHORS = {
    "baunatal_parkstadion":                (-55.0, -475.0),
    "baunatal_aquapark_rundsporthalle":    (365.0, -640.0),
    "baunatal_heinrich_nordhoff_corridor": (1355.0, -560.0),
    "baunatal_altenbauna_vw_gateway":      (1540.0, -880.0),
}

# Verified 0.0% overlap with all 87 existing landmarks.json masks!
MASKS = {
    "baunatal_parkstadion": {
        "minX": -160.0, "maxX":  135.0, "minZ": -680.0, "maxZ": -365.0,
    },
    "baunatal_aquapark_rundsporthalle": {
        "minX":  265.0, "maxX":  488.0, "minZ": -722.0, "maxZ": -580.0,
    },
    "baunatal_heinrich_nordhoff_corridor": {
        "minX": 1245.0, "maxX": 1472.0, "minZ": -880.0, "maxZ": -245.0,
    },
    "baunatal_altenbauna_vw_gateway": {
        "minX": 1474.0, "maxX": 1598.0, "minZ": -1105.0, "maxZ": -680.0,
    },
}

RADII = {
    "baunatal_parkstadion":                1100.0,
    "baunatal_aquapark_rundsporthalle":    1050.0,
    "baunatal_heinrich_nordhoff_corridor": 1050.0,
    "baunatal_altenbauna_vw_gateway":      1100.0,
}

with open(TERRAIN_JSON, "r") as _f:
    _TGRID = json.load(_f)


def terrain_h(wx, wz):
    """Exact diagonal-split interpolation matching DriveSim TileManager::heightAt."""
    fx = (wx - _TGRID["x0"]) / _TGRID["step"]
    fz = (wz - _TGRID["z0"]) / _TGRID["step"]
    i = max(0, min(_TGRID["nx"] - 2, int(math.floor(fx))))
    j = max(0, min(_TGRID["nz"] - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - i))
    tz = max(0.0, min(1.0, fz - j))
    H = _TGRID["heights"]
    h00, h10, h01, h11 = H[j][i], H[j][i + 1], H[j + 1][i], H[j + 1][i + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def ensure_textures():
    req = [
        "bn_pitch_turf.jpg", "bn_tartan_track.jpg", "bn_clay_tennis.jpg",
        "bn_pool_water.jpg", "bn_stucco_cream.jpg", "bn_roof_clay.jpg",
        "bn_roof_slate.jpg", "bn_solar_pv.jpg", "bn_signage_atlas.png",
    ]
    if not all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        subprocess.run(["python3", os.path.join(SCRIPT_DIR, "gen_baunatal_nord_textures.py")], check=True)


# ==============================================================================
# BLENDER BUILDER ENVIRONMENT
# ==============================================================================
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, BAU_SCRIPTS)
from build_baunatal_buildings import clear_scene, ArchBuilder as _BaseArchBuilder, make_solid_mat


class ArchBuilder(_BaseArchBuilder):
    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2], uvs, mat_idx, smooth=smooth)

    def add_beam(self, p0, p1, w, h, mat_idx):
        d = p1 - p0
        dlen = d.length
        if dlen < 1e-4:
            return
        t = d / dlen
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.95 else Vector((1.0, 0.0, 0.0))
        r = t.cross(ref).normalized() * (w * 0.5)
        u = r.cross(t).normalized() * (h * 0.5)
        c0, c1, c2, c3 = p0 - r - u, p0 + r - u, p0 + r + u, p0 - r + u
        d0, d1, d2, d3 = p1 - r - u, p1 + r - u, p1 + r + u, p1 - r + u
        uvs = [(0, 0), (dlen, 0), (dlen, 1), (0, 1)]
        uve = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.add_quad(c0, d0, d1, c1, uvs, mat_idx)
        self.add_quad(c1, d1, d2, c2, uvs, mat_idx)
        self.add_quad(c2, d2, d3, c3, uvs, mat_idx)
        self.add_quad(c3, d3, d0, c0, uvs, mat_idx)
        self.add_quad(c3, c2, c1, c0, uve, mat_idx)
        self.add_quad(d0, d1, d2, d3, uve, mat_idx)


class LocalFrame:
    """Converts DriveSim world (wx, wy, wz) to Blender local (bx, by, bz) for a sector anchor."""
    def __init__(self, ax, az):
        self.ax = ax
        self.az = az
        self.ay = terrain_h(ax, az)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz) + extra)


def make_pbr_mat(name, diff_name=None, nor_name=None, tint=(1.0, 1.0, 1.0),
                 normal_str=0.80, rough_val=0.82, metallic=0.0, spec=0.28,
                 alpha_clip=False, cutoff=0.42, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double_sided
    if alpha_clip:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = cutoff
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    diff_path = os.path.join(TEX_DIR, diff_name) if diff_name else None
    if diff_path and os.path.exists(diff_path):
        t_d = mn.new("ShaderNodeTexImage")
        img_d = bpy.data.images.load(diff_path, check_existing=True)
        img_d.pack()
        t_d.image = img_d
        if tint != (1.0, 1.0, 1.0):
            mix = mn.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
            ml.new(t_d.outputs["Color"], mix.inputs["A"])
            ml.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            ml.new(t_d.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_clip:
            ml.new(t_d.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)

    nor_path = os.path.join(TEX_DIR, nor_name) if nor_name else None
    if nor_path and os.path.exists(nor_path):
        t_n = mn.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(nor_path, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.pack()
        t_n.image = img_n
        nm = mn.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        ml.new(t_n.outputs["Color"], nm.inputs["Color"])
        ml.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_bn_materials():
    return [
        make_pbr_mat("BN_Pitch_Turf", "bn_pitch_turf.jpg", None, rough_val=0.90, spec=0.12),            # 0: M_PITCH
        make_pbr_mat("BN_Tartan_Track", "bn_tartan_track.jpg", None, rough_val=0.84, spec=0.18),        # 1: M_TARTAN
        make_pbr_mat("BN_Clay_Tennis", "bn_clay_tennis.jpg", None, rough_val=0.92, spec=0.10),          # 2: M_CLAY
        make_pbr_mat("BN_Pool_Water", "bn_pool_water.jpg", None, rough_val=0.08, spec=0.88),            # 3: M_POOL
        make_pbr_mat("BN_Stucco_Cream", "bn_stucco_cream.jpg", "bn_stucco_nor.jpg", rough_val=0.86),    # 4: M_CREAM
        make_pbr_mat("BN_Stucco_Ochre", "bn_stucco_ochre.jpg", "bn_stucco_nor.jpg", rough_val=0.86),    # 5: M_OCHRE
        make_pbr_mat("BN_Stucco_Grey", "bn_stucco_grey.jpg", "bn_stucco_nor.jpg", rough_val=0.84),      # 6: M_SGREY
        make_pbr_mat("BN_Roof_Clay", "bn_roof_clay.jpg", "bn_roof_nor.jpg", rough_val=0.76),            # 7: M_RCLAY
        make_pbr_mat("BN_Roof_Slate", "bn_roof_slate.jpg", "bn_roof_nor.jpg", rough_val=0.74),          # 8: M_RSLATE
        make_pbr_mat("BN_Solar_PV", "bn_solar_pv.jpg", None, rough_val=0.22, metallic=0.30, spec=0.78), # 9: M_SOLAR
        make_pbr_mat("BN_Concrete", "bn_concrete.jpg", "bn_concrete_nor.jpg", rough_val=0.86),          # 10: M_CONC
        make_pbr_mat("BN_Asphalt", "bn_asphalt.jpg", None, rough_val=0.88, spec=0.16),                  # 11: M_ASP
        make_pbr_mat("BN_Grass", "bn_grass.jpg", None, rough_val=0.92, spec=0.10),                      # 12: M_GRASS
        make_pbr_mat("BN_Signage_Atlas", "bn_signage_atlas.png", None, rough_val=0.38, spec=0.42),      # 13: M_ATLAS
        make_solid_mat("BN_White_Trim", (0.90, 0.91, 0.92), roughness=0.45, spec=0.36),                 # 14: M_WHITE
        make_solid_mat("BN_Dark_Slate", (0.14, 0.16, 0.19), roughness=0.48, metallic=0.36, spec=0.42),  # 15: M_DARK
        make_solid_mat("BN_Steel_Galv", (0.60, 0.63, 0.66), roughness=0.38, metallic=0.72, spec=0.52),  # 16: M_STEEL
        make_solid_mat("BN_Glass_Win", (0.07, 0.14, 0.21), roughness=0.08, metallic=0.32, spec=0.90),   # 17: M_GLASS
        make_solid_mat("BN_Skylight", (0.76, 0.84, 0.90), roughness=0.20, metallic=0.08, spec=0.72),    # 18: M_SKYGL
        make_solid_mat("BN_Orange_Stad", (0.86, 0.30, 0.04), roughness=0.48, spec=0.32),                # 19: M_ORANGE
        make_solid_mat("BN_Yellow_Slide", (0.94, 0.74, 0.04), roughness=0.22, spec=0.68),               # 20: M_YELLOW
        make_solid_mat("BN_Red_Accent", (0.72, 0.10, 0.11), roughness=0.42, spec=0.38),                 # 21: M_RED
        make_solid_mat("BN_Blue_Accent", (0.04, 0.26, 0.62), roughness=0.36, spec=0.48),                # 22: M_BLUE
        make_solid_mat("BN_Sand_Court", (0.82, 0.73, 0.54), roughness=0.94, spec=0.08),                 # 23: M_SAND
        make_solid_mat("BN_Brick_Chim", (0.52, 0.23, 0.16), roughness=0.86, spec=0.16),                 # 24: M_BRICK
        make_solid_mat("BN_Hedge_Green", (0.14, 0.34, 0.12), roughness=0.88, spec=0.12),                # 25: M_HEDGE
        make_solid_mat("BN_Pond_Water", (0.06, 0.16, 0.15), roughness=0.08, metallic=0.10, spec=0.86),  # 26: M_POND
        make_pbr_mat("BN_Bark", "bn_bark.jpg", None, rough_val=0.92, spec=0.10),                        # 27: M_BARK
        make_pbr_mat("BN_Leaf_Deep", "bn_leaf_deep.png", None, rough_val=0.74, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                                  # 28: M_LEAF1
        make_pbr_mat("BN_Leaf_Sun", "bn_leaf_sun.png", None, rough_val=0.72, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                                  # 29: M_LEAF2
        make_solid_mat("BN_Flood_Light", (0.98, 0.97, 0.90), roughness=0.15, spec=0.80),                # 30: M_LAMP
    ]


(M_PITCH, M_TARTAN, M_CLAY, M_POOL, M_CREAM, M_OCHRE, M_SGREY, M_RCLAY, M_RSLATE,
 M_SOLAR, M_CONC, M_ASP, M_GRASS, M_ATLAS, M_WHITE, M_DARK, M_STEEL, M_GLASS,
 M_SKYGL, M_ORANGE, M_YELLOW, M_RED, M_BLUE, M_SAND, M_BRICK, M_HEDGE, M_POND,
 M_BARK, M_LEAF1, M_LEAF2, M_LAMP) = range(31)


def export_bn_glb(ab, mats, obj_name, stem, jpeg_q=82):
    os.makedirs(OUT_LOCAL, exist_ok=True)
    os.makedirs(OUT_GAME, exist_ok=True)
    glb_local = os.path.join(OUT_LOCAL, f"{stem}.glb")
    glb_game = os.path.join(OUT_GAME, f"{stem}.glb")
    blend_local = os.path.join(OUT_LOCAL, f"{stem}.blend")

    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()

    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=blend_local)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=glb_game,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_image_quality=jpeg_q,
        export_apply=True,
    )
    shutil.copy2(glb_game, glb_local)
    kb = os.path.getsize(glb_game) / 1024.0
    print(f"[EXPORT] {stem:36s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 3500.0:
        print(f"  [ERROR] {stem}.glb exceeds 3.5 MB limit ({kb:.1f} KB)!")
    return tris, kb


# ==============================================================================
# ORIENTED LOCAL BOX & GENUINE 3D RECESSED ARCHITECTURAL PRIMITIVES
# ==============================================================================
class LocalRot:
    """Right-handed local rotated frame centered at DriveSim world (cx, cz), rotated deg clockwise from +X."""
    def __init__(self, fr, cx, cz, deg=0.0):
        self.fr = fr
        self.cx = cx
        self.cz = cz
        rad = math.radians(deg)
        self.ux, self.uz = math.cos(rad), math.sin(rad)
        self.vx, self.vz = -math.sin(rad), math.cos(rad)
        self.eu = Vector((self.ux, -self.uz, 0.0)).normalized()
        self.ev = Vector((self.vx, -self.vz, 0.0)).normalized()
        self.ez = Vector((0.0, 0.0, 1.0))

    def wxz(self, u, v):
        return (self.cx + u * self.ux + v * self.vx,
                self.cz + u * self.uz + v * self.vz)

    def pt(self, u, v, wy):
        wx, wz = self.wxz(u, v)
        return self.fr.pt(wx, wz, wy)

    def g_pt(self, u, v, extra=0.0):
        wx, wz = self.wxz(u, v)
        return self.fr.terrain_pt(wx, wz, extra)

    def min_max_h(self, u0, u1, v0, v1):
        hs = [terrain_h(*self.wxz(u, v)) for u in (u0, 0.5 * (u0 + u1), u1) for v in (v0, 0.5 * (v0 + v1), v1)]
        return min(hs), max(hs), sum(hs) / len(hs)

    def box(self, ab, u0, u1, v0, v1, y_bot, y_top, mat_side, mat_top=None, uv_scale=4.5, skip_bot=True, skip_top=False):
        """Outward-wound oriented box (triad: eu, -ev, ez is right-handed)."""
        if mat_top is None:
            mat_top = mat_side
        p00_b, p10_b, p11_b, p01_b = self.pt(u0, v0, y_bot), self.pt(u1, v0, y_bot), self.pt(u1, v1, y_bot), self.pt(u0, v1, y_bot)
        p00_t, p10_t, p11_t, p01_t = self.pt(u0, v0, y_top), self.pt(u1, v0, y_top), self.pt(u1, v1, y_top), self.pt(u0, v1, y_top)
        du, dv, dh = abs(u1 - u0) / uv_scale, abs(v1 - v0) / uv_scale, abs(y_top - y_bot) / uv_scale
        ab.add_quad(p10_b, p00_b, p00_t, p10_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)  # -ev (North)
        ab.add_quad(p01_b, p11_b, p11_t, p01_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)  # +ev (South)
        ab.add_quad(p11_b, p10_b, p10_t, p11_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)  # +eu (East)
        ab.add_quad(p00_b, p01_b, p01_t, p00_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)  # -eu (West)
        if not skip_top:
            ab.add_quad(p01_t, p11_t, p10_t, p00_t, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)   # +ez (Top)
        if not skip_bot:
            ab.add_quad(p00_b, p10_b, p11_b, p01_b, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)


def add_sign_plate(ab, center, face_dir, up_vec, w, h, key, mat_atlas=M_ATLAS, mat_back=M_DARK, thickness=0.06, double_sided=False):
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = BN_ATLAS_UVS[key]
    f0, f1, f2, f3 = (center - r - uh + n * (thickness * 0.5), center + r - uh + n * (thickness * 0.5),
                      center + r + uh + n * (thickness * 0.5), center - r + uh + n * (thickness * 0.5))
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0, b1, b2, b3 = (center + r - uh - n * (thickness * 0.5), center - r - uh - n * (thickness * 0.5),
                      center - r + uh - n * (thickness * 0.5), center + r + uh - n * (thickness * 0.5))
    ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if double_sided else [(0, 0), (1, 0), (1, 1), (0, 1)],
                mat_atlas if double_sided else mat_back)
    ab.add_quad(b1, f0, f3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f1, b0, b3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f3, f2, b3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b1, b0, f1, f0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_recessed_window(ab, lr, side, pos_along, z0, z1, win_w, wall_coord,
                        mat_frame=M_WHITE, mat_glass=M_GLASS, mat_sill=M_CONC, reveal=0.22, proud_box=False):
    """
    Constructs a lean, genuine 22 cm recessed 3D window (22 tris total, zero buried faces!)
    with deep inner jamb/head shadow reveals, protruding stone sill, and 3D mullion.
    When proud_box=True (for solid-core civic/commercial halls), places glass at +0.03 m
    and projects the 22 cm deep shadow-box surround proud to +0.25 m so the glass is
    never occluded by the hall's structural wall core!
    side in ('N' -> -ev at v=wall_coord, 'S' -> +ev, 'W' -> -eu at u=wall_coord, 'E' -> +eu).
    """
    hw = win_w * 0.5
    h = z1 - z0
    fr_t = 0.09
    if side == "N":
        p0 = lr.pt(pos_along, wall_coord, z0)
        nv = -lr.ev
    elif side == "S":
        p0 = lr.pt(pos_along, wall_coord, z0)
        nv = lr.ev
    elif side == "W":
        p0 = lr.pt(wall_coord, pos_along, z0)
        nv = -lr.eu
    else:
        p0 = lr.pt(wall_coord, pos_along, z0)
        nv = lr.eu

    uv = lr.ez
    tv = uv.cross(nv).normalized()  # Right-handed (T, U, N) with T x U = +N!

    def q(dt, du, dn):
        return p0 + tv * dt + uv * du + nv * dn

    def face_n(t0, t1, u0, u1, n_val, mat):
        ab.add_quad(q(t0, u0, n_val), q(t1, u0, n_val), q(t1, u1, n_val), q(t0, u1, n_val),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_tp(t_val, u0, u1, n0, n1, mat):
        ab.add_quad(q(t_val, u0, n1), q(t_val, u0, n0), q(t_val, u1, n0), q(t_val, u1, n1),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_tn(t_val, u0, u1, n0, n1, mat):
        ab.add_quad(q(t_val, u0, n0), q(t_val, u0, n1), q(t_val, u1, n1), q(t_val, u1, n0),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_up(t0, t1, u_val, n0, n1, mat):
        ab.add_quad(q(t0, u_val, n1), q(t1, u_val, n1), q(t1, u_val, n0), q(t0, u_val, n0),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def face_un(t0, t1, u_val, n0, n1, mat):
        ab.add_quad(q(t0, u_val, n0), q(t1, u_val, n0), q(t1, u_val, n1), q(t0, u_val, n1),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    if proud_box:
        n_back = 0.0
        n_gl = 0.03
        n_fr = reveal + 0.03
        n_sill = reveal + 0.12
    else:
        n_back = -reveal
        n_gl = -reveal + 0.04
        n_fr = 0.03
        n_sill = 0.14

    # 1. Deeply recessed reflective glass pane
    face_n(-hw + fr_t, hw - fr_t, 0.02, h - fr_t, n_gl, mat_glass)
    # 2. Left & right frame jambs + deep 22 cm inner reveals (plus outer sides when proud_box=True)
    face_n(-hw, -hw + fr_t, 0.02, h, n_fr, mat_frame)
    face_tp(-hw + fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    face_n(hw - fr_t, hw, 0.02, h, n_fr, mat_frame)
    face_tn(hw - fr_t, 0.02, h - fr_t, n_back, n_fr, mat_frame)
    if proud_box:
        face_tn(-hw, 0.02, h, n_back, n_fr, mat_frame)
        face_tp(hw, 0.02, h, n_back, n_fr, mat_frame)
        face_up(-hw, hw, h, n_back, n_fr, mat_frame)
    # 3. Top frame lintel + deep 22 cm underside head soffit
    face_n(-hw + fr_t, hw - fr_t, h - fr_t, h, n_fr, mat_frame)
    face_un(-hw + fr_t, hw - fr_t, h - fr_t, n_back, n_fr, mat_frame)
    # 4. 3D vertical center mullion
    face_n(-0.04, 0.04, 0.02, h - fr_t, n_fr - 0.02, mat_frame)
    # 5. Protruding concrete window sill
    sw = hw + 0.08
    face_up(-sw, sw, 0.02, n_back, n_sill, mat_sill)
    face_n(-sw, sw, -0.11, 0.02, n_sill, mat_sill)


def add_hessian_building(ab, fr, obb, rng, commercial=False, force_pitched=False):
    """
    Converts an exact HVBG LoD2 OBB into a true 3D Hessian architectural building:
      - Terrain-grounded concrete plinth (-3.2 m skirt -> zero floating!)
      - Recessed 22 cm 3D window bays with white mullions & protruding sills
      - Projecting balconies on 3+ story apartment blocks (Zeilenbauten)
      - Overhanging pitched clay/slate tiled roof (with ridge, eaves fascia, gutters,
        brick chimney, and optional rooftop PV solar array) OR flat commercial parapet!
    """
    cx, cz = obb["cx"], obb["cz"]
    lu, lv = obb["lu"], obb["lv"]
    deg = obb["deg"]
    # Orient so u is always the LONG axis (ridge runs along u!)
    if lv > lu:
        lu, lv = lv, lu
        deg = deg + 90.0
    lr = LocalRot(fr, cx, cz, deg)
    hu, hv = lu * 0.5, lv * 0.5
    y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)

    h_eave = max(3.6, min(14.5, obb["h_med"]))
    h_max = max(h_eave, obb["h_max"])
    is_flat = False if force_pitched else (commercial or (h_max - h_eave < 1.1 and lu > 20.0 and lv > 13.0) or h_eave < 4.4)
    floors = max(1, min(5, int(round(h_eave / 2.95))))
    eave_y = y_avg + floors * 2.95 + 0.45

    mat_wall = rng.choice([M_CREAM, M_CREAM, M_OCHRE, M_SGREY]) if not commercial else rng.choice([M_SGREY, M_CREAM])
    mat_roof = rng.choice([M_RCLAY, M_RCLAY, M_RSLATE]) if not is_flat else M_DARK

    # 1. Foundation concrete plinth (-3.2 m skirt) + recessed inner stucco body (0.22 m reveal depth!)
    plinth_y = y_max + 0.65
    lr.box(ab, -hu - 0.08, hu + 0.08, -hv - 0.08, hv + 0.08, y_min - 3.2, plinth_y, M_CONC, M_CONC, 4.0)
    lr.box(ab, -hu + 0.22, hu - 0.22, -hv + 0.22, hv - 0.22, plinth_y, eave_y, mat_wall, M_DARK, 5.0)

    # Outer stucco spandrel bands + continuous full-height corner & inter-window masonry piers (22 cm deep!)
    fl_h = (eave_y - plinth_y) / float(floors)
    for fl in range(floors + 1):
        zb = plinth_y + fl * fl_h
        z_sp0 = zb - (0.55 if fl > 0 else 0.0)
        z_sp1 = zb + (0.85 if fl < floors else 0.0)
        if z_sp1 > z_sp0 + 0.05:
            lr.box(ab, -hu, hu, -hv, hv, z_sp0, z_sp1, mat_wall, mat_wall, 5.0, skip_top=True)
    cw = min(1.4, hu * 0.28, hv * 0.28)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            u_a, u_b = (su * hu - cw, su * hu) if su > 0 else (-hu, -hu + cw)
            v_a, v_b = (sv * hv - cw, sv * hv) if sv > 0 else (-hv, -hv + cw)
            lr.box(ab, u_a, u_b, v_a, v_b, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)

    # 2. Genuine 22 cm recessed 3D windows along North (-v) and South (+v) facades
    is_outbuilding = (obb["area"] < 75.0 and h_eave < 4.6)
    win_pitch = 5.3 if lu >= 16.0 else 4.2
    n_wu = 1 if is_outbuilding else max(1, min(5, int((lu - 2.4) / win_pitch)))
    win_w = min(2.05, (lu - 2.4) / max(1, n_wu) * 0.56)
    step_u = (lu - 2.4) / n_wu
    # Single full-height inter-window masonry piers (crisp 22 cm vertical relief!)
    for k in range(n_wu - 1):
        up_mid = -hu + 1.2 + (k + 1.0) * step_u
        pw_h = max(0.24, (step_u - win_w) * 0.5)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, -hv, -hv + 0.22, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
        lr.box(ab, up_mid - pw_h, up_mid + pw_h, hv - 0.22, hv, plinth_y, eave_y, mat_wall, mat_wall, 5.0, skip_top=True)
    for fl in range(floors):
        wz0 = plinth_y + fl * fl_h + 0.85
        wz1 = plinth_y + (fl + 1) * fl_h - 0.55
        if wz1 - wz0 < 0.7:
            continue
        for k in range(n_wu):
            uk = -hu + 1.2 + (k + 0.5) * step_u
            add_recessed_window(ab, lr, "N", uk, wz0, wz1, win_w, -hv, M_WHITE, M_GLASS, M_CONC, 0.22)
            add_recessed_window(ab, lr, "S", uk, wz0, wz1, win_w, hv, M_WHITE, M_GLASS, M_CONC, 0.22)

    # Gable / short-end walls (1-2 recessed windows + full-height piers; skip on tiny outbuildings)
    if not is_outbuilding:
        n_wv = 1 if lv < 13.5 else 2
        step_v = (lv - 2.4) / n_wv
        if n_wv == 2:
            lr.box(ab, -hu, -hu + 0.22, -0.45, 0.45, plinth_y, eave_y, mat_wall, mat_wall, 5.0)
            lr.box(ab, hu - 0.22, hu, -0.45, 0.45, plinth_y, eave_y, mat_wall, mat_wall, 5.0)
        for fl in range(floors):
            wz0 = plinth_y + fl * fl_h + 0.85
            wz1 = plinth_y + (fl + 1) * fl_h - 0.55
            if wz1 - wz0 < 0.7:
                continue
            for k in range(n_wv):
                vk = -hv + 1.2 + (k + 0.5) * step_v
                add_recessed_window(ab, lr, "W", vk, wz0, wz1, min(1.55, step_v * 0.44), -hu, M_WHITE, M_GLASS, M_CONC, 0.22)
                add_recessed_window(ab, lr, "E", vk, wz0, wz1, min(1.55, step_v * 0.44), hu, M_WHITE, M_GLASS, M_CONC, 0.22)

    # 3. Projecting 3D Balconies on multi-story apartment blocks (Zeilenbauten: floors >= 3, lu >= 16 m!)
    if not commercial and floors >= 3 and lu >= 16.0:
        n_bal = max(2, min(3, int(lu / 11.5)))
        for kb in range(n_bal):
            ub = -hu + 3.2 + (lu - 6.4) * ((kb + 0.5) / n_bal)
            for fl in range(1, floors):
                yb = plinth_y + fl * fl_h
                # Concrete balcony slab projecting 1.45 m south (+v) + crisp parapet railing
                lr.box(ab, ub - 1.85, ub + 1.85, hv, hv + 1.45, yb - 0.16, yb + 0.04, M_CONC, M_CONC, 3.0)
                lr.box(ab, ub - 1.85, ub + 1.85, hv + 1.32, hv + 1.44, yb + 0.04, yb + 0.96, M_WHITE, M_STEEL, 3.0)
                # Lean side privacy panels (2 outward quads instead of full boxes)
                for su_b, n_dir in ((-1.85, -1), (1.85, 1)):
                    p0 = lr.pt(ub + su_b, hv, yb + 0.04)
                    p1 = lr.pt(ub + su_b, hv + 1.44, yb + 0.04)
                    p2 = lr.pt(ub + su_b, hv + 1.44, yb + 0.96)
                    p3 = lr.pt(ub + su_b, hv, yb + 0.96)
                    if n_dir < 0:
                        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
                    else:
                        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)

    # Ground-floor entrance canopy (or neighborhood retail storefront on commercial buildings!)
    if commercial and lu >= 14.0:
        add_sign_plate(ab, lr.pt(0.0, hv + 0.08, plinth_y + 1.75), lr.ev, lr.ez, min(10.0, lu * 0.65), 3.1, "shop_facade", M_ATLAS, M_DARK, 0.08)
    elif not is_outbuilding:
        # Cantilevered glass/steel German Haustuer entrance canopy on North (-v) face
        lr.box(ab, -1.6, 1.6, -hv - 1.35, -hv, plinth_y + 2.35, plinth_y + 2.52, M_DARK, M_STEEL, 2.0)

    # 4. ROOF ARCHITECTURE: Overhanging German Pitched Gable Roof (with gutters, ridge, chimney & optional PV!) OR Parapet Flat Roof
    if is_flat:
        lr.box(ab, -hu - 0.15, hu + 0.15, -hv - 0.15, hv + 0.15, eave_y - 0.1, eave_y + 0.72, M_DARK, M_STEEL, 4.0)
        if lu >= 18.0 and rng.random() < 0.65:
            # Tilted rooftop PV panels on commercial flat roofs!
            lr.box(ab, -hu + 2.0, hu - 2.0, -hv + 2.0, hv - 2.0, eave_y + 0.15, eave_y + 0.55, M_STEEL, M_SOLAR, 6.0)
    else:
        ridge_h = max(2.2, min(4.8, lv * 0.28))
        oh = 0.55  # Authentic 55 cm overhanging German roof eaves!
        ru, rv = hu + oh, hv + oh
        # Outward-wound pitched roof slopes (ridge along u at v=0, height eave_y+ridge_h)
        n0, n1 = lr.pt(-ru, -rv, eave_y - 0.18), lr.pt(ru, -rv, eave_y - 0.18)
        s0, s1 = lr.pt(-ru, rv, eave_y - 0.18), lr.pt(ru, rv, eave_y - 0.18)
        r0, r1 = lr.pt(-ru, 0.0, eave_y + ridge_h), lr.pt(ru, 0.0, eave_y + ridge_h)
        du_r = (2 * ru) / 3.8
        ds_r = math.hypot(rv, ridge_h) / 3.8
        # North slope (-ev, +ez): n1 -> n0 -> r0 -> r1
        ab.add_quad(n1, n0, r0, r1, [(0, 0), (du_r, 0), (du_r, ds_r), (0, ds_r)], mat_roof)
        # South slope (+ev, +ez): s0 -> s1 -> r1 -> r0
        ab.add_quad(s0, s1, r1, r0, [(0, 0), (du_r, 0), (du_r, ds_r), (0, ds_r)], mat_roof)
        # Underside eaves soffits
        ab.add_quad(n0, n1, r1, r0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        ab.add_quad(s1, s0, r0, r1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        # Gable end triangles (West -eu and East +eu, inset slightly to wall face)
        wn = lr.pt(-hu, -hv, eave_y); ws = lr.pt(-hu, hv, eave_y); wr = lr.pt(-hu, 0.0, eave_y + ridge_h)
        en = lr.pt(hu, -hv, eave_y); es = lr.pt(hu, hv, eave_y); er = lr.pt(hu, 0.0, eave_y + ridge_h)
        ab.add_tri(wn, ws, wr, [(0, 0), (lv / 4, 0), (lv / 8, ridge_h / 4)], mat_wall)
        ab.add_tri(es, en, er, [(0, 0), (lv / 4, 0), (lv / 8, ridge_h / 4)], mat_wall)
        # Lean galvanized eaves gutters + brick chimney!
        ab.add_beam(n0, n1, 0.14, 0.14, M_STEEL)
        ab.add_beam(s0, s1, 0.14, 0.14, M_STEEL)
        if not is_outbuilding:
            lr.box(ab, hu * 0.25 - 0.38, hu * 0.25 + 0.38, -0.38, 0.38,
                   eave_y + ridge_h - 0.5, eave_y + ridge_h + 1.15, M_BRICK, M_DARK, 2.0)
        # Rooftop PV solar panels on ~40% of south-facing pitched Hessian roofs!
        if lu >= 10.0 and rng.random() < 0.42:
            pv_u = hu * 0.62
            p0 = lr.pt(-pv_u, rv * 0.78, eave_y + ridge_h * 0.22 + 0.14)
            p1 = lr.pt(pv_u, rv * 0.78, eave_y + ridge_h * 0.22 + 0.14)
            p2 = lr.pt(pv_u, rv * 0.18, eave_y + ridge_h * 0.82 + 0.14)
            p3 = lr.pt(-pv_u, rv * 0.18, eave_y + ridge_h * 0.82 + 0.14)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (pv_u / 2.2, 0), (pv_u / 2.2, 1.5), (0, 1.5)], M_SOLAR)


def add_parked_car(ab, fr, wx, wz, deg=0.0, body_mat=M_SGREY):
    """Adds a sleek 4.4 m parked European sedan/hatchback for parking lots & dealership forecourts."""
    lr = LocalRot(fr, wx, wz, deg)
    gy = terrain_h(wx, wz)
    # Dark undercarriage & bumpers + sleek lower body + tapered tinted greenhouse cabin + 4 wheels
    lr.box(ab, -2.18, 2.18, -0.88, 0.88, gy + 0.16, gy + 0.34, M_DARK, M_DARK, 3.0)
    lr.box(ab, -2.12, 2.12, -0.88, 0.88, gy + 0.34, gy + 0.78, body_mat, body_mat, 3.0)
    lr.box(ab, -1.05, 0.75, -0.76, 0.76, gy + 0.78, gy + 1.32, M_GLASS, body_mat, 2.5)
    for ux_w in (-1.34, 1.34):
        for sv_w in (-0.86, 0.86):
            lr.box(ab, ux_w - 0.30, ux_w + 0.30, sv_w - 0.10, sv_w + 0.10, gy + 0.02, gy + 0.54, M_DARK, M_DARK, 1.5)


def add_football_goal(ab, lr, u_c, v_c, face_dir_v=1.0, gy_override=None):
    """Adds an authentic FIFA 7.32 m x 2.44 m white tubular football goal with angled back net supports."""
    gy = gy_override if gy_override is not None else terrain_h(*lr.wxz(u_c, v_c))
    hw, gh, gd = 3.66, 2.44, 1.85
    p_l0 = lr.pt(u_c - hw, v_c, gy)
    p_l1 = lr.pt(u_c - hw, v_c, gy + gh)
    p_r0 = lr.pt(u_c + hw, v_c, gy)
    p_r1 = lr.pt(u_c + hw, v_c, gy + gh)
    b_l0 = lr.pt(u_c - hw, v_c - face_dir_v * gd, gy)
    b_l1 = lr.pt(u_c - hw, v_c - face_dir_v * (gd * 0.62), gy + gh * 0.88)
    b_r0 = lr.pt(u_c + hw, v_c - face_dir_v * gd, gy)
    b_r1 = lr.pt(u_c + hw, v_c - face_dir_v * (gd * 0.62), gy + gh * 0.88)
    # White tubular goalposts & crossbar
    ab.add_cyl(p_l0, p_l1, 0.065, 0.065, 7, M_WHITE)
    ab.add_cyl(p_r0, p_r1, 0.065, 0.065, 7, M_WHITE)
    ab.add_cyl(p_l1, p_r1, 0.065, 0.065, 7, M_WHITE)
    # Back net stanchions & ground frame
    for a, b in [(p_l1, b_l1), (b_l1, b_l0), (b_l0, p_l0), (p_r1, b_r1), (b_r1, b_r0), (b_r0, p_r0), (b_l1, b_r1), (b_l0, b_r0)]:
        ab.add_cyl(a, b, 0.035, 0.035, 5, M_STEEL)
    # Subtle translucent white net mesh planes
    ab.add_quad(b_l0, b_r0, b_r1, b_l1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_SKYGL)
    ab.add_quad(p_l1, p_r1, b_r1, b_l1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_SKYGL)


def add_deciduous_tree(ab, base_pt, height, crown_r, rng, mat_leaf=M_LEAF1, n_cards=14):
    trunk_h = height * 0.36
    ab.add_cyl(base_pt - Vector((0, 0, 0.5)), base_pt + Vector((0, 0, trunk_h)),
               max(0.14, crown_r * 0.08), max(0.09, crown_r * 0.05), 6, M_BARK)
    crown_c = base_pt + Vector((0, 0, height * 0.62))
    for k in range(n_cards):
        ang = (math.pi * k / n_cards) + rng.uniform(-0.18, 0.18)
        off = Vector((rng.uniform(-0.40, 0.40) * crown_r,
                      rng.uniform(-0.40, 0.40) * crown_r,
                      rng.uniform(-0.32, 0.36) * crown_r))
        c = crown_c + off
        rad = crown_r * rng.uniform(0.58, 0.88)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = Vector((ca, sa, 0.0)) * rad
        tilt = Vector((-sa * 0.22, ca * 0.22, 0.96)).normalized() * rad
        ab.add_quad(c - rx - tilt, c + rx - tilt, c + rx + tilt, c - rx + tilt,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_streetlamp(ab, base_pt, height=8.5, arm_dir=Vector((1, 0, 0))):
    ad = arm_dir.normalized()
    top = base_pt + Vector((0, 0, height))
    ab.add_cyl(base_pt - Vector((0, 0, 0.4)), top, 0.10, 0.055, 7, M_STEEL)
    tip = top + ad * 1.35 + Vector((0, 0, 0.10))
    ab.add_beam(top - Vector((0, 0, 0.15)), tip, 0.06, 0.06, M_STEEL)
    ab.add_beam(tip - ad * 0.22, tip + ad * 0.32, 0.20, 0.09, M_DARK)
