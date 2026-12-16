#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kassel East Bank (Bettenhausen, Forstfeld, Lindenberg, Waldau & Unterneustadt)
3D Sector Builder — DriveSim: Your Streets 3.0.0.

Builds & deploys 5 compact, photorealistic, strictly disjoint East Bank sector GLBs
(each <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 baked trees, 0 live road covering, 0 Cyrillic):
  1. kassel_eastbank_bettenhausen_leipziger.glb
  2. kassel_eastbank_forstfeld_lindenberg.glb
  3. kassel_eastbank_waldau_village_park.glb
  4. kassel_eastbank_unterneustadt_fulda.glb
  5. kassel_eastbank_sandershausen_corridor.glb

Run exclusively via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/kassel_eastbank_bettenhausen_v300/build_kassel_eastbank_sectors.py
"""

import io
import json
import math
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Vector

WORK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_eastbank_bettenhausen_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
FSB_UTILS_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _d in (WORK_DIR, SHARED_DIR, FSB_UTILS_DIR, "/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_d) and _d not in sys.path:
        sys.path.insert(0, _d)

from PIL import Image
import tha7_window_kit as twk

DATA_JSON = os.path.join(WORK_DIR, "kassel_eastbank_data.json")
TEX_DIR = os.path.join(WORK_DIR, "textures")
EXP_DIR = os.path.join(WORK_DIR, "exports")
GAME_LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(GAME_LM_DIR, exist_ok=True)


# ==============================================================================
# MATERIAL SLOTS (SHARED COMPACT PALETTE — ZERO CYRILLIC, ZERO TREE TOKENS)
# ==============================================================================
MAT_SANDSTONE_WARM   = 0
MAT_SANDSTONE_RUSTIC = 1
MAT_STUCCO_CREAM     = 2
MAT_STUCCO_OCHRE     = 3
MAT_STUCCO_ROSE      = 4
MAT_STUCCO_SAGE      = 5
MAT_STUCCO_GREY      = 6
MAT_STUCCO_WHITE     = 7
MAT_BRICK_RED        = 8
MAT_SLATE_ROOF       = 9
MAT_CLAY_ROOF        = 10
MAT_CONCRETE         = 11
MAT_GRANITE          = 12
MAT_COBBLE           = 13
MAT_PAVERS           = 14
MAT_ASPHALT          = 15
MAT_SOIL             = 16
MAT_THA7_WIN         = 17   # THA7WindowAtlasDE (glass-only night emission!)
MAT_SPANDREL         = 18   # SpandrelPanelDE (opaque dark anthracite, strictly 0 glow!)
MAT_GARAGE_DOOR      = 19   # GarageDoorSteelDE (opaque matte ribbed steel, strictly 0 glow!)
MAT_SHOP_GLASS       = 20   # ShopfrontGlassDE (ground-floor Erdgeschoss display windows)
MAT_SIGN_FASCIA      = 21   # EastBankFasciaBoardsDE (German retail & P INNENHOF signage)
MAT_TRIM_STONE       = 22   # Sandstone cornice / sill / window lintel trim
MAT_ANTHRACITE       = 23   # Dark anthracite metal (balustrades, frames, awnings, fascia)
MAT_GALV             = 24   # Galvanized steel (window sills, bike racks, sign posts)
MAT_WOOD_DOOR        = 25   # Warm dark timber house doors & courtyard bench slats
MAT_AWNING_GREEN     = 26   # Deep forest-green shopfront awning canvas
MAT_AWNING_BURGUNDY  = 27   # Burgundy/bordeaux shopfront awning canvas
MAT_MARKING_WHITE    = 28   # Crisp matte thermoplastic white parking bay lines
MAT_COPPER_PATINA    = 29   # Aged Kassel zinc/copper Erker hood & dormer cap

MAT_NAME_TO_IDX = {
    "sandstone_warm":    MAT_SANDSTONE_WARM,
    "sandstone_rustic":  MAT_SANDSTONE_RUSTIC,
    "stucco_cream":      MAT_STUCCO_CREAM,
    "stucco_ochre":      MAT_STUCCO_OCHRE,
    "stucco_rose":       MAT_STUCCO_ROSE,
    "stucco_sage":       MAT_STUCCO_SAGE,
    "stucco_grey":       MAT_STUCCO_GREY,
    "stucco_white":      MAT_STUCCO_WHITE,
    "brick_red":         MAT_BRICK_RED,
    "slate_roof":        MAT_SLATE_ROOF,
    "clay_roof":         MAT_CLAY_ROOF,
    "concrete_plinth":   MAT_CONCRETE,
    "granite_plinth":    MAT_GRANITE,
    "courtyard_cobble":  MAT_COBBLE,
    "courtyard_pavers":  MAT_PAVERS,
    "courtyard_asphalt": MAT_ASPHALT,
    "anthracite_metal":  MAT_ANTHRACITE,
}


def _sign_cell_uv(col, row_from_top):
    u0 = col * 0.25 + 0.004
    u1 = (col + 1) * 0.25 - 0.004
    v1 = 1.0 - row_from_top * 0.25 - 0.008
    v0 = 1.0 - (row_from_top + 1) * 0.25 + 0.008
    return (u0, v0, u1, v1)


RETAIL_SIGN_CELLS = [_sign_cell_uv(c, r) for r in range(3) for c in range(4)]
PARKING_SIGN_UV = _sign_cell_uv(3, 3)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_packed_img(path, img_name, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=False)
    img.name = img_name
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    img.pack()
    return img


def make_pbr_mat(name, diff_fn, nor_fn=None, roughness=0.84, metallic=0.0, spec=0.25, normal_str=0.48):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_packed_img(os.path.join(TEX_DIR, diff_fn), os.path.splitext(diff_fn)[0], "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_fn is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = _load_packed_img(os.path.join(TEX_DIR, nor_fn), os.path.splitext(nor_fn)[0], "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid_mat(name, rgb, roughness=0.72, metallic=0.0, spec=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def create_material_palette():
    mats = [None] * 30
    mats[MAT_SANDSTONE_WARM]   = make_pbr_mat("EastBankSandstoneWarm", "eb_sandstone_warm_diff.jpg", "eb_sandstone_warm_nor.jpg", roughness=0.86, spec=0.20, normal_str=0.52)
    mats[MAT_SANDSTONE_RUSTIC] = make_pbr_mat("EastBankSandstoneRustic", "eb_sandstone_rustic_diff.jpg", None, roughness=0.88, spec=0.18)
    mats[MAT_STUCCO_CREAM]     = make_pbr_mat("EastBankStuccoCream", "eb_stucco_cream.jpg", None, roughness=0.90, spec=0.14)
    mats[MAT_STUCCO_OCHRE]     = make_pbr_mat("EastBankStuccoOchre", "eb_stucco_ochre.jpg", None, roughness=0.90, spec=0.14)
    mats[MAT_STUCCO_ROSE]      = make_pbr_mat("EastBankStuccoRose", "eb_stucco_rose.jpg", None, roughness=0.90, spec=0.14)
    mats[MAT_STUCCO_SAGE]      = make_pbr_mat("EastBankStuccoSage", "eb_stucco_sage.jpg", None, roughness=0.90, spec=0.14)
    mats[MAT_STUCCO_GREY]      = make_pbr_mat("EastBankStuccoGrey", "eb_stucco_grey.jpg", None, roughness=0.89, spec=0.16)
    mats[MAT_STUCCO_WHITE]     = make_pbr_mat("EastBankStuccoWhite", "eb_stucco_white.jpg", None, roughness=0.89, spec=0.16)
    mats[MAT_BRICK_RED]        = make_pbr_mat("EastBankBrickKlinker", "eb_brick_red_diff.jpg", "eb_brick_red_nor.jpg", roughness=0.86, spec=0.22, normal_str=0.55)
    mats[MAT_SLATE_ROOF]       = make_pbr_mat("EastBankSlateRoof", "eb_slate_roof_diff.jpg", "eb_slate_roof_nor.jpg", roughness=0.72, spec=0.34, normal_str=0.52)
    mats[MAT_CLAY_ROOF]        = make_pbr_mat("EastBankClayRoof", "eb_clay_roof_diff.jpg", None, roughness=0.78, spec=0.26)
    mats[MAT_CONCRETE]         = make_pbr_mat("EastBankConcretePlinth", "eb_concrete_diff.jpg", None, roughness=0.88, spec=0.16)
    mats[MAT_GRANITE]          = make_pbr_mat("EastBankGraniteTrim", "eb_granite_diff.jpg", None, roughness=0.74, spec=0.30)
    mats[MAT_COBBLE]           = make_pbr_mat("InnenhofCobblestone", "eb_courtyard_cobble_diff.jpg", "eb_courtyard_cobble_nor.jpg", roughness=0.84, spec=0.24, normal_str=0.55)
    mats[MAT_PAVERS]           = make_pbr_mat("InnenhofPaversDE", "eb_courtyard_pavers_diff.jpg", None, roughness=0.86, spec=0.20)
    mats[MAT_ASPHALT]          = make_pbr_mat("InnenhofAsphaltDE", "eb_courtyard_asphalt_diff.jpg", None, roughness=0.88, spec=0.18)
    mats[MAT_SOIL]             = make_pbr_mat("PlanterSoilDE", "eb_soil_diff.jpg", None, roughness=0.95, spec=0.08)

    # Mandatory DriveSim 3.0.0 THA-7 Glass-Only Window Kit + strictly opaque SpandrelPanelDE + GarageDoorSteelDE!
    mats[MAT_THA7_WIN]         = twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.24, spec=0.62)
    mats[MAT_SPANDREL]         = twk.make_spandrel_material("SpandrelPanelDE")
    mats[MAT_GARAGE_DOOR]      = make_pbr_mat("GarageDoorSteelDE", "eb_garage_door_steel_de.jpg", None, roughness=0.48, metallic=0.16, spec=0.38)
    mats[MAT_SHOP_GLASS]       = make_pbr_mat("ShopfrontGlassDE", "eb_shopfront_glass_de.jpg", None, roughness=0.20, metallic=0.05, spec=0.68)
    mats[MAT_SIGN_FASCIA]      = make_pbr_mat("EastBankFasciaBoardsDE", "eb_fascia_boards_de.jpg", None, roughness=0.44, spec=0.40)
    mats[MAT_SIGN_FASCIA].node_tree.nodes["Image Texture"].image.name = "eb_fascia_boards_de"

    mats[MAT_TRIM_STONE]       = make_solid_mat("EastBankStoneCornice", (0.78, 0.73, 0.64), roughness=0.82, spec=0.22)
    mats[MAT_ANTHRACITE]       = make_solid_mat("AnthraciteSteelDE", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.28, spec=0.42)
    mats[MAT_GALV]             = make_solid_mat("GalvanizedMetalDE", (0.52, 0.55, 0.57), roughness=0.36, metallic=0.76, spec=0.50)
    mats[MAT_WOOD_DOOR]        = make_solid_mat("GruenderzeitWoodDE", (0.24, 0.15, 0.10), roughness=0.62, spec=0.30)
    mats[MAT_AWNING_GREEN]     = make_solid_mat("ShopAwningGreen", (0.09, 0.25, 0.16), roughness=0.86, spec=0.14)
    mats[MAT_AWNING_BURGUNDY]  = make_solid_mat("ShopAwningBurgundy", (0.36, 0.09, 0.11), roughness=0.86, spec=0.14)
    mats[MAT_MARKING_WHITE]    = make_solid_mat("ParkingLineWhiteDE", (0.88, 0.88, 0.85), roughness=0.78, spec=0.16)
    mats[MAT_COPPER_PATINA]    = make_solid_mat("EastBankZincPatina", (0.30, 0.36, 0.34), roughness=0.48, metallic=0.48, spec=0.44)
    return mats


# ==============================================================================
# COMPACT FAST BMESH ARCHITECTURAL BUILDER
# ==============================================================================
class ArchBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx):
        pts = [Vector(p0), Vector(p1), Vector(p2), Vector(p3)]
        if (pts[1] - pts[0]).length < 1e-4 or (pts[2] - pts[1]).length < 1e-4:
            return
        try:
            vs = [self.bm.verts.new(p) for p in pts]
            f = self.bm.faces.new(vs)
            f.material_index = int(mat_idx)
            for loop, uv in zip(f.loops, uvs):
                loop[self.uv_layer].uv = uv
        except ValueError:
            pass

    def add_tri(self, p0, p1, p2, uvs, mat_idx):
        pts = [Vector(p0), Vector(p1), Vector(p2)]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).length < 1e-5:
            return
        try:
            vs = [self.bm.verts.new(p) for p in pts]
            f = self.bm.faces.new(vs)
            f.material_index = int(mat_idx)
            for loop, uv in zip(f.loops, uvs):
                loop[self.uv_layer].uv = uv
        except ValueError:
            pass

    def add_poly_cap(self, pts_3d, mat_idx, uv_scale=4.0, flip=False):
        if len(pts_3d) < 3:
            return
        seq = list(reversed(pts_3d)) if flip else list(pts_3d)
        try:
            vs = [self.bm.verts.new(Vector(p)) for p in seq]
            f = self.bm.faces.new(vs)
            f.material_index = int(mat_idx)
            for loop, p in zip(f.loops, seq):
                loop[self.uv_layer].uv = (p.x / uv_scale, p.y / uv_scale)
        except ValueError:
            pass

    def add_oriented_box(self, cx, cy, z0, z1, u_vec, v_vec, half_u, half_v, mat_idx, uv_scale=3.0, top_mat=None):
        u = Vector((u_vec.x, u_vec.y, 0.0)).normalized()
        v = Vector((v_vec.x, v_vec.y, 0.0)).normalized()
        if u.x * v.y - u.y * v.x < 0.0:
            v = -v
        ctr = Vector((cx, cy, 0.0))
        c0 = ctr - u * half_u - v * half_v
        c1 = ctr + u * half_u - v * half_v
        c2 = ctr + u * half_u + v * half_v
        c3 = ctr - u * half_u + v * half_v
        corners = [c0, c1, c2, c3]
        h = z1 - z0
        if h <= 1e-4:
            return
        lu = 2.0 * half_u / uv_scale
        lv = 2.0 * half_v / uv_scale
        lh = h / uv_scale
        for i in range(4):
            a = corners[i]
            b = corners[(i + 1) % 4]
            s = lu if (i % 2 == 0) else lv
            self.add_quad(
                Vector((a.x, a.y, z0)), Vector((b.x, b.y, z0)),
                Vector((b.x, b.y, z1)), Vector((a.x, a.y, z1)),
                [(0.0, 0.0), (s, 0.0), (s, lh), (0.0, lh)],
                mat_idx,
            )
        tm = mat_idx if top_mat is None else top_mat
        self.add_quad(
            Vector((c0.x, c0.y, z1)), Vector((c1.x, c1.y, z1)),
            Vector((c2.x, c2.y, z1)), Vector((c3.x, c3.y, z1)),
            [(0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)],
            tm,
        )

    def add_wall_strip(self, p0_xy, p1_xy, z0, z1, mat_idx, uv_scale=4.0, v_off=0.0):
        dx = p1_xy.x - p0_xy.x
        dy = p1_xy.y - p0_xy.y
        elen = math.hypot(dx, dy)
        if elen < 0.05 or z1 - z0 < 0.02:
            return
        u1 = elen / uv_scale
        v0 = v_off / uv_scale
        v1 = (v_off + (z1 - z0)) / uv_scale
        self.add_quad(
            Vector((p0_xy.x, p0_xy.y, z0)),
            Vector((p1_xy.x, p1_xy.y, z0)),
            Vector((p1_xy.x, p1_xy.y, z1)),
            Vector((p0_xy.x, p0_xy.y, z1)),
            [(0.0, v0), (u1, v0), (u1, v1), (0.0, v1)],
            mat_idx,
        )

    def to_object(self, name, mats):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        used = sorted(set(f.material_index for f in self.bm.faces))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        for f in self.bm.faces:
            f.material_index = remap[f.material_index]
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        for old_i in used:
            obj.data.materials.append(mats[old_i])
        mesh.update()
        return obj


def world_to_local_xy(wx, wz, ax, az):
    return Vector((wx - ax, -(wz - az), 0.0))


def offset_polygon_xy(pts_2d, offset_dist):
    n = len(pts_2d)
    out = []
    for i in range(n):
        p_prev = pts_2d[(i - 1) % n]
        p_cur = pts_2d[i]
        p_next = pts_2d[(i + 1) % n]
        e1 = p_cur - p_prev
        e2 = p_next - p_cur
        l1 = math.hypot(e1.x, e1.y)
        l2 = math.hypot(e2.x, e2.y)
        if l1 < 1e-4 or l2 < 1e-4:
            out.append(p_cur.copy())
            continue
        n1 = Vector((e1.y / l1, -e1.x / l1, 0.0))
        n2 = Vector((e2.y / l2, -e2.x / l2, 0.0))
        bis = n1 + n2
        bl = bis.length
        if bl < 1e-4:
            out.append(p_cur + n1 * offset_dist)
        else:
            bis /= bl
            denom = max(0.55, bis.dot(n1))
            step = max(-3.5, min(3.5, offset_dist / denom))
            out.append(p_cur + bis * step)
    return out


# ==============================================================================
# ARCHITECTURAL COMPONENT BUILDERS
# ==============================================================================
def add_cornice_band(ab, p0, p1, z0, z1, proj, mat_idx, uv_scale=3.0):
    dv = p1 - p0
    elen = dv.length
    if elen < 0.35:
        return
    u = dv / elen
    n_out = Vector((u.y, -u.x, 0.0))
    a0 = p0 - n_out * 0.02
    a1 = p1 - n_out * 0.02
    b0 = p0 + n_out * proj
    b1 = p1 + n_out * proj
    su = elen / uv_scale
    sh = (z1 - z0) / uv_scale
    sp = proj / uv_scale
    ab.add_quad(
        Vector((b0.x, b0.y, z0)), Vector((b1.x, b1.y, z0)),
        Vector((b1.x, b1.y, z1)), Vector((b0.x, b0.y, z1)),
        [(0, 0), (su, 0), (su, sh), (0, sh)], mat_idx,
    )
    ab.add_quad(
        Vector((b0.x, b0.y, z1)), Vector((b1.x, b1.y, z1)),
        Vector((a1.x, a1.y, z1)), Vector((a0.x, a0.y, z1)),
        [(0, 0), (su, 0), (su, sp), (0, sp)], mat_idx,
    )
    ab.add_quad(
        Vector((a0.x, a0.y, z0)), Vector((a1.x, a1.y, z0)),
        Vector((b1.x, b1.y, z0)), Vector((b0.x, b0.y, z0)),
        [(0, 0), (su, 0), (su, sp), (0, sp)], mat_idx,
    )


def add_compact_tha7_window(
    ab, origin, u_dir, x0, x1, z0, z1, win_mat, reveal_mat, sill_mat,
    seed=101, floor_idx=0, col_idx=0, kind="residential",
    has_sill=True, spandrel_mat=None, frame_mat=None,
    n_bays_z=1, hero=True,
):
    """
    Photorealistic 3D recessed-shadow THA-7 German window using exact 4x2 UVs
    (`THA7WindowAtlasDE`, pixel-exact glass-only night emission) + opaque dark
    `SpandrelPanelDE` stairwell Bruestungen + projecting aluminum Fensterbank sill.
    """
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    v_up = Vector((0.0, 0.0, 1.0))
    n_out = Vector((u.y, -u.x, 0.0))
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.25 or h < 0.25:
        return

    def pt(x, z, out_d=0.0):
        return origin + u * x + v_up * z + n_out * out_d

    d_glass = 0.020
    d_rim = 0.095 if hero else 0.065

    bh = h / max(1, int(n_bays_z))
    for bz in range(max(1, int(n_bays_z))):
        ya = z0 + bz * bh
        yb = ya + bh
        if kind == "stairwell" and spandrel_mat is not None and bh >= 1.1:
            z_sp = ya + 0.38 * bh
            ab.add_quad(
                pt(x0, ya, d_glass), pt(x1, ya, d_glass), pt(x1, z_sp, d_glass), pt(x0, z_sp, d_glass),
                [(0, 0), (1, 0), (1, 1), (0, 1)], int(spandrel_mat),
            )
            vk = twk.pick_tha7_variant(seed, floor_idx + bz, col_idx, w, yb - z_sp, kind="stairwell")
            u0, v0, u1, v1 = twk.THA7_CELL_UVS[vk]
            ab.add_quad(
                pt(x0, z_sp, d_glass), pt(x1, z_sp, d_glass), pt(x1, yb, d_glass), pt(x0, yb, d_glass),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
            )
        else:
            vk = twk.pick_tha7_variant(seed, floor_idx + bz, col_idx, w, bh, kind=kind)
            u0, v0, u1, v1 = twk.THA7_CELL_UVS[vk]
            ab.add_quad(
                pt(x0, ya, d_glass), pt(x1, ya, d_glass), pt(x1, yb, d_glass), pt(x0, yb, d_glass),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
            )

    rm = int(frame_mat if frame_mat is not None else reveal_mat)
    if hero:
        # Projecting crown lintel & recessed reveal soffit (casts genuine shadow onto recessed glass!)
        ab.add_quad(
            pt(x0 - 0.07, z1, d_rim), pt(x1 + 0.07, z1, d_rim),
            pt(x1 + 0.07, z1 + 0.11, d_rim), pt(x0 - 0.07, z1 + 0.11, d_rim),
            [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], rm,
        )
        # Underside lintel soffit + left/right reveal jamb shadow cheeks
        ab.add_quad(
            pt(x0 - 0.04, z1, 0.0), pt(x1 + 0.04, z1, 0.0),
            pt(x1 + 0.04, z1, d_rim), pt(x0 - 0.04, z1, d_rim),
            [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], rm,
        )
        ab.add_quad(
            pt(x0, z0, d_rim), pt(x0, z0, 0.0),
            pt(x0, z1, 0.0), pt(x0, z1, d_rim),
            [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rm,
        )
        ab.add_quad(
            pt(x1, z0, 0.0), pt(x1, z0, d_rim),
            pt(x1, z1, d_rim), pt(x1, z1, 0.0),
            [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rm,
        )

    if has_sill and sill_mat is not None:
        sm = int(sill_mat)
        s_out = d_rim + 0.035
        ab.add_quad(
            pt(x0 - 0.04, z0 + 0.012, 0.0), pt(x0 - 0.04, z0 - 0.020, s_out),
            pt(x1 + 0.04, z0 - 0.020, s_out), pt(x1 + 0.04, z0 + 0.012, 0.0),
            [(0, 0), (0, 1), (1, 1), (1, 0)], sm,
        )


def add_gruenderzeit_erker(ab, origin, u_dir, x_ctr, erker_w, z_bot, z_top, proj, wall_mat, trim_mat, cap_mat, seed, floor_h, n_floors):
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = Vector((u.y, -u.x, 0.0))
    hw = erker_w * 0.5
    cx = origin.x + u.x * x_ctr + n_out.x * (proj * 0.5 - 0.03)
    cy = origin.y + u.y * x_ctr + n_out.y * (proj * 0.5 - 0.03)

    ab.add_oriented_box(cx, cy, z_bot, z_top, u, n_out, hw, proj * 0.5 + 0.03, wall_mat, uv_scale=3.6, top_mat=trim_mat)
    for s_off in (-hw * 0.68, hw * 0.68):
        kx = origin.x + u.x * (x_ctr + s_off) + n_out.x * (proj * 0.36)
        ky = origin.y + u.y * (x_ctr + s_off) + n_out.y * (proj * 0.36)
        ab.add_oriented_box(kx, ky, z_bot - 0.42, z_bot, u, n_out, 0.16, proj * 0.40, trim_mat, uv_scale=2.0)

    ab.add_oriented_box(cx, cy, z_bot - 0.04, z_bot + 0.14, u, n_out, hw + 0.09, proj * 0.5 + 0.09, trim_mat, uv_scale=2.4)
    ab.add_oriented_box(cx, cy, z_top - 0.06, z_top + 0.18, u, n_out, hw + 0.12, proj * 0.5 + 0.12, trim_mat, uv_scale=2.4)

    p_fl = Vector((origin.x + u.x * (x_ctr - hw - 0.10) + n_out.x * (proj + 0.10), origin.y + u.y * (x_ctr - hw - 0.10) + n_out.y * (proj + 0.10), z_top + 0.18))
    p_fr = Vector((origin.x + u.x * (x_ctr + hw + 0.10) + n_out.x * (proj + 0.10), origin.y + u.y * (x_ctr + hw + 0.10) + n_out.y * (proj + 0.10), z_top + 0.18))
    p_bl = Vector((origin.x + u.x * (x_ctr - hw - 0.10) - n_out.x * 0.04, origin.y + u.y * (x_ctr - hw - 0.10) - n_out.y * 0.04, z_top + 0.18))
    p_br = Vector((origin.x + u.x * (x_ctr + hw + 0.10) - n_out.x * 0.04, origin.y + u.y * (x_ctr + hw + 0.10) - n_out.y * 0.04, z_top + 0.18))
    p_rl = Vector((origin.x + u.x * (x_ctr - hw * 0.45) - n_out.x * 0.04, origin.y + u.y * (x_ctr - hw * 0.45) - n_out.y * 0.04, z_top + 1.05))
    p_rr = Vector((origin.x + u.x * (x_ctr + hw * 0.45) - n_out.x * 0.04, origin.y + u.y * (x_ctr + hw * 0.45) - n_out.y * 0.04, z_top + 1.05))
    ab.add_quad(p_fl, p_fr, p_rr, p_rl, [(0, 0), (1, 0), (0.8, 0.6), (0.2, 0.6)], cap_mat)
    ab.add_tri(p_bl, p_fl, p_rl, [(0, 0), (0.5, 0), (0.25, 0.6)], cap_mat)
    ab.add_tri(p_fr, p_br, p_rr, [(0, 0), (0.5, 0), (0.25, 0.6)], cap_mat)

    front_orig = Vector((origin.x + u.x * (x_ctr - hw) + n_out.x * proj, origin.y + u.y * (x_ctr - hw) + n_out.y * proj, 0.0))
    for fl in range(n_floors):
        wz0 = z_bot + fl * floor_h + 0.72
        wz1 = wz0 + min(1.62, floor_h - 1.15)
        if wz1 > z_top - 0.25:
            break
        n_w = 2 if erker_w >= 3.2 else 1
        margin = 0.28
        span = (erker_w - 2 * margin) / n_w
        for wi in range(n_w):
            wx0 = margin + wi * span + 0.12
            wx1 = margin + (wi + 1) * span - 0.12
            if wx1 - wx0 >= 0.75:
                add_compact_tha7_window(
                    ab, origin=front_orig, u_dir=u,
                    x0=wx0, x1=wx1, z0=wz0, z1=wz1,
                    win_mat=MAT_THA7_WIN, reveal_mat=trim_mat, sill_mat=MAT_GALV,
                    seed=seed + 71, floor_idx=fl + 1, col_idx=wi + 10,
                    kind="residential", has_sill=True, frame_mat=trim_mat, hero=True,
                )


def add_retail_plinth_details(ab, p0, p1, z_gnd, z_plinth, seed, is_gruenderzeit=True):
    """Ground-floor Erdgeschoss retail storefronts, fascia sign boards, awnings & timber house entrances."""
    dv = p1 - p0
    elen = dv.length
    if elen < 5.2 or z_plinth - z_gnd < 3.1:
        return
    u = dv / elen
    n_out = Vector((u.y, -u.x, 0.0))
    origin = Vector((p0.x, p0.y, 0.0))

    n_bays = max(1, min(3, int((elen - 2.4) // 3.6)))
    bay_span = (elen - 2.4) / n_bays
    awning_mat = MAT_AWNING_GREEN if (seed % 2 == 0) else MAT_AWNING_BURGUNDY

    su0, sv0, su1, sv1 = RETAIL_SIGN_CELLS[(seed // 3) % len(RETAIL_SIGN_CELLS)]
    sx0 = 0.70
    sx1 = min(elen - 2.2, sx0 + min(4.8, elen - 2.9))
    sz0 = z_gnd + 2.84
    sz1 = min(z_plinth - 0.16, sz0 + 0.56)
    if sx1 - sx0 >= 2.0 and sz1 - sz0 >= 0.35:
        d_s = 0.075
        q0 = origin + u * sx0 + n_out * d_s + Vector((0, 0, sz0))
        q1 = origin + u * sx1 + n_out * d_s + Vector((0, 0, sz0))
        q2 = origin + u * sx1 + n_out * d_s + Vector((0, 0, sz1))
        q3 = origin + u * sx0 + n_out * d_s + Vector((0, 0, sz1))
        ab.add_quad(q0, q1, q2, q3, [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)], MAT_SIGN_FASCIA)
        bx = origin.x + u.x * (0.5 * (sx0 + sx1)) + n_out.x * 0.035
        by = origin.y + u.y * (0.5 * (sx0 + sx1)) + n_out.y * 0.035
        ab.add_oriented_box(bx, by, sz0 - 0.02, sz1 + 0.02, u, n_out, 0.5 * (sx1 - sx0) + 0.03, 0.036, MAT_ANTHRACITE)

    for bi in range(n_bays):
        bx0 = 0.65 + bi * bay_span + 0.25
        bx1 = 0.65 + (bi + 1) * bay_span - 0.25
        if bx1 - bx0 < 1.6:
            continue
        gz0 = z_gnd + 0.42
        gz1 = z_gnd + 2.66
        g_off = 0.035
        p_bl = origin + u * bx0 + n_out * g_off + Vector((0, 0, gz0))
        p_br = origin + u * bx1 + n_out * g_off + Vector((0, 0, gz0))
        p_tr = origin + u * bx1 + n_out * g_off + Vector((0, 0, gz1))
        p_tl = origin + u * bx0 + n_out * g_off + Vector((0, 0, gz1))
        ab.add_quad(p_bl, p_br, p_tr, p_tl, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], MAT_SHOP_GLASS)
        fcx = origin.x + u.x * (0.5 * (bx0 + bx1)) + n_out.x * 0.045
        fcy = origin.y + u.y * (0.5 * (bx0 + bx1)) + n_out.y * 0.045
        ab.add_oriented_box(fcx, fcy, gz1, gz1 + 0.09, u, n_out, 0.5 * (bx1 - bx0) + 0.06, 0.06, MAT_ANTHRACITE)
        ab.add_oriented_box(fcx, fcy, gz0 - 0.08, gz0, u, n_out, 0.5 * (bx1 - bx0) + 0.06, 0.08, MAT_GRANITE)

        if is_gruenderzeit and ((seed + bi) % 2 == 0):
            aw_d = 1.05
            az_top = gz1 + 0.08
            az_front = gz1 - 0.34
            a_bl = origin + u * (bx0 - 0.05) + n_out * 0.04 + Vector((0, 0, az_top))
            a_br = origin + u * (bx1 + 0.05) + n_out * 0.04 + Vector((0, 0, az_top))
            a_fl = origin + u * (bx0 - 0.05) + n_out * aw_d + Vector((0, 0, az_front))
            a_fr = origin + u * (bx1 + 0.05) + n_out * aw_d + Vector((0, 0, az_front))
            a_vl = a_fl - Vector((0, 0, 0.18))
            a_vr = a_fr - Vector((0, 0, 0.18))
            ab.add_quad(a_fl, a_fr, a_br, a_bl, [(0, 0), (1, 0), (1, 1), (0, 1)], awning_mat)
            ab.add_quad(a_vl, a_vr, a_fr, a_fl, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], awning_mat)
            ab.add_tri(a_bl, a_bl - Vector((0, 0, 0.42)), a_fl, [(0, 0), (0, 1), (1, 0)], awning_mat)
            ab.add_tri(a_br, a_fr, a_br - Vector((0, 0, 0.42)), [(0, 0), (1, 0), (0, 1)], awning_mat)

    dx0 = elen - 1.75
    dx1 = elen - 0.55
    if dx0 > 0.6:
        dcx = origin.x + u.x * (0.5 * (dx0 + dx1)) + n_out.x * 0.03
        dcy = origin.y + u.y * (0.5 * (dx0 + dx1)) + n_out.y * 0.03
        ab.add_oriented_box(dcx, dcy, z_gnd + 0.02, z_gnd + 2.38, u, n_out, 0.62, 0.045, MAT_WOOD_DOOR)
        ab.add_oriented_box(dcx, dcy, z_gnd + 2.38, z_gnd + 2.54, u, n_out, 0.72, 0.12, MAT_TRIM_STONE)


def add_rear_courtyard_balcony(ab, origin, u_dir, x0, x1, z_floor):
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = Vector((u.y, -u.x, 0.0))
    bw = x1 - x0
    bd = 1.12
    cx = origin.x + u.x * (0.5 * (x0 + x1)) + n_out.x * (bd * 0.5 - 0.04)
    cy = origin.y + u.y * (0.5 * (x0 + x1)) + n_out.y * (bd * 0.5 - 0.04)
    ab.add_oriented_box(cx, cy, z_floor - 0.16, z_floor, u, n_out, bw * 0.5, bd * 0.5 + 0.04, MAT_CONCRETE, uv_scale=2.5)
    rh = 1.00
    p_fl = origin + u * x0 + n_out * bd
    p_fr = origin + u * x1 + n_out * bd
    p_bl = origin + u * x0 + n_out * 0.02
    p_br = origin + u * x1 + n_out * 0.02
    ab.add_quad(
        Vector((p_fl.x, p_fl.y, z_floor)), Vector((p_fr.x, p_fr.y, z_floor)),
        Vector((p_fr.x, p_fr.y, z_floor + rh)), Vector((p_fl.x, p_fl.y, z_floor + rh)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE,
    )
    ab.add_quad(
        Vector((p_bl.x, p_bl.y, z_floor)), Vector((p_fl.x, p_fl.y, z_floor)),
        Vector((p_fl.x, p_fl.y, z_floor + rh)), Vector((p_bl.x, p_bl.y, z_floor + rh)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE,
    )
    ab.add_quad(
        Vector((p_fr.x, p_fr.y, z_floor)), Vector((p_br.x, p_br.y, z_floor)),
        Vector((p_br.x, p_br.y, z_floor + rh)), Vector((p_fr.x, p_fr.y, z_floor + rh)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_ANTHRACITE,
    )


def add_roof_for_polygon(ab, poly_xy, z_eave, z_ridge, roof_type, roof_mat, trim_mat, seed):
    n = len(poly_xy)
    if n < 3:
        return
    cx = sum(p.x for p in poly_xy) / n
    cy = sum(p.y for p in poly_xy) / n
    ctr = Vector((cx, cy, 0.0))

    if roof_type in ("flat", "flat_garage"):
        par_h = 0.24 if roof_type == "flat_garage" else 0.45
        ov = 0.12 if roof_type == "flat_garage" else 0.18
        outer = offset_polygon_xy(poly_xy, ov)
        for i in range(n):
            ab.add_wall_strip(
                outer[i], outer[(i + 1) % n], z_eave - 0.06, z_eave + par_h,
                MAT_ANTHRACITE if roof_type == "flat_garage" else trim_mat, uv_scale=3.0,
            )
        top_pts = [Vector((p.x, p.y, z_eave + par_h - 0.05)) for p in outer]
        ab.add_poly_cap(top_pts, roof_mat, uv_scale=5.0)
        return

    ov = 0.26
    eave_ring = offset_polygon_xy(poly_xy, ov)
    rh = max(1.6, z_ridge - z_eave)

    # Seal underside of roof eave overhang (exact -Z downward soffit ring + crisp gutter fascia) so sky NEVER leaks!
    for i in range(n):
        j = (i + 1) % n
        p0, p1 = poly_xy[i], poly_xy[j]
        e0, e1 = eave_ring[i], eave_ring[j]
        ab.add_quad(
            Vector((p0.x, p0.y, z_eave - 0.04)), Vector((p1.x, p1.y, z_eave - 0.04)),
            Vector((e1.x, e1.y, z_eave - 0.04)), Vector((e0.x, e0.y, z_eave - 0.04)),
            [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], trim_mat,
        )
        ab.add_wall_strip(e0, e1, z_eave - 0.06, z_eave + 0.05, MAT_ANTHRACITE, uv_scale=3.0)

    if roof_type == "mansard":
        z_break = z_eave + min(2.45, rh * 0.66)
        z_top = z_eave + rh
        mid_ring = [ctr + (p - ctr) * 0.80 for p in eave_ring]
        top_ring = [ctr + (p - ctr) * 0.34 for p in eave_ring]

        for i in range(n):
            a0, a1 = eave_ring[i], eave_ring[(i + 1) % n]
            b0, b1 = mid_ring[i], mid_ring[(i + 1) % n]
            c0, c1 = top_ring[i], top_ring[(i + 1) % n]
            elen = (a1 - a0).length
            su = elen / 3.2
            ab.add_quad(
                Vector((a0.x, a0.y, z_eave)), Vector((a1.x, a1.y, z_eave)),
                Vector((b1.x, b1.y, z_break)), Vector((b0.x, b0.y, z_break)),
                [(0, 0), (su, 0), (su * 0.85, 0.9), (su * 0.15, 0.9)], roof_mat,
            )
            ab.add_quad(
                Vector((b0.x, b0.y, z_break)), Vector((b1.x, b1.y, z_break)),
                Vector((c1.x, c1.y, z_top)), Vector((c0.x, c0.y, z_top)),
                [(0, 0), (su * 0.8, 0), (su * 0.4, 0.7), (su * 0.2, 0.7)], roof_mat,
            )
            if elen >= 10.5 and (z_break - z_eave) >= 1.9:
                u = (a1 - a0) / elen
                n_out = Vector((u.y, -u.x, 0.0))
                n_d = min(2, max(1, int(elen // 8.0)))
                for di in range(n_d):
                    t = (di + 0.5) / n_d
                    dm = a0 * (1.0 - t) + a1 * t - n_out * 0.68
                    dw = 1.40
                    dz0 = z_eave + 0.36
                    dz1 = z_break - 0.24
                    ab.add_oriented_box(dm.x, dm.y, dz0, dz1, u, n_out, dw * 0.5, 0.52, MAT_TRIM_STONE, uv_scale=2.2, top_mat=MAT_COPPER_PATINA)
                    d_orig = Vector((dm.x - u.x * (dw * 0.5) + n_out.x * 0.53, dm.y - u.y * (dw * 0.5) + n_out.y * 0.53, 0.0))
                    add_compact_tha7_window(
                        ab, origin=d_orig, u_dir=u,
                        x0=0.16, x1=dw - 0.16, z0=dz0 + 0.14, z1=dz1 - 0.14,
                        win_mat=MAT_THA7_WIN, reveal_mat=MAT_TRIM_STONE, sill_mat=MAT_GALV,
                        seed=seed + 303 + i * 7 + di, floor_idx=5, col_idx=di,
                        kind="residential", has_sill=False, frame_mat=MAT_TRIM_STONE, hero=False,
                    )
        ab.add_poly_cap([Vector((p.x, p.y, z_top)) for p in top_ring], MAT_CONCRETE, uv_scale=4.0)
    else:
        shrink = 0.22 if roof_type == "hip" else 0.16
        top_ring = [ctr + (p - ctr) * shrink for p in eave_ring]
        z_top = z_eave + rh
        for i in range(n):
            a0, a1 = eave_ring[i], eave_ring[(i + 1) % n]
            t0, t1 = top_ring[i], top_ring[(i + 1) % n]
            elen = (a1 - a0).length
            su = elen / 3.4
            ab.add_quad(
                Vector((a0.x, a0.y, z_eave)), Vector((a1.x, a1.y, z_eave)),
                Vector((t1.x, t1.y, z_top)), Vector((t0.x, t0.y, z_top)),
                [(0, 0), (su, 0), (su * 0.3, 1.1), (0.0, 1.1)], roof_mat,
            )
        ab.add_poly_cap([Vector((p.x, p.y, z_top)) for p in top_ring], roof_mat, uv_scale=3.4)

    ch_x = cx + (0.18 if (seed % 2 == 0) else -0.18) * 4.0
    ch_y = cy + (0.14 if (seed % 3 == 0) else -0.14) * 3.0
    ab.add_oriented_box(
        ch_x, ch_y, z_eave + rh * 0.4, z_eave + rh + 0.95,
        Vector((1, 0, 0)), Vector((0, 1, 0)), 0.42, 0.34,
        MAT_BRICK_RED, uv_scale=2.0, top_mat=MAT_TRIM_STONE,
    )


def add_garage_doors_on_edge(ab, p0, p1, z_gnd, z_eave):
    """Places opaque matte ribbed-steel GarageDoorSteelDE doors along a garage facade (strictly 0 emission!)."""
    dv = p1 - p0
    elen = dv.length
    if elen < 2.5:
        return
    u = dv / elen
    n_out = Vector((u.y, -u.x, 0.0))
    origin = Vector((p0.x, p0.y, 0.0))
    n_bays = max(1, int((elen - 0.35) // 2.85))
    bay_span = (elen - 0.30) / n_bays
    door_h = min(2.22, max(1.95, z_eave - z_gnd - 0.35))

    for bi in range(n_bays):
        bx0 = 0.15 + bi * bay_span + 0.16
        bx1 = 0.15 + (bi + 1) * bay_span - 0.16
        if bx1 - bx0 < 1.85:
            continue
        dz0 = z_gnd + 0.03
        dz1 = dz0 + door_h
        d_off = 0.03
        q0 = origin + u * bx0 + n_out * d_off + Vector((0, 0, dz0))
        q1 = origin + u * bx1 + n_out * d_off + Vector((0, 0, dz0))
        q2 = origin + u * bx1 + n_out * d_off + Vector((0, 0, dz1))
        q3 = origin + u * bx0 + n_out * d_off + Vector((0, 0, dz1))
        ab.add_quad(q0, q1, q2, q3, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], MAT_GARAGE_DOOR)
        fcx = origin.x + u.x * (0.5 * (bx0 + bx1)) + n_out.x * 0.045
        fcy = origin.y + u.y * (0.5 * (bx0 + bx1)) + n_out.y * 0.045
        ab.add_oriented_box(fcx, fcy, dz1, dz1 + 0.08, u, n_out, 0.5 * (bx1 - bx0) + 0.06, 0.055, MAT_ANTHRACITE)


def build_building(ab, b, ax, az, anc_y):
    poly_w = b["poly"]
    if len(poly_w) < 3:
        return
    poly_xy = [world_to_local_xy(p[0], p[1], ax, az) for p in poly_w]
    n_v = len(poly_xy)

    gnd_ys = b["poly_gnd_y"]
    z_gnd_min = min(gnd_ys) - anc_y
    z_gnd_ctr = b["gnd_ctr"] - anc_y
    z_skirt = z_gnd_min - 1.50
    z_eave = z_gnd_ctr + b["eave_h"]
    z_ridge = z_gnd_ctr + b["ridge_h"]

    kind = b["kind"]
    wall_mat = MAT_NAME_TO_IDX.get(b["wall_mat"], MAT_STUCCO_CREAM)
    plinth_mat = MAT_NAME_TO_IDX.get(b["plinth_mat"], MAT_SANDSTONE_RUSTIC)
    roof_mat = MAT_NAME_TO_IDX.get(b["roof_mat"], MAT_SLATE_ROOF)
    seed = b["seed"]
    edge_roles = b["edge_roles"]
    has_retail = b["has_retail"]

    if kind == "courtyard_garage":
        for i in range(n_v):
            ab.add_wall_strip(poly_xy[i], poly_xy[(i + 1) % n_v], z_skirt, z_eave, wall_mat, uv_scale=3.2)
        g_ei = b.get("garage_door_edge", -1)
        if 0 <= g_ei < n_v:
            add_garage_doors_on_edge(ab, poly_xy[g_ei], poly_xy[(g_ei + 1) % n_v], z_gnd_ctr, z_eave)
        add_roof_for_polygon(ab, poly_xy, z_eave, z_ridge, "flat_garage", roof_mat, MAT_ANTHRACITE, seed)
        return

    if kind == "gruenderzeit_block":
        z_plinth = min(z_eave - 2.6, z_gnd_ctr + (3.65 if has_retail else 2.95))
    elif kind == "commercial_hall":
        z_plinth = min(z_eave - 1.5, z_gnd_ctr + 1.25)
    elif kind == "postwar_1950s":
        z_plinth = min(z_eave - 2.2, z_gnd_ctr + (3.45 if has_retail else 1.05))
    else:
        z_plinth = min(z_eave - 1.5, z_gnd_ctr + 0.95)

    for i in range(n_v):
        p0, p1 = poly_xy[i], poly_xy[(i + 1) % n_v]
        ab.add_wall_strip(p0, p1, z_skirt, z_plinth, plinth_mat, uv_scale=3.4)
        ab.add_wall_strip(p0, p1, z_plinth, z_eave, wall_mat, uv_scale=4.2)

        role = edge_roles[i] if i < len(edge_roles) else "courtyard"
        if role in ("party_wall", "short"):
            continue

        dv = p1 - p0
        elen = dv.length
        if elen < 2.2:
            continue
        u = dv / elen
        origin = Vector((p0.x, p0.y, 0.0))

        if kind == "gruenderzeit_block":
            if role == "street_front":
                add_cornice_band(ab, p0, p1, z_plinth - 0.08, z_plinth + 0.16, 0.12, MAT_TRIM_STONE)
            add_cornice_band(ab, p0, p1, z_eave - 0.34, z_eave + 0.04, 0.24, MAT_TRIM_STONE)
        elif kind == "postwar_1950s" and role == "street_front":
            add_cornice_band(ab, p0, p1, z_eave - 0.22, z_eave + 0.02, 0.16, MAT_TRIM_STONE)
        elif kind == "commercial_hall" and role == "street_front":
            add_cornice_band(ab, p0, p1, z_eave - 0.35, z_eave + 0.06, 0.14, MAT_ANTHRACITE)

        if has_retail and role == "street_front" and elen >= 5.2 and (z_plinth - z_gnd_ctr) >= 3.1:
            add_retail_plinth_details(ab, p0, p1, z_gnd_ctr, z_plinth, seed + i * 11, is_gruenderzeit=(kind == "gruenderzeit_block"))
        elif kind == "commercial_hall" and role == "courtyard" and elen >= 8.0:
            add_garage_doors_on_edge(ab, p0 + u * 1.2, p0 + u * min(elen - 1.2, 10.5), z_gnd_ctr, z_gnd_ctr + 3.6)

        floor_h = 3.20 if kind == "gruenderzeit_block" else (2.82 if kind == "postwar_1950s" else 2.75)
        start_z = (z_plinth + 0.10) if (has_retail and role == "street_front") else (z_gnd_ctr + 0.25)
        avail_h = z_eave - 0.30 - start_z
        if avail_h < 1.80:
            continue
        # Ensure authentic 2-story German Zeilenbau/townhouses (5.0..6.4 m eave) always get 2 full balanced window rows!
        if (not (has_retail and role == "street_front")) and 4.65 <= avail_h < floor_h * 2.0:
            n_floors = 2
            floor_h = avail_h / 2.0
        else:
            n_floors = max(1, int(avail_h // floor_h))

        erker_span = None
        if kind == "gruenderzeit_block" and role == "street_front" and elen >= 9.2 and n_floors >= 2:
            ew = min(4.2, max(2.8, elen * 0.24))
            ex_c = elen * 0.50
            ez_bot = z_plinth + 0.08
            ez_top = z_eave - 0.36
            n_efl = max(1, int((ez_top - ez_bot) // floor_h))
            cap_m = MAT_COPPER_PATINA if (seed % 2 == 0) else MAT_SLATE_ROOF
            add_gruenderzeit_erker(
                ab, origin, u, ex_c, ew, ez_bot, ez_top, 0.84,
                wall_mat, MAT_TRIM_STONE, cap_m, seed + i * 13, floor_h, n_efl,
            )
            erker_span = (ex_c - ew * 0.5 - 0.45, ex_c + ew * 0.5 + 0.45)

        stair_col = -1
        bay_step = 3.20 if kind == "gruenderzeit_block" else (3.35 if kind == "postwar_1950s" else 3.80)
        n_cols = max(1, min(7, int((elen - 1.1) // bay_step)))
        if role == "courtyard" and n_cols >= 3 and n_floors >= 2 and kind in ("gruenderzeit_block", "postwar_1950s"):
            stair_col = n_cols // 2

        col_w = (elen - 1.1) / n_cols
        win_w = min(1.52 if kind != "commercial_hall" else 2.25, col_w * 0.56)
        win_h = min(1.66 if kind == "gruenderzeit_block" else 1.46, floor_h - 1.12)
        rev_m = MAT_TRIM_STONE if kind == "gruenderzeit_block" else MAT_STUCCO_WHITE
        w_kind = "office" if kind == "commercial_hall" else "residential"
        is_hero_face = (role == "street_front")

        if kind == "gruenderzeit_block" and is_hero_face and n_floors >= 2:
            for fl in range(1, n_floors):
                z_band = start_z + fl * floor_h - 0.08
                if z_band < z_eave - 0.65:
                    add_cornice_band(ab, p0, p1, z_band, z_band + 0.14, 0.09, MAT_TRIM_STONE)

        for ci in range(n_cols):
            cx_col = 0.55 + (ci + 0.5) * col_w
            wx0 = cx_col - win_w * 0.5
            wx1 = cx_col + win_w * 0.5
            if erker_span is not None and not (wx1 < erker_span[0] or wx0 > erker_span[1]):
                continue

            if ci == stair_col:
                sz_bot = z_gnd_ctr + 2.30
                sz_top = z_eave - 0.52
                if sz_top - sz_bot >= 2.8:
                    add_compact_tha7_window(
                        ab, origin=origin, u_dir=u,
                        x0=wx0, x1=wx1, z0=sz_bot, z1=sz_top,
                        win_mat=MAT_THA7_WIN, reveal_mat=MAT_ANTHRACITE, sill_mat=MAT_GALV,
                        seed=seed + i * 19 + ci, floor_idx=1, col_idx=ci,
                        kind="stairwell", has_sill=True,
                        spandrel_mat=MAT_SPANDREL, frame_mat=MAT_ANTHRACITE,
                        n_bays_z=max(2, n_floors), hero=False,
                    )
                dcx = origin.x + u.x * cx_col + (u.y * 0.03)
                dcy = origin.y + u.y * cx_col + (-u.x * 0.03)
                ab.add_oriented_box(dcx, dcy, z_gnd_ctr + 0.02, z_gnd_ctr + 2.18, u, Vector((u.y, -u.x, 0.0)), 0.55, 0.045, MAT_WOOD_DOOR)
                continue

            for fl in range(n_floors):
                sill_off = 0.62 if floor_h < 2.65 else 0.74
                wz0 = start_z + fl * floor_h + sill_off
                wz1 = wz0 + min(win_h, floor_h - sill_off - 0.32)
                if wz1 > z_eave - 0.28 or wz1 - wz0 < 0.85:
                    break
                has_balc = (
                    role == "courtyard"
                    and fl >= 1
                    and kind in ("gruenderzeit_block", "postwar_1950s")
                    and ci != stair_col
                    and ((ci + seed) % 3 == 0)
                    and elen >= 7.5
                )
                eff_kind = "balcony" if has_balc else w_kind
                eff_z0 = (start_z + fl * floor_h + 0.12) if has_balc else wz0
                add_compact_tha7_window(
                    ab, origin=origin, u_dir=u,
                    x0=wx0, x1=wx1, z0=eff_z0, z1=wz1,
                    win_mat=MAT_THA7_WIN, reveal_mat=rev_m, sill_mat=None if has_balc else MAT_GALV,
                    seed=seed + i * 17, floor_idx=fl, col_idx=ci,
                    kind=eff_kind, has_sill=(not has_balc),
                    spandrel_mat=MAT_SPANDREL, frame_mat=rev_m, hero=is_hero_face,
                )
                if has_balc:
                    add_rear_courtyard_balcony(ab, origin, u, wx0 - 0.32, wx1 + 0.32, start_z + fl * floor_h + 0.05)
                elif kind == "commercial_hall" and fl > 0:
                    n_out = Vector((u.y, -u.x, 0.0))
                    ab.add_quad(
                        origin + u * (wx0 - 0.04) + n_out * 0.022 + Vector((0, 0, wz0 - 0.56)),
                        origin + u * (wx1 + 0.04) + n_out * 0.022 + Vector((0, 0, wz0 - 0.56)),
                        origin + u * (wx1 + 0.04) + n_out * 0.022 + Vector((0, 0, wz0 - 0.04)),
                        origin + u * (wx0 - 0.04) + n_out * 0.022 + Vector((0, 0, wz0 - 0.04)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], MAT_SPANDREL,
                    )

    add_roof_for_polygon(ab, poly_xy, z_eave, z_ridge, b["roof_type"], roof_mat, MAT_TRIM_STONE, seed)


# ==============================================================================
# REAL INNENHOF COURTYARD, PARKING, GARAGE, WALL, PLANTER & PROP BUILDERS
# ==============================================================================
def build_courtyard_surface_pad(ab, pad, ax, az, anc_y, skirt_d=0.45):
    poly_w = pad["poly"]
    ys = pad["ys"]
    if len(poly_w) != 4:
        return
    mat_idx = MAT_NAME_TO_IDX.get(pad["mat"], MAT_COBBLE)
    pts_top = [Vector((poly_w[i][0] - ax, -(poly_w[i][1] - az), ys[i] - anc_y)) for i in range(4)]
    pts_bot = [Vector((p.x, p.y, p.z - skirt_d)) for p in pts_top]

    u_len = (pts_top[1] - pts_top[0]).length / 3.2
    v_len = (pts_top[3] - pts_top[0]).length / 3.2
    ab.add_quad(
        pts_top[0], pts_top[1], pts_top[2], pts_top[3],
        [(0.0, 0.0), (u_len, 0.0), (u_len, v_len), (0.0, v_len)],
        mat_idx,
    )
    for i in range(4):
        j = (i + 1) % 4
        sl = (pts_top[j] - pts_top[i]).length / 2.0
        ab.add_quad(
            pts_bot[i], pts_bot[j], pts_top[j], pts_top[i],
            [(0.0, 0.0), (sl, 0.0), (sl, 0.4), (0.0, 0.4)],
            MAT_GRANITE,
        )


def build_parking_court(ab, pk, ax, az, anc_y):
    cx = pk["cx"] - ax
    cy = -(pk["cz"] - az)
    zg = pk["gnd_y"] - anc_y + 0.048
    u = Vector((pk["ux"], -pk["uz"], 0.0)).normalized()
    v = Vector((pk["vx"], -pk["vz"], 0.0)).normalized()
    n_st = pk["n_stalls"]
    sw = pk["stall_w"]
    sd = pk["stall_d"]
    tot_w = n_st * sw

    ctr = Vector((cx, cy, zg))
    v_rh = v if (u.x * v.y - u.y * v.x >= 0.0) else -v
    for k in range(n_st + 1):
        su = -tot_w * 0.5 + k * sw
        lc = ctr + u * su
        ab.add_quad(
            lc - u * 0.06 - v_rh * (sd * 0.48),
            lc + u * 0.06 - v_rh * (sd * 0.48),
            lc + u * 0.06 + v_rh * (sd * 0.48),
            lc - u * 0.06 + v_rh * (sd * 0.48),
            [(0, 0), (1, 0), (1, 1), (0, 1)],
            MAT_MARKING_WHITE,
        )

    for k in range(n_st):
        su = -tot_w * 0.5 + (k + 0.5) * sw
        wx = cx + u.x * su + v.x * (sd * 0.36)
        wy = cy + u.y * su + v.y * (sd * 0.36)
        ab.add_oriented_box(wx, wy, zg - 0.02, zg + 0.11, u, v, 0.80, 0.08, MAT_CONCRETE)

    px = cx - u.x * (tot_w * 0.5 + 0.25) + v.x * (sd * 0.42)
    py = cy - u.y * (tot_w * 0.5 + 0.25) + v.y * (sd * 0.42)
    ab.add_oriented_box(px, py, zg - 0.35, zg + 2.35, u, v, 0.032, 0.032, MAT_GALV)
    su0, sv0, su1, sv1 = PARKING_SIGN_UV
    plate_z0, plate_z1 = zg + 1.80, zg + 2.32
    pw = 0.34
    p_face_f = Vector((px, py, 0.0)) - v * 0.036
    ab.add_quad(
        p_face_f + u * pw + Vector((0, 0, plate_z0)),
        p_face_f - u * pw + Vector((0, 0, plate_z0)),
        p_face_f - u * pw + Vector((0, 0, plate_z1)),
        p_face_f + u * pw + Vector((0, 0, plate_z1)),
        [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)],
        MAT_SIGN_FASCIA,
    )
    # Double-sided P ANLIEGER / INNENHOF sign face (+v outward) so legible from both courtyard approaches!
    p_face_b = Vector((px, py, 0.0)) + v * 0.036
    ab.add_quad(
        p_face_b - u * pw + Vector((0, 0, plate_z0)),
        p_face_b + u * pw + Vector((0, 0, plate_z0)),
        p_face_b + u * pw + Vector((0, 0, plate_z1)),
        p_face_b - u * pw + Vector((0, 0, plate_z1)),
        [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)],
        MAT_SIGN_FASCIA,
    )
    ab.add_oriented_box(px, py, plate_z0, plate_z1, u, v, pw, 0.025, MAT_GALV)


def build_synth_courtyard_garage(ab, sg, ax, az, anc_y):
    cx = sg["cx"] - ax
    cy = -(sg["cz"] - az)
    z_gnd = sg["gnd_y"] - anc_y
    z_skirt = z_gnd - 1.50
    z_top = z_gnd + 2.75
    u = Vector((sg["ux"], -sg["uz"], 0.0)).normalized()
    v_front = Vector((sg["vx"], -sg["vz"], 0.0)).normalized()
    hu = sg["len"] * 0.5
    hv = sg["wid"] * 0.5
    wmat = MAT_NAME_TO_IDX.get(sg["mat"], MAT_BRICK_RED)

    ab.add_oriented_box(cx, cy, z_skirt, z_top, u, v_front, hu, hv, wmat, uv_scale=3.2, top_mat=MAT_CONCRETE)
    ab.add_oriented_box(cx, cy, z_top - 0.04, z_top + 0.16, u, v_front, hu + 0.12, hv + 0.12, MAT_ANTHRACITE, top_mat=MAT_CONCRETE)

    u_edge = Vector((-v_front.y, v_front.x, 0.0)).normalized()
    f_ctr = Vector((cx, cy, 0.0)) + v_front * hv
    add_garage_doors_on_edge(ab, f_ctr - u_edge * hu, f_ctr + u_edge * hu, z_gnd, z_top)


def build_brick_wall(ab, bw, ax, az, anc_y):
    a = Vector((bw["a"][0] - ax, -(bw["a"][1] - az), 0.0))
    b = Vector((bw["b"][0] - ax, -(bw["b"][1] - az), 0.0))
    dv = b - a
    L = dv.length
    if L < 0.8:
        return
    u = dv / L
    v = Vector((-u.y, u.x, 0.0))
    cx, cy = 0.5 * (a.x + b.x), 0.5 * (a.y + b.y)
    z_gnd = min(bw["a"][2], bw["b"][2]) - anc_y
    z_top = max(bw["a"][2], bw["b"][2]) - anc_y + bw["h"]
    wmat = MAT_NAME_TO_IDX.get(bw["mat"], MAT_BRICK_RED)

    ab.add_oriented_box(cx, cy, z_gnd - 0.65, z_top, u, v, L * 0.5, 0.13, wmat, uv_scale=2.5)
    ab.add_oriented_box(cx, cy, z_top, z_top + 0.08, u, v, L * 0.5 + 0.05, 0.17, MAT_TRIM_STONE, uv_scale=2.0)
    for end_p in (a, b):
        ab.add_oriented_box(end_p.x, end_p.y, z_gnd - 0.65, z_top + 0.14, u, v, 0.21, 0.21, wmat, uv_scale=2.2, top_mat=MAT_TRIM_STONE)


def build_courtyard_planter(ab, pl, ax, az, anc_y):
    cx = pl["cx"] - ax
    cy = -(pl["cz"] - az)
    zg = pl["gnd_y"] - anc_y
    u = Vector((pl["ux"], -pl["uz"], 0.0)).normalized()
    v = Vector((pl["vx"], -pl["vz"], 0.0)).normalized()
    hu = pl["len"] * 0.5
    hv = pl["wid"] * 0.5
    pmat = MAT_NAME_TO_IDX.get(pl["mat"], MAT_BRICK_RED)

    ab.add_oriented_box(cx, cy, zg - 0.50, zg + 0.52, u, v, hu, hv, pmat, uv_scale=2.2, top_mat=MAT_GRANITE)
    ab.add_oriented_box(cx, cy, zg + 0.52, zg + 0.58, u, v, hu + 0.04, hv + 0.04, MAT_GRANITE, uv_scale=2.0)
    ab.add_oriented_box(cx, cy, zg + 0.55, zg + 0.60, u, v, max(0.25, hu - 0.14), max(0.20, hv - 0.14), MAT_SOIL, uv_scale=1.6)


def build_courtyard_prop(ab, pr, ax, az, anc_y):
    cx = pr["cx"] - ax
    cy = -(pr["cz"] - az)
    zg = pr["gnd_y"] - anc_y + 0.035
    u = Vector((pr["ux"], -pr["uz"], 0.0)).normalized()
    v = Vector((-u.y, u.x, 0.0))
    kind = pr["kind"]

    if kind == "bench":
        for s in (-0.65, 0.65):
            ab.add_oriented_box(cx + u.x * s, cy + u.y * s, zg - 0.15, zg + 0.44, u, v, 0.04, 0.22, MAT_ANTHRACITE)
        ab.add_oriented_box(cx, cy, zg + 0.44, zg + 0.50, u, v, 0.88, 0.24, MAT_WOOD_DOOR)
        ab.add_oriented_box(cx - v.x * 0.21, cy - v.y * 0.21, zg + 0.50, zg + 0.86, u, v, 0.88, 0.04, MAT_WOOD_DOOR)
    elif kind == "bike_rack":
        ab.add_oriented_box(cx, cy, zg - 0.02, zg + 0.04, u, v, 0.85, 0.08, MAT_GALV)
        for bi in (-0.55, 0.55):
            bx, by = cx + u.x * bi, cy + u.y * bi
            ab.add_oriented_box(bx, by, zg + 0.04, zg + 0.78, u, v, 0.028, 0.34, MAT_GALV)
    elif kind == "muellbox":
        ab.add_oriented_box(cx, cy, zg - 0.25, zg + 1.24, u, v, 0.82, 0.46, MAT_CONCRETE, uv_scale=2.0)
        ab.add_oriented_box(cx + v.x * 0.45, cy + v.y * 0.45, zg + 0.04, zg + 1.16, u, v, 0.72, 0.03, MAT_ANTHRACITE)


# ==============================================================================
# STRICT GLB COMPACTOR & VALIDATOR (<= 3.45 MiB, 0 DRACO, 0 WEBP, 0 SOF2)
# ==============================================================================
def compact_and_validate_eastbank_glb(src_path, dst_path, max_mb=3.45, max_tile_side=384, jpeg_quality=80):
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    for ext_k in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(ext_k, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden ext {ext}"

    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_map = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    new_bin = bytearray()
    new_bvs = []
    tex_total = 0
    geom_total = 0
    for bv_idx, bv in enumerate(bvs):
        raw = bin_data[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
        new_bv = dict(bv)
        if bv_idx in img_bv_map:
            im = images[img_bv_map[bv_idx]]
            name = im.get("name", "").lower()
            pil = Image.open(io.BytesIO(raw)).convert("RGB")
            is_hero_atlas = ("tha7_windows" in name) or ("fascia" in name) or ("garage_door" in name)
            max_side = 1024 if is_hero_atlas else max_tile_side
            if max(pil.size) > max_side:
                pil.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            q = max(78, jpeg_quality) if is_hero_atlas else jpeg_quality
            subs = 0 if is_hero_atlas else 2
            pil.save(buf, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=subs)
            raw = buf.getvalue()
            assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG in {name}"
            im["mimeType"] = "image/jpeg"
            tex_total += len(raw)
        else:
            geom_total += len(raw)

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
    print(f"    [BUDGET] geom={geom_total/1048576:.2f} MiB | tex={tex_total/1048576:.2f} MiB | total={total_out/1048576:.2f} MiB", flush=True)
    assert total_out <= int(max_mb * 1024 * 1024), f"GLB {dst_path} exceeds {max_mb} MiB: {total_out/1048576:.2f} MiB"

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_p = dst_path + ".tmp"
    with open(tmp_p, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_p, dst_path)
    return len(data), total_out


def build_sector_glb(sec):
    sid = sec["id"]
    ax, az = sec["anchor"]
    anc_y = sec["anchor_y"]
    print(f"\n=== Building 3D Sector: {sid} ({len(sec['buildings'])} buildings, {len(sec['courtyard_pads'])} Innenhoefe) ===", flush=True)

    clear_scene()
    mats = create_material_palette()
    ab = ArchBuilder()

    for b in sec["buildings"]:
        build_building(ab, b, ax, az, anc_y)
    for pad in sec["courtyard_pads"]:
        build_courtyard_surface_pad(ab, pad, ax, az, anc_y, skirt_d=0.45)
    for wk in sec["walkways"]:
        build_courtyard_surface_pad(ab, wk, ax, az, anc_y, skirt_d=0.35)
    for pk in sec["parking_courts"]:
        build_parking_court(ab, pk, ax, az, anc_y)
    for sg in sec["synth_garages"]:
        build_synth_courtyard_garage(ab, sg, ax, az, anc_y)
    for bw in sec["brick_walls"]:
        build_brick_wall(ab, bw, ax, az, anc_y)
    for pl in sec["planters"]:
        build_courtyard_planter(ab, pl, ax, az, anc_y)
    for pr in sec["court_props"]:
        build_courtyard_prop(ab, pr, ax, az, anc_y)

    obj = ab.to_object(sid, mats)
    n_polys = len(obj.data.polygons)
    n_verts = len(obj.data.vertices)
    print(f"  Mesh built: {n_verts:,} verts, {n_polys:,} faces", flush=True)

    raw_glb = os.path.join(EXP_DIR, f"{sid}_raw.glb")
    final_glb = os.path.join(GAME_LM_DIR, f"{sid}.glb")
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=False,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_yup=True,
        export_apply=True,
        export_draco_mesh_compression_enable=False,
    )

    orig_b, comp_b = None, None
    for tside, q in ((384, 80), (320, 76), (256, 72)):
        try:
            orig_b, comp_b = compact_and_validate_eastbank_glb(
                raw_glb, final_glb, max_mb=3.45, max_tile_side=tside, jpeg_quality=q
            )
            break
        except AssertionError as e:
            print(f"  [RETRY] tile_side={tside} q={q} exceeded budget ({e}), adjusting...", flush=True)
    assert comp_b is not None, f"Failed to compact {sid} under 3.45 MiB!"

    print(
        f"  [DEPLOYED] {final_glb} | raw={orig_b/1048576:.2f} MiB -> final={comp_b/1048576:.2f} MiB "
        f"({comp_b:,} bytes <= 3.45 MiB PASS)",
        flush=True,
    )
    return {
        "id": sid,
        "glb": final_glb,
        "bytes": comp_b,
        "mib": round(comp_b / 1048576.0, 3),
        "verts": n_verts,
        "faces": n_polys,
    }


def main():
    only = None
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if len(args) >= 2 and args[0] == "--only":
            only = args[1]

    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    results = []
    for sec in data["sectors"]:
        if only and sec["id"] != only:
            continue
        results.append(build_sector_glb(sec))

    print("\n=== BUILD SUMMARY ===")
    for r in results:
        print(f"  {r['id']:44s} | {r['mib']:5.2f} MiB | {r['faces']:6,d} faces")


if __name__ == "__main__":
    main()
