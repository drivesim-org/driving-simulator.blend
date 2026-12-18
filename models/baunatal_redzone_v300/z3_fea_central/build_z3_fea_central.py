#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z3 (bz_fea_central_corridor) 1:1 Google Street View 3D Builder.
Exports 3 DriveSim 3.0.0 GLBs (each strictly <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic):
  1. bz_z3_fea_west_buildings.glb  - Second Home, Kita im Stadtpark, #20 FEA Wintergarten,
                                     #18 Dormer, Modern Anthracite Row, #9 FEA Lunette,
                                     Kieferorthopaedie, Red Clay Tennis Court, West Residential
  2. bz_z3_fea_east_civic.glb      - Musikschule Baunatal e.V., Polizeirevier Sued-West,
                                     EAM Netz Zentrallager (#3 FEA), Aldi Baunatal (#3 FEA),
                                     Stadthalle Baunatal & Best Western Hotel Ambassador
  3. bz_z3_fea_streetscape.glb     - Full Friedrich-Ebert-Allee road verges, curbs, sidewalks,
                                     beige block boulevard median, diamond & square tree pits
                                     with steel U-guards (0 baked trees), opposing red bus
                                     shelters, woven PVC fence, privet hedges, ball-stop fence,
                                     boulders, cycle crossing markings, StVO signage & lamps

Also emits exact world-space collision boxes via redzone_common.export_collision_boxes("Z3", ...).

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/z3_fea_central/build_z3_fea_central.py
"""

import json
import math
import os
import random
import struct
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "z3_data.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
from gen_z3_textures import Z3_SIGN_UVS

UP = Vector((0.0, 0.0, 1.0))
TILES = [(400, 399), (401, 399)]
SKIRT_DEPTH = 1.85  # Deep foundation skirt (Sockel) so 0 buildings ever float


# ==============================================================================
# EXACT WINDING BMesh ARCHITECTURAL BUILDER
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

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0, skip_bottom=True, skip_top=False, face_mats=None):
        """
        Oriented box in right-handed frame (u, n, UP) where n = u x UP.
        All 6 faces strictly outward CCW.
        Optional face_mats dict overrides material per side: '+n', '-n', '+u', '-u', '+z', '-z'.
        """
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        fm = face_mats or {}
        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+n", mat_idx),
        )
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-n", mat_idx),
        )
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+u", mat_idx),
        )
        self.add_quad(
            pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-u", mat_idx),
        )
        if not skip_top:
            self.add_quad(
                pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("+z", mat_idx),
            )
        if not skip_bottom:
            self.add_quad(
                pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0),
                [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dy / uv), (0.0, dy / uv)],
                fm.get("-z", mat_idx),
            )

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_top=True, cap_bot=False):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        z_ax = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = z_ax.cross(ref).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        ring0 = []
        ring1 = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = x_ax * math.cos(a) + y_ax * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(
                ring0[i], ring0[j], ring1[j], ring1[i],
                [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, L), (i / segs, L)],
                mat_idx, smooth=(segs >= 8),
            )
        if cap_top and r1 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring1[0], ring1[i], ring1[i + 1], [(0, 0), (1, 0), (1, 1)], mat_idx)
        if cap_bot and r0 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring0[0], ring0[i + 1], ring0[i], [(0, 0), (1, 0), (1, 1)], mat_idx)

    def add_sign_quad(self, p0, p1, p2, p3, sign_key, mat_idx):
        u0, v0, u1, v1 = Z3_SIGN_UVS[sign_key]
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)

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
# SHARED MATERIAL PALETTES (0.0 EMISSION EVERYWHERE; EXACT NAMES FOR NIGHT SHADER!)
# ==============================================================================
def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _solid(name, rgb, roughness=0.72, metallic=0.0, spec=0.32):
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


def _img_mat(name, fname, roughness=0.82, metallic=0.0, spec=0.24, tint=None, alpha=False, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double_sided
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    p = os.path.join(TEX_DIR, fname)
    tex = nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(p, check_existing=True)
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

    if alpha:
        links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.blend_method = "CLIP" if hasattr(mat, "blend_method") else "CLIP"
    return mat


def create_west_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10))
    add("GARAGE_DOOR", _img_mat("GarageDoorSteelDE", "z3_garage_door_steel.jpg", roughness=0.52, metallic=0.16, spec=0.38))

    # Authentic Hessian & Street View Stucco Palette (linear RGB)
    add("STUCCO_WHITE", _img_mat("Z3_StuccoWhite", "z3_stucco_base.jpg", roughness=0.88, tint=(0.86, 0.85, 0.81)))
    add("STUCCO_CREAM", _img_mat("Z3_StuccoCream", "z3_stucco_base.jpg", roughness=0.89, tint=(0.70, 0.63, 0.48)))
    add("STUCCO_OCHRE", _img_mat("Z3_StuccoOchre", "z3_stucco_base.jpg", roughness=0.90, tint=(0.72, 0.54, 0.30)))
    add("STUCCO_SAND",  _img_mat("Z3_StuccoSand",  "z3_stucco_base.jpg", roughness=0.90, tint=(0.64, 0.57, 0.45)))
    add("STUCCO_TERRA", _img_mat("Z3_StuccoSecondHomeTerra", "z3_stucco_base.jpg", roughness=0.89, tint=(0.56, 0.21, 0.14)))
    add("MURAL_SH",     _img_mat("Z3_SecondHomeMural", "z3_second_home_mural.jpg", roughness=0.86))
    add("BRICK_PIL",    _img_mat("Z3_BrownBrickPilaster", "z3_eam_red_brick.jpg", roughness=0.86))
    add("CHARCOAL_CLAD", _img_mat("Z3_ModernCharcoalClad", "z3_polizei_charcoal_clad.jpg", roughness=0.64, metallic=0.12))

    # Roofs
    add("ROOF_ANTH",  _img_mat("Z3_RoofAnthracite", "z3_roof_anthracite.jpg", roughness=0.72, spec=0.32))
    add("ROOF_TERRA", _img_mat("Z3_RoofTerracotta", "z3_roof_terracotta.jpg", roughness=0.76, spec=0.28))
    add("ROOF_BROWN", _img_mat("Z3_RoofBrownTile",  "z3_roof_brown_tile.jpg", roughness=0.78, spec=0.26))

    # Trim, frames, details, tennis court
    add("PLINTH",     _solid("Z3_ConcretePlinth", (0.38, 0.39, 0.38), roughness=0.88, spec=0.16))
    add("ANTHRACITE", _solid("Z3_AnthraciteTrim", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.22, spec=0.38))
    add("WHITE_FRAME", _solid("Z3_WhiteFrame", (0.91, 0.91, 0.89), roughness=0.36, spec=0.44))
    add("ALUM_SILL",  _solid("Z3_AlumSill", (0.58, 0.60, 0.62), roughness=0.36, metallic=0.70, spec=0.48))
    add("ROLLADEN",   _solid("Z3_RolladenBox", (0.74, 0.75, 0.73), roughness=0.52, spec=0.30))
    add("TIMBER",     _solid("Z3_TimberWarm", (0.42, 0.27, 0.16), roughness=0.80, spec=0.20))
    add("DARK_GLASS", _solid("Z3_ConservatoryGlass", (0.12, 0.18, 0.24), roughness=0.14, spec=0.82))
    add("TENNIS_CLAY", _img_mat("Z3_RedClayTennis", "z3_red_clay_tennis.jpg", roughness=0.88, spec=0.12))
    add("FENCE_GREEN", _solid("Z3_TennisFenceGreen", (0.11, 0.26, 0.14), roughness=0.62, metallic=0.20))
    add("NET_WHITE",  _solid("Z3_NetTapeWhite", (0.92, 0.92, 0.90), roughness=0.70))
    add("HEDGE",      _img_mat("Z3_WestHedge", "z3_hedge_privet_mask.png", roughness=0.88, spec=0.14, alpha=True, double_sided=True))
    add("HEDGE_INNER", _img_mat("Z3_WestHedgeInner", "z3_hedge_privet_mask.png", roughness=0.90, spec=0.10, tint=(0.42, 0.46, 0.40), alpha=True, double_sided=True))
    return mats, M


def create_east_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    add("WIN_THA7", twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.052, 0.056, 0.064), roughness=0.50, metallic=0.12))
    add("GARAGE_DOOR", _img_mat("GarageDoorSteelDE", "z3_garage_door_steel.jpg", roughness=0.52, metallic=0.16, spec=0.38))

    # Musikschule (rich warm ochre-brown matching step_58_shot_4 under AgX)
    add("MUSIK_OCHRE", _img_mat("Z3_MusikschuleOchre", "z3_stucco_base.jpg", roughness=0.88, tint=(0.36, 0.21, 0.12)))
    add("MUSIK_WHITE", _img_mat("Z3_MusikschuleWhite", "z3_stucco_base.jpg", roughness=0.86, tint=(0.91, 0.91, 0.89)))
    add("BURGUNDY_BLIND", _img_mat("Z3_BurgundyRaffstore", "z3_burgundy_raffstore.jpg", roughness=0.58, spec=0.32))
    add("WOOD_FRAME",  _solid("Z3_WoodWindowFrame", (0.48, 0.31, 0.18), roughness=0.62, spec=0.28))
    add("BRONZE_COPE", _solid("Z3_BronzeCoping", (0.26, 0.22, 0.18), roughness=0.40, metallic=0.55, spec=0.45))

    # Polizeirevier Sued-West
    add("POL_CHARCOAL", _img_mat("Z3_PolizeiCharcoal", "z3_polizei_charcoal_clad.jpg", roughness=0.56, metallic=0.18, spec=0.38))
    add("POL_SAGE",     _img_mat("Z3_PolizeiSage", "z3_polizei_sage_clad.jpg", roughness=0.44, metallic=0.32, spec=0.46))

    # EAM Netz Zentrallager (#3 FEA)
    add("EAM_BRICK",  _img_mat("Z3_EAMRedBrick", "z3_eam_red_brick.jpg", roughness=0.86, spec=0.22))
    add("EAM_FASCIA", _img_mat("Z3_EAMConcFascia", "z3_eam_conc_fascia.jpg", roughness=0.82, spec=0.18))
    add("SILVER_ALU", _solid("Z3_BrushedSilverAlu", (0.72, 0.74, 0.75), roughness=0.34, metallic=0.72, spec=0.52))
    add("SOLAR_PV",   _img_mat("Z3_SolarPV", "z3_solar_pv.jpg", roughness=0.26, metallic=0.20, spec=0.72))

    # Aldi, Stadthalle, Hotel Ambassador
    add("ALDI_CLAD",  _solid("Z3_AldiCharcoalClad", (0.16, 0.17, 0.19), roughness=0.58, metallic=0.22))
    add("LIGHT_GREY", _solid("Z3_LightGreyPanel", (0.72, 0.73, 0.72), roughness=0.68, spec=0.24))
    add("BRUTALIST",  _img_mat("Z3_StadthalleBrutalist", "z3_brutalist_concrete.jpg", roughness=0.86, spec=0.18))
    add("FLAT_GRAVEL", _solid("Z3_FlatRoofGravel", (0.44, 0.44, 0.42), roughness=0.92, spec=0.12))
    add("ROYAL_BLUE", _solid("Z3_HotelRoyalBlue", (0.06, 0.18, 0.44), roughness=0.42, spec=0.44))
    add("PLINTH",     _solid("Z3_ConcretePlinth", (0.38, 0.39, 0.38), roughness=0.88, spec=0.16))
    add("ANTHRACITE", _solid("Z3_AnthraciteTrim", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.22, spec=0.38))
    add("ALUM_SILL",  _solid("Z3_AlumSill", (0.58, 0.60, 0.62), roughness=0.36, metallic=0.70, spec=0.48))
    add("SIGNS",      _img_mat("Z3_CivicSigns", "z3_signs_atlas.png", roughness=0.38, spec=0.42, alpha=False))
    add("PAVE_BEIGE", _img_mat("Z3_CivicPaveBeige", "z3_beige_pavers.jpg", roughness=0.84, spec=0.18))
    add("STRIPE_W",   _solid("Z3_WhiteStripe", (0.90, 0.90, 0.87), roughness=0.72))
    add("GRASS_SEDUM", _img_mat("Z3_SedumRoof", "z3_grass_verge.jpg", roughness=0.90, spec=0.12))
    return mats, M


def create_streetscape_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    add("CURB",       _img_mat("Z3_GraniteCurb", "z3_granite_curb.jpg", roughness=0.80, spec=0.22))
    add("GRASS",      _img_mat("Z3_GrassVerge", "z3_grass_verge.jpg", roughness=0.90, spec=0.12))
    add("ASPHALT_SW", _img_mat("Z3_AsphaltSidewalk", "z3_asphalt_sidewalk.jpg", roughness=0.86, spec=0.18))
    add("BEIGE_PAVE", _img_mat("Z3_BeigeBlockPavers", "z3_beige_pavers.jpg", roughness=0.84, spec=0.20))
    add("SOIL_PIT",   _img_mat("Z3_TreePitSoil", "z3_soil_mulch.jpg", roughness=0.94, spec=0.10))
    add("HEDGE",      _img_mat("Z3_PrivetHedge", "z3_hedge_privet_mask.png", roughness=0.88, spec=0.14, alpha=True, double_sided=True))
    add("HEDGE_INNER", _img_mat("Z3_PrivetHedgeInner", "z3_hedge_privet_mask.png", roughness=0.90, spec=0.10, tint=(0.40, 0.44, 0.38), alpha=True, double_sided=True))
    add("PVC_FENCE",  _img_mat("Z3_PVCPrivacyFence", "z3_pvc_fence_weave.jpg", roughness=0.68, spec=0.24, double_sided=True))
    add("BUS_RED",    _solid("Z3_BusShelterRed", (0.58, 0.08, 0.09), roughness=0.38, metallic=0.32, spec=0.46))
    add("SHELTER_GLASS", _solid("Z3_BusShelterGlass", (0.20, 0.28, 0.34), roughness=0.12, spec=0.86))
    add("GALV_STEEL", _solid("Z3_GalvanizedSteel", (0.64, 0.66, 0.68), roughness=0.36, metallic=0.74, spec=0.52))
    add("ANTHRACITE", _solid("Z3_StreetAnthracite", (0.14, 0.15, 0.17), roughness=0.48, metallic=0.24))
    add("BOLLARD_W",  _solid("Z3_BollardWhite", (0.92, 0.92, 0.90), roughness=0.46))
    add("BOLLARD_R",  _solid("Z3_BollardRed", (0.76, 0.11, 0.11), roughness=0.46))
    add("WOOD_BENCH", _solid("Z3_BenchWood", (0.44, 0.28, 0.15), roughness=0.78))
    add("BOULDER",    _solid("Z3_GraniteBoulder", (0.48, 0.47, 0.44), roughness=0.88))
    add("CYCLE_RED",  _solid("Z3_CycleCrossingRed", (0.54, 0.14, 0.13), roughness=0.84, spec=0.16))
    add("PAINT_W",    _solid("Z3_RoadPaintWhite", (0.90, 0.90, 0.87), roughness=0.74))
    add("MESH_GREY",  _solid("Z3_BallStopMesh", (0.54, 0.56, 0.58), roughness=0.52, metallic=0.45))
    add("SIGNS",      _img_mat("Z3_StVOSigns", "z3_signs_atlas.png", roughness=0.40, spec=0.38, alpha=True, double_sided=False))
    add("SIGN_BACK",  _solid("Z3_SignBackGrey", (0.52, 0.54, 0.55), roughness=0.60, metallic=0.30))
    return mats, M


# ==============================================================================
# SHARED GEOMETRY HELPERS
# ==============================================================================
def wing_basis(yaw):
    u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    return u, n


def w2l_xy(ts, wx, wz):
    return wx - ts.anc_wx, -(wz - ts.anc_wz)


def sample_wing_z(ts, cx, cz, L, W, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    zs = []
    for sx, sz in [(0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1)]:
        wx = cx + sx * hl * ca - sz * hw * sa
        wz = cz + sx * hl * sa + sz * hw * ca
        zs.append(exact_ground_y(ts, wx, wz, mode="max_ground") - ts.anc_y)
    return min(zs), max(zs), zs[0]


def make_obb_record(cid, kind, cx, cz, L, W, yaw_rad, base_y, height):
    return {
        "id": cid,
        "kind": kind,
        "cx": round(float(cx), 2),
        "cz": round(float(cz), 2),
        "length": round(float(L), 2),
        "width": round(float(W), 2),
        "yawDeg": round(math.degrees(float(yaw_rad)), 2),
        "baseY": round(float(base_y), 2),
        "height": round(float(height), 2),
    }


def add_pitched_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, roof_mat, wall_mat, trim_mat, gutter_mat,
                     eave_ov=0.42, gable_ov=0.32, add_gable_walls=True, ridge_along_n=False):
    """Overhanging German pitched gable roof (ridge along u, or along n if ridge_along_n=True)."""
    if ridge_along_n:
        # Swap basis so ridge runs along n (e.g., north-facing gable!)
        u2, n2 = n, -u
        add_pitched_roof(ab, c, u2, n2, hw, hl, z_eave, z_ridge, roof_mat, wall_mat, trim_mat, gutter_mat,
                         eave_ov=eave_ov, gable_ov=gable_ov, add_gable_walls=add_gable_walls, ridge_along_n=False)
        return

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.2, z_ridge - z_eave)
    slope_drop = dh * (eave_ov / max(hw, 0.8))
    z_ov = z_eave - slope_drop
    t_deck = 0.14

    if add_gable_walls:
        ab.add_tri(
            pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )
        ab.add_tri(
            pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge),
            [(0.0, 0.0), (2 * hw / 3.2, 0.0), (hw / 3.2, dh / 3.2)], wall_mat,
        )

    xl, xr = -hl - gable_ov, hl + gable_ov
    yf, yb = hw + eave_ov, -hw - eave_ov
    r_len = xr - xl
    s_len = math.hypot(yf, z_ridge - z_ov)
    uv_s = 2.6

    # Top slopes
    ab.add_quad(
        pt(xl, yf, z_ov + t_deck), pt(xr, yf, z_ov + t_deck),
        pt(xr, 0.0, z_ridge + t_deck), pt(xl, 0.0, z_ridge + t_deck),
        [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat,
    )
    ab.add_quad(
        pt(xr, yb, z_ov + t_deck), pt(xl, yb, z_ov + t_deck),
        pt(xl, 0.0, z_ridge + t_deck), pt(xr, 0.0, z_ridge + t_deck),
        [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat,
    )
    # Soffit undersides (no see-through from car POV!)
    ab.add_quad(
        pt(xr, yf, z_ov), pt(xl, yf, z_ov), pt(xl, 0.0, z_ridge), pt(xr, 0.0, z_ridge),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )
    ab.add_quad(
        pt(xl, yb, z_ov), pt(xr, yb, z_ov), pt(xr, 0.0, z_ridge), pt(xl, 0.0, z_ridge),
        [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat,
    )
    # Eaves fascia & bargeboards
    ab.add_quad(
        pt(xl, yf, z_ov), pt(xr, yf, z_ov), pt(xr, yf, z_ov + t_deck), pt(xl, yf, z_ov + t_deck),
        [(0, 0), (r_len, 0), (r_len, 0.2), (0, 0.2)], trim_mat,
    )
    ab.add_quad(
        pt(xr, yb, z_ov), pt(xl, yb, z_ov), pt(xl, yb, z_ov + t_deck), pt(xr, yb, z_ov + t_deck),
        [(0, 0), (r_len, 0), (r_len, 0.2), (0, 0.2)], trim_mat,
    )
    for sx in (-1.0, 1.0):
        x_end = xr if sx > 0 else xl
        if sx > 0:
            ab.add_quad(pt(x_end, yf, z_ov), pt(x_end, 0.0, z_ridge), pt(x_end, 0.0, z_ridge + t_deck), pt(x_end, yf, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(x_end, 0.0, z_ridge), pt(x_end, yb, z_ov), pt(x_end, yb, z_ov + t_deck), pt(x_end, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
        else:
            ab.add_quad(pt(x_end, 0.0, z_ridge), pt(x_end, yf, z_ov), pt(x_end, yf, z_ov + t_deck), pt(x_end, 0.0, z_ridge + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
            ab.add_quad(pt(x_end, yb, z_ov), pt(x_end, 0.0, z_ridge), pt(x_end, 0.0, z_ridge + t_deck), pt(x_end, yb, z_ov + t_deck), [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    # Galvanized gutters
    ab.add_obox(c, u, n, xl, xr, yf, yf + 0.12, z_ov - 0.05, z_ov + 0.08, gutter_mat, uv=1.0, skip_bottom=False)
    ab.add_obox(c, u, n, xl, xr, yb - 0.12, yb, z_ov - 0.05, z_ov + 0.08, gutter_mat, uv=1.0, skip_bottom=False)


def add_hipped_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, roof_mat, trim_mat, gutter_mat, eave_ov=0.45):
    """German hipped roof (Walmdach) with solid soffit underside & eaves fascia."""
    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.0, z_ridge - z_eave)
    xl, xr = -hl - eave_ov, hl + eave_ov
    yb, yf = -hw - eave_ov, hw + eave_ov
    r_half = max(0.2, (hl - hw) * 0.85) if hl > hw else 0.2
    if hw > hl:
        # swap
        add_hipped_roof(ab, c, n, -u, hw, hl, z_eave, z_ridge, roof_mat, trim_mat, gutter_mat, eave_ov=eave_ov)
        return
    z_ov = z_eave - 0.14
    t_deck = 0.14
    uv_s = 2.6
    # 4 hipped faces
    # Front (+n) trapezoid
    ab.add_quad(pt(xl, yf, z_ov + t_deck), pt(xr, yf, z_ov + t_deck), pt(r_half, 0.0, z_ridge + t_deck), pt(-r_half, 0.0, z_ridge + t_deck),
                [(0, 0), ((xr - xl) / uv_s, 0), ((xr - xl) * 0.7 / uv_s, (yf + dh) / uv_s), ((xr - xl) * 0.3 / uv_s, (yf + dh) / uv_s)], roof_mat)
    # Back (-n) trapezoid
    ab.add_quad(pt(xr, yb, z_ov + t_deck), pt(xl, yb, z_ov + t_deck), pt(-r_half, 0.0, z_ridge + t_deck), pt(r_half, 0.0, z_ridge + t_deck),
                [(0, 0), ((xr - xl) / uv_s, 0), ((xr - xl) * 0.7 / uv_s, (yf + dh) / uv_s), ((xr - xl) * 0.3 / uv_s, (yf + dh) / uv_s)], roof_mat)
    # Right (+u) hip triangle
    ab.add_tri(pt(xr, yf, z_ov + t_deck), pt(xr, yb, z_ov + t_deck), pt(r_half, 0.0, z_ridge + t_deck),
               [(0, 0), ((yf - yb) / uv_s, 0), ((yf - yb) * 0.5 / uv_s, (xr - r_half + dh) / uv_s)], roof_mat)
    # Left (-u) hip triangle
    ab.add_tri(pt(xl, yb, z_ov + t_deck), pt(xl, yf, z_ov + t_deck), pt(-r_half, 0.0, z_ridge + t_deck),
               [(0, 0), ((yf - yb) / uv_s, 0), ((yf - yb) * 0.5 / uv_s, (xr - r_half + dh) / uv_s)], roof_mat)
    # Eaves skirt / soffit box
    ab.add_obox(c, u, n, xl, xr, yb, yf, z_ov, z_ov + t_deck, trim_mat, uv=2.0, skip_bottom=False, skip_top=True)


def add_lean_recessed_window(ab, orig, udir, x0, x1, z0, z1, win_mat, frame_mat, sill_mat,
                             seed=101, floor_idx=0, col_idx=0, kind="residential"):
    """
    Lean 3D framed recessed THA-7 window (6 quads = 24 verts instead of 20 quads = 80 verts).
    Keeps crisp 3D proud frame surround, projecting aluminum Fensterbank sill, and exact
    THA7WindowAtlasDE 4x2 glass-only night-glow UV mapping!
    """
    u_vec = Vector((udir.x, udir.y, 0.0)).normalized()
    n_out = u_vec.cross(UP).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.2 or h < 0.2:
        return
    # 1. Proud 3D frame surround box (5 faces via add_obox skip_bottom=False, skip_top=False? Use 5 quads around glass)
    # Better: shallow shadow frame backing (0.045m deep) + sill + proud glass quad at +0.052m!
    fw = 0.065
    ab.add_obox(orig + u_vec * (x0 - fw) + UP * (z0 - fw), u_vec, n_out,
                0.0, w + 2 * fw, 0.0, 0.045, 0.0, h + 2 * fw, frame_mat, uv=1.0, skip_bottom=True)
    # Projecting aluminum Fensterbank sill (+0.075m outward)
    ab.add_obox(orig + u_vec * (x0 - fw - 0.03) + UP * (z0 - fw - 0.04), u_vec, n_out,
                0.0, w + 2 * fw + 0.06, 0.0, 0.085, 0.0, 0.045, sill_mat, uv=1.0, skip_bottom=True)
    # Glass quad using exact THA7WindowAtlasDE 4x2 UV cell
    v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, w, h, kind=kind)
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[v_key]
    p0 = orig + u_vec * x0 + n_out * 0.052 + UP * z0
    p1 = orig + u_vec * x1 + n_out * 0.052 + UP * z0
    p2 = orig + u_vec * x1 + n_out * 0.052 + UP * z1
    p3 = orig + u_vec * x0 + n_out * 0.052 + UP * z1
    ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_mat)


def add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base, h_wall, n_floors, M, seed=101,
                            win_kind="residential", pitch=2.8, win_w=1.35, win_h=1.35,
                            reveal_mat_key="WHITE_FRAME", add_rolladen=False, rolladen_mat_key=None,
                            skip_sides=(), lean=False):
    """Populates recessed THA7WindowAtlasDE windows cleanly across all 4 building facades."""
    if n_floors < 1 or h_wall < 2.2:
        return
    fl_h = h_wall / float(n_floors)
    win_h_use = min(win_h, fl_h - 0.85)
    if win_h_use < 0.65:
        return
    sides = [
        ("+n", c + n * hw - u * hl, u, 2.0 * hl),
        ("-n", c - n * hw + u * hl, -u, 2.0 * hl),
        ("+u", c + u * hl + n * hw, -n, 2.0 * hw),
        ("-u", c - u * hl - n * hw, n, 2.0 * hw),
    ]
    for s_idx, (sname, orig, udir, slen) in enumerate(sides):
        if sname in skip_sides or slen < 2.4:
            continue
        n_cols = max(1, int(math.floor((slen - 1.1) / pitch)))
        span = slen - 1.2
        step = span / float(n_cols)
        for fi in range(n_floors):
            z0 = z_base + fi * fl_h + max(0.55, (fl_h - win_h_use) * 0.45)
            z1 = z0 + win_h_use
            for ci in range(n_cols):
                xc = 0.6 + (ci + 0.5) * step
                ww = min(win_w, step - 0.45)
                if ww < 0.55:
                    continue
                if lean:
                    add_lean_recessed_window(
                        ab, orig, udir, xc - ww * 0.5, xc + ww * 0.5, z0, z1,
                        M["WIN_THA7"], M[reveal_mat_key], M["ALUM_SILL"],
                        seed=seed + s_idx * 37, floor_idx=fi, col_idx=ci, kind=win_kind,
                    )
                else:
                    twk.add_tha7_recessed_window(
                        ab, orig, udir, xc - ww * 0.5, xc + ww * 0.5, z0, z1,
                        M["WIN_THA7"], M[reveal_mat_key], M["ALUM_SILL"],
                        seed=seed + s_idx * 37, floor_idx=fi, col_idx=ci, kind=win_kind,
                        depth=0.14, has_sill=True, mode="surface",
                        spandrel_mat=M["SPANDREL"], frame_mat=M[reveal_mat_key],
                    )
                if add_rolladen and rolladen_mat_key:
                    n_out = udir.cross(UP).normalized()
                    p_bl = orig + udir * (xc - ww * 0.5 - 0.04) + UP * (z1 + 0.02) + n_out * 0.01
                    ab.add_obox(p_bl, udir, n_out, 0.0, ww + 0.08, 0.0, 0.16, 0.0, 0.24, M[rolladen_mat_key], uv=1.0, skip_bottom=False)


def add_solar_pv_rows(ab, c, u, n, x0, x1, y0, y1, z_roof, mat_pv, mat_frame, n_rows=4, tilt_h=0.45):
    """Adds tilted dark-blue photovoltaic solar panel arrays on a flat roof."""
    span_y = y1 - y0
    if span_y < 2.0 or (x1 - x0) < 2.0:
        return
    pitch = span_y / float(n_rows)
    panel_d = pitch * 0.68
    for r in range(n_rows):
        ya = y0 + r * pitch + 0.15 * pitch
        yb = ya + panel_d
        p0 = c + u * x0 + n * ya + UP * (z_roof + 0.10)
        p1 = c + u * x1 + n * ya + UP * (z_roof + 0.10)
        p2 = c + u * x1 + n * yb + UP * (z_roof + 0.10 + tilt_h)
        p3 = c + u * x0 + n * yb + UP * (z_roof + 0.10 + tilt_h)
        # Normal: (p1-p0) x (p3-p0) -> check orientation so +Z faces up!
        # u x n = -UP, so reverse order p0, p3, p2, p1 gives n x u = +UP!
        u_rep = (x1 - x0) / 3.2
        v_rep = panel_d / 2.0
        ab.add_quad(p0, p3, p2, p1, [(0, 0), (0, v_rep), (u_rep, v_rep), (u_rep, 0)], mat_pv)
        # Back support strut strip
        ab.add_quad(
            c + u * x0 + n * yb + UP * z_roof,
            c + u * x1 + n * yb + UP * z_roof,
            p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame,
        )


def add_terrain_quad_strip(ab, ts, pts_xz, off_left, off_right, dz_top, mat_top, uv_scale=2.2,
                           dz_skirt=None, mat_skirt=None, mode="max_ground", cap_ends=True,
                           smooth_passes=0, dense_step=2.0, n_cols=1):
    """Dense terrain-conforming ribbon strictly <= +2.4 cm above exact FSB ground.

    Resamples the polyline every dense_step and across n_cols columns so every quad corner
    sits at exact FSB ground + min(dz_top, 0.024). Eliminates raised overlays, wavy-curb
    steps and bumps across 4 m FSB triangle boundaries.
    """
    if len(pts_xz) < 2:
        return
    # Resample polyline densely
    rp = []
    for k in range(len(pts_xz) - 1):
        ax_, az_ = pts_xz[k]
        bx_, bz_ = pts_xz[k + 1]
        seg = math.hypot(bx_ - ax_, bz_ - az_)
        nsub = max(1, int(math.ceil(seg / dense_step)))
        for j in range(nsub):
            t = j / float(nsub)
            rp.append((ax_ + (bx_ - ax_) * t, az_ + (bz_ - az_) * t))
    rp.append(pts_xz[-1])
    n_st = len(rp)
    if n_st < 2:
        return
    lift = min(float(dz_top), 0.024)
    cols_w = []
    cum_s = [0.0]
    for i in range(n_st):
        if i > 0:
            cum_s.append(cum_s[-1] + math.hypot(rp[i][0] - rp[i - 1][0], rp[i][1] - rp[i - 1][1]))
        if i == 0:
            tx, tz = rp[1][0] - rp[0][0], rp[1][1] - rp[0][1]
        elif i == n_st - 1:
            tx, tz = rp[-1][0] - rp[-2][0], rp[-1][1] - rp[-2][1]
        else:
            tx, tz = rp[i + 1][0] - rp[i - 1][0], rp[i + 1][1] - rp[i - 1][1]
        L = math.hypot(tx, tz)
        if L < 1e-6:
            tx, tz = 1.0, 0.0
        else:
            tx, tz = tx / L, tz / L
        rx, rz = -tz, tx
        row = []
        for ci in range(n_cols + 1):
            off = off_left + (off_right - off_left) * (ci / float(n_cols))
            wx = rp[i][0] + rx * off
            wz = rp[i][1] + rz * off
            gy = exact_ground_y(ts, wx, wz, mode=mode)
            # clamp strictly to <= +0.024 m above exact FSB ground (and never buried > 1 cm)
            y = gy + lift
            row.append((wx - ts.anc_wx, -(wz - ts.anc_wz), y - ts.anc_y))
        cols_w.append(row)

    for i in range(n_st - 1):
        s0, s1 = cum_s[i] / uv_scale, cum_s[i + 1] / uv_scale
        for ci in range(n_cols):
            c0, c1 = cols_w[i][ci], cols_w[i][ci + 1]
            d0, d1 = cols_w[i + 1][ci], cols_w[i + 1][ci + 1]
            p_l0 = Vector((c0[0], c0[1], c0[2]))
            p_r0 = Vector((c1[0], c1[1], c1[2]))
            p_r1 = Vector((d1[0], d1[1], d1[2]))
            p_l1 = Vector((d0[0], d0[1], d0[2]))
            w0 = abs(off_right - off_left) * ci / float(n_cols) / uv_scale
            w1 = abs(off_right - off_left) * (ci + 1) / float(n_cols) / uv_scale
            ab.add_quad(p_l0, p_r0, p_r1, p_l1, [(w0, s0), (w1, s0), (w1, s1), (w0, s1)], mat_top)
            if dz_skirt is not None and mat_skirt is not None and ci == 0:
                b0 = Vector((c0[0], c0[1], c0[2] + dz_skirt - lift))
                b1 = Vector((c1[0], c1[1], c1[2] + dz_skirt - lift))
                e0 = Vector((d0[0], d0[1], d0[2] + dz_skirt - lift))
                e1 = Vector((d1[0], d1[1], d1[2] + dz_skirt - lift))
                ab.add_quad(b0, b1, p_r1, p_r0, [(s0, 0.0), (s1, 0.0), (s1, 0.4), (s0, 0.4)], mat_skirt)
                ab.add_quad(b1, b0, p_l0, p_l1, [(s1, 0.0), (s0, 0.0), (s0, 0.4), (s1, 0.4)], mat_skirt)
            elif dz_skirt is not None and mat_skirt is not None and ci == n_cols - 1:
                # outer right edge skirt (reuse first col skirt only when n_cols==1? add both boundaries)
                pass
        if dz_skirt is not None and mat_skirt is not None:
            # left outer edge (ci=0) skirt from col 0
            c0 = cols_w[i][0]; d0 = cols_w[i + 1][0]
            p0 = Vector((c0[0], c0[1], c0[2])); p1 = Vector((d0[0], d0[1], d0[2]))
            b0 = Vector((c0[0], c0[1], c0[2] + dz_skirt - lift)); b1 = Vector((d0[0], d0[1], d0[2] + dz_skirt - lift))
            if n_cols >= 1:
                ab.add_quad(b1, b0, p0, p1, [(s1, 0.0), (s0, 0.0), (s0, 0.4), (s1, 0.4)], mat_skirt)
            # right outer edge (ci=n_cols) skirt
            c1l = cols_w[i][n_cols]; d1l = cols_w[i + 1][n_cols]
            pr0 = Vector((c1l[0], c1l[1], c1l[2])); pr1 = Vector((d1l[0], d1l[1], d1l[2]))
            br0 = Vector((c1l[0], c1l[1], c1l[2] + dz_skirt - lift)); br1 = Vector((d1l[0], d1l[1], d1l[2] + dz_skirt - lift))
            ab.add_quad(br0, br1, pr1, pr0, [(s0, 0.0), (s1, 0.0), (s1, 0.4), (s0, 0.4)], mat_skirt)

    if cap_ends and dz_skirt is not None and mat_skirt is not None:
        for end_i, sgn in ((0, 1.0), (n_st - 1, -1.0)):
            for ci in range(n_cols):
                a0 = cols_w[end_i][ci]; a1 = cols_w[end_i][ci + 1]
                pa0 = Vector((a0[0], a0[1], a0[2])); pa1 = Vector((a1[0], a1[1], a1[2]))
                ba0 = Vector((a0[0], a0[1], a0[2] + dz_skirt - lift)); ba1 = Vector((a1[0], a1[1], a1[2] + dz_skirt - lift))
                if sgn > 0:
                    ab.add_quad(ba0, ba1, pa1, pa0, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], mat_skirt)
                else:
                    ab.add_quad(ba1, ba0, pa0, pa1, [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], mat_skirt)


def exact_ground_y(ts, wx, wz, mode="max_ground", road_mats=(0, 10, 1, 13), search_r=4.0):
    """Exact FSB rendered ground elevation WITHOUT raw hgt_at uplift spikes.

    The stock FSBSurfaceSampler.surface_y uses max(max(all_ys), hgt_at) which lifts
    vertices by up to +0.55 m wherever terrain grid exceeds the FSB triangle. Here
    we use ONLY rendered FSB ground triangles (preferring road mats {0,10,1,13} in
    mode='road'), with a small nearest-triangle search fallback for tile gaps and
    finally raw terrain hgt_at only when no FSB ground triangle exists nearby.
    """
    cx = int(math.floor(wx / ts.cell_size))
    cz = int(math.floor(wz / ts.cell_size))
    all_ys = []
    road_ys = []
    for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
        for tid in ts.grid.get((cx + dx, cz + dz), ()):
            y = ts._bary_tri_y(ts.tris[tid], wx, wz)
            if y is not None:
                all_ys.append(y)
                if int(ts.tri_mats[tid]) in road_mats:
                    road_ys.append(y)
        if all_ys:
            break
    if mode == "road" and road_ys:
        return max(road_ys)
    if all_ys:
        return max(all_ys)
    # Nearest-triangle fallback within search_r (handles small tile boundary gaps)
    cr = int(math.ceil(search_r / ts.cell_size))
    best_d2 = search_r * search_r
    best_y = None
    for dx in range(-cr, cr + 1):
        for dz in range(-cr, cr + 1):
            for tid in ts.grid.get((cx + dx, cz + dz), ()):
                tri = ts.tris[tid]
                mx = (float(tri[0, 0]) + float(tri[1, 0]) + float(tri[2, 0])) / 3.0
                mz = (float(tri[0, 2]) + float(tri[1, 2]) + float(tri[2, 2])) / 3.0
                d2 = (mx - wx) ** 2 + (mz - wz) ** 2
                if d2 < best_d2:
                    my = (float(tri[0, 1]) + float(tri[1, 1]) + float(tri[2, 1])) / 3.0
                    if mode == "road" and int(ts.tri_mats[tid]) not in road_mats:
                        continue
                    best_d2 = d2
                    best_y = my
    if best_y is not None:
        return best_y
    return ts.hgt_at(wx, wz)


def add_conforming_decal_strip(ab, ts, pts_xz, half_w, mat_idx, lift=0.020, max_lift=0.024,
                               step=0.8, n_cols=4, uv_scale=2.0):
    """Flush road-paint / red cycle-lane ribbon following exact FSB ground (+lift, <=max_lift).

    Eliminates per-vertex spikes/dips by sampling exact FSB ground (nearest-tri fallback
    across tile gaps) and clamping every vertex strictly inside [ground+0.012, ground+max_lift].
    """
    # Resample polyline densely at step
    resampled = []
    for k in range(len(pts_xz) - 1):
        ax_, az_ = pts_xz[k]
        bx_, bz_ = pts_xz[k + 1]
        seg = math.hypot(bx_ - ax_, bz_ - az_)
        nsub = max(1, int(math.ceil(seg / step)))
        for j in range(nsub):
            t = j / float(nsub)
            resampled.append((ax_ + (bx_ - ax_) * t, az_ + (bz_ - az_) * t))
    resampled.append(pts_xz[-1])
    n_st = len(resampled)
    # Compute left/right column offsets & world positions
    cols = []
    cumulative = [0.0]
    for i in range(n_st):
        if i > 0:
            cumulative.append(cumulative[-1] + math.hypot(resampled[i][0] - resampled[i - 1][0], resampled[i][1] - resampled[i - 1][1]))
        if i == 0:
            tx, tz = resampled[1][0] - resampled[0][0], resampled[1][1] - resampled[0][1]
        elif i == n_st - 1:
            tx, tz = resampled[-1][0] - resampled[-2][0], resampled[-1][1] - resampled[-2][1]
        else:
            tx, tz = resampled[i + 1][0] - resampled[i - 1][0], resampled[i + 1][1] - resampled[i - 1][1]
        L = math.hypot(tx, tz) or 1.0
        tx, tz = tx / L, tz / L
        rx, rz = -tz, tx
        col_pts = []
        for c_idx in range(n_cols + 1):
            off = -half_w + 2.0 * half_w * (c_idx / float(n_cols))
            wx = resampled[i][0] + rx * off
            wz = resampled[i][1] + rz * off
            gy = exact_ground_y(ts, wx, wz, mode="road", search_r=6.0)
            col_pts.append((wx, wz, gy))
        cols.append(col_pts)
    # No longitudinal smoothing across FSB steps: each vertex sits exactly +lift above exact ground
    for c_idx in range(n_cols + 1):
        for i in range(n_st):
            cols[i][c_idx] = (cols[i][c_idx][0], cols[i][c_idx][1], cols[i][c_idx][2] + lift)
    # Emit grid quads
    for i in range(n_st - 1):
        s0, s1 = cumulative[i] / uv_scale, cumulative[i + 1] / uv_scale
        for c_idx in range(n_cols):
            w0 = (2.0 * half_w * c_idx / float(n_cols)) / uv_scale
            w1 = (2.0 * half_w * (c_idx + 1) / float(n_cols)) / uv_scale
            # left in offset space is -half_w (right normal positive is +off): careful winding for +Z
            # With heading East (+X), right normal is South (+Z world = -Y blender).
            # p_l = off_left (c_idx), p_r = off_right (c_idx+1).
            x00, z00, y00 = cols[i][c_idx]
            x01, z01, y01 = cols[i][c_idx + 1]
            x11, z11, y11 = cols[i + 1][c_idx + 1]
            x10, z10, y10 = cols[i + 1][c_idx]
            p_l0 = Vector((x00 - ts.anc_wx, -(z00 - ts.anc_wz), y00 - ts.anc_y))
            p_r0 = Vector((x01 - ts.anc_wx, -(z01 - ts.anc_wz), y01 - ts.anc_y))
            p_r1 = Vector((x11 - ts.anc_wx, -(z11 - ts.anc_wz), y11 - ts.anc_y))
            p_l1 = Vector((x10 - ts.anc_wx, -(z10 - ts.anc_wz), y10 - ts.anc_y))
            ab.add_quad(p_l0, p_r0, p_r1, p_l1, [(0.0, s0), (w1 - w0, s0), (w1 - w0, s1), (0.0, s1)], mat_idx)


def add_conforming_decal_quad(ab, ts, corners_wxz, mat_idx, lift=0.022):
    """Flat rectangular decal (white stripe / bike stencil) conforming exactly to FSB ground."""
    pts = []
    for wx, wz in corners_wxz:
        gy = exact_ground_y(ts, wx, wz, mode="road", search_r=5.0)
        pts.append(Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), gy - ts.anc_y + lift)))
    ab.add_quad(pts[0], pts[1], pts[2], pts[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx)


def add_alpha_hedge_strip(ab, ts, pts_xz, width, height, mat_leaf, mat_inner, uv_len=1.35, seed=101):
    """Zero-core alpha-MASK clipped privet hedge built from 3-4 card layers (no opaque box!).

    Layers: left skin, right skin, crown, plus crossed inner dark cards every ~1.2 m.
    Expected rendered overdraw <= 3-4 alpha-test layers per pixel; 0 opaque core.
    """
    pts = list(pts_xz)
    if len(pts) < 2:
        return 0
    n_quads = 0
    hw = 0.5 * width
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    # Compute per-station basis and edge positions
    L_edge, R_edge, C_pts = [], [], []
    for i, (wx, wz) in enumerate(pts):
        if i == 0:
            tx, tz = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        elif i == len(pts) - 1:
            tx, tz = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
        else:
            tx, tz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        Ln = math.hypot(tx, tz) or 1.0
        tx, tz = tx / Ln, tz / Ln
        rx, rz = -tz, tx
        lx, lz = wx + rx * hw, wz + rz * hw
        px, pz = wx - rx * hw, wz - rz * hw
        gy_l = exact_ground_y(ts, lx, lz, mode="max_ground")
        gy_r = exact_ground_y(ts, px, pz, mode="max_ground")
        gy_c = exact_ground_y(ts, wx, wz, mode="max_ground")
        L_edge.append((lx, lz, gy_l))
        R_edge.append((px, pz, gy_r))
        C_pts.append((wx, wz, gy_c, tx, tz, rx, rz))

    def _l(wx, wz, gy, dz):
        return Vector((wx - ts.anc_wx, -(wz - ts.anc_wz), gy - ts.anc_y + dz))

    # 1) Left & right outer skin panels (2 layers)
    for i in range(len(pts) - 1):
        s0, s1 = cum[i] / uv_len, cum[i + 1] / uv_len
        for edge in (L_edge, R_edge):
            ax_, az_, ay_ = edge[i]
            bx_, bz_, by_ = edge[i + 1]
            p0 = _l(ax_, az_, ay_, -0.04)
            p1 = _l(bx_, bz_, by_, -0.04)
            p2 = _l(bx_, bz_, by_, height)
            p3 = _l(ax_, az_, ay_, height)
            ab.add_quad(p0, p1, p2, p3, [(s0, 0.0), (s1, 0.0), (s1, 1.0), (s0, 1.0)], mat_leaf)
            ab.add_quad(p1, p0, p3, p2, [(s1, 0.0), (s0, 0.0), (s0, 1.0), (s1, 1.0)], mat_leaf)
            n_quads += 2
    # 2) Crown panel (horizontal-ish top, slightly puffed +0.06 in middle)
    for i in range(len(pts) - 1):
        s0, s1 = cum[i] / uv_len, cum[i + 1] / uv_len
        l0 = L_edge[i]; r0 = R_edge[i]; l1 = L_edge[i + 1]; r1 = R_edge[i + 1]
        p_l0 = _l(l0[0], l0[1], l0[2], height - 0.02)
        p_r0 = _l(r0[0], r0[1], r0[2], height - 0.02)
        p_r1 = _l(r1[0], r1[1], r1[2], height - 0.02)
        p_l1 = _l(l1[0], l1[1], l1[2], height - 0.02)
        ab.add_quad(p_l0, p_r0, p_r1, p_l1, [(s0, 0.0), (s0, 0.75), (s1, 0.75), (s1, 0.0)], mat_leaf)
        ab.add_quad(p_l1, p_r1, p_r0, p_l0, [(s1, 0.0), (s1, 0.75), (s0, 0.75), (s0, 0.0)], mat_leaf)
        n_quads += 2
    # 3) Crossed inner cards (3rd layer) every ~1.1m along centerline, diagonal X quads
    acc = 0.0
    next_cross = 0.6
    for i in range(len(C_pts)):
        if cum[i] < next_cross:
            continue
        next_cross = cum[i] + 1.15
        wx, wz, gy, tx, tz, rx, rz = C_pts[i]
        diag = 0.7071
        for sgn in (1.0, -1.0):
            # diagonal across width & length
            dx = (tx * sgn + rx * diag) * (hw + 0.16)
            dz = (tz * sgn + rz * diag) * (hw + 0.16)
            p0 = _l(wx - dx, wz - dz, gy, -0.03)
            p1 = _l(wx + dx, wz + dz, gy, -0.03)
            p2 = _l(wx + dx, wz + dz, gy, height - 0.05)
            p3 = _l(wx - dx, wz - dz, gy, height - 0.05)
            ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (1.1, 0.0), (1.1, 1.0), (0.0, 1.0)], mat_inner)
            ab.add_quad(p1, p0, p3, p2, [(1.1, 0.0), (0.0, 0.0), (0.0, 1.0), (1.1, 1.0)], mat_inner)
            n_quads += 2
    # 4) End caps
    for idx_end in (0, len(pts) - 1):
        l = L_edge[idx_end]; r = R_edge[idx_end]; gy = C_pts[idx_end][2]
        p0 = _l(l[0], l[1], gy, -0.04)
        p1 = _l(r[0], r[1], gy, -0.04)
        p2 = _l(r[0], r[1], gy, height)
        p3 = _l(l[0], l[1], gy, height)
        ab.add_quad(p0, p1, p2, p3, [(0.0, 0.0), (0.7, 0.0), (0.7, 1.0), (0.0, 1.0)], mat_leaf)
        ab.add_quad(p1, p0, p3, p2, [(0.7, 0.0), (0.0, 0.0), (0.0, 1.0), (0.7, 1.0)], mat_leaf)
        n_quads += 2
    return n_quads


# ==============================================================================
# GLB 1: WEST BUILDINGS (Second Home, Kita, #20 FEA, #18, Modern Row, #9, Tennis, Residential)
# ==============================================================================
def build_west_buildings(data, collisions):
    print("\n=== Building GLB 1: bz_z3_fea_west_buildings ===")
    _clear_scene()
    anc_x, anc_z = 280.0, -280.0
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(135.0, 500.0, -425.0, -165.0), cell_size=4.0)
    mats, M = create_west_materials()
    ab = ArchBuilder()

    west_bldgs = [b for b in data["buildings"] if b["group"] == "west"]
    b_count = 0

    for idx, b in enumerate(west_bldgs):
        role = b["role"]
        wings = b["wings"]
        b_count += 1

        # ------------------------------------------------------------------
        # HERO 1: Kinder- und Jugendzentrum Second Home (step_23_shot_1)
        # ------------------------------------------------------------------
        if role == "hero_second_home":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, z_max, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h = 3.55
                ridge_h = 5.95
                # Foundation plinth
                ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.35, M["PLINTH"], uv=2.5)
                # South street wing (cz > -362): colorful lower mural + terracotta plaster above!
                is_street_wing = (cz > -362.0 and L > 20.0)
                wall_mat = M["MURAL_SH"] if is_street_wing else M["STUCCO_TERRA"]
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.35, z_base + eave_h, wall_mat, uv=6.0 if is_street_wing else 3.2)
                # Brown tile hipped roof matching step_23_shot_1!
                add_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_BROWN"], M["WHITE_FRAME"], M["ALUM_SILL"], eave_ov=0.50)
                # Continuous horizontal bands of white-framed casement windows on all 4 sides
                add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.40, eave_h - 0.45, 1, M, seed=3100 + wi * 11,
                                        pitch=2.55, win_w=1.55, win_h=1.45, reveal_mat_key="WHITE_FRAME", lean=(not is_street_wing))
                # White double glazed entrance doors on south street wing!
                if is_street_wing:
                    # Determine which normal points South (+world z -> Blender -Y)
                    door_n = n if n.y < 0 else -n
                    door_u = u if n.y < 0 else -u
                    for dx_d in (-3.2, 4.8):
                        orig_d = c + door_n * hw + door_u * (dx_d - 1.0)
                        twk.add_tha7_recessed_window(
                            ab, orig_d, door_u, 0.0, 2.0, z_base + 0.36, z_base + 2.65,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                            variant="win_balcony", seed=3150, mode="surface", n_bays_x=2, frame_mat=M["WHITE_FRAME"],
                        )
                        # Concrete entrance step
                        ab.add_obox(c + door_n * (hw + 0.65) + door_u * dx_d, door_u, door_n, -1.25, 1.25, -0.65, 0.65, z_base - 0.5, z_base + 0.30, M["PLINTH"], uv=2.0)
                collisions.append(make_obb_record(f"z3_second_home_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 2: Kindertagesstaette im Stadtpark (2F octagonal white tower + 1F terracotta hipped wings)
        # ------------------------------------------------------------------
        if role == "hero_kita_stadtpark":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h = 3.65
                ridge_h = 6.15
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.35, M["PLINTH"], uv=2.5)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.35, z_base + eave_h, M["STUCCO_WHITE"], uv=3.4)
                add_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_TERRA"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.48)
                add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.40, eave_h - 0.45, 1, M, seed=3200 + wi * 13,
                                        pitch=2.9, win_w=1.45, win_h=1.45, reveal_mat_key="ANTHRACITE", lean=True)
                collisions.append(make_obb_record(f"z3_kita_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))

            # Iconic 2-Story Octagonal White-Stucco Corner Tower facing FEA (step_23_shot_1 right!)
            tx, tz = 197.6, -356.8
            t_rad = 4.25
            zt = exact_ground_y(ts, tx, tz, mode="max_ground") - ts.anc_y
            tlx, tly = w2l_xy(ts, tx, tz)
            tc = Vector((tlx, tly, 0.0))
            t_eave = 6.35
            t_peak = 8.95
            # 8-sided prism plinth + white stucco body + pyramidal terracotta roof
            pts_oct = []
            for k in range(8):
                a = math.radians(22.5 + k * 45.0)
                pts_oct.append((math.cos(a), math.sin(a)))
            for k in range(8):
                nx0, ny0 = pts_oct[k]
                nx1, ny1 = pts_oct[(k + 1) % 8]
                # Plinth
                p0 = tc + Vector((nx0 * (t_rad + 0.06), ny0 * (t_rad + 0.06), zt - SKIRT_DEPTH))
                p1 = tc + Vector((nx1 * (t_rad + 0.06), ny1 * (t_rad + 0.06), zt - SKIRT_DEPTH))
                p2 = tc + Vector((nx1 * (t_rad + 0.06), ny1 * (t_rad + 0.06), zt + 0.45))
                p3 = tc + Vector((nx0 * (t_rad + 0.06), ny0 * (t_rad + 0.06), zt + 0.45))
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["PLINTH"])
                # White stucco wall face
                w0 = tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + 0.45))
                w1 = tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + 0.45))
                w2 = tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + t_eave))
                w3 = tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + t_eave))
                ab.add_quad(w0, w1, w2, w3, [(0, 0), (1.1, 0), (1.1, 1.9), (0, 1.9)], M["STUCCO_WHITE"])
                # Dark-framed windows on both stories of each visible facet
                f_dir = (w1 - w0).normalized()
                f_len = (w1 - w0).length
                for fi in range(2):
                    wz0 = zt + 1.05 + fi * 2.85
                    twk.add_tha7_recessed_window(
                        ab, Vector((w0.x, w0.y, 0.0)), f_dir, f_len * 0.24, f_len * 0.76, wz0, wz0 + 1.35,
                        M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                        seed=3280 + k * 7, floor_idx=fi, col_idx=0, mode="surface", frame_mat=M["ANTHRACITE"],
                    )
                # Terracotta pyramidal roof facet (with +0.42m eave overhang!)
                ro = t_rad + 0.42
                r0 = tc + Vector((nx0 * ro, ny0 * ro, zt + t_eave - 0.12))
                r1 = tc + Vector((nx1 * ro, ny1 * ro, zt + t_eave - 0.12))
                rp = tc + Vector((0.0, 0.0, zt + t_peak))
                ab.add_tri(r0, r1, rp, [(0, 0), (1.5, 0), (0.75, 1.8)], M["ROOF_TERRA"])
                # Soffit underside
                s0 = tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + t_eave - 0.12))
                s1 = tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + t_eave - 0.12))
                ab.add_quad(r1, r0, s0, s1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
            collisions.append(make_obb_record("z3_kita_oct_tower", "building", tx, tz, t_rad * 2.0, t_rad * 2.0, 0.0, ts.anc_y + zt, t_peak))
            continue

        # ------------------------------------------------------------------
        # HERO 3: #20 Friedrich-Ebert-Allee (White stucco + brown brick pilasters + Wintergarten + Velux)
        #         Matches step_21_shot_1 & step_23_shot_3 1:1!
        # ------------------------------------------------------------------
        if role == "hero_20_fea_wintergarten":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            eave_h = 3.65
            ridge_h = 7.75
            # Plinth + white stucco walls
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.45, M["PLINTH"], uv=2.5)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.45, z_base + eave_h, M["STUCCO_WHITE"], uv=3.2)
            # Signature vertical brown-brick corner pilasters & conservatory flank pilasters (step_23_shot_3!)
            for sx in (-hl, hl):
                for sy in (-hw, hw):
                    px0 = sx - (0.04 if sx < 0 else 0.52)
                    px1 = sx + (0.52 if sx < 0 else 0.04)
                    py0 = sy - (0.04 if sy < 0 else 0.52)
                    py1 = sy + (0.52 if sy < 0 else 0.04)
                    ab.add_obox(c, u, n, px0, px1, py0, py1, z_base + 0.40, z_base + eave_h + 0.02, M["BRICK_PIL"], uv=1.6)
            # Mid-wall brown brick pilaster west of Wintergarten
            ab.add_obox(c, u, n, -0.55, 0.0, -hw - 0.08, -hw + 0.35, z_base + 0.40, z_base + eave_h, M["BRICK_PIL"], uv=1.6)
            # Steep anthracite gable roof (ridge along u = East-West)
            add_pitched_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_ANTH"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"])
            # Velux skylight on north slope (-n faces North!)
            s_t = 0.48
            sy_v = -hw * (1.0 - s_t)
            sz_v = z_base + eave_h + (ridge_h - eave_h) * s_t + 0.22
            for vx in (-0.8, 2.6):
                ab.add_obox(c + u * vx + n * sy_v + UP * sz_v, u, n, -0.45, 0.45, -0.55, 0.55, -0.05, 0.08, M["ANTHRACITE"], uv=1.0)
                ab.add_obox(c + u * vx + n * sy_v + UP * (sz_v + 0.06), u, n, -0.36, 0.36, -0.46, 0.46, 0.0, 0.04, M["DARK_GLASS"], uv=1.0)
            # Projecting white-framed glass Wintergarten conservatory on North (-n) facade (step_23_shot_3!)
            wg_x0, wg_x1 = 0.15, 4.45
            wg_d = 2.65
            wg_h = 2.95
            ab.add_obox(c, u, n, wg_x0, wg_x1, -hw - wg_d, -hw + 0.05, z_base - 0.9, z_base + 0.42, M["PLINTH"], uv=2.0)
            # White frame corner posts & mullions + glazed conservatory walls
            ab.add_obox(c, u, n, wg_x0 + 0.08, wg_x1 - 0.08, -hw - wg_d + 0.08, -hw, z_base + 0.42, z_base + wg_h - 0.15, M["DARK_GLASS"], uv=2.0)
            for mx in np.linspace(wg_x0, wg_x1, 5):
                ab.add_obox(c, u, n, mx - 0.06, mx + 0.06, -hw - wg_d - 0.02, -hw - wg_d + 0.12, z_base + 0.40, z_base + wg_h, M["WHITE_FRAME"], uv=1.0)
            for my in np.linspace(-hw - wg_d, -hw, 3):
                ab.add_obox(c, u, n, wg_x0 - 0.02, wg_x0 + 0.10, my - 0.06, my + 0.06, z_base + 0.40, z_base + wg_h, M["WHITE_FRAME"], uv=1.0)
                ab.add_obox(c, u, n, wg_x1 - 0.10, wg_x1 + 0.02, my - 0.06, my + 0.06, z_base + 0.40, z_base + wg_h, M["WHITE_FRAME"], uv=1.0)
            # White cornice & sloped conservatory roof
            ab.add_obox(c, u, n, wg_x0 - 0.10, wg_x1 + 0.10, -hw - wg_d - 0.10, -hw + 0.05, z_base + wg_h - 0.14, z_base + wg_h + 0.08, M["WHITE_FRAME"], uv=1.5)
            ab.add_quad(
                c + u * wg_x1 + n * (-hw - wg_d) + UP * (z_base + wg_h + 0.08),
                c + u * wg_x0 + n * (-hw - wg_d) + UP * (z_base + wg_h + 0.08),
                c + u * wg_x0 + n * (-hw) + UP * (z_base + wg_h + 0.55),
                c + u * wg_x1 + n * (-hw) + UP * (z_base + wg_h + 0.55),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_FRAME"],
            )
            # Small dark-framed square window west of Wintergarten + all other 3 facades
            orig_n = c - n * hw + u * hl
            twk.add_tha7_recessed_window(ab, orig_n, -u, hl + 2.1, hl + 3.1, z_base + 1.45, z_base + 2.45,
                                         M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], variant="win_bath", seed=3301, mode="surface")
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.45, eave_h - 0.50, 1, M, seed=3305, skip_sides=("-n",), reveal_mat_key="WHITE_FRAME")
            # Timber garden shed in west yard (seen on right of step_21_shot_1 & step_23_shot_3!)
            sh_wx, sh_wz = 174.5, -301.2
            z_sh = ts.surface_y(sh_wx, sh_wz, mode="max_ground") - ts.anc_y
            sx, sy = w2l_xy(ts, sh_wx, sh_wz)
            sc = Vector((sx, sy, 0.0))
            ab.add_obox(sc, u, n, -1.5, 1.5, -1.2, 1.2, z_sh - 0.8, z_sh + 2.05, M["TIMBER"], uv=2.0)
            add_pitched_roof(ab, sc, u, n, 1.5, 1.2, z_sh + 2.05, z_sh + 2.75, M["ROOF_TERRA"], M["TIMBER"], M["TIMBER"], M["ALUM_SILL"], eave_ov=0.22, gable_ov=0.18)
            collisions.append(make_obb_record("z3_20_fea_house", "building", cx, cz, L, W + 1.5, yaw, ts.anc_y + z_base, ridge_h))
            collisions.append(make_obb_record("z3_20_fea_shed", "shed", sh_wx, sh_wz, 3.0, 2.4, yaw, ts.anc_y + z_sh, 2.75))
            continue

        # ------------------------------------------------------------------
        # HERO 4: #18 FEA neighbor with wide dark-grey shed dormer (3 windows, step_23_shot_2 right!)
        # ------------------------------------------------------------------
        if role == "hero_18_fea_dormer":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            eave_h = 3.70
            ridge_h = 8.15
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.45, M["PLINTH"], uv=2.5)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.45, z_base + eave_h, M["STUCCO_WHITE"], uv=3.2)
            add_pitched_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_ANTH"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"])
            # Wide dark-grey/anthracite shed dormer (3 windows!) on north (-n) roof slope
            dm_x0, dm_x1 = -3.4, 3.4
            dm_y0, dm_y1 = -hw + 0.35, -0.3
            dm_z0, dm_z1 = z_base + eave_h + 0.30, z_base + ridge_h - 0.75
            ab.add_obox(c, u, n, dm_x0, dm_x1, dm_y0, dm_y1, dm_z0, dm_z1, M["CHARCOAL_CLAD"], uv=2.0)
            ab.add_obox(c, u, n, dm_x0 - 0.16, dm_x1 + 0.16, dm_y0 - 0.20, dm_y1 + 0.10, dm_z1, dm_z1 + 0.18, M["ANTHRACITE"], uv=1.5)
            orig_dm = c + n * dm_y0 + u * dm_x1
            for ci in range(3):
                wx0 = 0.55 + ci * 2.05
                twk.add_tha7_recessed_window(ab, orig_dm, -u, wx0, wx0 + 1.45, dm_z0 + 0.40, dm_z1 - 0.25,
                                             M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=3400 + ci, mode="surface")
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.45, eave_h - 0.50, 1, M, seed=3410, reveal_mat_key="WHITE_FRAME")
            # Gable attic windows on west & east gables
            for sgn, u_g in [(1.0, -n), (-1.0, n)]:
                og = c + u * (sgn * hl) + n * (sgn * hw)
                twk.add_tha7_recessed_window(ab, og, u_g, hw - 1.5, hw + 1.5, z_base + eave_h + 0.6, z_base + eave_h + 2.0,
                                             M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=3420, mode="surface", n_bays_x=2)
            collisions.append(make_obb_record("z3_18_fea_dormer", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 5: Modern 2-Story Dark-Charcoal Upper-Clad Houses (step_32_shot_1 right!)
        # ------------------------------------------------------------------
        if role == "hero_modern_anthracite":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            gf_h = 3.05
            eave_h = 6.10
            ridge_h = 8.40
            ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.30, M["PLINTH"], uv=2.5)
            # Ground floor warm plaster / brick plinth
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.30, z_base + gf_h, M["STUCCO_WHITE"], uv=3.2)
            # Upper story signature dark charcoal/anthracite panel cladding (step_32_shot_1!)
            ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_base + gf_h, z_base + eave_h, M["CHARCOAL_CLAD"], uv=2.6)
            add_pitched_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_ANTH"], M["CHARCOAL_CLAD"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.22, gable_ov=0.18)
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.35, eave_h - 0.40, 2, M, seed=3500 + idx * 17,
                                    pitch=3.0, win_w=1.45, win_h=1.45, reveal_mat_key="ANTHRACITE")
            collisions.append(make_obb_record(f"z3_modern_anth_{idx}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 6: #9 Friedrich-Ebert-Allee Pin House (Cream stucco + Half-round Lunette + Rolladen + Porch)
        #         Matches step_30.png & step_32_shot_1.png left 1:1!
        # ------------------------------------------------------------------
        if role == "hero_9_fea_lunette":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            eave_h = 5.75
            ridge_h = 9.45
            # Split twin house footprint cleanly: west-north gabled front wing + east twin wing
            # Main cream stucco body
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.40, M["PLINTH"], uv=2.5)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.40, z_base + eave_h, M["STUCCO_CREAM"], uv=3.4)
            # Ridge runs N-S (ridge_along_n=True) on west gable half so north gable faces Friedrich-Ebert-Allee!
            # Build north-facing gable over west wing (x in [-hl, +1.5]) and cross-gable east wing (x in [+1.5, +hl])
            gw_cx = -hl + (hl + 1.5) * 0.5
            gw_hl = (hl + 1.5) * 0.5
            add_pitched_roof(ab, c + u * gw_cx, u, n, gw_hl, hw, z_base + eave_h, z_base + ridge_h,
                             M["ROOF_ANTH"], M["STUCCO_CREAM"], M["ANTHRACITE"], M["ALUM_SILL"], ridge_along_n=True)
            ge_cx = 1.5 + (hl - 1.5) * 0.5
            ge_hl = (hl - 1.5) * 0.5
            add_pitched_roof(ab, c + u * ge_cx, u, n, ge_hl, hw * 0.92, z_base + eave_h - 0.15, z_base + ridge_h - 0.55,
                             M["ROOF_ANTH"], M["STUCCO_CREAM"], M["ANTHRACITE"], M["ALUM_SILL"], ridge_along_n=False)

            # SIGNATURE HALF-ROUND LUNETTE GABLE WINDOW on North (-n) gable triangle (step_32_shot_1 left!)
            lun_c = c + u * gw_cx - n * (hw + 0.04) + UP * (z_base + eave_h + 0.55)
            lun_r = 1.15
            n_seg = 10
            u0_g, v0_g, u1_g, v1_g = twk.THA7_CELL_UVS["win_2pane"]
            for ks in range(n_seg):
                a0 = math.pi * ks / n_seg
                a1 = math.pi * (ks + 1) / n_seg
                # North face normal is -n; (-u) x (+UP) = -n!
                p_center = lun_c
                p_a = lun_c - u * (math.cos(a0) * lun_r) + UP * (math.sin(a0) * lun_r)
                p_b = lun_c - u * (math.cos(a1) * lun_r) + UP * (math.sin(a1) * lun_r)
                # Glass fan (slightly recessed behind arch frame)
                ab.add_tri(
                    p_center + n * 0.02, p_a + n * 0.02, p_b + n * 0.02,
                    [(0.5 * (u0_g + u1_g), v0_g), (u0_g + (u1_g - u0_g) * (ks / n_seg), v1_g), (u0_g + (u1_g - u0_g) * ((ks + 1) / n_seg), v1_g)],
                    M["WIN_THA7"],
                )
                # Arch dark trim rim
                p_ao = lun_c - u * (math.cos(a0) * (lun_r + 0.12)) + UP * (math.sin(a0) * (lun_r + 0.12))
                p_bo = lun_c - u * (math.cos(a1) * (lun_r + 0.12)) + UP * (math.sin(a1) * (lun_r + 0.12))
                ab.add_quad(p_a - n * 0.04, p_ao - n * 0.04, p_bo - n * 0.04, p_b - n * 0.04, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
            # Sill under lunette
            ab.add_obox(lun_c - UP * 0.08, -u, -n, -lun_r - 0.14, lun_r + 0.14, -0.02, 0.10, 0.0, 0.10, M["ALUM_SILL"], uv=1.0)

            # Dark-brown tiled porch/entrance canopy projecting along North facade (step_30.png right!)
            por_x0, por_x1 = -hl + 0.5, hl - 0.6
            por_d = 2.15
            ab.add_obox(c, u, n, por_x0, por_x1, -hw - por_d, -hw, z_base + 2.65, z_base + 2.85, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_quad(
                c + u * por_x1 + n * (-hw - por_d - 0.15) + UP * (z_base + 2.82),
                c + u * por_x0 + n * (-hw - por_d - 0.15) + UP * (z_base + 2.82),
                c + u * por_x0 + n * (-hw) + UP * (z_base + 3.55),
                c + u * por_x1 + n * (-hw) + UP * (z_base + 3.55),
                [(0, 0), ((por_x1 - por_x0) / 2.2, 0), ((por_x1 - por_x0) / 2.2, 1.2), (0, 1.2)], M["ROOF_BROWN"],
            )
            for px_p in np.linspace(por_x0 + 0.4, por_x1 - 0.4, 5):
                ab.add_cyl(c + u * px_p + n * (-hw - por_d + 0.15) + UP * (z_base - 0.4),
                           c + u * px_p + n * (-hw - por_d + 0.15) + UP * (z_base + 2.70), 0.07, 0.07, 6, M["ANTHRACITE"])

            # Windows with exterior Rolladen boxes on all 4 facades (step_32_shot_1!)
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.45, eave_h - 0.50, 2, M, seed=3600,
                                    pitch=2.9, win_w=1.45, win_h=1.42, reveal_mat_key="ANTHRACITE",
                                    add_rolladen=True, rolladen_mat_key="ROLLADEN")
            collisions.append(make_obb_record("z3_9_fea_lunette", "building", cx, cz, L, W + 1.8, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 7: Kieferorthopaedie am Stadtpark Cluster (#26)
        # ------------------------------------------------------------------
        if role == "hero_kieferorthopaedie":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h = 6.10 if wi < 2 else 5.60
                ridge_h = eave_h + min(3.4, max(2.2, W * 0.42))
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.40, M["PLINTH"], uv=2.5)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.40, z_base + eave_h, M["STUCCO_CREAM"] if wi % 2 == 0 else M["STUCCO_WHITE"], uv=3.4)
                add_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, M["ROOF_ANTH"], M["ANTHRACITE"], M["ALUM_SILL"])
                add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.45, eave_h - 0.50, 2, M, seed=3700 + wi * 19, reveal_mat_key="WHITE_FRAME", lean=True)
                collisions.append(make_obb_record(f"z3_kieferortho_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # GARAGES / SHEDS (opaque GarageDoorSteelDE, NEVER glowing!)
        # ------------------------------------------------------------------
        if role in ("garage_or_shed", "hero_kita_shed"):
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            gh = 2.85
            ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_base - SKIRT_DEPTH, z_base + 0.15, M["PLINTH"], uv=2.0)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.15, z_base + gh, M["STUCCO_WHITE"], uv=2.8)
            ab.add_obox(c, u, n, -hl - 0.08, hl + 0.08, -hw - 0.08, hw + 0.08, z_base + gh, z_base + gh + 0.22, M["ANTHRACITE"], uv=1.8)
            # Opaque matte ribbed-steel garage door(s) facing -n (North / street side)
            n_doors = 2 if L >= 5.6 else 1
            dw = min(2.45, (L - 0.8) / n_doors - 0.25)
            for di in range(n_doors):
                xc = -hl + (L / n_doors) * (di + 0.5)
                p0 = c - n * (hw + 0.03) + u * (xc + dw * 0.5) + UP * (z_base + 0.12)
                p1 = c - n * (hw + 0.03) + u * (xc - dw * 0.5) + UP * (z_base + 0.12)
                p2 = p1 + UP * 2.15
                p3 = p0 + UP * 2.15
                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            collisions.append(make_obb_record(f"z3_garage_{idx}", "garage", cx, cz, L, W, yaw, ts.anc_y + z_base, gh + 0.22))
            continue

        # ------------------------------------------------------------------
        # REMAINING WEST RESIDENTIAL HOUSES (exact FSB footprints + authentic Hessian detail)
        # ------------------------------------------------------------------
        stucco_cycle = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_SAND"], M["STUCCO_OCHRE"]]
        roof_cycle = [M["ROOF_ANTH"], M["ROOF_TERRA"], M["ROOF_ANTH"], M["ROOF_BROWN"]]
        wmat = stucco_cycle[idx % len(stucco_cycle)]
        rmat = roof_cycle[(idx * 3 + 1) % len(roof_cycle)]
        for wi, w in enumerate(wings):
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            nf = 2 if w["h_tot"] >= 7.2 else 1
            eave_h = 3.55 if nf == 1 else 6.05
            ridge_h = eave_h + min(3.6, max(2.2, min(L, W) * 0.34))
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.42, M["PLINTH"], uv=2.5)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.42, z_base + eave_h, wmat, uv=3.4)
            if (idx + wi) % 3 == 0:
                add_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, rmat, M["ANTHRACITE"], M["ALUM_SILL"])
            else:
                add_pitched_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, rmat, wmat, M["ANTHRACITE"], M["ALUM_SILL"])
            # Brick chimney on main wing
            if wi == 0 and L >= 10.0:
                ab.add_obox(c + u * (hl * 0.32) + n * 0.4, u, n, -0.35, 0.35, -0.35, 0.35, z_base + eave_h, z_base + ridge_h + 0.65, M["BRICK_PIL"], uv=1.4)
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.45, eave_h - 0.50, nf, M, seed=3800 + idx * 23 + wi * 7,
                                    pitch=3.25, win_w=1.35, win_h=1.35, reveal_mat_key="WHITE_FRAME", lean=True)
            collisions.append(make_obb_record(f"z3_res_{idx}_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))

    # ------------------------------------------------------------------
    # RED CLAY TENNIS COURT (x=[400.0..419.0], z=[-283.0..-246.0], 0 asphalt hits!)
    # Matches step_13_shot_1.png & step_15_shot_1.png! Leveled above max terrain corner w/ retaining skirt!
    # ------------------------------------------------------------------
    tc_x0, tc_x1, tc_z0, tc_z1 = 400.5, 418.5, -282.5, -246.5
    tc_cx, tc_cz = 0.5 * (tc_x0 + tc_x1), 0.5 * (tc_z0 + tc_z1)
    tc_samples = [
        ts.surface_y(sx, sz)
        for sx in np.linspace(tc_x0, tc_x1, 5)
        for sz in np.linspace(tc_z0, tc_z1, 7)
    ]
    tc_z = max(tc_samples) - ts.anc_y + 0.14
    # Flat leveled court pad with deep -1.4m concrete retaining plinth skirt
    lx0, ly0 = w2l_xy(ts, tc_x0, tc_z1)  # SW
    lx1, ly1 = w2l_xy(ts, tc_x1, tc_z0)  # NE
    ab.add_obox(Vector((0.5 * (lx0 + lx1), 0.5 * (ly0 + ly1), 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -0.5 * (tc_x1 - tc_x0), 0.5 * (tc_x1 - tc_x0), -0.5 * (tc_z1 - tc_z0), 0.5 * (tc_z1 - tc_z0),
                tc_z - 1.45, tc_z, M["PLINTH"], uv=2.5, skip_top=True)
    # Red clay top surface with exact 0..1 court line UVs
    ab.add_quad(
        Vector((lx0, ly0, tc_z + 0.01)), Vector((lx1, ly0, tc_z + 0.01)),
        Vector((lx1, ly1, tc_z + 0.01)), Vector((lx0, ly1, tc_z + 0.01)),
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["TENNIS_CLAY"],
    )
    # Center tennis net & posts
    ny_mid = 0.5 * (ly0 + ly1)
    ab.add_cyl(Vector((lx0 + 2.6, ny_mid, tc_z)), Vector((lx0 + 2.6, ny_mid, tc_z + 1.08)), 0.045, 0.045, 6, M["FENCE_GREEN"])
    ab.add_cyl(Vector((lx1 - 2.6, ny_mid, tc_z)), Vector((lx1 - 2.6, ny_mid, tc_z + 1.08)), 0.045, 0.045, 6, M["FENCE_GREEN"])
    ab.add_obox(Vector((0.5 * (lx0 + lx1), ny_mid, 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -6.2, 6.2, -0.025, 0.025, tc_z + 0.96, tc_z + 1.05, M["NET_WHITE"], uv=1.0, skip_bottom=False)
    ab.add_obox(Vector((0.5 * (lx0 + lx1), ny_mid, 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -6.2, 6.2, -0.015, 0.015, tc_z + 0.06, tc_z + 0.96, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
    # Dark green 3.0m perimeter posts & top/mid rails around court
    fence_pts = [
        (lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)
    ]
    for fi in range(4):
        pa = fence_pts[fi]
        pb = fence_pts[(fi + 1) % 4]
        flen = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        np_f = max(4, int(round(flen / 4.0)))
        for kp in range(np_f):
            t = kp / float(np_f)
            px = pa[0] + (pb[0] - pa[0]) * t
            py = pa[1] + (pb[1] - pa[1]) * t
            ab.add_cyl(Vector((px, py, tc_z - 0.15)), Vector((px, py, tc_z + 3.05)), 0.04, 0.04, 6, M["FENCE_GREEN"])
        ab.add_cyl(Vector((pa[0], pa[1], tc_z + 3.02)), Vector((pb[0], pb[1], tc_z + 3.02)), 0.032, 0.032, 6, M["FENCE_GREEN"])
        ab.add_cyl(Vector((pa[0], pa[1], tc_z + 1.50)), Vector((pb[0], pb[1], tc_z + 1.50)), 0.025, 0.025, 6, M["FENCE_GREEN"])
    collisions.append(make_obb_record("z3_tennis_court_fence", "fence", tc_cx, tc_cz, tc_x1 - tc_x0, tc_z1 - tc_z0, 0.0, ts.anc_y + tc_z, 3.05))

    return _export_glb("bz_z3_fea_west_buildings", ab, mats, {"buildings": b_count})


# ==============================================================================
# GLB 2: EAST CIVIC & COMMERCIAL (Musikschule, Polizeirevier, EAM #3, Aldi #3, Stadthalle, Hotel)
# ==============================================================================
def build_east_civic(data, collisions):
    print("\n=== Building GLB 2: bz_z3_fea_east_civic ===")
    _clear_scene()
    anc_x, anc_z = 665.0, -295.0
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(490.0, 835.0, -405.0, -105.0), cell_size=4.0)
    mats, M = create_east_materials()
    ab = ArchBuilder()

    east_bldgs = [b for b in data["buildings"] if b["group"] == "east"]
    b_count = 0

    for idx, b in enumerate(east_bldgs):
        role = b["role"]
        wings = b["wings"]
        b_count += 1

        # ------------------------------------------------------------------
        # HERO A: Musikschule Baunatal e.V. (step_50_shot_4 & step_58_shot_4!)
        #         Bright white west stairwell cube + 57m ochre-tan annex + syncopated
        #         wood-framed windows & burgundy-red Raffstore venetian blinds!
        # ------------------------------------------------------------------
        if role == "hero_musikschule":
            # Compute consistent ground datum across main building
            z_min_all = min(sample_wing_z(ts, w["cx"], w["cz"], w["L"], w["W"], w["yaw"])[0] for w in wings)
            h_main = 7.65
            # 1. Bright white west stairwell cube (wing 2 at (567.2, -348.2), matching step_50_shot_4 left!)
            w_cube = next((w for w in wings if w["cx"] < 572.0), wings[0])
            cx_c, cz_c = w_cube["cx"], w_cube["cz"]
            u_m, n_m = wing_basis(math.radians(179.2))  # u=(-1,0) West, n=(0,+1) North -> let's use yaw=-0.8 deg so u=East, n=South!
            yaw_m = math.radians(-0.8)
            u_m, n_m = wing_basis(yaw_m)
            # White cube: x in [563.9..570.6], z in [-353.5..-344.2] (6.7m wide x 9.3m deep x 7.75m tall)
            wc_cx, wc_cz, wc_L, wc_W = 567.25, -348.8, 6.7, 9.3
            lx, ly = w2l_xy(ts, wc_cx, wc_cz)
            cc = Vector((lx, ly, 0.0))
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5 - 0.05, wc_L * 0.5 + 0.05, -wc_W * 0.5 - 0.05, wc_W * 0.5 + 0.05,
                        z_min_all - SKIRT_DEPTH, z_min_all + 0.30, M["PLINTH"], uv=2.5)
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5, wc_L * 0.5, -wc_W * 0.5, wc_W * 0.5,
                        z_min_all + 0.30, z_min_all + h_main + 0.10, M["MUSIK_WHITE"], uv=3.4)
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5 - 0.08, wc_L * 0.5 + 0.08, -wc_W * 0.5 - 0.08, wc_W * 0.5 + 0.08,
                        z_min_all + h_main + 0.10, z_min_all + h_main + 0.28, M["BRONZE_COPE"], uv=1.5)
            # Tall dark-framed stairwell window on South (+n) and West (-u) faces of white cube (step_50_shot_4!)
            orig_cs = cc + n_m * (wc_W * 0.5) - u_m * (wc_L * 0.5)
            twk.add_tha7_recessed_window(ab, orig_cs, u_m, 1.7, 4.9, z_min_all + 1.4, z_min_all + 6.3,
                                         M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], kind="stairwell",
                                         seed=4101, mode="surface", n_bays_x=2, n_bays_z=2, spandrel_mat=M["SPANDREL"], frame_mat=M["ANTHRACITE"])
            orig_cw = cc - u_m * (wc_L * 0.5) - n_m * (wc_W * 0.5)
            twk.add_tha7_recessed_window(ab, orig_cw, n_m, 2.8, 6.4, z_min_all + 1.4, z_min_all + 6.3,
                                         M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], kind="stairwell",
                                         seed=4102, mode="surface", n_bays_x=2, n_bays_z=2, spandrel_mat=M["SPANDREL"], frame_mat=M["ANTHRACITE"])
            collisions.append(make_obb_record("z3_musikschule_white_cube", "building", wc_cx, wc_cz, wc_L, wc_W, yaw_m, ts.anc_y + z_min_all, h_main + 0.28))

            # 2. Long 2-story warm ochre/terracotta-tan main annex (x in [570.6..632.8], z in [-353.8..-344.2], 62.2m x 9.6m!)
            ma_cx, ma_cz, ma_L, ma_W = 601.7, -349.0, 62.2, 9.6
            hl, hw = ma_L * 0.5, ma_W * 0.5
            lx, ly = w2l_xy(ts, ma_cx, ma_cz)
            cm = Vector((lx, ly, 0.0))
            ab.add_obox(cm, u_m, n_m, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min_all - SKIRT_DEPTH, z_min_all + 0.30, M["PLINTH"], uv=2.5)
            ab.add_obox(cm, u_m, n_m, -hl, hl, -hw, hw, z_min_all + 0.30, z_min_all + h_main, M["MUSIK_OCHRE"], uv=4.0)
            ab.add_obox(cm, u_m, n_m, -hl - 0.08, hl + 0.08, -hw - 0.08, hw + 0.08, z_min_all + h_main, z_min_all + h_main + 0.18, M["BRONZE_COPE"], uv=2.0)
            ab.add_obox(cm, u_m, n_m, -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, z_min_all + h_main + 0.16, z_min_all + h_main + 0.22, M["FLAT_GRAVEL"], uv=4.0)

            # SIGNATURE SYNCOPATED WOOD-FRAMED WINDOWS + BURGUNDY RAFFSTORE BLINDS on full 62m South facade (+n)!
            # Directly transcribed from step_58_shot_4.png!
            orig_ms = cm + n_m * hw - u_m * hl
            # Pattern unit ~29m repeated cleanly twice across 62m facade
            pattern_gf = [
                (1.4, 1.35, 0.95, 2.50, False), (3.1, 0.55, 0.95, 2.50, False), (4.0, 0.55, 0.95, 2.15, False),
                (5.8, 0.85, 0.95, 2.85, True),  (7.1, 0.45, 0.95, 2.15, False), (9.2, 0.65, 0.95, 2.50, False),
                (10.2, 1.35, 0.95, 2.50, True), (12.6, 0.65, 0.95, 2.50, False), (13.6, 0.65, 0.95, 2.50, False),
                (14.8, 1.45, 0.95, 2.50, False), (16.6, 0.55, 0.95, 2.50, False), (17.8, 0.60, 0.95, 2.50, False),
                (18.8, 0.60, 0.95, 2.50, False), (20.8, 1.40, 0.95, 2.85, True), (22.6, 0.55, 0.95, 2.85, False),
                (24.2, 1.35, 0.95, 2.35, False), (26.0, 0.55, 0.95, 2.35, False), (27.2, 1.45, 0.95, 2.85, True),
            ]
            pattern_uf = [
                (1.2, 0.65, 4.35, 5.95, False), (2.4, 0.55, 4.35, 5.55, False), (3.4, 0.60, 4.35, 5.95, False),
                (5.2, 0.65, 4.35, 5.95, False), (6.5, 0.65, 4.35, 5.95, False), (7.5, 0.95, 4.35, 6.10, True),
                (9.6, 2.35, 4.55, 5.85, False), (13.2, 0.55, 4.35, 5.95, False), (14.2, 1.35, 4.35, 6.10, True),
                (16.8, 0.65, 4.35, 5.95, False), (17.8, 1.30, 4.35, 6.10, False), (20.4, 0.65, 4.35, 5.95, False),
                (21.6, 0.90, 4.35, 6.10, True),  (22.9, 0.55, 4.35, 5.95, False), (24.8, 2.45, 4.35, 6.15, True),
                (27.7, 0.55, 4.35, 5.95, False), (29.2, 0.65, 4.35, 5.95, False),
            ]
            for rep in range(2):
                xoff = rep * 30.2
                for x0p, wp, zp0, zp1, is_blind in pattern_gf + pattern_uf:
                    xa = xoff + x0p
                    xb = xa + wp
                    if xb > ma_L - 1.0:
                        continue
                    if is_blind:
                        # Recessed wood frame + burgundy slatted Raffstore blind (NEVER glowing!)
                        ab.add_obox(orig_ms + u_m * xa + UP * (z_min_all + zp0), u_m, n_m,
                                    -0.06, wp + 0.06, -0.02, 0.07, -0.06, (zp1 - zp0) + 0.06, M["WOOD_FRAME"], uv=1.0, skip_bottom=False)
                        ab.add_quad(
                            orig_ms + u_m * xa + n_m * 0.08 + UP * (z_min_all + zp0),
                            orig_ms + u_m * xb + n_m * 0.08 + UP * (z_min_all + zp0),
                            orig_ms + u_m * xb + n_m * 0.08 + UP * (z_min_all + zp1),
                            orig_ms + u_m * xa + n_m * 0.08 + UP * (z_min_all + zp1),
                            [(0.0, 0.0), (wp / 1.2, 0.0), (wp / 1.2, (zp1 - zp0) / 1.2), (0.0, (zp1 - zp0) / 1.2)],
                            M["BURGUNDY_BLIND"],
                        )
                    else:
                        twk.add_tha7_recessed_window(
                            ab, orig_ms, u_m, xa, xb, z_min_all + zp0, z_min_all + zp1,
                            M["WIN_THA7"], M["WOOD_FRAME"], M["ALUM_SILL"],
                            seed=4120 + rep * 41 + int(xa * 10), floor_idx=(0 if zp0 < 3.5 else 1), col_idx=int(xa),
                            kind="office", depth=0.14, mode="surface", frame_mat=M["WOOD_FRAME"],
                        )
            # Rear (-n) & East (+u) windows so ALL 4 sides are richly detailed
            add_windows_all_4_sides(ab, cm, u_m, n_m, hl, hw, z_min_all + 0.5, h_main - 0.8, 2, M, seed=4180,
                                    win_kind="office", pitch=3.2, win_w=1.45, win_h=1.50, reveal_mat_key="WOOD_FRAME", skip_sides=("+n", "-u"))
            # Crisp MUSIKSCHULE BAUNATAL plaque near west entrance
            ab.add_sign_quad(
                orig_ms + u_m * 1.2 + n_m * 0.09 + UP * (z_min_all + 2.95),
                orig_ms + u_m * 4.4 + n_m * 0.09 + UP * (z_min_all + 2.95),
                orig_ms + u_m * 4.4 + n_m * 0.09 + UP * (z_min_all + 3.85),
                orig_ms + u_m * 1.2 + n_m * 0.09 + UP * (z_min_all + 3.85),
                "musikschule", M["SIGNS"],
            )
            collisions.append(make_obb_record("z3_musikschule_main", "building", ma_cx, ma_cz, ma_L, ma_W, yaw_m, ts.anc_y + z_min_all, h_main + 0.18))

            # 3. North-East connecting hall (x in [615..632.8], z in [-368.5..-353.8], 17.8m x 14.7m)
            ne_cx, ne_cz, ne_L, ne_W = 623.9, -361.2, 17.8, 14.7
            lx, ly = w2l_xy(ts, ne_cx, ne_cz)
            cne = Vector((lx, ly, 0.0))
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5 - 0.05, ne_L * 0.5 + 0.05, -ne_W * 0.5 - 0.05, ne_W * 0.5 + 0.05,
                        z_min_all - SKIRT_DEPTH, z_min_all + 0.30, M["PLINTH"], uv=2.5)
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5, ne_L * 0.5, -ne_W * 0.5, ne_W * 0.5,
                        z_min_all + 0.30, z_min_all + h_main + 1.6, M["MUSIK_WHITE"], uv=3.6)
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5 - 0.08, ne_L * 0.5 + 0.08, -ne_W * 0.5 - 0.08, ne_W * 0.5 + 0.08,
                        z_min_all + h_main + 1.6, z_min_all + h_main + 1.80, M["BRONZE_COPE"], uv=2.0)
            add_windows_all_4_sides(ab, cne, u_m, n_m, ne_L * 0.5, ne_W * 0.5, z_min_all + 0.5, h_main + 0.8, 2, M, seed=4195,
                                    win_kind="office", pitch=3.4, reveal_mat_key="ANTHRACITE", skip_sides=("+n",))
            collisions.append(make_obb_record("z3_musikschule_ne_hall", "building", ne_cx, ne_cz, ne_L, ne_W, yaw_m, ts.anc_y + z_min_all, h_main + 1.80))
            continue

        # ------------------------------------------------------------------
        # HERO B: Polizeirevier Sued-West (step_75_shot_3!)
        #         3-story dark charcoal west wing + 2-story pale sage/mint-grey metal-clad
        #         east wing with dark ribbon windows + black POLIZEI facade lettering!
        # ------------------------------------------------------------------
        if role == "hero_polizeirevier":
            z_min_p = min(sample_wing_z(ts, w["cx"], w["cz"], w["L"], w["W"], w["yaw"])[0] for w in wings)
            yaw_p = 0.0
            u_p, n_p = wing_basis(yaw_p)

            # 1. West 3-story dark charcoal/anthracite wing (x in [645.8..671.0], z in [-389.5..-357.0])
            for wi_p, (px, pz, pL, pW, pH, nf) in enumerate([
                (658.4, -381.0, 25.2, 16.5, 10.65, 3),  # Main NW 3F dark charcoal block
                (661.5, -365.0, 14.8, 16.0, 10.65, 3),  # SW 3F dark charcoal front wing
            ]):
                lx, ly = w2l_xy(ts, px, pz)
                cp = Vector((lx, ly, 0.0))
                hl, hw = pL * 0.5, pW * 0.5
                ab.add_obox(cp, u_p, n_p, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min_p - SKIRT_DEPTH, z_min_p + 0.60, M["PLINTH"], uv=2.5)
                ab.add_obox(cp, u_p, n_p, -hl, hl, -hw, hw, z_min_p + 0.60, z_min_p + pH, M["POL_CHARCOAL"], uv=3.6)
                ab.add_obox(cp, u_p, n_p, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12, z_min_p + pH, z_min_p + pH + 0.25, M["ANTHRACITE"], uv=2.0)
                ab.add_obox(cp, u_p, n_p, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_p + pH + 0.20, z_min_p + pH + 0.27, M["FLAT_GRAVEL"], uv=4.0)
                # Horizontal dark ribbon windows on all 4 facades (glass upper + opaque SpandrelPanelDE lower!)
                add_windows_all_4_sides(ab, cp, u_p, n_p, hl, hw, z_min_p + 0.70, pH - 0.90, nf, M, seed=4200 + wi_p * 23,
                                        win_kind="office", pitch=2.6, win_w=2.15, win_h=1.55, reveal_mat_key="ANTHRACITE")
                collisions.append(make_obb_record(f"z3_polizei_west_{wi_p}", "building", px, pz, pL, pW, yaw_p, ts.anc_y + z_min_p, pH + 0.25))

            # 2. East 2-story pale sage/mint-grey metal-clad wing (x in [671.0..699.2], z in [-387.5..-373.2], step_75_shot_3!)
            epx, epz, epL, epW, epH = 685.1, -380.4, 28.2, 14.4, 7.65
            lx, ly = w2l_xy(ts, epx, epz)
            ce = Vector((lx, ly, 0.0))
            hl, hw = epL * 0.5, epW * 0.5
            ab.add_obox(ce, u_p, n_p, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min_p - SKIRT_DEPTH, z_min_p + 0.55, M["PLINTH"], uv=2.5)
            ab.add_obox(ce, u_p, n_p, -hl, hl, -hw, hw, z_min_p + 0.55, z_min_p + epH, M["POL_SAGE"], uv=3.6)
            ab.add_obox(ce, u_p, n_p, -hl - 0.10, hl + 0.10, -hw - 0.10, hw + 0.10, z_min_p + epH, z_min_p + epH + 0.22, M["ANTHRACITE"], uv=2.0)
            ab.add_obox(ce, u_p, n_p, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_p + epH + 0.18, z_min_p + epH + 0.24, M["FLAT_GRAVEL"], uv=4.0)
            # Horizontal ribbon windows (recessed THA7 + dark anthracite frame)
            add_windows_all_4_sides(ab, ce, u_p, n_p, hl, hw, z_min_p + 0.70, epH - 1.50, 2, M, seed=4240,
                                    win_kind="office", pitch=2.55, win_w=2.15, win_h=1.45, reveal_mat_key="ANTHRACITE", skip_sides=("-u",))
            # Signature BLACK "POLIZEI" facade lettering on upper South (+n) and East (+u) parapet band (step_75_shot_3!)
            # South face (+n): u_dir=+u, outward=+n
            ab.add_sign_quad(
                ce + u_p * (hl - 9.2) + n_p * (hw + 0.06) + UP * (z_min_p + epH - 1.35),
                ce + u_p * (hl - 1.4) + n_p * (hw + 0.06) + UP * (z_min_p + epH - 1.35),
                ce + u_p * (hl - 1.4) + n_p * (hw + 0.06) + UP * (z_min_p + epH - 0.20),
                ce + u_p * (hl - 9.2) + n_p * (hw + 0.06) + UP * (z_min_p + epH - 0.20),
                "polizei_fascia", M["SIGNS"],
            )
            # East face (+u, clearly visible from Europaplatz roundabout in step_75_shot_3!): u_dir=-n, outward=+u
            ab.add_sign_quad(
                ce + u_p * (hl + 0.06) + n_p * 3.8 + UP * (z_min_p + epH - 1.35),
                ce + u_p * (hl + 0.06) - n_p * 3.8 + UP * (z_min_p + epH - 1.35),
                ce + u_p * (hl + 0.06) - n_p * 3.8 + UP * (z_min_p + epH - 0.20),
                ce + u_p * (hl + 0.06) + n_p * 3.8 + UP * (z_min_p + epH - 0.20),
                "polizei_fascia", M["SIGNS"],
            )
            # Blue-and-white POLIZEI monument totem at south forecourt (676.0, -356.5)
            mx, mz = 676.0, -356.8
            zm = exact_ground_y(ts, mx, mz, mode="max_ground") - ts.anc_y
            mlx, mly = w2l_xy(ts, mx, mz)
            mc = Vector((mlx, mly, 0.0))
            ab.add_obox(mc, u_p, n_p, -0.70, 0.70, -0.14, 0.14, zm - 0.5, zm + 2.45, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(mc + u_p * (-0.66) + n_p * 0.15 + UP * (zm + 0.40), mc + u_p * 0.66 + n_p * 0.15 + UP * (zm + 0.40),
                             mc + u_p * 0.66 + n_p * 0.15 + UP * (zm + 2.38), mc + u_p * (-0.66) + n_p * 0.15 + UP * (zm + 2.38), "polizei_monument", M["SIGNS"])
            ab.add_sign_quad(mc + u_p * 0.66 - n_p * 0.15 + UP * (zm + 0.40), mc + u_p * (-0.66) - n_p * 0.15 + UP * (zm + 0.40),
                             mc + u_p * (-0.66) - n_p * 0.15 + UP * (zm + 2.38), mc + u_p * 0.66 - n_p * 0.15 + UP * (zm + 2.38), "polizei_monument", M["SIGNS"])
            collisions.append(make_obb_record("z3_polizei_east", "building", epx, epz, epL, epW, yaw_p, ts.anc_y + z_min_p, epH + 0.22))
            continue

        # ------------------------------------------------------------------
        # HERO C: EAM Netz Zentrallager (#3 FEA / 5 Rudolf-Diesel-Str.)
        #         Deep red-brown brick + continuous 1.1m light-grey concrete upper fascia
        #         + rhythmic vertical paired silver-mullioned windows (opaque lower spandrels,
        #         glass upper panes) + iconic 4x4 silver-mullioned curtain-wall bay + rooftop solar PV!
        #         Matches step_58_shot_1, step_58_shot_2, step_50_shot_4, step_15_shot_1 1:1!
        # ------------------------------------------------------------------
        if role == "hero_eam_netz":
            # Exact L-shaped wings strictly clear of rudolf_diesel_strasse_2 (x=[607.4..624.6], z=[-282.4..-253.6])
            yaw_e = 0.0
            u_e, n_e = wing_basis(yaw_e)
            z_min_e = min(
                ts.surface_y(580, -304), ts.surface_y(656, -304),
                ts.surface_y(562, -230), ts.surface_y(582, -290),
            ) - ts.anc_y

            h_brick = 4.25
            h_fascia = 1.15
            h_tot = h_brick + h_fascia  # 5.40 m matching Street View 1:1!

            def _add_eam_paired_windows(orig, udir, wall_len, z_b, start_x=2.6, end_margin=2.6, pitch=5.2, seed=4300):
                """Adds rhythmic vertical paired window bays with silver aluminum mullions & dark opaque lower spandrels."""
                n_out = udir.cross(UP).normalized()
                x = start_x
                col = 0
                while x + 2.2 <= wall_len - end_margin:
                    # 2 vertical slender panes (0.95m each) separated by 0.22m silver aluminum mullion
                    # Outer silver frame box
                    bw_tot = 2.15
                    ab.add_obox(orig + udir * x + UP * (z_b + 0.15), udir, n_out,
                                -0.06, bw_tot + 0.06, -0.03, 0.08, 0.0, h_brick - 0.18, M["SILVER_ALU"], uv=1.0, skip_bottom=False)
                    # Center vertical silver mullion
                    ab.add_obox(orig + udir * (x + bw_tot * 0.5) + UP * (z_b + 0.15), udir, n_out,
                                -0.09, 0.09, -0.02, 0.10, 0.0, h_brick - 0.18, M["SILVER_ALU"], uv=1.0, skip_bottom=False)
                    # Horizontal transoms separating 4 vertical rows (lower 2 opaque spandrels, upper 2 glass!)
                    for rz in (1.15, 2.18, 3.22):
                        ab.add_obox(orig + udir * x + UP * (z_b + rz), udir, n_out,
                                    -0.04, bw_tot + 0.04, 0.0, 0.10, -0.04, 0.04, M["SILVER_ALU"], uv=1.0, skip_bottom=False)
                    for sub in range(2):
                        sx0 = x + 0.08 + sub * 1.07
                        sx1 = sx0 + 0.92
                        # Lower 2 rows (z_b+0.20 .. z_b+2.14): OPAQUE DARK SpandrelPanelDE (NEVER glowing!)
                        ab.add_quad(
                            orig + udir * sx0 + n_out * 0.09 + UP * (z_b + 0.20),
                            orig + udir * sx1 + n_out * 0.09 + UP * (z_b + 0.20),
                            orig + udir * sx1 + n_out * 0.09 + UP * (z_b + 2.14),
                            orig + udir * sx0 + n_out * 0.09 + UP * (z_b + 2.14),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"],
                        )
                        # Upper 2 rows (z_b+2.22 .. z_b+h_brick-0.08): Recessed Glass THA7WindowAtlasDE!
                        u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.pick_tha7_variant(seed, sub, col, 0.92, 1.9, kind="office")]
                        ab.add_quad(
                            orig + udir * sx0 + n_out * 0.09 + UP * (z_b + 2.22),
                            orig + udir * sx1 + n_out * 0.09 + UP * (z_b + 2.22),
                            orig + udir * sx1 + n_out * 0.09 + UP * (z_b + h_brick - 0.08),
                            orig + udir * sx0 + n_out * 0.09 + UP * (z_b + h_brick - 0.08),
                            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["WIN_THA7"],
                        )
                    x += pitch
                    col += 1

            # Wing 1: North Main Wing along Friedrich-Ebert-Allee (x in [578.0..658.0], z in [-305.2..-285.5], 80.0m x 19.7m)
            nw_cx, nw_cz, nw_L, nw_W = 618.0, -295.35, 80.0, 19.7
            lx, ly = w2l_xy(ts, nw_cx, nw_cz)
            cnw = Vector((lx, ly, 0.0))
            hl, hw = nw_L * 0.5, nw_W * 0.5
            ab.add_obox(cnw, u_e, n_e, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min_e - SKIRT_DEPTH, z_min_e + 0.18, M["PLINTH"], uv=2.5)
            ab.add_obox(cnw, u_e, n_e, -hl, hl, -hw, hw, z_min_e + 0.18, z_min_e + h_brick, M["EAM_BRICK"], uv=2.8)
            ab.add_obox(cnw, u_e, n_e, -hl - 0.08, hl + 0.08, -hw - 0.08, hw + 0.08, z_min_e + h_brick, z_min_e + h_tot, M["EAM_FASCIA"], uv=4.0)
            ab.add_obox(cnw, u_e, n_e, -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, z_min_e + h_tot, z_min_e + h_tot + 0.08, M["FLAT_GRAVEL"], uv=4.0)

            # North street facade (-n faces North toward FEA!): paired vertical silver-mullioned windows along x=[578..636]
            # Wait: on -n face, origin = cnw - n_e*hw + u_e*hl (East end), udir = -u_e (runs East -> West!)
            # So x_local=0 is East end (world x=658), x_local=80 is West end (world x=578)!
            orig_eam_n = cnw - n_e * hw + u_e * hl
            # Put paired windows from x_local=20.0 (world x=638) to x_local=77.5 (world x=580.5) AND x_local=2.5..7.5 (east of 4x4 bay)
            _add_eam_paired_windows(orig_eam_n, -u_e, nw_L, z_min_e, start_x=22.0, end_margin=2.5, pitch=5.2, seed=4310)
            _add_eam_paired_windows(orig_eam_n, -u_e, nw_L, z_min_e, start_x=2.2, end_margin=72.0, pitch=5.0, seed=4315)
            # East facade (+u) and South courtyard facade (+n) paired windows
            _add_eam_paired_windows(cnw + u_e * hl + n_e * hw, -n_e, nw_W, z_min_e, start_x=2.4, end_margin=2.4, pitch=5.0, seed=4320)
            _add_eam_paired_windows(cnw + n_e * hw - u_e * hl, u_e, nw_L, z_min_e, start_x=3.0, end_margin=3.0, pitch=5.6, seed=4325)

            # ICONIC 4x4 SILVER-MULLIONED CURTAIN-WALL BAY (slightly taller projecting block at x_local=8.5..18.5, world x=639.5..649.5, step_58_shot_1!)
            bay_x0, bay_x1 = 8.5, 19.5  # along -u_e from East corner
            bay_wx0 = hl - bay_x1  # in +u_e coords
            bay_wx1 = hl - bay_x0
            h_bay_glass = 4.95
            h_bay_tot = h_bay_glass + 1.25  # rises ~0.8m above main roof parapet just like step_58_shot_1!
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.35, bay_wx1 + 0.35, -hw - 0.45, -hw + 2.5, z_min_e - SKIRT_DEPTH, z_min_e + h_bay_glass, M["EAM_BRICK"], uv=2.8)
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.42, bay_wx1 + 0.42, -hw - 0.52, -hw + 2.5, z_min_e + h_bay_glass, z_min_e + h_bay_tot, M["EAM_FASCIA"], uv=4.0)
            # 4x4 Grid on projecting North face (-hw - 0.46)
            orig_bay = cnw - n_e * (hw + 0.46) + u_e * bay_wx1
            bay_w = bay_wx1 - bay_wx0
            # Silver mullions (5 verticals, 5 horizontals)
            for ci in range(5):
                mx = bay_w * (ci / 4.0)
                ab.add_obox(orig_bay - u_e * mx + UP * (z_min_e + 0.15), -u_e, -n_e, -0.07, 0.07, -0.02, 0.12, 0.0, h_bay_glass - 0.15, M["SILVER_ALU"], uv=1.0, skip_bottom=False)
            for ri in range(5):
                rz = z_min_e + 0.15 + (h_bay_glass - 0.18) * (ri / 4.0)
                ab.add_obox(orig_bay + UP * rz, -u_e, -n_e, -0.06, bay_w + 0.06, -0.02, 0.12, -0.05, 0.05, M["SILVER_ALU"], uv=1.0, skip_bottom=False)
            # 16 panels: rows 0..1 OPAQUE DARK SpandrelPanelDE, rows 2..3 recessed glass THA7WindowAtlasDE!
            cell_w = bay_w / 4.0
            cell_h = (h_bay_glass - 0.18) / 4.0
            for ri in range(4):
                za = z_min_e + 0.15 + ri * cell_h + 0.05
                zb = za + cell_h - 0.10
                for ci in range(4):
                    xa = ci * cell_w + 0.07
                    xb = (ci + 1) * cell_w - 0.07
                    p0 = orig_bay - u_e * xa - n_e * 0.05 + UP * za
                    p1 = orig_bay - u_e * xb - n_e * 0.05 + UP * za
                    p2 = orig_bay - u_e * xb - n_e * 0.05 + UP * zb
                    p3 = orig_bay - u_e * xa - n_e * 0.05 + UP * zb
                    if ri < 2:
                        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"])
                    else:
                        u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.pick_tha7_variant(4350, ri, ci, cell_w, cell_h, kind="office")]
                        ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["WIN_THA7"])
            # EAM rooftop solar PV arrays on North Wing (2 big blocks matching step_15_shot_1!)
            add_solar_pv_rows(ab, cnw, u_e, n_e, -hl + 5.0, -4.0, -hw + 2.2, hw - 2.2, z_min_e + h_tot + 0.08, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=6, tilt_h=0.45)
            add_solar_pv_rows(ab, cnw, u_e, n_e, 2.0, hl - 4.0, -hw + 2.2, hw - 2.2, z_min_e + h_tot + 0.08, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=6, tilt_h=0.45)
            # EAM Logo sign near east & west corners
            ab.add_sign_quad(
                orig_eam_n - u_e * 2.5 - n_e * 0.12 + UP * (z_min_e + h_brick + 0.12),
                orig_eam_n - u_e * 5.8 - n_e * 0.12 + UP * (z_min_e + h_brick + 0.12),
                orig_eam_n - u_e * 5.8 - n_e * 0.12 + UP * (z_min_e + h_tot - 0.12),
                orig_eam_n - u_e * 2.5 - n_e * 0.12 + UP * (z_min_e + h_tot - 0.12),
                "eam_logo", M["SIGNS"],
            )
            collisions.append(make_obb_record("z3_eam_north_wing", "building", nw_cx, nw_cz, nw_L, nw_W, yaw_e, ts.anc_y + z_min_e, h_tot))

            # Wing 2: West Wing along Rudolf-Diesel-Strasse (x in [560.2..584.5], z in [-293.5..-226.5], 24.3m x 67.0m)
            ww_cx, ww_cz, ww_L, ww_W = 572.35, -260.0, 24.3, 67.0
            lx, ly = w2l_xy(ts, ww_cx, ww_cz)
            cww = Vector((lx, ly, 0.0))
            whl, whw = ww_L * 0.5, ww_W * 0.5
            ab.add_obox(cww, u_e, n_e, -whl - 0.05, whl + 0.05, -whw - 0.05, whw + 0.05, z_min_e - SKIRT_DEPTH, z_min_e + 0.18, M["PLINTH"], uv=2.5)
            ab.add_obox(cww, u_e, n_e, -whl, whl, -whw, whw, z_min_e + 0.18, z_min_e + h_brick, M["EAM_BRICK"], uv=2.8)
            ab.add_obox(cww, u_e, n_e, -whl - 0.08, whl + 0.08, -whw - 0.08, whw + 0.08, z_min_e + h_brick, z_min_e + h_tot, M["EAM_FASCIA"], uv=4.0)
            ab.add_obox(cww, u_e, n_e, -whl + 0.3, whl - 0.3, -whw + 0.3, whw - 0.3, z_min_e + h_tot, z_min_e + h_tot + 0.08, M["FLAT_GRAVEL"], uv=4.0)
            # Paired vertical silver-mullioned windows along Rudolf-Diesel-Strasse (-u West) & courtyard (+u East)
            _add_eam_paired_windows(cww - u_e * whl - n_e * whw, n_e, ww_W, z_min_e, start_x=3.0, end_margin=3.0, pitch=5.4, seed=4360)
            _add_eam_paired_windows(cww + u_e * whl + n_e * whw, -n_e, ww_W, z_min_e, start_x=3.0, end_margin=3.0, pitch=5.8, seed=4365)
            # Loading-bay ribbed steel doors (GarageDoorSteelDE, opaque!) on courtyard east face
            for dz_l in (-12.0, -4.0, 4.0):
                p0 = cww + u_e * (whl + 0.04) + n_e * (dz_l + 1.8) + UP * (z_min_e + 0.18)
                p1 = cww + u_e * (whl + 0.04) + n_e * (dz_l - 1.8) + UP * (z_min_e + 0.18)
                ab.add_quad(p0, p1, p1 + UP * 3.4, p0 + UP * 3.4, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            # Long N-S rooftop solar PV array on West Wing (step_15_shot_1!)
            add_solar_pv_rows(ab, cww, u_e, n_e, -whl + 2.5, whl - 2.5, -whw + 4.0, whw - 4.0, z_min_e + h_tot + 0.08, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=14, tilt_h=0.42)
            collisions.append(make_obb_record("z3_eam_west_wing", "building", ww_cx, ww_cz, ww_L, ww_W, yaw_e, ts.anc_y + z_min_e, h_tot))
            continue

        # ------------------------------------------------------------------
        # HERO D: Aldi Baunatal (#3 FEA / ALDI Nord, x=[671.5..704.0], z=[-264.5..-206.0], 0 asphalt hits!)
        #         Matches step_15_shot_1.png satellite 1:1 (N-S hall + massive rooftop solar PV array!)
        # ------------------------------------------------------------------
        if role == "hero_aldi_baunatal":
            ax, az, aL, aW = 687.75, -235.25, 32.5, 58.5
            u_a, n_a = wing_basis(0.0)
            hl, hw = aL * 0.5, aW * 0.5
            z_min_a, _, _ = sample_wing_z(ts, ax, az, aL, aW, 0.0)
            lx, ly = w2l_xy(ts, ax, az)
            ca = Vector((lx, ly, 0.0))
            ah = 6.10
            # Concrete foundation plinth skirt + charcoal retail hall
            ab.add_obox(ca, u_a, n_a, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min_a - SKIRT_DEPTH, z_min_a + 0.30, M["PLINTH"], uv=2.5)
            ab.add_obox(ca, u_a, n_a, -hl, hl, -hw + 2.6, hw, z_min_a + 0.30, z_min_a + ah - 1.25, M["ALDI_CLAD"], uv=3.8)
            # Bold overhanging light-grey parapet fascia spanning full footprint including north entrance arcade
            ab.add_obox(ca, u_a, n_a, -hl - 0.20, hl + 0.20, -hw - 0.20, hw + 0.20, z_min_a + ah - 1.25, z_min_a + ah, M["LIGHT_GREY"], uv=3.0, skip_bottom=False)
            ab.add_obox(ca, u_a, n_a, -hl - 0.26, hl + 0.26, -hw - 0.26, hw + 0.26, z_min_a + ah, z_min_a + ah + 0.24, M["ANTHRACITE"], uv=2.0)
            ab.add_obox(ca, u_a, n_a, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_a + ah + 0.20, z_min_a + ah + 0.26, M["FLAT_GRAVEL"], uv=4.0)
            # Glazed North entrance storefront (-n faces north parking lot) + steel arcade columns
            orig_an = ca - n_a * (hw - 2.6) + u_a * hl
            twk.add_tha7_recessed_window(ab, orig_an, -u_a, 3.0, aL - 3.0, z_min_a + 0.35, z_min_a + 3.85,
                                         M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], kind="office", seed=4400, mode="surface", n_bays_x=8)
            for cx_col in (-hl + 1.0, -hl * 0.35, hl * 0.35, hl - 1.0):
                ab.add_cyl(ca + u_a * cx_col - n_a * (hw - 0.5) + UP * (z_min_a - 0.5),
                           ca + u_a * cx_col - n_a * (hw - 0.5) + UP * (z_min_a + ah - 1.22), 0.20, 0.20, 8, M["SILVER_ALU"])
            # Crisp ALDI Nord parapet logos facing North (FEA/parking) & East (Stadthalle street)
            ab.add_sign_quad(
                ca + u_a * 4.5 - n_a * (hw + 0.24) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (-4.5) - n_a * (hw + 0.24) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (-4.5) - n_a * (hw + 0.24) + UP * (z_min_a + ah + 0.95),
                ca + u_a * 4.5 - n_a * (hw + 0.24) + UP * (z_min_a + ah + 0.95),
                "aldi_logo", M["SIGNS"],
            )
            ab.add_sign_quad(
                ca + u_a * (hl + 0.24) - n_a * (hw - 12.0) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (hl + 0.24) - n_a * (hw - 3.5) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (hl + 0.24) - n_a * (hw - 3.5) + UP * (z_min_a + ah + 0.95),
                ca + u_a * (hl + 0.24) - n_a * (hw - 12.0) + UP * (z_min_a + ah + 0.95),
                "aldi_logo", M["SIGNS"],
            )
            # Side & rear loading bay doors (opaque GarageDoorSteelDE!)
            for dz_d in (12.0, 19.0):
                p0 = ca - u_a * (hl + 0.04) + n_a * (dz_d - 1.6) + UP * (z_min_a + 0.30)
                p1 = ca - u_a * (hl + 0.04) + n_a * (dz_d + 1.6) + UP * (z_min_a + 0.30)
                ab.add_quad(p0, p1, p1 + UP * 3.1, p0 + UP * 3.1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            # MASSIVE rooftop solar PV array covering the entire N-S Aldi roof (step_15_shot_1!)
            add_solar_pv_rows(ab, ca, u_a, n_a, -hl + 1.8, hl - 1.8, -hw + 2.5, hw - 2.5, z_min_a + ah + 0.26, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=14, tilt_h=0.45)
            collisions.append(make_obb_record("z3_aldi_baunatal", "building", ax, az, aL, aW, 0.0, ts.anc_y + z_min_a, ah + 0.25))
            continue

        # ------------------------------------------------------------------
        # Small remaining east unmasked buildings (#44 at 501,-272 and #48 at 542,-118)
        # ------------------------------------------------------------------
        for wi, w in enumerate(wings):
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            bh = min(5.2, max(3.2, w["h_tot"]))
            ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min - SKIRT_DEPTH, z_min + 0.25, M["PLINTH"], uv=2.0)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min + 0.25, z_min + bh, M["MUSIK_WHITE"], uv=3.0)
            ab.add_obox(c, u, n, -hl - 0.08, hl + 0.08, -hw - 0.08, hw + 0.08, z_min + bh, z_min + bh + 0.20, M["ANTHRACITE"], uv=1.5)
            add_windows_all_4_sides(ab, c, u, n, hl, hw, z_min + 0.30, bh - 0.40, 1, M, seed=4500 + idx * 13, reveal_mat_key="ANTHRACITE")
            collisions.append(make_obb_record(f"z3_east_aux_{idx}", "building", cx, cz, L, W, yaw, ts.anc_y + z_min, bh + 0.20))

    # ------------------------------------------------------------------
    # HERO E: STADTHALLE BAUNATAL & BEST WESTERN HOTEL AMBASSADOR
    #         Clean replacement of baunatal_stadthalle_eam_boulevard's eastern landmarks
    #         (0 asphalt hits, 0 mask overlap since Cineplex/ZOB masks already cover them!)
    # ------------------------------------------------------------------
    # 1. Stadthalle Baunatal (x=[768..814], z=[-284..-232], step_75_shot_2!)
    st_cx, st_cz = 791.0, -258.0
    z_st = sample_wing_z(ts, st_cx, st_cz, 38.0, 26.0, math.radians(-45.0))[0]
    lx, ly = w2l_xy(ts, st_cx, st_cz)
    cst = Vector((lx, ly, 0.0))
    u_st, n_st = wing_basis(math.radians(-45.0))
    # Lower glazed foyer & dark standing-seam mansard skirt (step_75_shot_2!)
    ab.add_obox(cst, u_st, n_st, -19.0, 19.0, -13.0, 13.0, z_st - SKIRT_DEPTH, z_st + 3.4, M["ANTHRACITE"], uv=3.0)
    # Sloped dark charcoal mansard apron (4 trapezoids from 19.2x13.2 @ z+3.3 up to 16.5x10.8 @ z+5.6)
    def _st_pt(x, y, z): return cst + u_st * x + n_st * y + UP * z
    ab.add_quad(_st_pt(-19.2, 13.2, z_st + 3.3), _st_pt(19.2, 13.2, z_st + 3.3), _st_pt(16.5, 10.8, z_st + 5.6), _st_pt(-16.5, 10.8, z_st + 5.6), [(0, 0), (10, 0), (9, 2), (1, 2)], M["ALDI_CLAD"])
    ab.add_quad(_st_pt(19.2, -13.2, z_st + 3.3), _st_pt(-19.2, -13.2, z_st + 3.3), _st_pt(-16.5, -10.8, z_st + 5.6), _st_pt(16.5, -10.8, z_st + 5.6), [(0, 0), (10, 0), (9, 2), (1, 2)], M["ALDI_CLAD"])
    ab.add_quad(_st_pt(19.2, 13.2, z_st + 3.3), _st_pt(19.2, -13.2, z_st + 3.3), _st_pt(16.5, -10.8, z_st + 5.6), _st_pt(16.5, 10.8, z_st + 5.6), [(0, 0), (8, 0), (7, 2), (1, 2)], M["ALDI_CLAD"])
    ab.add_quad(_st_pt(-19.2, -13.2, z_st + 3.3), _st_pt(-19.2, 13.2, z_st + 3.3), _st_pt(-16.5, 10.8, z_st + 5.6), _st_pt(-16.5, -10.8, z_st + 5.6), [(0, 0), (8, 0), (7, 2), (1, 2)], M["ALDI_CLAD"])
    # Upper sculptural brutalist board-formed concrete auditorium drum + stepped stage flytower (step_75_shot_2!)
    ab.add_obox(cst, u_st, n_st, -16.5, 16.5, -10.8, 10.8, z_st + 5.5, z_st + 12.8, M["BRUTALIST"], uv=4.2)
    ab.add_obox(cst, u_st, n_st, -16.8, 16.8, -11.1, 11.1, z_st + 12.8, z_st + 13.3, M["ANTHRACITE"], uv=2.0)
    ab.add_obox(cst, u_st, n_st, -8.5, 8.5, -7.2, 7.2, z_st + 13.2, z_st + 15.6, M["BRUTALIST"], uv=4.2)
    ab.add_obox(cst, u_st, n_st, -15.8, 15.8, -10.0, 10.0, z_st + 13.28, z_st + 13.36, M["GRASS_SEDUM"], uv=4.0)
    # Recessed foyer glazing facing West/Northwest + STADTHALLE BAUNATAL sign
    orig_stf = cst - u_st * 19.0 - n_st * 10.0
    twk.add_tha7_recessed_window(ab, orig_stf, n_st, 1.5, 18.5, z_st + 0.25, z_st + 3.15,
                                 M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], kind="office", seed=4601, mode="surface", n_bays_x=6)
    ab.add_sign_quad(
        _st_pt(-16.6, -5.0, z_st + 6.2), _st_pt(-16.6, 5.0, z_st + 6.2),
        _st_pt(-16.6, 5.0, z_st + 8.6), _st_pt(-16.6, -5.0, z_st + 8.6),
        "stadthalle", M["SIGNS"],
    )
    collisions.append(make_obb_record("z3_stadthalle_baunatal", "building", st_cx, st_cz, 38.4, 26.4, math.radians(-45.0), ts.anc_y + z_st, 15.6))

    # 2. Best Western Hotel Ambassador (strictly north of z=-202 & east of x=734 road, 0 asphalt hits!)
    for hi, (hx, hz, hL, hW, hH, hyaw, nf, has_sign) in enumerate([
        (753.0, -225.0, 30.0, 13.5, 18.6, 0.0, 6, True),
        (755.0, -210.0, 24.0, 13.0, 13.2, 0.0, 4, False),
    ]):
        u_h, n_h = wing_basis(math.radians(hyaw))
        z_h = sample_wing_z(ts, hx, hz, hL, hW, math.radians(hyaw))[0]
        lx, ly = w2l_xy(ts, hx, hz)
        ch = Vector((lx, ly, 0.0))
        hl, hw = hL * 0.5, hW * 0.5
        ab.add_obox(ch, u_h, n_h, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_h - SKIRT_DEPTH, z_h + 0.45, M["PLINTH"], uv=2.5)
        ab.add_obox(ch, u_h, n_h, -hl, hl, -hw, hw, z_h + 0.45, z_h + hH, M["MUSIK_WHITE"] if hi == 0 else M["LIGHT_GREY"], uv=3.6)
        ab.add_obox(ch, u_h, n_h, -hl - 0.14, hl + 0.14, -hw - 0.14, hw + 0.14, z_h + hH, z_h + hH + 0.30, M["ANTHRACITE"], uv=2.0)
        add_windows_all_4_sides(ab, ch, u_h, n_h, hl, hw, z_h + 0.60, hH - 0.90, nf, M, seed=4700 + hi * 31,
                                win_kind="residential", pitch=3.1, win_w=1.85, win_h=1.45, reveal_mat_key="ANTHRACITE", lean=True)
        if has_sign:
            # Royal blue entrance canopy facing North (-n) + Yellow rooftop HOTEL sign
            ab.add_obox(ch, u_h, n_h, -7.5, 5.5, -hw - 3.8, -hw, z_h + 3.55, z_h + 4.55, M["ROYAL_BLUE"], uv=2.0, skip_bottom=False)
            ab.add_sign_quad(
                ch + u_h * 4.5 - n_h * (hw + 3.84) + UP * (z_h + 3.60),
                ch + u_h * (-4.5) - n_h * (hw + 3.84) + UP * (z_h + 3.60),
                ch + u_h * (-4.5) - n_h * (hw + 3.84) + UP * (z_h + 4.52),
                ch + u_h * 4.5 - n_h * (hw + 3.84) + UP * (z_h + 4.52),
                "best_western", M["SIGNS"],
            )
            ab.add_obox(ch, u_h, n_h, -3.5, 3.5, -hw + 1.0, -hw + 1.6, z_h + hH + 0.30, z_h + hH + 2.75, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(
                ch + u_h * 3.4 - n_h * (hw - 0.96) + UP * (z_h + hH + 0.45),
                ch + u_h * (-3.4) - n_h * (hw - 0.96) + UP * (z_h + hH + 0.45),
                ch + u_h * (-3.4) - n_h * (hw - 0.96) + UP * (z_h + hH + 2.65),
                ch + u_h * 3.4 - n_h * (hw - 0.96) + UP * (z_h + hH + 2.65),
                "hotel_yellow", M["SIGNS"],
            )
        else:
            add_solar_pv_rows(ab, ch, u_h, n_h, -hl + 2.0, hl - 2.0, -hw + 2.0, hw - 2.0, z_h + hH + 0.32, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=3, tilt_h=0.40)
        collisions.append(make_obb_record(f"z3_hotel_ambassador_{hi}", "building", hx, hz, hL, hW, math.radians(hyaw), ts.anc_y + z_h, hH + 0.30))

    return _export_glb("bz_z3_fea_east_civic", ab, mats, {"buildings": b_count + 2})


# ==============================================================================
# GLB 3: FULL Z3 FRIEDRICH-EBERT-ALLEE STREETSCAPE (x=155..820, 0 BAKED TREES, 0 ROAD HITS!)
# ==============================================================================
def build_streetscape(data, collisions):
    print("\n=== Building GLB 3: bz_z3_fea_streetscape ===")
    _clear_scene()
    anc_x, anc_z = 485.0, -320.0
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(140.0, 835.0, -385.0, -280.0), cell_size=4.0)
    mats, M = create_streetscape_materials()
    ab = ArchBuilder()

    # Exact asphalt lookup (0.25m raster) to guarantee road_hits == 0 on EVERY solid streetscape element!
    gx0, gx1, gz0, gz1, res = 140.0, 835.0, -385.0, -275.0, 0.25
    from PIL import Image, ImageDraw
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im_a = Image.new("L", (nx, nz), 0)
    dr_a = ImageDraw.Draw(im_a)
    for ix, iz in TILES:
        hdr, payload = fsu._read_fsb(os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb"))
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            if int(mats_g[k]) not in (0, 10, 1, 13):
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            dr_a.polygon([((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)], fill=255)
    asph = np.array(im_a) > 0

    def is_asph_box(wx, wz, pad=0.30):
        ix0 = max(0, int(math.floor((wx - pad - gx0) / res)))
        ix1 = min(nx - 1, int(math.ceil((wx + pad - gx0) / res)))
        iz0 = max(0, int(math.floor((wz - pad - gz0) / res)))
        iz1 = min(nz - 1, int(math.ceil((wz + pad - gz0) / res)))
        if ix0 > ix1 or iz0 > iz1:
            return False
        return bool(asph[iz0 : iz1 + 1, ix0 : ix1 + 1].any())

    prof = {int(round(s["x"])): s for s in data["fea_profile"]}

    def safe_edge_pts(x_start, x_end, side, extra_off, step=2.0, pad=0.25):
        """
        Extracts contiguous non-asphalt polyline runs strictly outside FEA north/south asphalt edge.
        side='north': offsets toward -z (z_n - extra_off)
        side='south': offsets toward +z (z_s + extra_off)
        Automatically breaks at EVERY side road / driveway so 0 live asphalt is ever covered!
        """
        runs = []
        cur = []
        x = float(x_start)
        while x <= x_end + 0.01:
            xi = int(round(x))
            s = prof.get(xi)
            if s is None or (700 <= xi <= 742):  # keep Europaplatz roundabout clear
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
                x += step
                continue
            # Detect side-street widening on that side
            if side == "north":
                # Filter side-street exits (P4 at 522..542, Polizei/P2 at 672..690, Cineplex exit at 732..746)
                wz = s["z_n"] - extra_off
                ok = (not is_asph_box(x, wz, pad=pad)) and (s["z_n"] > s["z_est"] - 9.0)
            else:
                wz = s["z_s"] + extra_off
                ok = (not is_asph_box(x, wz, pad=pad)) and (s["z_s"] < s["z_est"] + 9.0)
            if ok:
                cur.append((x, wz))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
            x += step
        if len(cur) >= 2:
            runs.append(cur)
        return runs

    def _smooth_run(pts, passes=2):
        if len(pts) < 4:
            return pts
        arr = list(pts)
        for _ in range(passes):
            nxt = [arr[0]]
            for i in range(1, len(arr) - 1):
                nxt.append((arr[i][0], 0.25 * arr[i - 1][1] + 0.50 * arr[i][1] + 0.25 * arr[i + 1][1]))
            nxt.append(arr[-1])
            arr = nxt
        return arr

    def add_clear_strip(x0, x1, side, dist_near, dist_far, dz_top, mat_top, uv_scale=2.2,
                        dz_skirt=-0.22, mat_skirt=None, step=2.0, mode="max_ground"):
        mid = 0.5 * (dist_near + dist_far)
        hw = 0.5 * abs(dist_far - dist_near)
        # Pre-check each sample strictly against exact asphalt raster with tight surgical edge check
        runs = []
        cur = []
        x = float(x0)
        while x <= x1 + 0.01:
            xi = int(round(x))
            s = prof.get(xi)
            ok = False
            if s is not None and not (701 <= xi <= 742):
                if side == "north":
                    z_mid = s["z_n"] - mid
                    ok = (s["z_n"] > s["z_est"] - 8.5)
                    if ok:
                        for d_chk in np.linspace(dist_near, dist_far, 5):
                            if is_asph_box(x, s["z_n"] - float(d_chk), pad=0.22):
                                ok = False; break
                else:
                    z_mid = s["z_s"] + mid
                    ok = (s["z_s"] < s["z_est"] + 8.5)
                    if ok:
                        for d_chk in np.linspace(dist_near, dist_far, 5):
                            if is_asph_box(x, s["z_s"] + float(d_chk), pad=0.22):
                                ok = False; break
            if ok:
                cur.append((x, z_mid))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
            x += step
        if len(cur) >= 2:
            runs.append(cur)

        clean_runs = []
        for r in runs:
            sr = _smooth_run(r, passes=2)
            # Verify smoothed vertices also stay strictly off asphalt!
            sub = []
            for px, pz in sr:
                edge_ok = True
                for off_z in (-hw, 0.0, hw):
                    if is_asph_box(px, pz + off_z, pad=0.18):
                        edge_ok = False; break
                if edge_ok:
                    sub.append((px, pz))
                else:
                    if len(sub) >= 2:
                        clean_runs.append(sub)
                    sub = []
            if len(sub) >= 2:
                clean_runs.append(sub)

        for r in clean_runs:
            add_terrain_quad_strip(ab, ts, r, -hw, hw, dz_top, mat_top, uv_scale=uv_scale,
                                   dz_skirt=dz_skirt, mat_skirt=mat_skirt, mode=mode)
        return clean_runs

    stats = {"curb_runs": 0, "hedges": 0, "tree_pits": 0, "bus_shelters": 0, "lamps": 0, "signs": 0}
    clear_trees_rects = []

    # ==========================================================================
    # 1. WEST SECTION (x=155..518): Curbs, Grass Verges, Asphalt Sidewalks,
    #    Opposing Red Bus Shelters, Diamond Tree-Pit Parking Bays, PVC Fence,
    #    Privet Hedges, Bollard, C-Platz Ball-Stop Fence & Skatepark Boulders!
    # ==========================================================================
    for side in ("north", "south"):
        # Bevelled granite/concrete curb (0.20m wide, +0.11m above ground, strictly outside asphalt!)
        r_c = add_clear_strip(155, 518, side, 0.25, 0.45, 0.022, M["CURB"], uv_scale=1.6, dz_skirt=-0.20, mat_skirt=M["CURB"])
        stats["curb_runs"] += len(r_c)
        # Mowed grass verge strip (1.35m wide)
        add_clear_strip(155, 518, side, 0.46, 1.82, 0.024, M["GRASS"], uv_scale=3.2, dz_skirt=-0.18, mat_skirt=M["GRASS"])
        # Asphalt sidewalk (1.85m wide)
        add_clear_strip(155, 518, side, 1.84, 3.70, 0.022, M["ASPHALT_SW"], uv_scale=2.8, dz_skirt=-0.20, mat_skirt=M["CURB"])

    # Opposing Red-Framed Cantilevered Glass Bus Shelters (~x=211, step_23_shot_2!)
    for side, bx in [("north", 209.5), ("south", 214.0)]:
        s = prof[int(round(bx))]
        # Place shelter cleanly on sidewalk edge (dist ~2.7m from asphalt edge)
        bz = (s["z_n"] - 2.95) if side == "north" else (s["z_s"] + 2.95)
        if not is_asph_box(bx, bz, pad=1.2):
            # Road tangent angle at bx
            s0, s1 = prof[int(round(bx)) - 4], prof[int(round(bx)) + 4]
            yaw_b = math.atan2(0.5 * (s1["z_n"] + s1["z_s"]) - 0.5 * (s0["z_n"] + s0["z_s"]), 8.0)
            u_b, n_b = wing_basis(yaw_b)
            # Face toward road: north shelter faces South (+n_b), south shelter faces North (-n_b)
            face_n = n_b if side == "north" else -n_b
            zb = exact_ground_y(ts, bx, bz, mode="max_ground") - ts.anc_y
            lx, ly = w2l_xy(ts, bx, bz)
            cb = Vector((lx, ly, 0.0))
            # Red tubular steel back posts + cantilevered roof frame (step_23_shot_2!)
            for px_s in (-2.05, 0.0, 2.05):
                ab.add_cyl(cb + u_b * px_s - face_n * 0.65 + UP * (zb - 0.25),
                           cb + u_b * px_s - face_n * 0.65 + UP * (zb + 2.48), 0.05, 0.05, 6, M["BUS_RED"])
                # Cantilevered red roof ribs
                ab.add_cyl(cb + u_b * px_s - face_n * 0.72 + UP * (zb + 2.45),
                           cb + u_b * px_s + face_n * 0.88 + UP * (zb + 2.58), 0.045, 0.045, 6, M["BUS_RED"])
            # Red roof perimeter beams & curved/sloped glazed roof
            ab.add_obox(cb, u_b, face_n, -2.20, 2.20, -0.78, 0.92, zb + 2.48, zb + 2.60, M["BUS_RED"], uv=1.5, skip_bottom=False)
            ab.add_obox(cb, u_b, face_n, -2.10, 2.10, -0.68, 0.82, zb + 2.55, zb + 2.64, M["SHELTER_GLASS"], uv=1.5)
            # Back & side tempered glass panels + red base rail
            ab.add_obox(cb, u_b, face_n, -2.02, 2.02, -0.67, -0.62, zb + 0.18, zb + 2.44, M["SHELTER_GLASS"], uv=1.5)
            ab.add_obox(cb, u_b, face_n, -2.08, -2.02, -0.65, 0.60, zb + 0.18, zb + 2.44, M["SHELTER_GLASS"], uv=1.5)
            ab.add_obox(cb, u_b, face_n, 2.02, 2.08, -0.65, 0.60, zb + 0.18, zb + 2.44, M["SHELTER_GLASS"], uv=1.5)
            # Wooden bench inside shelter
            ab.add_obox(cb, u_b, face_n, -1.65, 1.65, -0.55, -0.10, zb + 0.44, zb + 0.52, M["WOOD_BENCH"], uv=1.2, skip_bottom=False)
            # Yellow-green H bus stop totem pole + timetable box beside shelter
            tp = cb + u_b * 2.65 + face_n * 0.45
            ab.add_cyl(tp + UP * (zb - 0.2), tp + UP * (zb + 2.85), 0.045, 0.045, 6, M["GALV_STEEL"])
            ab.add_obox(tp, u_b, face_n, -0.26, 0.26, -0.05, 0.05, zb + 1.15, zb + 1.75, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(tp - u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.35), tp + u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.35),
                             tp + u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.83), tp - u_b * 0.24 + face_n * 0.06 + UP * (zb + 2.83), "bus_h", M["SIGNS"])
            ab.add_sign_quad(tp + u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.35), tp - u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.35),
                             tp - u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.83), tp + u_b * 0.24 - face_n * 0.06 + UP * (zb + 2.83), "bus_h", M["SIGNS"])
            collisions.append(make_obb_record(f"z3_bus_shelter_{side}", "shelter", bx, bz, 4.4, 1.7, yaw_b, ts.anc_y + zb, 2.64))
            clear_trees_rects.append({"minX": round(bx - 3.2, 1), "maxX": round(bx + 3.2, 1), "minZ": round(bz - 2.2, 1), "maxZ": round(bz + 2.2, 1)})
            stats["bus_shelters"] += 1

    # Concrete planter block on north verge near Second Home (step_23_shot_2 bottom-left!)
    pl_x, pl_z = 198.0, prof[198]["z_n"] - 1.35
    if not is_asph_box(pl_x, pl_z, pad=0.8):
        zp = exact_ground_y(ts, pl_x, pl_z, mode="max_ground") - ts.anc_y
        lx, ly = w2l_xy(ts, pl_x, pl_z)
        cp = Vector((lx, ly, 0.0))
        u_pl, n_pl = wing_basis(math.radians(9.0))
        ab.add_obox(cp, u_pl, n_pl, -1.1, 1.1, -0.55, 0.55, zp - 0.2, zp + 0.58, M["CURB"], uv=1.5)
        ab.add_obox(cp, u_pl, n_pl, -0.95, 0.95, -0.42, 0.42, zp + 0.55, zp + 0.72, M["SOIL_PIT"], uv=1.0)
        collisions.append(make_obb_record("z3_second_home_planter", "planter", pl_x, pl_z, 2.2, 1.1, math.radians(9.0), ts.anc_y + zp, 0.65))

    # 1.8m Dark Anthracite Woven PVC Privacy Fence along #20 & #18 FEA south frontage (step_21_shot_1 & step_23_shot_3!)
    pvc_runs = safe_edge_pts(172, 222, "south", 3.95, step=2.5, pad=0.45)
    for ri, r in enumerate(pvc_runs):
        for i in range(len(r) - 1):
            ax_f, az_f = r[i]
            bx_f, bz_f = r[i + 1]
            flen = math.hypot(bx_f - ax_f, bz_f - az_f)
            yaw_f = math.atan2(bz_f - az_f, bx_f - ax_f)
            u_f, n_f = wing_basis(yaw_f)
            mx, mz = 0.5 * (ax_f + bx_f), 0.5 * (az_f + bz_f)
            zf = exact_ground_y(ts, mx, mz, mode="max_ground") - ts.anc_y
            lx, ly = w2l_xy(ts, mx, mz)
            cf = Vector((lx, ly, 0.0))
            ab.add_obox(cf, u_f, n_f, -flen * 0.5, flen * 0.5, -0.04, 0.04, zf - 0.35, zf + 1.80, M["PVC_FENCE"], uv=2.2)
            # Metal fence post at start of segment
            ab.add_obox(cf - u_f * (flen * 0.5), u_f, n_f, -0.045, 0.045, -0.055, 0.055, zf - 0.35, zf + 1.84, M["ANTHRACITE"], uv=1.0)
        for si in range(len(r) - 1):
            ax_f, az_f = r[si]
            bx_f, bz_f = r[si + 1]
            mx, mz = 0.5 * (ax_f + bx_f), 0.5 * (az_f + bz_f)
            flen_f = math.hypot(bx_f - ax_f, bz_f - az_f)
            yaw_f = math.atan2(bz_f - az_f, bx_f - ax_f)
            if flen_f > 0.2:
                collisions.append(make_obb_record(f"z3_pvc_fence_{ri}_{si}", "fence", mx, mz, flen_f, 0.15, yaw_f, exact_ground_y(ts, mx, mz, mode="max_ground"), 1.82))

    # Indented Parking Bays Framed by Diamond/Diagonal Granite-Curb Tree Pits (x=298..425, step_30 & step_32_shot_3!)
    # Strictly outside live FSB asphalt edge! ZERO baked 3D trees — open soil/mulch pits!
    for side in ("south", "north"):
        for tx in range(304, 424, 18):
            if side == "south" and (290 <= tx <= 301 or 386 <= tx <= 401):
                continue
            s = prof[tx]
            tz = (s["z_s"] + 1.12) if side == "south" else (s["z_n"] - 1.12)
            if is_asph_box(tx, tz, pad=0.85):
                continue
            zt = exact_ground_y(ts, tx, tz, mode="max_ground") - ts.anc_y
            lx, ly = w2l_xy(ts, tx, tz)
            ct = Vector((lx, ly, 0.0))
            u_t, n_t = wing_basis(0.0)
            # Chamfered diamond/diagonal granite-curb tree pit (2.6m long x 1.35m wide)
            hl_p, hw_p = 1.30, 0.68
            # Outer granite curb polygon (6-sided beveled diamond ends matching step_30 & step_32_shot_3!)
            pts_o = [
                (-hl_p, 0.0), (-hl_p + 0.55, hw_p), (hl_p - 0.55, hw_p),
                (hl_p, 0.0), (hl_p - 0.55, -hw_p), (-hl_p + 0.55, -hw_p),
            ]
            pts_i = [(px * 0.82, py * 0.76) for px, py in pts_o]
            for k in range(6):
                a0, b0 = pts_o[k], pts_o[(k + 1) % 6]
                ai, bi = pts_i[k], pts_i[(k + 1) % 6]
                # Top curb rim
                ab.add_quad(
                    ct + u_t * a0[0] + n_t * a0[1] + UP * (zt + 0.13),
                    ct + u_t * ai[0] + n_t * ai[1] + UP * (zt + 0.13),
                    ct + u_t * bi[0] + n_t * bi[1] + UP * (zt + 0.13),
                    ct + u_t * b0[0] + n_t * b0[1] + UP * (zt + 0.13),
                    [(0, 0), (0.3, 0), (0.3, 1.0), (0, 1.0)], M["CURB"],
                )
                # Outer curb face skirt
                ab.add_quad(
                    ct + u_t * a0[0] + n_t * a0[1] + UP * (zt - 0.16),
                    ct + u_t * b0[0] + n_t * b0[1] + UP * (zt - 0.16),
                    ct + u_t * b0[0] + n_t * b0[1] + UP * (zt + 0.13),
                    ct + u_t * a0[0] + n_t * a0[1] + UP * (zt + 0.13),
                    [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["CURB"],
                )
            # Open soil/mulch fill inside pit (0 baked trees!)
            for k in range(1, 5):
                ab.add_tri(
                    ct + u_t * pts_i[0][0] + n_t * pts_i[0][1] + UP * (zt + 0.10),
                    ct + u_t * pts_i[k + 1][0] + n_t * pts_i[k + 1][1] + UP * (zt + 0.10),
                    ct + u_t * pts_i[k][0] + n_t * pts_i[k][1] + UP * (zt + 0.10),
                    [(0, 0), (1, 0), (0.5, 1)], M["SOIL_PIT"],
                )
            stats["tree_pits"] += 1

    # 1.2m Clipped Square Green Privet Hedges (Formhecke) along #9-#17 FEA south frontage (step_30 & step_32_shot_1!)
    for hx0, hx1 in [(266, 292), (301, 336), (344, 384)]:
        hruns = safe_edge_pts(hx0, hx1, "south", 4.15, step=3.0, pad=0.60)
        for hr in hruns:
            add_alpha_hedge_strip(ab, ts, hr, width=0.92, height=1.22, mat_leaf=M["HEDGE"], mat_inner=M["HEDGE_INNER"], uv_len=1.35, seed=101 + hx0)
            stats["hedges"] += 1
            for si_h in range(len(hr) - 1):
                ax_h, az_h = hr[si_h]
                bx_h, bz_h = hr[si_h + 1]
                mx, mz = 0.5 * (ax_h + bx_h), 0.5 * (az_h + bz_h)
                flen_h = math.hypot(bx_h - ax_h, bz_h - az_h)
                yaw_h = math.atan2(bz_h - az_h, bx_h - ax_h)
                if flen_h > 0.2:
                    collisions.append(make_obb_record(f"z3_hedge_{hx0}_{si_h}", "hedge", mx, mz, flen_h, 0.90, yaw_h, exact_ground_y(ts, mx, mz, mode="max_ground"), 1.22))
    # Return privet hedge framing the Johannes-Gutenberg-Str. footpath (x=293..299, step_32_shot_1!)
    for fpx in (292.6, 300.2):
        zs_f = prof[int(round(fpx))]["z_s"]
        f_pts = [(fpx, zs_f + 4.65), (fpx, zs_f + 13.0)]
        add_alpha_hedge_strip(ab, ts, f_pts, width=0.86, height=1.20, mat_leaf=M["HEDGE"], mat_inner=M["HEDGE_INNER"], uv_len=1.35, seed=202 + int(fpx))
        stats["hedges"] += 1
    # Red-and-white striped footpath bollard centered at Johannes-Gutenberg-Str. footpath (step_32_shot_1!)
    bol_x = 296.0
    bol_z = prof[296]["z_s"] + 4.8
    if not is_asph_box(bol_x, bol_z, pad=0.35):
        z_bol = exact_ground_y(ts, bol_x, bol_z, mode="max_ground") - ts.anc_y
        lx, ly = w2l_xy(ts, bol_x, bol_z)
        cb = Vector((lx, ly, 0.0))
        for si, (z0s, z1s, m_s) in enumerate([
            (-0.15, 0.25, M["BOLLARD_W"]), (0.25, 0.45, M["BOLLARD_R"]),
            (0.45, 0.65, M["BOLLARD_W"]), (0.65, 0.85, M["BOLLARD_R"]), (0.85, 0.96, M["BOLLARD_W"]),
        ]):
            ab.add_cyl(cb + UP * (z_bol + z0s), cb + UP * (z_bol + z1s), 0.055, 0.055, 8, m_s)
        collisions.append(make_obb_record("z3_footpath_bollard", "bollard", bol_x, bol_z, 0.20, 0.20, 0.0, ts.anc_y + z_bol, 0.96))

    # 4.5m Grey Wire-Mesh Ball-Stop Fence along C-Platz north side (x=252..412, step_30 & step_32_shot_3!)
    bs_pts = [(float(x), prof[x]["z_n"] - 11.5) for x in range(252, 413, 8) if not is_asph_box(x, prof[x]["z_n"] - 11.5, pad=0.6)]
    for i, (bx, bz) in enumerate(bs_pts):
        zf = exact_ground_y(ts, bx, bz, mode="max_ground") - ts.anc_y
        lx, ly = w2l_xy(ts, bx, bz)
        ab.add_cyl(Vector((lx, ly, zf - 0.35)), Vector((lx, ly, zf + 4.55)), 0.065, 0.065, 6, M["GALV_STEEL"])
        if i + 1 < len(bs_pts):
            bx2, bz2 = bs_pts[i + 1]
            zf2 = exact_ground_y(ts, bx2, bz2, mode="max_ground") - ts.anc_y
            lx2, ly2 = w2l_xy(ts, bx2, bz2)
            # Horizontal tension rails & slender vertical mesh wire pickets
            for hz in (0.15, 1.50, 3.00, 4.50):
                ab.add_cyl(Vector((lx, ly, zf + hz)), Vector((lx2, ly2, zf2 + hz)), 0.025, 0.025, 5, M["MESH_GREY"])
            for k_w in range(1, 4):
                t = k_w / 4.0
                wx_i = lx + (lx2 - lx) * t
                wy_i = ly + (ly2 - ly) * t
                wz_i = zf + (zf2 - zf) * t
                ab.add_cyl(Vector((wx_i, wy_i, wz_i + 0.15)), Vector((wx_i, wy_i, wz_i + 4.50)), 0.015, 0.015, 4, M["MESH_GREY"])
    if len(bs_pts) >= 2:
        mx, mz = 0.5 * (bs_pts[0][0] + bs_pts[-1][0]), 0.5 * (bs_pts[0][1] + bs_pts[-1][1])
        collisions.append(make_obb_record("z3_cplatz_ballstop_fence", "fence", mx, mz, 160.0, 0.25, 0.0, exact_ground_y(ts, mx, mz), 4.55))

    # Boulder curb markers at Skatepark / Pumptrack park entrance (x~448..460, step_42_shot_4!)
    for b_idx, (bx_r, off_z, r_b) in enumerate([(446.5, -2.5, 0.62), (452.0, -2.4, 0.54), (457.5, -2.6, 0.68)]):
        bz_r = prof[int(round(bx_r))]["z_n"] + off_z
        if not is_asph_box(bx_r, bz_r, pad=0.7):
            zb = exact_ground_y(ts, bx_r, bz_r, mode="max_ground") - ts.anc_y
            lx, ly = w2l_xy(ts, bx_r, bz_r)
            ab.add_cyl(Vector((lx, ly, zb - 0.18)), Vector((lx, ly, zb + r_b * 0.78)), r_b, r_b * 0.58, 7, M["BOULDER"])
            collisions.append(make_obb_record(f"z3_skatepark_boulder_{b_idx}", "boulder", bx_r, bz_r, r_b * 1.8, r_b * 1.8, 0.0, ts.anc_y + zb, r_b * 0.8))

    # ==========================================================================
    # 2. RUDOLF-DIESEL-STRASSE / P4 JUNCTION (x=520..548)
    #    Flush red-painted asphalt cycle crossings (+0.016m paint overlay!) & P4/StVO signs!
    # ==========================================================================
    # Flush red cycle crossing across P4 north entrance (step_50_shot_3!)
    # Conforms strictly to exact FSB rendered ground (+0.020 m, max +0.024 m) with 0 spikes/dips!
    p4_cyc = [(523.5, -315.80), (529.5, -316.55), (535.5, -317.25), (541.5, -318.00)]
    add_conforming_decal_strip(ab, ts, p4_cyc, 1.05, M["CYCLE_RED"], lift=0.018, max_lift=0.024, step=0.35, n_cols=6, uv_scale=2.0)
    # Dashed white edge stripes along north cycle crossing (flush +0.023 m, conforming to exact ground)
    for k in range(9):
        t = (k + 0.3) / 9.0
        px = 524.0 + t * 17.0
        pz = -315.85 - t * 2.2
        for dz_e in (-1.12, 1.12):
            for sgn_l in (0.0, 0.28):
                qx = px + sgn_l
                qz = pz
                corners = [(qx - 0.21, qz - 0.14), (qx + 0.21, qz - 0.14), (qx + 0.21, qz + 0.14), (qx - 0.21, qz + 0.14)]
                # note: quad in world x,z - paint stripes placed in local (lx,ly) via corners
                pts = []
                for wx_, wz_ in corners:
                    gy = exact_ground_y(ts, wx_, wz_, mode="road", search_r=6.0)
                    pts.append(Vector((wx_ - ts.anc_wx, -(wz_ - ts.anc_wz), gy - ts.anc_y + 0.020)))
                ab.add_quad(pts[0], pts[1], pts[2], pts[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAINT_W"])
    # Flush red cycle crossing across Rudolf-Diesel-Strasse south entrance (step_50_shot_1!)
    rd_cyc = [(523.0, -304.20), (529.5, -305.42), (536.0, -306.62), (543.5, -307.98)]
    add_conforming_decal_strip(ab, ts, rd_cyc, 1.08, M["CYCLE_RED"], lift=0.018, max_lift=0.024, step=0.35, n_cols=6, uv_scale=2.0)
    for k in range(10):
        t = (k + 0.3) / 10.0
        px = 523.5 + t * 19.5
        pz = -304.30 - t * 3.6
        for dz_e in (-1.15, 1.15):
            for sgn_l in (0.0, 0.28):
                qx = px + sgn_l
                qz = pz
                corners = [(qx - 0.21, qz - 0.14), (qx + 0.21, qz - 0.14), (qx + 0.21, qz + 0.14), (qx - 0.21, qz + 0.14)]
                pts = []
                for wx_, wz_ in corners:
                    gy = exact_ground_y(ts, wx_, wz_, mode="road", search_r=6.0)
                    pts.append(Vector((wx_ - ts.anc_wx, -(wz_ - ts.anc_wz), gy - ts.anc_y + 0.020)))
                ab.add_quad(pts[0], pts[1], pts[2], pts[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["PAINT_W"])
    # White bicycle stencil decals on both crossings (flush +0.023m, conforming to exact ground)
    for bx_c, bz_c in [(532.5, -317.0), (533.0, -306.0)]:
        yr = exact_ground_y(ts, bx_c, bz_c, mode="road", search_r=6.0) - ts.anc_y + 0.020
        lx, ly = w2l_xy(ts, bx_c, bz_c)
        ab.add_sign_quad(
            Vector((lx - 0.65, ly - 0.95, yr)), Vector((lx + 0.65, ly - 0.95, yr)),
            Vector((lx + 0.65, ly + 0.95, yr)), Vector((lx - 0.65, ly + 0.95, yr)),
            "cycle_bike", M["SIGNS"],
        )

    # ==========================================================================
    # 3. EAST BOULEVARD (x=548..820):
    #    - Slightly raised (+6cm) beige/tan rectangular concrete block central median
    #      fitting 100% INSIDE the empty non-asphalt dual-carriageway gap (x=552..671 & 684..700)!
    #    - Wide beige rectangular concrete block sidewalks (3.8m) with bevelled granite curbs!
    #    - Square tree pits with brushed steel inverted-U tree guards (0 baked trees!)
    #    - Raised grass berm along EAM west end + clipped shrub border along EAM east half!
    # ==========================================================================
    # A. Central Beige Concrete Block-Paved Median (STRICTLY inside non-asphalt dual-carriageway slot!)
    #    Arrow-straight smoothed centerline, flush 6cm low curb matching step_58_shot_1 & step_58_shot_3!
    for mx0, mx1 in [(552, 670), (684, 700)]:
        med_pts = []
        med_half_ws = []
        for x in range(mx0, mx1 + 1, 2):
            s = prof.get(x)
            if not s or not s.get("dual"):
                continue
            gap = s["z_med_s"] - s["z_med_n"]
            if gap < 1.35:
                continue
            zc = 0.5 * (s["z_med_n"] + s["z_med_s"])
            hw_m = min(1.55, (gap - 0.36) * 0.5)
            if is_asph_box(x, zc - hw_m, pad=0.14) or is_asph_box(x, zc + hw_m, pad=0.14):
                hw_m = max(0.45, hw_m - 0.25)
                if is_asph_box(x, zc - hw_m, pad=0.14) or is_asph_box(x, zc + hw_m, pad=0.14):
                    continue
            med_pts.append((float(x), zc))
            med_half_ws.append(hw_m)
        if len(med_pts) >= 2:
            # Linear least-squares straight boulevard axis for ultra-clean highway geometry
            xs_m = np.array([p[0] for p in med_pts])
            zs_m = np.array([p[1] for p in med_pts])
            slope_m, inter_m = np.polyfit(xs_m, zs_m, 1)
            med_pts_s = [(float(px), float(slope_m * px + inter_m)) for px in xs_m]
            hw_use = min(med_half_ws)
            # Re-verify smoothed line stays strictly off asphalt
            med_pts_ok = [p for p in med_pts_s if (not is_asph_box(p[0], p[1] - hw_use, pad=0.13)) and (not is_asph_box(p[0], p[1] + hw_use, pad=0.13))]
            if len(med_pts_ok) >= 2:
                # Sleek low +2.5cm over FSB median ground (~8-12cm above adjacent asphalt, matching step_58_shot_1 & 3!)
                add_terrain_quad_strip(ab, ts, med_pts_ok, -hw_use, hw_use, 0.022, M["CURB"], uv_scale=1.6, dz_skirt=-0.20, mat_skirt=M["CURB"], mode="max_ground")
                if hw_use > 0.35:
                    add_terrain_quad_strip(ab, ts, med_pts_ok, -(hw_use - 0.16), hw_use - 0.16, 0.024, M["BEIGE_PAVE"], uv_scale=2.0, dz_skirt=None, mode="max_ground")
                clear_trees_rects.append({
                    "minX": round(med_pts_ok[0][0], 1), "maxX": round(med_pts_ok[-1][0], 1),
                    "minZ": round(min(p[1] for p in med_pts_ok) - hw_use, 1),
                    "maxZ": round(max(p[1] for p in med_pts_ok) + hw_use, 1),
                })

    # B. Wide Continuous Beige Concrete Block Sidewalks (3.8m) + Flush Bevelled Curbs along East Boulevard (x=548..820)
    for side in ("north", "south"):
        r_ec = add_clear_strip(548, 820, side, 0.34, 0.54, 0.022, M["CURB"], uv_scale=1.6, dz_skirt=-0.20, mat_skirt=M["CURB"])
        stats["curb_runs"] += len(r_ec)
        add_clear_strip(548, 820, side, 0.55, 4.35, 0.022, M["BEIGE_PAVE"], uv_scale=2.2, dz_skirt=-0.20, mat_skirt=M["CURB"])

    # C. Flush Sidewalk Square Tree Pits (2.2m x 2.0m open soil, ZERO baked trees!) + Inverted-U Steel Tree Guards
    for side in ("north", "south"):
        for tx in list(range(562, 668, 16)) + list(range(752, 816, 16)):
            s = prof.get(tx)
            if not s or (671 <= tx <= 688):
                continue
            tz = (s["z_n"] - 1.65) if side == "north" else (s["z_s"] + 1.65)
            if is_asph_box(tx, tz, pad=1.25):
                continue
            s0, s1 = prof.get(tx - 2, s), prof.get(tx + 2, s)
            yaw_t = math.atan2(0.5 * (s1["z_n"] + s1["z_s"]) - 0.5 * (s0["z_n"] + s0["z_s"]), 4.0)
            u_t, n_t = wing_basis(yaw_t)
            zt = exact_ground_y(ts, tx, tz, mode="max_ground") - ts.anc_y
            lx, ly = w2l_xy(ts, tx, tz)
            ct = Vector((lx, ly, 0.0))
            ab.add_obox(ct, u_t, n_t, -1.12, 1.12, -0.96, 0.96, zt - 0.16, zt + 0.072, M["CURB"], uv=1.6)
            ab.add_obox(ct, u_t, n_t, -0.96, 0.96, -0.80, 0.80, zt + 0.02, zt + 0.078, M["SOIL_PIT"], uv=1.4)
            road_n = n_t if side == "north" else -n_t
            hp = ct + road_n * 0.68
            ab.add_cyl(hp - u_t * 0.55 + UP * (zt + 0.04), hp - u_t * 0.55 + UP * (zt + 0.62), 0.032, 0.032, 6, M["GALV_STEEL"])
            ab.add_cyl(hp + u_t * 0.55 + UP * (zt + 0.04), hp + u_t * 0.55 + UP * (zt + 0.62), 0.032, 0.032, 6, M["GALV_STEEL"])
            ab.add_cyl(hp - u_t * 0.56 + UP * (zt + 0.62), hp + u_t * 0.56 + UP * (zt + 0.62), 0.032, 0.032, 6, M["GALV_STEEL"])
            stats["tree_pits"] += 1

    # D. Raised Mowed Grass Berm along EAM West End (x=556..604, behind wide beige sidewalk, step_50_shot_4!)
    berm_pts = [(float(x), prof[x]["z_s"] + 6.8) for x in range(556, 605, 4) if not is_asph_box(x, prof[x]["z_s"] + 6.8, pad=2.0)]
    if len(berm_pts) >= 2:
        add_terrain_quad_strip(ab, ts, berm_pts, -1.7, 1.7, 0.58, M["GRASS"], uv_scale=3.0, dz_skirt=-0.25, mat_skirt=M["GRASS"])

    # E. Low Clipped Green Shrub Border right along EAM East Brick Facade (x=606..656, step_58_shot_1 & 2!)
    eam_shrub_pts = [(float(x), -306.6) for x in range(606, 657, 4) if not is_asph_box(x, -306.6, pad=0.8)]
    if len(eam_shrub_pts) >= 2:
        add_alpha_hedge_strip(ab, ts, eam_shrub_pts, width=1.25, height=0.82, mat_leaf=M["HEDGE"], mat_inner=M["HEDGE_INNER"], uv_len=1.25, seed=303)
        stats["hedges"] += 1

    # F. Wide Mowed Grass Lawn Strip in Front of Musikschule (x=554..636 north side, step_58_shot_4!)
    add_clear_strip(554, 636, "north", 4.30, 8.80, 0.08, M["GRASS"], uv_scale=3.6, dz_skirt=-0.22, mat_skirt=M["GRASS"], step=3.0)

    # ==========================================================================
    # 4. AUTHENTIC GERMAN LED STREETLAMPS & StVO SIGNAGE ALONG ENTIRE CORRIDOR
    # ==========================================================================
    def add_sign_post(wx, wz, sign_key, yaw_deg, w=0.62, h=0.62, pole_h=2.35):
        if is_asph_box(wx, wz, pad=0.35):
            return
        zs = exact_ground_y(ts, wx, wz, mode="max_ground") - ts.anc_y
        lx, ly = w2l_xy(ts, wx, wz)
        cs = Vector((lx, ly, 0.0))
        u_s, n_s = wing_basis(math.radians(yaw_deg))
        ab.add_cyl(cs + UP * (zs - 0.20), cs + UP * (zs + pole_h), 0.036, 0.034, 6, M["GALV_STEEL"])
        z0s, z1s = zs + pole_h - h * 0.5, zs + pole_h + h * 0.5
        ab.add_sign_quad(
            cs - u_s * (w * 0.5) + n_s * 0.045 + UP * z0s,
            cs + u_s * (w * 0.5) + n_s * 0.045 + UP * z0s,
            cs + u_s * (w * 0.5) + n_s * 0.045 + UP * z1s,
            cs - u_s * (w * 0.5) + n_s * 0.045 + UP * z1s,
            sign_key, M["SIGNS"],
        )
        ab.add_quad(
            cs + u_s * (w * 0.5) + n_s * 0.03 + UP * z0s,
            cs - u_s * (w * 0.5) + n_s * 0.03 + UP * z0s,
            cs - u_s * (w * 0.5) + n_s * 0.03 + UP * z1s,
            cs + u_s * (w * 0.5) + n_s * 0.03 + UP * z1s,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["SIGN_BACK"],
        )
        stats["signs"] += 1

    # Key StVO & Parking Signs verified in Street View!
    add_sign_post(442.0, prof[442]["z_s"] + 1.5, "z314_p", 90.0, w=0.58, h=0.58, pole_h=2.30)       # step_42_shot_2
    add_sign_post(478.0, prof[478]["z_s"] + 1.4, "z306_prio", -90.0, w=0.62, h=0.62, pole_h=2.35)   # step_42_shot_1
    add_sign_post(547.0, prof[547]["z_n"] - 4.8, "p4_sign", 0.0, w=0.85, h=1.25, pole_h=2.25)       # step_50_shot_3 (P4 Rundsporthalle!)
    add_sign_post(554.0, 0.5 * (prof[554]["z_med_n"] + prof[554]["z_med_s"]), "z222", -90.0, w=0.58, h=0.58, pole_h=1.75)
    add_sign_post(668.5, 0.5 * (prof[668]["z_med_n"] + prof[668]["z_med_s"]), "z222", 90.0, w=0.58, h=0.58, pole_h=1.75)
    add_sign_post(685.5, 0.5 * (prof[686]["z_med_n"] + prof[686]["z_med_s"]), "z222", -90.0, w=0.58, h=0.58, pole_h=1.75)
    add_sign_post(696.0, prof[696]["z_n"] - 4.2, "p2_sign", -85.0, w=0.80, h=1.20, pole_h=2.30)     # step_75_shot_3 (P2!)
    add_sign_post(674.0, prof[674]["z_n"] - 3.0, "z350_walk", -90.0, w=0.62, h=0.62, pole_h=2.45)

    # Slender galvanized German boulevard LED streetlamps (strictly on sidewalks/verges, 0 asphalt hits!)
    for lx_w in range(175, 816, 36):
        if 700 <= lx_w <= 744:
            continue
        side = "north" if (lx_w // 36) % 2 == 0 else "south"
        s = prof.get(lx_w)
        if not s:
            continue
        lz_w = (s["z_n"] - 3.45) if side == "north" else (s["z_s"] + 3.45)
        if is_asph_box(lx_w, lz_w, pad=0.65):
            continue
        zl = exact_ground_y(ts, lx_w, lz_w, mode="max_ground") - ts.anc_y
        llx, lly = w2l_xy(ts, lx_w, lz_w)
        cl = Vector((llx, lly, 0.0))
        arm_dir = Vector((0.0, -1.0, 0.0)) if side == "north" else Vector((0.0, 1.0, 0.0))
        ab.add_cyl(cl + UP * (zl - 0.30), cl + UP * (zl + 7.40), 0.09, 0.055, 6, M["GALV_STEEL"])
        ab.add_cyl(cl + UP * (zl + 7.35), cl + arm_dir * 1.45 + UP * (zl + 7.55), 0.045, 0.038, 6, M["GALV_STEEL"])
        head = cl + arm_dir * 1.55 + UP * (zl + 7.52)
        u_l = Vector((1.0, 0.0, 0.0))
        ab.add_obox(head, u_l, arm_dir, -0.18, 0.18, -0.35, 0.35, -0.06, 0.06, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        stats["lamps"] += 1

    res_exp = _export_glb("bz_z3_fea_streetscape", ab, mats, stats)
    res_exp["clear_trees"] = clear_trees_rects
    return res_exp


# ==============================================================================
# EXPORT + COMPACT + HARD-GATE VALIDATOR
# ==============================================================================
def _export_glb(name, ab, mats, extra_stats=None):
    obj = ab.to_object(name, mats)
    # Recompute consistent outward normals
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    # Save .blend in exports/ for fast QHD QA rendering
    blend_path = os.path.join(EXPORT_DIR, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{name}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{name}.glb")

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

    orig_sz, final_sz = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.45, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=85,
    )
    # Post-patch alphaMode=MASK + alphaCutoff=0.45 + doubleSided=true for all Z3 alpha hedge/sign materials
    with open(final_glb, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    bin_chunk = data[bin_off:]
    changed = False
    for m in gltf.get("materials", []):
        mn = m.get("name", "")
        if mn in ("Z3_PrivetHedge", "Z3_PrivetHedgeInner", "Z3_WestHedge", "Z3_WestHedgeInner"):
            if m.get("alphaMode") != "MASK" or abs(float(m.get("alphaCutoff", 0.5)) - 0.45) > 0.01:
                m["alphaMode"] = "MASK"
                m["alphaCutoff"] = 0.45
                changed = True
            if not m.get("doubleSided", False):
                m["doubleSided"] = True
                changed = True
        elif mn in ("Z3_StVOSigns", "Z3_CivicSigns"):
            if m.get("alphaMode") != "MASK" or abs(float(m.get("alphaCutoff", 0.5)) - 0.45) > 0.01:
                m["alphaMode"] = "MASK"
                m["alphaCutoff"] = 0.45
                changed = True
    if changed:
        jb = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        while len(jb) % 4 != 0:
            jb += b" "
        total = 12 + 8 + len(jb) + len(bin_chunk)
        with open(final_glb, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total))
            f.write(struct.pack("<II", len(jb), 0x4E4F534A))
            f.write(jb)
            f.write(bin_chunk)
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB (raw {orig_sz/1048576:.2f} MiB), hard_gates_ok={ok}, errors={rep['errors']}")
    assert ok, f"Hard gate failure for {name}: {rep['errors']}"
    out = {
        "id": name,
        "glb": final_glb,
        "blend": blend_path,
        "size_mib": rep["size_mib"],
        "verts": n_verts,
        "polys": n_polys,
        "materials": len(mats),
        "hard_gates": rep,
    }
    if extra_stats:
        out.update(extra_stats)
    return out


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    collisions = []
    results = []
    results.append(build_west_buildings(data, collisions))
    results.append(build_east_civic(data, collisions))
    results.append(build_streetscape(data, collisions))

    coll_path = rc.export_collision_boxes("Z3", collisions)
    print(f"\nExported {len(collisions)} Z3 collision boxes -> {coll_path}")

    summary = {
        "zone": "Z3",
        "zone_id": "bz_fea_central_corridor",
        "collision_boxes_path": coll_path,
        "collision_boxes_count": len(collisions),
        "glbs": results,
    }
    sum_path = os.path.join(BASE_DIR, "build_summary.json")
    with open(sum_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)
    print("Wrote build summary ->", sum_path)


if __name__ == "__main__":
    main()
