#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DriveSim 3.0.0 Photorealistic Blender 5.3+ Builder for Baunatal Main Corridors
& Real Inner Courtyards (Innenhoefe):
  - Builds 6 cohesive, dense corridor & courtyard sector GLBs from exact real
    OSM/FSB building footprints & terrain elevations (sectors_data.json).
  - True Poly Haven PBR textures (albedo + normal maps) + mandatory THA-7
    recessed window kit (THA7WindowAtlasDE, SpandrelPanelDE, GarageDoorSteelDE).
  - Exact -1.5 m concrete foundation skirts, pitched gable/hipped roofs with
    projecting eaves, chimneys, cantilevered balconies, recessed entrances,
    corner shopfronts, driveway-oriented multi-bay garage rows, and authentic
    0-road-covering Innenhoefe (paved aprons, interlocking-paver parking bays
    with white stall lines & concrete wheel stops, entrance footpaths, low
    hedges/fences, waste-bin enclosures, benches & bicycle racks).
  - Hard gates: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 baked trees,
    0 live road covering, 0 Cyrillic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python build_corridor_courtyard_sectors.py
"""

import json
import math
import os
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
SECTORS_JSON = os.path.join(BASE_DIR, "sectors_data.json")

SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
BAU_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (SHARED_DIR, BAU_V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
from baunatal_core_fsb_utils import FSBSurfaceSampler, compact_and_validate_glb

os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(GAME_LANDMARKS_DIR, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))

# 4x2 UV cells for shopfront_signs_de.jpg (OpenGL bottom-up v)
SHOP_SIGN_UVS = [
    (0.008, 0.760, 0.492, 0.990),  # BAECKEREI & CAFE
    (0.508, 0.760, 0.992, 0.990),  # BAUNATAL APOTHEKE
    (0.008, 0.510, 0.492, 0.740),  # FRISEUR SALON
    (0.508, 0.510, 0.992, 0.740),  # FLEISCHEREI
    (0.008, 0.260, 0.492, 0.490),  # OPTIK & AKUSTIK
    (0.508, 0.260, 0.992, 0.490),  # AUTOHAUS & SERVICE
    (0.008, 0.010, 0.492, 0.240),  # BLUMEN & GARTEN
    (0.508, 0.010, 0.992, 0.240),  # PIZZERIA & BISTRO
]


# ==============================================================================
# ARCHBUILDER (COMPATIBLE WITH tha7_window_kit.add_tha7_recessed_window)
# ==============================================================================
class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        v3 = self.bm.verts.new(p3)
        try:
            f = self.bm.faces.new((v0, v1, v2, v3))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        try:
            f = self.bm.faces.new((v0, v1, v2))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_poly(self, pts, uvs, mat_idx, smooth=False):
        if len(pts) < 3:
            return None
        verts = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_oriented_box(self, center, u_dir, v_dir, size_u, size_v, size_z, mat_idx, uv_scale=2.5, skip_bottom=False, skip_top=False):
        """
        Adds a clean outward-wound oriented box.
        (u_dir, v_dir, Z_UP) MUST form a right-handed basis (u_dir x v_dir == +Z_UP)!
        """
        u = u_dir.normalized()
        v = v_dir.normalized()
        # Enforce right-handed basis so every face normal points strictly outward
        if u.cross(v).z < 0.0:
            v = -v
        hu, hv, hz = size_u * 0.5, size_v * 0.5, size_z * 0.5
        c = Vector(center)

        def p(su, sv, sz):
            return c + u * su + v * sv + Z_UP * sz

        p000 = p(-hu, -hv, -hz)
        p100 = p( hu, -hv, -hz)
        p110 = p( hu,  hv, -hz)
        p010 = p(-hu,  hv, -hz)
        p001 = p(-hu, -hv,  hz)
        p101 = p( hu, -hv,  hz)
        p111 = p( hu,  hv,  hz)
        p011 = p(-hu,  hv,  hz)

        su = size_u / max(uv_scale, 0.2)
        sv = size_v / max(uv_scale, 0.2)
        sz = size_z / max(uv_scale, 0.2)

        # -v face (outward normal -v)
        self.add_quad(p000, p100, p101, p001, [(0, 0), (su, 0), (su, sz), (0, sz)], mat_idx)
        # +v face (outward normal +v)
        self.add_quad(p110, p010, p011, p111, [(0, 0), (su, 0), (su, sz), (0, sz)], mat_idx)
        # -u face (outward normal -u)
        self.add_quad(p010, p000, p001, p011, [(0, 0), (sv, 0), (sv, sz), (0, sz)], mat_idx)
        # +u face (outward normal +u)
        self.add_quad(p100, p110, p111, p101, [(0, 0), (sv, 0), (sv, sz), (0, sz)], mat_idx)
        if not skip_top:
            self.add_quad(p001, p101, p111, p011, [(0, 0), (su, 0), (su, sv), (0, sv)], mat_idx)
        if not skip_bottom:
            self.add_quad(p010, p110, p100, p000, [(0, 0), (su, 0), (su, sv), (0, sv)], mat_idx)

    def add_prism_from_poly(self, poly_xy, z_bot, z_top, side_mat, top_mat=None, uv_scale=3.2):
        """Extrudes a CCW 2D Blender polygon from z_bot to z_top with strictly outward normals."""
        n = len(poly_xy)
        if n < 3 or z_top <= z_bot + 1e-4:
            return
        h = z_top - z_bot
        for i in range(n):
            x0, y0 = poly_xy[i]
            x1, y1 = poly_xy[(i + 1) % n]
            el = math.hypot(x1 - x0, y1 - y0)
            if el < 1e-3:
                continue
            p0 = Vector((x0, y0, z_bot))
            p1 = Vector((x1, y1, z_bot))
            p2 = Vector((x1, y1, z_top))
            p3 = Vector((x0, y0, z_top))
            self.add_quad(
                p0, p1, p2, p3,
                [(0.0, 0.0), (el / uv_scale, 0.0), (el / uv_scale, h / uv_scale), (0.0, h / uv_scale)],
                side_mat,
            )
        if top_mat is not None:
            cx = sum(p[0] for p in poly_xy) / n
            cy = sum(p[1] for p in poly_xy) / n
            # Safe triangulation via Blender polygon face (or fan if convex); ear-clip via bmesh face!
            top_pts = [Vector((x, y, z_top)) for x, y in poly_xy]
            top_uvs = [((x - cx) / uv_scale, (y - cy) / uv_scale) for x, y in poly_xy]
            self.add_poly(top_pts, top_uvs, top_mat)


# ==============================================================================
# POLY HAVEN PBR + MANDATORY THA-7 MATERIAL PALETTE
# ==============================================================================
def _load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(name, diff_file, nor_file=None, normal_str=0.55, roughness=0.82, metallic=0.0, spec=0.22):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_img(os.path.join(TEX_DIR, diff_file), "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_file:
        np_path = os.path.join(TEX_DIR, nor_file)
        if os.path.exists(np_path):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = _load_img(np_path, "Non-Color")
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = normal_str
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def make_solid_mat(name, rgb, roughness=0.58, metallic=0.0, spec=0.35):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def build_material_palette():
    """Creates calibrated Poly Haven PBR + mandatory THA-7 window/spandrel/garage materials."""
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Mandatory DriveSim 3.0.0 THA-7 & opaque spandrel/garage door materials (exact engine names!)
    reg("tha7_win",          twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.24, spec=0.62))
    reg("spandrel",          twk.make_spandrel_material("SpandrelPanelDE"))
    reg("garage_door",       make_pbr_mat("GarageDoorSteelDE", "garage_door_steel.jpg", None, roughness=0.46, metallic=0.14, spec=0.42))
    reg("entrance_door",     make_pbr_mat("EntranceDoorDE", "entrance_door_de.jpg", None, roughness=0.38, metallic=0.15, spec=0.48))
    reg("shop_signs",        make_pbr_mat("ShopfrontSignsDE", "shopfront_signs_de.jpg", None, roughness=0.40, spec=0.36))

    # Poly Haven PBR facades & roofs
    reg("stucco_cream",      make_pbr_mat("StuccoWarmCreamDE", "stucco_cream.jpg", "stucco_nor.jpg", 0.36, 0.86, 0.0, 0.16))
    reg("stucco_white",      make_pbr_mat("StuccoCrispWhiteDE", "stucco_white.jpg", "stucco_nor.jpg", 0.34, 0.84, 0.0, 0.16))
    reg("stucco_ochre",      make_pbr_mat("StuccoSandOchreDE", "stucco_ochre.jpg", "stucco_nor.jpg", 0.36, 0.86, 0.0, 0.16))
    reg("stucco_grey",       make_pbr_mat("StuccoSoftGreyDE", "stucco_grey.jpg", "stucco_nor.jpg", 0.36, 0.84, 0.0, 0.18))
    reg("klinker_red",       make_pbr_mat("KlinkerRedBrickDE", "klinker_red.jpg", "klinker_red_nor.jpg", 0.65, 0.82, 0.0, 0.22))
    reg("klinker_buff",      make_pbr_mat("KlinkerBuffBrickDE", "klinker_buff.jpg", "klinker_buff_nor.jpg", 0.62, 0.84, 0.0, 0.20))
    reg("roof_clay",         make_pbr_mat("RoofClayTilesDE", "roof_clay.jpg", "roof_clay_nor.jpg", 0.72, 0.76, 0.0, 0.26))
    reg("roof_slate",        make_pbr_mat("RoofSlateDarkDE", "roof_slate.jpg", "roof_slate_nor.jpg", 0.70, 0.72, 0.0, 0.30))
    reg("concrete_plinth",   make_pbr_mat("ConcretePlinthDE", "concrete_plinth.jpg", "concrete_nor.jpg", 0.48, 0.88, 0.0, 0.16))

    # Poly Haven PBR inner courtyard surfaces
    reg("courtyard_asphalt", make_pbr_mat("CourtyardAsphaltDE", "courtyard_asphalt.jpg", "courtyard_asphalt_nor.jpg", 0.45, 0.86, 0.0, 0.18))
    reg("courtyard_pavers",  make_pbr_mat("CourtyardPaversDE", "courtyard_pavers.jpg", "courtyard_pavers_nor.jpg", 0.52, 0.82, 0.0, 0.20))
    reg("hedge_foliage",     make_pbr_mat("HedgeFoliageDE", "hedge_foliage.jpg", None, 0.0, 0.88, 0.0, 0.12))

    # Crisp calibrated solid architectural trim & courtyard furniture materials (0 KB texture overhead!)
    reg("white_trim",        make_solid_mat("WhiteTrimDE", (0.86, 0.86, 0.84), roughness=0.40, spec=0.42))
    reg("anthracite",        make_solid_mat("AnthraciteMetalDE", (0.055, 0.060, 0.070), roughness=0.42, metallic=0.42, spec=0.44))
    reg("galv",              make_solid_mat("GalvanizedSteelDE", (0.48, 0.51, 0.53), roughness=0.36, metallic=0.76, spec=0.50))
    reg("granite_curb",      make_solid_mat("GraniteCurbDE", (0.44, 0.45, 0.44), roughness=0.80, spec=0.22))
    reg("parking_white",     make_solid_mat("ParkingLineWhiteDE", (0.88, 0.88, 0.85), roughness=0.72, spec=0.20))
    reg("wood_warm",         make_solid_mat("WarmWoodDE", (0.26, 0.14, 0.07), roughness=0.74, spec=0.22))
    reg("dark_glass",        make_solid_mat("DarkGlassCanopyDE", (0.04, 0.06, 0.09), roughness=0.14, metallic=0.22, spec=0.76))
    reg("awn_burgundy",      make_solid_mat("AwningBurgundyDE", (0.34, 0.045, 0.055), roughness=0.78, spec=0.18))
    reg("awn_navy",          make_solid_mat("AwningNavyDE", (0.038, 0.085, 0.22), roughness=0.78, spec=0.18))
    reg("bin_green",         make_solid_mat("WasteBinGreenDE", (0.045, 0.22, 0.085), roughness=0.52, spec=0.32))
    reg("bin_blue",          make_solid_mat("WasteBinBlueDE", (0.040, 0.13, 0.36), roughness=0.52, spec=0.32))
    reg("bin_yellow",        make_solid_mat("WasteBinYellowDE", (0.78, 0.58, 0.03), roughness=0.50, spec=0.32))

    return mats, M


# ==============================================================================
# ARCHITECTURAL BUILDING & COURTYARD GEOMETRY GENERATORS
# ==============================================================================
def w2b_vec(wx, wz, wy, ax, az, ay):
    return Vector((wx - ax, -(wz - az), wy - ay))


def dir_w2b(dx, dz):
    return Vector((dx, -dz, 0.0)).normalized()


def _edge_blocked_by_neighbor(mid_wx, mid_wz, n_wx, n_wz, my_idx, all_bldgs):
    """True if a facade edge is a shared party wall (Brandwand) touching another building."""
    tx = mid_wx + n_wx * 0.95
    tz = mid_wz + n_wz * 0.95
    for ob in all_bldgs:
        if ob["idx"] == my_idx:
            continue
        m = ob["mask"]
        if m["minX"] - 0.15 <= tx <= m["maxX"] + 0.15 and m["minZ"] - 0.15 <= tz <= m["maxZ"] + 0.15:
            return True
    return False


def add_compact_tha7_recessed_window(
    ab, origin, u_dir, x0, x1, z0, z1,
    win_mat, reveal_mat, sill_mat,
    seed=101, floor_idx=0, col_idx=0, kind="residential",
    has_sill=True, spandrel_mat=None, include_jambs=True,
):
    """
    Compact 3D recessed THA-7 window using the exact 4x2 THA7WindowAtlasDE UVs &
    variant picker from tha7_window_kit.py (genuine 3D shadow reveal & projecting
    sloped aluminum sill, with optional lightweight upper-floor mode for dense sectors).
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(Z_UP).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.12 or h < 0.12:
        return

    proud = 0.075
    d_glass = -0.018
    d_outer = -proud

    def pt(x, z, d_in=0.0):
        return origin + u_vec * x + Z_UP * z - n_out * d_in

    v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, width=w, height=h, kind=kind)
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
    ab.add_quad(
        pt(x0, z0, d_glass), pt(x1, z0, d_glass), pt(x1, z1, d_glass), pt(x0, z1, d_glass),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
    )
    # 3D inner shadow-reveal lintel soffit (+ side jambs on lower eye-level floors!)
    rm = int(reveal_mat)
    ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], rm)
    if include_jambs:
        ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_glass), pt(x0, z1, d_glass), pt(x0, z1, d_outer), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rm)
        ab.add_quad(pt(x1, z0, d_glass), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_glass), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rm)

    # Projecting sloped aluminum Fensterbank sill (crisp sloped drip shelf)
    if has_sill and sill_mat is not None:
        sm = int(sill_mat)
        s_ov = 0.03
        s_out = proud + 0.055
        p_bl = pt(x0 - s_ov, z0 + 0.016, 0.02)
        p_br = pt(x1 + s_ov, z0 + 0.016, 0.02)
        p_fl = pt(x0 - s_ov, z0 - 0.014, -s_out)
        p_fr = pt(x1 + s_ov, z0 - 0.014, -s_out)
        ab.add_quad(p_bl, p_fl, p_fr, p_br, [(0, 0), (1, 0), (1, 1), (0, 1)], sm)


