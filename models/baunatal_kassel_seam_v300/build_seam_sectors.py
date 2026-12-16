#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DriveSim 3.0.0 Photorealistic Sector Builder for Baunatal-Kassel Seam Corridor:
  1. baunatal_altenbauna_north_corridor.glb   (Altenbauna North / Birkenallee / Baunsberg Tram 5)
  2. kassel_mattenberg_kronenacker.glb        (Mattenberg NE / Kronenackerstr. / Mattenbergstr. / Tram Altenbaunaer Str.)
  3. kassel_brueckenhof_surroundings.glb      (Brueckenhof Surroundings around kassel_brueckenhof_crossing)
  4. kassel_oberzwehren_east_keilsberg.glb    (Oberzwehren East / Altenbaunaer Str. / Keilsbergstr. / Am Goldbach)
  5. kassel_niederzwehren_south_b3.glb        (Niederzwehren South / Frankfurter Strasse B3 / Brueder-Grimm-Str.)

Features:
  - Authentic North-Hesse residential apartment rows, corner mixed-use shopfronts,
    pitched clay/slate roofs with dormers/chimneys/gutters/downspouts, cantilevered balconies,
    recessed doors & stairwell shafts, -1.5 m concrete foundation skirts.
  - THA-7 Window Kit (THA7WindowAtlasDE pixel-exact glass-only night glow, opaque dark
    SpandrelPanelDE, opaque matte GarageDoorSteelDE).
  - Verified road-free real Innenhoefe (paved parking lots with white stall lines & wheel stops,
    properly facing multi-bay garage rows, concrete paver walkways, trimmed border hedges,
    bike racks, benches, waste enclosures - strictly 0 baked trees & 0 live road covering).
  - Strictly English/German (0 Cyrillic), baseline JPEG only (0 Draco, 0 WebP, 0 SOF2), <= 3.45 MiB.
