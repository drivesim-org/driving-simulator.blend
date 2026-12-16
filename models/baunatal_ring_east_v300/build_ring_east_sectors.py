#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic DriveSim 3.0.0 Blender Sector Builder for Baunatal East & South Ring:
  1. baunatal_altenbauna_east_courtyards.glb
  2. baunatal_kirchbauna_north_courtyards.glb
  3. baunatal_kirchbauna_south_courtyards.glb
  4. baunatal_rengershausen_courtyards.glb
  5. baunatal_guntershausen_fulda_courtyards.glb

Architectural standards:
  - Exact real FSB footprints, eave/ridge heights & terrain elevations
  - -1.8 m below lowest downhill corner foundation skirts (0 floating on Fulda-valley slopes!)
  - Mandatory THA-7 Window Kit (THA7WindowAtlasDE glazing, opaque SpandrelPanelDE stairwell panels)
  - Dedicated opaque matte GarageDoorSteelDE garage doors (0.0 emissive!)
  - Authentic inner courtyards (Innenhoefe): paved parking bays with white stall lines & wheel stops,
    courtyard footpaths, low architectural hedges/fences, bicycle & trash shelters (0 live road covering!)
  - Strict gates: <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 baked geometric trees, 0 Cyrillic

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_ring_east_v300/build_ring_east_sectors.py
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
DATA_JSON = os.path.join(BASE_DIR, "ring_east_sectors_data.json")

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
        """Adds an oriented axis-aligned-Z box in Blender local coordinates."""
        if z1 <= z0 + 1e-4 or hl <= 1e-4 or hw <= 1e-4:
            return
        u = Vector((ux, uy, 0.0))
        v = Vector((vx, vy, 0.0))
        c = Vector((cx, cy, 0.0))
        # Ensure (u, v, +Z) is right-handed so outward normals are always CCW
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
# TERRAIN SAMPLER FROM EXTRACTED 2.5m GRID (EXACT MATCH WITH FSB hgt_at)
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
    mats = [
        # 0: Mandatory THA-7 photorealistic German 4x2 window atlas (ONLY night-emissive surface!)
        twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.24, spec=0.62),
        # 1: Dedicated opaque dark-anthracite stairwell spandrel panel (0.0 emissive!)
        twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10),
        # 2: Dedicated opaque matte ribbed painted-steel German garage door (0.0 emissive!)
        make_pbr_mat("GarageDoorSteelDE", "garage_door_steel.jpg", None, rough=0.56, metallic=0.22, spec=0.38),
        # 3: German residential entrance door (aluminum frame + buzzer/mailbox bank, 0.0 emissive!)
        make_pbr_mat("EntranceDoorDE", "entrance_door_de.jpg", None, rough=0.42, metallic=0.24, spec=0.42),
        # 4: Hessian village main-street shopfront fascia sign atlas (0.0 emissive!)
        make_pbr_mat("VillageSignDE", "village_signs_de.jpg", None, rough=0.40, metallic=0.05, spec=0.36),
        # 5..9: 5 Poly Haven Hessian stucco plasters sharing 1 base stucco texture via glTF baseColorFactor tint!
        make_pbr_mat("StuccoCreamDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(1.00, 0.94, 0.80)),
        make_pbr_mat("StuccoWhiteDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55),
        make_pbr_mat("StuccoOchreDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(0.95, 0.82, 0.60)),
        make_pbr_mat("StuccoGreyDE",  "stucco_white.jpg", "stucco_nor.jpg", rough=0.85, nor_str=0.55, tint=(0.82, 0.83, 0.81)),
        make_pbr_mat("StuccoTerraDE", "stucco_white.jpg", "stucco_nor.jpg", rough=0.86, nor_str=0.55, tint=(0.92, 0.72, 0.60)),
        # 10..12: Hessian Fachwerk + Red & Buff Klinker brick
        make_pbr_mat("HessianFachwerkDE", "hessian_fachwerk.jpg", "stucco_nor.jpg", rough=0.84, nor_str=0.55),
        make_pbr_mat("KlinkerRedDE",  "klinker_red.jpg",  "klinker_red_nor.jpg", rough=0.84, nor_str=0.72),
        make_pbr_mat("KlinkerBuffDE", "klinker_buff.jpg", "klinker_red_nor.jpg", rough=0.84, nor_str=0.65),
        # 13..14: Poly Haven pitched roofs (clay tile + dark slate)
        make_pbr_mat("RoofClayDE",  "roof_clay.jpg",  "roof_clay_nor.jpg",  rough=0.76, nor_str=0.75),
        make_pbr_mat("RoofSlateDE", "roof_slate.jpg", "roof_clay_nor.jpg",  rough=0.72, nor_str=0.68),
        # 15..16: Plinth concrete & Hessian sandstone foundation
        make_pbr_mat("PlinthConcDE",  "concrete_plinth.jpg", None, rough=0.88, spec=0.20),
        make_pbr_mat("PlinthStoneDE", "stone_plinth.jpg",    None, rough=0.88, spec=0.22),
        # 17..19: Courtyard surfaces (asphalt + Verbundpflaster + low architectural hedge)
        make_pbr_mat("CourtyardAsphaltDE", "courtyard_asphalt.jpg", None, rough=0.88, spec=0.16),
        make_pbr_mat("CourtyardPaverDE",   "courtyard_pavers.jpg",  None, rough=0.86, spec=0.18),
        make_pbr_mat("HedgeFoliageDE",     "hedge_foliage.jpg",     None, rough=0.92, spec=0.10),
        # 20..28: Crisp architectural trims, steel, timber, parking lines & German waste bins
        make_solid_mat("TrimWhitePVC",     (0.91, 0.91, 0.90), roughness=0.46, metallic=0.0,  spec=0.35),
        make_solid_mat("MetalGalvDE",      (0.64, 0.67, 0.70), roughness=0.36, metallic=0.72, spec=0.54),
        make_solid_mat("AnthraciteSteelDE",(0.15, 0.16, 0.18), roughness=0.44, metallic=0.42, spec=0.42),
        make_solid_mat("PaintLineWhiteDE", (0.93, 0.93, 0.91), roughness=0.78, metallic=0.0,  spec=0.18),
        make_solid_mat("TimberWarmDE",     (0.36, 0.24, 0.15), roughness=0.82, metallic=0.0,  spec=0.18),
        make_solid_mat("BinGreyDE",        (0.20, 0.21, 0.23), roughness=0.58, metallic=0.0,  spec=0.28),
        make_solid_mat("BinYellowDE",      (0.86, 0.72, 0.12), roughness=0.52, metallic=0.0,  spec=0.30),
        make_solid_mat("BinBlueDE",        (0.14, 0.34, 0.68), roughness=0.52, metallic=0.0,  spec=0.30),
        make_solid_mat("BinBrownDE",       (0.34, 0.22, 0.13), roughness=0.58, metallic=0.0,  spec=0.24),
        make_solid_mat("FlatGravelDE",     (0.42, 0.43, 0.42), roughness=0.94, metallic=0.0,  spec=0.12),
    ]
    return mats


(
    M_WIN, M_SPANDREL, M_GARAGE_DOOR, M_ENT_DOOR, M_SIGN,
    M_ST_CREAM, M_ST_WHITE, M_ST_OCHRE, M_ST_GREY, M_ST_TERRA,
    M_FACHWERK, M_KLINK_RED, M_KLINK_BUFF,
    M_ROOF_CLAY, M_ROOF_SLATE,
    M_PLINTH_CONC, M_PLINTH_STONE,
    M_CY_ASPHALT, M_CY_PAVER, M_HEDGE,
    M_WHITE, M_GALV, M_ANTH, M_LINE_WHITE, M_TIMBER,
    M_BIN_GREY, M_BIN_YEL, M_BIN_BLUE, M_BIN_BRN, M_FLAT_GRAVEL,
) = range(30)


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
    spandrel_mat=None, has_sill=True,
):
    """
    Airtight 9-quad 3D recessed THA-7 German window using exact `tha7_window_kit` 4x2 UVs
    and variant selection, engineered for dense 140+ building sectors (<= 3.45 MiB GLB budget)
    with zero backface gaps from oblique street angles.
    """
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

    # Glazing quad(s) using official THA-7 4x2 window atlas & opaque SpandrelPanelDE for stairwells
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

    # 3 crisp 3D shadow-reveal returns (left jamb, right jamb, top lintel soffit)
    rm = int(reveal_mat)
    ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_glass), pt(x0, z1, d_glass), pt(x0, z1, d_outer), u1, rm)
    ab.add_quad(pt(x1, z0, d_glass), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_glass), u1, rm)
    ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer), u1, rm)

    # Projecting sloped aluminum Fensterbank sill (top shelf + front drip edge)
    if has_sill and sill_mat is not None:
        sm = int(sill_mat)
        d_sill = d_outer - 0.055
        s_ov = 0.025
        ab.add_quad(
            pt(x0 - s_ov, z0 + 0.014, d_embed), pt(x0 - s_ov, z0 + 0.004, d_sill),
            pt(x1 + s_ov, z0 + 0.004, d_sill),  pt(x1 + s_ov, z0 + 0.014, d_embed), u1, sm,
        )
        ab.add_quad(
            pt(x0 - s_ov, z0 - 0.032, d_sill), pt(x1 + s_ov, z0 - 0.032, d_sill),
            pt(x1 + s_ov, z0 + 0.004, d_sill), pt(x0 - s_ov, z0 + 0.004, d_sill), u1, sm,
        )


