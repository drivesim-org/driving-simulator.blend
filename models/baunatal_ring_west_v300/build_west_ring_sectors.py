#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal West Ring & Courtyards Builder v3.0.0 (Grossenritte & Hertingshausen).

Builds 5 dense, photorealistic, zero-conflict 3.0.0 sector GLBs from extracted
real FSB footprints and inner courtyards (west_ring_data.json):
  1. baunatal_grossenritte_bahnhofstrasse_hoefe.glb
  2. baunatal_grossenritte_kasseler_niedensteiner.glb
  3. baunatal_grossenritte_tram_west_elgershaeuser.glb
  4. baunatal_hertingshausen_grossenritter_south.glb
  5. baunatal_hertingshausen_north_courtyards.glb

Architectural & Technical Guarantees:
  - Authentic North Hessian architecture matching exact FSB/OSM footprints & heights:
    warm stucco tints, North Hessian klinker brick, true-3D proud oak Fachwerk framing,
    retail shopfront plinths with German signage & awnings, residential apartment blocks
    with balconies & opaque SpandrelPanelDE stairwell shafts, pitched clay/slate roofs
    with overhanging eaves, soffits, galvanized gutters, dormers & brick chimneys.
  - Deep -1.8 m foundation plinth skirts below lowest footprint corner (0 floating!).
  - Mandatory THA-7 Window Kit (THA7WindowAtlasDE glass-only night glow, opaque dark
    SpandrelPanelDE lower panels, opaque matte GarageDoorSteelDE garage doors).
  - Rich authentic Inner Courtyards (Innenhoefe): properly oriented garage rows,
    terrain-conforming paved parking bays with stall stripes, wheel stops & granite curbs,
    footpaths, low trimmed hedges, timber fences, garden sheds & waste-bin enclosures
    (0% live road covering, 0 baked 3D trees!).
  - Every exported GLB compacted & validated: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_ring_west_v300/build_west_ring_sectors.py
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "west_ring_data.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
BAUNATAL_V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
for _p in (SHARED_DIR, BAUNATAL_V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
from gen_west_ring_textures import SHOP_SIGN_UVS

SHOP_KEYS = list(SHOP_SIGN_UVS.keys())
UP = Vector((0.0, 0.0, 1.0))


# ==============================================================================
# LEAN, EXACT WINDING ARCH BUILDER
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
        f = self.bm.faces.new((v0, v1, v2, v3))
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        v0 = self.bm.verts.new(p0)
        v1 = self.bm.verts.new(p1)
        v2 = self.bm.verts.new(p2)
        f = self.bm.faces.new((v0, v1, v2))
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False):
        """
        Oriented box in frame (u, n, UP) where n = u x UP.
        All 6 faces have strictly outward CCW normals.
        """
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        # Front (+n)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        # Back (-n)
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        # Right (+u)
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        # Left (-u)
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)], mat_idx,
        )
        if not skip_top:
            # Top (+UP): (+u) x (-n) = +UP
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )
        if not skip_bottom:
            # Bottom (-UP): (+u) x (+n) = -UP
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)], mat_idx,
            )

    def to_object(self, name, materials):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ==============================================================================
# SHARED MATERIAL PALETTE (0.0 EMISSIVE EVERYWHERE; EXACT NAMES FOR C++ NIGHT SHADER!)
# ==============================================================================
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid_mat(name, rgb, roughness=0.72, metallic=0.0, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _make_img_mat(name, img_filename, roughness=0.82, metallic=0.0, spec=0.25, tint=None, img_name_override=None):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    p = os.path.join(TEX_DIR, img_filename)
    if not os.path.exists(p):
        raise FileNotFoundError(f"Missing texture: {p}")
    tex = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
    if img_name_override:
        img.name = img_name_override
    if not img.packed_file:
        img.pack()
    tex.image = img

    if tint is not None:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        links.new(tex.outputs["Color"], mix.inputs[6])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def create_west_ring_materials():
    """Creates the shared DriveSim 3.0.0 Hessian material palette and returns (mats_list, M_dict)."""
    mats = []
    M = {}

    def add(key, mat):
        M[key] = len(mats)
        mats.append(mat)

    # Mandatory THA-7 Window Kit + Opaque Spandrel + Opaque Matte Garage Door!
    add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.24, spec=0.62))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10))
    add("GARAGE_DOOR", _make_img_mat("GarageDoorSteelDE", "west_garage_door_steel.jpg", roughness=0.50, metallic=0.14, spec=0.38))
    add("ENT_DOOR", _make_img_mat("EntranceDoorWoodDE", "west_entrance_door.jpg", roughness=0.46, metallic=0.05, spec=0.38))

    # Hessian Stucco Variants in true Blender linear RGB (rich warm Hessian tones; all share single west_stucco_base.jpg!)
    add("STUCCO_CREAM", _make_img_mat("HessianStuccoCream", "west_stucco_base.jpg", roughness=0.90, spec=0.16, tint=(0.78, 0.71, 0.56)))
    add("STUCCO_OCHRE", _make_img_mat("HessianStuccoOchre", "west_stucco_base.jpg", roughness=0.90, spec=0.16, tint=(0.74, 0.52, 0.25)))
    add("STUCCO_TERRA", _make_img_mat("HessianStuccoTerracotta", "west_stucco_base.jpg", roughness=0.90, spec=0.16, tint=(0.66, 0.38, 0.27)))
    add("STUCCO_SAGE", _make_img_mat("HessianStuccoSage", "west_stucco_base.jpg", roughness=0.90, spec=0.16, tint=(0.45, 0.54, 0.44)))
    add("STUCCO_WHITE", _make_img_mat("HessianStuccoWarmWhite", "west_stucco_base.jpg", roughness=0.89, spec=0.17, tint=(0.84, 0.82, 0.77)))
    add("STUCCO_SAND", _make_img_mat("HessianStuccoSand", "west_stucco_base.jpg", roughness=0.90, spec=0.16, tint=(0.62, 0.54, 0.41)))

    # Masonry, Timber & Roofs
    add("KLINKER", _make_img_mat("HessianKlinkerRed", "west_klinker_brick.jpg", roughness=0.86, spec=0.22))
    add("OAK", _make_img_mat("HessianFachwerkOak", "west_oak_timber.jpg", roughness=0.80, spec=0.22))
    add("ROOF_CLAY", _make_img_mat("ClayTileRoofRed", "west_roof_clay.jpg", roughness=0.76, spec=0.28))
    add("ROOF_SLATE", _make_img_mat("SlateRoofAnthracite", "west_roof_slate.jpg", roughness=0.72, spec=0.30))

    # Plinths, Architectural Trim, Sills & Retail Signage
    add("PLINTH_CONC", _make_solid_mat("ConcretePlinthDE", (0.39, 0.40, 0.39), roughness=0.88, spec=0.16))
    add("PLINTH_STONE", _make_solid_mat("QuarryStonePlinthDE", (0.44, 0.41, 0.36), roughness=0.88, spec=0.18))
    add("ANTHRACITE", _make_solid_mat("AnthraciteTrimDE", (0.12, 0.13, 0.15), roughness=0.46, metallic=0.22, spec=0.38))
    add("WHITE_FRAME", _make_solid_mat("WhitePVCFrameDE", (0.91, 0.91, 0.89), roughness=0.38, spec=0.44))
    add("ALUM_SILL", _make_solid_mat("AluminumSillDE", (0.56, 0.58, 0.60), roughness=0.36, metallic=0.72, spec=0.48))
    add("BALC_CONC", _make_solid_mat("BalconyConcreteDE", (0.66, 0.64, 0.60), roughness=0.78, spec=0.18))
    add("SHOP_SIGN", _make_img_mat("ShopfrontSignageDE", "west_shop_signs_atlas.png", roughness=0.44, spec=0.32))
    add("AWNING_RED", _make_solid_mat("AwningBurgundyDE", (0.48, 0.12, 0.12), roughness=0.85, spec=0.15))
    add("AWNING_GREEN", _make_solid_mat("AwningForestDE", (0.12, 0.30, 0.18), roughness=0.85, spec=0.15))

    # Inner Courtyard Surfaces & Street-Free Furniture (0 trees!)
    add("CY_PAVER", _make_img_mat("CourtyardPaverDE", "west_courtyard_pavers.jpg", roughness=0.84, spec=0.20))
    add("CY_ASPHALT", _make_img_mat("CourtyardAsphaltDE", "west_courtyard_asphalt.jpg", roughness=0.86, spec=0.18))
    add("STRIPE_WHITE", _make_solid_mat("ParkingStripeWhiteDE", (0.90, 0.90, 0.86), roughness=0.72, spec=0.20))
    add("CURB_GRANITE", _make_solid_mat("GraniteCurbDE", (0.58, 0.59, 0.58), roughness=0.80, spec=0.22))
    add("HEDGE", _make_img_mat("HedgeFoliageDE", "west_hedge_foliage.jpg", roughness=0.88, spec=0.14))
    add("SHED_WOOD", _make_solid_mat("ShedTimberWarmDE", (0.50, 0.35, 0.21), roughness=0.82, spec=0.20))

    return mats, M


# ==============================================================================
# HELPER FUNCTIONS: COORDINATES & TERRAIN SEATING
# ==============================================================================
def wing_basis(yaw):
    """Returns Blender local (u, n) for a world yaw where u=(cos y, -sin y, 0), n = u x UP."""
    u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    return u, n


