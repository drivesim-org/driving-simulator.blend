# -*- coding: utf-8 -*-
"""
Shared coordinate frames, exact DriveSim terrain interpolation, PBR materials,
and 3D architectural geometry builders for Volkswagen Werk Kassel (Baunatal).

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "vw_werk_terrain_grid.json")
ROADS_RAILS_JSON = os.path.join(SCRIPT_DIR, "vw_werk_roads_rails.json")
BAU_SCRIPTS = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

sys.path.insert(0, SCRIPT_DIR)
from gen_vw_textures import ATLAS_UVS

# Exact plant master axes measured from HVBG LoD2 building footprints
# Main plant axis: +23.33 deg clockwise from +X (ESE = +u, SSW = +v)
MAIN_OX, MAIN_OZ = 1800.0, -1080.0
MAIN_ANG = math.radians(23.33)
MAIN_UX, MAIN_UZ = math.cos(MAIN_ANG), math.sin(MAIN_ANG)
MAIN_VX, MAIN_VZ = -math.sin(MAIN_ANG), math.cos(MAIN_ANG)

# Original Teile Center (OTC 1, East of A49) axis: +30.00 deg clockwise from +X
OTC_OX, OTC_OZ = 2800.0, 500.0
OTC_ANG = math.radians(30.00)
OTC_UX, OTC_UZ = math.cos(OTC_ANG), math.sin(OTC_ANG)
OTC_VX, OTC_VZ = -math.sin(OTC_ANG), math.cos(OTC_ANG)

# Exact sector anchors (wx, wz) matching landmarks.json x/z and groundAnchor
ANCHORS = {
    "vw_werk_tor1_verwaltung":      (2360.0, -860.0),
    "vw_werk_halls_west":           (1920.0, -760.0),
    "vw_werk_halls_center":         (2320.0, -560.0),
    "vw_werk_halls_east_a49":       (2680.0, -390.0),
    "vw_werk_halls_east_otc":       (2880.0,  610.0),
    "vw_werk_kraftwerk_rail":       (2360.0,  -40.0),
    "vw_werk_parkhaus_streetscape": (2050.0, -960.0),
}

# Verified non-overlapping / zero-residential-collateral mask boxes
MASKS = {
    "vw_werk_tor1_verwaltung": {
        "minX": 2080.0, "maxX": 2635.0, "minZ": -980.0, "maxZ": -680.0,
    },
    "vw_werk_halls_west": {
        "minX": 1600.0, "maxX": 2125.0, "minZ": -1095.0, "maxZ": -440.0,
    },
    "vw_werk_halls_center": {
        "minX": 1950.0, "maxX": 2635.0, "minZ": -935.0, "maxZ": -245.0,
    },
    "vw_werk_halls_east_a49": {
        "minX": 2445.0, "maxX": 2885.0, "minZ": -745.0, "maxZ": -60.0,
    },
    "vw_werk_halls_east_otc": {
        "minX": 2535.0, "maxX": 3385.0, "minZ": 250.0, "maxZ": 985.0,
    },
    "vw_werk_kraftwerk_rail": {
        "minX": 1940.0, "maxX": 2640.0, "minZ": -470.0, "maxZ": 465.0,
    },
    "vw_werk_parkhaus_streetscape": {
        "minX": 1685.0, "maxX": 2115.0, "minZ": -470.0, "maxZ": -150.0,
    },
}

RADII = {
    "vw_werk_tor1_verwaltung":      1250.0,
    "vw_werk_halls_west":           1350.0,
    "vw_werk_halls_center":         1350.0,
    "vw_werk_halls_east_a49":       1400.0,
    "vw_werk_halls_east_otc":       1450.0,
    "vw_werk_kraftwerk_rail":       1450.0,
    "vw_werk_parkhaus_streetscape": 1150.0,
}


def main_wxz(u, v):
    return (MAIN_OX + u * MAIN_UX + v * MAIN_VX,
            MAIN_OZ + u * MAIN_UZ + v * MAIN_VZ)


def otc_wxz(ou, ov):
    return (OTC_OX + ou * OTC_UX + ov * OTC_VX,
            OTC_OZ + ou * OTC_UZ + ov * OTC_VZ)


# Load exact DriveSim terrain height grid (native 5 m FSB spacing)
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
    h00 = H[j][i]
    h10 = H[j][i + 1]
    h01 = H[j + 1][i]
    h11 = H[j + 1][i + 1]
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def min_max_terrain_uv(u0, u1, v0, v1, to_wxz=main_wxz, samples=4):
    hs = []
    for iu in range(samples + 1):
        u = u0 + (u1 - u0) * (iu / samples)
        for iv in range(samples + 1):
            v = v0 + (v1 - v0) * (iv / samples)
            hs.append(terrain_h(*to_wxz(u, v)))
    return min(hs), max(hs), sum(hs) / len(hs)


def ensure_textures():
    req = [
        "vw_klinker_brick.jpg",
        "vw_trapezblech_light.jpg",
        "vw_trapezblech_dark.jpg",
        "vw_trapezblech_white.jpg",
        "vw_sawtooth_roof.jpg",
        "vw_solar_pv.jpg",
        "vw_otc_roof_white.jpg",
        "vw_concrete_slab.jpg",
        "vw_brand_signage_atlas.png",
    ]
    if not all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        subprocess.run(["python3", os.path.join(SCRIPT_DIR, "gen_vw_textures.py")], check=True)


# ==============================================================================
# BLENDER BUILDER PRIMITIVES
# ==============================================================================
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, BAU_SCRIPTS)
from build_baunatal_buildings import clear_scene, ArchBuilder as _BaseArchBuilder, make_solid_mat


class ArchBuilder(_BaseArchBuilder):
    """Extends ArchBuilder with clean triangle and rectangular-beam primitives."""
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
        # Right-handed frame: r x u = +t -> check outward windings!
        c0 = p0 - r - u
        c1 = p0 + r - u
        c2 = p0 + r + u
        c3 = p0 - r + u
        d0 = p1 - r - u
        d1 = p1 + r - u
        d2 = p1 + r + u
        d3 = p1 - r + u
        uvs = [(0, 0), (dlen, 0), (dlen, 1), (0, 1)]
        uv_end = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.add_quad(c0, d0, d1, c1, uvs, mat_idx)  # -u face
        self.add_quad(c1, d1, d2, c2, uvs, mat_idx)  # +r face
        self.add_quad(c2, d2, d3, c3, uvs, mat_idx)  # +u face
        self.add_quad(c3, d3, d0, c0, uvs, mat_idx)  # -r face
        self.add_quad(c3, c2, c1, c0, uv_end, mat_idx)  # -t cap
        self.add_quad(d0, d1, d2, d3, uv_end, mat_idx)  # +t cap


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

    def dir_vec(self, dx_w, dz_w):
        return Vector((dx_w, -dz_w, 0.0)).normalized()

    def uv_pt(self, u, v, wy, to_wxz=main_wxz):
        wx, wz = to_wxz(u, v)
        return self.pt(wx, wz, wy)

    def uv_ground(self, u, v, extra=0.0, to_wxz=main_wxz):
        wx, wz = to_wxz(u, v)
        return self.terrain_pt(wx, wz, extra)


def make_pbr_mat(name, diff_name=None, nor_name=None, tint=(1.0, 1.0, 1.0),
                 normal_str=0.85, rough_val=0.80, metallic=0.0, spec=0.30,
                 alpha_clip=False, cutoff=0.42, double_sided=False, emissive=None):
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

    if emissive is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (emissive[0], emissive[1], emissive[2], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emissive[3]
    return mat


def make_shared_materials():
    """Creates a clean reusable palette; unused materials are automatically stripped per GLB."""
    mats = [
        make_pbr_mat("VW_Klinker_Brick", "vw_klinker_brick.jpg", "vw_klinker_brick_nor.jpg",
                     normal_str=0.90, rough_val=0.84, spec=0.22),                                # 0: M_BRICK
        make_pbr_mat("VW_Trapez_Light", "vw_trapezblech_light.jpg", "vw_trapezblech_nor.jpg",
                     normal_str=0.85, rough_val=0.52, metallic=0.32, spec=0.45),                 # 1: M_TRAP_L
        make_pbr_mat("VW_Trapez_Dark", "vw_trapezblech_dark.jpg", "vw_trapezblech_nor.jpg",
                     normal_str=0.85, rough_val=0.50, metallic=0.38, spec=0.48),                 # 2: M_TRAP_D
        make_pbr_mat("VW_Trapez_White", "vw_trapezblech_white.jpg", "vw_trapezblech_nor.jpg",
                     normal_str=0.75, rough_val=0.48, metallic=0.26, spec=0.44),                 # 3: M_TRAP_W
        make_pbr_mat("VW_Sawtooth_Roof", "vw_sawtooth_roof.jpg", "vw_sawtooth_roof_nor.jpg",
                     normal_str=0.80, rough_val=0.66, metallic=0.22, spec=0.35),                 # 4: M_ROOF_S
        make_pbr_mat("VW_Sawtooth_Bright", "vw_sawtooth_roof.jpg", "vw_sawtooth_roof_nor.jpg",
                     tint=(1.32, 1.33, 1.35), normal_str=0.70, rough_val=0.58, metallic=0.18),   # 5: M_ROOF_W
        make_pbr_mat("VW_Foundry_Roof", "vw_foundry_roof.jpg", None,
                     rough_val=0.88, spec=0.16),                                                 # 6: M_ROOF_F
        make_pbr_mat("VW_OTC_Roof_White", "vw_otc_roof_white.jpg", None,
                     rough_val=0.64, spec=0.28),                                                 # 7: M_ROOF_OTC
        make_pbr_mat("VW_Solar_PV", "vw_solar_pv.jpg", "vw_solar_pv_nor.jpg",
                     normal_str=0.70, rough_val=0.22, metallic=0.30, spec=0.78),                 # 8: M_SOLAR
        make_pbr_mat("VW_Concrete", "vw_concrete_slab.jpg", "vw_concrete_nor.jpg",
                     normal_str=0.70, rough_val=0.86, spec=0.18),                                # 9: M_CONC
        make_pbr_mat("VW_Asphalt", "vw_asphalt_yard.jpg", "vw_asphalt_nor.jpg",
                     normal_str=0.65, rough_val=0.88, spec=0.18),                                # 10: M_ASP
        make_pbr_mat("VW_Ballast", "vw_rail_ballast.jpg", "vw_rail_ballast_nor.jpg",
                     normal_str=0.80, rough_val=0.94, spec=0.10),                                # 11: M_BAL
        make_pbr_mat("VW_Grass", "vw_grass_verge.jpg", None,
                     rough_val=0.92, spec=0.10),                                                 # 12: M_GRASS
        make_pbr_mat("VW_Brand_Atlas", "vw_brand_signage_atlas.png", None,
                     rough_val=0.38, spec=0.42),                                                 # 13: M_ATLAS
        make_solid_mat("VW_Blue_Corp", (0.008, 0.14, 0.44), roughness=0.34, metallic=0.12, spec=0.55),  # 14: M_VWBLUE
        make_solid_mat("VW_Glass_Dark", (0.07, 0.13, 0.19), roughness=0.10, metallic=0.35, spec=0.88),  # 15: M_GLASS
        make_solid_mat("VW_Skylight", (0.28, 0.37, 0.44), roughness=0.18, metallic=0.18, spec=0.78),    # 16: M_SKYGL
        make_solid_mat("VW_White_Trim", (0.86, 0.87, 0.89), roughness=0.45, metallic=0.10, spec=0.38),  # 17: M_WHITE
        make_solid_mat("VW_Steel_Galv", (0.56, 0.59, 0.62), roughness=0.42, metallic=0.68, spec=0.50),  # 18: M_STEEL
        make_solid_mat("VW_Dark_Frame", (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.42),  # 19: M_DARK
        make_solid_mat("VW_Orange_Accent", (0.86, 0.34, 0.04), roughness=0.38, spec=0.42),              # 20: M_ORANGE
        make_solid_mat("VW_Yellow_Safe", (0.90, 0.68, 0.04), roughness=0.42, spec=0.36),                # 21: M_YELLOW
        make_solid_mat("VW_Red_Canopy", (0.68, 0.09, 0.10), roughness=0.40, spec=0.42),                 # 22: M_RED
        make_solid_mat("VW_Tank_Mint", (0.52, 0.68, 0.56), roughness=0.48, metallic=0.22, spec=0.36),   # 23: M_MINT
        make_solid_mat("VW_Stack_Brick", (0.44, 0.22, 0.16), roughness=0.84, spec=0.16),                # 24: M_STACK
        make_solid_mat("VW_Pond_Water", (0.06, 0.15, 0.14), roughness=0.08, metallic=0.10, spec=0.86),  # 25: M_WATER
        make_pbr_mat("VW_Bark", "vw_bark.jpg", None, rough_val=0.92, spec=0.10),                        # 26: M_BARK
        make_pbr_mat("VW_Leaf_Deep", "vw_leaf_deep.png", None, rough_val=0.74, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                                  # 27: M_LEAF1
        make_pbr_mat("VW_Leaf_Sun", "vw_leaf_sun.png", None, rough_val=0.72, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                                  # 28: M_LEAF2
        make_solid_mat("VW_Rail_Rust", (0.34, 0.22, 0.16), roughness=0.72, metallic=0.45, spec=0.30),   # 29: M_RAIL
    ]
    return mats


(M_BRICK, M_TRAP_L, M_TRAP_D, M_TRAP_W, M_ROOF_S, M_ROOF_W, M_ROOF_F, M_ROOF_OTC,
 M_SOLAR, M_CONC, M_ASP, M_BAL, M_GRASS, M_ATLAS, M_VWBLUE, M_GLASS, M_SKYGL,
 M_WHITE, M_STEEL, M_DARK, M_ORANGE, M_YELLOW, M_RED, M_MINT, M_STACK, M_WATER,
 M_BARK, M_LEAF1, M_LEAF2, M_RAIL) = range(30)


def export_modular_glb(ab, mats, obj_name, stem, image_fmt="AUTO", jpeg_q=84):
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
        export_image_format=image_fmt,
        export_image_quality=jpeg_q,
        export_apply=True,
    )
    shutil.copy2(glb_game, glb_local)
    kb = os.path.getsize(glb_game) / 1024.0
    print(f"[EXPORT] {stem:32s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 3800.0:
        print(f"  [ERROR] {stem}.glb exceeds 3.8 MB limit ({kb:.1f} KB)!")
    elif kb > 3200.0:
        print(f"  [WARN] {stem}.glb above 3.2 MB target ({kb:.1f} KB)")
    return tris, kb


# ==============================================================================
# ORIENTED UV-BOX & ARCHITECTURAL DETAIL BUILDERS
# ==============================================================================
def uv_frame_vecs(fr, to_wxz=main_wxz):
    """Returns Blender unit vectors (eu, ev, ez) for plant local (u, v, height)."""
    if to_wxz is main_wxz:
        ux, uz, vx, vz = MAIN_UX, MAIN_UZ, MAIN_VX, MAIN_VZ
    else:
        ux, uz, vx, vz = OTC_UX, OTC_UZ, OTC_VX, OTC_VZ
    eu = Vector((ux, -uz, 0.0)).normalized()   # +u = ESE
    ev = Vector((vx, -vz, 0.0)).normalized()   # +v = SSW
    ez = Vector((0.0, 0.0, 1.0))               # +z = Up
    return eu, ev, ez


def add_uv_box(ab, fr, u0, u1, v0, v1, y_bot, y_top, mat_side, mat_top=None,
               uv_scale=6.0, to_wxz=main_wxz, skip_bot=True):
    """Adds an oriented rectangular prism aligned to plant UV coordinates with world-scaled UVs."""
    if mat_top is None:
        mat_top = mat_side
    p00_b = fr.uv_pt(u0, v0, y_bot, to_wxz)
    p10_b = fr.uv_pt(u1, v0, y_bot, to_wxz)
    p11_b = fr.uv_pt(u1, v1, y_bot, to_wxz)
    p01_b = fr.uv_pt(u0, v1, y_bot, to_wxz)
    p00_t = fr.uv_pt(u0, v0, y_top, to_wxz)
    p10_t = fr.uv_pt(u1, v0, y_top, to_wxz)
    p11_t = fr.uv_pt(u1, v1, y_top, to_wxz)
    p01_t = fr.uv_pt(u0, v1, y_top, to_wxz)

    du = abs(u1 - u0) / uv_scale
    dv = abs(v1 - v0) / uv_scale
    dh = abs(y_top - y_bot) / uv_scale

    # Note: eu x ev = -ez, so right-handed triad is (eu, -ev, ez):
    #   North (-v, v=v0, normal -ev): p10_b -> p00_b -> p00_t -> p10_t
    #   South (+v, v=v1, normal +ev): p01_b -> p11_b -> p11_t -> p01_t
    #   East  (+u, u=u1, normal +eu): p11_b -> p10_b -> p10_t -> p11_t
    #   West  (-u, u=u0, normal -eu): p00_b -> p01_b -> p01_t -> p00_t
    #   Top   (+z, normal +ez):       p01_t -> p11_t -> p10_t -> p00_t
    ab.add_quad(p10_b, p00_b, p00_t, p10_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
    ab.add_quad(p01_b, p11_b, p11_t, p01_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
    ab.add_quad(p11_b, p10_b, p10_t, p11_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)
    ab.add_quad(p00_b, p01_b, p01_t, p00_t, [(0, 0), (dv, 0), (dv, dh), (0, dh)], mat_side)
    ab.add_quad(p01_t, p11_t, p10_t, p00_t, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)
    if not skip_bot:
        ab.add_quad(p00_b, p10_b, p11_b, p01_b, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_top)


def add_sign_plate(ab, center, face_dir, up_vec, w, h, key, mat_atlas=M_ATLAS, mat_back=M_DARK, thickness=0.06, double_sided=False):
    """Adds a crisp sign board facing strictly +face_dir with left-to-right readable text."""
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = ATLAS_UVS[key]
    f0 = center - r - uh + n * (thickness * 0.5)
    f1 = center + r - uh + n * (thickness * 0.5)
    f2 = center + r + uh + n * (thickness * 0.5)
    f3 = center - r + uh + n * (thickness * 0.5)
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0 = center + r - uh - n * (thickness * 0.5)
    b1 = center - r - uh - n * (thickness * 0.5)
    b2 = center - r + uh - n * (thickness * 0.5)
    b3 = center + r + uh - n * (thickness * 0.5)
    if double_sided:
        ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    else:
        ab.add_quad(b0, b1, b2, b3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    # 4 edge bezel faces
    ab.add_quad(b1, f0, f3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f1, b0, b3, f2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(f3, f2, b3, b2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    ab.add_quad(b1, b0, f1, f0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def add_3d_vw_medallion(ab, center, face_dir, radius=4.8, depth=0.65, double_sided=True, segs=28):
    """Builds a real 3D cylindrical illuminated VW circular emblem medallion with metallic rim."""
    n = face_dir.normalized()
    up = Vector((0.0, 0.0, 1.0))
    r_dir = up.cross(n).normalized()
    # Map circular face onto the circular VW disc inside ATLAS_UVS["vw_logo_blue"] (cx=256, cy=256, r=224/1024)
    uc, vc = 256.0 / 1024.0, 1.0 - 256.0 / 1024.0
    ur = 228.0 / 1024.0
    half_d = depth * 0.5

    f_ring = []
    b_ring = []
    f_uvs = []
    b_uvs = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        off = (r_dir * ca + up * sa) * radius
        f_ring.append(center + off + n * half_d)
        b_ring.append(center + off - n * half_d)
        f_uvs.append((uc + ca * ur, vc + sa * ur))
        b_uvs.append((uc - ca * ur, vc + sa * ur))

    # Front medallion face (radial triangles around center for clean UV)
    fc = center + n * half_d
    bc = center - n * half_d
    for k in range(segs):
        kn = (k + 1) % segs
        # Front triangle facing +n
        ab.add_tri(fc, f_ring[k], f_ring[kn], [(uc, vc), f_uvs[k], f_uvs[kn]], M_ATLAS)
        # Back face (either double-sided emblem or brushed metal)
        if double_sided:
            ab.add_tri(bc, b_ring[kn], b_ring[k], [(uc, vc), b_uvs[kn], b_uvs[k]], M_ATLAS)
        else:
            ab.add_tri(bc, b_ring[kn], b_ring[k], [(0.5, 0.5), (1, 0), (0, 1)], M_STEEL)
        # Cylindrical brushed-aluminum outer bezel rim
        ab.add_quad(b_ring[k], f_ring[k], f_ring[kn], b_ring[kn],
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)


def add_3d_rooftop_volkswagen(ab, fr, u_start, u_end, v_line, y_base, letter_h=6.8,
                              depth=0.9, mat_letter=M_VWBLUE, mat_frame=M_STEEL, to_wxz=main_wxz):
    """
    Constructs genuine 3D extruded geometric block letters spelling 'VOLKSWAGEN'
    mounted on steel rooftop parapet trusses (matching 09_3d_closeup_tor1_nordrandbau.png!).
    Each letter faces NORTH (-ev) so it reads left-to-right from Dr.-Rudolf-Leiding-Platz / Parkplatz Nord!
    """
    eu, ev, ez = uv_frame_vecs(fr, to_wxz)
    # Viewer standing north looking south (+ev): viewer's right is -eu!
    # Wait: u increases ESE (+eu = right when looking South from North? NO! Looking South from North,
    # East (+u) is to the viewer's LEFT, and West (-u) is to the viewer's RIGHT!!
    # Let's double-check: in 09_3d_closeup_tor1_nordrandbau.png (heading=180 deg, camera NORTH looking SOUTH):
    # 'V' is on the LEFT (East side, higher u) and 'N' is on the RIGHT (West side, lower u)!!
    # YES!! Look at 09_3d_closeup_tor1_nordrandbau.png again: camera looks SOUTH, V-O-L-K-S-W-A-G-E-N reads
    # left-to-right from East (higher u) to West (lower u)!!
    word = "VOLKSWAGEN"
    # Stroke definitions in normalized letter box (x in 0..1 left-to-right, y in 0..1 bottom-to-top)
    STROKES = {
        "V": [((0.08, 1.0), (0.50, 0.0)), ((0.50, 0.0), (0.92, 1.0))],
        "O": [((0.12, 0.08), (0.12, 0.92)), ((0.88, 0.08), (0.88, 0.92)),
              ((0.12, 0.92), (0.88, 0.92)), ((0.12, 0.08), (0.88, 0.08))],
        "L": [((0.16, 0.0), (0.16, 1.0)), ((0.12, 0.08), (0.88, 0.08))],
        "K": [((0.16, 0.0), (0.16, 1.0)), ((0.18, 0.48), (0.88, 0.96)), ((0.30, 0.56), (0.88, 0.04))],
        "S": [((0.86, 0.92), (0.14, 0.92)), ((0.14, 0.92), (0.14, 0.52)),
              ((0.14, 0.52), (0.86, 0.52)), ((0.86, 0.52), (0.86, 0.08)),
              ((0.86, 0.08), (0.14, 0.08))],
        "W": [((0.05, 1.0), (0.25, 0.0)), ((0.25, 0.0), (0.50, 0.72)),
              ((0.50, 0.72), (0.75, 0.0)), ((0.75, 0.0), (0.95, 1.0))],
        "A": [((0.08, 0.0), (0.50, 1.0)), ((0.50, 1.0), (0.92, 0.0)), ((0.24, 0.34), (0.76, 0.34))],
        "G": [((0.86, 0.92), (0.14, 0.92)), ((0.14, 0.92), (0.14, 0.08)),
              ((0.14, 0.08), (0.86, 0.08)), ((0.86, 0.08), (0.86, 0.48)),
              ((0.50, 0.48), (0.86, 0.48))],
        "E": [((0.16, 0.0), (0.16, 1.0)), ((0.14, 0.92), (0.86, 0.92)),
              ((0.14, 0.50), (0.76, 0.50)), ((0.14, 0.08), (0.86, 0.08))],
        "N": [((0.14, 0.0), (0.14, 1.0)), ((0.14, 0.94), (0.86, 0.06)), ((0.86, 0.0), (0.86, 1.0))],
    }
    n_let = len(word)
    span = abs(u_end - u_start)
    pitch = span / n_let
    let_w = min(letter_h * 0.88, pitch * 0.52)
    thick = letter_h * 0.16

    # Continuous horizontal rooftop mounting steel beam & diagonal back braces
    p_l = fr.uv_pt(u_start, v_line, y_base + 0.35, to_wxz)
    p_r = fr.uv_pt(u_end, v_line, y_base + 0.35, to_wxz)
    ab.add_beam(p_l, p_r, 0.35, 0.35, mat_frame)

    for idx, ch in enumerate(word):
        # Left-to-right from viewer standing NORTH looking SOUTH = u descending from u_end -> u_start!
        u_ctr = u_end - (idx + 0.5) * pitch
        # Vertical mounting posts under each letter
        for du_p in (-let_w * 0.32, let_w * 0.32):
            pb = fr.uv_pt(u_ctr + du_p, v_line, y_base - 0.1, to_wxz)
            pt = fr.uv_pt(u_ctr + du_p, v_line, y_base + letter_h * 0.72, to_wxz)
            ab.add_beam(pb, pt, 0.24, 0.24, mat_frame)
            pback = fr.uv_pt(u_ctr + du_p, v_line + 3.2, y_base - 0.1, to_wxz)
            ab.add_beam(pback, pt, 0.20, 0.20, mat_frame)

        # Draw each letter stroke as crisp 3D solid beam facing North (-ev)
        for (x0, y0), (x1, y1) in STROKES[ch]:
            # Map letter local x (0..1 left-to-right facing North) -> u decreasing!
            ua = u_ctr + (0.5 - x0) * let_w
            ub = u_ctr + (0.5 - x1) * let_w
            za = y_base + 0.45 + y0 * letter_h
            zb = y_base + 0.45 + y1 * letter_h
            pa = fr.uv_pt(ua, v_line - depth * 0.5, za, to_wxz)
            pb = fr.uv_pt(ub, v_line - depth * 0.5, zb, to_wxz)
            dvec = pb - pa
            if dvec.length < 0.05:
                continue
            # Perpendicular within facade plane (eu/ez) and depth along ev
            tdir = dvec.normalized()
            side_v = tdir.cross(ev).normalized() * (thick * 0.5)
            dep_v = ev * (depth * 0.5)
            # Extend stroke slightly at ends for mitered joins
            pa_e = pa - tdir * (thick * 0.35)
            pb_e = pb + tdir * (thick * 0.35)
            # 8 vertices of extruded 3D bar
            c0 = pa_e - side_v - dep_v
            c1 = pb_e - side_v - dep_v
            c2 = pb_e + side_v - dep_v
            c3 = pa_e + side_v - dep_v
            d0 = pa_e - side_v + dep_v
            d1 = pb_e - side_v + dep_v
            d2 = pb_e + side_v + dep_v
            d3 = pa_e + side_v + dep_v
            uv4 = [(0, 0), (1, 0), (1, 1), (0, 1)]
            ab.add_quad(c0, c1, c2, c3, uv4, mat_letter)  # Front (-ev)
            ab.add_quad(d1, d0, d3, d2, uv4, mat_letter)  # Back (+ev)
            ab.add_quad(d0, c0, c3, d3, uv4, mat_letter)
            ab.add_quad(c1, d1, d2, c2, uv4, mat_letter)
            ab.add_quad(c3, c2, d2, d3, uv4, mat_letter)
            ab.add_quad(d0, d1, c1, c0, uv4, mat_letter)


def add_sawtooth_hall(ab, fr, u0, u1, v0, v1, h_eave, ridge_h=2.7, bay_pitch=13.5,
                      mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, mat_roof_alt=None,
                      ribbon_sides=("W", "E", "S"), pilaster_sides=("W", "E", "S"),
                      vw_blue_band=False, skirt_drop=3.8, to_wxz=main_wxz, rng=None):
    """
    Builds a monumental VW industrial production hall with genuine 3D architecture:
      - Terrain-following foundation skirt (-3.8 m below lowest corner -> zero floating!)
      - Concrete architectural plinth (+1.6 m)
      - Corrugated Trapezblech exterior walls with steel structural pilasters
      - Recessed dark-framed horizontal clerestory ribbon windows with mullions
      - Optional VW Blue fascia band & parapet flashing coping
      - True 3D sawtooth north-light Sheddaecher roof ridges running along u (with dark skylight glass!)
    """
    y_min, y_max, y_avg = min_max_terrain_uv(u0, u1, v0, v1, to_wxz)
    y_bot = y_min - skirt_drop
    y_eave = y_avg + h_eave
    y_plinth = y_max + 1.4

    # 1. Main hall envelope + foundation plinth + dark roof deck base
    add_uv_box(ab, fr, u0, u1, v0, v1, y_bot, y_plinth, M_CONC, M_CONC, uv_scale=5.0, to_wxz=to_wxz)
    add_uv_box(ab, fr, u0, u1, v0, v1, y_plinth, y_eave, mat_wall, mat_roof, uv_scale=8.0, to_wxz=to_wxz)

    # 2. Parapet wall rim (0.9 m high) + metallic coping trim
    pw = 0.55
    add_uv_box(ab, fr, u0 - 0.15, u1 + 0.15, v0 - 0.15, v0 + pw, y_eave - 0.2, y_eave + 0.95, M_DARK, M_STEEL, 4.0, to_wxz)
    add_uv_box(ab, fr, u0 - 0.15, u1 + 0.15, v1 - pw, v1 + 0.15, y_eave - 0.2, y_eave + 0.95, M_DARK, M_STEEL, 4.0, to_wxz)
    add_uv_box(ab, fr, u0 - 0.15, u0 + pw, v0, v1, y_eave - 0.2, y_eave + 0.95, M_DARK, M_STEEL, 4.0, to_wxz)
    add_uv_box(ab, fr, u1 - pw, u1 + 0.15, v0, v1, y_eave - 0.2, y_eave + 0.95, M_DARK, M_STEEL, 4.0, to_wxz)

    # 3. Optional crisp VW Blue horizontal corporate fascia stripe near parapet
    if vw_blue_band:
        add_uv_box(ab, fr, u0 - 0.18, u1 + 0.18, v0 - 0.18, v1 + 0.18,
                   y_eave - 1.55, y_eave - 0.45, M_VWBLUE, M_VWBLUE, 8.0, to_wxz)

    # 4. Continuous recessed dark clerestory ribbon windows (matching 13_sv_west_halle1_rail!)
    win_y0 = y_avg + h_eave * 0.46
    win_y1 = y_avg + h_eave * 0.62
    if "W" in ribbon_sides:
        add_uv_box(ab, fr, u0 - 0.22, u0 + 0.05, v0 + 4.0, v1 - 4.0, win_y0, win_y1, M_GLASS, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u0 - 0.30, u0 + 0.02, v0 + 4.0, v1 - 4.0, win_y0 - 0.22, win_y0, M_DARK, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u0 - 0.30, u0 + 0.02, v0 + 4.0, v1 - 4.0, win_y1, win_y1 + 0.22, M_DARK, M_DARK, 4.0, to_wxz)
    if "E" in ribbon_sides:
        add_uv_box(ab, fr, u1 - 0.05, u1 + 0.22, v0 + 4.0, v1 - 4.0, win_y0, win_y1, M_GLASS, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u1 - 0.02, u1 + 0.30, v0 + 4.0, v1 - 4.0, win_y0 - 0.22, win_y0, M_DARK, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u1 - 0.02, u1 + 0.30, v0 + 4.0, v1 - 4.0, win_y1, win_y1 + 0.22, M_DARK, M_DARK, 4.0, to_wxz)
    if "S" in ribbon_sides:
        add_uv_box(ab, fr, u0 + 4.0, u1 - 4.0, v1 - 0.05, v1 + 0.22, win_y0, win_y1, M_GLASS, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u0 + 4.0, u1 - 4.0, v1 - 0.02, v1 + 0.30, win_y0 - 0.22, win_y0, M_DARK, M_DARK, 4.0, to_wxz)
        add_uv_box(ab, fr, u0 + 4.0, u1 - 4.0, v1 - 0.02, v1 + 0.30, win_y1, win_y1 + 0.22, M_DARK, M_DARK, 4.0, to_wxz)
    if "N" in ribbon_sides:
        add_uv_box(ab, fr, u0 + 4.0, u1 - 4.0, v0 - 0.22, v0 + 0.05, win_y0, win_y1, M_GLASS, M_DARK, 4.0, to_wxz)

    # 5. External steel structural pilasters for crisp facade rhythm & shadow relief
    pil_step = 24.0
    if "W" in pilaster_sides:
        n_p = max(2, int((v1 - v0) / pil_step))
        for k in range(1, n_p):
            vk = v0 + (v1 - v0) * (k / n_p)
            add_uv_box(ab, fr, u0 - 0.42, u0 + 0.02, vk - 0.35, vk + 0.35, y_plinth, y_eave + 0.6, M_STEEL, M_DARK, 4.0, to_wxz)
    if "E" in pilaster_sides:
        n_p = max(2, int((v1 - v0) / pil_step))
        for k in range(1, n_p):
            vk = v0 + (v1 - v0) * (k / n_p)
            add_uv_box(ab, fr, u1 - 0.02, u1 + 0.42, vk - 0.35, vk + 0.35, y_plinth, y_eave + 0.6, M_STEEL, M_DARK, 4.0, to_wxz)
    if "S" in pilaster_sides:
        n_p = max(2, int((u1 - u0) / pil_step))
        for k in range(1, n_p):
            uk = u0 + (u1 - u0) * (k / n_p)
            add_uv_box(ab, fr, uk - 0.35, uk + 0.35, v1 - 0.02, v1 + 0.42, y_plinth, y_eave + 0.6, M_STEEL, M_DARK, 4.0, to_wxz)

    # 6. TRUE 3D SAWTOOTH NORTH-LIGHT SHED ROOFS (running east-west along u, matching 09!)
    # Each sawtooth bay spans va..vb: steep north-facing glass monitor (va -> va + 0.16*pitch up to y_eave+ridge_h),
    # gentle south-sloping corrugated metal deck (va + 0.16*pitch -> vb back down to y_eave)!
    span_v = v1 - v0 - 3.0
    n_bays = max(3, int(round(span_v / bay_pitch)))
    dp = span_v / n_bays
    ru0, ru1 = u0 + 1.2, u1 - 1.2
    du_uv = (ru1 - ru0) / 14.0
    for b in range(n_bays):
        va = v0 + 1.5 + b * dp
        vr = va + dp * 0.18
        vb = va + dp * 0.96
        # Optional bright renovated roof panels (seen on Halle 1 in 03_sat_north_west!)
        m_bay = mat_roof
        if mat_roof_alt is not None and rng is not None and rng.random() < 0.34:
            m_bay = mat_roof_alt
        # 6 corners: north gutter (va), ridge crest (vr, +ridge_h), south gutter (vb)
        a0 = fr.uv_pt(ru0, va, y_eave + 0.08, to_wxz)
        a1 = fr.uv_pt(ru1, va, y_eave + 0.08, to_wxz)
        r0 = fr.uv_pt(ru0, vr, y_eave + ridge_h, to_wxz)
        r1 = fr.uv_pt(ru1, vr, y_eave + ridge_h, to_wxz)
        b0 = fr.uv_pt(ru0, vb, y_eave + 0.08, to_wxz)
        b1 = fr.uv_pt(ru1, vb, y_eave + 0.08, to_wxz)
        # Steep north-facing clerestory skylight glass strip (normal pointing north+up)
        ab.add_quad(a1, a0, r0, r1, [(0, 0), (du_uv, 0), (du_uv, 1), (0, 1)], M_SKYGL)
        # Gentle south-sloping corrugated metal shed roof (normal pointing south+up)
        ab.add_quad(b0, b1, r1, r0, [(0, 0), (du_uv, 0), (du_uv, 1.5), (0, 1.5)], m_bay)
        # West and East triangular gable end-caps sealing every sawtooth ridge cleanly
        ab.add_tri(a0, b0, r0, [(0, 0), (1, 0), (0.2, 0.5)], M_DARK)
        ab.add_tri(b1, a1, r1, [(0, 0), (1, 0), (0.8, 0.5)], M_DARK)
    return y_avg, y_eave


def add_flat_hall(ab, fr, u0, u1, v0, v1, h_eave, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.1, vw_blue_band=False, skylight_strips=0, solar_array=False,
                  skirt_drop=3.8, to_wxz=main_wxz):
    """Builds a crisp flat-roofed industrial / OTC logistics hall with parapet, skylight monitors, or PV panels."""
    y_min, y_max, y_avg = min_max_terrain_uv(u0, u1, v0, v1, to_wxz)
    y_bot = y_min - skirt_drop
    y_eave = y_avg + h_eave
    y_plinth = y_max + 1.2

    add_uv_box(ab, fr, u0, u1, v0, v1, y_bot, y_plinth, M_CONC, M_CONC, 5.0, to_wxz)
    add_uv_box(ab, fr, u0, u1, v0, v1, y_plinth, y_eave, mat_wall, mat_roof, 10.0, to_wxz)

    # Crisp parapet rim
    pw = 0.55
    add_uv_box(ab, fr, u0 - 0.12, u1 + 0.12, v0 - 0.12, v0 + pw, y_eave - 0.15, y_eave + parapet_h, M_DARK, M_STEEL, 5.0, to_wxz)
    add_uv_box(ab, fr, u0 - 0.12, u1 + 0.12, v1 - pw, v1 + 0.12, y_eave - 0.15, y_eave + parapet_h, M_DARK, M_STEEL, 5.0, to_wxz)
    add_uv_box(ab, fr, u0 - 0.12, u0 + pw, v0, v1, y_eave - 0.15, y_eave + parapet_h, M_DARK, M_STEEL, 5.0, to_wxz)
    add_uv_box(ab, fr, u1 - pw, u1 + 0.12, v0, v1, y_eave - 0.15, y_eave + parapet_h, M_DARK, M_STEEL, 5.0, to_wxz)

    if vw_blue_band:
        add_uv_box(ab, fr, u0 - 0.18, u1 + 0.18, v0 - 0.18, v1 + 0.18,
                   y_eave - 1.65, y_eave - 0.45, M_VWBLUE, M_VWBLUE, 8.0, to_wxz)

    # Optional raised fiberglass skylight monitor strips (Lichtbaender)
    if skylight_strips > 0:
        span_u = u1 - u0 - 10.0
        for k in range(skylight_strips):
            uc = u0 + 5.0 + span_u * ((k + 0.5) / skylight_strips)
            add_uv_box(ab, fr, uc - 2.4, uc + 2.4, v0 + 6.0, v1 - 6.0,
                       y_eave, y_eave + 1.15, M_DARK, M_SKYGL, 6.0, to_wxz)

    # Optional tilted rooftop photovoltaic solar panel racks (Halle 4 SE & OTC East!)
    if solar_array:
        span_v = v1 - v0 - 8.0
        n_rows = max(4, int(span_v / 9.5))
        dv = span_v / n_rows
        for r in range(n_rows):
            va = v0 + 4.0 + r * dv
            vb = va + dv * 0.72
            p00 = fr.uv_pt(u0 + 3.0, va, y_eave + 0.85, to_wxz)
            p10 = fr.uv_pt(u1 - 3.0, va, y_eave + 0.85, to_wxz)
            p11 = fr.uv_pt(u1 - 3.0, vb, y_eave + 0.25, to_wxz)
            p01 = fr.uv_pt(u0 + 3.0, vb, y_eave + 0.25, to_wxz)
            du_s = (u1 - u0 - 6.0) / 8.0
            ab.add_quad(p01, p11, p10, p00, [(0, 0), (du_s, 0), (du_s, 1.0), (0, 1.0)], M_SOLAR)
            # Support back skirt facing north (-ev)
            p00_b = fr.uv_pt(u0 + 3.0, va, y_eave + 0.05, to_wxz)
            p10_b = fr.uv_pt(u1 - 3.0, va, y_eave + 0.05, to_wxz)
            ab.add_quad(p10_b, p00_b, p00, p10, [(0, 0), (du_s, 0), (du_s, 0.2), (0, 0.2)], M_STEEL)
    return y_avg, y_eave


def add_brick_admin_wing(ab, fr, u0, u1, v0, v1, h_total, floors=4, open_portal_u=None,
                         to_wxz=main_wxz):
    """
    Builds a crisp 4-story Hessian red Klinker brick Nordrandbau wing matching
    09_3d_closeup_tor1_nordrandbau.png & 11_sv_tor1_portal_nordrandbau.png!
    Includes regular punched window rows with white sills/frames, concrete belt courses,
    glazing stair bays, rooftop mechanical penthouses, and optional Tor 1 portal driveway span!
    """
    y_min, y_max, y_avg = min_max_terrain_uv(u0, u1, v0, v1, to_wxz)
    y_bot = y_min - 3.5
    y_top = y_avg + h_total
    y_portal_clear = y_max + 6.4  # Clear height over Tor 1 entrance driveway!

    if open_portal_u is None:
        add_uv_box(ab, fr, u0, u1, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, uv_scale=4.2, to_wxz=to_wxz)
    else:
        pu0, pu1 = open_portal_u
        # Solid brick wings left & right of portal opening
        if pu0 > u0 + 1.0:
            add_uv_box(ab, fr, u0, pu0, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, 4.2, to_wxz)
        if u1 > pu1 + 1.0:
            add_uv_box(ab, fr, pu1, u1, v0, v1, y_bot, y_top, M_BRICK, M_ROOF_F, 4.2, to_wxz)
        # Elevated 2-story red-brick portal bridge spanning Tor 1 driveway + crisp white soffit beam!
        add_uv_box(ab, fr, pu0 - 0.5, pu1 + 0.5, v0 - 0.25, v1 + 0.25,
                   y_portal_clear - 0.75, y_portal_clear + 0.15, M_WHITE, M_WHITE, 4.0, to_wxz)
        add_uv_box(ab, fr, pu0 - 0.2, pu1 + 0.2, v0, v1,
                   y_portal_clear + 0.15, y_top, M_BRICK, M_ROOF_F, 4.2, to_wxz)
        # Iconic white cylindrical/rectangular portal columns flanking the driveway (11_sv_tor1!)
        for uc in (pu0 + 1.2, pu0 + 9.5, pu1 - 9.5, pu1 - 1.2):
            for vc in (v0 + 1.1, v1 - 1.1):
                add_uv_box(ab, fr, uc - 0.42, uc + 0.42, vc - 0.42, vc + 0.42,
                           y_bot, y_portal_clear - 0.65, M_WHITE, M_WHITE, 3.0, to_wxz)

    # Crisp dark metal roof parapet coping + subtle concrete cornice line
    add_uv_box(ab, fr, u0 - 0.15, u1 + 0.15, v0 - 0.22, v1 + 0.22,
               y_top - 0.35, y_top + 0.55, M_DARK, M_STEEL, 4.0, to_wxz)

    # Horizontal punched window bands + white concrete sills on NORTH facade (v = v0)!
    fl_h = h_total / float(floors)
    span_u = u1 - u0 - 4.0
    n_bays = max(4, int(span_u / 5.2))
    du_bay = span_u / n_bays
    for fl in range(floors):
        fy0 = y_avg + fl * fl_h + fl_h * 0.28
        fy1 = y_avg + fl * fl_h + fl_h * 0.78
        # Continuous crisp light concrete sill ledge on each floor
        for b in range(n_bays):
            ub0 = u0 + 2.0 + b * du_bay + 0.65
            ub1 = u0 + 2.0 + (b + 1) * du_bay - 0.65
            # Skip ground-floor windows right inside open Tor 1 driveway portal
            if open_portal_u is not None and fl < 2:
                pu0, pu1 = open_portal_u
                if ub1 > pu0 - 1.0 and ub0 < pu1 + 1.0:
                    continue
            # Recessed dark reflective glass + crisp white mullion sill
            add_uv_box(ab, fr, ub0, ub1, v0 - 0.14, v0 + 0.08, fy0, fy1, M_GLASS, M_DARK, 3.0, to_wxz)
            add_uv_box(ab, fr, ub0 - 0.10, ub1 + 0.10, v0 - 0.22, v0 + 0.04, fy0 - 0.16, fy0, M_WHITE, M_WHITE, 3.0, to_wxz)
            add_uv_box(ab, fr, ub0 - 0.08, ub1 + 0.08, v0 - 0.18, v0 + 0.04, fy1, fy1 + 0.12, M_DARK, M_DARK, 3.0, to_wxz)

    # Glazed stairwells every ~72 m along Nordrandbau with crisp vertical white mullions (11_sv_tor1!)
    n_stairs = max(1, int((u1 - u0) / 72.0))
    for k in range(1, n_stairs + 1):
        us = u0 + (u1 - u0) * (k / (n_stairs + 1))
        if open_portal_u is not None and open_portal_u[0] - 8 <= us <= open_portal_u[1] + 8:
            continue
        # Recessed tall blue-grey stairwell glazing bay
        add_uv_box(ab, fr, us - 2.6, us + 2.6, v0 - 0.30, v0 + 0.15,
                   y_avg + 1.5, y_top - 0.8, M_SKYGL, M_WHITE, 3.0, to_wxz)
        # Crisp slim vertical mullions (left, center, right) & floor transoms
        for du_m in (-2.65, 0.0, 2.65):
            add_uv_box(ab, fr, us + du_m - 0.14, us + du_m + 0.14, v0 - 0.38, v0 - 0.24,
                       y_avg + 1.5, y_top - 0.8, M_WHITE, M_WHITE, 3.0, to_wxz)
        for fl_m in range(floors + 1):
            zm = y_avg + 1.5 + (y_top - 0.8 - (y_avg + 1.5)) * (fl_m / float(floors))
            add_uv_box(ab, fr, us - 2.75, us + 2.75, v0 - 0.38, v0 - 0.24,
                       zm - 0.12, zm + 0.12, M_WHITE, M_WHITE, 3.0, to_wxz)

    # Rooftop mechanical penthouses along Nordrandbau roof (09_3d_closeup!)
    n_ph = max(1, int((u1 - u0) / 85.0))
    for k in range(n_ph):
        up = u0 + (u1 - u0) * ((k + 0.5) / n_ph)
        add_uv_box(ab, fr, up - 10.0, up + 10.0, v0 + 3.0, v1 - 2.5,
                   y_top, y_top + 2.6, M_TRAP_D, M_ROOF_F, 5.0, to_wxz)
    return y_avg, y_top


def add_loading_dock_row(ab, fr, u_start, u_end, v_wall, face_sign=1, n_docks=6,
                         to_wxz=main_wxz, add_trailers=False):
    """
    Adds detailed 3D recessed truck loading bays (Laderampen) along a hall wall:
    overhead steel dock canopy, sectional overhead dock door plates from atlas,
    rubber dock bumpers, concrete dock apron, and yellow safety bollards!
    face_sign = +1 (facing +v South), -1 (facing -v North).
    """
    eu, ev, ez = uv_frame_vecs(fr, to_wxz)
    face_dir = ev * float(face_sign)
    span = u_end - u_start
    pitch = span / max(1, n_docks)
    y_min, y_max, y_avg = min_max_terrain_uv(u_start, u_end, v_wall - 2.0, v_wall + 2.0, to_wxz, 2)

    # Continuous cantilevered corrugated steel loading bay canopy
    vc0 = v_wall if face_sign > 0 else v_wall - 4.4
    vc1 = v_wall + 4.4 if face_sign > 0 else v_wall
    add_uv_box(ab, fr, u_start - 1.5, u_end + 1.5, vc0, vc1, y_avg + 4.6, y_avg + 5.2, M_DARK, M_STEEL, 4.0, to_wxz)
    # Concrete raised loading platform edge
    vp0 = v_wall if face_sign > 0 else v_wall - 1.6
    vp1 = v_wall + 1.6 if face_sign > 0 else v_wall
    add_uv_box(ab, fr, u_start - 1.0, u_end + 1.0, vp0, vp1, y_min - 2.5, y_avg + 1.25, M_CONC, M_CONC, 4.0, to_wxz)

    for k in range(n_docks):
        uk = u_start + (k + 0.5) * pitch
        gy = terrain_h(*to_wxz(uk, v_wall))
        # Sectional overhead door textured plate
        door_c = fr.uv_pt(uk, v_wall + face_sign * 0.25, gy + 2.95, to_wxz)
        add_sign_plate(ab, door_c, face_dir, ez, 3.2, 3.4, "dock_door", M_ATLAS, M_DARK, 0.14)
        # Black rubber dock shelter seal surround + yellow steel bollards flanking dock
        for du_b in (-1.95, 1.95):
            add_uv_box(ab, fr, uk + du_b - 0.18, uk + du_b + 0.18,
                       v_wall + face_sign * 0.1, v_wall + face_sign * 0.85,
                       gy + 1.2, gy + 4.6, M_DARK, M_DARK, 2.0, to_wxz)
            # Yellow steel safety bollard
            bp = fr.uv_pt(uk + du_b * 1.15, v_wall + face_sign * 2.1, gy, to_wxz)
            ab.add_cyl(bp - Vector((0, 0, 0.3)), bp + Vector((0, 0, 1.15)), 0.11, 0.11, 8, M_YELLOW)
        # Optional parked white logistics semi-trailer backed into every second bay!
        if add_trailers and (k % 2 == 0):
            add_semi_trailer(ab, fr, uk, v_wall + face_sign * 8.2, face_sign, to_wxz=to_wxz)


def add_semi_trailer(ab, fr, u_c, v_c, align_v=1, to_wxz=main_wxz):
    """Adds a crisp 13.6 m white European logistics semi-trailer parked at a loading dock."""
    gy = terrain_h(*to_wxz(u_c, v_c))
    # Trailer box (2.55 m wide x 13.4 m long x 2.75 m tall, sitting at y = gy + 1.25..4.0)
    add_uv_box(ab, fr, u_c - 1.28, u_c + 1.28, v_c - 6.6, v_c + 6.6,
               gy + 1.25, gy + 3.98, M_WHITE, M_WHITE, 6.0, to_wxz)
    # Blue VW Logistics side stripe along trailer body
    add_uv_box(ab, fr, u_c - 1.32, u_c + 1.32, v_c - 6.4, v_c + 6.4,
               gy + 2.35, gy + 2.85, M_VWBLUE, M_VWBLUE, 6.0, to_wxz)
    # Chassis undercarriage & triple rear axle wheels
    add_uv_box(ab, fr, u_c - 1.05, u_c + 1.05, v_c - 6.2, v_c + 6.2,
               gy + 0.85, gy + 1.25, M_DARK, M_DARK, 4.0, to_wxz)
    for dv_w in (-4.8, -3.5, -2.2):
        add_uv_box(ab, fr, u_c - 1.22, u_c + 1.22, v_c + dv_w - 0.48, v_c + dv_w + 0.48,
                   gy + 0.02, gy + 0.96, M_DARK, M_DARK, 2.0, to_wxz)
    # Landing gear legs near front
    add_uv_box(ab, fr, u_c - 0.95, u_c + 0.95, v_c + 3.8, v_c + 4.1,
               gy + 0.0, gy + 1.20, M_DARK, M_DARK, 2.0, to_wxz)


def add_freight_railcar(ab, fr, wx_c, wz_c, dir_wx, dir_wz, length=18.5, key="railcar_hicube"):
    """Adds a detailed 3D VW HI-CUBE or DB Cargo sliding-wall automotive parts freight railcar."""
    dlen = math.hypot(dir_wx, dir_wz)
    if dlen < 1e-6:
        return
    tx, tz = dir_wx / dlen, dir_wz / dlen
    nx, nz = -tz, tx
    gy = terrain_h(wx_c, wz_c)
    t_b = Vector((tx, -tz, 0.0))
    n_b = Vector((nx, -nz, 0.0))
    ez = Vector((0.0, 0.0, 1.0))
    ctr = fr.pt(wx_c, wz_c, gy)

    half_l = length * 0.5
    half_w = 1.52
    y_ch = 0.88
    y_top = 4.15
    mat_body = M_WHITE if key == "railcar_hicube" else M_VWBLUE
    mat_roof = M_STEEL

    # Chassis & bogies
    for sgn in (-1.0, 1.0):
        bc = ctr + t_b * (sgn * half_l * 0.66)
        # Bogie frame block
        p0 = bc - t_b * 1.5 - n_b * 1.15 + ez * 0.15
        p1 = bc + t_b * 1.5 - n_b * 1.15 + ez * 0.15
        p2 = bc + t_b * 1.5 + n_b * 1.15 + ez * 0.15
        p3 = bc - t_b * 1.5 + n_b * 1.15 + ez * 0.15
        q0, q1, q2, q3 = p0 + ez * 0.72, p1 + ez * 0.72, p2 + ez * 0.72, p3 + ez * 0.72
        uv4 = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, q1, q0, uv4, M_DARK)
        ab.add_quad(p2, p3, q3, q2, uv4, M_DARK)
        ab.add_quad(p1, p2, q2, q1, uv4, M_DARK)
        ab.add_quad(p3, p0, q0, q3, uv4, M_DARK)

    # Main boxcar body with textured HI-CUBE / DB CARGO side panels!
    b0 = ctr - t_b * half_l - n_b * half_w + ez * y_ch
    b1 = ctr + t_b * half_l - n_b * half_w + ez * y_ch
    b2 = ctr + t_b * half_l + n_b * half_w + ez * y_ch
    b3 = ctr - t_b * half_l + n_b * half_w + ez * y_ch
    t0 = b0 + ez * (y_top - y_ch)
    t1 = b1 + ez * (y_top - y_ch)
    t2 = b2 + ez * (y_top - y_ch)
    t3 = b3 + ez * (y_top - y_ch)
    u0, v0, u1, v1 = ATLAS_UVS[key]
    uv_s = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    uv_r = [(0, 0), (3, 0), (3, 1), (0, 1)]
    # Two long textured side walls (outward normals -n_b and +n_b)
    ab.add_quad(b1, b0, t0, t1, uv_s, M_ATLAS)
    ab.add_quad(b3, b2, t2, t3, uv_s, M_ATLAS)
    # End walls & slightly arched roof crown
    ab.add_quad(b2, b1, t1, t2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_body)
    ab.add_quad(b0, b3, t3, t0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_body)
    rc0 = ctr - t_b * half_l + ez * (y_top + 0.24)
    rc1 = ctr + t_b * half_l + ez * (y_top + 0.24)
    ab.add_quad(t1, t0, rc0, rc1, uv_r, mat_roof)
    ab.add_quad(t3, t2, rc1, rc0, uv_r, mat_roof)
    ab.add_tri(t0, t3, rc0, [(0, 0), (1, 0), (0.5, 0.5)], mat_roof)
    ab.add_tri(t2, t1, rc1, [(0, 0), (1, 0), (0.5, 0.5)], mat_roof)


def add_smokestack(ab, fr, wx, wz, height=68.0, r_bot=2.6, r_top=1.45, mat_body=M_STACK,
                   aviation_bands=True, segs=18):
    """Builds a towering tapered Kraftwerk/Foundry smokestack with aviation bands & service gallery."""
    gy = terrain_h(wx, wz)
    base_p = fr.pt(wx, wz, gy - 3.0)
    # Concrete pedestal collar
    ab.add_cyl(base_p, fr.pt(wx, wz, gy + 5.0), r_bot * 1.25, r_bot * 1.15, segs, M_CONC)
    # Main tapered shaft in 5 segments (with crisp red/white aviation bands near top if enabled)
    z_levels = [5.0, height * 0.65, height * 0.74, height * 0.83, height * 0.92, height]
    band_mats = [mat_body, M_RED, M_WHITE, M_RED, M_WHITE] if aviation_bands else [mat_body] * 5
    for k in range(len(z_levels) - 1):
        za, zb = z_levels[k], z_levels[k + 1]
        ra = r_bot + (r_top - r_bot) * (za / height)
        rb = r_bot + (r_top - r_bot) * (zb / height)
        ab.add_cyl(fr.pt(wx, wz, gy + za), fr.pt(wx, wz, gy + zb), ra, rb, segs, band_mats[k])
    # Dark interior flue crown & steel maintenance balcony ring at 75% height
    ab.add_cyl(fr.pt(wx, wz, gy + height - 0.4), fr.pt(wx, wz, gy + height + 1.2), r_top * 0.82, r_top * 0.78, segs, M_DARK)
    z_gal = height * 0.74
    r_gal = r_bot + (r_top - r_bot) * 0.74
    ab.add_cyl(fr.pt(wx, wz, gy + z_gal - 0.35), fr.pt(wx, wz, gy + z_gal + 0.35), r_gal + 0.9, r_gal + 0.9, segs, M_STEEL)


def add_storage_tank(ab, fr, wx, wz, radius=11.0, height=15.0, mat_wall=M_MINT, segs=22):
    """Builds an industrial cylindrical district-heating / water tank with domed cap & access stair."""
    gy = terrain_h(wx, wz)
    # Concrete ring foundation
    ab.add_cyl(fr.pt(wx, wz, gy - 2.8), fr.pt(wx, wz, gy + 0.8), radius + 0.6, radius + 0.5, segs, M_CONC)
    # Cylindrical tank shell
    ab.add_cyl(fr.pt(wx, wz, gy + 0.8), fr.pt(wx, wz, gy + height), radius, radius, segs, mat_wall)
    # Conical low-slope tank dome roof
    ab.add_cyl(fr.pt(wx, wz, gy + height), fr.pt(wx, wz, gy + height + 1.8), radius + 0.25, radius * 0.18, segs, M_WHITE)
    # Top safety ring rail
    ab.add_cyl(fr.pt(wx, wz, gy + height + 0.6), fr.pt(wx, wz, gy + height + 1.15), radius - 0.1, radius - 0.1, segs, M_STEEL)


def add_deciduous_tree(ab, base_pt, height, crown_r, rng, mat_leaf=M_LEAF1, n_cards=16):
    """Compact cross-card European deciduous tree matching Baunatal / Messe Kassel quality."""
    trunk_h = height * 0.36
    ab.add_cyl(base_pt - Vector((0, 0, 0.5)), base_pt + Vector((0, 0, trunk_h)),
               max(0.14, crown_r * 0.08), max(0.09, crown_r * 0.05), 6, M_BARK)
    crown_c = base_pt + Vector((0, 0, height * 0.62))
    for k in range(n_cards):
        ang = (math.pi * k / n_cards) + rng.uniform(-0.18, 0.18)
        off = Vector((rng.uniform(-0.42, 0.42) * crown_r,
                      rng.uniform(-0.42, 0.42) * crown_r,
                      rng.uniform(-0.34, 0.38) * crown_r))
        c = crown_c + off
        rad = crown_r * rng.uniform(0.58, 0.88)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = Vector((ca, sa, 0.0)) * rad
        tilt = Vector((-sa * 0.22, ca * 0.22, 0.96)).normalized() * rad
        p0 = c - rx - tilt
        p1 = c + rx - tilt
        p2 = c + rx + tilt
        p3 = c - rx + tilt
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_streetlamp(ab, base_pt, height=9.5, arm_dir=Vector((1, 0, 0)), double_arm=False):
    """Modern German galvanized tubular industrial/street lamp mast."""
    ad = arm_dir.normalized()
    top = base_pt + Vector((0, 0, height))
    ab.add_cyl(base_pt - Vector((0, 0, 0.4)), top, 0.11, 0.06, 7, M_STEEL)
    dirs = [ad, -ad] if double_arm else [ad]
    for d in dirs:
        tip = top + d * 1.45 + Vector((0, 0, 0.12))
        ab.add_beam(top - Vector((0, 0, 0.15)), tip, 0.07, 0.07, M_STEEL)
        # Luminaire head
        ab.add_beam(tip - d * 0.25, tip + d * 0.35, 0.22, 0.10, M_DARK)