def build_garage_row(ab, M, b, ax, az, ay):
    """
    Photorealistic German brick/stucco single- or multi-bay garage row (Fertiggaragen / Klinker-Garagen)
    with recessed opaque GarageDoorSteelDE doors strictly facing the courtyard driveway (+door_v),
    white jamb frames, anthracite T-handles, galvanized guards, mono-pitch gravel roof with
    overhanging anthracite fascia, rear galvanized gutter, and -1.5 m concrete foundation skirt.
    """
    obb = b["obb"]
    cx, cz = obb["cx"], obb["cz"]
    d_len = max(2.7, obb["door_len"])
    d_dep = max(4.2, obb["door_dep"])

    # Convert world (door_u, door_v) to Blender local right-handed frame
    # Note: +door_v points OUT the garage doors!
    v_b = dir_w2b(obb["door_vx"], obb["door_vz"])
    u_b = v_b.cross(Z_UP).normalized()  # right-handed: u_b x v_b = -Z? wait: (v x Z) x v = +Z! Check:
    # Let's guarantee u_b x v_b == +Z_UP: if v_b = (vx, vy, 0), then u_b = (vy, -vx, 0) => u x v = (0,0, vy^2 + vx^2) = +Z!
    u_b = Vector((v_b.y, -v_b.x, 0.0)).normalized()

    z_skirt = (b["y_min"] - ay) - 1.50
    z_floor = (b["y_max"] - ay) + 0.06
    h_front = 2.66
    h_back = 2.44
    z_front = z_floor + h_front
    z_back = z_floor + h_back

    center_xy = Vector((cx - ax, -(cz - az), 0.0))
    hw, hd = d_len * 0.5, d_dep * 0.5
    wall_m = M[b["wall_mat"]]

    # 1. -1.5 m concrete foundation plinth skirt
    ab.add_oriented_box(
        center_xy + Z_UP * (0.5 * (z_skirt + z_floor)),
        u_b, v_b, d_len + 0.12, d_dep + 0.12, z_floor - z_skirt,
        M["concrete_plinth"], uv_scale=2.6, skip_bottom=True,
    )

    # 2. Sloped garage walls (front taller than back for authentic mono-pitch rainwater runoff)
    def pt(su, sv, sz):
        return center_xy + u_b * su + v_b * sv + Z_UP * sz

    uvs_s = 2.2
    # Front wall (+v_b): outward normal +v_b -> order: (+hu, +hv) to (-hu, +hv)
    ab.add_quad(
        pt(hw, hd, z_floor), pt(-hw, hd, z_floor), pt(-hw, hd, z_front), pt(hw, hd, z_front),
        [(0, 0), (d_len / uvs_s, 0), (d_len / uvs_s, h_front / uvs_s), (0, h_front / uvs_s)],
        wall_m,
    )
    # Back wall (-v_b): outward normal -v_b -> order: (-hu, -hv) to (+hu, -hv)
    ab.add_quad(
        pt(-hw, -hd, z_floor), pt(hw, -hd, z_floor), pt(hw, -hd, z_back), pt(-hw, -hd, z_back),
        [(0, 0), (d_len / uvs_s, 0), (d_len / uvs_s, h_back / uvs_s), (0, h_back / uvs_s)],
        wall_m,
    )
    # Left wall (-u_b): outward normal -u_b -> order: (-hu, +hv) to (-hu, -hv)
    ab.add_quad(
        pt(-hw, hd, z_floor), pt(-hw, -hd, z_floor), pt(-hw, -hd, z_back), pt(-hw, hd, z_front),
        [(0, 0), (d_dep / uvs_s, 0), (d_dep / uvs_s, h_back / uvs_s), (0, h_front / uvs_s)],
        wall_m,
    )
    # Right wall (+u_b): outward normal +u_b -> order: (+hu, -hv) to (+hu, +hv)
    ab.add_quad(
        pt(hw, -hd, z_floor), pt(hw, hd, z_floor), pt(hw, hd, z_front), pt(hw, -hd, z_back),
        [(0, 0), (d_dep / uvs_s, 0), (d_dep / uvs_s, h_front / uvs_s), (0, h_back / uvs_s)],
        wall_m,
    )

    # 3. Sloped flat gravel roof + overhanging anthracite drip fascia trim + rear galvanized gutter
    ov = 0.14
    ab.add_quad(
        pt(-hw - ov, -hd - ov, z_back + 0.04),
        pt( hw + ov, -hd - ov, z_back + 0.04),
        pt( hw + ov,  hd + ov, z_front + 0.04),
        pt(-hw - ov,  hd + ov, z_front + 0.04),
        [(0, 0), (d_len / 2.5, 0), (d_len / 2.5, d_dep / 2.5), (0, d_dep / 2.5)],
        M["concrete_plinth"],
    )
    # Front roof fascia box
    ab.add_oriented_box(
        center_xy + v_b * (hd + 0.04) + Z_UP * (z_front - 0.02),
        u_b, v_b, d_len + ov * 2.0, 0.24, 0.20,
        M["anthracite"], uv_scale=1.5,
    )
    # Rear gutter bar (galvanized)
    ab.add_oriented_box(
        center_xy - v_b * (hd + 0.10) + Z_UP * (z_back - 0.04),
        u_b, v_b, d_len + 0.14, 0.11, 0.10,
        M["galv"], uv_scale=1.2,
    )

    # 4. Recessed opaque GarageDoorSteelDE doors (strictly 0.0 emissive!) facing +v_b!
    n_bays = max(1, int(round(d_len / 2.95)))
    bay_w = d_len / n_bays
    door_h = 2.12
    for bi in range(n_bays):
        su0 = -hw + bi * bay_w + min(0.24, bay_w * 0.10)
        su1 = -hw + (bi + 1) * bay_w - min(0.24, bay_w * 0.10)
        if su1 - su0 < 1.65:
            su0 = -hw + bi * bay_w + 0.12
            su1 = -hw + (bi + 1) * bay_w - 0.12
        # Proud white outer casing surround framing a recessed shadow reveal around the steel door
        dw = su1 - su0
        suc = 0.5 * (su0 + su1)
        # Door panel slightly proud (+0.025 m) of wall face, surrounded by +0.09 m deep white frame jambs!
        p_d0 = pt(su1, hd + 0.025, z_floor + 0.02)
        p_d1 = pt(su0, hd + 0.025, z_floor + 0.02)
        p_d2 = pt(su0, hd + 0.025, z_floor + door_h)
        p_d3 = pt(su1, hd + 0.025, z_floor + door_h)
        ab.add_quad(p_d0, p_d1, p_d2, p_d3, [(0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98)], M["garage_door"])

        # Top lintel frame + left & right white jamb pilasters
        ab.add_oriented_box(pt(suc, hd + 0.045, z_floor + door_h + 0.03), u_b, v_b, dw + 0.12, 0.09, 0.07, M["white_trim"])
        ab.add_oriented_box(pt(su0 - 0.03, hd + 0.045, z_floor + door_h * 0.5), u_b, v_b, 0.06, 0.09, door_h, M["white_trim"])
        ab.add_oriented_box(pt(su1 + 0.03, hd + 0.045, z_floor + door_h * 0.5), u_b, v_b, 0.06, 0.09, door_h, M["white_trim"])
        # Dark anthracite T-handle centered on lower-middle of garage door
        ab.add_oriented_box(pt(suc, hd + 0.055, z_floor + 0.68), u_b, v_b, 0.14, 0.05, 0.04, M["anthracite"])