def add_recessed_door_unit(ab, origin, u_dir, x0, x1, z0, z1, mat_door, mat_frame, mat_canopy=None, mat_step=None, recess=0.18):
    """Adds a genuine 3D recessed German entrance door or opaque matte garage door with shadow reveals."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(Vector((0.0, 0.0, 1.0))).normalized()
    w = x1 - x0
    h = z1 - z0
    if w < 0.45 or h < 1.2:
        return

    def pt(x, z, d_in=0.0):
        return origin + u * x + Vector((0.0, 0.0, z)) - n * d_in

    proud = 0.075
    d_door = -0.018
    d_outer = -proud
    rim = 0.065

    # Door face seated inside shadow-reveal frame
    ab.add_quad(
        pt(x0, z0, d_door), pt(x1, z0, d_door), pt(x1, z1, d_door), pt(x0, z1, d_door),
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], mat_door,
    )
    # 3 inner shadow reveals (left, right, top)
    ab.add_quad(pt(x0, z0, d_outer), pt(x0, z0, d_door), pt(x0, z1, d_door), pt(x0, z1, d_outer), [(0,0),(1,0),(1,1),(0,1)], mat_frame)
    ab.add_quad(pt(x1, z0, d_door), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_door), [(0,0),(1,0),(1,1),(0,1)], mat_frame)
    ab.add_quad(pt(x0, z1, d_outer), pt(x0, z1, d_door), pt(x1, z1, d_door), pt(x1, z1, d_outer), [(0,0),(1,0),(1,1),(0,1)], mat_frame)
    # Outer architectural frame surround (only needed on full entrance doors; garage doors sit cleanly in 3-side shadow reveals)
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

    # Optional projecting anthracite Vordach canopy above residential entrance
    if mat_canopy is not None:
        cw0, cw1 = x0 - 0.30, x1 + 0.30
        cz0, cz1 = z1 + 0.08, z1 + 0.18
        cd = 0.85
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

    # Optional crisp 3-step German entry staircase (Treppenstufen) grounding cleanly into slope!
    if mat_step is not None:
        sw0, sw1 = x0 - 0.28, x1 + 0.28
        u1 = [(0,0),(1,0),(1,1),(0,1)]
        # Top landing + 2 descending treads, bottom tread carries -1.45 m skirt into slope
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
    """Adds a genuine 3D German residential balcony (concrete slab, opaque Bruestung panel, top rail)."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = u.cross(Vector((0.0, 0.0, 1.0))).normalized()
    depth = 1.32
    t_slab = 0.20
    h_rail = 1.04

    def pt(x, z, out_d):
        return origin + u * x + Vector((0.0, 0.0, z)) + n * out_d

    u1 = [(0,0),(1,0),(1,1),(0,1)]
    # Concrete floor slab
    b0, b1 = pt(x0, z_slab - t_slab, -0.04), pt(x1, z_slab - t_slab, -0.04)
    b2, b3 = pt(x1, z_slab - t_slab, depth), pt(x0, z_slab - t_slab, depth)
    t0, t1 = pt(x0, z_slab, -0.04), pt(x1, z_slab, -0.04)
    t2, t3 = pt(x1, z_slab, depth), pt(x0, z_slab, depth)
    ab.add_quad(t0, t3, t2, t1, u1, mat_slab)
    ab.add_quad(b0, b1, b2, b3, u1, mat_slab)
    ab.add_quad(b3, b2, t2, t3, u1, mat_slab)
    ab.add_quad(b0, b3, t3, t0, u1, mat_slab)
    ab.add_quad(b2, b1, t1, t2, u1, mat_slab)

    # Opaque spandrel balustrade (SpandrelPanelDE, 0.0 emissive!) + metal handrail
    zp0 = z_slab + 0.06
    zp1 = z_slab + h_rail - 0.10
    p_in = depth - 0.07
    p_out = depth - 0.01
    # Front balustrade panel (outer & inner faces)
    ab.add_quad(pt(x0, zp0, p_out), pt(x1, zp0, p_out), pt(x1, zp1, p_out), pt(x0, zp1, p_out), u1, mat_spandrel)
    ab.add_quad(pt(x1, zp0, p_in),  pt(x0, zp0, p_in),  pt(x0, zp1, p_in),  pt(x1, zp1, p_in),  u1, mat_spandrel)
    # Left & right side balustrade panels
    ab.add_quad(pt(x0, zp0, 0.0), pt(x0, zp0, p_out), pt(x0, zp1, p_out), pt(x0, zp1, 0.0), u1, mat_spandrel)
    ab.add_quad(pt(x1, zp0, p_out), pt(x1, zp0, 0.0), pt(x1, zp1, 0.0), pt(x1, zp1, p_out), u1, mat_spandrel)
    # Crisp anthracite top handrail cap bar (front + sides)
    hr0, hr1 = z_slab + h_rail - 0.06, z_slab + h_rail
    ab.add_quad(pt(x0, hr0, p_out + 0.02), pt(x1, hr0, p_out + 0.02), pt(x1, hr1, p_out + 0.02), pt(x0, hr1, p_out + 0.02), u1, mat_rail)
    ab.add_quad(pt(x0, hr1, p_in - 0.01),  pt(x0, hr1, p_out + 0.02), pt(x1, hr1, p_out + 0.02), pt(x1, hr1, p_in - 0.01),  u1, mat_rail)