"""
import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BAU_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
EXPORTS_DIR = os.path.join(SCRIPT_DIR, "exports")
PLAN_JSON = os.path.join(SCRIPT_DIR, "seam_plan.json")

os.makedirs(EXPORTS_DIR, exist_ok=True)

for _p in (SCRIPT_DIR, BAU_V300_DIR, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
from baunatal_core_fsb_utils import FSBSurfaceSampler, compact_and_validate_glb
from gen_seam_textures import SHOP_SIGN_UVS, generate_all_textures


# ==============================================================================
# MATERIAL INDICES
# ==============================================================================
MAT_STUCCO_CREAM  = 0
MAT_STUCCO_OCHRE  = 1
MAT_STUCCO_SAGE   = 2
MAT_STUCCO_TERRAC = 3
MAT_KLINKER       = 4
MAT_ROOF_CLAY     = 5
MAT_ROOF_SLATE    = 6
MAT_THA7_WIN      = 7
MAT_SPANDREL      = 8
MAT_GARAGE_DOOR   = 9
MAT_SHOP_ATLAS    = 10
MAT_ASPHALT       = 11
MAT_PAVERS        = 12
MAT_HEDGE         = 13
MAT_CONCRETE      = 14
MAT_BALCONY       = 15
MAT_ANTHRACITE    = 16
MAT_GALV          = 17
MAT_WHITE_TRIM    = 18
MAT_DARK_GLASS    = 19
MAT_PAINT_WHITE   = 20
MAT_ROOF_FLAT     = 21
MAT_TIMBER        = 22


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_tex_mat(name, jpg_name, img_alias, roughness=0.84, metallic=0.0, spec=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    path = os.path.join(TEX_DIR, jpg_name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing texture: {path}")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    # Keep alias free of "atlas"/"sign" so compactor preserves compact baseline JPEG
    tex.image.name = img_alias
    tex.image.pack()
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _make_solid_mat(name, color, roughness=0.72, metallic=0.0, spec=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def create_material_palette():
    mats = [None] * 23
    mats[MAT_STUCCO_CREAM]  = _make_tex_mat("StuccoCreamDE",  "seam_stucco_cream.jpg",  "seam_stucco_cream",  roughness=0.88, spec=0.18)
    mats[MAT_STUCCO_OCHRE]  = _make_tex_mat("StuccoOchreDE",  "seam_stucco_ochre.jpg",  "seam_stucco_ochre",  roughness=0.88, spec=0.18)
    mats[MAT_STUCCO_SAGE]   = _make_tex_mat("StuccoSageDE",   "seam_stucco_sage.jpg",   "seam_stucco_sage",   roughness=0.88, spec=0.18)
    mats[MAT_STUCCO_TERRAC] = _make_tex_mat("StuccoTerracDE", "seam_stucco_terrac.jpg", "seam_stucco_terrac", roughness=0.88, spec=0.18)
    mats[MAT_KLINKER]       = _make_tex_mat("KlinkerBrickDE", "seam_klinker_brick.jpg", "seam_klinker_brick", roughness=0.84, spec=0.22)
    mats[MAT_ROOF_CLAY]     = _make_tex_mat("RoofClayTileDE", "seam_roof_clay.jpg",     "seam_roof_clay",     roughness=0.74, spec=0.28)
    mats[MAT_ROOF_SLATE]    = _make_tex_mat("RoofSlateDE",    "seam_roof_slate.jpg",    "seam_roof_slate",    roughness=0.72, spec=0.30)
    # Canonical DriveSim 3.0.0 THA-7 Window Kit materials (exact names!)
    mats[MAT_THA7_WIN]      = twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64)
    mats[MAT_SPANDREL]      = twk.make_spandrel_material("SpandrelPanelDE")
    # Opaque matte painted-steel sectional garage door (exact name GarageDoorSteelDE, ZERO night glow!)
    mats[MAT_GARAGE_DOOR]   = _make_tex_mat("GarageDoorSteelDE", "seam_garage_door.jpg", "seam_garage_steel", roughness=0.52, metallic=0.14, spec=0.38)
    # Opaque German neighborhood shopfront fascias & entrance doors (ZERO night glow!)
    mats[MAT_SHOP_ATLAS]    = _make_tex_mat("ShopFrontFasciaDE", "seam_shopfront_atlas.jpg", "seam_shopfronts_de", roughness=0.44, spec=0.36)
    mats[MAT_ASPHALT]       = _make_tex_mat("CourtyardAsphaltDE", "seam_courtyard_asphalt.jpg", "seam_court_asphalt", roughness=0.86, spec=0.16)
    mats[MAT_PAVERS]        = _make_tex_mat("CourtyardPaversDE",  "seam_courtyard_pavers.jpg",  "seam_court_pavers",  roughness=0.82, spec=0.20)
    mats[MAT_HEDGE]         = _make_tex_mat("CourtyardHedgeDE",   "seam_hedge_foliage.jpg",     "seam_court_hedge",   roughness=0.90, spec=0.10)
    mats[MAT_CONCRETE]      = _make_solid_mat("ConcreteSockelDE",   (0.36, 0.37, 0.36), roughness=0.88, spec=0.16)
    mats[MAT_BALCONY]       = _make_solid_mat("BalconyConcreteDE",  (0.68, 0.66, 0.62), roughness=0.78, spec=0.18)
    mats[MAT_ANTHRACITE]    = _make_solid_mat("AnthraciteTrimDE",   (0.11, 0.12, 0.14), roughness=0.46, metallic=0.28, spec=0.42)
    mats[MAT_GALV]          = _make_solid_mat("GalvanizedMetalDE",  (0.52, 0.55, 0.58), roughness=0.36, metallic=0.78, spec=0.50)
    mats[MAT_WHITE_TRIM]    = _make_solid_mat("WhiteTrimDE",        (0.90, 0.90, 0.88), roughness=0.40, spec=0.42)
    mats[MAT_DARK_GLASS]    = _make_solid_mat("StorefrontGlassDE",  (0.06, 0.08, 0.11), roughness=0.14, metallic=0.15, spec=0.75)
    mats[MAT_PAINT_WHITE]   = _make_solid_mat("ParkingStripeDE",    (0.91, 0.90, 0.86), roughness=0.72, spec=0.18)
    mats[MAT_ROOF_FLAT]     = _make_solid_mat("FlatRoofGravelDE",   (0.24, 0.25, 0.26), roughness=0.90, spec=0.14)
    mats[MAT_TIMBER]        = _make_solid_mat("CourtyardTimberDE",  (0.38, 0.24, 0.14), roughness=0.78, spec=0.18)
    return mats


# ==============================================================================
# FAST COMPACT BMesh ARCHITECTURE BUILDER (COMPATIBLE WITH tha7_window_kit!)
# ==============================================================================
class SeamMeshBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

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
            lp[self.uv_layer].uv = uv
        return f

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        return self.add_poly((p0, p1, p2, p3), uvs, mat_idx, smooth=smooth)

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        return self.add_poly((p0, p1, p2), uvs, mat_idx, smooth=smooth)

    def add_local_box(self, origin, e_u, e_v, u0, u1, v0, v1, z0, z1, mat_idx,
                      uv_scale=3.0, skip_bottom=True, skip_top=False, top_mat=None):
        """
        Adds a right-handed oriented box in local basis (e_u, e_v, +Z) where e_u x e_v = +Z.
        All outward face normals are strictly CCW-wound!
        """
        u0, u1 = (u0, u1) if u0 <= u1 else (u1, u0)
        v0, v1 = (v0, v1) if v0 <= v1 else (v1, v0)
        z0, z1 = (z0, z1) if z0 <= z1 else (z1, z0)
        def P(u, v, z):
            return origin + e_u * u + e_v * v + Vector((0.0, 0.0, z))

        du = abs(u1 - u0) / max(uv_scale, 0.1)
        dv = abs(v1 - v0) / max(uv_scale, 0.1)
        dz = abs(z1 - z0) / max(uv_scale, 0.1)
        p000, p100, p110, p010 = P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)
        p001, p101, p111, p011 = P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)

        # -v face (normal = -e_v)
        self.add_quad(p000, p100, p101, p001, [(0, 0), (du, 0), (du, dz), (0, dz)], mat_idx)
        # +v face (normal = +e_v)
        self.add_quad(p110, p010, p011, p111, [(0, 0), (du, 0), (du, dz), (0, dz)], mat_idx)
        # -u face (normal = -e_u)
        self.add_quad(p010, p000, p001, p011, [(0, 0), (dv, 0), (dv, dz), (0, dz)], mat_idx)
        # +u face (normal = +e_u)
        self.add_quad(p100, p110, p111, p101, [(0, 0), (dv, 0), (dv, dz), (0, dz)], mat_idx)
        if not skip_top:
            tm = top_mat if top_mat is not None else mat_idx
            self.add_quad(p001, p101, p111, p011, [(0, 0), (du, 0), (du, dv), (0, dv)], tm)
        if not skip_bottom:
            self.add_quad(p010, p110, p100, p000, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_idx)

    def add_prism_cyl(self, p0, p1, radius, segs, mat_idx):
        d = p1 - p0
        ln = d.length
        if ln < 1e-4:
            return
        ax = d / ln
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.92 else Vector((1, 0, 0))
        rx = ax.cross(ref).normalized() * radius
        ry = ax.cross(rx).normalized() * radius
        ring0, ring1 = [], []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            off = rx * math.cos(ang) + ry * math.sin(ang)
            ring0.append(p0 + off)
            ring1.append(p1 + off)
        for k in range(segs):
            kn = (k + 1) % segs
            self.add_quad(ring0[k], ring0[kn], ring1[kn], ring1[k], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx, smooth=True)

    def add_compact_tha7_window(
        self, origin, u_dir, x0, x1, z0, z1,
        win_mat, reveal_mat, sill_mat,
        seed=101, floor_idx=0, col_idx=0, kind="residential",
        proud=0.075, has_sill=True, full_jambs=True,
    ):
        """
        Genuine 3D recessed-reveal THA-7 window + projecting sloped aluminum sill.
        - full_jambs=True (hero street-level & dormer windows): 6 quads (glass + left/right jambs + lintel + sloped sill).
        - full_jambs=False (upper/side/courtyard windows): 3 quads (glass + top shadow lintel + projecting sloped sill).
        Uses exact twk.pick_tha7_variant & twk.THA7_CELL_UVS for pixel-exact glass-only night emission!
        """
        u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        v_vec = Vector((0.0, 0.0, 1.0))
        n_out = u_vec.cross(v_vec).normalized()
        w = float(x1 - x0)
        h = float(z1 - z0)
        if w < 0.20 or h < 0.20:
            return

        def pt(x, z, d_out=0.0):
            return origin + u_vec * x + v_vec * z + n_out * d_out

        # 1. THA-7 glazed face (+2.0 cm off wall -> zero z-fighting, exact 4x2 atlas UVs)
        v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, width=w, height=h, kind=kind)
        u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
        dg = 0.020
        do = proud
        self.add_quad(
            pt(x0, z0, dg), pt(x1, z0, dg), pt(x1, z1, dg), pt(x0, z1, dg),
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
        )
        rm = int(reveal_mat)
        rim = 0.045
        if full_jambs:
            # 3D recessed jambs & top lintel soffit
            self.add_quad(pt(x0, z0, do), pt(x0, z0, dg), pt(x0, z1, dg), pt(x0, z1, do), [(0,0),(0.2,0),(0.2,1),(0,1)], rm)
            self.add_quad(pt(x1, z0, dg), pt(x1, z0, do), pt(x1, z1, do), pt(x1, z1, dg), [(0,0),(0.2,0),(0.2,1),(0,1)], rm)
            self.add_quad(pt(x0, z1, do), pt(x0, z1, dg), pt(x1, z1, dg), pt(x1, z1, do), [(0,0),(0,0.2),(1,0.2),(1,0)], rm)
        # Outer lintel header bar (+n_out)
        self.add_quad(pt(x0 - rim, z1, do), pt(x1 + rim, z1, do), pt(x1 + rim, z1 + rim, do), pt(x0 - rim, z1 + rim, do), [(0,0),(1,0),(1,1),(0,1)], rm)
        # Projecting sloped aluminum Fensterbank sill
        if has_sill and sill_mat is not None:
            sm = int(sill_mat)
            s_out = do + 0.055
            s_ov = 0.03
            self.add_quad(
                pt(x0 - s_ov, z0 - 0.005, s_out), pt(x1 + s_ov, z0 - 0.005, s_out),
                pt(x1 + s_ov, z0 + 0.012, dg),    pt(x0 - s_ov, z0 + 0.012, dg),
                [(0, 0), (1, 0), (1, 1), (0, 1)], sm,
            )
            if full_jambs:
                self.add_quad(
                    pt(x0 - s_ov, z0 - 0.042, s_out), pt(x1 + s_ov, z0 - 0.042, s_out),
                    pt(x1 + s_ov, z0 - 0.005, s_out), pt(x0 - s_ov, z0 - 0.005, s_out),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], sm,
                )

    def add_compact_stairwell(
        self, origin, u_dir, x0, x1, z0, z1, n_bays_z,
        win_mat, spandrel_mat, frame_mat, seed=101, col_idx=0,
    ):
        """Compact multi-story stairwell shaft: opaque SpandrelPanelDE lower bands + THA7WindowAtlasDE landing glazing."""
        u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
        v_vec = Vector((0.0, 0.0, 1.0))
        n_out = u_vec.cross(v_vec).normalized()
        def pt(x, z, d_out=0.0):
            return origin + u_vec * x + v_vec * z + n_out * d_out
        dg, do = 0.024, 0.085
        # Vertical side reveals of stairwell shaft
        self.add_quad(pt(x0, z0, do), pt(x0, z0, dg), pt(x0, z1, dg), pt(x0, z1, do), [(0,0),(0.2,0),(0.2,1),(0,1)], int(frame_mat))
        self.add_quad(pt(x1, z0, dg), pt(x1, z0, do), pt(x1, z1, do), pt(x1, z1, dg), [(0,0),(0.2,0),(0.2,1),(0,1)], int(frame_mat))
        bh = (z1 - z0) / max(1, n_bays_z)
        for bz in range(max(1, n_bays_z)):
            ya = z0 + bz * bh
            yb = ya + bh
            z_sp = ya + 0.38 * bh
            # Opaque dark-anthracite SpandrelPanelDE (0 night glow!)
            self.add_quad(pt(x0, ya, dg), pt(x1, ya, dg), pt(x1, z_sp, dg), pt(x0, z_sp, dg), [(0,0),(1,0),(1,1),(0,1)], int(spandrel_mat))
            # Crisp horizontal transom bar
            self.add_quad(pt(x0, z_sp - 0.03, dg + 0.025), pt(x1, z_sp - 0.03, dg + 0.025),
                          pt(x1, z_sp + 0.03, dg + 0.025), pt(x0, z_sp + 0.03, dg + 0.025), [(0,0),(1,0),(1,1),(0,1)], int(frame_mat))
            # Upper landing glazing (THA7WindowAtlasDE)
            v_key = twk.pick_tha7_variant(seed, bz + 1, col_idx, width=(x1 - x0), height=(yb - z_sp), kind="stairwell")
            u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
            self.add_quad(pt(x0, z_sp, dg), pt(x1, z_sp, dg), pt(x1, yb, dg), pt(x0, yb, dg),
                          [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat))

    def to_object(self, name, mats):
        # Preserve exact analytic CCW outward face normals (never recalc_face_normals on open quads!)
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ==============================================================================
# HELPER: WORLD -> BLENDER FRAME FOR AN ORIENTED FOOTPRINT
# ==============================================================================
def footprint_basis(sampler, cx, cz, yaw):
    """
    Returns (e_u, e_v, ground_y_fn) in Blender local coordinates:
      e_u = +u_w along footprint length
      e_v = -v_w (so e_u x e_v = +Z_up right-handed!)
      Note: world offset (s_u, s_v) maps to Blender (s_u * e_u - s_v * e_v).
      World normal side (+1 along +v_w, -1 along -v_w) maps to Blender (-side * e_v)!
    """
    ca, sa = math.cos(yaw), math.sin(yaw)
    e_u = Vector((ca, -sa, 0.0)).normalized()
    e_v = Vector((sa, ca, 0.0)).normalized()  # e_u x e_v = +Z!
    return e_u, e_v


def world_to_bl(sampler, wx, wz, wy):
    return Vector((wx - sampler.anc_wx, -(wz - sampler.anc_wz), wy - sampler.anc_y))


def pick_wall_material(b, idx):
    r, g, bl = b.get("w_col", [215, 210, 200])
    # Respect warm/reddish HVBG color hints while ensuring lively North-Hesse street variety
    if r > 155 and g < 115 and bl < 105:
        return MAT_KLINKER
    pal = [MAT_STUCCO_CREAM, MAT_STUCCO_OCHRE, MAT_STUCCO_SAGE, MAT_STUCCO_TERRAC, MAT_KLINKER]
    # Weight cream & ochre highest (authentic Kassel/Baunatal), with sage, terracotta & Klinker accents
    weights = [0, 0, 1, 1, 2, 3, 4]
    return pal[weights[(idx * 7 + int(abs(b["cx"]))) % len(weights)]]


def pick_roof_material(b, idx):
    r, g, bl = b.get("r_col", [145, 72, 54])
    if (r - bl) > 28 and r > 110:
        return MAT_ROOF_CLAY
    if r < 95 and g < 95 and bl < 100:
        return MAT_ROOF_SLATE
    return MAT_ROOF_CLAY if ((idx + int(abs(b["cz"]))) % 3 != 0) else MAT_ROOF_SLATE


# ==============================================================================
# BUILDER 1: PHOTOREALISTIC NORTH-HESSE RESIDENTIAL / MIXED-USE BUILDING
# ==============================================================================
def build_north_hesse_building(ab, sampler, b, b_idx, sector_seed):
    cx, cz = b["cx"], b["cz"]
    L, W = float(b["len"]), float(b["wid"])
    yaw = float(b["yaw"])
    eave_h = float(b["eave_h"])
    ridge_h = float(b["ridge_h"])
    has_shop = bool(b.get("has_shopfront", False))
    is_comm = bool(b.get("is_commercial", False))

    e_u, e_v = footprint_basis(sampler, cx, cz, yaw)
    ca, sa = math.cos(yaw), math.sin(yaw)

    # Sample exact terrain at center & all 4 corners
    hl, hw = L * 0.5, W * 0.5
    corner_ys = []
    for su, sv in [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]:
        wx = cx + su * ca - sv * sa
        wz = cz + su * sa + sv * ca
        corner_ys.append(sampler.hgt_at(wx, wz))
    y_center = sampler.hgt_at(cx, cz)
    y_min = min(corner_ys)
    y_max = max(corner_ys)

    # Ground datum sits at average/high corner so doors never sink; -1.5 m concrete foundation skirt seals lowest slope!
    y_gf = max(y_center, 0.5 * (y_min + y_max))
    origin = world_to_bl(sampler, cx, cz, y_gf)
    z_skirt_bot = (y_min - y_gf) - 1.50  # STRICT -1.5 m foundation skirt below lowest corner!

    # Clamp realistic floor structure
    if is_comm:
        n_floors = max(1, min(2, int(round(eave_h / 3.6))))
        floor_h = max(3.4, min(4.4, eave_h / n_floors))
        H_eave = n_floors * floor_h
        is_flat = True
    else:
        gf_h = 3.25 if has_shop else 2.85
        upper_h = 2.75
        rem = max(0.0, eave_h - gf_h)
        n_upper = max(1, min(6, int(round(rem / upper_h))))
        n_floors = 1 + n_upper
        H_eave = gf_h + n_upper * upper_h
        is_flat = (ridge_h < 0.72) or (W > 18.5 and ridge_h < 1.5)

    wall_mat = pick_wall_material(b, b_idx)
    roof_mat = pick_roof_material(b, b_idx)
    plinth_mat = MAT_KLINKER if (wall_mat != MAT_KLINKER and b_idx % 3 == 0) else MAT_CONCRETE
    seed = sector_seed * 97 + b_idx * 31 + 17

    # 1. Foundation skirt (-1.5 m Sockel) + crisp water-table cap ledge
    z_plinth_top = 0.42 if not has_shop else 0.18
    ab.add_local_box(origin, e_u, e_v, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04,
                     z_skirt_bot, z_plinth_top, plinth_mat, uv_scale=2.2, skip_bottom=True)
    ab.add_local_box(origin, e_u, e_v, -hl - 0.07, hl + 0.07, -hw - 0.07, hw + 0.07,
                     z_plinth_top - 0.05, z_plinth_top + 0.04, MAT_CONCRETE, uv_scale=2.0, skip_bottom=True)

    # 2. Main structural wall mass
    ab.add_local_box(origin, e_u, e_v, -hl, hl, -hw, hw,
                     z_plinth_top, H_eave, wall_mat, uv_scale=3.2, skip_bottom=True, skip_top=not is_flat,
                     top_mat=MAT_ROOF_FLAT)

    # Subtle horizontal architectural stringcourse / belt molding on taller blocks
    if n_floors >= 3 and not is_comm:
        z_belt = (3.25 if has_shop else 2.85) + 0.04
        ab.add_local_box(origin, e_u, e_v, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05,
                         z_belt - 0.08, z_belt + 0.06, MAT_WHITE_TRIM, uv_scale=2.0, skip_bottom=True)

    # Determine which local face (+e_v or -e_v) faces the street!
    # Remember: world +v_w maps to Blender -e_v, so street_side (+1 => +v_w => -e_v; -1 => -v_w => +e_v)!
    street_v_sign = -int(b.get("street_side", 1))  # +1 means +e_v face is street, -1 means -e_v face is street
    back_v_sign = -street_v_sign

    # Helper: define wall origin & left-to-right tangent u_dir for each of the 4 faces
    # (u_dir x +Z = N_out)
    faces = [
        # (tag, wall_origin, u_dir, N_out, span_len, is_long)
        ("neg_v", origin + e_u * (-hl) + e_v * (-hw),  e_u, -e_v, L, True),
        ("pos_v", origin + e_u * ( hl) + e_v * ( hw), -e_u,  e_v, L, True),
        ("pos_u", origin + e_u * ( hl) + e_v * (-hw),  e_v,  e_u, W, False),
        ("neg_u", origin + e_u * (-hl) + e_v * ( hw), -e_v, -e_u, W, False),
    ]
    street_tag = "pos_v" if street_v_sign > 0 else "neg_v"
    back_tag = "neg_v" if street_v_sign > 0 else "pos_v"

    # Shop signage variant for this building
    shop_keys = ["baeckerei", "apotheke", "friseur", "nahkauf", "pizzeria", "metzgerei"]
    shop_key = shop_keys[(b_idx + sector_seed) % len(shop_keys)]

    # 3. Populate ALL 4 facades with THA-7 3D recessed windows, stairwells, shopfronts, entrances & balconies!
    for f_idx, (tag, w_org, u_dir, n_out, span, is_long) in enumerate(faces):
        is_street = (tag == street_tag)
        is_back = (tag == back_tag)

        # Compute authentic North-Hesse bay spacing along span
        if is_comm:
            bay_pitch = 4.4
        elif is_long:
            bay_pitch = 3.85 if span >= 18.0 else 3.45
        else:
            bay_pitch = 4.8  # authentic German gable walls have sparse 1-2 window columns
        margin = 1.35 if span >= 9.0 else 0.90
        usable = max(0.0, span - 2.0 * margin)
        if is_long:
            n_cols = max(2, min(11, int(round(usable / bay_pitch)) + 1)) if usable >= 2.2 else (1 if span >= 4.0 else 0)
        else:
            n_cols = max(1, min(3, int(round(usable / bay_pitch)) + 1)) if usable >= 2.5 else (1 if span >= 5.0 else 0)
        if n_cols == 0:
            continue

        # Decide stairwell column(s) on street facade of residential multi-story buildings
        stair_cols = set()
        if is_street and not is_comm and not has_shop and n_floors >= 3 and span >= 12.0:
            if n_cols >= 8:
                stair_cols = {n_cols // 3, (2 * n_cols) // 3}
            else:
                stair_cols = {n_cols // 2}

        # Decide balcony columns on back facade (or alternating street facade bays for wide residential blocks)
        balc_cols = set()
        if not is_comm and n_floors >= 2 and span >= 12.0:
            if is_back:
                for c in range(n_cols):
                    if c % 2 == 1 and c not in stair_cols:
                        balc_cols.add(c)
            elif is_street and not has_shop and (b_idx % 2 == 0) and span >= 16.0:
                for c in range(n_cols):
                    if c % 3 == 1 and c not in stair_cols:
                        balc_cols.add(c)

        # Ground-floor shopfront strip on arterial mixed-use or commercial buildings
        if (has_shop or is_comm) and is_street and span >= 9.0:
            sf_x0 = margin * 0.7
            sf_x1 = span - margin * 0.7
            sf_z0 = z_plinth_top + 0.08
            sf_z1 = (3.25 if has_shop else min(3.4, H_eave - 0.9)) - 0.12
            fascia_z0 = sf_z1 - 0.62
            # Dark-anthracite projecting shopfront surround frame
            def sf_pt(x, z, d_out=0.0):
                return w_org + u_dir * x + Vector((0, 0, z)) + n_out * d_out
            # Stallriser + storefront dark glazing divided into clean bays (opaque mullions + non-glowing dark shop glass)
            n_sf = max(2, min(8, int(round((sf_x1 - sf_x0) / 2.8))))
            sf_bw = (sf_x1 - sf_x0) / n_sf
            # Top fascia box with authentic German shop signage (ShopFrontFasciaDE, ZERO glow!)
            sign_w = min(5.4, (sf_x1 - sf_x0) * 0.62)
            sign_xc = 0.5 * (sf_x0 + sf_x1)
            ab.add_quad(
                sf_pt(sf_x0, fascia_z0, 0.14), sf_pt(sf_x1, fascia_z0, 0.14),
                sf_pt(sf_x1, sf_z1, 0.14), sf_pt(sf_x0, sf_z1, 0.14),
                [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE
            )
            su0, sv0, su1, sv1 = SHOP_SIGN_UVS[shop_key]
            ab.add_quad(
                sf_pt(sign_xc - sign_w * 0.5, fascia_z0 + 0.05, 0.165),
                sf_pt(sign_xc + sign_w * 0.5, fascia_z0 + 0.05, 0.165),
                sf_pt(sign_xc + sign_w * 0.5, sf_z1 - 0.05, 0.165),
                sf_pt(sign_xc - sign_w * 0.5, sf_z1 - 0.05, 0.165),
                [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], MAT_SHOP_ATLAS
            )
            # Projecting shop awning/canopy (0.95 m deep, both top +Z and underside -Z!)
            ab.add_quad(
                sf_pt(sf_x0, fascia_z0 - 0.22, 0.96), sf_pt(sf_x1, fascia_z0 - 0.22, 0.96),
                sf_pt(sf_x1, fascia_z0, 0.14), sf_pt(sf_x0, fascia_z0, 0.14),
                [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE
            )
            ab.add_quad(
                sf_pt(sf_x0, fascia_z0 - 0.04, 0.14), sf_pt(sf_x1, fascia_z0 - 0.04, 0.14),
                sf_pt(sf_x1, fascia_z0 - 0.26, 0.96), sf_pt(sf_x0, fascia_z0 - 0.26, 0.96),
                [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE
            )
            # Storefront display bays (dark tinted shop glass + crisp aluminum mullions)
            for k in range(n_sf):
                bx0 = sf_x0 + k * sf_bw + 0.09
                bx1 = sf_x0 + (k + 1) * sf_bw - 0.09
                # Dark display glass panel
                ab.add_quad(
                    sf_pt(bx0, sf_z0 + 0.28, 0.03), sf_pt(bx1, sf_z0 + 0.28, 0.03),
                    sf_pt(bx1, fascia_z0 - 0.06, 0.03), sf_pt(bx0, fascia_z0 - 0.06, 0.03),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_DARK_GLASS
                )
                # Vertical aluminum mullion
                ab.add_quad(
                    sf_pt(bx0 - 0.09, sf_z0, 0.08), sf_pt(bx0, sf_z0, 0.08),
                    sf_pt(bx0, fascia_z0, 0.08), sf_pt(bx0 - 0.09, fascia_z0, 0.08),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE
                )
            # Last mullion
            ab.add_quad(
                sf_pt(sf_x1 - 0.09, sf_z0, 0.08), sf_pt(sf_x1, sf_z0, 0.08),
                sf_pt(sf_x1, fascia_z0, 0.08), sf_pt(sf_x1 - 0.09, fascia_z0, 0.08),
                [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE
            )

        # Recessed residential entrance portal(s) on street facade
        for sc in stair_cols:
            xc = (0.5 * span) if n_cols == 1 else (margin + sc * usable / max(1, n_cols - 1))
            def ep(x, z, d_out=0.0):
                return w_org + u_dir * x + Vector((0, 0, z)) + n_out * d_out
            # Concrete threshold step (front +n_out, top +Z)
            ab.add_quad(ep(xc - 1.15, 0.0, 0.65), ep(xc + 1.15, 0.0, 0.65),
                        ep(xc + 1.15, 0.22, 0.65), ep(xc - 1.15, 0.22, 0.65), [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_CONCRETE)
            ab.add_quad(ep(xc - 1.15, 0.22, 0.65), ep(xc + 1.15, 0.22, 0.65),
                        ep(xc + 1.15, 0.22, 0.0), ep(xc - 1.15, 0.22, 0.0), [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_CONCRETE)
            # Matte German apartment entrance door (ShopFrontFasciaDE, UV entry_door -> 0 night glow!)
            du0, dv0, du1, dv1 = SHOP_SIGN_UVS["entry_door"]
            ab.add_quad(ep(xc - 0.88, 0.22, 0.04), ep(xc + 0.88, 0.22, 0.04),
                        ep(xc + 0.88, 2.38, 0.04), ep(xc - 0.88, 2.38, 0.04),
                        [(du0, dv0), (du1, dv0), (du1, dv1), (du0, dv1)], MAT_SHOP_ATLAS)
            # Brushed aluminum mailbox/intercom bank beside entrance
            mu0, mv0, mu1, mv1 = SHOP_SIGN_UVS["mailboxes"]
            ab.add_quad(ep(xc + 0.96, 1.05, 0.07), ep(xc + 1.56, 1.05, 0.07),
                        ep(xc + 1.56, 1.62, 0.07), ep(xc + 0.96, 1.62, 0.07),
                        [(mu0, mv0), (mu1, mv0), (mu1, mv1), (mu0, mv1)], MAT_SHOP_ATLAS)
            # Cantilevered glass/anthracite entry canopy (Vordach: top +Z, bottom -Z, front +n_out)
            ab.add_quad(ep(xc - 1.18, 2.46, 1.10), ep(xc + 1.18, 2.46, 1.10),
                        ep(xc + 1.18, 2.52, 0.0), ep(xc - 1.18, 2.52, 0.0), [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
            ab.add_quad(ep(xc - 1.18, 2.46, 0.0), ep(xc + 1.18, 2.46, 0.0),
                        ep(xc + 1.18, 2.40, 1.10), ep(xc - 1.18, 2.40, 1.10), [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
            ab.add_quad(ep(xc - 1.18, 2.40, 1.10), ep(xc + 1.18, 2.40, 1.10),
                        ep(xc + 1.18, 2.46, 1.10), ep(xc - 1.18, 2.46, 1.10), [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_GALV)

            # Vertical stairwell shaft above canopy: opaque SpandrelPanelDE + THA7WindowAtlasDE upper landing glazing!
            if n_floors >= 3:
                ab.add_compact_stairwell(
                    origin=w_org, u_dir=u_dir,
                    x0=xc - 0.82, x1=xc + 0.82,
                    z0=2.82, z1=H_eave - 0.32,
                    n_bays_z=max(2, n_floors - 1),
                    win_mat=MAT_THA7_WIN, spandrel_mat=MAT_SPANDREL, frame_mat=MAT_ANTHRACITE,
                    seed=seed + sc, col_idx=sc,
                )

        # Standard floor-by-floor THA-7 3D recessed windows & balconies
        for fl in range(n_floors):
            if fl == 0 and (has_shop or is_comm) and is_street and span >= 9.0:
                continue  # ground floor occupied by shopfront
            z_fl_base = 0.0 if fl == 0 else ((3.25 if has_shop else 2.85) + (fl - 1) * 2.75)
            fl_h = (3.25 if has_shop else 2.85) if fl == 0 else 2.75
            if is_comm:
                z_fl_base = fl * (H_eave / n_floors)
                fl_h = H_eave / n_floors

            for c in range(n_cols):
                if c in stair_cols:
                    continue
                xc = (0.5 * span) if n_cols == 1 else (margin + c * usable / max(1, n_cols - 1))

                # Skip alternating columns on short gable end walls to look authentically German (not over-windowed)
                if not is_long and n_cols >= 3 and (c % 2 == 1) and fl == 0 and not is_comm:
                    continue

                is_balc = (fl >= 1 and c in balc_cols)
                if is_balc:
                    win_w = min(1.85, bay_pitch * 0.58)
                    z0 = z_fl_base + 0.14
                    z1 = min(H_eave - 0.28, z_fl_base + fl_h - 0.42)
                    kind = "balcony"
                    has_sill = False
                elif is_comm:
                    win_w = min(2.30, bay_pitch * 0.68)
                    z0 = z_fl_base + 0.95
                    z1 = min(H_eave - 0.35, z_fl_base + fl_h - 0.55)
                    kind = "office"
                    has_sill = True
                else:
                    win_w = min(1.58, bay_pitch * 0.52) if is_long else min(1.25, bay_pitch * 0.48)
                    z0 = max(z_plinth_top + 0.35, z_fl_base + 0.88)
                    z1 = min(H_eave - 0.32, z0 + 1.38)
                    kind = "residential"
                    has_sill = True

                if (z1 - z0) < 0.70 or win_w < 0.60:
                    continue

                ab.add_compact_tha7_window(
                    origin=w_org, u_dir=u_dir,
                    x0=xc - win_w * 0.5, x1=xc + win_w * 0.5,
                    z0=z0, z1=z1,
                    win_mat=MAT_THA7_WIN, reveal_mat=MAT_WHITE_TRIM, sill_mat=MAT_GALV if has_sill else None,
                    seed=seed + f_idx * 13, floor_idx=fl, col_idx=c,
                    kind=kind, proud=0.075, has_sill=has_sill,
                    full_jambs=(is_street and fl <= 1),
                )

                # Add genuine 3D cantilevered balcony slab + parapet + anthracite handrail (compact 8 quads!)
                if is_balc:
                    bw = min(2.65, bay_pitch * 0.82)
                    bd = 1.28
                    bz = z_fl_base + 0.04
                    def bp(x, z, d_out):
                        return w_org + u_dir * x + Vector((0, 0, z)) + n_out * d_out
                    bx0, bx1 = xc - bw * 0.5, xc + bw * 0.5
                    # Concrete slab (top +Z, bottom -Z, front +n_out)
                    ab.add_quad(bp(bx0, bz, bd), bp(bx1, bz, bd), bp(bx1, bz, 0.0), bp(bx0, bz, 0.0), [(0,0),(1,0),(1,1),(0,1)], MAT_BALCONY)
                    ab.add_quad(bp(bx0, bz - 0.16, 0.0), bp(bx1, bz - 0.16, 0.0), bp(bx1, bz - 0.16, bd), bp(bx0, bz - 0.16, bd), [(0,0),(1,0),(1,1),(0,1)], MAT_BALCONY)
                    ab.add_quad(bp(bx0, bz - 0.16, bd), bp(bx1, bz - 0.16, bd), bp(bx1, bz, bd), bp(bx0, bz, bd), [(0,0),(1,0),(1,1),(0,1)], MAT_BALCONY)
                    # Balcony parapet panel (front outer, front inner, 2 outer side walls) + anthracite cap rail
                    par_mat = MAT_BALCONY if (b_idx % 2 == 0) else MAT_SPANDREL
                    ab.add_quad(bp(bx0 + 0.04, bz, bd - 0.02), bp(bx1 - 0.04, bz, bd - 0.02),
                                bp(bx1 - 0.04, bz + 0.90, bd - 0.02), bp(bx0 + 0.04, bz + 0.90, bd - 0.02), [(0,0),(1,0),(1,1),(0,1)], par_mat)
                    ab.add_quad(bp(bx1 - 0.04, bz, bd - 0.07), bp(bx0 + 0.04, bz, bd - 0.07),
                                bp(bx0 + 0.04, bz + 0.90, bd - 0.07), bp(bx1 - 0.04, bz + 0.90, bd - 0.07), [(0,0),(1,0),(1,1),(0,1)], par_mat)
                    ab.add_quad(bp(bx0 + 0.04, bz, 0.0), bp(bx0 + 0.04, bz, bd),
                                bp(bx0 + 0.04, bz + 0.90, bd), bp(bx0 + 0.04, bz + 0.90, 0.0), [(0,0),(1,0),(1,1),(0,1)], par_mat)
                    ab.add_quad(bp(bx1 - 0.04, bz, bd), bp(bx1 - 0.04, bz, 0.0),
                                bp(bx1 - 0.04, bz + 0.90, 0.0), bp(bx1 - 0.04, bz + 0.90, bd), [(0,0),(1,0),(1,1),(0,1)], par_mat)
                    ab.add_quad(bp(bx0, bz + 0.94, bd + 0.02), bp(bx1, bz + 0.94, bd + 0.02),
                                bp(bx1, bz + 0.94, bd - 0.09), bp(bx0, bz + 0.94, bd - 0.09), [(0,0),(1,0),(1,1),(0,1)], MAT_ANTHRACITE)

    # 4. ROOF ARCHITECTURE (Pitched Clay/Slate Gable/Hip + Dormers + Chimneys + Gutters OR Flat Attika Roof!)
    if is_flat:
        # Raised Attika parapet walls (0.55 m tall) + galvanized metal coping cap
        par_h = 0.55
        par_t = 0.34
        ab.add_local_box(origin, e_u, e_v, -hl - 0.04, hl + 0.04, -hw - 0.04, -hw + par_t, H_eave, H_eave + par_h, wall_mat, uv_scale=3.0, top_mat=MAT_GALV)
        ab.add_local_box(origin, e_u, e_v, -hl - 0.04, hl + 0.04,  hw - par_t,  hw + 0.04, H_eave, H_eave + par_h, wall_mat, uv_scale=3.0, top_mat=MAT_GALV)
        ab.add_local_box(origin, e_u, e_v, -hl - 0.04, -hl + par_t, -hw + par_t, hw - par_t, H_eave, H_eave + par_h, wall_mat, uv_scale=3.0, top_mat=MAT_GALV)
        ab.add_local_box(origin, e_u, e_v,  hl - par_t,  hl + 0.04, -hw + par_t, hw - par_t, H_eave, H_eave + par_h, wall_mat, uv_scale=3.0, top_mat=MAT_GALV)
        # Rooftop mechanical penthouse / elevator bulkhead + HVAC boxes
        ph_l, ph_w = min(4.2, L * 0.22), min(3.2, W * 0.28)
        ab.add_local_box(origin, e_u, e_v, -ph_l * 0.5, ph_l * 0.5, -ph_w * 0.5, ph_w * 0.5,
                         H_eave, H_eave + 1.85, MAT_CONCRETE, uv_scale=2.4, top_mat=MAT_ANTHRACITE)
        ab.add_local_box(origin, e_u, e_v, ph_l * 0.5 + 0.8, ph_l * 0.5 + 2.4, -0.8, 0.8,
                         H_eave, H_eave + 1.05, MAT_GALV, uv_scale=1.5)
    else:
        # Authentic North-Hesse pitched gable/hipped roof (clay or slate) with real overhanging eaves!
        rh = max(2.2, min(5.4, ridge_h if ridge_h >= 1.5 else W * 0.34))
        ov_eave = 0.46
        ov_verge = 0.34
        is_hipped = (L > W * 1.45 and (b_idx % 3 == 1))
        hip_in = min(W * 0.38, L * 0.22) if is_hipped else 0.0

        def RP(u, v, z):
            return origin + e_u * u + e_v * v + Vector((0.0, 0.0, z))

        slope_len = math.hypot(hw + ov_eave, rh)
        u_rep = (L + 2 * ov_verge) / 2.2
        v_rep = slope_len / 2.2
        z_ov = H_eave - ov_eave * (rh / max(hw, 1.0))

        u_r0 = -hl + hip_in if is_hipped else -(hl + ov_verge)
        u_r1 =  hl - hip_in if is_hipped else  (hl + ov_verge)
        u_e0 = -(hl + ov_verge)
        u_e1 =  (hl + ov_verge)
        v_e0 = -(hw + ov_eave)
        v_e1 =  (hw + ov_eave)

        # Two main pitched roof slopes (+e_v slope & -e_v slope)
        ab.add_quad(RP(u_e0, v_e0, z_ov), RP(u_e1, v_e0, z_ov), RP(u_r1, 0.0, H_eave + rh), RP(u_r0, 0.0, H_eave + rh),
                    [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], roof_mat)
        ab.add_quad(RP(u_e1, v_e1, z_ov), RP(u_e0, v_e1, z_ov), RP(u_r0, 0.0, H_eave + rh), RP(u_r1, 0.0, H_eave + rh),
                    [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], roof_mat)
        # Roof underside soffits so looking up from street shows crisp dark eaves (never hollow!)
        ab.add_quad(RP(u_e1, v_e0, z_ov - 0.10), RP(u_e0, v_e0, z_ov - 0.10), RP(u_e0, -hw, z_ov - 0.10), RP(u_e1, -hw, z_ov - 0.10),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
        ab.add_quad(RP(u_e0, v_e1, z_ov - 0.10), RP(u_e1, v_e1, z_ov - 0.10), RP(u_e1, hw, z_ov - 0.10), RP(u_e0, hw, z_ov - 0.10),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
        # Eave fascia strips
        ab.add_quad(RP(u_e0, v_e0, z_ov - 0.14), RP(u_e1, v_e0, z_ov - 0.14), RP(u_e1, v_e0, z_ov + 0.04), RP(u_e0, v_e0, z_ov + 0.04),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
        ab.add_quad(RP(u_e1, v_e1, z_ov - 0.14), RP(u_e0, v_e1, z_ov - 0.14), RP(u_e0, v_e1, z_ov + 0.04), RP(u_e1, v_e1, z_ov + 0.04),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE)
        # Ridge cap beam
        ab.add_local_box(origin, e_u, e_v, u_r0, u_r1, -0.14, 0.14, H_eave + rh - 0.06, H_eave + rh + 0.12, MAT_ANTHRACITE, uv_scale=1.5)

        if is_hipped:
            # Two hipped triangular end slopes
            ab.add_tri(RP(u_e0, v_e1, z_ov), RP(u_e0, v_e0, z_ov), RP(u_r0, 0.0, H_eave + rh),
                       [(0, 0), (W / 2.2, 0), (W / 4.4, v_rep)], roof_mat)
            ab.add_tri(RP(u_e1, v_e0, z_ov), RP(u_e1, v_e1, z_ov), RP(u_r1, 0.0, H_eave + rh),
                       [(0, 0), (W / 2.2, 0), (W / 4.4, v_rep)], roof_mat)
        else:
            # Solid gable wall triangles at -hl and +hl
            ab.add_tri(RP(-hl, hw, H_eave), RP(-hl, -hw, H_eave), RP(-hl, 0.0, H_eave + rh),
                       [(0, 0), (W / 3.2, 0), (W / 6.4, rh / 3.2)], wall_mat)
            ab.add_tri(RP(hl, -hw, H_eave), RP(hl, hw, H_eave), RP(hl, 0.0, H_eave + rh),
                       [(0, 0), (W / 3.2, 0), (W / 6.4, rh / 3.2)], wall_mat)
            # Gable attic window on wider gables
            if W >= 7.5 and rh >= 2.6:
                for g_sign, g_u, g_n in [(-1, -e_v, -e_u), (1, e_v, e_u)]:
                    g_org = origin + e_u * (g_sign * hl) + e_v * (-g_sign * hw)
                    ab.add_compact_tha7_window(
                        origin=g_org, u_dir=g_u,
                        x0=hw - 0.55, x1=hw + 0.55,
                        z0=H_eave + 0.45, z1=H_eave + min(1.55, rh - 0.85),
                        win_mat=MAT_THA7_WIN, reveal_mat=MAT_WHITE_TRIM, sill_mat=MAT_GALV,
                        seed=seed + g_sign * 5, floor_idx=n_floors, col_idx=0,
                        kind="residential", proud=0.065, has_sill=True,
                    )

        # Galvanized zinc rain gutters (Dachrinnen) + corner downspouts (Fallrohre)
        for v_g in (v_e0 - 0.06, v_e1 + 0.06):
            ab.add_prism_cyl(RP(u_e0, v_g, z_ov - 0.12), RP(u_e1, v_g, z_ov - 0.12), 0.065, 4, MAT_GALV)
        for u_ds in (-hl + 0.25, hl - 0.25):
            for v_ds_s in (-1, 1):
                p_top = RP(u_ds, v_ds_s * (hw + 0.08), H_eave - 0.10)
                p_bot = RP(u_ds, v_ds_s * (hw + 0.08), z_plinth_top)
                ab.add_prism_cyl(p_top, p_bot, 0.052, 4, MAT_GALV)

        # Pitched Roof Dormers (Gauben) with recessed THA-7 windows!
        if L >= 11.5 and rh >= 2.6:
            n_dorm = max(2, min(4, int(L // 7.5)))
            d_span = max(2.0, (L - 2.0 * hip_in) - 4.2)
            for di in range(n_dorm):
                du = (-0.5 * d_span + di * d_span / max(1, n_dorm - 1)) if n_dorm > 1 else 0.0
                for d_side in (-1, 1):
                    # Dormer face sits at v = d_side * (hw * 0.58)
                    dv_front = d_side * (hw * 0.62)
                    dv_back = d_side * (hw * 0.16)
                    dw = 1.65
                    z_d0 = H_eave + rh * (1.0 - abs(dv_front) / max(hw, 1.0)) - 0.08
                    z_d1 = min(H_eave + rh - 0.35, z_d0 + 1.48)
                    if (z_d1 - z_d0) < 0.95:
                        continue
                    v_min_d = min(dv_front, dv_back)
                    v_max_d = max(dv_front, dv_back)
                    ab.add_local_box(origin, e_u, e_v, du - dw * 0.5, du + dw * 0.5, v_min_d, v_max_d,
                                     z_d0, z_d1, MAT_ANTHRACITE, uv_scale=2.0, top_mat=MAT_ANTHRACITE)
                    # Mini pitched dormer cap
                    ab.add_local_box(origin, e_u, e_v, du - dw * 0.58, du + dw * 0.58, v_min_d - 0.10, v_max_d + 0.10,
                                     z_d1, z_d1 + 0.14, roof_mat, uv_scale=2.0)
                    # THA-7 window on dormer front
                    d_u = -e_u if d_side > 0 else e_u
                    d_org = origin + e_u * (du + (dw * 0.5 if d_side > 0 else -dw * 0.5)) + e_v * dv_front
                    ab.add_compact_tha7_window(
                        origin=d_org, u_dir=d_u,
                        x0=0.20, x1=dw - 0.20,
                        z0=z_d0 + 0.16, z1=z_d1 - 0.14,
                        win_mat=MAT_THA7_WIN, reveal_mat=MAT_WHITE_TRIM, sill_mat=MAT_GALV,
                        seed=seed + di * 19 + d_side * 7, floor_idx=n_floors, col_idx=di,
                        kind="residential", proud=0.06, has_sill=True, full_jambs=False,
                    )

        # Brick Chimney(s) (Schornstein) with concrete cap
        n_chim = 2 if L >= 22.0 else 1
        for ci in range(n_chim):
            cu = (-L * 0.22 + ci * L * 0.44) if n_chim == 2 else (L * 0.18)
            cv = 0.65 if (ci % 2 == 0) else -0.65
            z_ch0 = H_eave + rh * 0.55
            z_ch1 = H_eave + rh + 0.85
            ab.add_local_box(origin, e_u, e_v, cu - 0.36, cu + 0.36, cv - 0.32, cv + 0.32,
                             z_ch0, z_ch1, MAT_KLINKER, uv_scale=1.6)
            ab.add_local_box(origin, e_u, e_v, cu - 0.42, cu + 0.42, cv - 0.38, cv + 0.38,
                             z_ch1, z_ch1 + 0.10, MAT_CONCRETE, uv_scale=1.5)


# ==============================================================================
# BUILDER 2: GERMAN MULTI-BAY GARAGE ROW (PROPERLY FACING, GarageDoorSteelDE!)
# ==============================================================================
def build_garage_row(ab, sampler, g, g_idx, min_floor_y=None):
    """
    Authentic German brick/plaster multi-bay garage row (Garagenhof).
    - Uses opaque matte GarageDoorSteelDE (strictly ZERO night emission).
    - Door face strictly aligned to g['door_side'] (verified facing clear courtyard aisle!).
    - Includes -1.2 m concrete foundation skirt, white steel door surrounds, monopitch fascia roof & zinc gutter.
    """
    cx, cz = g["cx"], g["cz"]
    L, W = float(g["len"]), float(g["wid"])
    yaw = float(g["yaw"])
    door_side = int(g.get("door_side", 1))
    n_bays = int(g.get("n_bays", max(2, min(10, int(round(L / 3.15))))))

    e_u, e_v = footprint_basis(sampler, cx, cz, yaw)
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5

    corner_ys = [sampler.hgt_at(cx + su * ca - sv * sa, cz + su * sa + sv * ca)
                 for su, sv in [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]]
    y_min = min(corner_ys)
    y_gf = max(sampler.hgt_at(cx, cz), 0.5 * (y_min + max(corner_ys)))
    if min_floor_y is not None:
        y_gf = max(y_gf, float(min_floor_y))
    origin = world_to_bl(sampler, cx, cz, y_gf)
    z_skirt = (y_min - y_gf) - 1.35

    # Remember: world +v_w maps to Blender -e_v! So door outward normal in Blender is (-door_side * e_v).
    door_v_sign = -door_side  # +1 -> +e_v face has garage doors; -1 -> -e_v face has garage doors
    wall_mat = MAT_KLINKER if (g_idx % 2 == 0) else MAT_STUCCO_CREAM
    H_front = 2.68
    H_back = 2.46

    # Foundation skirt + concrete floor slab
    ab.add_local_box(origin, e_u, e_v, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05,
                     z_skirt, 0.08, MAT_CONCRETE, uv_scale=2.0)

    # Main masonry garage body (sloped monopitch roof: high on door side, low on back side!)
    def GP(u, v, z):
        return origin + e_u * u + e_v * v + Vector((0.0, 0.0, z))

    z_pos_v = H_front if door_v_sign > 0 else H_back
    z_neg_v = H_back  if door_v_sign > 0 else H_front
    us, vs = L / 2.2, W / 2.2

    # 4 masonry walls
    ab.add_quad(GP(-hl, -hw, 0.08), GP( hl, -hw, 0.08), GP( hl, -hw, z_neg_v), GP(-hl, -hw, z_neg_v), [(0,0),(us,0),(us,1.2),(0,1.2)], wall_mat)
    ab.add_quad(GP( hl,  hw, 0.08), GP(-hl,  hw, 0.08), GP(-hl,  hw, z_pos_v), GP( hl,  hw, z_pos_v), [(0,0),(us,0),(us,1.2),(0,1.2)], wall_mat)
    ab.add_quad(GP(-hl,  hw, 0.08), GP(-hl, -hw, 0.08), GP(-hl, -hw, z_neg_v), GP(-hl,  hw, z_pos_v), [(0,0),(vs,0),(vs,1.2),(0,1.2)], wall_mat)
    ab.add_quad(GP( hl, -hw, 0.08), GP( hl,  hw, 0.08), GP( hl,  hw, z_pos_v), GP( hl, -hw, z_neg_v), [(0,0),(vs,0),(vs,1.2),(0,1.2)], wall_mat)

    # Sloped roof deck + anthracite roof fascia surround + rear zinc gutter
    ab.add_quad(GP(-hl - 0.12, -hw - 0.12, z_neg_v + 0.02), GP(hl + 0.12, -hw - 0.12, z_neg_v + 0.02),
                GP(hl + 0.12,  hw + 0.12, z_pos_v + 0.02), GP(-hl - 0.12, hw + 0.12, z_pos_v + 0.02),
                [(0, 0), (4, 0), (4, 2), (0, 2)], MAT_ROOF_FLAT)
    ab.add_local_box(origin, e_u, e_v, -hl - 0.14, hl + 0.14,
                     door_v_sign * (hw - 0.06), door_v_sign * (hw + 0.18),
                     H_front - 0.14, H_front + 0.10, MAT_ANTHRACITE, uv_scale=1.5)
    # Rear gutter on low back edge
    v_back = -door_v_sign * (hw + 0.12)
    ab.add_prism_cyl(GP(-hl - 0.08, v_back, H_back - 0.04), GP(hl + 0.08, v_back, H_back - 0.04), 0.055, 6, MAT_GALV)

    # Garage bay doors (GarageDoorSteelDE!) strictly on the verified door_v_sign face!
    u_dir = -e_u if door_v_sign > 0 else e_u
    n_out =  e_v if door_v_sign > 0 else -e_v
    w_org = origin + e_u * (hl if door_v_sign > 0 else -hl) + e_v * (door_v_sign * hw)

    def DP(x, z, d_out=0.0):
        return w_org + u_dir * x + Vector((0.0, 0.0, z)) + n_out * d_out

    bay_w = L / n_bays
    for bi in range(n_bays):
        bx0 = bi * bay_w + 0.24
        bx1 = (bi + 1) * bay_w - 0.24
        if (bx1 - bx0) < 1.6:
            continue
        # Crisp white painted steel frame surround (proud +5 cm)
        for fx0, fx1, fz0, fz1 in [
            (bx0 - 0.07, bx1 + 0.07, 2.16, 2.25),
            (bx0 - 0.07, bx0, 0.08, 2.16),
            (bx1, bx1 + 0.07, 0.08, 2.16),
        ]:
            ab.add_quad(DP(fx0, fz0, 0.05), DP(fx1, fz0, 0.05), DP(fx1, fz1, 0.05), DP(fx0, fz1, 0.05),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_WHITE_TRIM)
        # Opaque ribbed painted-steel sectional garage door leaf (GarageDoorSteelDE, ZERO glow!)
        ab.add_quad(DP(bx0, 0.08, 0.025), DP(bx1, 0.08, 0.025), DP(bx1, 2.16, 0.025), DP(bx0, 2.16, 0.025),
                    [(0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98)], MAT_GARAGE_DOOR)


# ==============================================================================
# BUILDER 3: VERIFIED REAL INNER COURTYARD (INNENHOF)
#   - Paved parking lot + white stall lines + 3D concrete wheel stops
#   - Properly facing courtyard garage row (GarageDoorSteelDE)
#   - Interlocking concrete-paver walkways + trimmed privet border hedges
#   - Courtyard benches, galvanized bike hoops, waste-bin enclosure (0 baked trees!)
# ==============================================================================
def build_innenhof_courtyard(ab, sampler, cc, c_idx):
    cx, cz = cc["cx"], cc["cz"]
    L, W = float(cc["len"]), float(cc["wid"])
    yaw = float(cc["yaw"])
    bldg_side = int(cc.get("bldg_side", 1))  # world side toward host apartment building

    e_u, e_v = footprint_basis(sampler, cx, cz, yaw)
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5

    # Fit a smooth plane z(u, v) to the 4 terrain corners AND lift above any interior convex terrain mound
    # so ZERO grass/terrain can ever poke through the paved courtyard asphalt or parking stalls!
    def corner_z(su, sv):
        wx = cx + su * ca - sv * sa
        wz = cz + su * sa + sv * ca
        return sampler.hgt_at(wx, wz) - sampler.anc_y

    z_mm = corner_z(-hl, -hw)
    z_pm = corner_z( hl, -hw)
    z_pp = corner_z( hl,  hw)
    z_mp = corner_z(-hl,  hw)
    # Plane in Blender local (u, v): z = z0 + gu*u + gv*v (world +sv maps to -v_bl)
    z0_raw = 0.25 * (z_mm + z_pm + z_pp + z_mp)
    gu = 0.5 * ((z_pm - z_mm) + (z_pp - z_mp)) / max(L, 1.0)
    gv = -0.5 * ((z_mp - z_mm) + (z_pp - z_pm)) / max(W, 1.0)

    # Dense 9x7 interior terrain clearance scan (prevents convex hill humps poking through asphalt!)
    max_excess = 0.0
    for ku in range(9):
        u_s = -hl + (2.0 * hl) * (ku / 8.0)
        for kv in range(7):
            v_s = -hw + (2.0 * hw) * (kv / 6.0)
            sv_w = -v_s
            wx = cx + u_s * ca - sv_w * sa
            wz = cz + u_s * sa + sv_w * ca
            h_loc = max(sampler.hgt_at(wx, wz), sampler.surface_y(wx, wz)) - sampler.anc_y
            z_plane = z0_raw + gu * u_s + gv * v_s
            if h_loc - z_plane > max_excess:
                max_excess = h_loc - z_plane
    z0 = z0_raw + max(0.05, max_excess + 0.12)
    anc_org = Vector((cx - sampler.anc_wx, -(cz - sampler.anc_wz), 0.0))

    def CP(u, v, dz=0.06):
        z = z0 + gu * u + gv * v + dz
        return anc_org + e_u * u + e_v * v + Vector((0.0, 0.0, z))

    def add_terrain_quad(u0, u1, v0, v1, dz, mat_idx, uv_scale=4.0, skirt_dz=None):
        u0, u1 = (u0, u1) if u0 <= u1 else (u1, u0)
        v0, v1 = (v0, v1) if v0 <= v1 else (v1, v0)
        du, dv = abs(u1 - u0) / uv_scale, abs(v1 - v0) / uv_scale
        p00, p10, p11, p01 = CP(u0, v0, dz), CP(u1, v0, dz), CP(u1, v1, dz), CP(u0, v1, dz)
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_idx)
        if skirt_dz is not None:
            q00, q10, q11, q01 = CP(u0, v0, skirt_dz), CP(u1, v0, skirt_dz), CP(u1, v1, skirt_dz), CP(u0, v1, skirt_dz)
            ab.add_quad(q00, q10, p10, p00, [(0,0),(du,0),(du,0.2),(0,0.2)], MAT_CONCRETE)
            ab.add_quad(q10, q11, p11, p10, [(0,0),(dv,0),(dv,0.2),(0,0.2)], MAT_CONCRETE)
            ab.add_quad(q11, q01, p01, p11, [(0,0),(du,0),(du,0.2),(0,0.2)], MAT_CONCRETE)
            ab.add_quad(q01, q00, p00, p01, [(0,0),(dv,0),(dv,0.2),(0,0.2)], MAT_CONCRETE)

    def add_terrain_box(u0, u1, v0, v1, h_bot, h_top, mat_idx, uv_scale=2.0):
        u0, u1 = (u0, u1) if u0 <= u1 else (u1, u0)
        v0, v1 = (v0, v1) if v0 <= v1 else (v1, v0)
        h_bot, h_top = (h_bot, h_top) if h_bot <= h_top else (h_top, h_bot)
        du, dv, dh = abs(u1 - u0) / uv_scale, abs(v1 - v0) / uv_scale, abs(h_top - h_bot) / uv_scale
        p000, p100, p110, p010 = CP(u0, v0, h_bot), CP(u1, v0, h_bot), CP(u1, v1, h_bot), CP(u0, v1, h_bot)
        p001, p101, p111, p011 = CP(u0, v0, h_top), CP(u1, v0, h_top), CP(u1, v1, h_top), CP(u0, v1, h_top)
        ab.add_quad(p000, p100, p101, p001, [(0,0),(du,0),(du,dh),(0,dh)], mat_idx)
        ab.add_quad(p110, p010, p011, p111, [(0,0),(du,0),(du,dh),(0,dh)], mat_idx)
        ab.add_quad(p010, p000, p001, p011, [(0,0),(dv,0),(dv,dh),(0,dh)], mat_idx)
        ab.add_quad(p100, p110, p111, p101, [(0,0),(dv,0),(dv,dh),(0,dh)], mat_idx)
        ab.add_quad(p001, p101, p111, p011, [(0,0),(du,0),(du,dv),(0,dv)], mat_idx)

    # 1. Courtyard asphalt driving & parking surface (+0.07 m above lifted plane, -0.95 m granite kerb skirt)
    add_terrain_quad(-hl, hl, -hw, hw, 0.07, MAT_ASPHALT, uv_scale=4.5, skirt_dz=-0.95)

    # 2. Raised granite kerb border along courtyard perimeter (sealed deep into slope!)
    add_terrain_box(-hl - 0.14, hl + 0.14, -hw - 0.14, -hw + 0.06, -0.85, 0.16, MAT_CONCRETE, uv_scale=2.0)
    add_terrain_box(-hl - 0.14, hl + 0.14,  hw - 0.06,  hw + 0.14, -0.85, 0.16, MAT_CONCRETE, uv_scale=2.0)

    # Blender v-direction toward host apartment building: remember world +bldg_side maps to Blender -bldg_side * e_v!
    bldg_v = -bldg_side  # +1 -> +e_v edge faces host apartment building; -1 -> -e_v edge faces host building
    gar_v = -bldg_v      # opposite edge holds the courtyard garage row!

    # 3. Interlocking concrete paver pedestrian walkway (1.9 m wide along building side of courtyard!)
    walk_w = 1.95
    if bldg_v > 0:
        wv0, wv1 = hw - walk_w, hw - 0.06
        stall_v1 = wv0 - 0.35
        stall_v0 = stall_v1 - 4.75
    else:
        wv0, wv1 = -hw + 0.06, -hw + walk_w
        stall_v0 = wv1 + 0.35
        stall_v1 = stall_v0 + 4.75

    add_terrain_quad(-hl + 0.12, hl - 0.12, wv0, wv1, 0.11, MAT_PAVERS, uv_scale=2.2, skirt_dz=0.05)

    # 4. Paved parking bay row with crisp white stall markings & 3D precast wheel stops (Radstopper)!
    stall_w = 2.55
    usable_l = L - 2.6
    n_stalls = max(3, min(10, int(usable_l // stall_w)))
    u_start = -0.5 * (n_stalls * stall_w)
    for si in range(n_stalls + 1):
        su = u_start + si * stall_w
        # Crisp painted white stall stripe (+2 cm above asphalt -> zero z-fighting!)
        add_terrain_quad(su - 0.06, su + 0.06, stall_v0, stall_v1, 0.095, MAT_PAINT_WHITE, uv_scale=1.0)
    # Front/back stall header stripe
    head_v = stall_v1 if bldg_v > 0 else stall_v0
    add_terrain_quad(u_start - 0.06, u_start + n_stalls * stall_w + 0.06,
                     head_v - 0.06, head_v + 0.06, 0.095, MAT_PAINT_WHITE, uv_scale=1.0)
    # 3D concrete wheel stops inside each stall (0.65 m from curb end!)
    ws_v = (stall_v1 - 0.65) if bldg_v > 0 else (stall_v0 + 0.65)
    for si in range(n_stalls):
        scu = u_start + (si + 0.5) * stall_w
        add_terrain_box(scu - 0.85, scu + 0.85, ws_v - 0.08, ws_v + 0.08, 0.06, 0.19, MAT_BALCONY, uv_scale=1.0)

    # 5. Trimmed low German courtyard privet hedges (Ligusterhecke, 0.95 m tall — ZERO baked trees!)
    # Placed neatly on the two ends (-hl and +hl) flanking the parking row & pedestrian walkway
    hedge_h = 0.96
    for end_s in (-1, 1):
        hu0 = (end_s * (hl - 0.92)) if end_s > 0 else (-hl + 0.18)
        hu1 = (hl - 0.18) if end_s > 0 else (-hl + 0.92)
        add_terrain_box(hu0, hu1, min(stall_v0, stall_v1) + 0.25, max(stall_v0, stall_v1) - 0.25,
                        0.06, hedge_h, MAT_HEDGE, uv_scale=1.2)
    # Low hedge strip separating pedestrian walkway from parking bay heads (with center pedestrian gap!)
    sep_v = (wv0 - 0.18) if bldg_v > 0 else (wv1 + 0.18)
    for hseg in [(-hl + 1.4, -1.8), (1.8, hl - 1.4)]:
        if (hseg[1] - hseg[0]) >= 2.2:
            add_terrain_box(hseg[0], hseg[1], sep_v - 0.28, sep_v + 0.28, 0.06, 0.78, MAT_HEDGE, uv_scale=1.2)

    # 6. Authentic German courtyard micro-furniture along walkway (timber bench, bike hoops, waste enclosure)
    walk_vc = 0.5 * (wv0 + wv1)
    # Timber-slat courtyard bench
    add_terrain_box(-1.05, 1.05, walk_vc - 0.24, walk_vc + 0.24, 0.48, 0.56, MAT_TIMBER, uv_scale=1.0)
    add_terrain_box(-0.92, -0.78, walk_vc - 0.20, walk_vc + 0.20, 0.10, 0.48, MAT_ANTHRACITE, uv_scale=1.0)
    add_terrain_box( 0.78,  0.92, walk_vc - 0.20, walk_vc + 0.20, 0.10, 0.48, MAT_ANTHRACITE, uv_scale=1.0)
    # 3 Galvanized steel bicycle parking hoops (Fahrradbuegel)
    for bk in range(3):
        bu = 3.2 + bk * 0.95
        if bu < hl - 1.5:
            add_terrain_box(bu - 0.04, bu + 0.04, walk_vc - 0.34, walk_vc + 0.34, 0.72, 0.79, MAT_GALV, uv_scale=1.0)
            add_terrain_box(bu - 0.04, bu + 0.04, walk_vc - 0.34, walk_vc - 0.27, 0.10, 0.74, MAT_GALV, uv_scale=1.0)
            add_terrain_box(bu - 0.04, bu + 0.04, walk_vc + 0.27, walk_vc + 0.34, 0.10, 0.74, MAT_GALV, uv_scale=1.0)
    # Enclosed courtyard waste-bin shelter (Muellbox) on opposite walkway end
    if hl >= 8.5:
        add_terrain_box(-hl + 1.5, -hl + 3.9, walk_vc - 0.48, walk_vc + 0.48, 0.10, 1.38, MAT_CONCRETE, uv_scale=1.5)
        add_terrain_box(-hl + 1.45, -hl + 3.95, walk_vc - 0.52, walk_vc + 0.52, 1.38, 1.48, MAT_ANTHRACITE, uv_scale=1.5)

    # 7. Courtyard Multi-Bay Garage Row (seated flush with lifted courtyard apron, facing INWARD!)
    if "courtyard_garage" in cc:
        cg = cc["courtyard_garage"]
        # Compute courtyard apron world Y right at the garage center so doors sit flush above asphalt!
        g_sv_bl = -(-bldg_side * (hw - cg["wid"] * 0.5 - 0.4))
        gar_apron_y = sampler.anc_y + z0 + gv * g_sv_bl + 0.03
        build_garage_row(ab, sampler, cg, c_idx + 100, min_floor_y=gar_apron_y)


# ==============================================================================
# BUILD A FULL SECTOR GLB
# ==============================================================================
def build_sector(sec_idx, plan):
    sec = plan["sectors"][sec_idx]
    sid = sec["id"]
    anc_wx, anc_wz = float(sec["anchor"][0]), float(sec["anchor"][1])
    roi = sec["roi"]
    tiles = [tuple(t) for t in sec["tiles"]]

    print(f"\n=== Building Sector {sec_idx+1}: {sid} ({sec['title']}) ===")
    sampler = FSBSurfaceSampler(tiles, anc_wx, anc_wz, roi=(roi[0] - 40, roi[1] + 40, roi[2] - 40, roi[3] + 40))

    clear_scene()
    mats = create_material_palette()
    ab = SeamMeshBuilder()

    # Build all residential & mixed-use buildings
    for bi, b in enumerate(sec["buildings"]):
        build_north_hesse_building(ab, sampler, b, bi, sector_seed=100 + sec_idx * 17)

    # Build all cadastral HVBG garage rows
    for gi, g in enumerate(sec["cadastral_garages"]):
        build_garage_row(ab, sampler, g, gi)

    # Build all verified real Innenhof courtyards (paved lots, stalls, wheel stops, courtyard garages, walkways, hedges)
    for ci, cc in enumerate(sec["courtyards"]):
        build_innenhof_courtyard(ab, sampler, cc, ci)

    obj = ab.to_object(sid, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  Mesh built: {n_verts:,} verts, {n_polys:,} polys, {len(mats)} materials")

    # Export raw GLB (no Draco, Y-up, materials included!)
    raw_glb = os.path.join(EXPORTS_DIR, f"{sid}_raw.glb")
    final_glb = os.path.join(EXPORTS_DIR, sec["glb"])

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )

    # Compact & strictly validate (<= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2!)
    orig_b, final_b = compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.45, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=82
    )
    # Remove raw temp GLB to keep workspace clean
    if os.path.exists(raw_glb):
        os.remove(raw_glb)

    print(f"  Exported & validated: {final_glb}  ({orig_b/1048576:.2f} MiB -> {final_b/1048576:.2f} MiB)")
    return {
        "id": sid,
        "glb": final_glb,
        "bytes": final_b,
        "mib": round(final_b / 1048576.0, 3),
        "verts": n_verts,
        "polys": n_polys,
        "buildings": len(sec["buildings"]),
        "cadastral_garages": len(sec["cadastral_garages"]),
        "courtyards": len(sec["courtyards"]),
        "courtyard_garages": sum(1 for c in sec["courtyards"] if "courtyard_garage" in c),
        "masks": len(sec["masks"]),
    }


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--sector", type=int, default=-1, help="Sector index 0..4, or -1 for all")
    args = parser.parse_args(argv)

    generate_all_textures()
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)

    indices = list(range(len(plan["sectors"]))) if args.sector < 0 else [args.sector]
    results = []
    for idx in indices:
        results.append(build_sector(idx, plan))

    print("\n=== BUILD SUMMARY ===")
    for r in results:
        print(f"  {r['id']:38s}  {r['mib']:5.2f} MiB  verts={r['verts']:6d}  polys={r['polys']:6d}  "
              f"bldgs={r['buildings']}  garages={r['cadastral_garages']+r['courtyard_garages']}  courtyards={r['courtyards']}")


if __name__ == "__main__":
    main()