def build_architectural_building(ab, M, b, all_bldgs, ax, az, ay, dense_mode=False):
    """
    Builds a photorealistic DriveSim 3.0.0 German building directly on its exact OSM/FSB
    footprint with -1.5 m foundation skirt, Poly Haven PBR walls & roof, recessed THA-7
    windows with sloped aluminum sills, stairwell SpandrelPanelDE bands, recessed entrance
    canopies, corner shopfronts, cantilevered balconies, eaves/fascia/gutters & brick chimney.
    """
    poly_w = b["poly"]
    poly_b = [(p[0] - ax, -(p[1] - az)) for p in poly_w]
    n_pts = len(poly_b)
    if n_pts < 3:
        return

    z_skirt = (b["y_min"] - ay) - 1.50
    z_plinth = (b["y_max"] - ay) + 0.42
    z_cen = b["y_cen"] - ay
    eave_h = max(3.6, b["eave_h"])
    ridge_h = max(eave_h + 0.25, b["ridge_h"])
    z_eave = max(z_plinth + 2.8, z_cen + eave_h)
    z_ridge = max(z_eave + 0.25, z_cen + ridge_h)

    wall_m = M[b["wall_mat"]]
    roof_m = M[b["roof_mat"]]
    kind = b["kind"]
    roof_type = b["roof_type"]
    seed = b["seed"]
    obb = b["obb"]

    # Front (+v) & rear/courtyard (-v) directions in Blender local XY
    front_b = dir_w2b(obb["vx"], obb["vz"])
    u_obb_b = Vector((front_b.y, -front_b.x, 0.0)).normalized()
    obb_c_b = Vector((obb["cx"] - ax, -(obb["cz"] - az), 0.0))

    # 1. -1.5 m concrete foundation plinth skirt around exact real polygon
    ab.add_prism_from_poly(poly_b, z_skirt, z_plinth, M["concrete_plinth"], top_mat=None, uv_scale=2.8)

    # 2. Main structural facade shell around exact real polygon
    ab.add_prism_from_poly(poly_b, z_plinth, z_eave, wall_m, top_mat=None, uv_scale=3.4)

    # Subtle plaster belt-course / water-table lip at plinth top (projects 0.04 m)
    wall_h = z_eave - z_plinth
    floor_h = 3.25 if kind in ("commercial_hall", "corner_shop") else 2.78
    n_floors = max(1, min(7, int(round(wall_h / floor_h))))
    act_fh = wall_h / n_floors

    # 3. Roof framing (Gable / Hipped / Flat Parapet) + Eaves + Chimney!
    if roof_type == "gable" and b["rect_ratio"] >= 0.80:
        # Crisp projecting gable roof aligned to OBB long axis (u_obb_b)
        L_r = obb["len"]
        W_r = obb["wid"]
        ov_u = 0.36
        ov_v = 0.42
        hl = L_r * 0.5 + ov_u
        hw = W_r * 0.5 + ov_v
        hl_w = L_r * 0.5
        hw_w = W_r * 0.5
        ridge_drop = max(2.1, min(4.6, z_ridge - z_eave))
        z_top = z_eave + ridge_drop

        def rp(su, sv, sz):
            return obb_c_b + u_obb_b * su + front_b * sv + Z_UP * sz

        slope_len = math.hypot(hw, ridge_drop)
        # Front roof slope (+front_b)
        ab.add_quad(
            rp(hl, hw, z_eave - 0.16), rp(-hl, hw, z_eave - 0.16),
            rp(-hl, 0.0, z_top), rp(hl, 0.0, z_top),
            [(0, 0), ((2 * hl) / 2.0, 0), ((2 * hl) / 2.0, slope_len / 2.0), (0, slope_len / 2.0)],
            roof_m,
        )
        # Back roof slope (-front_b)
        ab.add_quad(
            rp(-hl, -hw, z_eave - 0.16), rp(hl, -hw, z_eave - 0.16),
            rp(hl, 0.0, z_top), rp(-hl, 0.0, z_top),
            [(0, 0), ((2 * hl) / 2.0, 0), ((2 * hl) / 2.0, slope_len / 2.0), (0, slope_len / 2.0)],
            roof_m,
        )
        # Underside roof soffits (so upward views from street never see hollow eaves!)
        ab.add_quad(
            rp(-hl, hw, z_eave - 0.16), rp(hl, hw, z_eave - 0.16),
            rp(hl, hw_w - 0.08, z_eave - 0.16), rp(-hl, hw_w - 0.08, z_eave - 0.16),
            [(0, 0), (4, 0), (4, 1), (0, 1)], M["wood_warm"],
        )
        ab.add_quad(
            rp(hl, -hw, z_eave - 0.16), rp(-hl, -hw, z_eave - 0.16),
            rp(-hl, -hw_w + 0.08, z_eave - 0.16), rp(hl, -hw_w + 0.08, z_eave - 0.16),
            [(0, 0), (4, 0), (4, 1), (0, 1)], M["wood_warm"],
        )
        # Left & right triangular gable end walls (wall_m)
        ab.add_tri(
            rp(hl_w, -hw_w, z_eave), rp(hl_w, hw_w, z_eave), rp(hl_w, 0.0, z_top - 0.04),
            [(0, 0), (W_r / 3.4, 0), (W_r / 6.8, ridge_drop / 3.4)], wall_m,
        )
        ab.add_tri(
            rp(-hl_w, hw_w, z_eave), rp(-hl_w, -hw_w, z_eave), rp(-hl_w, 0.0, z_top - 0.04),
            [(0, 0), (W_r / 3.4, 0), (W_r / 6.8, ridge_drop / 3.4)], wall_m,
        )
        # Crisp ridge cap beam + front & rear galvanized gutters
        ab.add_oriented_box(rp(0.0, 0.0, z_top + 0.03), u_obb_b, front_b, 2 * hl + 0.06, 0.22, 0.14, M["anthracite"])
        ab.add_oriented_box(rp(0.0, hw + 0.05, z_eave - 0.20), u_obb_b, front_b, 2 * hl, 0.11, 0.10, M["galv"])
        ab.add_oriented_box(rp(0.0, -hw - 0.05, z_eave - 0.20), u_obb_b, front_b, 2 * hl, 0.11, 0.10, M["galv"])

        # Brick chimney with concrete rain cap
        ch_u = (0.22 if (seed % 2 == 0) else -0.22) * L_r
        ch_v = 0.18 * W_r
        ch_base = z_eave + ridge_drop * 0.42
        ch_top = z_top + 0.72
        ab.add_oriented_box(rp(ch_u, ch_v, 0.5 * (ch_base + ch_top)), u_obb_b, front_b, 0.68, 0.56, ch_top - ch_base, M["klinker_red"], uv_scale=1.6, skip_bottom=True)
        ab.add_oriented_box(rp(ch_u, ch_v, ch_top + 0.05), u_obb_b, front_b, 0.80, 0.68, 0.10, M["concrete_plinth"])

    elif roof_type == "hip":
        # Projecting hipped roof over exact real polygon (works cleanly on L-shaped & multi-wing houses!)
        cx_b = sum(p[0] for p in poly_b) / n_pts
        cy_b = sum(p[1] for p in poly_b) / n_pts
        ridge_drop = max(2.0, min(4.2, z_ridge - z_eave))
        z_top = z_eave + ridge_drop

        # Expand polygon outward by 0.34 m for projecting eaves
        eave_pts = []
        for i in range(n_pts):
            x0, y0 = poly_b[i]
            dx, dy = x0 - cx_b, y0 - cy_b
            dl = max(0.5, math.hypot(dx, dy))
            eave_pts.append((x0 + dx / dl * 0.34, y0 + dy / dl * 0.34))

        # Slight ridge segment along OBB long axis for elongated footprints (much cleaner than single pyramid tip!)
        r_half = min(obb["len"] * 0.28, max(0.0, (obb["len"] - obb["wid"]) * 0.42))
        p_r0 = Vector((cx_b, cy_b, z_top)) - u_obb_b * r_half
        p_r1 = Vector((cx_b, cy_b, z_top)) + u_obb_b * r_half

        for i in range(n_pts):
            ex0, ey0 = eave_pts[i]
            ex1, ey1 = eave_pts[(i + 1) % n_pts]
            v0 = Vector((ex0, ey0, z_eave - 0.14))
            v1 = Vector((ex1, ey1, z_eave - 0.14))
            # Pick ridge apex closest to edge midpoint
            em = 0.5 * (v0 + v1)
            apex = p_r0 if (em - p_r0).length <= (em - p_r1).length else p_r1
            el = (v1 - v0).length
            sl = (apex - em).length
            ab.add_tri(v0, v1, apex, [(0.0, 0.0), (el / 2.0, 0.0), (el / 4.0, sl / 2.0)], roof_m)
            # Soffit strip closing eaves underside cleanly
            wx0, wy0 = poly_b[i]
            wx1, wy1 = poly_b[(i + 1) % n_pts]
            ab.add_quad(
                v1, v0, Vector((wx0, wy0, z_eave - 0.14)), Vector((wx1, wy1, z_eave - 0.14)),
                [(0, 0), (el, 0), (el, 0.4), (0, 0.4)], M["wood_warm"],
            )
        # Chimney near apex
        ch_p = Vector((cx_b, cy_b, 0.0)) + u_obb_b * (r_half * 0.45) + front_b * 0.55
        ab.add_oriented_box(ch_p + Z_UP * (z_top - 0.25), u_obb_b, front_b, 0.66, 0.56, 1.85, M["klinker_red"], uv_scale=1.6, skip_bottom=True)
        ab.add_oriented_box(ch_p + Z_UP * (z_top + 0.72), u_obb_b, front_b, 0.78, 0.68, 0.10, M["concrete_plinth"])

    else:
        # Crisp watertight German flat parapet roof (solid outer + inner parapet faces, zero floating coping!)
        z_par = z_eave + 0.36
        z_cap = z_eave + 0.18
        ab.add_prism_from_poly(poly_b, z_eave, z_par, wall_m, top_mat=None, uv_scale=3.4)
        # Solid flat gravel roof cap polygon recessed 18 cm below parapet lip
        cx_b = sum(p[0] for p in poly_b) / n_pts
        cy_b = sum(p[1] for p in poly_b) / n_pts
        cap_pts = [Vector((x, y, z_cap)) for x, y in poly_b]
        cap_uvs = [((x - cx_b) / 3.5, (y - cy_b) / 3.5) for x, y in poly_b]
        ab.add_poly(cap_pts, cap_uvs, M["concrete_plinth"])
        # Solid inner parapet wall + outer drip edge + top galvanized coping shelf (watertight from above & below!)
        for i in range(n_pts):
            x0, y0 = poly_b[i]
            x1, y1 = poly_b[(i + 1) % n_pts]
            el = math.hypot(x1 - x0, y1 - y0)
            if el < 0.6:
                continue
            eu = Vector((x1 - x0, y1 - y0, 0.0)).normalized()
            en = eu.cross(Z_UP).normalized()
            p0o = Vector((x0, y0, z_par)) + en * 0.04
            p1o = Vector((x1, y1, z_par)) + en * 0.04
            p0i = Vector((x0, y0, z_par)) - en * 0.22
            p1i = Vector((x1, y1, z_par)) - en * 0.22
            # Outer drip edge (+en)
            ab.add_quad(p0o - Z_UP * 0.09, p1o - Z_UP * 0.09, p1o + Z_UP * 0.03, p0o + Z_UP * 0.03, [(0, 0), (el, 0), (el, 0.1), (0, 0.1)], M["galv"])
            # Top coping shelf (+Z)
            ab.add_quad(p0o + Z_UP * 0.03, p1o + Z_UP * 0.03, p1i + Z_UP * 0.03, p0i + Z_UP * 0.03, [(0, 0), (el, 0), (el, 0.3), (0, 0.3)], M["galv"])
            # Solid inward-facing inner parapet wall (-en, closes gap down to z_cap!)
            ab.add_quad(
                Vector((x1, y1, z_cap)) - en * 0.22, Vector((x0, y0, z_cap)) - en * 0.22,
                p0i + Z_UP * 0.02, p1i + Z_UP * 0.02,
                [(0, 0), (el / 2.5, 0), (el / 2.5, 0.2), (0, 0.2)], M["concrete_plinth"],
            )
        # Rooftop elevator/stair bulkhead + skylight on large flat roofs
        if b["area"] >= 140.0:
            ph_l = min(5.5, obb["len"] * 0.24)
            ph_w = min(4.2, obb["wid"] * 0.28)
            ab.add_oriented_box(
                obb_c_b + Z_UP * (z_eave + 1.15), u_obb_b, front_b, ph_l, ph_w, 2.10,
                M["stucco_grey"], uv_scale=2.8, skip_bottom=True,
            )
            ab.add_oriented_box(
                obb_c_b + Z_UP * (z_eave + 2.24), u_obb_b, front_b, ph_l + 0.20, ph_w + 0.20, 0.12,
                M["anthracite"],
            )

    # 4. Facade Windows (Mandatory THA-7 Kit!), Entrances, Stairwell Spandrels, Shopfronts & Balconies!
    entrance_placed = False
    shop_placed = False

    # Authentic German facade bay spacing (wider 3-pane ribbon bays on 1960s/70s apartments & halls!)
    n_bldgs = len(all_bldgs)
    if kind in ("zeilenbau_apt", "punkthaus"):
        bay_step = 4.35
    elif kind == "commercial_hall":
        bay_step = 4.65
    elif kind == "corner_shop":
        bay_step = 3.40
    else:
        bay_step = 3.55 if n_bldgs < 115 else (4.05 if n_bldgs < 155 else 4.55)

    for i in range(n_pts):
        x0, y0 = poly_b[i]
        x1, y1 = poly_b[(i + 1) % n_pts]
        el = math.hypot(x1 - x0, y1 - y0)
        if el < 2.35:
            continue
        u_dir = Vector((x1 - x0, y1 - y0, 0.0)).normalized()
        n_out = u_dir.cross(Z_UP).normalized()  # strictly outward in Blender XY!
        dot_front = n_out.dot(front_b)
        is_front_face = dot_front > 0.55
        is_rear_face = dot_front < -0.55
        if el < (2.45 if is_front_face else (4.20 if n_floors >= 4 else 3.20)):
            continue

        # Convert midpoint & outward normal back to world XZ to check for shared party walls (Brandwaende)!
        mid_wx = ax + 0.5 * (x0 + x1)
        mid_wz = az - 0.5 * (y0 + y1)
        n_wx, n_wz = n_out.x, -n_out.y
        if _edge_blocked_by_neighbor(mid_wx, mid_wz, n_wx, n_wz, b["idx"], all_bldgs):
            continue

        origin = Vector((x0, y0, z_plinth))

        # Decide number of window columns on this wall edge
        margin = 0.85 if el >= 4.2 else 0.55
        usable = el - 2.0 * margin
        if usable < 1.10:
            continue
        n_cols = max(1, int(round(usable / bay_step)))
        # Cap columns on super-long halls so triangle budget stays crisp
        n_cols = min(n_cols, 8 if kind in ("zeilenbau_apt", "commercial_hall") else 5)
        col_w = usable / n_cols

        # Place recessed ground-floor entrance portal + vertical stairwell shaft (with opaque SpandrelPanelDE!)
        stair_col = -1
        if is_front_face and not entrance_placed and el >= 4.2:
            entrance_placed = True
            stair_col = n_cols // 2
            ex_c = margin + (stair_col + 0.5) * col_w
            ew = min(1.55, col_w * 0.62)
            eh = min(2.35, act_fh - 0.25)
            # Recessed aluminum & glass entrance door (EntranceDoorDE — separate from THA7WindowAtlasDE!)
            p_e0 = origin + u_dir * (ex_c - ew * 0.5) + n_out * 0.025
            p_e1 = origin + u_dir * (ex_c + ew * 0.5) + n_out * 0.025
            p_e2 = p_e1 + Z_UP * eh
            p_e3 = p_e0 + Z_UP * eh
            ab.add_quad(p_e0, p_e1, p_e2, p_e3, [(0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98)], M["entrance_door"])
            # Anthracite entrance frame + cantilevered canopy (Vordach) + granite step
            c_ent = origin + u_dir * ex_c + n_out * 0.48 + Z_UP * (eh + 0.08)
            ab.add_oriented_box(c_ent, u_dir, -n_out, ew + 0.65, 1.05, 0.11, M["anthracite"])
            step_bot = min(z_plinth - 0.44, (b["y_min"] - ay) - 0.35)
            step_h = max(0.44, z_plinth - step_bot)
            # Grounded entrance step: extend riser below lowest footprint terrain (no floating steps)
            z_step_bot = min(z_plinth - step_h, (b["y_min"] - ay) - 0.45)
            c_step = origin + u_dir * ex_c + n_out * 0.35 + Z_UP * (0.5 * (z_plinth + z_step_bot) - z_plinth)
            ab.add_oriented_box(c_step, u_dir, -n_out, ew + 0.55, 0.80,
                                z_plinth - z_step_bot, M["granite_curb"], skip_bottom=True)

            # Vertical stairwell shaft above entrance on multi-story blocks (opaque SpandrelPanelDE + THA-7 glass!)
            if n_floors >= 2:
                sz0 = act_fh + 0.15
                sz1 = wall_h - 0.35
                if sz1 - sz0 >= 1.55:
                    n_st = max(1, n_floors - 1)
                    bh_st = (sz1 - sz0) / n_st
                    sx0, sx1 = ex_c - ew * 0.48, ex_c + ew * 0.48
                    for bz in range(n_st):
                        ya = sz0 + bz * bh_st
                        yb = ya + bh_st
                        z_sp = ya + 0.38 * bh_st
                        # Opaque dark-anthracite Bruestung spandrel (SpandrelPanelDE — strictly 0 night glow!)
                        ab.add_quad(
                            origin + u_dir * sx0 + n_out * 0.03 + Z_UP * ya,
                            origin + u_dir * sx1 + n_out * 0.03 + Z_UP * ya,
                            origin + u_dir * sx1 + n_out * 0.03 + Z_UP * z_sp,
                            origin + u_dir * sx0 + n_out * 0.03 + Z_UP * z_sp,
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["spandrel"],
                        )
                        # Upper stairwell landing glazing (THA7WindowAtlasDE with 3D recessed reveals!)
                        add_compact_tha7_recessed_window(
                            ab, origin, u_dir, sx0, sx1, z_sp, yb,
                            win_mat=M["tha7_win"], reveal_mat=M["anthracite"], sill_mat=M["galv"],
                            seed=seed + i * 19 + bz * 5, floor_idx=1 + bz, col_idx=stair_col,
                            kind="stairwell", has_sill=True, spandrel_mat=M["spandrel"],
                        )

        # Corner shopfront ground-floor signage & awning on main arterial frontages
        is_shop_edge = (kind == "corner_shop" and is_front_face and el >= 5.5 and not shop_placed)
        if is_shop_edge:
            shop_placed = True
            s_uv = SHOP_SIGN_UVS[(seed + i) % len(SHOP_SIGN_UVS)]
            sx0, sx1 = margin * 0.6, el - margin * 0.6
            sw = min(7.2, sx1 - sx0)
            smid = 0.5 * (sx0 + sx1)
            sa, sb = smid - sw * 0.5, smid + sw * 0.5
            sz_bot = act_fh - 0.72
            sz_top = act_fh - 0.08
            # Crisp fascia signboard
            ab.add_oriented_box(
                origin + u_dir * smid + n_out * 0.07 + Z_UP * (0.5 * (sz_bot + sz_top)),
                u_dir, -n_out, sw + 0.16, 0.12, sz_top - sz_bot + 0.08, M["anthracite"],
            )
            ab.add_quad(
                origin + u_dir * sa + n_out * 0.145 + Z_UP * sz_bot,
                origin + u_dir * sb + n_out * 0.145 + Z_UP * sz_bot,
                origin + u_dir * sb + n_out * 0.145 + Z_UP * sz_top,
                origin + u_dir * sa + n_out * 0.145 + Z_UP * sz_top,
                [(s_uv[0], s_uv[1]), (s_uv[2], s_uv[1]), (s_uv[2], s_uv[3]), (s_uv[0], s_uv[3])],
                M["shop_signs"],
            )
            # Projecting sloped retail awning underneath signboard
            awn_m = M["awn_burgundy"] if (seed % 2 == 0) else M["awn_navy"]
            az_hi = sz_bot - 0.04
            az_lo = sz_bot - 0.42
            ab.add_quad(
                origin + u_dir * sa + n_out * 1.15 + Z_UP * az_lo,
                origin + u_dir * sb + n_out * 1.15 + Z_UP * az_lo,
                origin + u_dir * sb + n_out * 0.02 + Z_UP * az_hi,
                origin + u_dir * sa + n_out * 0.02 + Z_UP * az_hi,
                [(0, 0), (4, 0), (4, 1), (0, 1)], awn_m,
            )
            # Front valance lip of awning
            ab.add_quad(
                origin + u_dir * sa + n_out * 1.15 + Z_UP * (az_lo - 0.16),
                origin + u_dir * sb + n_out * 1.15 + Z_UP * (az_lo - 0.16),
                origin + u_dir * sb + n_out * 1.15 + Z_UP * az_lo,
                origin + u_dir * sa + n_out * 1.15 + Z_UP * az_lo,
                [(0, 0), (4, 0), (4, 1), (0, 1)], awn_m,
            )

        # Emit photorealistic 3D recessed THA-7 windows across all floors & columns!
        for fl in range(n_floors):
            fl_z0 = fl * act_fh
            for col in range(n_cols):
                if col == stair_col:
                    continue
                cx_u = margin + (col + 0.5) * col_w

                # Balcony on upper floors of rear/courtyard-facing apartment facades!
                has_balcony = (
                    fl >= 1 and is_rear_face
                    and kind in ("zeilenbau_apt", "punkthaus")
                    and (col % 2 == 0) and col_w >= 2.15
                )

                if fl == 0 and is_shop_edge:
                    # Wide ground-floor shopfront display window (office glazing)
                    ww = min(2.15, col_w * 0.72)
                    wz0 = fl_z0 + 0.35
                    wz1 = fl_z0 + act_fh - 0.90
                    wkind = "office"
                    has_sill = False
                elif has_balcony:
                    # Cantilevered concrete balcony slab + white parapet + anthracite handrail (crisp & compact!)
                    bw = min(2.60, col_w * 0.78)
                    bd = 1.22
                    ab.add_oriented_box(
                        origin + u_dir * cx_u + n_out * (bd * 0.5) + Z_UP * (fl_z0 + 0.09),
                        u_dir, -n_out, bw, bd, 0.18, M["concrete_plinth"], uv_scale=2.0,
                    )
                    # Clean U-shaped balcony parapet wall (front + 2 sides, outward-facing + anthracite cap)
                    b0 = origin + u_dir * (cx_u - bw * 0.5) + Z_UP * (fl_z0 + 0.18)
                    b1 = origin + u_dir * (cx_u + bw * 0.5) + Z_UP * (fl_z0 + 0.18)
                    bf0 = b0 + n_out * bd
                    bf1 = b1 + n_out * bd
                    bh = 0.88
                    ab.add_quad(bf0, bf1, bf1 + Z_UP * bh, bf0 + Z_UP * bh, [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_trim"])
                    ab.add_quad(b0, bf0, bf0 + Z_UP * bh, b0 + Z_UP * bh, [(0, 0), (1, 0), (1, 1), (0, 1)], M["anthracite"])
                    ab.add_quad(bf1, b1, b1 + Z_UP * bh, bf1 + Z_UP * bh, [(0, 0), (1, 0), (1, 1), (0, 1)], M["anthracite"])
                    ab.add_oriented_box(
                        origin + u_dir * cx_u + n_out * (bd - 0.04) + Z_UP * (fl_z0 + 1.09),
                        u_dir, -n_out, bw + 0.04, 0.08, 0.06, M["anthracite"],
                    )
                    ww = min(1.70, bw * 0.68)
                    wz0 = fl_z0 + 0.18
                    wz1 = fl_z0 + min(2.22, act_fh - 0.32)
                    wkind = "balcony"
                    has_sill = False
                else:
                    ww = min(2.35 if kind in ("zeilenbau_apt", "punkthaus", "commercial_hall") else 1.55, col_w * 0.62)
                    wz0 = fl_z0 + 0.88
                    wz1 = fl_z0 + min(2.26, act_fh - 0.38)
                    wkind = "office" if kind == "commercial_hall" else "residential"
                    has_sill = True

                if wz1 - wz0 < 0.75 or ww < 0.65:
                    continue
                # Full 16-quad THA-7 kit on ground-floor corner-shop display fronts & stairwell shafts;
                # crisp 6-quad 3D recessed THA-7 windows (with sloped aluminum sills & exact 4x2 UVs)
                # on repeating upper residential bays so dense 100-190 building sectors stay <= 3.45 MiB!
                use_full_tha7 = (fl == 0 and is_shop_edge)
                if use_full_tha7:
                    twk.add_tha7_recessed_window(
                        ab, origin, u_dir,
                        cx_u - ww * 0.5, cx_u + ww * 0.5, wz0, wz1,
                        win_mat=M["tha7_win"], reveal_mat=M["white_trim"], sill_mat=M["galv"],
                        seed=seed + i * 31 + fl * 7, floor_idx=fl, col_idx=col,
                        kind=wkind, depth=0.14, has_sill=has_sill, mode="surface",
                        spandrel_mat=M["spandrel"], frame_mat=M["white_trim"],
                    )
                else:
                    add_compact_tha7_recessed_window(
                        ab, origin, u_dir,
                        cx_u - ww * 0.5, cx_u + ww * 0.5, wz0, wz1,
                        win_mat=M["tha7_win"], reveal_mat=M["white_trim"], sill_mat=M["galv"],
                        seed=seed + i * 31 + fl * 7, floor_idx=fl, col_idx=col,
                        kind=wkind, has_sill=has_sill, spandrel_mat=M["spandrel"],
                        include_jambs=(fl <= 1 or is_front_face),
                    )


def _add_terrain_conforming_pad(ab, sampler, cx, cz, ux, uz, vx, vz, length, width, mat_idx, ax, az, ay, dz=0.04, skirt=0.45, uv_scale=2.6, curb_mat=None):
    """
    Adds a slope-conforming paved courtyard pad seated cleanly onto exact FSB surface_y
    at all 4 corners with -0.45 m vertical perimeter skirts (zero floating edges!).
    """
    hl, hw = length * 0.5, width * 0.5
    # Guarantee CCW corner order in Blender XY so top quad normal points strictly +Z!
    u_b = dir_w2b(ux, uz)
    v_b = dir_w2b(vx, vz)
    if u_b.cross(v_b).z < 0.0:
        vx, vz = -vx, -vz

    corners_w = [
        (cx - ux * hl - vx * hw, cz - uz * hl - vz * hw),
        (cx + ux * hl - vx * hw, cz + uz * hl - vz * hw),
        (cx + ux * hl + vx * hw, cz + uz * hl + vz * hw),
        (cx - ux * hl + vx * hw, cz - uz * hl + vz * hw),
    ]
    top_v = []
    bot_v = []
    for wx, wz in corners_w:
        wy = sampler.surface_y(wx, wz, mode="max_ground")
        top_v.append(w2b_vec(wx, wz, wy + dz, ax, az, ay))
        bot_v.append(w2b_vec(wx, wz, wy + dz - skirt, ax, az, ay))

    su, sv = length / uv_scale, width / uv_scale
    ab.add_quad(top_v[0], top_v[1], top_v[2], top_v[3], [(0, 0), (su, 0), (su, sv), (0, sv)], mat_idx)
    sm = curb_mat if curb_mat is not None else mat_idx
    for k in range(4):
        kn = (k + 1) % 4
        ab.add_quad(bot_v[k], bot_v[kn], top_v[kn], top_v[k], [(0, 0), (2, 0), (2, 0.3), (0, 0.3)], sm)
    return top_v


def build_courtyard_elements(ab, M, sampler, sec, ax, az, ay):
    """Builds all 0-road-covering Innenhof surfaces, parking bays, wheel stops, paths & furniture."""
    # 1. Paved garage courtyard aprons
    for pad in sec["courtyard_pads"]:
        _add_terrain_conforming_pad(
            ab, sampler,
            pad["cx"], pad["cz"], pad["ux"], pad["uz"], pad["vx"], pad["vz"],
            pad["len"], pad["wid"], M[pad["mat"]], ax, az, ay,
            dz=0.045, skirt=0.45, uv_scale=3.0, curb_mat=M["granite_curb"],
        )

    # 2. Courtyard interlocking-paver parking strips + white stall lines + 3D concrete wheel stops!
    for ps in sec["parking_strips"]:
        stalls = ps["stalls"]
        sw = ps["stall_w"]
        bd = ps["bay_d"]
        tot_l = stalls * sw
        cx, cz = ps["cx"], ps["cz"]
        ux, uz, vx, vz = ps["ux"], ps["uz"], ps["vx"], ps["vz"]

        # Main interlocking paver bay + granite border curb
        _add_terrain_conforming_pad(
            ab, sampler, cx, cz, ux, uz, vx, vz,
            tot_l + 0.30, bd + 0.24, M["courtyard_pavers"], ax, az, ay,
            dz=0.05, skirt=0.45, uv_scale=2.2, curb_mat=M["granite_curb"],
        )

        # Crisp white painted stall divider lines (+0.02 m above paver surface)
        u_b = dir_w2b(ux, uz)
        v_b = dir_w2b(vx, vz)
        if u_b.cross(v_b).z < 0.0:
            v_b = -v_b

        for si in range(stalls + 1):
            off_u = -tot_l * 0.5 + si * sw
            lx0 = cx + ux * off_u - vx * (bd * 0.45)
            lz0 = cz + uz * off_u - vz * (bd * 0.45)
            lx1 = cx + ux * off_u + vx * (bd * 0.45)
            lz1 = cz + uz * off_u + vz * (bd * 0.45)
            y0 = sampler.surface_y(lx0, lz0, mode="max_ground") + 0.072
            y1 = sampler.surface_y(lx1, lz1, mode="max_ground") + 0.072
            p0 = w2b_vec(lx0, lz0, y0, ax, az, ay)
            p1 = w2b_vec(lx1, lz1, y1, ax, az, ay)
            lw = u_b * 0.06
            # Quad normal strictly +Z
            dir_seg = (p1 - p0)
            if lw.cross(dir_seg).z >= 0.0:
                ab.add_quad(p0 - lw, p0 + lw, p1 + lw, p1 - lw, [(0, 0), (1, 0), (1, 1), (0, 1)], M["parking_white"])
            else:
                ab.add_quad(p0 + lw, p0 - lw, p1 - lw, p1 + lw, [(0, 0), (1, 0), (1, 1), (0, 1)], M["parking_white"])

        # 3D chamfered precast concrete wheel stops (Radstopper) at the front of EVERY stall (3-quad prism!)
        for si in range(stalls):
            off_u = -tot_l * 0.5 + (si + 0.5) * sw
            ws_x = cx + ux * off_u + vx * (bd * 0.34)
            ws_z = cz + uz * off_u + vz * (bd * 0.34)
            ws_y = sampler.surface_y(ws_x, ws_z, mode="max_ground") + 0.05
            wc = w2b_vec(ws_x, ws_z, ws_y, ax, az, ay)
            p_f0 = wc - u_b * 0.86 - v_b * 0.09
            p_f1 = wc + u_b * 0.86 - v_b * 0.09
            p_b0 = wc - u_b * 0.86 + v_b * 0.09
            p_b1 = wc + u_b * 0.86 + v_b * 0.09
            p_t0 = wc - u_b * 0.84 + Z_UP * 0.12
            p_t1 = wc + u_b * 0.84 + Z_UP * 0.12
            ab.add_quad(p_f0, p_f1, p_t1, p_t0, [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M["concrete_plinth"])
            ab.add_quad(p_b1, p_b0, p_t0, p_t1, [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M["concrete_plinth"])
            ab.add_tri(p_b0, p_f0, p_t0, [(0, 0), (0.2, 0), (0.1, 0.2)], M["concrete_plinth"])
            ab.add_tri(p_f1, p_b1, p_t1, [(0, 0), (0.2, 0), (0.1, 0.2)], M["concrete_plinth"])

    # 3. Paved pedestrian footpaths (Gehwege) to entrances
    for fp in sec["footpaths"]:
        _add_terrain_conforming_pad(
            ab, sampler,
            fp["cx"], fp["cz"], fp["ux"], fp["uz"], fp["vx"], fp["vz"],
            fp["len"], fp["wid"], M["courtyard_pavers"], ax, az, ay,
            dz=0.048, skirt=0.42, uv_scale=1.9, curb_mat=M["granite_curb"],
        )

    # 4. Courtyard furniture & landscaping (low hedges, wooden fences, Muellboxen, benches, bike racks — 0 trees!)
    for prop in sec["courtyard_props"]:
        ptype = prop["type"]
        cx, cz = prop["cx"], prop["cz"]
        u_b = dir_w2b(prop["ux"], prop["uz"])
        v_b = dir_w2b(prop["vx"], prop["vz"])
        if u_b.cross(v_b).z < 0.0:
            v_b = -v_b
        wy = sampler.surface_y(cx, cz, mode="max_ground")
        base = w2b_vec(cx, cz, wy, ax, az, ay)

        if ptype == "hedge":
            hlen = prop["len"]
            ab.add_oriented_box(
                base + Z_UP * 0.32, u_b, v_b, hlen, 0.62, 1.15,
                M["hedge_foliage"], uv_scale=1.4, skip_bottom=True,
            )
        elif ptype == "fence":
            flen = prop["len"]
            # Warm wood slat fence panel + anthracite steel posts every 2.2 m
            ab.add_oriented_box(
                base + Z_UP * 0.52, u_b, v_b, flen, 0.06, 1.18,
                M["wood_warm"], uv_scale=1.6, skip_bottom=True,
            )
            n_posts = max(2, int(flen // 2.2) + 1)
            for pi in range(n_posts):
                su = -flen * 0.5 + flen * (pi / max(1, n_posts - 1))
                ab.add_oriented_box(
                    base + u_b * su + Z_UP * 0.55, u_b, v_b, 0.08, 0.09, 1.32,
                    M["anthracite"], skip_bottom=True,
                )
        elif ptype == "waste_bins":
            # Concrete Muellbox screen walls (U-shaped) + 3 colored German Muelltonnen inside!
            ab.add_oriented_box(base - v_b * 0.55 + Z_UP * 0.52, u_b, v_b, 2.35, 0.14, 1.30, M["concrete_plinth"], skip_bottom=True)
            for sgn in (-1.0, 1.0):
                ab.add_oriented_box(base + u_b * (sgn * 1.12) + Z_UP * 0.52, u_b, v_b, 0.14, 1.24, 1.30, M["concrete_plinth"], skip_bottom=True)
            for idx_bin, (boff, bmat) in enumerate([(-0.68, M["bin_green"]), (0.0, M["bin_blue"]), (0.68, M["bin_yellow"])]):
                ab.add_oriented_box(base + u_b * boff + Z_UP * 0.44, u_b, v_b, 0.52, 0.58, 0.96, M["anthracite"], skip_bottom=True)
                ab.add_oriented_box(base + u_b * boff + Z_UP * 0.95, u_b, v_b, 0.55, 0.62, 0.10, bmat)
        elif ptype in ("bench", "bench_bikes"):
            # Classic German courtyard wooden-slat bench
            ab.add_oriented_box(base + Z_UP * 0.44, u_b, v_b, 1.75, 0.46, 0.07, M["wood_warm"])
            ab.add_oriented_box(base - v_b * 0.21 + Z_UP * 0.78, u_b, v_b, 1.75, 0.06, 0.34, M["wood_warm"])
            for sgn in (-0.68, 0.68):
                ab.add_oriented_box(base + u_b * sgn + Z_UP * 0.22, u_b, v_b, 0.08, 0.44, 0.56, M["anthracite"], skip_bottom=True)
            if ptype == "bench_bikes":
                # 2 galvanized inverted-U bicycle racks (Fahrradbuegel) neatly beside the bench!
                for ri in range(2):
                    rc = base + u_b * (1.35 + ri * 0.80)
                    ab.add_oriented_box(rc + Z_UP * 0.72, u_b, v_b, 0.05, 0.72, 0.05, M["galv"])
                    for vs in (-0.34, 0.34):
                        ab.add_oriented_box(rc + v_b * vs + Z_UP * 0.35, u_b, v_b, 0.05, 0.05, 0.76, M["galv"], skip_bottom=True)


# ==============================================================================
# HARD-GATE VALIDATOR (<= 3.45 MiB, 0 DRACO, 0 WEBP, 0 SOF2, 0 CYRILLIC, 0 GLOW ON GARAGES)
# ==============================================================================
def strict_validate_glb(glb_path, max_mb=3.45):
    data = open(glb_path, "rb").read()
    size_mb = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", f"Not GLB v2: {glb_path}"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20 : 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, "Forbidden Draco detected!"
    assert "EXT_texture_webp" not in jtxt, "Forbidden WebP detected!"
    assert not re.search(r"[\u0400-\u04FF]", jtxt), f"Cyrillic characters found in {glb_path}!"

    gltf = json.loads(jtxt)
    for mat in gltf.get("materials", []):
        mname = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0, 0, 0])
        if any(k in mname for k in ("GarageDoor", "SpandrelPanel")):
            assert max(ef) <= 1e-4 and "emissiveTexture" not in mat, f"Emissive forbidden on {mname}!"

    bin_off = 20 + jlen
    if bin_off + 8 < len(data):
        bchunk = data[bin_off + 8 :]
        assert b"WEBP" not in bchunk[:4096], "Forbidden WEBP payload!"
        bviews = gltf.get("bufferViews", [])
        for im in gltf.get("images", []):
            mt = im.get("mimeType", "")
            assert mt in ("image/jpeg", "image/png"), f"Forbidden image mimeType: {mt}"
            if mt == "image/jpeg" and "bufferView" in im:
                bv = bviews[im["bufferView"]]
                seg = bchunk[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
                pos = 2
                while pos + 4 < len(seg):
                    if seg[pos] != 0xFF:
                        break
                    marker = seg[pos + 1]
                    pos += 2
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xDA:
                        break
                    assert marker != 0xC2, f"Forbidden SOF2 progressive JPEG in {im.get('name', '?')}!"
                    seglen = (seg[pos] << 8) | seg[pos + 1]
                    pos += seglen

    assert size_mb <= max_mb, f"{glb_path} exceeds {max_mb} MiB ({size_mb:.2f} MiB)!"
    print(f"  [GATE PASS] {os.path.basename(glb_path):46s} | {size_mb:.2f} MiB | 0 Draco | 0 WebP | 0 SOF2 | 0 Cyrillic | 0 GarageGlow", flush=True)
    return size_mb


def build_sector(sec):
    sid = sec["id"]
    ax, az = sec["anchor"]
    tiles = [tuple(t) for t in sec["tiles"]]

    # Exact ROI for FSB surface sampler
    all_x = [b["cx"] for b in sec["buildings"]]
    all_z = [b["cz"] for b in sec["buildings"]]
    roi = (min(all_x) - 35.0, max(all_x) + 35.0, min(all_z) - 35.0, max(all_z) + 35.0)
    sampler = FSBSurfaceSampler(tiles, ax, az, roi=roi, cell_size=4.0)
    ay = sampler.anc_y

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, M = build_material_palette()
    ab = ArchBuilder()

    dense_mode = len(sec["buildings"]) >= 145
    all_bldgs = sec["buildings"]

    for b in all_bldgs:
        if b["kind"] == "garage_row":
            build_garage_row(ab, M, b, ax, az, ay)
        else:
            build_architectural_building(ab, M, b, all_bldgs, ax, az, ay, dense_mode=dense_mode)

    build_courtyard_elements(ab, M, sampler, sec, ax, az, ay)

    mesh = bpy.data.meshes.new(sid + "_Mesh")
    obj = bpy.data.objects.new(sid, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)

    bmesh.ops.remove_doubles(ab.bm, verts=ab.bm.verts, dist=0.0005)
    # Note: EVERY face is constructed with mathematically verified outward CCW winding;
    # do NOT call recalc_face_normals across open courtyard/window faces!
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(EXPORTS_DIR, f"{sid}.blend")
    raw_glb = os.path.join(EXPORTS_DIR, f"{sid}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{sid}.glb")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )

    # Compact images cleanly to baseline JPEG <= 3.45 MiB (try high quality first, step down only if needed)
    compacted = False
    for q, max_side in ((84, 512), (78, 512), (72, 384)):
        try:
            orig_sz, out_sz = compact_and_validate_glb(
                raw_glb, final_glb, max_mb=3.45,
                max_opaque_side=max_side, max_alpha_side=512, jpeg_quality=q,
            )
            compacted = True
            print(
                f"  [BUILD] {sid:44s}: {tris:6d} tris | bldgs={len(all_bldgs):3d} | "
                f"raw={orig_sz/1e6:.2f} MB -> final={out_sz/(1024*1024):.2f} MiB (q={q}, side={max_side})",
                flush=True,
            )
            break
        except AssertionError as e:
            if "exceeds" in str(e):
                continue
            raise
    if not compacted:
        raw_mb = os.path.getsize(raw_glb) / (1024.0 * 1024.0)
        raise RuntimeError(f"Failed to compact {sid} under 3.45 MiB (tris={tris}, raw={raw_mb:.2f} MiB)!")

    if os.path.exists(raw_glb):
        os.remove(raw_glb)

    size_mb = strict_validate_glb(final_glb, max_mb=3.45)
    return {"id": sid, "glb": f"landmarks/{sid}.glb", "tris": tris, "size_mib": round(size_mb, 3)}


def main():
    with open(SECTORS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Allow optional CLI filter: -- <sector_id>
    filter_ids = set()
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1 :]
        filter_ids = set(extra)

    results = []
    for sec in data["sectors"]:
        if filter_ids and sec["id"] not in filter_ids:
            continue
        results.append(build_sector(sec))

    print("\n=== BUILD COMPLETE ===")
    for r in results:
        print(f"  {r['id']:44s}: {r['tris']:6d} tris | {r['size_mib']:.3f} MiB")


if __name__ == "__main__":
    main()