def sample_footprint_z_range(ts, cx, cz, L, W, yaw):
    """Samples exact FSB terrain at center + 4 corners and returns (z_min_local, z_max_local, z_center_local)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    zs = []
    for sx, sz in [(0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1)]:
        wx = cx + sx * hl * ca - sz * hw * sa
        wz = cz + sx * hl * sa + sz * hw * ca
        zs.append(ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y)
    return min(zs), max(zs), zs[0]


def world_to_local_xy(ts, wx, wz):
    return wx - ts.anc_wx, -(wz - ts.anc_wz)


def world_pt_on_ground(ts, wx, wz, dz=0.0):
    wy = ts.surface_y(wx, wz, mode="max_ground")
    return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), (wy - ts.anc_y) + dz))


def add_pitched_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, roof_mat, wall_mat, trim_mat, gutter_mat,
                     eave_ov=0.42, gable_ov=0.34, add_gable_walls=True):
    """
    Solid overhanging pitched roof with gable walls, thick 0.14 m roof deck/bargeboards,
    dark soffit underside (0 see-through from below!), and galvanized rain gutters.
    """
    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.4, z_ridge - z_eave)
    slope_drop = dh * (eave_ov / max(hw, 0.8))
    z_ov = z_eave - slope_drop
    t_deck = 0.15  # Solid roof thickness for crisp eaves fascia!

    if add_gable_walls:
        # Right gable (+u)
        ab.add_tri(
            pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )
        # Left gable (-u)
        ab.add_tri(
            pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )

    xl = -hl - gable_ov
    xr = hl + gable_ov
    yf = hw + eave_ov
    yb = -hw - eave_ov
    r_len = xr - xl
    s_len = math.hypot(yf, z_ridge - z_ov)
    uv_s = 2.6

    # Top pitched roof slopes (+n front slope and -n back slope)
    ab.add_quad(
        pt(xl, yf, z_ov + t_deck), pt(xr, yf, z_ov + t_deck),
        pt(xr, 0.0, z_ridge + t_deck), pt(xl, 0.0, z_ridge + t_deck),
        [(0.0, 0.0), (r_len / uv_s, 0.0), (r_len / uv_s, s_len / uv_s), (0.0, s_len / uv_s)],
        roof_mat,
    )
    ab.add_quad(
        pt(xr, yb, z_ov + t_deck), pt(xl, yb, z_ov + t_deck),
        pt(xl, 0.0, z_ridge + t_deck), pt(xr, 0.0, z_ridge + t_deck),
        [(0.0, 0.0), (r_len / uv_s, 0.0), (r_len / uv_s, s_len / uv_s), (0.0, s_len / uv_s)],
        roof_mat,
    )

    # Underside soffits (facing downward so overhanging eaves look solid from street level!)
    ab.add_quad(
        pt(xr, yf, z_ov), pt(xl, yf, z_ov),
        pt(xl, 0.0, z_ridge), pt(xr, 0.0, z_ridge),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )
    ab.add_quad(
        pt(xl, yb, z_ov), pt(xr, yb, z_ov),
        pt(xr, 0.0, z_ridge), pt(xl, 0.0, z_ridge),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )

    # Eave edge fascia boards (+n and -n)
    ab.add_quad(
        pt(xl, yf, z_ov), pt(xr, yf, z_ov), pt(xr, yf, z_ov + t_deck), pt(xl, yf, z_ov + t_deck),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )
    ab.add_quad(
        pt(xr, yb, z_ov), pt(xl, yb, z_ov), pt(xl, yb, z_ov + t_deck), pt(xr, yb, z_ov + t_deck),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )

    # Gable bargeboard edge fascias (+u right and -u left)
    for is_right in (True, False):
        xg = xr if is_right else xl
        if is_right:
            ab.add_quad(pt(xg, yf, z_ov), pt(xg, 0.0, z_ridge), pt(xg, 0.0, z_ridge + t_deck), pt(xg, yf, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(xg, 0.0, z_ridge), pt(xg, yb, z_ov), pt(xg, yb, z_ov + t_deck), pt(xg, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
        else:
            ab.add_quad(pt(xg, 0.0, z_ridge), pt(xg, yf, z_ov), pt(xg, yf, z_ov + t_deck), pt(xg, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(xg, yb, z_ov), pt(xg, 0.0, z_ridge), pt(xg, 0.0, z_ridge + t_deck), pt(xg, yb, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)

    # Sleek 2-face galvanized half-round rain gutters along front & back eaves (front lip + bottom soffit)
    g_out = 0.11
    g_h = 0.11
    ab.add_quad(pt(xl, yf + g_out, z_ov - 0.04), pt(xr, yf + g_out, z_ov - 0.04),
                pt(xr, yf + g_out, z_ov - 0.04 + g_h), pt(xl, yf + g_out, z_ov - 0.04 + g_h), [(0, 0), (1, 0), (1, 1), (0, 1)], gutter_mat)
    ab.add_quad(pt(xl, yf, z_ov - 0.04), pt(xr, yf, z_ov - 0.04),
                pt(xr, yf + g_out, z_ov - 0.04), pt(xl, yf + g_out, z_ov - 0.04), [(0, 0), (1, 0), (1, 1), (0, 1)], gutter_mat)
    ab.add_quad(pt(xr, yb - g_out, z_ov - 0.04), pt(xl, yb - g_out, z_ov - 0.04),
                pt(xl, yb - g_out, z_ov - 0.04 + g_h), pt(xr, yb - g_out, z_ov - 0.04 + g_h), [(0, 0), (1, 0), (1, 1), (0, 1)], gutter_mat)
    ab.add_quad(pt(xr, yb, z_ov - 0.04), pt(xl, yb, z_ov - 0.04),
                pt(xl, yb - g_out, z_ov - 0.04), pt(xr, yb - g_out, z_ov - 0.04), [(0, 0), (1, 0), (1, 1), (0, 1)], gutter_mat)


def add_roof_dormer(ab, c, u, n, ux_pos, hw, z_eave, z_ridge, side_sign, wall_mat, roof_mat, M, seed):
    """Adds an authentic German gabled roof dormer (Satteldachgaube) with THA-7 window!"""
    dh = max(1.6, z_ridge - z_eave)
    if dh < 2.2 or hw < 3.4:
        return
    dw = 1.75
    d_base_z = z_eave + 0.25
    d_top_z = min(z_ridge - 0.45, d_base_z + 1.65)
    if d_top_z - d_base_z < 1.25:
        return
    # Compute slope intersect depth
    frac_top = (d_top_z - z_eave) / dh
    y_front = hw * 0.72
    y_back = hw * max(0.08, 1.0 - frac_top - 0.12)
    if y_front - y_back < 0.85:
        return

    nu = u if side_sign > 0 else -u
    nn = n if side_sign > 0 else -n
    x_mid = ux_pos if side_sign > 0 else -ux_pos
    c_d = c + nu * x_mid
    # Dormer cheek box
    ab.add_obox(c_d, nu, nn, -dw * 0.5, dw * 0.5, y_back, y_front, d_base_z, d_top_z, wall_mat, uv=2.5)
    # Dormer gable roof cap
    d_peak = d_top_z + 0.62
    def pd(x, y, z):
        return c_d + nu * x + nn * y + UP * z
    # Front gable triangle
    ab.add_tri(pd(-dw * 0.5, y_front, d_top_z), pd(dw * 0.5, y_front, d_top_z), pd(0.0, y_front, d_peak), [(0, 0), (1, 0), (0.5, 0.5)], wall_mat)
    # Roof slopes left & right
    ab.add_quad(pd(-dw * 0.5 - 0.18, y_back - 0.25, d_top_z - 0.06), pd(-dw * 0.5 - 0.18, y_front + 0.22, d_top_z - 0.06),
                pd(0.0, y_front + 0.22, d_peak + 0.08), pd(0.0, y_back - 0.25, d_peak + 0.08), [(0, 0), (1, 0), (1, 1), (0, 1)], roof_mat)
    ab.add_quad(pd(dw * 0.5 + 0.18, y_front + 0.22, d_top_z - 0.06), pd(dw * 0.5 + 0.18, y_back - 0.25, d_top_z - 0.06),
                pd(0.0, y_back - 0.25, d_peak + 0.08), pd(0.0, y_front + 0.22, d_peak + 0.08), [(0, 0), (1, 0), (1, 1), (0, 1)], roof_mat)
    # Recessed THA-7 dormer window!
    orig_w = c_d + nn * y_front - nu * (dw * 0.5)
    add_tha7_compact_window(
        ab, orig_w, nu,
        x0=0.25, x1=dw - 0.25, z0=d_base_z + 0.18, z1=d_top_z - 0.14,
        M=M, seed=seed + 77, floor_idx=3, col_idx=1, kind="residential",
        frame_mat_key="WHITE_FRAME", has_sill=True,
    )


def add_chimney(ab, c, u, n, ux_pos, y_off, z_base, z_top, M):
    """Brick/slate chimney stack with dark concrete cap."""
    ab.add_obox(c, u, n, ux_pos - 0.34, ux_pos + 0.34, y_off - 0.34, y_off + 0.34, z_base, z_top, M["KLINKER"], uv=1.6)
    ab.add_obox(c, u, n, ux_pos - 0.40, ux_pos + 0.40, y_off - 0.40, y_off + 0.40, z_top, z_top + 0.10, M["ANTHRACITE"], uv=1.0)


def add_fachwerk_beams_on_wall(ab, orig, u_wall, width, z0, z1, n_floors, oak_mat,
                               is_gable=False, z_ridge=None, post_xs=None):
    """
    Adds genuine 3D proud (+0.013 m, strictly behind window glazing at +0.024 m!)
    dark-oak Hessian Fachwerk half-timbering posts, horizontal floor girth beams
    (Schwellen/Raehme), and diagonal corner Streben braces aligned strictly BETWEEN
    window openings so NO timber post ever bisects a window!
    """
    n_out = u_wall.cross(UP).normalized()
    bw = 0.14  # Timber beam width
    th = 0.013  # Proud of stucco, strictly behind THA-7 glazing (+0.024 m)!

    def beam_quad(xa, xb, za, zb):
        p0 = orig + u_wall * xa + UP * za + n_out * th
        p1 = orig + u_wall * xb + UP * za + n_out * th
        p2 = orig + u_wall * xb + UP * zb + n_out * th
        p3 = orig + u_wall * xa + UP * zb + n_out * th
        ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], oak_mat)

    def diag_brace(xa, za, xb, zb):
        dx = xb - xa
        dz = zb - za
        ln = max(1e-4, math.hypot(dx, dz))
        px = -dz / ln * (bw * 0.42)
        pz = dx / ln * (bw * 0.42)
        p0 = orig + u_wall * (xa - px) + UP * (za - pz) + n_out * (th + 0.002)
        p1 = orig + u_wall * (xb - px) + UP * (zb - pz) + n_out * (th + 0.002)
        p2 = orig + u_wall * (xb + px) + UP * (zb + pz) + n_out * (th + 0.002)
        p3 = orig + u_wall * (xa + px) + UP * (za + pz) + n_out * (th + 0.002)
        ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], oak_mat)

    # Horizontal floor girth beams (strictly on floor slab joints!)
    fh = (z1 - z0) / max(1, n_floors)
    for fi in range(n_floors + 1):
        zf = z0 + fi * fh
        beam_quad(0.0, width, zf - bw * 0.5, zf + bw * 0.5)

    # Vertical structural posts aligned strictly between window bays (never crossing a window!)
    if post_xs is not None and len(post_xs) >= 2:
        xs_posts = sorted(set([0.0] + [float(x) for x in post_xs if 0.25 < x < width - 0.25] + [width]))
    else:
        n_bays = max(2, min(5, int(round(width / 3.2))))
        xs_posts = [bi * (width / n_bays) for bi in range(n_bays + 1)]

    for xp in xs_posts:
        xa = max(0.0, xp - bw * 0.5)
        xb = min(width, xp + bw * 0.5)
        beam_quad(xa, xb, z0, z1)

    # Authentic Hessian diagonal corner Streben braces tucked cleanly inside outer corner piers!
    if len(xs_posts) >= 2 and fh >= 2.2:
        zt0 = z1 - fh + 0.08
        zt1 = z1 - 0.08
        left_pier = min(xs_posts[1] - 0.14, 0.82)
        right_pier = min((width - xs_posts[-2]) - 0.14, 0.82)
        if left_pier >= 0.42:
            diag_brace(0.08, zt0, 0.08 + left_pier, zt1)
        if right_pier >= 0.42:
            diag_brace(width - 0.08, zt0, width - 0.08 - right_pier, zt1)

    # Gable triangle Fachwerk collar beam & side posts (framing attic window cleanly, never bisecting it!)
    if is_gable and z_ridge is not None and z_ridge > z1 + 1.2:
        xm = width * 0.5
        z_mid = z1 + (z_ridge - z1) * 0.54
        hw_mid = width * 0.23
        beam_quad(xm - hw_mid, xm + hw_mid, z_mid - bw * 0.45, z_mid + bw * 0.45)
        # Flanking king posts around the center attic window (never through center!)
        attic_half = min(0.75, width * 0.14)
        beam_quad(xm - attic_half - bw * 0.5, xm - attic_half + bw * 0.5, z1, z_mid)
        beam_quad(xm + attic_half - bw * 0.5, xm + attic_half + bw * 0.5, z1, z_mid)
        # Upper gable peak post strictly above collar beam
        beam_quad(xm - bw * 0.45, xm + bw * 0.45, z_mid, z_ridge - 0.08)


def add_tha7_compact_window(
    ab, origin, u_dir, x0, x1, z0, z1, M,
    seed=101, floor_idx=0, col_idx=0, kind="residential",
    frame_mat_key="WHITE_FRAME", has_sill=True, lean_reveal=False,
):
    """
    True-3D recessed THA-7 German window using tha7_window_kit's exact 4x2 zero-margin
    THA7_CELL_UVS and deterministic 8-variant pick_tha7_variant().
    - Primary/street facades (lean_reveal=False): 7-quad full 3D shadow-reveal jambs + lintel + aluminum sill.
    - Secondary/rear facades (lean_reveal=True): 4-quad shadow lintel + projecting sloped aluminum sill.
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.25 or h < 0.35:
        return

    def pt(x, z, d_in=0.0):
        return origin + u_vec * x + UP * z - n_out * d_in

    v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, width=w, height=h, kind=kind)
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]

    proud = 0.078
    d_glass = -0.024   # 2.4 cm proud of wall (strictly in front of Fachwerk oak at +1.3 cm, 0 z-fight!)
    d_outer = -proud
    d_embed = 0.015
    rim = min(0.052, h * 0.055)
    fm = M[frame_mat_key]

    # 1. Recessed photorealistic THA7WindowAtlasDE glazing+PVC-frame quad
    ab.add_quad(
        pt(x0, z0, d_glass), pt(x1, z0, d_glass), pt(x1, z1, d_glass), pt(x0, z1, d_glass),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["WIN_THA7"],
    )
    if not lean_reveal:
        # 2-4. Deep 3D inner shadow-reveal returns (left jamb +u, right jamb -u, top lintel soffit -Z)
        ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_glass), pt(x0, z1, d_glass), pt(x0, z1, d_outer), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], fm)
        ab.add_quad(pt(x1, z0, d_glass), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_glass), [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], fm)
        ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], fm)
        # 5. Crisp projecting top architectural lintel header fascia (+n_out)
        ab.add_quad(pt(x0 - 0.03, z1, d_outer), pt(x1 + 0.03, z1, d_outer), pt(x1 + 0.03, z1 + rim, d_outer), pt(x0 - 0.03, z1 + rim, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], fm)
    else:
        # Compact 1-quad dark top lintel overhang shadow
        ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], fm)

    # Projecting sloped aluminum Fensterbank sill (top sloped shelf + front drip fascia)
    if has_sill:
        s_ov = 0.045
        s_out = proud + 0.052
        s_th = 0.038
        p_fl = pt(x0 - s_ov, z0 + 0.004, -s_out)
        p_fr = pt(x1 + s_ov, z0 + 0.004, -s_out)
        p_bl = pt(x0 - s_ov, z0 + 0.014, d_embed)
        p_br = pt(x1 + s_ov, z0 + 0.014, d_embed)
        ab.add_quad(p_bl, p_fl, p_fr, p_br, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ALUM_SILL"])
        ab.add_quad(p_fl - UP * s_th, p_fr - UP * s_th, p_fr, p_fl, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ALUM_SILL"])


def add_facade_windows(ab, orig, u_wall, width, z_floor, z_eave, n_floors, M, seed,
                       floor_start=0, kind="residential", frame_mat_key="WHITE_FRAME",
                       skip_x_range=None, col_pitch=4.25, is_secondary=False):
    """Populates a wall face cleanly with recessed 3D THA-7 windows (THA7WindowAtlasDE + aluminum sills)."""
    if width < 2.8 or z_eave - z_floor < 2.1:
        return
    fh = (z_eave - z_floor) / max(1, n_floors)
    if fh < 2.1:
        return
    margin = 0.90 if width >= 5.5 else 0.60
    usable = width - 2.0 * margin
    if usable < 1.2:
        return
    eff_pitch = col_pitch * (1.55 if is_secondary else 1.0)
    n_cols = max(1, min(5, int(round(usable / eff_pitch))))
    col_step = usable / n_cols

    for fi in range(floor_start, n_floors):
        zb = z_floor + fi * fh
        win_h = min(1.48, max(1.05, fh * 0.52))
        sill_z = zb + max(0.78, fh * 0.30)
        top_z = min(zb + fh - 0.26, sill_z + win_h)
        if top_z - sill_z < 0.85:
            continue
        for ci in range(n_cols):
            cx = margin + (ci + 0.5) * col_step
            win_w = min(2.05, max(1.05, col_step * 0.48))
            x0, x1 = cx - win_w * 0.5, cx + win_w * 0.5
            if skip_x_range is not None:
                sx0, sx1 = skip_x_range
                if x1 > sx0 - 0.25 and x0 < sx1 + 0.25:
                    continue
            add_tha7_compact_window(
                ab, orig, u_wall, x0, x1, sill_z, top_z, M,
                seed=seed + fi * 13 + ci * 29,
                floor_idx=fi,
                col_idx=ci,
                kind=kind,
                frame_mat_key=frame_mat_key,
                has_sill=True,
                lean_reveal=is_secondary,
            )


def add_entrance_door(ab, orig, u_wall, x_center, z_floor, M, add_canopy=True):
    """Adds a non-emissive German house entrance door (EntranceDoorWoodDE) + optional canopy."""
    n_out = u_wall.cross(UP).normalized()
    dw, dh = 1.18, 2.18
    x0, x1 = x_center - dw * 0.5, x_center + dw * 0.5
    z0, z1 = z_floor, z_floor + dh
    # Recessed surround + door leaf
    d_leaf = 0.025
    ab.add_quad(
        orig + u_wall * x0 + UP * z0 + n_out * d_leaf,
        orig + u_wall * x1 + UP * z0 + n_out * d_leaf,
        orig + u_wall * x1 + UP * z1 + n_out * d_leaf,
        orig + u_wall * x0 + UP * z1 + n_out * d_leaf,
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["ENT_DOOR"],
    )
    # Concrete entrance step
    ab.add_obox(orig + u_wall * x_center, u_wall, n_out, -dw * 0.65, dw * 0.65, 0.0, 0.55, z_floor - 0.35, z_floor + 0.04, M["PLINTH_CONC"], uv=1.5)
    if add_canopy:
        # Cantilevered dark anthracite rain canopy (Vordach)
        ab.add_obox(orig + u_wall * x_center, u_wall, n_out, -dw * 0.72, dw * 0.72, 0.0, 0.92, z1 + 0.08, z1 + 0.20, M["ANTHRACITE"], uv=1.5)


def add_retail_shopfront(ab, orig, u_wall, width, z_floor, z_gf_top, M, seed):
    """
    Ground-floor German main-street retail plinth:
    - Opaque dark SpandrelPanelDE kickplates (0..0.62 m)
    - Wide recessed THA7WindowAtlasDE shopfront glazing (0.62..2.58 m)
    - Crisp German signage fascia board (ShopfrontSignageDE)
    - Projecting angled matte canvas awning!
    """
    n_out = u_wall.cross(UP).normalized()
    fh = z_gf_top - z_floor
    if width < 5.0 or fh < 2.8:
        return
    # Dark anthracite plinth surround framing
    ab.add_obox(orig + u_wall * (width * 0.5), u_wall, n_out, -width * 0.5 + 0.15, width * 0.5 - 0.15, -0.02, 0.06, z_floor, z_floor + 0.12, M["ANTHRACITE"], uv=2.0)

    # Recessed shopfront glazing bays + opaque SpandrelPanelDE kickplates
    margin = 0.55
    usable = width - 2.0 * margin
    n_bays = max(2, min(5, int(round(usable / 2.9))))
    step = usable / n_bays
    door_bay = n_bays // 2
    z_kick = z_floor + 0.62
    z_vit_top = min(z_gf_top - 0.78, z_floor + 2.55)

    for bi in range(n_bays):
        bx0 = margin + bi * step + 0.14
        bx1 = margin + (bi + 1) * step - 0.14
        if bx1 - bx0 < 0.9:
            continue
        if bi == door_bay:
            add_entrance_door(ab, orig, u_wall, 0.5 * (bx0 + bx1), z_floor, M, add_canopy=False)
        else:
            # Opaque lower kickplate (SpandrelPanelDE -> 0.0 night glow!)
            ab.add_quad(
                orig + u_wall * bx0 + UP * (z_floor + 0.12) + n_out * 0.04,
                orig + u_wall * bx1 + UP * (z_floor + 0.12) + n_out * 0.04,
                orig + u_wall * bx1 + UP * z_kick + n_out * 0.04,
                orig + u_wall * bx0 + UP * z_kick + n_out * 0.04,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"],
            )
            # Upper glazed display vitrine (THA7WindowAtlasDE -> warm night glow!)
            add_tha7_compact_window(
                ab, orig, u_wall, bx0, bx1, z_kick, z_vit_top, M,
                seed=seed + bi * 19, floor_idx=0, col_idx=bi, kind="office",
                frame_mat_key="ANTHRACITE", has_sill=True,
            )

    # Crisp German Shopfront Signage Fascia Board above vitrines
    sign_key = SHOP_KEYS[seed % len(SHOP_KEYS)]
    u0, v0, u1, v1 = SHOP_SIGN_UVS[sign_key]
    sw = min(width - 1.2, 4.2)
    sx0 = width * 0.5 - sw * 0.5
    sx1 = width * 0.5 + sw * 0.5
    sz0 = z_vit_top + 0.12
    sz1 = min(z_gf_top - 0.08, sz0 + 0.68)
    if sz1 - sz0 >= 0.42:
        ab.add_obox(orig + u_wall * (width * 0.5), u_wall, n_out, -sw * 0.5 - 0.05, sw * 0.5 + 0.05, 0.0, 0.10, sz0 - 0.03, sz1 + 0.03, M["ANTHRACITE"], uv=1.5)
        ab.add_quad(
            orig + u_wall * sx0 + UP * sz0 + n_out * 0.115,
            orig + u_wall * sx1 + UP * sz0 + n_out * 0.115,
            orig + u_wall * sx1 + UP * sz1 + n_out * 0.115,
            orig + u_wall * sx0 + UP * sz1 + n_out * 0.115,
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["SHOP_SIGN"],
        )

    # Projecting sloped fabric shop awning
    awn_mat = M["AWNING_RED"] if (seed % 2 == 0) else M["AWNING_GREEN"]
    aw0, aw1 = margin, width - margin
    az_top = z_vit_top + 0.08
    az_front = az_top - 0.42
    a_proj = 1.05
    p_bl = orig + u_wall * aw0 + UP * az_top + n_out * 0.02
    p_br = orig + u_wall * aw1 + UP * az_top + n_out * 0.02
    p_fl = orig + u_wall * aw0 + UP * az_front + n_out * a_proj
    p_fr = orig + u_wall * aw1 + UP * az_front + n_out * a_proj
    # Awning top slope (normal points UP + OUT)
    ab.add_quad(p_fl, p_fr, p_br, p_bl, [(0, 0), (1, 0), (1, 1), (0, 1)], awn_mat)
    # Front valance skirt
    ab.add_quad(p_fl - UP * 0.22, p_fr - UP * 0.22, p_fr, p_fl, [(0, 0), (1, 0), (1, 1), (0, 1)], awn_mat)


def add_stairwell_shaft(ab, orig, u_wall, x_center, z_floor, z_eave, n_floors, M, seed):
    """
    Authentic German residential stairwell shaft (Treppenhaus):
    Alternating opaque dark-anthracite SpandrelPanelDE floor spandrels (0.0 night glow!)
    and recessed THA7WindowAtlasDE stairwell landing glazing!
    """
    n_out = u_wall.cross(UP).normalized()
    sw = 1.95
    x0, x1 = x_center - sw * 0.5, x_center + sw * 0.5
    # Ground floor entrance door at bottom of stairwell
    add_entrance_door(ab, orig, u_wall, x_center, z_floor, M, add_canopy=True)
    # Upper multi-floor stairwell shaft with explicit opaque SpandrelPanelDE lower bands!
    z_shaft_bot = z_floor + 2.50
    z_shaft_top = z_eave - 0.30
    nbz = max(1, n_floors - 1)
    if z_shaft_top - z_shaft_bot >= 1.6:
        bh = (z_shaft_top - z_shaft_bot) / nbz
        d_p = 0.025
        # Deep dark reveal jambs & head framing the vertical shaft
        ab.add_quad(orig + u_wall * x0 + UP * z_shaft_bot + n_out * 0.09, orig + u_wall * x0 + UP * z_shaft_bot + n_out * d_p,
                    orig + u_wall * x0 + UP * z_shaft_top + n_out * d_p, orig + u_wall * x0 + UP * z_shaft_top + n_out * 0.09, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
        ab.add_quad(orig + u_wall * x1 + UP * z_shaft_bot + n_out * d_p, orig + u_wall * x1 + UP * z_shaft_bot + n_out * 0.09,
                    orig + u_wall * x1 + UP * z_shaft_top + n_out * 0.09, orig + u_wall * x1 + UP * z_shaft_top + n_out * d_p, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
        ab.add_quad(orig + u_wall * x0 + UP * z_shaft_top + n_out * 0.09, orig + u_wall * x0 + UP * z_shaft_top + n_out * d_p,
                    orig + u_wall * x1 + UP * z_shaft_top + n_out * d_p, orig + u_wall * x1 + UP * z_shaft_top + n_out * 0.09, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
        for bz in range(nbz):
            ya = z_shaft_bot + bz * bh
            yb = ya + bh
            z_sp = ya + 0.40 * bh
            # Lower 40%: opaque dark-anthracite SpandrelPanelDE Bruestung (strictly 0.0 night glow!)
            ab.add_quad(
                orig + u_wall * x0 + UP * ya + n_out * d_p, orig + u_wall * x1 + UP * ya + n_out * d_p,
                orig + u_wall * x1 + UP * z_sp + n_out * d_p, orig + u_wall * x0 + UP * z_sp + n_out * d_p,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"],
            )
            # Crisp horizontal transom bar separating opaque spandrel from glazed landing pane
            ab.add_quad(
                orig + u_wall * x0 + UP * (z_sp - 0.03) + n_out * (d_p + 0.018), orig + u_wall * x1 + UP * (z_sp - 0.03) + n_out * (d_p + 0.018),
                orig + u_wall * x1 + UP * (z_sp + 0.03) + n_out * (d_p + 0.018), orig + u_wall * x0 + UP * (z_sp + 0.03) + n_out * (d_p + 0.018),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"],
            )
            # Upper 60%: THA7WindowAtlasDE stairwell landing glazing!
            v_key = twk.pick_tha7_variant(seed + 303, bz + 1, 0, sw, yb - z_sp, kind="stairwell")
            u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
            ab.add_quad(
                orig + u_wall * x0 + UP * z_sp + n_out * d_p, orig + u_wall * x1 + UP * z_sp + n_out * d_p,
                orig + u_wall * x1 + UP * yb + n_out * d_p, orig + u_wall * x0 + UP * yb + n_out * d_p,
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["WIN_THA7"],
            )


def add_balcony_stack(ab, orig, u_wall, x_center, bw, z_floor, z_eave, n_floors, M, seed):
    """Adds stacked projecting residential balconies with concrete slabs, railings & THA-7 balcony doors."""
    n_out = u_wall.cross(UP).normalized()
    fh = (z_eave - z_floor) / max(1, n_floors)
    depth = 1.15
    par_mat = M["WHITE_FRAME"] if (seed % 2 == 0) else M["SPANDREL"]
    for fi in range(1, n_floors):
        zb = z_floor + fi * fh
        c_b = orig + u_wall * x_center
        # Concrete cantilevered balcony deck slab
        ab.add_obox(c_b, u_wall, n_out, -bw * 0.5, bw * 0.5, -0.04, depth, zb - 0.14, zb + 0.04, M["BALC_CONC"], uv=2.0, skip_bottom=False)
        # Sleek U-parapet (front + 2 side panels, solid outward + top cap)
        ab.add_obox(c_b, u_wall, n_out, -bw * 0.5, bw * 0.5, depth - 0.08, depth, zb + 0.04, zb + 1.00, par_mat, uv=2.0)
        ab.add_quad(c_b - u_wall * (bw * 0.5) + UP * (zb + 0.04), c_b - u_wall * (bw * 0.5) + n_out * depth + UP * (zb + 0.04),
                    c_b - u_wall * (bw * 0.5) + n_out * depth + UP * (zb + 1.00), c_b - u_wall * (bw * 0.5) + UP * (zb + 1.00), [(0, 0), (1, 0), (1, 1), (0, 1)], par_mat)
        ab.add_quad(c_b + u_wall * (bw * 0.5) + n_out * depth + UP * (zb + 0.04), c_b + u_wall * (bw * 0.5) + UP * (zb + 0.04),
                    c_b + u_wall * (bw * 0.5) + UP * (zb + 1.00), c_b + u_wall * (bw * 0.5) + n_out * depth + UP * (zb + 1.00), [(0, 0), (1, 0), (1, 1), (0, 1)], par_mat)
        # French balcony door behind balcony (THA7WindowAtlasDE!)
        dw = min(bw - 0.55, 1.55)
        dh = min(fh - 0.35, 2.08)
        if dw >= 0.95 and dh >= 1.65:
            add_tha7_compact_window(
                ab, orig, u_wall,
                x0=x_center - dw * 0.5, x1=x_center + dw * 0.5,
                z0=zb + 0.06, z1=zb + dh,
                M=M, seed=seed + fi * 41, floor_idx=fi, col_idx=2, kind="balcony",
                frame_mat_key="WHITE_FRAME", has_sill=False, lean_reveal=True,
            )


# ==============================================================================
# GARAGE ROW BUILDER (STRICTLY OPAQUE MATTE GarageDoorSteelDE, 0 EMISSIVE!)
# ==============================================================================
def build_garage_structure(ab, ts, cx, cz, L, W, yaw, face_sign, M, seed, n_bays_override=None):
    """
    Builds a crisp single-story German garage or multi-bay garage row (Garagenhof).
    - Deep -1.8 m foundation skirt below lowest corner.
    - Front wall faces `face_sign * n` (toward access driveway / courtyard apron).
    - Opaque matte ribbed-steel GarageDoorSteelDE doors (0.0 emissive!) framed in concrete piers.
    """
    u, n = wing_basis(yaw)
    z_min, z_max, _ = sample_footprint_z_range(ts, cx, cz, L, W, yaw)
    bx, by = world_to_local_xy(ts, cx, cz)
    c = Vector((bx, by, 0.0))

    hl, hw = L * 0.5, W * 0.5
    z_floor = z_max + 0.05
    z_skirt = z_min - 1.80
    h_gar = 2.72
    z_top = z_floor + h_gar

    wall_mat = M["STUCCO_CREAM"] if (seed % 3 != 0) else M["KLINKER"]
    # Deep foundation plinth skirt
    ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_skirt, z_floor + 0.16, M["PLINTH_CONC"], uv=3.0)
    # Main garage body
    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_floor + 0.16, z_top, wall_mat, uv=3.2)
    # Dark anthracite parapet roof coping (Attika) & rear gutter
    ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_top, z_top + 0.18, M["ANTHRACITE"], uv=2.0)

    # Determine door-facing facade
    u_face = u if face_sign > 0 else -u
    n_face = n if face_sign > 0 else -n
    orig_f = c + n_face * hw - u_face * hl

    if n_bays_override is not None:
        n_bays = n_bays_override
    else:
        n_bays = max(1, min(6, int(L // 2.85)))
    bay_w = L / n_bays
    door_w = min(2.42, bay_w - 0.44)
    door_h = 2.08

    for bi in range(n_bays):
        bx_mid = (bi + 0.5) * bay_w
        dx0 = bx_mid - door_w * 0.5
        dx1 = bx_mid + door_w * 0.5
        dz0 = z_floor + 0.04
        dz1 = dz0 + door_h
        # Outer dark recess lintel & jamb reveal (+0.04 m proud frame around door)
        ab.add_obox(orig_f + u_face * bx_mid, u_face, n_face, -door_w * 0.5 - 0.06, door_w * 0.5 + 0.06, -0.02, 0.06, dz1, dz1 + 0.09, M["ANTHRACITE"], uv=1.0)
        ab.add_obox(orig_f + u_face * (dx0 - 0.04), u_face, n_face, -0.04, 0.04, -0.02, 0.06, dz0, dz1, M["ANTHRACITE"], uv=1.0)
        ab.add_obox(orig_f + u_face * (dx1 + 0.04), u_face, n_face, -0.04, 0.04, -0.02, 0.06, dz0, dz1, M["ANTHRACITE"], uv=1.0)
        # Opaque matte ribbed-steel GarageDoorSteelDE door leaf (strictly 0.0 night emissive!)
        ab.add_quad(
            orig_f + u_face * dx0 + UP * dz0 + n_face * 0.025,
            orig_f + u_face * dx1 + UP * dz0 + n_face * 0.025,
            orig_f + u_face * dx1 + UP * dz1 + n_face * 0.025,
            orig_f + u_face * dx0 + UP * dz1 + n_face * 0.025,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            M["GARAGE_DOOR"],
        )


# ==============================================================================
# MAIN BUILDING BUILDER (ALL 5 HESSIAN ARCHITECTURAL ARCHETYPES!)
# ==============================================================================
STUCCO_KEYS = ["STUCCO_CREAM", "STUCCO_OCHRE", "STUCCO_WHITE", "STUCCO_SAND", "STUCCO_TERRA", "STUCCO_SAGE"]


def build_single_building(ab, ts, bldg, M):
    kind = bldg["kind"]
    seed = int(bldg["seed"])
    rng = random.Random(seed)
    rx, rz = float(bldg["road_dir"][0]), float(bldg["road_dir"][1])

    # Garage archetype: build all wings as crisp garage blocks facing road/courtyard
    if kind == "garage":
        for wi, w in enumerate(bldg["wings"]):
            u, n = wing_basis(w["yaw"])
            # n in world is (-sin(yaw), +cos(yaw))
            nw_x, nw_z = -math.sin(w["yaw"]), math.cos(w["yaw"])
            face_sign = 1 if (nw_x * rx + nw_z * rz) >= 0 else -1
            build_garage_structure(ab, ts, w["cx"], w["cz"], w["L"], w["W"], w["yaw"], face_sign, M, seed + wi * 7)
        return

    # Choose coherent Hessian facade & roof palette per building
    if kind == "fachwerk_village":
        wall_key = rng.choice(["STUCCO_CREAM", "STUCCO_WHITE", "STUCCO_OCHRE", "STUCCO_SAND"])
        roof_key = "ROOF_CLAY" if rng.random() < 0.78 else "ROOF_SLATE"
        plinth_key = "PLINTH_STONE"
        frame_key = "WHITE_FRAME"
    elif kind == "apartment_block":
        wall_key = rng.choice(["STUCCO_CREAM", "STUCCO_WHITE", "STUCCO_SAND", "STUCCO_SAGE", "KLINKER"])
        roof_key = "ROOF_SLATE" if rng.random() < 0.55 else "ROOF_CLAY"
        plinth_key = "PLINTH_CONC"
        frame_key = "WHITE_FRAME"
    elif kind == "retail_plinth":
        wall_key = rng.choice(["STUCCO_OCHRE", "STUCCO_CREAM", "STUCCO_TERRA", "STUCCO_WHITE", "KLINKER"])
        roof_key = "ROOF_CLAY" if rng.random() < 0.65 else "ROOF_SLATE"
        plinth_key = "PLINTH_CONC"
        frame_key = "WHITE_FRAME"
    else:  # hessian_house
        wall_key = rng.choice(STUCCO_KEYS + ["KLINKER", "KLINKER", "STUCCO_OCHRE", "STUCCO_TERRA"])
        roof_key = "ROOF_CLAY" if rng.random() < 0.68 else "ROOF_SLATE"
        plinth_key = "PLINTH_STONE" if rng.random() < 0.45 else "PLINTH_CONC"
        frame_key = "WHITE_FRAME"

    wall_mat = M[wall_key]
    roof_mat = M[roof_key]
    plinth_mat = M[plinth_key]

    for wi, w in enumerate(bldg["wings"]):
        is_main = (wi == 0)
        cx, cz = float(w["cx"]), float(w["cz"])
        L, W, yaw = float(w["L"]), float(w["W"]), float(w["yaw"])
        h_tot = float(w["h_tot"])
        h_eave_raw = float(w["h_eave"])

        u, n = wing_basis(yaw)
        nw_x, nw_z = -math.sin(yaw), math.cos(yaw)
        street_sign = 1 if (nw_x * rx + nw_z * rz) >= 0 else -1

        z_min, z_max, _ = sample_footprint_z_range(ts, cx, cz, L, W, yaw)
        bx, by = world_to_local_xy(ts, cx, cz)
        c = Vector((bx, by, 0.0))

        hl, hw = L * 0.5, W * 0.5
        z_floor = z_max + 0.14
        z_skirt = z_min - 1.85  # Deep -1.85 m foundation skirt (0 floating on Hessian hills!)

        # Compute realistic story count & eave/ridge heights matching real FSB height
        if kind == "apartment_block":
            n_floors = max(3, min(4, int(round((h_tot - 2.6) / 2.85))))
            fh_nom = 2.85
            h_eave = n_floors * fh_nom
            h_ridge = h_eave + min(4.2, max(2.2, W * 0.30))
        elif kind == "retail_plinth" and is_main:
            n_floors = max(2, min(4, int(round((h_tot - 2.8) / 2.95))))
            h_eave = 3.55 + (n_floors - 1) * 2.85
            h_ridge = h_eave + min(4.4, max(2.4, W * 0.34))
        elif kind == "fachwerk_village":
            n_floors = max(2, min(3, int(round((h_tot - 3.2) / 2.75))))
            h_eave = n_floors * 2.72
            h_ridge = h_eave + min(4.8, max(2.6, W * 0.42))  # Steep Hessian Fachwerk gable!
        else:
            n_floors = max(1, min(3, int(round((h_tot - 2.6) / 2.80))))
            if not is_main:
                n_floors = min(n_floors, 2)
            h_eave = max(3.1, min(h_eave_raw + 0.6, n_floors * 2.75))
            h_ridge = h_eave + min(4.5, max(2.0, W * 0.36))

        z_eave = z_floor + h_eave
        z_ridge = z_floor + h_ridge

        # 1. Deep foundation plinth skirt (-1.85 m below lowest corner up to +0.55 m above floor baseline)
        plinth_top = z_floor + (0.14 if (kind == "retail_plinth" and is_main) else 0.58)
        ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_skirt, plinth_top, plinth_mat, uv=3.0)

        # 2. Main masonry / stucco facade volume
        ab.add_obox(c, u, n, -hl, hl, -hw, hw, plinth_top, z_eave, wall_mat, uv=3.6, skip_top=True)

        # 3. Solid overhanging pitched roof with gable walls, dark soffit, bargeboards & gutters
        add_pitched_roof(
            ab, c, u, n, hl, hw, z_eave, z_ridge,
            roof_mat, wall_mat, M["ANTHRACITE"] if roof_key == "ROOF_SLATE" else M["OAK"], M["ALUM_SILL"],
            eave_ov=0.42, gable_ov=0.34, add_gable_walls=True,
        )

        # 4. Facade frame definitions (street front, courtyard rear, right & left gables)
        u_st = u if street_sign > 0 else -u
        n_st = n if street_sign > 0 else -n
        orig_st = c + n_st * hw - u_st * hl

        u_rear = -u_st
        n_rear = -n_st
        orig_rear = c + n_rear * hw - u_rear * hl

        # Right gable (+u -> u_wall = -n) and Left gable (-u -> u_wall = +n)
        orig_rg = c + u * hl + n * hw
        u_rg = -n
        orig_lg = c - u * hl - n * hw
        u_lg = n

        # 5. Archetype-specific architectural relief & THA-7 Windows!
        if kind == "fachwerk_village":
            # Authentic 3D dark-oak Fachwerk timber framing on upper stories & gables,
            # with vertical structural posts aligned strictly BETWEEN window bays!
            z_fw0 = z_floor + (2.72 if n_floors >= 2 else 0.58)
            fw_floors = max(1, n_floors - 1) if n_floors >= 2 else 1

            def _bay_post_xs(w_len, pitch, is_sec):
                m_b = 0.90 if w_len >= 5.5 else 0.60
                u_b = w_len - 2.0 * m_b
                if u_b < 1.2:
                    return [0.0, w_len]
                ep = pitch * (1.55 if is_sec else 1.0)
                nc = max(1, min(5, int(round(u_b / ep))))
                cs = u_b / nc
                return [m_b + i * cs for i in range(nc + 1)]

            st_posts = _bay_post_xs(L, 4.2, not is_main)
            re_posts = _bay_post_xs(L, 4.6, True)
            add_fachwerk_beams_on_wall(ab, orig_st, u_st, L, z_fw0, z_eave, fw_floors, M["OAK"], is_gable=False, post_xs=st_posts)
            add_fachwerk_beams_on_wall(ab, orig_rear, u_rear, L, z_fw0, z_eave, fw_floors, M["OAK"], is_gable=False, post_xs=re_posts)
            if is_main:
                g_posts = [0.0, W * 0.25, W * 0.75, W] if W >= 5.5 else [0.0, W]
                add_fachwerk_beams_on_wall(ab, orig_rg, u_rg, W, z_fw0, z_eave, fw_floors, M["OAK"], is_gable=True, z_ridge=z_ridge, post_xs=g_posts)
                add_fachwerk_beams_on_wall(ab, orig_lg, u_lg, W, z_fw0, z_eave, fw_floors, M["OAK"], is_gable=True, z_ridge=z_ridge, post_xs=g_posts)

            door_x = L * 0.5
            if is_main:
                add_entrance_door(ab, orig_st, u_st, door_x, z_floor, M, add_canopy=True)
            add_facade_windows(
                ab, orig_st, u_st, L, z_floor, z_eave, n_floors, M, seed + wi * 101,
                floor_start=0, kind="residential", frame_mat_key="WHITE_FRAME",
                skip_x_range=(door_x - 0.85, door_x + 0.85) if is_main else None,
                col_pitch=4.2, is_secondary=(not is_main),
            )
            if is_main or L >= 8.5:
                add_facade_windows(
                    ab, orig_rear, u_rear, L, z_floor, z_eave, n_floors, M, seed + wi * 101 + 31,
                    floor_start=0, kind="residential", frame_mat_key="WHITE_FRAME",
                    col_pitch=4.6, is_secondary=True,
                )

        elif kind == "retail_plinth" and is_main:
            # Ground-floor retail vitrines, opaque SpandrelPanelDE kickplates, German signage & awning!
            z_gf_top = z_floor + 3.55
            add_retail_shopfront(ab, orig_st, u_st, L, z_floor, z_gf_top, M, seed)
            # Horizontal cornice belt above retail plinth
            ab.add_obox(c, u, n, -hl - 0.08, hl + 0.08, -hw - 0.08, hw + 0.08, z_gf_top - 0.08, z_gf_top + 0.08, M["BALC_CONC"], uv=2.5)
            # Upper residential stories with THA-7 windows
            if n_floors >= 2:
                add_facade_windows(
                    ab, orig_st, u_st, L, z_gf_top, z_eave, n_floors - 1, M, seed + 55,
                    floor_start=0, kind="residential", col_pitch=4.05,
                )
            add_facade_windows(
                ab, orig_rear, u_rear, L, z_floor, z_eave, n_floors, M, seed + 88,
                floor_start=0, kind="residential", col_pitch=4.6, is_secondary=True,
            )

        elif kind == "apartment_block" and is_main:
            # Street side: authentic stairwell shaft (SpandrelPanelDE + THA7 glazing!) + residential bays
            st_x = L * 0.5
            add_stairwell_shaft(ab, orig_st, u_st, st_x, z_floor, z_eave, n_floors, M, seed)
            add_facade_windows(
                ab, orig_st, u_st, L, z_floor, z_eave, n_floors, M, seed + 17,
                floor_start=0, kind="residential",
                skip_x_range=(st_x - 1.25, st_x + 1.25),
                col_pitch=4.15,
            )
            # Courtyard rear side: projecting balconies + THA-7 balcony doors + windows!
            n_balc = 2 if L >= 15.0 else 1
            balc_xs = [L * 0.28, L * 0.72] if n_balc == 2 else [L * 0.50]
            bw = min(3.4, L * 0.24)
            for bxi, bx_p in enumerate(balc_xs):
                add_balcony_stack(ab, orig_rear, u_rear, bx_p, bw, z_floor, z_eave, n_floors, M, seed + bxi * 13)
            # Fill non-balcony rear facade bays
            add_facade_windows(
                ab, orig_rear, u_rear, L, z_floor, z_eave, n_floors, M, seed + 43,
                floor_start=0, kind="residential",
                skip_x_range=(balc_xs[0] - bw * 0.6, balc_xs[-1] + bw * 0.6) if n_balc == 1 else None,
                col_pitch=5.2, is_secondary=True,
            )

        else:
            # Classic Hessian residential house (or secondary wing)
            door_x = L * 0.5 if L < 11.0 else L * 0.35
            if is_main:
                add_entrance_door(ab, orig_st, u_st, door_x, z_floor, M, add_canopy=True)
            add_facade_windows(
                ab, orig_st, u_st, L, z_floor, z_eave, n_floors, M, seed + wi * 67,
                floor_start=0, kind="residential",
                skip_x_range=(door_x - 0.85, door_x + 0.85) if is_main else None,
                col_pitch=4.35, is_secondary=(not is_main),
            )
            if is_main or L >= 8.5:
                add_facade_windows(
                    ab, orig_rear, u_rear, L, z_floor, z_eave, n_floors, M, seed + wi * 67 + 23,
                    floor_start=0, kind="residential",
                    col_pitch=4.85, is_secondary=True,
                )

        # 6. Gable end wall windows (authentic calm Hessian gable: 1 attic + optional upper bay on wide gables)
        if is_main and W >= 5.6:
            for gi, (og, ug) in enumerate([(orig_rg, u_rg), (orig_lg, u_lg)]):
                if W >= 7.8 and gi == 0:
                    add_facade_windows(
                        ab, og, ug, W, z_floor, z_eave, n_floors, M, seed + 211 + gi * 17,
                        floor_start=1 if n_floors >= 2 else 0, kind="residential",
                        col_pitch=max(W * 0.85, 5.2), is_secondary=True,
                    )
                # Attic gable triangle window
                if (z_ridge - z_eave) >= 2.25:
                    gw = min(1.15, W * 0.22)
                    gz0 = z_eave + 0.38
                    gz1 = min(z_ridge - 0.62, gz0 + 1.15)
                    if gz1 - gz0 >= 0.78:
                        add_tha7_compact_window(
                            ab, og, ug,
                            x0=W * 0.5 - gw * 0.5, x1=W * 0.5 + gw * 0.5,
                            z0=gz0, z1=gz1,
                            M=M, seed=seed + 313 + gi, floor_idx=n_floors, col_idx=0, kind="residential",
                            frame_mat_key="WHITE_FRAME", has_sill=True,
                        )

        # 7. Roof Dormer(s) & Brick Chimney on main wings!
        if is_main:
            if L >= 14.5 and (seed % 3 == 0):
                add_roof_dormer(ab, c, u, n, -L * 0.22, hw, z_eave, z_ridge, street_sign, wall_mat, roof_mat, M, seed + 11)
                add_roof_dormer(ab, c, u, n, +L * 0.22, hw, z_eave, z_ridge, street_sign, wall_mat, roof_mat, M, seed + 22)
            elif L >= 8.5 and (seed % 2 == 0):
                add_roof_dormer(ab, c, u, n, 0.0, hw, z_eave, z_ridge, street_sign, wall_mat, roof_mat, M, seed + 11)
            # Authentic German brick chimney near ridge
            ch_x = (L * 0.24) if (seed % 2 == 0) else (-L * 0.24)
            add_chimney(ab, c, u, n, ch_x, -hw * 0.16 * street_sign, z_eave + 0.4, z_ridge + 1.05, M)


# ==============================================================================
# AUTHENTIC INNER COURTYARD (INNENHOF) BUILDER — 0 LIVE ROAD COVERING, 0 TREES!
# ==============================================================================
def _add_terrain_quad(ab, ts, p0_w, p1_w, p2_w, p3_w, dz, uvs, mat_idx):
    """Emits a terrain-conforming ground quad with exact FSB surface Y at all 4 world (wx, wz) corners."""
    # Ensure upward normal (+UP): check 2D signed area in Blender XY (bx = wx, by = -wz)
    v0 = world_pt_on_ground(ts, p0_w[0], p0_w[1], dz)
    v1 = world_pt_on_ground(ts, p1_w[0], p1_w[1], dz)
    v2 = world_pt_on_ground(ts, p2_w[0], p2_w[1], dz)
    v3 = world_pt_on_ground(ts, p3_w[0], p3_w[1], dz)
    cross_z = (v1.x - v0.x) * (v2.y - v0.y) - (v1.y - v0.y) * (v2.x - v0.x)
    if cross_z < 0:
        ab.add_quad(v0, v3, v2, v1, [uvs[0], uvs[3], uvs[2], uvs[1]], mat_idx)
    else:
        ab.add_quad(v0, v1, v2, v3, uvs, mat_idx)


def _add_ground_strip_box(ab, ts, p_a_w, p_b_w, width, h_top, skirt_down, mat_idx, uv=2.0):
    """Adds a terrain-following curb, hedge, or fence segment between two world points (wx, wz)."""
    dx = p_b_w[0] - p_a_w[0]
    dz = p_b_w[1] - p_a_w[1]
    length = math.hypot(dx, dz)
    if length < 0.25:
        return
    yaw = math.atan2(dz, dx)
    u, n = wing_basis(yaw)
    hw = width * 0.5
    # Subdivide long segments every ~5 m so hedges/curbs hug hills tightly without floating!
    n_seg = max(1, int(math.ceil(length / 5.0)))
    for si in range(n_seg):
        t0 = si / n_seg
        t1 = (si + 1) / n_seg
        ax = p_a_w[0] + dx * t0
        az = p_a_w[1] + dz * t0
        bx = p_a_w[0] + dx * t1
        bz = p_a_w[1] + dz * t1
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        seg_l = length / n_seg
        z0 = ts.surface_y(ax, az, mode="max_ground") - ts.anc_y
        z1 = ts.surface_y(bx, bz, mode="max_ground") - ts.anc_y
        z_hi = max(z0, z1)
        z_lo = min(z0, z1)
        lx, ly = world_to_local_xy(ts, mx, mz)
        ab.add_obox(
            Vector((lx, ly, 0.0)), u, n,
            -seg_l * 0.5, seg_l * 0.5, -hw, hw,
            z_lo - skirt_down, z_hi + h_top,
            mat_idx, uv=uv,
        )


def build_inner_courtyard(ab, ts, cy, M, idx):
    """
    Constructs a detailed, authentic German Innenhof (strictly 0% live road covering, 0 trees):
      - Terrain-conforming interlocking concrete paver / asphalt parking apron
      - Granite perimeter curbs (Bordsteine) with -0.45 m ground skirts
      - White painted parking bay stall lines + concrete wheel stops
      - Optional 3-5 bay courtyard garage row (Garagenhof) with opaque matte GarageDoorSteelDE doors
        oriented facing INTO the courtyard apron!
      - Paved courtyard footpaths leading to residential side edges
      - Low neatly trimmed dark-green boundary hedges (Hecken) & warm oak timber fences
      - Compact timber garden shed (Gartenhaus) & 3-bay anthracite waste-bin enclosure!
    """
    cx, cz = float(cy["cx"]), float(cy["cz"])
    L, W, yaw = float(cy["L"]), float(cy["W"]), float(cy["yaw"])
    front_sign = int(cy["front_sign"])  # +1 if +n_world faces access road, -1 if -n_world faces road
    ca, sa = math.cos(yaw), math.sin(yaw)

    # Local courtyard coordinates (su along L, sv along W) where +sv faces the street/access side!
    def cy_world(su, sv):
        v_eff = sv * front_sign
        return (cx + su * ca - v_eff * sa, cz + su * sa + v_eff * ca)

    hl, hw = L * 0.5, W * 0.5
    pave_mat = M["CY_PAVER"] if (idx % 2 == 0) else M["CY_ASPHALT"]

    # 1. Subdivided terrain-conforming courtyard paving apron (2x2 patches so it hugs slopes!)
    n_u = 3 if L >= 14.0 else 2
    n_v = 2
    us = [(-hl + 0.25) + (L - 0.50) * i / n_u for i in range(n_u + 1)]
    vs = [(-hw + 0.25) + (W - 0.50) * j / n_v for j in range(n_v + 1)]
    for i in range(n_u):
        for j in range(n_v):
            p0 = cy_world(us[i], vs[j])
            p1 = cy_world(us[i + 1], vs[j])
            p2 = cy_world(us[i + 1], vs[j + 1])
            p3 = cy_world(us[i], vs[j + 1])
            du = (us[i + 1] - us[i]) / 2.2
            dv = (vs[j + 1] - vs[j]) / 2.2
            _add_terrain_quad(ab, ts, p0, p1, p2, p3, 0.05, [(0, 0), (du, 0), (du, dv), (0, dv)], pave_mat)

    # 2. Granite perimeter curbs (Bordstein) around 3 closed sides + flanking front apron edges
    c_bl = cy_world(-hl + 0.15, -hw + 0.15)
    c_br = cy_world(+hl - 0.15, -hw + 0.15)
    c_tr = cy_world(+hl - 0.15, +hw - 0.15)
    c_tl = cy_world(-hl + 0.15, +hw - 0.15)
    _add_ground_strip_box(ab, ts, c_bl, c_br, 0.22, 0.15, 0.45, M["CURB_GRANITE"], uv=2.0)
    _add_ground_strip_box(ab, ts, c_bl, c_tl, 0.22, 0.15, 0.45, M["CURB_GRANITE"], uv=2.0)
    _add_ground_strip_box(ab, ts, c_br, c_tr, 0.22, 0.15, 0.45, M["CURB_GRANITE"], uv=2.0)
    # Front curb leaves a 4.6 m driveway entrance opening in the center!
    if L >= 8.5:
        _add_ground_strip_box(ab, ts, c_tl, cy_world(-2.35, +hw - 0.15), 0.22, 0.15, 0.45, M["CURB_GRANITE"], uv=2.0)
        _add_ground_strip_box(ab, ts, cy_world(+2.35, +hw - 0.15), c_tr, 0.22, 0.15, 0.45, M["CURB_GRANITE"], uv=2.0)

    # 3. Courtyard Garage Row OR Parking Bays along the rear edge (-hw)
    has_gar = bool(cy.get("has_garage_row", False))
    n_gar = int(cy.get("n_garages", 0))
    if has_gar and n_gar >= 3 and W >= 9.8:
        gar_L = min(L - 4.4, n_gar * 2.90)
        gar_W = 5.20
        # Seat garage row cleanly along the rear edge with generous 0.45 m inset & wide front maneuvering aisle!
        g_wx, g_wz = cy_world(-1.25, -hw + gar_W * 0.5 + 0.45)
        build_garage_structure(
            ab, ts, g_wx, g_wz, gar_L, gar_W, yaw,
            face_sign=front_sign, M=M, seed=900 + idx * 17, n_bays_override=n_gar,
        )
        # Clean bay guide stripes aligned right with garage apron (or opposite visitor bays when W >= 11.8 m!)
        if W >= 11.8:
            n_vis = max(2, min(4, int((L - 5.6) // 2.6)))
            for si in range(n_vis + 1):
                su = -hl + 1.1 + si * 2.50
                if su > hl - 2.4:
                    break
                p0 = cy_world(su - 0.055, +hw - 4.1)
                p1 = cy_world(su + 0.055, +hw - 4.1)
                p2 = cy_world(su + 0.055, +hw - 0.55)
                p3 = cy_world(su - 0.055, +hw - 0.55)
                _add_terrain_quad(ab, ts, p0, p1, p2, p3, 0.075, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
        else:
            # Crisp stall divider stripes aligned directly in front of each garage bay on compact 10 m courts!
            bay_w = gar_L / n_gar
            g_start_u = -1.25 - gar_L * 0.5
            for si in range(n_gar + 1):
                su = g_start_u + si * bay_w
                p0 = cy_world(su - 0.05, -hw + gar_W + 0.75)
                p1 = cy_world(su + 0.05, -hw + gar_W + 0.75)
                p2 = cy_world(su + 0.05, +hw - 0.70)
                p3 = cy_world(su - 0.05, +hw - 0.70)
                _add_terrain_quad(ab, ts, p0, p1, p2, p3, 0.075, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
    else:
        # Dedicated Courtyard Parking Bays along the rear edge with crisp white stall markings & concrete wheel stops!
        n_stalls = max(2, min(6, int((L - 2.6) // 2.55)))
        stall_w = 2.50
        stall_d = min(4.65, W * 0.48)
        start_u = -0.5 * n_stalls * stall_w
        for si in range(n_stalls + 1):
            su = start_u + si * stall_w
            p0 = cy_world(su - 0.06, -hw + 0.45)
            p1 = cy_world(su + 0.06, -hw + 0.45)
            p2 = cy_world(su + 0.06, -hw + 0.45 + stall_d)
            p3 = cy_world(su - 0.06, -hw + 0.45 + stall_d)
            _add_terrain_quad(ab, ts, p0, p1, p2, p3, 0.075, [(0, 0), (1, 0), (1, 1), (0, 1)], M["STRIPE_WHITE"])
            if si < n_stalls:
                # 3D concrete wheel stop bar inside each stall
                ws_a = cy_world(su + 0.38, -hw + 0.92)
                ws_b = cy_world(su + stall_w - 0.38, -hw + 0.92)
                _add_ground_strip_box(ab, ts, ws_a, ws_b, 0.16, 0.13, 0.10, M["CURB_GRANITE"], uv=1.0)

    # 4. Paved Courtyard Footpath (Gehweg) along right side leading to house rear doors
    fp_p0 = cy_world(hl - 1.55, -hw + 0.30)
    fp_p1 = cy_world(hl - 0.30, -hw + 0.30)
    fp_p2 = cy_world(hl - 0.30, +hw - 0.30)
    fp_p3 = cy_world(hl - 1.55, +hw - 0.30)
    _add_terrain_quad(ab, ts, fp_p0, fp_p1, fp_p2, fp_p3, 0.065, [(0, 0), (1, 0), (1, W / 1.8), (0, W / 1.8)], M["CY_PAVER"])

    # 5. Low Trimmed Courtyard Hedges (Hecken, 1.05 m tall — 0 trees!) & Warm Oak Timber Fence
    h_bl = cy_world(-hl - 0.25, -hw - 0.25)
    h_br = cy_world(+hl + 0.25, -hw - 0.25)
    h_tl = cy_world(-hl - 0.25, +hw - 0.30)
    h_tr = cy_world(+hl + 0.25, +hw - 0.30)
    # Left perimeter trimmed hornbeam hedge + rear timber privacy fence
    _add_ground_strip_box(ab, ts, h_bl, h_tl, 0.65, 1.08, 0.45, M["HEDGE"], uv=1.5)
    if not has_gar:
        _add_ground_strip_box(ab, ts, h_bl, h_br, 0.14, 1.48, 0.45, M["OAK"], uv=2.0)
    # Short decorative front flanking hedges beside driveway entrance
    if L >= 10.0:
        _add_ground_strip_box(ab, ts, cy_world(-hl - 0.25, +hw + 0.22), cy_world(-2.70, +hw + 0.22), 0.58, 0.92, 0.45, M["HEDGE"], uv=1.4)
        _add_ground_strip_box(ab, ts, cy_world(+2.70, +hw + 0.22), cy_world(+hl + 0.25, +hw + 0.22), 0.58, 0.92, 0.45, M["HEDGE"], uv=1.4)

    # 6. Garden Shed (Gartenhaus) & 3-Bay Waste-Bin Enclosure (Muelltonnenbox) in right corner!
    if cy.get("has_shed", True) and L >= 11.5:
        sh_wx, sh_wz = cy_world(hl - 1.85, -hw + 1.75)
        u_s, n_s = wing_basis(yaw)
        z_sh = ts.surface_y(sh_wx, sh_wz, mode="max_ground") - ts.anc_y
        sx, sy = world_to_local_xy(ts, sh_wx, sh_wz)
        cs = Vector((sx, sy, 0.0))
        # Timber garden shed with slate gable roof, recessed timber door & -0.9 m foundation skirt
        ab.add_obox(cs, u_s, n_s, -1.15, 1.15, -0.95, 0.95, z_sh - 0.90, z_sh + 2.02, M["SHED_WOOD"], uv=2.2)
        add_pitched_roof(ab, cs, u_s, n_s, 1.15, 0.95, z_sh + 2.02, z_sh + 2.62, M["ROOF_SLATE"], M["SHED_WOOD"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.20, gable_ov=0.16)
        u_sd = u_s if front_sign > 0 else -u_s
        n_sd = n_s if front_sign > 0 else -n_s
        orig_sd = cs + n_sd * 0.95 - u_sd * 1.15
        ab.add_quad(
            orig_sd + u_sd * 0.72 + UP * (z_sh + 0.05) + n_sd * 0.025,
            orig_sd + u_sd * 1.58 + UP * (z_sh + 0.05) + n_sd * 0.025,
            orig_sd + u_sd * 1.58 + UP * (z_sh + 1.86) + n_sd * 0.025,
            orig_sd + u_sd * 0.72 + UP * (z_sh + 1.86) + n_sd * 0.025,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["ENT_DOOR"],
        )

    # 3-Bay Waste-Bin Enclosure (Muelltonnenbox) near front-right footpath corner
    wb_wx, wb_wz = cy_world(hl - 1.35, +hw - 1.15)
    u_w, n_w = wing_basis(yaw)
    z_wb = ts.surface_y(wb_wx, wb_wz, mode="max_ground") - ts.anc_y
    wx_l, wy_l = world_to_local_xy(ts, wb_wx, wb_wz)
    cw = Vector((wx_l, wy_l, 0.0))
    ab.add_obox(cw, u_w, n_w, -1.05, 1.05, -0.45, 0.45, z_wb - 0.60, z_wb + 1.18, M["ANTHRACITE"], uv=1.5)
    ab.add_obox(cw, u_w, n_w, -1.00, 1.00, -0.40, 0.40, z_wb + 1.18, z_wb + 1.24, M["OAK"], uv=1.5)


# ==============================================================================
# SECTOR EXPORT PIPELINE
# ==============================================================================
def build_and_export_sector(sec):
    sid = sec["id"]
    print(f"\n=== Building Sector: {sid} ({len(sec['buildings'])} bldgs, {len(sec['courtyards'])} courtyards) ===")
    _clear_scene()

    anc_x, anc_z = float(sec["anchor"][0]), float(sec["anchor"][1])
    boxes = sec["boxes"]
    roi = (
        min(b[0] for b in boxes) - 35.0,
        max(b[1] for b in boxes) + 35.0,
        min(b[2] for b in boxes) - 35.0,
        max(b[3] for b in boxes) + 35.0,
    )
    ts = fsu.FSBSurfaceSampler(sec["tiles"], anc_x, anc_z, roi=roi, cell_size=4.0)
    mats, M = create_west_ring_materials()
    ab = ArchBuilder()

    for bldg in sec["buildings"]:
        build_single_building(ab, ts, bldg, M)

    for idx, cy in enumerate(sec["courtyards"]):
        build_inner_courtyard(ab, ts, cy, M, idx)

    obj = ab.to_object(sid, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  Mesh built: {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{sid}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{sid}.glb")

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    # Compact & strictly validate: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2!
    orig_sz, final_sz = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.45, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=85,
    )
    print(f"  Exported & Validated: {final_glb}")
    print(f"  Size: raw={orig_sz / (1024 * 1024):.2f} MiB -> final={final_sz / (1024 * 1024):.2f} MiB (limit 3.45 MiB)")
    return {
        "id": sid,
        "glb": final_glb,
        "size_bytes": final_sz,
        "size_mib": round(final_sz / (1024 * 1024), 3),
        "verts": n_verts,
        "polys": n_polys,
        "buildings": len(sec["buildings"]),
        "courtyards": len(sec["courtyards"]),
    }


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Optional CLI filter after "--": build specific sector IDs if passed
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only_ids = set(argv) if argv else None

    results = []
    for sec in data["sectors"]:
        if only_ids and sec["id"] not in only_ids:
            continue
        res = build_and_export_sector(sec)
        results.append(res)

    summary_path = os.path.join(BASE_DIR, "build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=True)
    print("\n=== ALL WEST RING SECTORS BUILT SUCCESSFULLY ===")
    for r in results:
        print(f"  {r['id']:48s} {r['size_mib']:.3f} MiB  bldgs={r['buildings']:3d}  courtyards={r['courtyards']:2d}  polys={r['polys']}")


if __name__ == "__main__":
    main()
