#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic DriveSim 3.0.0 Blender Sector Builder for Zone C:
Fuldabrueck (Bergshausen, Doernhagen, Dennhausen) & Lohfelden:
  1. fuldabrueck_bergshausen_core.glb
  2. fuldabrueck_doernhagen_dennhausen.glb
  3. lohfelden_hauptstrasse_zentrum.glb
  4. lohfelden_residential_hoefe.glb
  5. lohfelden_industriepark_a7.glb

Architectural standards:
  - Exact real FSB footprints, eave/ridge heights & terrain elevations
  - -1.85 m below lowest downhill corner foundation skirts (0 floating on Fulda slopes!)
  - Mandatory THA-7 Window Kit (THA7WindowAtlasDE glazing, opaque SpandrelPanelDE spandrels)
  - Dedicated opaque matte GarageDoorSteelDE & LoadingDockDoorDE (strictly 0.0 emissive!)
  - Authentic Innenhoefe: paved parking bays with white stall lines & wheel stops, brick
    courtyard walls with concrete coping, footpaths, low hedges/fences, galvanized bike
    racks & German Muellboxen (plus HGV truck aprons & dock bays in Industriepark A7!)
  - Strict gates: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 baked geometric trees, 0 Cyrillic

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/fuldabrueck_lohfelden_east_v300/build_zone_c_sectors.py
"""

import json
import math
import os
import sys
import struct
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_LOCAL = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
DATA_JSON = os.path.join(BASE_DIR, "zone_c_sectors_data.json")

sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/baunatal_v300")
sys.path.insert(0, "/home/user/Documents/driving-simulator.blend/models/shared")
import baunatal_core_fsb_utils as fsu
import tha7_window_kit as twk

os.makedirs(OUT_LOCAL, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)


# ==============================================================================
# FAST BMESH ARCHITECTURAL BUILDER
# ==============================================================================
class ArchMeshBuilder:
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
        for loop, uv in zip(f.loops, uvs):
            loop[self.uv_layer].uv = uv
        return f

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2, p3], uvs, mat_idx, smooth=smooth)

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        return self.add_poly([p0, p1, p2], uvs, mat_idx, smooth=smooth)

    def add_obb_box(self, cx, cy, z0, z1, ux, uy, vx, vy, hl, hw, mat_side, mat_top=None, mat_bot=None, uv_scale=3.0):
        if z1 <= z0 + 1e-4 or hl <= 1e-4 or hw <= 1e-4:
            return
        u = Vector((ux, uy, 0.0))
        v = Vector((vx, vy, 0.0))
        c = Vector((cx, cy, 0.0))
        if u.x * v.y - u.y * v.x < 0.0:
            v = -v
        b0 = c - u * hl - v * hw + Vector((0, 0, z0))
        b1 = c + u * hl - v * hw + Vector((0, 0, z0))
        b2 = c + u * hl + v * hw + Vector((0, 0, z0))
        b3 = c - u * hl + v * hw + Vector((0, 0, z0))
        t0 = b0 + Vector((0, 0, z1 - z0))
        t1 = b1 + Vector((0, 0, z1 - z0))
        t2 = b2 + Vector((0, 0, z1 - z0))
        t3 = b3 + Vector((0, 0, z1 - z0))
        L, W, H = 2.0 * hl, 2.0 * hw, z1 - z0
        su, sv, sh = L / uv_scale, W / uv_scale, H / uv_scale
        self.add_quad(b0, b1, t1, t0, [(0, 0), (su, 0), (su, sh), (0, sh)], mat_side)
        self.add_quad(b1, b2, t2, t1, [(0, 0), (sv, 0), (sv, sh), (0, sh)], mat_side)
        self.add_quad(b2, b3, t3, t2, [(0, 0), (su, 0), (su, sh), (0, sh)], mat_side)
        self.add_quad(b3, b0, t0, t3, [(0, 0), (sv, 0), (sv, sh), (0, sh)], mat_side)
        if mat_top is not None:
            self.add_quad(t0, t1, t2, t3, [(0, 0), (su, 0), (su, sv), (0, sv)], mat_top)
        if mat_bot is not None:
            self.add_quad(b3, b2, b1, b0, [(0, 0), (su, 0), (su, sv), (0, sv)], mat_bot)


# ==============================================================================
# TERRAIN SAMPLER FROM EXTRACTED 2.5m GRID
# ==============================================================================
class GridTerrain:
    def __init__(self, gdict, anchor_wx, anchor_wz, anchor_y):
        self.x0 = float(gdict["x0"])
        self.z0 = float(gdict["z0"])
        self.step = float(gdict["step"])
        self.nx = int(gdict["nx"])
        self.nz = int(gdict["nz"])
        self.H = gdict["heights"]
        self.ax = float(anchor_wx)
        self.az = float(anchor_wz)
        self.ay = float(anchor_y)

    def h_world(self, wx, wz):
        fx = (wx - self.x0) / self.step
        fz = (wz - self.z0) / self.step
        i = max(0, min(self.nx - 2, int(math.floor(fx))))
        j = max(0, min(self.nz - 2, int(math.floor(fz))))
        tx = max(0.0, min(1.0, fx - i))
        tz = max(0.0, min(1.0, fz - j))
        h00 = self.H[j][i]
        h10 = self.H[j][i + 1]
        h01 = self.H[j + 1][i]
        h11 = self.H[j + 1][i + 1]
        if tx + tz <= 1.0:
            return h00 + (h10 - h00) * tx + (h01 - h00) * tz
        return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)

    def to_local_xy(self, wx, wz):
        return (wx - self.ax, -(wz - self.az))

    def to_local_dir(self, dx, dz):
        return (dx, -dz)

    def local_z(self, wx, wz, extra=0.0):
        return (self.h_world(wx, wz) - self.ay) + extra


# ==============================================================================
# PBR MATERIALS (STRICT GLASS-ONLY NIGHT EMISSIVE COMPLIANCE!)
# ==============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_solid_mat(name, rgb, roughness=0.65, metallic=0.0, spec=0.30):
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


def make_pbr_mat(name, diff_file, nor_file=None, rough=0.84, metallic=0.0, spec=0.26, nor_str=0.65, tint=None):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    dp = os.path.join(TEX_DIR, diff_file)
    td = nt.nodes.new("ShaderNodeTexImage")
    im_d = bpy.data.images.load(dp, check_existing=True)
    im_d.pack()
    td.image = im_d
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(td.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_file:
        np_path = os.path.join(TEX_DIR, nor_file)
        if os.path.exists(np_path):
            tn = nt.nodes.new("ShaderNodeTexImage")
            im_n = bpy.data.images.load(np_path, check_existing=True)
            im_n.colorspace_settings.name = "Non-Color"
            im_n.pack()
            tn.image = im_n
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = nor_str
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials():
    return [
        # 0: Mandatory THA-7 photorealistic German 4x2 window atlas (ONLY night-emissive surface!)
        twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.24, spec=0.62),
        # 1: Dedicated opaque dark-anthracite stairwell spandrel panel (strictly 0.0 emissive!)
        twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10),
        # 2: Dedicated opaque matte ribbed painted-steel German garage door (0.0 emissive!)
        make_pbr_mat("GarageDoorSteelDE", "garage_door_steel.jpg", None, rough=0.56, metallic=0.22, spec=0.38),
        # 3: Opaque industrial sectional loading dock bay door (0.0 emissive!)
        make_pbr_mat("LoadingDockDoorDE", "loading_dock_door.jpg", None, rough=0.58, metallic=0.25, spec=0.34),
        # 4: German residential/commercial entrance door (0.0 emissive!)
        make_pbr_mat("EntranceDoorDE", "entrance_door_de.jpg", None, rough=0.42, metallic=0.24, spec=0.42),
        # 5..6: Village high-street & Industriepark A7 fascia signs (0.0 emissive!)
        make_pbr_mat("VillageSignDE", "village_signs_de.jpg", None, rough=0.40, metallic=0.05, spec=0.36),
        make_pbr_mat("IndustrieparkSignDE", "industriepark_signs_de.jpg", None, rough=0.40, metallic=0.08, spec=0.36),
        # 7..11: 5 Poly Haven Hessian stucco plasters sharing 1 base stucco texture via baseColorFactor tint!
        make_pbr_mat("StuccoCreamDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(1.00, 0.94, 0.80)),
        make_pbr_mat("StuccoWhiteDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55),
        make_pbr_mat("StuccoOchreDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(0.95, 0.82, 0.60)),
        make_pbr_mat("StuccoGreyDE",  "stucco_white.jpg", "stucco_nor.jpg", rough=0.85, nor_str=0.55, tint=(0.82, 0.83, 0.81)),
        make_pbr_mat("StuccoTerraDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(0.92, 0.72, 0.60)),
        # 12..14: Nordhessen Fachwerk + Red & Buff Klinker brick (facades + courtyard brick walls!)
        make_pbr_mat("HessianFachwerkDE", "hessian_fachwerk.jpg", "stucco_nor.jpg", rough=0.84, nor_str=0.55),
        make_pbr_mat("KlinkerRedDE",  "klinker_red.jpg",  "klinker_red_nor.jpg", rough=0.84, nor_str=0.72),
        make_pbr_mat("KlinkerBuffDE", "klinker_buff.jpg", "klinker_red_nor.jpg", rough=0.84, nor_str=0.65),
        # 15..16: Industrial ribbed Trapezblech sandwich cladding (light silver + dark slate fascia)
        make_pbr_mat("CladdingSteelLightDE", "cladding_steel.jpg", None, rough=0.48, metallic=0.36, spec=0.46, tint=(0.90, 0.92, 0.94)),
        make_pbr_mat("CladdingSteelDarkDE",  "cladding_steel.jpg", None, rough=0.46, metallic=0.40, spec=0.44, tint=(0.30, 0.34, 0.40)),
        # 17..18: Poly Haven pitched roofs (clay tile + dark slate)
        make_pbr_mat("RoofClayDE",  "roof_clay.jpg",  "roof_clay_nor.jpg",  rough=0.76, nor_str=0.75),
        make_pbr_mat("RoofSlateDE", "roof_slate.jpg", "roof_clay_nor.jpg",  rough=0.72, nor_str=0.68),
        # 19..20: Plinth concrete & Hessian sandstone foundation
        make_pbr_mat("PlinthConcDE",  "concrete_plinth.jpg", None, rough=0.88, spec=0.20),
        make_pbr_mat("PlinthStoneDE", "stone_plinth.jpg",    None, rough=0.88, spec=0.22),
        # 21..23: Courtyard surfaces (asphalt + Verbundpflaster + low architectural hedge)
        make_pbr_mat("CourtyardAsphaltDE", "courtyard_asphalt.jpg", None, rough=0.88, spec=0.16),
        make_pbr_mat("CourtyardPaverDE",   "courtyard_pavers.jpg",  None, rough=0.86, spec=0.18),
        make_pbr_mat("HedgeFoliageDE",     "hedge_foliage.jpg",     None, rough=0.92, spec=0.10),
        # 24..35: Crisp trims, steel, timber, lines, German bins, flat roof gravel & industrial skylights
        make_solid_mat("TrimWhitePVC",      (0.91, 0.91, 0.90), roughness=0.46, metallic=0.0,  spec=0.35),
        make_solid_mat("MetalGalvDE",       (0.64, 0.67, 0.70), roughness=0.36, metallic=0.72, spec=0.54),
        make_solid_mat("AnthraciteSteelDE", (0.15, 0.16, 0.18), roughness=0.44, metallic=0.42, spec=0.42),
        make_solid_mat("PaintLineWhiteDE",  (0.93, 0.93, 0.91), roughness=0.78, metallic=0.0,  spec=0.18),
        make_solid_mat("PaintLineYellowDE", (0.90, 0.72, 0.10), roughness=0.72, metallic=0.0,  spec=0.22),
        make_solid_mat("TimberWarmDE",      (0.36, 0.24, 0.15), roughness=0.82, metallic=0.0,  spec=0.18),
        make_solid_mat("BinGreyDE",         (0.20, 0.21, 0.23), roughness=0.58, metallic=0.0,  spec=0.28),
        make_solid_mat("BinYellowDE",       (0.86, 0.72, 0.12), roughness=0.52, metallic=0.0,  spec=0.30),
        make_solid_mat("BinBlueDE",         (0.14, 0.34, 0.68), roughness=0.52, metallic=0.0,  spec=0.30),
        make_solid_mat("BinBrownDE",        (0.34, 0.22, 0.13), roughness=0.58, metallic=0.0,  spec=0.24),
        make_solid_mat("FlatGravelDE",      (0.42, 0.43, 0.42), roughness=0.94, metallic=0.0,  spec=0.12),
        make_solid_mat("SkylightDomeDE",    (0.76, 0.80, 0.84), roughness=0.36, metallic=0.05, spec=0.48),
    ]


(
    M_WIN, M_SPANDREL, M_GARAGE_DOOR, M_LOADING_DOOR, M_ENT_DOOR, M_SIGN, M_IND_SIGN,
    M_ST_CREAM, M_ST_WHITE, M_ST_OCHRE, M_ST_GREY, M_ST_TERRA,
    M_FACHWERK, M_KLINK_RED, M_KLINK_BUFF,
    M_CLAD_LIGHT, M_CLAD_DARK,
    M_ROOF_CLAY, M_ROOF_SLATE,
    M_PLINTH_CONC, M_PLINTH_STONE,
    M_CY_ASPHALT, M_CY_PAVER, M_HEDGE,
    M_WHITE, M_GALV, M_ANTH, M_LINE_WHITE, M_LINE_YELLOW, M_TIMBER,
    M_BIN_GREY, M_BIN_YEL, M_BIN_BLUE, M_BIN_BRN, M_FLAT_GRAVEL, M_SKYLIGHT,
) = range(36)


def _h01(seed, salt=0):
    x = ((int(seed) ^ (int(salt) * 2654435761)) * 2246822519) & 0xFFFFFFFF
    x ^= (x >> 15)
    return (x & 0xFFFF) / 65536.0


# ==============================================================================
# ARCHITECTURAL BUILDING COMPONENTS
# ==============================================================================
def add_tha7_compact_recessed_window(
    ab, origin, u_dir, x0, x1, z0, z1,
    win_mat, reveal_mat, sill_mat,
    seed=101, floor_idx=0, col_idx=0, kind="residential",
    spandrel_mat=None, has_sill=True, full_reveals=True,
):
    """Airtight 3D recessed THA-7 German window using exact tha7_window_kit 4x2 UVs."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    v = Vector((0.0, 0.0, 1.0))
    n = u.cross(v).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.15 or h < 0.15:
        return

    def pt(x, z, d_in=0.0):
        return origin + u * x + v * z - n * d_in

    d_glass = -0.014
    d_outer = -0.058
    d_embed = 0.010
    u1 = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]

    if kind == "stairwell" and spandrel_mat is not None and h >= 1.15:
        z_sp = z0 + 0.38 * h
        ab.add_quad(pt(x0, z0, d_glass), pt(x1, z0, d_glass), pt(x1, z_sp, d_glass), pt(x0, z_sp, d_glass), u1, int(spandrel_mat))
        v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, w, z1 - z_sp, kind="stairwell")
        u0, v0, u1_uv, v1 = twk.THA7_CELL_UVS[v_key]
        ab.add_quad(
            pt(x0, z_sp, d_glass), pt(x1, z_sp, d_glass), pt(x1, z1, d_glass), pt(x0, z1, d_glass),
            [(u0, v0), (u1_uv, v0), (u1_uv, v1), (u0, v1)], int(win_mat),
        )
    else:
        v_key = twk.pick_tha7_variant(seed, floor_idx, col_idx, w, h, kind=kind)
        u0, v0, u1_uv, v1 = twk.THA7_CELL_UVS[v_key]
        ab.add_quad(
            pt(x0, z0, d_glass), pt(x1, z0, d_glass), pt(x1, z1, d_glass), pt(x0, z1, d_glass),
            [(u0, v0), (u1_uv, v0), (u1_uv, v1), (u0, v1)], int(win_mat),
        )

    rm = int(reveal_mat)
    if full_reveals:
        ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_glass), pt(x0, z1, d_glass), pt(x0, z1, d_outer), u1, rm)
        ab.add_quad(pt(x1, z0, d_glass), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_glass), u1, rm)
        ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), u1, rm)
    else:
        # Compact lintel reveal on secondary rear/side facades to keep dense apartment sectors <= 3.45 MiB
        ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), u1, rm)

    if has_sill and sill_mat is not None:
        sm = int(sill_mat)
        d_sill = d_outer - 0.055
        s_ov = 0.025
        if full_reveals:
            ab.add_quad(
                pt(x0 - s_ov, z0 + 0.014, d_embed), pt(x0 - s_ov, z0 + 0.004, d_sill),
                pt(x1 + s_ov, z0 + 0.004, d_sill),  pt(x1 + s_ov, z0 + 0.014, d_embed), u1, sm,
            )
            ab.add_quad(
                pt(x0 - s_ov, z0 - 0.032, d_sill), pt(x1 + s_ov, z0 - 0.032, d_sill),
                pt(x1 + s_ov, z0 + 0.004, d_sill), pt(x0 - s_ov, z0 + 0.004, d_sill), u1, sm,
            )
        else:
            # Single beveled Fensterbank sill catching both overhead sun and street-level angles
            ab.add_quad(
                pt(x0 - s_ov, z0 - 0.016, d_sill), pt(x1 + s_ov, z0 - 0.016, d_sill),
                pt(x1 + s_ov, z0 + 0.016, d_embed), pt(x0 - s_ov, z0 + 0.016, d_embed), u1, sm,
            )