def add_roof_dormer(ab, cx, cy, z_eave, z_ridge, u_dir, v_out, half_wid, mat_wall, mat_roof, seed, col_idx):
    """Adds a crisp German attic shed dormer (Schleppgaube) with THA-7 window on a pitched roof."""
    rise = z_ridge - z_eave
    if rise < 1.85 or half_wid < 2.6:
        return
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    v = Vector((v_out.x, v_out.y, 0.0)).normalized()
    dw = 1.65
    dh = min(1.48, rise * 0.56)
    z_base = z_eave + rise * 0.14
    z_top = z_base + dh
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

    # Ensure outward winding on front face, cheeks, and top roof (u_l x v_l = +Z check)
    if u.x * v.y - u.y * v.x > 0.0:
        # u x v = +Z -> front outward (+v) has u_face = -u; left (-u) cheek normal -u, right (+u) cheek normal +u
        u_face = -u
        ab.add_quad(fr_b, fl_b, fl_t, fr_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fl_b, bl_b, bl_t, fl_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(br_b, fr_b, fr_t, br_t, [(0,0),(1,0),(1,1),(0,1)], mat_wall)
        ab.add_quad(fr_t + v * 0.18 + u * 0.12, fl_t + v * 0.18 - u * 0.12, bl_t - u * 0.12, br_t + u * 0.12, [(0,0),(1,0),(1,1),(0,1)], mat_roof)
        win_origin = fr_b
    else:
        # u x v = -Z -> front outward (+v) has u_face = +u; left (-u) cheek normal -u, right (+u) cheek normal +u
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
    """Builds overhanging Hessian gable or hip roof + chimney + attic dormers."""
    u = Vector((ux, uy, 0.0))
    v = Vector((vx, vy, 0.0))
    if u.x * v.y - u.y * v.x < 0.0:
        v = -v
    c = Vector((cx, cy, 0.0))
    ov_u = 0.34
    ov_v = 0.42
    hl_r = hl + ov_u
    hw_r = hw + ov_v
    z_ov = z_eave - 0.14
    rise = max(1.25, z_ridge - z_eave)
    z_top = z_eave + rise

    # 4 eaves corners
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
        # Two trapezoid long slopes
        ab.add_quad(e0, e1, r1, r0, [(0, 0), (ru, 0), (ru * 0.5 + ru_t * 0.5, rv), (ru * 0.5 - ru_t * 0.5, rv)], mat_roof)
        ab.add_quad(e2, e3, r0, r1, [(0, 0), (ru, 0), (ru * 0.5 + ru_t * 0.5, rv), (ru * 0.5 - ru_t * 0.5, rv)], mat_roof)
        # Two triangular hip ends
        hw_u = (2.0 * hw_r) / 2.6
        ab.add_tri(e1, e2, r1, [(0, 0), (hw_u, 0), (hw_u * 0.5, rv)], mat_roof)
        ab.add_tri(e3, e0, r0, [(0, 0), (hw_u, 0), (hw_u * 0.5, rv)], mat_roof)
    else:
        # Gable roof slopes + vertical gable wall triangles + eaves soffits
        r0 = c - u * hl_r + Vector((0, 0, z_top))
        r1 = c + u * hl_r + Vector((0, 0, z_top))
        ab.add_quad(e0, e1, r1, r0, [(0, 0), (ru, 0), (ru, rv), (0, rv)], mat_roof)
        ab.add_quad(e2, e3, r0, r1, [(0, 0), (ru, 0), (ru, rv), (0, rv)], mat_roof)

        # Gable end triangles flush with wall face (hl)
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

        # Attic gable windows on wide gables (2*hw >= 7.0 m, rise >= 2.2 m)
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

    # Subtle dark eaves fascia gutter strips on -v and +v eaves
    u1 = [(0,0),(1,0),(1,1),(0,1)]
    fg_h = 0.16
    ab.add_quad(e0 - Vector((0,0,fg_h)), e1 - Vector((0,0,fg_h)), e1, e0, u1, mat_trim)
    ab.add_quad(e2 - Vector((0,0,fg_h)), e3 - Vector((0,0,fg_h)), e3, e2, u1, mat_trim)

    # Brick/stucco chimney stack protruding above roof slope
    ch_u = (0.30 if _h01(seed, 19) < 0.5 else -0.30) * hl
    ch_v = 0.35 * hw
    ch_c = c + u * ch_u + v * ch_v
    ab.add_obb_box(ch_c.x, ch_c.y, z_eave + rise * 0.35, z_top + 0.85, u.x, u.y, v.x, v.y, 0.34, 0.28, M_KLINK_RED, M_ANTH)

    # Roof dormers (Gauben) on wider residential buildings
    if 2.0 * hl >= 10.5 and rise >= 2.15 and hw >= 3.2:
        n_dorm = 2 if 2.0 * hl >= 15.0 else 1
        offs = [-hl * 0.42, hl * 0.42] if n_dorm == 2 else [0.0]
        for di, off_u in enumerate(offs):
            dc = c + u * off_u
            add_roof_dormer(ab, dc.x, dc.y, z_eave, z_top, u, -v, hw, M_ST_WHITE, mat_roof, seed + di * 13, di)
            if _h01(seed, 41 + di) < 0.65:
                add_roof_dormer(ab, dc.x, dc.y, z_eave, z_top, u, v, hw, M_ST_WHITE, mat_roof, seed + di * 29 + 5, di + 4)


def add_flat_roof_parapet(ab, cx, cy, z_top, ux, uy, vx, vy, hl, hw, mat_wall, mat_cap=M_ANTH, mat_deck=M_FLAT_GRAVEL):
    """Flat gravel roof recessed cleanly inside a 0.32 m perimeter parapet with metal coping."""
    u = Vector((ux, uy, 0.0))
    v = Vector((vx, vy, 0.0))
    if u.x * v.y - u.y * v.x < 0.0:
        v = -v
    c = Vector((cx, cy, 0.0))
    ph = 0.30
    ab.add_obb_box(cx, cy, z_top, z_top + ph, u.x, u.y, v.x, v.y, hl, hw, mat_wall, mat_cap)
    # Recessed roof gravel deck sitting slightly below parapet rim (no z-fighting!)
    if hl > 0.45 and hw > 0.45:
        d0 = c - u * (hl - 0.24) - v * (hw - 0.24) + Vector((0, 0, z_top + ph + 0.015))
        d1 = c + u * (hl - 0.24) - v * (hw - 0.24) + Vector((0, 0, z_top + ph + 0.015))
        d2 = c + u * (hl - 0.24) + v * (hw - 0.24) + Vector((0, 0, z_top + ph + 0.015))
        d3 = c - u * (hl - 0.24) + v * (hw - 0.24) + Vector((0, 0, z_top + ph + 0.015))
        ab.add_quad(d0, d1, d2, d3, [(0,0),(hl/2,0),(hl/2,hw/2),(0,hw/2)], mat_deck)


# ==============================================================================
# BUILD ONE REAL-FOOTPRINT BUILDING
# ==============================================================================
def build_building(ab, b, terrain: GridTerrain, fachwerk_prob: float):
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

    # Exact slope-proof foundation skirt (-1.8 m below LOWEST downhill corner!)
    y_min = float(b["y_min"])
    y_max = float(b["y_max"])
    y_cen = float(b["y_cen"])
    z_skirt_bot = (min(y_min, y_cen) - 1.85) - terrain.ay
    # Ground floor datum sits safely above median terrain while plinth absorbs steep slopes
    z_ground = (y_cen) - terrain.ay
    plinth_top_y = max(y_cen + 0.52, min(y_max + 0.18, y_cen + 1.85))
    z_plinth = plinth_top_y - terrain.ay

    h_eave = float(b["h_eave"])
    h_ridge = float(b["h_ridge"])
    z_eave = max(z_plinth + 2.45, z_ground + h_eave)
    z_ridge = max(z_eave, z_ground + h_ridge)

    # Material palette selection
    stucco_pool = [M_ST_CREAM, M_ST_WHITE, M_ST_OCHRE, M_ST_GREY, M_ST_TERRA]
    r_mat = _h01(seed, 1)
    if r_mat < 0.72:
        mat_wall = stucco_pool[int(_h01(seed, 2) * len(stucco_pool)) % len(stucco_pool)]
    elif r_mat < 0.88:
        mat_wall = M_KLINK_RED if _h01(seed, 3) < 0.6 else M_KLINK_BUFF
    else:
        mat_wall = M_ST_CREAM

    use_fachwerk = (role in ("hessian_house", "village_mixed")) and (_h01(seed, 4) < fachwerk_prob)
    mat_upper = M_FACHWERK if use_fachwerk else mat_wall
    mat_plinth = M_PLINTH_STONE if (use_fachwerk or _h01(seed, 5) < 0.45) else M_PLINTH_CONC
    mat_roof = M_ROOF_CLAY if _h01(seed, 6) < 0.58 else M_ROOF_SLATE

    # =========================================================================
    # A. GARAGE & GARAGE ROW (OPAQUE MATTE GarageDoorSteelDE, 0.0 EMISSIVE!)
    # =========================================================================
    if role in ("garage", "garage_row"):
        z_gtop = max(z_ground + 2.65, z_eave)
        z_g_floor = max(z_ground - 0.10, (y_min - 0.10) - terrain.ay)
        ab.add_obb_box(cx_l, cy_l, z_skirt_bot, z_g_floor + 0.35, ux, uy, vx, vy, hl + 0.04, hw + 0.04, M_PLINTH_CONC)
        g_wall = M_ST_GREY if _h01(seed, 7) < 0.55 else M_ST_WHITE
        ab.add_obb_box(cx_l, cy_l, z_g_floor + 0.32, z_gtop, ux, uy, vx, vy, hl, hw, g_wall)
        add_flat_roof_parapet(ab, cx_l, cy_l, z_gtop, ux, uy, vx, vy, hl, hw, g_wall, M_ANTH, M_FLAT_GRAVEL)

        # Place properly oriented Hoermann steel garage door(s) on verified open door_side!
        ds = b.get("door_side", "v+")
        # Re-map world door_side (+v/-v/+u/-u) into local right-handed (u_vec, v_vec)
        # Compute world normal of door_side, then pick closest face of local OBB
        w_ux, w_uz = obb["ux"], obb["uz"]
        w_vx, w_vz = obb["vx"], obb["vz"]
        if ds == "v+":
            wdx, wdz = w_vx, w_vz
        elif ds == "v-":
            wdx, wdz = -w_vx, -w_vz
        elif ds == "u+":
            wdx, wdz = w_ux, w_uz
        else:
            wdx, wdz = -w_ux, -w_uz
        ld_n = Vector((wdx, -wdz, 0.0)).normalized()

        # 4 faces of local OBB: (origin, u_face, span_len, outward_n)
        c_loc = Vector((cx_l, cy_l, 0.0))
        faces = [
            (c_loc - u_vec * hl - v_vec * hw,  u_vec, 2.0 * hl, -v_vec),
            (c_loc + u_vec * hl + v_vec * hw, -u_vec, 2.0 * hl,  v_vec),
            (c_loc + u_vec * hl - v_vec * hw,  v_vec, 2.0 * hw,  u_vec),
            (c_loc - u_vec * hl + v_vec * hw, -v_vec, 2.0 * hw, -u_vec),
        ]
        # Prefer long side for garage_row
        if role == "garage_row":
            best_f = max(faces[:2], key=lambda f: f[3].dot(ld_n))
        else:
            best_f = max(faces, key=lambda f: f[3].dot(ld_n))
        f_orig, f_u, f_span, _ = best_f
        n_bays = max(1, min(7, int((f_span - 0.35) // 2.85)))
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
    # B. MAIN RESIDENTIAL / APARTMENT / VILLAGE MIXED-USE BUILDING
    # =========================================================================
    # Foundation stone/concrete plinth extending -1.85 m below lowest corner
    ab.add_obb_box(cx_l, cy_l, z_skirt_bot, z_plinth, ux, uy, vx, vy, hl + 0.06, hw + 0.06, mat_plinth, M_PLINTH_CONC)

    # Split lower wall (ground floor) vs upper wall (for Hessian Fachwerk charm!)
    wall_h = z_eave - z_plinth
    if use_fachwerk and wall_h >= 4.6:
        z_split = z_plinth + 2.75
        ab.add_obb_box(cx_l, cy_l, z_plinth, z_split, ux, uy, vx, vy, hl, hw, mat_wall)
        ab.add_obb_box(cx_l, cy_l, z_split, z_eave, ux, uy, vx, vy, hl + 0.05, hw + 0.05, M_FACHWERK)
    else:
        ab.add_obb_box(cx_l, cy_l, z_plinth, z_eave, ux, uy, vx, vy, hl, hw, mat_wall)

    # Roof construction
    rtype = b["roof_type"]
    if rtype in ("gable", "hip") and (z_ridge - z_eave) >= 1.15:
        add_pitched_roof_obb(ab, cx_l, cy_l, z_eave, z_ridge, ux, uy, vx, vy, hl, hw, rtype, mat_roof, mat_upper, M_ANTH, seed)
    else:
        add_flat_roof_parapet(ab, cx_l, cy_l, z_eave, ux, uy, vx, vy, hl, hw, mat_wall, M_ANTH, M_FLAT_GRAVEL)

    # Determine street-facing front face vs courtyard-facing rear face
    rd_x, rd_z = b["road_dir"]
    road_loc = Vector((rd_x, -rd_z, 0.0)).normalized()
    c_loc = Vector((cx_l, cy_l, 0.0))
    # 4 faces in strict outward CCW orientation (u_face x Z = outward normal!)
    all_faces = [
        ("long_a", c_loc - u_vec * hl - v_vec * hw,  u_vec, 2.0 * hl, -v_vec),
        ("long_b", c_loc + u_vec * hl + v_vec * hw, -u_vec, 2.0 * hl,  v_vec),
        ("end_a",  c_loc + u_vec * hl - v_vec * hw,  v_vec, 2.0 * hw,  u_vec),
        ("end_b",  c_loc - u_vec * hl + v_vec * hw, -v_vec, 2.0 * hw, -u_vec),
    ]
    front_idx = max(range(4), key=lambda k: all_faces[k][4].dot(road_loc))
    # Rear face is opposite of front_idx
    opp_map = {0: 1, 1: 0, 2: 3, 3: 2}
    rear_idx = opp_map[front_idx]

    # Floor layout (authentic German 2.68..2.85 m story heights)
    story_h = 2.78 if role == "apartment_block" else 2.68
    n_floors = max(1, min(6, int(math.floor((wall_h + 0.35) / story_h))))
    act_sh = wall_h / n_floors

    # Populate all 4 facades with THA-7 recessed windows, entrances, stairwells, shopfronts & balconies!
    for f_idx, (ftag, f_orig, f_u, f_span, f_out) in enumerate(all_faces):
        if f_span < 2.6:
            continue
        is_front = (f_idx == front_idx)
        is_rear = (f_idx == rear_idx)
        is_long = ftag.startswith("long")

        # Window column rhythm along facade (authentic Hessian spacing)
        bay_pitch = 3.05 if role == "apartment_block" else 3.55
        n_cols = max(1, min(7, int(round((f_span - 1.4) / bay_pitch))))
        margin = max(0.85, (f_span - n_cols * bay_pitch) * 0.5 + 0.45)
        usable = f_span - 2.0 * margin
        col_step = usable / max(1, n_cols)
        ent_col = n_cols // 2

        # Ground floor Village Mixed-Use shopfront on front facade
        if is_front and role == "village_mixed" and f_span >= 6.5 and act_sh >= 2.55:
            # Crisp 4:1 aspect-locked German shopfront fascia signboard centered inside anthracite fascia band
            s_idx = int(_h01(seed, 91) * 8) % 8
            scol = s_idx % 2
            srow = s_idx // 2
            su0, su1 = scol * 0.5 + 0.005, (scol + 1) * 0.5 - 0.005
            sv1 = 1.0 - srow * 0.25 - 0.01
            sv0 = 1.0 - (srow + 1) * 0.25 + 0.01
            sg_x0 = margin * 0.85
            sg_x1 = f_span - margin * 0.85
            sg_z0 = z_plinth + act_sh - 0.76
            sg_z1 = z_plinth + act_sh - 0.08
            sign_h = sg_z1 - sg_z0
            sign_w = min(sg_x1 - sg_x0 - 0.20, sign_h * 4.15)
            smid = 0.5 * (sg_x0 + sg_x1)
            sx0, sx1 = smid - sign_w * 0.5, smid + sign_w * 0.5
            n_out = f_u.cross(Vector((0, 0, 1))).normalized()
            u1 = [(0, 0), (1, 0), (1, 1), (0, 1)]
            # Full-width anthracite metal fascia backing board (6 cm proud)
            fb0 = Vector((f_orig.x, f_orig.y, sg_z0)) + f_u * sg_x0 + n_out * 0.06
            fb1 = Vector((f_orig.x, f_orig.y, sg_z0)) + f_u * sg_x1 + n_out * 0.06
            fb2 = Vector((f_orig.x, f_orig.y, sg_z1)) + f_u * sg_x1 + n_out * 0.06
            fb3 = Vector((f_orig.x, f_orig.y, sg_z1)) + f_u * sg_x0 + n_out * 0.06
            ab.add_quad(fb0, fb1, fb2, fb3, u1, M_ANTH)
            # Centered crisp 4:1 German shop sign face (9 cm proud, zero distortion!)
            sp0 = Vector((f_orig.x, f_orig.y, sg_z0 + 0.03)) + f_u * sx0 + n_out * 0.09
            sp1 = Vector((f_orig.x, f_orig.y, sg_z0 + 0.03)) + f_u * sx1 + n_out * 0.09
            sp2 = Vector((f_orig.x, f_orig.y, sg_z1 - 0.03)) + f_u * sx1 + n_out * 0.09
            sp3 = Vector((f_orig.x, f_orig.y, sg_z1 - 0.03)) + f_u * sx0 + n_out * 0.09
            ab.add_quad(sp0, sp1, sp2, sp3, [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], M_SIGN)

            # Recessed commercial entrance door + shop display windows (THA-7 office kind)
            dx0 = f_span * 0.5 - 0.72
            dx1 = f_span * 0.5 + 0.72
            add_recessed_door_unit(
                ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                x0=dx0, x1=dx1, z0=z_plinth, z1=min(sg_z0 - 0.08, z_plinth + 2.25),
                mat_door=M_ENT_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, mat_step=M_PLINTH_CONC,
            )
            # Flanking shop display windows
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

        # Dedicated entrance + stairwell shaft on apartment blocks & house fronts
        has_stairwell = (is_front and role == "apartment_block" and n_floors >= 2 and n_cols >= 3)
        has_house_entry = (is_front and role == "hessian_house" and start_fl == 0)

        for fl in range(start_fl, n_floors):
            zf0 = z_plinth + fl * act_sh
            win_z0 = zf0 + 0.86
            win_z1 = min(z_eave - 0.28, zf0 + act_sh - 0.34)
            if win_z1 - win_z0 < 0.85:
                continue

            for ci in range(n_cols):
                cx_bay = margin + (ci + 0.5) * col_step
                # Entrance door on ground floor center bay
                if fl == 0 and ci == ent_col and (has_stairwell or has_house_entry):
                    dw = 1.48 if role == "apartment_block" else 1.18
                    add_recessed_door_unit(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - dw * 0.5, x1=cx_bay + dw * 0.5,
                        z0=z_plinth, z1=min(zf0 + act_sh - 0.22, z_plinth + 2.22),
                        mat_door=M_ENT_DOOR, mat_frame=M_ANTH, mat_canopy=M_ANTH, mat_step=M_PLINTH_CONC,
                    )
                    continue

                # Upper stairwell shaft on apartment blocks: opaque SpandrelPanelDE lower Bruestung + upper THA-7 glass!
                if has_stairwell and fl >= 1 and ci == ent_col:
                    sw = min(1.85, col_step * 0.68)
                    twk.add_tha7_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - sw * 0.5, x1=cx_bay + sw * 0.5,
                        z0=zf0 + 0.12, z1=min(z_eave - 0.22, zf0 + act_sh - 0.14),
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                        seed=seed + f_idx * 17, floor_idx=fl, col_idx=ci, kind="stairwell",
                        depth=0.16, has_sill=False, mode="surface",
                        spandrel_mat=M_SPANDREL, frame_mat=M_ANTH,
                    )
                    continue

                # Balcony modules on courtyard/rear upper floors of apartment blocks (and select large houses)
                wants_balcony = (
                    is_rear and is_long and fl >= 1
                    and (
                        (role == "apartment_block" and (ci % 2 == 0))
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
                    # Tall French balcony door window via THA-7 kit
                    dw_b = min(1.55, bw * 0.58)
                    twk.add_tha7_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - dw_b * 0.5, x1=cx_bay + dw_b * 0.5,
                        z0=zf0 + 0.05, z1=min(z_eave - 0.28, zf0 + act_sh - 0.32),
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=None,
                        seed=seed + f_idx * 23, floor_idx=fl, col_idx=ci, kind="balcony",
                        depth=0.15, has_sill=False, mode="surface", frame_mat=M_WHITE,
                    )
                    continue

                # Skip sparse gable-end columns occasionally for authentic Hessian house asymmetry
                if not is_long and n_cols >= 3 and ci == 1 and _h01(seed, 61 + fl) < 0.30:
                    continue

                # Standard THA-7 recessed German residential window + sloped aluminum Fensterbank sill
                is_bath = (not is_long and ci == n_cols - 1 and _h01(seed, 71 + fl) < 0.45)
                win_w = 0.84 if is_bath else min(1.85 if role == "apartment_block" else 1.52, col_step * 0.58)
                if is_front and role in ("apartment_block", "village_mixed"):
                    twk.add_tha7_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - win_w * 0.5, x1=cx_bay + win_w * 0.5,
                        z0=win_z0, z1=win_z1,
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                        seed=seed + f_idx * 37, floor_idx=fl, col_idx=ci,
                        kind=("bath" if is_bath else "residential"),
                        depth=0.16, has_sill=True, mode="surface", frame_mat=M_WHITE,
                    )
                else:
                    add_tha7_compact_recessed_window(
                        ab, origin=Vector((f_orig.x, f_orig.y, 0.0)), u_dir=f_u,
                        x0=cx_bay - win_w * 0.5, x1=cx_bay + win_w * 0.5,
                        z0=win_z0, z1=win_z1,
                        win_mat=M_WIN, reveal_mat=M_WHITE, sill_mat=M_GALV,
                        seed=seed + f_idx * 37, floor_idx=fl, col_idx=ci,
                        kind=("bath" if is_bath else "residential"),
                        has_sill=True,
                    )


# ==============================================================================
# AUTHENTIC INNER COURTYARDS (INNENHOEFE) — 0 LIVE ROAD COVERING, 0 TREES!
# ==============================================================================
def build_courtyard(ab, c, terrain: GridTerrain):
    """
    Builds a terrain-conforming German inner courtyard (Innenhof) with:
      - Paved asphalt / Verbundpflaster pad + granite curb skirt (zero floating on hills!)
      - Parking stalls with crisp white painted stall lines & concrete wheel stops
      - Verbundpflaster courtyard footpath
      - Low architectural hedges (0.90 m, 0 baked trees!) & anthracite courtyard fences
      - Optional galvanized bicycle shelter (Fahrradunterstand) & German Muelltonnenbox trash shelter
    """
    cx_w, cz_w = float(c["cx"]), float(c["cz"])
    ux_w, uz_w = float(c["ux"]), float(c["uz"])
    vx_w, vz_w = float(c["vx"]), float(c["vz"])
    L = float(c["len"])
    W = float(c["wid"])
    hl, hw = L * 0.5, W * 0.5

    # Local right-handed basis (u_l, v_l, +Z): ALWAYS preserve v_l pointing AWAY from framing garage/house!
    # Flip u_l (never v_l) when needed so -hw stays the open garage/house side and +hw stays the far parking/hedge side!
    u_l = Vector((ux_w, -uz_w, 0.0)).normalized()
    v_l = Vector((vx_w, -vz_w, 0.0)).normalized()
    if u_l.x * v_l.y - u_l.y * v_l.x < 0.0:
        u_l = -u_l
        ux_w, uz_w = -ux_w, -uz_w

    def local_pt(fu, fv, dz=0.0):
        wx = cx_w + ux_w * fu + vx_w * fv
        wz = cz_w + uz_w * fu + vz_w * fv
        bx, by = terrain.to_local_xy(wx, wz)
        bz = terrain.local_z(wx, wz, extra=dz)
        return Vector((bx, by, bz))

    mat_pad = M_CY_ASPHALT if c["paving"] == "asphalt" else M_CY_PAVER
    pad_dz = 0.045

    # 1. Subdivided 3x3 terrain-conforming paved courtyard pad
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
            u0, u1 = (iu / nu) * (L / 2.5), ((iu + 1) / nu) * (L / 2.5)
            v0, v1 = (iv / nv) * (W / 2.5), ((iv + 1) / nv) * (W / 2.5)
            ab.add_quad(
                grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu],
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_pad,
            )

    # Granite/concrete perimeter retaining curb skirt (-0.85 m downward so ZERO floating edge on hills!)
    skirt = 0.85
    u1 = [(0,0),(1,0),(1,1),(0,1)]
    for iu in range(nu):
        # South edge (-hw)
        p0, p1 = grid[0][iu], grid[0][iu + 1]
        ab.add_quad(p0 - Vector((0,0,skirt)), p1 - Vector((0,0,skirt)), p1, p0, u1, M_PLINTH_CONC)
        # North edge (+hw)
        q0, q1 = grid[nv][iu + 1], grid[nv][iu]
        ab.add_quad(q0 - Vector((0,0,skirt)), q1 - Vector((0,0,skirt)), q1, q0, u1, M_PLINTH_CONC)
    for iv in range(nv):
        # East edge (+hl)
        p0, p1 = grid[iv][nu], grid[iv + 1][nu]
        ab.add_quad(p0 - Vector((0,0,skirt)), p1 - Vector((0,0,skirt)), p1, p0, u1, M_PLINTH_CONC)
        # West edge (-hl)
        q0, q1 = grid[iv + 1][0], grid[iv][0]
        ab.add_quad(q0 - Vector((0,0,skirt)), q1 - Vector((0,0,skirt)), q1, q0, u1, M_PLINTH_CONC)

    # 2. Paved courtyard footpath (Verbundpflaster, 1.35 m wide along -hw house edge; skipped on garage_court so apron stays clear!)
    if c.get("kind") != "garage_court":
        fp_v0 = -hw + 0.15
        fp_v1 = min(hw - 0.15, fp_v0 + 1.35)
        for iu in range(nu):
            fu0 = -hl + 0.15 + (L - 0.30) * (iu / nu)
            fu1 = -hl + 0.15 + (L - 0.30) * ((iu + 1) / nu)
            ab.add_quad(
                local_pt(fu0, fp_v0, pad_dz + 0.025), local_pt(fu1, fp_v0, pad_dz + 0.025),
                local_pt(fu1, fp_v1, pad_dz + 0.025), local_pt(fu0, fp_v1, pad_dz + 0.025),
                [(0,0),(1.5,0),(1.5,0.6),(0,0.6)], M_CY_PAVER,
            )

    # 3. Parking stalls along +hw edge: crisp 3-segment terrain-conforming white stall lines + concrete wheel stops!
    n_stalls = int(c.get("n_stalls", 0))
    reserve_trash = (c.get("kind") == "garage_court" and c.get("has_trash_enclosure", False) and L >= 8.5)
    if reserve_trash:
        n_stalls = min(n_stalls, max(2, int((L - 4.4) // 2.50)))
    if n_stalls >= 2 and W >= 6.8:
        stall_w = 2.50
        stall_d = min(4.50, W * 0.45)
        tot_sw = n_stalls * stall_w
        su_start = (-hl + 0.75) if reserve_trash else (-0.5 * tot_sw)
        sv_back = hw - 0.62
        sv_front = sv_back - stall_d
        lw = 0.12
        ldz = pad_dz + 0.026

        # White divider lines (3 terrain-conforming segments each so stripes never dip beneath sloped asphalt!)
        for si in range(n_stalls + 1):
            su = su_start + si * stall_w
            for sk in range(3):
                va = sv_front + (sv_back - sv_front) * (sk / 3.0)
                vb = sv_front + (sv_back - sv_front) * ((sk + 1) / 3.0)
                ab.add_quad(
                    local_pt(su - lw * 0.5, va, ldz),
                    local_pt(su + lw * 0.5, va, ldz),
                    local_pt(su + lw * 0.5, vb, ldz),
                    local_pt(su - lw * 0.5, vb, ldz),
                    u1, M_LINE_WHITE,
                )
        # Rear white curb bar (per-stall segmented for slope conformance)
        for si in range(n_stalls):
            ua = su_start + si * stall_w
            ub = ua + stall_w
            ab.add_quad(
                local_pt(ua, sv_back - lw, ldz),
                local_pt(ub, sv_back - lw, ldz),
                local_pt(ub, sv_back, ldz),
                local_pt(ua, sv_back, ldz),
                u1, M_LINE_WHITE,
            )
        # Precast concrete wheel stops (Radstopper) inside every stall
        for si in range(n_stalls):
            sc_u = su_start + (si + 0.5) * stall_w
            sc_v = sv_back - 0.65
            p_ws = local_pt(sc_u, sc_v, pad_dz)
            ab.add_obb_box(
                p_ws.x, p_ws.y, p_ws.z - 0.04, p_ws.z + 0.13,
                u_l.x, u_l.y, v_l.x, v_l.y, 0.85, 0.085, M_PLINTH_CONC, M_PLINTH_CONC,
            )

    # 4. Low architectural privacy hedges (0.90 m tall, 0 baked trees!) along +hw back border & -hl side
    hedge_h = 0.88
    hedge_w = 0.52
    # Back hedge strip behind parking stalls (segmented for slope conformance)
    n_hseg = max(2, int(round(L / 4.0)))
    for hi in range(n_hseg):
        fu = -hl + (hi + 0.5) * (L / n_hseg)
        seg_hl = (L / n_hseg) * 0.49
        ph = local_pt(fu, hw - 0.28, pad_dz)
        ab.add_obb_box(
            ph.x, ph.y, ph.z - 0.35, ph.z + hedge_h,
            u_l.x, u_l.y, v_l.x, v_l.y, seg_hl, hedge_w * 0.5, M_HEDGE, M_HEDGE, uv_scale=1.2,
        )

    # Anthracite courtyard fence along -hl side edge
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

    # 5. Trash bin enclosure (Muelltonnenbox) at (+hl - 1.75, +hw - 1.25) opening inward toward courtyard (-v)!
    if c.get("has_trash_enclosure", False) and L >= 8.5:
        tu = hl - 1.85
        tv = (hw - 1.35) if c.get("kind") == "garage_court" else (-hw + 1.15)
        back_sign = 1.0 if c.get("kind") == "garage_court" else -1.0
        pt_c = local_pt(tu, tv, pad_dz)
        # Timber/anthracite 3-sided shelter (back wall + left/right walls + dark anthracite roof canopy)
        p_back = local_pt(tu, tv + back_sign * 0.58, pad_dz)
        ab.add_obb_box(p_back.x, p_back.y, p_back.z - 0.30, p_back.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 1.50, 0.05, M_TIMBER, M_ANTH)
        p_l = local_pt(tu - 1.48, tv, pad_dz)
        p_r = local_pt(tu + 1.48, tv, pad_dz)
        ab.add_obb_box(p_l.x, p_l.y, p_l.z - 0.30, p_l.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 0.05, 0.58, M_TIMBER, M_ANTH)
        ab.add_obb_box(p_r.x, p_r.y, p_r.z - 0.30, p_r.z + 1.38, u_l.x, u_l.y, v_l.x, v_l.y, 0.05, 0.58, M_TIMBER, M_ANTH)
        # Dark anthracite roof canopy over bins
        ab.add_obb_box(pt_c.x, pt_c.y, pt_c.z + 1.36, pt_c.z + 1.46, u_l.x, u_l.y, v_l.x, v_l.y, 1.58, 0.68, M_ANTH, M_ANTH)
        # 4 German wheelie bins (Restmuell grey, Gelbe Tonne yellow, Papier blue, Bio brown)
        for bi, bmat in enumerate((M_BIN_GREY, M_BIN_YEL, M_BIN_BLUE, M_BIN_BRN)):
            bu = tu - 1.02 + bi * 0.68
            pb = local_pt(bu, tv + back_sign * 0.06, pad_dz)
            ab.add_obb_box(pb.x, pb.y, pb.z, pb.z + 0.96, u_l.x, u_l.y, v_l.x, v_l.y, 0.25, 0.30, M_BIN_GREY, bmat)
            # Colored lid
            ab.add_obb_box(pb.x, pb.y, pb.z + 0.96, pb.z + 1.05, u_l.x, u_l.y, v_l.x, v_l.y, 0.27, 0.32, bmat, bmat)

    # 6. Galvanized bicycle shelter (Fahrradunterstand) at (-hl + 2.45, -hw + 1.35)
    if c.get("has_bike_shelter", False) and L >= 10.8:
        bu_c = -hl + 2.45
        bv_c = -hw + 1.35
        pb_c = local_pt(bu_c, bv_c, pad_dz)
        sh_hl, sh_hw, sh_h = 1.85, 0.98, 2.18
        # 4 galvanized steel corner posts
        for su_s in (-sh_hl + 0.10, sh_hl - 0.10):
            for sv_s in (-sh_hw + 0.10, sh_hw - 0.10):
                pp = local_pt(bu_c + su_s, bv_c + sv_s, pad_dz)
                ab.add_obb_box(pp.x, pp.y, pp.z - 0.25, pp.z + sh_h, u_l.x, u_l.y, v_l.x, v_l.y, 0.04, 0.04, M_GALV, M_GALV)
        # Sloped anthracite canopy roof (dark matte anthracite top, no blown-out specular glare!)
        ab.add_obb_box(pb_c.x, pb_c.y, pb_c.z + sh_h - 0.06, pb_c.z + sh_h + 0.08, u_l.x, u_l.y, v_l.x, v_l.y, sh_hl + 0.16, sh_hw + 0.16, M_ANTH, M_ANTH)
        # 4 galvanized U-hoop bike stands (Anlehnbuegel: twin legs + top bar)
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
def verify_glb_strict(glb_path, max_mb=3.45):
    sz = os.path.getsize(glb_path)
    mb = sz / (1024.0 * 1024.0)
    assert mb <= max_mb, f"FAIL size: {glb_path} is {mb:.2f} MiB > {max_mb} MiB"
    raw = open(glb_path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    jtxt = raw[20 : 20 + jlen].decode("utf-8")
    # 0 Cyrillic check in JSON metadata
    for ch in jtxt:
        assert not ("\u0400" <= ch <= "\u04ff"), f"Cyrillic character detected in {glb_path}"
    gltf = json.loads(jtxt)
    for k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"
    # Check every image bufferView: 0 WebP, 0 SOF2 progressive JPEG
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
    # Verify THA7WindowAtlasDE present and ZERO unwanted emissive factors on non-glass materials
    mat_names = [m.get("name", "") for m in gltf.get("materials", [])]
    assert "THA7WindowAtlasDE" in mat_names, f"Missing THA7WindowAtlasDE in {glb_path}"
    for m in gltf.get("materials", []):
        ef = m.get("emissiveFactor", [0, 0, 0])
        assert max(ef) == 0.0, f"Unexpected baked emissiveFactor {ef} on {m.get('name')}"
    return sz, len(gltf.get("materials", [])), len(gltf.get("images", []))


def build_sector(sec):
    sid = sec["id"]
    clear_scene()
    mats = build_materials()
    ab = ArchMeshBuilder()
    terrain = GridTerrain(sec["terrain_grid"], sec["anchor"][0], sec["anchor"][1], sec["anchor_y"])

    for b in sec["buildings"]:
        build_building(ab, b, terrain, sec["fachwerk_prob"])
    for c in sec["courtyards"]:
        build_courtyard(ab, c, terrain)

    mesh = bpy.data.meshes.new(sid + "_Mesh")
    ab.bm.to_mesh(mesh)
    ab.bm.free()

    # Remap only actually used materials cleanly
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

    raw_glb = os.path.join(OUT_LOCAL, f"{sid}_raw.glb")
    out_local = os.path.join(OUT_LOCAL, f"{sid}.glb")
    out_game = os.path.join(OUT_GAME, f"{sid}.glb")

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

    # Compact to strict <= 3.45 MiB baseline JPEG (keep THA-7 window atlas crisp at 1024 px!)
    q_try = [80, 76, 72]
    comp_ok = False
    for q in q_try:
        try:
            _, out_sz = fsu.compact_and_validate_glb(
                raw_glb, out_local, max_mb=3.45, max_opaque_side=1024, max_alpha_side=1024, jpeg_quality=q,
            )
            comp_ok = True
            break
        except AssertionError:
            continue
    if not comp_ok:
        # Fallback: reduce non-window textures slightly via max_opaque_side=512 if extremely dense
        fsu.compact_and_validate_glb(
            raw_glb, out_local, max_mb=3.45, max_opaque_side=512, max_alpha_side=512, jpeg_quality=76,
        )

    # Atomic copy to deployed docs/game_assets/landmarks/
    tmp_dst = out_game + ".tmp"
    with open(out_local, "rb") as fi, open(tmp_dst, "wb") as fo:
        fo.write(fi.read())
    os.replace(tmp_dst, out_game)
    if os.path.exists(raw_glb):
        os.remove(raw_glb)

    sz, nmats, nimgs = verify_glb_strict(out_game, max_mb=3.45)
    print(
        f"  [OK] {sid:42s} | {sz / (1024.0 * 1024.0):4.2f} MiB | tris={tris:6d} "
        f"| bldgs={len(sec['buildings']):3d} | courts={len(sec['courtyards']):2d} | mats={nmats:2d} imgs={nimgs:2d}",
        flush=True,
    )
    return {"id": sid, "size_bytes": sz, "tris": tris, "mats": nmats, "imgs": nimgs}


def main():
    print("=== Building 5 Baunatal East & South Ring Sector GLBs (DriveSim 3.0.0) ===", flush=True)
    data = json.load(open(DATA_JSON, "r", encoding="utf-8"))
    results = []
    for sec in data["sectors"]:
        results.append(build_sector(sec))
    print("=== ALL 5 SECTOR GLBS BUILT, COMPACTED & VERIFIED ===", flush=True)
    for r in results:
        print(f"  {r['id']}.glb : {r['size_bytes'] / (1024.0 * 1024.0):.2f} MiB ({r['tris']} tris)")


if __name__ == "__main__":
    main()