def add_recessed_door_unit(ab, origin, u_dir, x0, x1, z0, z1, mat_door, mat_frame, mat_canopy=None, mat_step=None, canopy_depth=0.85):
    """Adds a genuine 3D recessed entrance door, garage door, or industrial loading bay door."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(Vector((0.0, 0.0, 1.0))).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.45 or h < 1.2:
        return

    def pt(x, z, d_in=0.0):
        return origin + u * x + Vector((0.0, 0.0, z)) - n * d_in

    proud = 0.085
    d_door = -0.018
    d_outer = -proud
    rim = 0.065

    ab.add_quad(
        pt(x0, z0, d_door), pt(x1, z0, d_door), pt(x1, z1, d_door), pt(x0, z1, d_door),
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], mat_door,
    )
    ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_door), pt(x0, z1, d_door), pt(x0, z1, d_outer), [(0,0),(1,0),(1,1),(0,1)], mat_frame)
    ab.add_quad(pt(x1, z0, d_door), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_door), [(0,0),(1,0),(1,1),(0,1)], mat_frame)
    ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_door), pt(x1, z1, d_door), pt(x1, z1, d_outer), [(0,0),(1,0),(1,1),(0,1)], mat_frame)

    if mat_canopy is not None or mat_step is not None:
        for bx0, bx1, bz0, bz1 in [
            (x0 - rim, x1 + rim, z1, z1 + rim),
            (x0 - rim, x0, z0, z1),
            (x1, x1 + rim, z0, z1),
        ]:
            ab.add_quad(
                pt(bx0, bz0, d_outer), pt(bx1, bz0, d_outer), pt(bx1, bz1, d_outer), pt(bx0, bz1, d_outer),
                [(0,0),(1,0),(1,1),(0,1)], mat_frame,
            )

    if mat_canopy is not None:
        cw0, cw1 = x0 - 0.30, x1 + 0.30
        cz0, cz1 = z1 + 0.08, z1 + 0.20
        cd = canopy_depth
        p_bl, p_br = pt(cw0, cz1, 0.0), pt(cw1, cz1, 0.0)
        p_fl, p_fr = pt(cw0, cz1 - 0.06, -cd), pt(cw1, cz1 - 0.06, -cd)
        q_bl, q_br = pt(cw0, cz0, 0.0), pt(cw1, cz0, 0.0)
        q_fl, q_fr = pt(cw0, cz0 - 0.04, -cd), pt(cw1, cz0 - 0.04, -cd)
        u1 = [(0,0),(1,0),(1,1),(0,1)]
        ab.add_quad(p_bl, p_fl, p_fr, p_br, u1, mat_canopy)
        ab.add_quad(q_fl, q_fr, p_fr, p_fl, u1, mat_canopy)
        ab.add_quad(q_bl, q_br, q_fr, q_fl, u1, mat_canopy)
        ab.add_quad(q_bl, q_fl, p_fl, p_bl, u1, mat_canopy)
        ab.add_quad(q_fr, q_br, p_br, p_fr, u1, mat_canopy)

    if mat_step is not None:
        sw0, sw1 = x0 - 0.28, x1 + 0.28
        u1 = [(0,0),(1,0),(1,1),(0,1)]
        steps = [
            (0.00, 0.72, z0,        z0 - 0.22),
            (0.72, 1.06, z0 - 0.18, z0 - 0.40),
            (1.06, 1.40, z0 - 0.36, z0 - 1.50),
        ]
        for d_a, d_b, st_top, st_bot in steps:
            c0 = pt(sw0, st_bot, -d_a); c1 = pt(sw1, st_bot, -d_a)
            c2 = pt(sw1, st_bot, -d_b); c3 = pt(sw0, st_bot, -d_b)
            d0 = pt(sw0, st_top, -d_a); d1 = pt(sw1, st_top, -d_a)
            d2 = pt(sw1, st_top, -d_b); d3 = pt(sw0, st_top, -d_b)
            ab.add_quad(d0, d3, d2, d1, u1, mat_step)
            ab.add_quad(c3, c2, d2, d3, u1, mat_step)
            ab.add_quad(c0, c3, d3, d0, u1, mat_step)
            ab.add_quad(c2, c1, d1, d2, u1, mat_step)


def add_balcony_module(ab, origin, u_dir, x0, x1, z_slab, mat_slab, mat_rail, mat_spandrel):
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(Vector((0.0, 0.0, 1.0))).normalized()
    depth = 1.32
    t_slab = 0.20
    h_rail = 1.04

    def pt(x, z, out_d):
        return origin + u * x + Vector((0.0, 0.0, z)) + n * out_d

    u1 = [(0,0),(1,0),(1,1),(0,1)]
    b0, b1 = pt(x0, z_slab - t_slab, -0.04), pt(x1, z_slab - t_slab, -0.04)
    b2, b3 = pt(x1, z_slab - t_slab, depth), pt(x0, z_slab - t_slab, depth)
    t0, t1 = pt(x0, z_slab, -0.04), pt(x1, z_slab, -0.04)
    t2, t3 = pt(x1, z_slab, depth), pt(x0, z_slab, depth)
    ab.add_quad(t0, t3, t2, t1, u1, mat_slab)
    ab.add_quad(b0, b1, b2, b3, u1, mat_slab)
    ab.add_quad(b3, b2, t2, t3, u1, mat_slab)
    ab.add_quad(b0, b3, t3, t0, u1, mat_slab)
    ab.add_quad(b2, b1, t1, t2, u1, mat_slab)

    zp0 = z_slab + 0.06
    zp1 = z_slab + h_rail - 0.10
    p_in = depth - 0.07
    p_out = depth - 0.01
    ab.add_quad(pt(x0, zp0, p_out), pt(x1, zp0, p_out), pt(x1, zp1, p_out), pt(x0, zp1, p_out), u1, mat_spandrel)
    ab.add_quad(pt(x1, zp0, p_in),  pt(x0, zp0, p_in),  pt(x0, zp1, p_in),  pt(x1, zp1, p_in),  u1, mat_spandrel)
    ab.add_quad(pt(x0, zp0, 0.0), pt(x0, zp0, p_out), pt(x0, zp1, p_out), pt(x0, zp1, 0.0), u1, mat_spandrel)
    ab.add_quad(pt(x1, zp0, p_out), pt(x1, zp0, 0.0), pt(x1, zp1, 0.0), pt(x1, zp1, p_out), u1, mat_spandrel)
    hr0, hr1 = z_slab + h_rail - 0.06, z_slab + h_rail
    ab.add_quad(pt(x0, hr0, p_out + 0.02), pt(x1, hr0, p_out + 0.02), pt(x1, hr1, p_out + 0.02), pt(x0, hr1, p_out + 0.02), u1, mat_rail)
    ab.add_quad(pt(x0, hr1, p_in - 0.01),  pt(x0, hr1, p_out + 0.02), pt(x1, hr1, p_out + 0.02), pt(x1, hr1, p_in - 0.01),  u1, mat_rail)


def add_roof_dormer(ab, cx, cy, z_eave, z_ridge, u_dir, v_out, half_wid, mat_wall, mat_roof, seed, col_idx):
    rise = z_ridge - z_eave
    if rise < 1.85 or half_wid < 2.6:
        return
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    v = Vector((v_out.x, v_out.y, 0.0)).normalized()
    dw = 1.65
    dh = min(1.48, rise * 0.56)
    z_base = z_eave + rise * 0.14
    d_front = half_wid * 0.74
    d_back = half_wid * 0.12
    c = Vector((cx, cy, 0.0))

    fl_b = c - u * (dw * 0.5) + v * d_front + Vector((0, 0, z_base))
    fr_b = c + u * (dw * 0.5) + v * d_front + Vector((0, 0, z_base))
    fl_t = fl_b + Vector((0, 0, dh))
    fr_t = fr_b + Vector((0, 0, dh))
    bl_b = c - u * (dw * 0.5) + v * d_back + Vector((0, 0, z_base))
    br_b = c + u * (dw * 0.5) + v * d_back + Vector((0, 0, z_base))
    bl_t = bl_b + Vector((0, 0, dh + 0.22))
    br_t = br_b + Vector((0, 0, dh + 0.22))

    if u.x * v.y - u.y * v.x > 0.0:
        u_face = -u
        ab.add_quad(fr_b, fl_b, fl_t, fr_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fl_b, bl_b, bl_t, fl_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(br_b, fr_b, fr_t, br_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fr_t + v * 0.18 + u * 0.12, fl_t + v * 0.18 - u * 0.12, bl_t - u * 0.12, br_t + u * 0.12, [(0,0),(1,0),(1,1),(0,1)], mat_roof)
        win_origin = fr_b
    else:
        u_face = u
        ab.add_quad(fl_b, fr_b, fr_t, fl_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(bl_b, fl_b, fl_t, bl_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fr_b, br_b, br_t, fr_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fl_t + v * 0.18 - u * 0.12, fr_t + v * 0.18 + u * 0.12, br_t + u * 0.12, bl_t - u * 0.12, [(0,0),(1,0),(1,1),(0,1)], mat_roof)
        win_origin = fl_b

    add_tha7_compact_recessed_window(
        ab, origin=win_origin, u_dir=u_face,
        x0=0.22, x1=dw - 0.22, z0=0.18, z1=dh - 0.18,
        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
        seed=seed + 77, floor_idx=9, col_idx=col_idx, kind="residential",
        has_sill=True,
    )


def add_pitched_roof_obb(ab, cx, cy, z_eave, z_ridge, ux, uy, vx, vy, hl, hw, roof_type, mat_roof, mat_gable, mat_trim, seed):
    u = Vector((ux, uy, 0.0))
    v = Vector((vx, vy, 0.0))
    if u.x * v.y - u.y * v.x < 0.0:
        v = -v
    c = Vector((cx, cy, 0.0))
    ov_u, ov_v = 0.34, 0.42
    hl_r, hw_r = hl + ov_u, hw + ov_v
    z_ov = z_eave - 0.14
    rise = max(1.25, z_ridge - z_eave)
    z_top = z_eave + rise

    e0 = c - u * hl_r - v * hw_r + Vector((0, 0, z_ov))
    e1 = c + u * hl_r - v * hw_r + Vector((0, 0, z_ov))
    e2 = c + u * hl_r + v * hw_r + Vector((0, 0, z_ov))
    e3 = c - u * hl_r + v * hw_r + Vector((0, 0, z_ov))

    slope_len = math.hypot(hw_r, rise)
    ru = (2.0 * hl_r) / 2.6
    rv = slope_len / 2.6

    if roof_type == "hip" and hl > hw * 0.85:
        r_inset = min(hl_r * 0.55, hw_r * 0.78)
        r0 = c - u * max(0.2, hl_r - r_inset) + Vector((0, 0, z_top))
        r1 = c + u * max(0.2, hl_r - r_inset) + Vector((0, 0, z_top))
        ru_t = (2.0 * max(0.2, hl_r - r_inset)) / 2.6
        ab.add_quad(e0, e1, r1, r0, [(0, 0), (ru, 0), (ru * 0.5 + ru_t * 0.5, rv), (ru * 0.5 - ru_t * 0.5, rv)], mat_roof)
        ab.add_quad(e2, e3, r0, r1, [(0, 0), (ru, 0), (ru * 0.5 + ru_t * 0.5, rv), (ru * 0.5 - ru_t * 0.5, rv)], mat_roof)
        hw_u = (2.0 * hw_r) / 2.6
        ab.add_tri(e1, e2, r1, [(0, 0), (hw_u, 0), (hw_u * 0.5, rv)], mat_roof)
        ab.add_tri(e3, e0, r0, [(0, 0), (hw_u, 0), (hw_u * 0.5, rv)], mat_roof)
    else:
        r0 = c - u * hl_r + Vector((0, 0, z_top))
        r1 = c + u * hl_r + Vector((0, 0, z_top))
        ab.add_quad(e0, e1, r1, r0, [(0, 0), (ru, 0), (ru, rv), (0, rv)], mat_roof)
        ab.add_quad(e2, e3, r0, r1, [(0, 0), (ru, 0), (ru, rv), (0, rv)], mat_roof)

        g0 = c - u * hl - v * hw + Vector((0, 0, z_eave))
        g1 = c + u * hl - v * hw + Vector((0, 0, z_eave))
        g2 = c + u * hl + v * hw + Vector((0, 0, z_eave))
        g3 = c - u * hl + v * hw + Vector((0, 0, z_eave))
        gp0 = c - u * hl + Vector((0, 0, z_top - 0.04))
        gp1 = c + u * hl + Vector((0, 0, z_top - 0.04))
        gw = (2.0 * hw) / 3.0
        gh = rise / 3.0
        ab.add_tri(g1, g2, gp1, [(0, 0), (gw, 0), (gw * 0.5, gh)], mat_gable)
        ab.add_tri(g3, g0, gp0, [(0, 0), (gw, 0), (gw * 0.5, gh)], mat_gable)

        if 2.0 * hw >= 6.8 and rise >= 2.25:
            win_w = min(1.55, hw * 0.42)
            win_h = min(1.25, rise * 0.42)
            for end_orig, end_u, ci in [(g1, v, 0), (g3, -v, 1)]:
                add_tha7_compact_recessed_window(
                    ab, origin=end_orig, u_dir=end_u,
                    x0=hw - win_w * 0.5, x1=hw + win_w * 0.5,
                    z0=0.35, z1=0.35 + win_h,
                    win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                    seed=seed + 31, floor_idx=8, col_idx=ci, kind="residential",
                    has_sill=True,
                )

    u1 = [(0,0),(1,0),(1,1),(0,1)]
    fg_h = 0.16
    ab.add_quad(e0 - Vector((0,0,fg_h)), e1 - Vector((0,0,fg_h)), e1, e0, u1, mat_trim)
    ab.add_quad(e2 - Vector((0,0,fg_h)), e3 - Vector((0,0,fg_h)), e3, e2, u1, mat_trim)

    ch_u = (0.30 if _h01(seed, 19) < 0.5 else -0.30) * hl
    ch_v = 0.35 * hw
    ch_c = c + u * ch_u + v * ch_v
    ab.add_obb_box(ch_c.x, ch_c.y, z_eave + rise * 0.35, z_top + 0.85, u.x, u.y, v.x, v.y, 0.34, 0.28, M_KLINK_RED, M_ANTH)

    if 2.0 * hl >= 10.5 and rise >= 2.15 and hw >= 3.2:
        n_dorm = 2 if 2.0 * hl >= 15.0 else 1
        offs = [-hl * 0.42, hl * 0.42] if n_dorm == 2 else [0.0]
        for di, off_u in enumerate(offs):
            dc = c + u * off_u
            add_roof_dormer(ab, dc.x, dc.y, z_eave, z_top, u, -v, hw, M_ST_WHITE, mat_roof, seed + di * 13, di)
            if _h01(seed, 41 + di) < 0.65:
                add_roof_dormer(ab, dc.x, dc.y, z_eave, z_top, u, v, hw, M_ST_WHITE, mat_roof, seed + di * 29 + 5, di + 4)


def add_flat_roof_parapet(ab, cx, cy, z_top, ux, uy, vx, vy, hl, hw, mat_wall, mat_cap=M_ANTH, mat_deck=M_FLAT_GRAVEL, parapet_h=0.32):
    u = Vector((ux, uy, 0.0))
    v = Vector((vx, vy, 0.0))
    if u.x * v.y - u.y * v.x < 0.0:
        v = -v
    c = Vector((cx, cy, 0.0))
    ab.add_obb_box(cx, cy, z_top, z_top + parapet_h, u.x, u.y, v.x, v.y, hl, hw, mat_wall, mat_cap)
    if hl > 0.45 and hw > 0.45:
        d0 = c - u * (hl - 0.24) - v * (hw - 0.24) + Vector((0, 0, z_top + parapet_h + 0.015))
        d1 = c + u * (hl - 0.24) - v * (hw - 0.24) + Vector((0, 0, z_top + parapet_h + 0.015))
        d2 = c + u * (hl - 0.24) + v * (hw - 0.24) + Vector((0, 0, z_top + parapet_h + 0.015))
        d3 = c - u * (hl - 0.24) + v * (hw - 0.24) + Vector((0, 0, z_top + parapet_h + 0.015))
        ab.add_quad(d0, d1, d2, d3, [(0,0),(hl/2,0),(hl/2,hw/2),(0,hw/2)], mat_deck)


def add_fascia_signboard(ab, f_orig, f_u, x0, x1, z0, z1, sign_idx, mat_sign):
    """Aspect-locked 4:1 German fascia signboard seated inside anthracite backing board."""
    scol = sign_idx % 2
    srow = sign_idx // 2
    su0, su1 = scol * 0.5 + 0.005, (scol + 1) * 0.5 - 0.005
    sv1 = 1.0 - srow * 0.25 - 0.01
    sv0 = 1.0 - (srow + 1) * 0.25 + 0.01
    sign_h = z1 - z0
    sign_w = min(x1 - x0 - 0.20, sign_h * 4.15)
    if sign_w < 1.2 or sign_h < 0.35:
        return
    smid = 0.5 * (x0 + x1)
    sx0, sx1 = smid - sign_w * 0.5, smid + sign_w * 0.5
    n_out = f_u.cross(Vector((0, 0, 1))).normalized()
    u1 = [(0, 0), (1, 0), (1, 1), (0, 1)]

    fb0 = Vector((f_orig.x, f_orig.y, z0)) + f_u * x0 + n_out * 0.06
    fb1 = Vector((f_orig.x, f_orig.y, z0)) + f_u * x1 + n_out * 0.06
    fb2 = Vector((f_orig.x, f_orig.y, z1)) + f_u * x1 + n_out * 0.06
    fb3 = Vector((f_orig.x, f_orig.y, z1)) + f_u * x0 + n_out * 0.06
    ab.add_quad(fb0, fb1, fb2, fb3, u1, M_ANTH)

    sp0 = Vector((f_orig.x, f_orig.y, z0 + 0.03)) + f_u * sx0 + n_out * 0.09
    sp1 = Vector((f_orig.x, f_orig.y, z0 + 0.03)) + f_u * sx1 + n_out * 0.09
    sp2 = Vector((f_orig.x, f_orig.y, z1 - 0.03)) + f_u * sx1 + n_out * 0.09
    sp3 = Vector((f_orig.x, f_orig.y, z1 - 0.03)) + f_u * sx0 + n_out * 0.09
    ab.add_quad(sp0, sp1, sp2, sp3, [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], mat_sign)


# ==============================================================================
# BUILD ONE REAL-FOOTPRINT BUILDING
# ==============================================================================
def build_building(ab, b, terrain: GridTerrain, fachwerk_prob: float, dense_level: int = 0):
    role = b["role"]
    seed = int(b["seed"])
    obb = b["obb"]
    cx_l, cy_l = terrain.to_local_xy(obb["cx"], obb["cz"])
    ux, uy = terrain.to_local_dir(obb["ux"], obb["uz"])
    vx, vy = terrain.to_local_dir(obb["vx"], obb["vz"])
    u_vec = Vector((ux, uy, 0.0)).normalized()
    v_vec = Vector((vx, vy, 0.0)).normalized()
    if u_vec.x * v_vec.y - u_vec.y * v_vec.x < 0.0:
        v_vec = -v_vec
        vx, vy = v_vec.x, v_vec.y

    hl = max(1.4, obb["len"] * 0.5)
    hw = max(1.2, obb["wid"] * 0.5)

    y_min = float(b["y_min"])
    y_max = float(b["y_max"])
    y_cen = float(b["y_cen"])
    z_skirt_bot = (min(y_min, y_cen) - 1.85) - terrain.ay
    z_ground = y_cen - terrain.ay
    plinth_top_y = max(y_cen + 0.52, min(y_max + 0.18, y_cen + 1.85))
    z_plinth = plinth_top_y - terrain.ay

    h_eave = float(b["h_eave"])
    h_ridge = float(b["h_ridge"])
    z_eave = max(z_plinth + 2.45, z_ground + h_eave)
    z_ridge = max(z_eave, z_ground + h_ridge)

    c_loc = Vector((cx_l, cy_l, 0.0))
    all_faces = [
        ("long_a", c_loc - u_vec * hl - v_vec * hw,  u_vec, 2.0 * hl, -v_vec),
        ("long_b", c_loc + u_vec * hl + v_vec * hw, -u_vec, 2.0 * hl,  v_vec),
        ("end_a",  c_loc + u_vec * hl - v_vec * hw,  v_vec, 2.0 * hw,  u_vec),
        ("end_b",  c_loc - u_vec * hl + v_vec * hw, -v_vec, 2.0 * hw, -u_vec),
    ]
    rd_x, rd_z = b["road_dir"]
    road_loc = Vector((rd_x, -rd_z, 0.0)).normalized()
    front_idx = max(range(4), key=lambda k: all_faces[k][4].dot(road_loc))
    opp_map = {0: 1, 1: 0, 2: 3, 3: 2}
    rear_idx = opp_map[front_idx]

    # =========================================================================
    # A. GARAGE & INWARD-FACING REIHENGARAGEN (OPAQUE MATTE GarageDoorSteelDE!)
    # =========================================================================
    if role in ("garage", "garage_row"):
        z_gtop = max(z_ground + 2.65, z_eave)
        z_g_floor = max(z_ground - 0.10, (y_min - 0.10) - terrain.ay)
        ab.add_obb_box(cx_l, cy_l, z_skirt_bot, z_g_floor + 0.35, ux, uy, vx, vy, hl + 0.04, hw + 0.04, M_PLINTH_CONC)
        g_wall = M_ST_GREY if _h01(seed, 7) < 0.55 else M_ST_WHITE
        ab.add_obb_box(cx_l, cy_l, z_g_floor + 0.32, z_gtop, ux, uy, vx, vy, hl, hw, g_wall)
        add_flat_roof_parapet(ab, cx_l, cy_l, z_gtop, ux, uy, vx, vy, hl, hw, g_wall, M_ANTH, M_FLAT_GRAVEL)

        ds = b.get("door_side", "v+")
        w_ux, w_uz = obb["ux"], obb["uz"]
        w_vx, w_vz = obb["vx"], obb["vz"]
        wdx, wdz = (w_vx, w_vz) if ds == "v+" else ((-w_vx, -w_vz) if ds == "v-" else ((w_ux, w_uz) if ds == "u+" else (-w_ux, -w_uz)))
        ld_n = Vector((wdx, -wdz, 0.0)).normalized()
        cand_faces = all_faces[:2] if role == "garage_row" else all_faces
        best_f = max(cand_faces, key=lambda f: f[4].dot(ld_n))
        _, f_orig, f_u, f_span, _ = best_f
        n_bays = max(1, min(8, int((f_span - 0.35) // 2.80)))
        bay_w = min(2.48, (f_span - 0.35 * (n_bays + 1)) / n_bays)
        if bay_w >= 1.75:
            door_z0 = z_ground + 0.04
            door_z1 = min(z_gtop - 0.28, door_z0 + 2.15)
            total_w = n_bays * bay_w + (n_bays - 1) * 0.38
            start_x = 0.5 * (f_span - total_w)
            for bi in range(n_bays):
                bx0 = start_x + bi * (bay_w + 0.38)
                add_recessed_door_unit(
                    ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                    x0=bx0, x1=bx0 + bay_w, z0=door_z0, z1=door_z1,
                    mat_door=M_GARAGE_DOOR, mat_frame=M_ANTH,
                )
        return

    # =========================================================================
    # B. LOGISTICS HALL / WAREHOUSE (INDUSTRIEPARK A7 NEAR KREUZ KASSEL-MITTE)
    # =========================================================================
    if role == "logistics_hall":
        z_hall_top = max(z_plinth + 5.8, z_eave)
        z_soc = min(z_hall_top - 3.6, z_plinth + 1.35)
        z_fascia = z_hall_top - 1.05
        # Precast concrete base plinth + ribbed silver Trapezblech hall + dark anthracite top fascia band
        ab.add_obb_box(cx_l, cy_l, z_skirt_bot, z_soc, ux, uy, vx, vy, hl + 0.08, hw + 0.08, M_PLINTH_CONC, M_PLINTH_CONC, uv_scale=4.0)
        mat_body = M_CLAD_LIGHT if _h01(seed, 11) < 0.78 else M_ST_GREY
        ab.add_obb_box(cx_l, cy_l, z_soc, z_fascia, ux, uy, vx, vy, hl, hw, mat_body, uv_scale=4.5)
        ab.add_obb_box(cx_l, cy_l, z_fascia, z_hall_top, ux, uy, vx, vy, hl + 0.05, hw + 0.05, M_CLAD_DARK, M_ANTH, uv_scale=4.5)
        add_flat_roof_parapet(ab, cx_l, cy_l, z_hall_top, ux, uy, vx, vy, hl + 0.05, hw + 0.05, M_CLAD_DARK, M_ANTH, M_FLAT_GRAVEL, parapet_h=0.45)

        # Rooftop skylight strips (Lichtbaender, opaque milky polycarbonate, 0.0 emissive) & HVAC units
        if hl >= 8.0 and hw >= 5.5:
            n_strips = 2 if hw >= 10.0 else 1
            v_offs = [-hw * 0.36, hw * 0.36] if n_strips == 2 else [0.0]
            for vo in v_offs:
                sc = c_loc + v_vec * vo
                ab.add_obb_box(sc.x, sc.y, z_hall_top + 0.45, z_hall_top + 0.88, ux, uy, vx, vy, hl * 0.65, min(1.35, hw * 0.14), M_GALV, M_SKYLIGHT)
            # Rooftop HVAC box near one corner
            hc = c_loc + u_vec * (hl * 0.52) - v_vec * (hw * 0.48)
            ab.add_obb_box(hc.x, hc.y, z_hall_top + 0.45, z_hall_top + 1.65, ux, uy, vx, vy, 1.8, 1.3, M_GALV, M_ANTH)

        # Loading dock side (verified open door_side from extraction!)
        ds = b.get("door_side", "v+")
        w_vx, w_vz = obb["vx"], obb["vz"]
        wdx, wdz = (w_vx, w_vz) if ds == "v+" else (-w_vx, -w_vz)
        ld_n = Vector((wdx, -wdz, 0.0)).normalized()
        dock_idx = max((0, 1), key=lambda k: all_faces[k][4].dot(ld_n))
        office_idx = front_idx if front_idx != dock_idx else opp_map[dock_idx]

        # 1. Recessed Loading Dock Roller Doors + Overhanging Canopy + Yellow Safety Bollards!
        _, d_orig, d_u, d_span, d_out = all_faces[dock_idx]
        n_docks = max(2, min(7, int((d_span - 4.0) // 4.6)))
        dock_w = 2.85
        dock_gap = 1.65
        tot_dw = n_docks * dock_w + (n_docks - 1) * dock_gap
        start_dx = 0.5 * (d_span - tot_dw)
        dock_z0 = z_ground + 0.12
        dock_z1 = min(z_fascia - 0.55, dock_z0 + 3.45)
        for di in range(n_docks):
            bx0 = start_dx + di * (dock_w + dock_gap)
            add_recessed_door_unit(
                ab, origin=Vector((d_orig.x, d_orig.y, 0.0)), u_dir=d_u,
                x0=bx0, x1=bx0 + dock_w, z0=dock_z0, z1=dock_z1,
                mat_door=M_LOADING_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, canopy_depth=1.45,
            )
            # Pair of yellow safety bumper bollards flanking each loading bay
            for b_off in (-0.32, dock_w + 0.32):
                bp = Vector((d_orig.x, d_orig.y, 0.0)) + d_u * (bx0 + b_off) + d_out * 0.58
                ab.add_obb_box(bp.x, bp.y, z_ground - 0.20, z_ground + 1.05, d_u.x, d_u.y, d_out.x, d_out.y, 0.085, 0.085, M_LINE_YELLOW, M_ANTH)

        # High clerestory office/warehouse ribbon windows above loading dock canopy (THA-7 office kind)
        cl_z0 = dock_z1 + 0.85
        cl_z1 = z_fascia - 0.28
        if cl_z1 - cl_z0 >= 0.85 and d_span >= 12.0:
            n_cl = max(2, min(6, int((d_span - 4.0) // 6.2)))
            cl_step = (d_span - 4.0) / n_cl
            for ci in range(n_cl):
                cx_b = 2.0 + (ci + 0.5) * cl_step
                add_tha7_compact_recessed_window(
                    ab, origin=Vector((d_orig.x, d_orig.y, 0.0)), u_dir=d_u,
                    x0=cx_b - 1.45, x1=cx_b + 1.45, z0=cl_z0, z1=cl_z1,
                    win_mat=M_WIN, reveal_mat=M_ANTH, sill_mat=M_GALV,
                    seed=seed + 11, floor_idx=2, col_idx=ci, kind="office", has_sill=True,
                )

        # 2. Office/Reception Facade with Logistics Fascia Sign, Entrance & THA-7 Ribbon Windows + Dark Spandrels!
        _, o_orig, o_u, o_span, o_out = all_faces[office_idx]
        s_idx = int(_h01(seed, 97) * 8) % 8
        add_fascia_signboard(ab, o_orig, o_u, max(1.0, o_span * 0.14), min(o_span - 1.0, o_span * 0.86), z_fascia + 0.10, z_hall_top - 0.10, s_idx, M_IND_SIGN)

        # Recessed commercial reception entrance + 2-floor office ribbon glazing
        ent_x = min(max(3.0, o_span * 0.22), o_span - 3.0)
        add_recessed_door_unit(
            ab, origin=Vector((o_orig.x, o_orig.y, 0.0)), u_dir=o_u,
            x0=ent_x - 0.90, x1=ent_x + 0.90, z0=z_plinth, z1=min(z_plinth + 2.40, z_fascia - 0.4),
            mat_door=M_ENT_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, mat_step=M_PLINTH_CONC, canopy_depth=1.15,
        )
        n_off_cols = max(2, min(6, int((o_span - 3.0) // 4.2)))
        o_step = (o_span - 3.0) / n_off_cols
        # Floor 1 (ground office) + Floor 2 (upper office) separated by opaque SpandrelPanelDE horizontal band!
        for fl_i, (wz0, wz1) in enumerate([(z_plinth + 0.95, z_plinth + 2.55), (z_plinth + 3.45, min(z_fascia - 0.35, z_plinth + 5.05))]):
            if wz1 - wz0 < 0.85:
                continue
            for ci in range(n_off_cols):
                cx_b = 1.5 + (ci + 0.5) * o_step
                if fl_i == 0 and abs(cx_b - ent_x) < 2.2:
                    continue
                ww = min(2.40, o_step * 0.64)
                add_tha7_compact_recessed_window(
                    ab, origin=Vector((o_orig.x, o_orig.y, 0.0)), u_dir=o_u,
                    x0=cx_b - ww * 0.5, x1=cx_b + ww * 0.5, z0=wz0, z1=wz1,
                    win_mat=M_WIN, reveal_mat=M_ANTH, sill_mat=M_GALV,
                    seed=seed + 33, floor_idx=fl_i, col_idx=ci, kind="office", has_sill=True,
                )
        # Opaque SpandrelPanelDE band between ground and upper office windows (strictly 0.0 emissive!)
        if z_fascia > z_plinth + 3.55:
            sp_z0, sp_z1 = z_plinth + 2.65, z_plinth + 3.35
            sp0 = Vector((o_orig.x, o_orig.y, sp_z0)) + o_u * 1.2 + o_out * 0.04
            sp1 = Vector((o_orig.x, o_orig.y, sp_z0)) + o_u * (o_span - 1.2) + o_out * 0.04
            sp2 = Vector((o_orig.x, o_orig.y, sp_z1)) + o_u * (o_span - 1.2) + o_out * 0.04
            sp3 = Vector((o_orig.x, o_orig.y, sp_z1)) + o_u * 1.2 + o_out * 0.04
            ab.add_quad(sp0, sp1, sp2, sp3, [(0,0),(1,0),(1,1),(0,1)], M_SPANDREL)

        # Side service garage bay on one end face if span allows
        for e_idx in (2, 3):
            if e_idx in (dock_idx, office_idx):
                continue
            _, e_orig, e_u, e_span, _ = all_faces[e_idx]
            if e_span >= 8.0 and z_fascia - z_ground >= 3.2:
                add_recessed_door_unit(
                    ab, origin=Vector((e_orig.x, e_orig.y, 0.0)), u_dir=e_u,
                    x0=e_span * 0.5 - 1.35, x1=e_span * 0.5 + 1.35,
                    z0=z_ground + 0.08, z1=min(z_fascia - 0.5, z_ground + 2.85),
                    mat_door=M_GARAGE_DOOR, mat_frame=M_ANTH,
                )
                break
        return

    # =========================================================================
    # C. RESIDENTIAL / APARTMENT / VILLAGE MIXED / COMMERCIAL OFFICE BUILDING
    # =========================================================================
    stucco_pool = [M_ST_CREAM, M_ST_WHITE, M_ST_OCHRE, M_ST_GREY, M_ST_TERRA]
    r_mat = _h01(seed, 1)
    if role == "commercial_office":
        mat_wall = M_ST_WHITE if r_mat < 0.5 else M_ST_GREY
    elif r_mat < 0.72:
        mat_wall = stucco_pool[int(_h01(seed, 2) * len(stucco_pool)) % len(stucco_pool)]
    elif r_mat < 0.88:
        mat_wall = M_KLINK_RED if _h01(seed, 3) < 0.6 else M_KLINK_BUFF
    else:
        mat_wall = M_ST_CREAM

    use_fachwerk = (role in ("hessian_house", "village_mixed")) and (_h01(seed, 4) < fachwerk_prob)
    mat_upper = M_FACHWERK if use_fachwerk else mat_wall
    mat_plinth = M_PLINTH_STONE if (use_fachwerk or _h01(seed, 5) < 0.45) else M_PLINTH_CONC
    mat_roof = M_ROOF_CLAY if _h01(seed, 6) < 0.58 else M_ROOF_SLATE

    ab.add_obb_box(cx_l, cy_l, z_skirt_bot, z_plinth, ux, uy, vx, vy, hl + 0.06, hw + 0.06, mat_plinth, M_PLINTH_CONC)

    wall_h = z_eave - z_plinth
    if use_fachwerk and wall_h >= 4.6:
        z_split = z_plinth + 2.75
        ab.add_obb_box(cx_l, cy_l, z_plinth, z_split, ux, uy, vx, vy, hl, hw, mat_wall)
        ab.add_obb_box(cx_l, cy_l, z_split, z_eave, ux, uy, vx, vy, hl + 0.05, hw + 0.05, M_FACHWERK)
    else:
        ab.add_obb_box(cx_l, cy_l, z_plinth, z_eave, ux, uy, vx, vy, hl, hw, mat_wall)

    rtype = b["roof_type"]
    if rtype in ("gable", "hip") and (z_ridge - z_eave) >= 1.15 and role != "commercial_office":
        add_pitched_roof_obb(ab, cx_l, cy_l, z_eave, z_ridge, ux, uy, vx, vy, hl, hw, rtype, mat_roof, mat_upper, M_ANTH, seed)
    else:
        add_flat_roof_parapet(ab, cx_l, cy_l, z_eave, ux, uy, vx, vy, hl, hw, mat_wall, M_ANTH, M_FLAT_GRAVEL)

    story_h = 2.82 if role in ("apartment_block", "commercial_office") else 2.68
    n_floors = max(1, min(6, int(math.floor((wall_h + 0.35) / story_h))))
    act_sh = wall_h / n_floors

    for f_idx, (ftag, f_orig, f_u, f_span, f_out) in enumerate(all_faces):
        if f_span < 2.6:
            continue
        is_front = (f_idx == front_idx)
        is_rear = (f_idx == rear_idx)
        is_long = ftag.startswith("long")

        bay_pitch = (4.15 if dense_level >= 2 else (3.75 if dense_level == 1 else 3.35)) if role in ("apartment_block", "commercial_office") else (3.95 if dense_level >= 2 else 3.60)
        n_cols = max(1, min(7, int(round((f_span - 1.4) / bay_pitch))))
        margin = max(0.85, (f_span - n_cols * bay_pitch) * 0.5 + 0.45)
        usable = f_span - 2.0 * margin
        col_step = usable / max(1, n_cols)
        ent_col = n_cols // 2

        # Ground floor Village Mixed-Use or Commercial Office shopfront
        if is_front and role in ("village_mixed", "commercial_office") and f_span >= 6.5 and act_sh >= 2.55:
            s_idx = int(_h01(seed, 91) * 8) % 8
            sg_x0 = margin * 0.85
            sg_x1 = f_span - margin * 0.85
            sg_z0 = z_plinth + act_sh - 0.76
            sg_z1 = z_plinth + act_sh - 0.08
            sign_mat = M_IND_SIGN if role == "commercial_office" else M_SIGN
            add_fascia_signboard(ab, f_orig, f_u, sg_x0, sg_x1, sg_z0, sg_z1, s_idx, sign_mat)

            dx0 = f_span * 0.5 - 0.72
            dx1 = f_span * 0.5 + 0.72
            add_recessed_door_unit(
                ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                x0=dx0, x1=dx1, z0=z_plinth, z1=min(sg_z0 - 0.08, z_plinth + 2.25),
                mat_door=M_ENT_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, mat_step=M_PLINTH_CONC,
            )
            for wx0, wx1, ci in [(sg_x0 + 0.2, dx0 - 0.45, 0), (dx1 + 0.45, sg_x1 - 0.2, 1)]:
                if wx1 - wx0 >= 1.35:
                    twk.add_tha7_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=wx0, x1=wx1, z0=z_plinth + 0.22, z1=sg_z0 - 0.14,
                        win_mat=M_WIN, reveal_mat=M_ANTH, sill_mat=M_GALV,
                        seed=seed + 17, floor_idx=0, col_idx=ci, kind="office",
                        depth=0.16, has_sill=True, mode="surface", frame_mat=M_ANTH,
                    )
            start_fl = 1
        else:
            start_fl = 0

        has_stairwell = (is_front and role in ("apartment_block", "commercial_office") and n_floors >= 2 and n_cols >= 3)
        has_house_entry = (is_front and role == "hessian_house" and start_fl == 0)

        for fl in range(start_fl, n_floors):
            zf0 = z_plinth + fl * act_sh
            win_z0 = zf0 + 0.86
            win_z1 = min(z_eave - 0.28, zf0 + act_sh - 0.34)
            if win_z1 - win_z0 < 0.85:
                continue

            for ci in range(n_cols):
                cx_bay = margin + (ci + 0.5) * col_step
                if fl == 0 and ci == ent_col and (has_stairwell or has_house_entry):
                    dw = 1.48 if role in ("apartment_block", "commercial_office") else 1.18
                    add_recessed_door_unit(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - dw * 0.5, x1=cx_bay + dw * 0.5,
                        z0=z_plinth, z1=min(zf0 + act_sh - 0.22, z_plinth + 2.22),
                        mat_door=M_ENT_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, mat_step=M_PLINTH_CONC,
                    )
                    continue

                if has_stairwell and fl >= 1 and ci == ent_col:
                    sw = min(1.85, col_step * 0.68)
                    add_tha7_compact_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - sw * 0.5, x1=cx_bay + sw * 0.5,
                        z0=zf0 + 0.12, z1=min(z_eave - 0.22, zf0 + act_sh - 0.14),
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                        seed=seed + f_idx * 17, floor_idx=fl, col_idx=ci, kind="stairwell",
                        spandrel_mat=M_SPANDREL, has_sill=False,
                    )
                    continue

                wants_balcony = (
                    is_rear and is_long and fl >= 1
                    and (
                        (role == "apartment_block" and (ci % 2 == 0) and ci < (3 if dense_level >= 2 else 5))
                        or (role == "hessian_house" and f_span >= 11.0 and ci == ent_col and _h01(seed, 53) < 0.45)
                    )
                )
                if wants_balcony:
                    bw = min(2.90, col_step * 0.84)
                    add_balcony_module(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - bw * 0.5, x1=cx_bay + bw * 0.5, z_slab=zf0,
                        mat_slab=M_PLINTH_CONC, mat_rail=M_ANTH, mat_spandrel=M_SPANDREL,
                    )
                    dw_b = min(1.55, bw * 0.58)
                    add_tha7_compact_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - dw_b * 0.5, x1=cx_bay + dw_b * 0.5,
                        z0=zf0 + 0.05, z1=min(z_eave - 0.28, zf0 + act_sh - 0.32),
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=None,
                        seed=seed + f_idx * 23, floor_idx=fl, col_idx=ci, kind="balcony",
                        has_sill=False,
                    )
                    continue

                if not is_long and n_cols >= 3 and ci == 1 and _h01(seed, 61 + fl) < 0.30:
                    continue

                is_bath = (role != "commercial_office" and not is_long and ci == n_cols - 1 and _h01(seed, 71 + fl) < 0.45)
                w_kind = "office" if role == "commercial_office" else ("bath" if is_bath else "residential")
                win_w = 0.84 if is_bath else min(1.85 if role in ("apartment_block", "commercial_office") else 1.52, col_step * 0.58)
                add_tha7_compact_recessed_window(
                    ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                    x0=cx_bay - win_w * 0.5, x1=cx_bay + win_w * 0.5,
                    z0=win_z0, z1=win_z1,
                    win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                    seed=seed + f_idx * 37, floor_idx=fl, col_idx=ci,
                    kind=w_kind,
                    has_sill=True,
                    full_reveals=(True if dense_level == 0 else (is_front if dense_level == 1 else (is_front and fl == 0))),
                )


# ==============================================================================
# AUTHENTIC INNER COURTYARDS (INNENHOEFE) & TRUCK APRONS — 0 ROAD OVERLAP, 0 TREES!
# ==============================================================================
def build_courtyard(ab, c, terrain: GridTerrain):
    cx_w, cz_w = float(c["cx"]), float(c["cz"])
    ux_w, uz_w = float(c["ux"]), float(c["uz"])
    vx_w, vz_w = float(c["vx"]), float(c["vz"])
    L = float(c["len"])
    W = float(c["wid"])
    hl, hw = L * 0.5, W * 0.5
    kind = c.get("kind", "residential_innenhof")

    u_l = Vector((ux_w, -uz_w, 0.0)).normalized()
    v_l = Vector((vx_w, -vz_w, 0.0)).normalized()
    if u_l.x * v_l.y - u_l.y * v_l.x < 0.0:
        v_l = -v_l
        vx_w, vz_w = -vx_w, -vz_w

    def local_pt(fu, fv, dz=0.0):
        wx = cx_w + ux_w * fu + vx_w * fv
        wz = cz_w + uz_w * fu + vz_w * fv
        bx, by = terrain.to_local_xy(wx, wz)
        bz = terrain.local_z(wx, wz, extra=dz)
        return Vector((bx, by, bz))

    mat_pad = M_CY_ASPHALT if c["paving"] == "asphalt" else M_CY_PAVER
    pad_dz = 0.045

    # 1. Subdivided 3x3 terrain-conforming paved pad + concrete retaining curb skirt
    nu, nv = 3, 3
    grid = []
    for iv in range(nv + 1):
        fv = -hw + W * (iv / nv)
        row = []
        for iu in range(nu + 1):
            fu = -hl + L * (iu / nu)
            row.append(local_pt(fu, fv, pad_dz))
        grid.append(row)

    for iv in range(nv):
        for iu in range(nu):
            u0, u1_t = (iu / nu) * (L / 2.6), ((iu + 1) / nu) * (L / 2.6)
            v0, v1_t = (iv / nv) * (W / 2.6), ((iv + 1) / nv) * (W / 2.6)
            ab.add_quad(
                grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu],
                [(u0, v0), (u1_t, v0), (u1_t, v1_t), (u0, v1_t)], mat_pad,
            )

    skirt = 0.90
    u1 = [(0,0),(1,0),(1,1),(0,1)]
    for iu in range(nu):
        p0, p1 = grid[0][iu], grid[0][iu + 1]
        ab.add_quad(p0 - Vector((0,0,skirt)), p1 - Vector((0,0,skirt)), p1, p0, u1, M_PLINTH_CONC)
        q0, q1 = grid[nv][iu + 1], grid[nv][iu]
        ab.add_quad(q0 - Vector((0,0,skirt)), q1 - Vector((0,0,skirt)), q1, q0, u1, M_PLINTH_CONC)
    for iv in range(nv):
        p0, p1 = grid[iv][nu], grid[iv + 1][nu]
        ab.add_quad(p0 - Vector((0,0,skirt)), p1 - Vector((0,0,skirt)), p1, p0, u1, M_PLINTH_CONC)
        q0, q1 = grid[iv + 1][0], grid[iv][0]
        ab.add_quad(q0 - Vector((0,0,skirt)), q1 - Vector((0,0,skirt)), q1, q0, u1, M_PLINTH_CONC)

    # =========================================================================
    # TRUCK MARSHALLING APRON (LOHFELDEN INDUSTRIEPARK A7)
    # =========================================================================
    if kind == "truck_apron":
        n_bays = max(2, min(6, int(c.get("n_stalls", 3))))
        bay_w = min(4.0, (L - 2.4) / n_bays)
        tot_bw = n_bays * bay_w
        su_start = -0.5 * tot_bw
        sv_back = hw - 0.55
        sv_front = max(-hw + 1.2, sv_back - min(11.0, W * 0.70))
        lw = 0.16

        # Crisp yellow painted HGV truck bay guide lines
        for si in range(n_bays + 1):
            su = su_start + si * bay_w
            ab.add_quad(
                local_pt(su - lw * 0.5, sv_front, pad_dz + 0.022),
                local_pt(su + lw * 0.5, sv_front, pad_dz + 0.022),
                local_pt(su + lw * 0.5, sv_back,  pad_dz + 0.022),
                local_pt(su - lw * 0.5, sv_back,  pad_dz + 0.022),
                u1, M_LINE_YELLOW,
            )
            # Yellow steel safety bollard at rear of each bay divider
            pb = local_pt(su, sv_back - 0.25, pad_dz)
            ab.add_obb_box(pb.x, pb.y, pb.z - 0.10, pb.z + 1.05, u_l.x, u_l.y, v_l.x, v_l.y, 0.09, 0.09, M_LINE_YELLOW, M_ANTH)

        # Heavy precast concrete wheel stops at rear of each truck bay
        for si in range(n_bays):
            sc_u = su_start + (si + 0.5) * bay_w
            p_ws = local_pt(sc_u, sv_back - 0.95, pad_dz)
            ab.add_obb_box(p_ws.x, p_ws.y, p_ws.z - 0.05, p_ws.z + 0.18, u_l.x, u_l.y, v_l.x, v_l.y, 1.35, 0.14, M_PLINTH_CONC, M_PLINTH_CONC)

        # Industrial anthracite security fence along +hw perimeter
        n_fp = max(4, int(round(L / 4.5)) + 1)
        for fi in range(n_fp):
            fu = -hl + 0.35 + (L - 0.70) * (fi / max(1, n_fp - 1))
            pf = local_pt(fu, hw - 0.20, pad_dz)
            ab.add_obb_box(pf.x, pf.y, pf.z - 0.25, pf.z + 1.85, u_l.x, u_l.y, v_l.x, v_l.y, 0.045, 0.045, M_ANTH, M_ANTH)
            if fi < n_fp - 1:
                fu_n = -hl + 0.35 + (L - 0.70) * ((fi + 1) / max(1, n_fp - 1))
                pm = local_pt(0.5 * (fu + fu_n), hw - 0.20, pad_dz)
                seg_hl = 0.5 * (fu_n - fu)
                for rz in (0.55, 1.15, 1.72):
                    ab.add_obb_box(pm.x, pm.y, pm.z + rz, pm.z + rz + 0.045, u_l.x, u_l.y, v_l.x, v_l.y, seg_hl, 0.025, M_ANTH, M_ANTH)
        return

    # =========================================================================
    # RESIDENTIAL INNENHOF / GARAGE COURT (BRICK WALLS, PARKING, BIKES, BINS!)
    # =========================================================================
    # 2. Verbundpflaster courtyard footpath (1.35 m wide along -hw edge)
    fp_v0 = -hw + 0.15
    fp_v1 = min(hw - 0.15, fp_v0 + 1.35)
    for iu in range(nu):
        fu0 = -hl + 0.15 + (L - 0.30) * (iu / nu)
        fu1 = -hl + 0.15 + (L - 0.30) * ((iu + 1) / nu)
        ab.add_quad(
            local_pt(fu0, fp_v0, pad_dz + 0.03), local_pt(fu1, fp_v0, pad_dz + 0.03),
            local_pt(fu1, fp_v1, pad_dz + 0.03), local_pt(fu0, fp_v1, pad_dz + 0.03),
            [(0,0),(1.5,0),(1.5,0.6),(0,0.6)], M_CY_PAVER,
        )

    # 3. Parking stalls along +hw edge: crisp white painted lines + concrete wheel stops
    n_stalls = int(c.get("n_stalls", 0))
    if n_stalls >= 2 and W >= 6.8:
        stall_w = 2.50
        stall_d = min(4.85, W * 0.52)
        tot_sw = n_stalls * stall_w
        su_start = -0.5 * tot_sw
        sv_back = hw - 0.42
        sv_front = sv_back - stall_d
        lw = 0.11

        for si in range(n_stalls + 1):
            su = su_start + si * stall_w
            ab.add_quad(
                local_pt(su - lw * 0.5, sv_front, pad_dz + 0.018),
                local_pt(su + lw * 0.5, sv_front, pad_dz + 0.018),
                local_pt(su + lw * 0.5, sv_back,  pad_dz + 0.018),
                local_pt(su - lw * 0.5, sv_back,  pad_dz + 0.018),
                u1, M_LINE_WHITE,
            )
        ab.add_quad(
            local_pt(su_start, sv_back - lw, pad_dz + 0.018),
            local_pt(su_start + tot_sw, sv_back - lw, pad_dz + 0.018),
            local_pt(su_start + tot_sw, sv_back, pad_dz + 0.018),
            local_pt(su_start, sv_back, pad_dz + 0.018),
            u1, M_LINE_WHITE,
        )
        for si in range(n_stalls):
            sc_u = su_start + (si + 0.5) * stall_w
            sc_v = sv_back - 0.68
            p_ws = local_pt(sc_u, sc_v, pad_dz)
            ab.add_obb_box(
                p_ws.x, p_ws.y, p_ws.z - 0.04, p_ws.z + 0.12,
                u_l.x, u_l.y, v_l.x, v_l.y, 0.85, 0.085, M_PLINTH_CONC, M_PLINTH_CONC,
            )

    # 4. Authentic German Klinker Brick Courtyard Wall (Mauer + concrete coping cap + piers) OR Low Privacy Hedge
    has_brick = bool(c.get("has_brick_wall", True))
    seed = int(c.get("seed", 17))
    brick_mat = M_KLINK_RED if (seed % 3 != 0) else M_KLINK_BUFF
    if has_brick:
        # Segmented 1.45 m tall Klinker brick garden/courtyard wall along +hw back edge + concrete coping
        n_wseg = max(2, int(round(L / 4.2)))
        wall_h = 1.42
        for wi in range(n_wseg):
            fu = -hl + (wi + 0.5) * (L / n_wseg)
            seg_hl = (L / n_wseg) * 0.495
            pw = local_pt(fu, hw - 0.22, pad_dz)
            ab.add_obb_box(pw.x, pw.y, pw.z - 0.40, pw.z + wall_h, u_l.x, u_l.y, v_l.x, v_l.y, seg_hl, 0.14, brick_mat, M_PLINTH_CONC, uv_scale=2.2)
            # Precast concrete coping cap overhanging slightly
            ab.add_obb_box(pw.x, pw.y, pw.z + wall_h, pw.z + wall_h + 0.08, u_l.x, u_l.y, v_l.x, v_l.y, seg_hl + 0.02, 0.18, M_PLINTH_CONC, M_PLINTH_CONC)
        # Brick wall piers (Pfeiler) at ends and midpoint
        for pu in (-hl + 0.22, 0.0, hl - 0.22):
            pp = local_pt(pu, hw - 0.22, pad_dz)
            ab.add_obb_box(pp.x, pp.y, pp.z - 0.40, pp.z + wall_h + 0.14, u_l.x, u_l.y, v_l.x, v_l.y, 0.22, 0.22, brick_mat, M_PLINTH_CONC, uv_scale=2.0)
    else:
        n_hseg = max(2, int(round(L / 4.0)))
        for hi in range(n_hseg):
            fu = -hl + (hi + 0.5) * (L / n_hseg)
            seg_hl = (L / n_hseg) * 0.49
            ph = local_pt(fu, hw - 0.26, pad_dz)
            ab.add_obb_box(ph.x, ph.y, ph.z - 0.35, ph.z + 0.88, u_l.x, u_l.y, v_l.x, v_l.y, seg_hl, 0.26, M_HEDGE, M_HEDGE, uv_scale=1.2)

    # Side boundary along -hl: short brick wing wall (if brick) + anthracite courtyard fence
    n_fposts = max(3, int(round(W / 3.0)) + 1)
    fence_h = 1.12
    for fi in range(n_fposts):
        fv = -hw + 0.30 + (W - 0.60) * (fi / max(1, n_fposts - 1))
        pf = local_pt(-hl + 0.22, fv, pad_dz)
        ab.add_obb_box(pf.x, pf.y, pf.z - 0.25, pf.z + fence_h, u_l.x, u_l.y, v_l.x, v_l.y, 0.035, 0.035, M_ANTH, M_ANTH)
        if fi < n_fposts - 1:
            fv_n = -hw + 0.30 + (W - 0.60) * ((fi + 1) / max(1, n_fposts - 1))
            pm = local_pt(-hl + 0.22, 0.5 * (fv + fv_n), pad_dz)
            seg_hw = 0.5 * (fv_n - fv)
            for rz in (0.48, 1.02):
                ab.add_obb_box(pm.x, pm.y, pm.z + rz, pm.z + rz + 0.045, u_l.x, u_l.y, v_l.x, v_l.y, 0.02, seg_hw, M_ANTH, M_ANTH)

    # 5. Trash bin enclosure (Muelltonnenbox) at (+hl - 1.85, -hw + 1.15) with 4 German wheelie bins
    if c.get("has_trash_enclosure", False) and L >= 8.5:
        tu = hl - 1.85
        tv = -hw + 1.15
        pt_c = local_pt(tu, tv, pad_dz)
        p_back = local_pt(tu, tv - 0.58, pad_dz)
        ab.add_obb_box(p_back.x, p_back.y, p_back.z - 0.30, p_back.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 1.50, 0.05, M_TIMBER, M_ANTH)
        p_l = local_pt(tu - 1.48, tv, pad_dz)
        p_r = local_pt(tu + 1.48, tv, pad_dz)
        ab.add_obb_box(p_l.x, p_l.y, p_l.z - 0.30, p_l.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 0.05, 0.58, M_TIMBER, M_ANTH)
        ab.add_obb_box(p_r.x, p_r.y, p_r.z - 0.30, p_r.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 0.05, 0.58, M_TIMBER, M_ANTH)
        ab.add_obb_box(pt_c.x, pt_c.y, pt_c.z + 1.36, pt_c.z + 1.46, u_l.x, u_l.y, v_l.x, v_l.y, 1.58, 0.68, M_ANTH, M_GALV)
        for bi, bmat in enumerate((M_BIN_GREY, M_BIN_YEL, M_BIN_BLUE, M_BIN_BRN)):
            bu = tu - 1.02 + bi * 0.68
            pb = local_pt(bu, tv - 0.04, pad_dz)
            ab.add_obb_box(pb.x, pb.y, pb.z, pb.z + 0.96, u_l.x, u_l.y, v_l.x, v_l.y, 0.25, 0.30, M_BIN_GREY, bmat)
            ab.add_obb_box(pb.x, pb.y, pb.z + 0.96, pb.z + 1.05, u_l.x, u_l.y, v_l.x, v_l.y, 0.27, 0.32, bmat, bmat)

    # 6. Galvanized bicycle shelter & U-hoop bike racks (Fahrradunterstand + Anlehnbuegel)
    if c.get("has_bike_shelter", False) and L >= 10.6:
        bu_c = -hl + 2.45
        bv_c = -hw + 1.35
        pb_c = local_pt(bu_c, bv_c, pad_dz)
        sh_hl, sh_hw, sh_h = 1.85, 0.98, 2.18
        for su_s in (-sh_hl + 0.10, sh_hl - 0.10):
            for sv_s in (-sh_hw + 0.10, sh_hw - 0.10):
                pp = local_pt(bu_c + su_s, bv_c + sv_s, pad_dz)
                ab.add_obb_box(pp.x, pp.y, pp.z - 0.25, pp.z + sh_h, u_l.x, u_l.y, v_l.x, v_l.y, 0.04, 0.04, M_GALV, M_GALV)
        ab.add_obb_box(pb_c.x, pb_c.y, pb_c.z + sh_h - 0.06, pb_c.z + sh_h + 0.08, u_l.x, u_l.y, v_l.x, v_l.y, sh_hl + 0.16, sh_hw + 0.16, M_ANTH, M_ANTH)
        for ri in range(4):
            ru = bu_c - 1.25 + ri * 0.82
            p_leg1 = local_pt(ru, bv_c - 0.32, pad_dz)
            p_leg2 = local_pt(ru, bv_c + 0.32, pad_dz)
            p_top = local_pt(ru, bv_c, pad_dz)
            ab.add_obb_box(p_leg1.x, p_leg1.y, p_leg1.z, p_leg1.z + 0.78, u_l.x, u_l.y, v_l.x, v_l.y, 0.025, 0.025, M_GALV, M_GALV)
            ab.add_obb_box(p_leg2.x, p_leg2.y, p_leg2.z, p_leg2.z + 0.78, u_l.x, u_l.y, v_l.x, v_l.y, 0.025, 0.025, M_GALV, M_GALV)
            ab.add_obb_box(p_top.x, p_top.y, p_top.z + 0.73, p_top.z + 0.78, u_l.x, u_l.y, v_l.x, v_l.y, 0.025, 0.345, M_GALV, M_GALV)


# ==============================================================================
# BUILD & EXPORT ONE SECTOR GLB + STRICT GATE AUDIT
# ==============================================================================
import io
from PIL import Image


def compact_zone_c_glb(src_path, dst_path, max_mb=3.45, max_side=1024, jpeg_quality=80):
    """Compacts GLB keeping ALL opaque photo/signage/window textures strictly baseline SOF0 JPEG (never PNG bloat!)."""
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))

    for ext_list_key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(ext_list_key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"

    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_indices = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)

        if bv_idx in img_bv_indices:
            im = images[img_bv_indices[bv_idx]]
            name = im.get("name", "").lower()
            pil = Image.open(io.BytesIO(raw))
            has_real_alpha = pil.mode in ("RGBA", "LA", "PA") and pil.getchannel("A").getextrema()[0] < 255
            if has_real_alpha:
                if max(pil.size) > max_side:
                    pil.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                pil.save(buf, format="PNG", optimize=True, compress_level=9)
                raw = buf.getvalue()
                im["mimeType"] = "image/png"
            else:
                rgb = pil.convert("RGB")
                lim = 1024 if ("window" in name or "sign" in name) else min(max_side, 512)
                if max(rgb.size) > lim:
                    rgb.thumbnail((lim, lim), Image.Resampling.LANCZOS)
                q_eff = max(68, jpeg_quality - (6 if "_nor" in name else 0))
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=q_eff, optimize=True, progressive=False, subsampling=0)
                raw = buf.getvalue()
                im["mimeType"] = "image/jpeg"
                assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {name}"

        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(raw)
        new_bin.extend(raw)
        new_bvs.append(new_bv)

    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)

    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mb * 1024 * 1024), f"GLB {dst_path} exceeds {max_mb} MiB: {total_out / (1024.0 * 1024.0):.3f} MiB"

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_path, dst_path)
    return len(data), total_out


def verify_glb_strict(glb_path, max_mb=3.45):
    sz = os.path.getsize(glb_path)
    mb = sz / (1024.0 * 1024.0)
    assert mb <= max_mb, f"FAIL size: {glb_path} is {mb:.2f} MiB > {max_mb} MiB"
    raw = open(glb_path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jtxt = raw[20 : 20 + jlen].decode("utf-8")
    for ch in jtxt:
        assert not ("\u0400" <= ch <= "\u04ff"), f"Cyrillic character detected in {glb_path}"
    gltf = json.loads(jtxt)
    for k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"
    bh = 20 + jlen
    blen = struct.unpack_from("<I", raw, bh)[0]
    bdata = raw[bh + 8 : bh + 8 + blen]
    bvs = gltf.get("bufferViews", [])
    for im in gltf.get("images", []):
        assert im.get("mimeType") != "image/webp", f"Forbidden WebP image in {glb_path}"
        if "bufferView" in im:
            bv = bvs[im["bufferView"]]
            chunk = bdata[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
            assert chunk[:4] != b"RIFF", f"WebP RIFF bytes in {glb_path}"
            if im.get("mimeType") == "image/jpeg":
                assert b"\xff\xc2" not in chunk, f"Progressive SOF2 JPEG in {glb_path} ({im.get('name')})"
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    assert "THA7WindowAtlasDE" in mat_names, f"Missing THA7WindowAtlasDE in {glb_path}"
    for m in gltf.get("materials", []):
        ef = m.get("emissiveFactor", [0, 0, 0])
        assert max(ef) == 0.0, f"Unexpected baked emissiveFactor {ef} on {m.get('name')}"
    return sz, len(gltf.get("materials", [])), len(gltf.get("images", []))


def build_sector(sec):
    sid = sec["id"]
    n_apts = sum(1 for b in sec["buildings"] if b["role"] in ("apartment_block", "commercial_office"))
    dense_attempts = (1, 2) if n_apts >= 22 else (0, 1, 2)

    raw_glb = os.path.join(OUT_LOCAL, f"{sid}_raw.glb")
    out_local = os.path.join(OUT_LOCAL, f"{sid}.glb")
    out_game = os.path.join(OUT_GAME, f"{sid}.glb")

    comp_ok = False
    tris = 0
    for dense_level in dense_attempts:
        clear_scene()
        mats = build_materials()
        ab = ArchMeshBuilder()
        terrain = GridTerrain(sec["terrain_grid"], sec["anchor"][0], sec["anchor"][1], sec["anchor_y"])

        for b in sec["buildings"]:
            build_building(ab, b, terrain, sec["fachwerk_prob"], dense_level=dense_level)
        for c in sec["courtyards"]:
            build_courtyard(ab, c, terrain)

        mesh = bpy.data.meshes.new(sid + "_Mesh")
        ab.bm.to_mesh(mesh)
        ab.bm.free()

        used = sorted({p.material_index for p in mesh.polygons})
        remap = {old: new for new, old in enumerate(used)}
        for idx in used:
            mesh.materials.append(mats[idx])
        for p in mesh.polygons:
            p.material_index = remap[p.material_index]
        mesh.update()

        tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
        obj = bpy.data.objects.new(sid, mesh)
        bpy.context.scene.collection.objects.link(obj)

        bpy.ops.export_scene.gltf(
            filepath=raw_glb,
            export_format="GLB",
            export_yup=True,
            export_draco_mesh_compression_enable=False,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_texcoords=True,
            export_normals=True,
        )

        for q, ms in ((82, 1024), (76, 1024), (72, 512), (66, 512)):
            try:
                compact_zone_c_glb(raw_glb, out_local, max_mb=3.45, max_side=ms, jpeg_quality=q)
                comp_ok = True
                break
            except AssertionError:
                continue
        if comp_ok:
            break
    assert comp_ok, f"Could not compact {sid}.glb below 3.45 MiB (tris={tris})!"

    tmp_dst = out_game + ".tmp"
    with open(out_local, "rb") as fi, open(tmp_dst, "wb") as fo:
        fo.write(fi.read())
    os.replace(tmp_dst, out_game)
    if os.path.exists(raw_glb):
        os.remove(raw_glb)

    sz, nmats, nimgs = verify_glb_strict(out_game, max_mb=3.45)
    print(
        f"  [OK] {sid:36s} | {sz / (1024.0 * 1024.0):4.2f} MiB | tris={tris:6d} "
        f"| bldgs={len(sec['buildings']):3d} | courts={len(sec['courtyards']):2d} | mats={nmats:2d} imgs={nimgs:2d}",
        flush=True,
    )
    return {"id": sid, "size_bytes": sz, "tris": tris, "mats": nmats, "imgs": nimgs}


def main():
    print("=== Building 5 Zone C (Fuldabrueck & Lohfelden) Sector GLBs (DriveSim 3.0.0) ===", flush=True)
    data = json.load(open(DATA_JSON, "r", encoding="utf-8"))
    results = []
    for sec in data["sectors"]:
        results.append(build_sector(sec))
    print("=== ALL 5 ZONE C SECTOR GLBS BUILT, COMPACTED & VERIFIED ===", flush=True)
    for r in results:
        print(f"  {r['id']}.glb : {r['size_bytes'] / (1024.0 * 1024.0):.2f} MiB ({r['tris']} tris)")


if __name__ == "__main__":
    main()
