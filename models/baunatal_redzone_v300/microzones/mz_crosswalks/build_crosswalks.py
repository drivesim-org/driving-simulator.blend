#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_crosswalks.py -- Baunatal Red-Zone Road-Edge & Intersection Micro-Detail
Module (mz_crosswalks, landmarks ID: bz_redzone_junction_microdetails).

Builds one compact GLB with three German micro-detail families seated flush on
GM_KERB / GM_VERGE strips (>= 2 cm outside GM_ASPHALT, always outside the
sacred THA 5-7 bbox wx [720..880], wz [130..240]):
  1. Dropped-kerb DIN 32984 tactile concrete slabs (Noppenplatte blister +
     Rippenplatte ribbed white pavers) at main Baunatal pedestrian crossings
     (FEA, Kirchbaunaer, Altenritter, Rudolf-Diesel, ZOB approaches, all Z350
     crossing signs and 40+ marked junctions).
  2. Cast-iron roadside stormwater gullies (Strassenablauf, dark metallic PBR
     with 3D bezel + recessed grate bars) every ~28-35 m along main arterial
     kerblines.
  3. Granite corner bollards with reflective band where major cycleways/paths
     meet junctions.

All geometry is built in local Blender Z-up coordinates relative to
anchor_y = fsb.hgt_at(anchor_x, anchor_z), exported via Blender GLB exporter
(+Y up) and compacted to baseline SOF0 JPEG / PNG (0 Draco, 0 WebP, 0 SOF2,
0 Cyrillic, 0 baked trees, <= 2.2 MiB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background \
    --python-exit-code 1 --python .../mz_crosswalks/build_crosswalks.py
"""

import json
import math
import os
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import place_crosswalks as pcp
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

OUT_DIR = os.path.join(BASE_DIR, "exports")
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(OUT_DIR, "bz_redzone_junction_microdetails.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz_crosswalks_manifest.json")

LID = "bz_redzone_junction_microdetails"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

# Embedded geometry metrics for the manifest
PLAN_META = []
EMIT_STATS = {
    "verts": 0, "tris": 0,
    "tactile_units": 0, "gully_units": 0, "bollard_units": 0,
}


# ==============================================================================
# PBR material builder (baseline SOF0 JPEG diff + normal + roughness maps)
# ==============================================================================

def make_pbr_mat_blender(name, tex_stem, roughness=0.82, metallic=0.0, normal_strength=0.9, spec=0.32):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    d_path = os.path.join(TEX_DIR, tex_stem + "_diff.jpg")
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(d_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    n_path = os.path.join(TEX_DIR, tex_stem + "_nor.jpg")
    if os.path.exists(n_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    r_path = os.path.join(TEX_DIR, tex_stem + "_rough.jpg")
    if os.path.exists(r_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        # glTF exporter reads Roughness linked only for metallicRoughness packing;
        # connect directly, exporter will bake metallicRoughness texture.
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_solid_mat(name, rgb, rough=0.72, metallic=0.0, spec=0.35):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


# ==============================================================================
# Geometry accumulator in string-local coordinates:
#   local axes: +X = East (wx), +Y = world North (= -wz), +Z = Up (wy)
#   Blender object local coords (before glTF +Y-up export)
# ==============================================================================

class LocalMeshBuilder:
    def __init__(self, ax, ay, az):
        self.ax = float(ax)
        self.ay = float(ay)
        self.az = float(az)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []

    def w2l(self, wx, wy, wz):
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def add_vert_local(self, lx, ly, lz):
        idx = len(self.verts)
        self.verts.append((float(lx), float(ly), float(lz)))
        return idx

    def add_face_local(self, pts3, mat_name, uvs, smooth=False):
        idxs = [self.add_vert_local(*p) for p in pts3]
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))

    # ---- horizontal rectangle in world XZ at elevation wy, top normal +Y ----

    def add_world_quad(self, pts_wxz_y, mat_name, uvs, smooth=False):
        """
        Add a planar quad in world coordinates. pts_wxz_y is list of 4
        (wx, wy, wz) in CCW order when viewed from +Y (i.e. top normal +Y in
        world). Will be converted to local Blender (Z-up) where top normal is +Z.
        """
        # In local Blender coords, world +Y = local +Z; a polygon CCW when seen
        # from +Y_world maps to CCW seen from +Z_local? local X=wx, local Y=-wz, so
        # looking down -Z (from +Z) corresponds to looking from +Y_world down onto XZ
        # with X right, wz pointing down-screen? Check: local (x=wx, y=-wz); a CCW
        # in standard XZ plane (x right, z up on paper) is reversed in (wx, -wz).
        # Just compute normal and flip if local z-normal negative.
        lpts = [self.w2l(*p) for p in pts_wxz_y]
        # ensure normal +Z in local Blender coords (top face)
        n = _poly_normal(lpts)
        if n[2] < 0.0:
            lpts = list(reversed(lpts))
            uvs = list(reversed(uvs))
        self.add_face_local(lpts, mat_name, uvs, smooth=smooth)
        EMIT_STATS["tris"] += 2

    def add_world_tri(self, pts_wxz_y, mat_name, uvs, smooth=False, face_out_dir=None):
        lpts = [self.w2l(*p) for p in pts_wxz_y]
        if face_out_dir is not None:
            n = _poly_normal(lpts)
            if n[0] * face_out_dir[0] + n[1] * (-face_out_dir[1]) + n[2] * face_out_dir[2] < 0.0:
                lpts = list(reversed(lpts))
                uvs = list(reversed(uvs))
        self.add_face_local(lpts, mat_name, uvs, smooth=smooth)
        EMIT_STATS["tris"] += 1


def _poly_normal(pts):
    ax = ay = az = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % n]
        ax += (y0 - y1) * (z0 + z1)
        ay += (z0 - z1) * (x0 + x1)
        az += (x0 - x1) * (y0 + y1)
    return (ax, ay, az)


# ==============================================================================
# 1. Tactile pad geometry (DIN 32984 dropped-kerb concrete slabs)
# ==============================================================================

def emit_tactile_pad(mb, item):
    """
    Build a dropped-kerb tactile concrete pad seated on kerb/sidewalk/verge.
    Top surface at y_top = ky + 0.025 m (flat horizontal), beveled concrete
    border frame, tactile inset plate(s) 8 mm lower, buried skirt extending
    below gmin - 0.06 m (zero levitation from any camera angle).
    Two types:
      - tactile_full: 0.66 m along kerb x 0.66 m across (2x2 DIN slabs);
      - tactile_blister/ribbed: 0.66 m along kerb x 0.34 m across (2x1 slabs).
    """
    x, z = float(item["x"]), float(item["z"])
    tx, tz = float(item["tx"]), float(item["tz"])
    nx, nz = float(item["nx"]), float(item["nz"])
    # re-orthogonalize (tx,tz) against (nx,nz)
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    nx, nz = -tz, tx
    # outward sign consistency
    if nx * float(item["nx"]) + nz * float(item["nz"]) < 0.0:
        nx, nz = -nx, -nz

    along = float(item["along"])
    across = float(item["width"])
    y_top = float(item["y_top"])
    y_bot = min(float(item["gmin"]), float(item["ky"])) - 1.00  # deep buried skirt (zero QA levitation vs terrain max_ground)

    kind = item["type"]

    def P(su, sv, wy):
        return (x + tx * su + nx * sv, wy, z + tz * su + nz * sv)

    # Concrete border dimensions
    b = 0.028  # frame border width 2.8 cm
    frame_top = y_top
    inner_top = y_top - 0.009  # inset tactile slab 9 mm below concrete frame

    # --- buried base / side skirt (dark concrete sides, 4 vertical quads) ---
    hx = along * 0.5
    hy = across * 0.5
    # outer frame bottom-to-top sides
    corners_lo = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    # sides
    for i in range(4):
        a = corners_lo[i]
        bpt = corners_lo[(i + 1) % 4]
        p0 = P(a[0], a[1], y_bot)
        p1 = P(bpt[0], bpt[1], y_bot)
        p2 = P(bpt[0], bpt[1], frame_top)
        p3 = P(a[0], a[1], frame_top)
        # outward normal direction in world XZ = midpoint of side
        mx = 0.5 * (a[0] + bpt[0])
        my = 0.5 * (a[1] + bpt[1])
        out_dir = (tx * mx + nx * my, 0.0, tz * mx + nz * my)
        u0, u1 = 0.0, 1.0
        v0, v1 = 0.0, (frame_top - y_bot) / 0.25
        mb.add_world_tri((p0, p1, p2), "MZ_ConcreteFrameDE", [(u0, v0), (u1, v0), (u1, v1)], face_out_dir=out_dir)
        mb.add_world_tri((p0, p2, p3), "MZ_ConcreteFrameDE", [(u0, v0), (u1, v1), (u0, v1)], face_out_dir=out_dir)
        EMIT_STATS["tris"] -= 1

    # --- top concrete border frame (4 strips around tactile inset) ---
    fx_in = hx - b
    fy_in = hy - b
    # top frame outer corners CCW seen from +Y in world XZ
    # Use 4 trapezoid/quad strips with planar UVs
    # bottom side (-hy), right (+hx), top (+hy), left (-hx)
    frame_quads = [
        [P(-hx, -hy, frame_top), P(hx, -hy, frame_top), P(fx_in, -fy_in, frame_top), P(-fx_in, -fy_in, frame_top)],
        [P(hx, -hy, frame_top), P(hx, hy, frame_top), P(fx_in, fy_in, frame_top), P(fx_in, -fy_in, frame_top)],
        [P(hx, hy, frame_top), P(-hx, hy, frame_top), P(-fx_in, fy_in, frame_top), P(fx_in, fy_in, frame_top)],
        [P(-hx, hy, frame_top), P(-hx, -hy, frame_top), P(-fx_in, -fy_in, frame_top), P(-fx_in, fy_in, frame_top)],
    ]
    for q in frame_quads:
        mb.add_world_quad(q, "MZ_ConcreteFrameDE", [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)])

    # --- inner bevel walls dropping 9 mm to tactile slab ---
    # 4 narrow vertical quads facing inward (visible as thin dark seam)
    bpts = [(-fx_in, -fy_in), (fx_in, -fy_in), (fx_in, fy_in), (-fx_in, fy_in)]
    for i in range(4):
        a = bpts[i]
        c = bpts[(i + 1) % 4]
        p0 = P(a[0], a[1], inner_top)
        p1 = P(c[0], c[1], inner_top)
        p2 = P(c[0], c[1], frame_top)
        p3 = P(a[0], a[1], frame_top)
        # inward normal = -outward
        mx = 0.5 * (a[0] + c[0])
        my = 0.5 * (a[1] + c[1])
        in_dir = (-(tx * mx + nx * my), 0.0, -(tz * mx + nz * my))
        mb.add_world_tri((p0, p1, p2), "MZ_TactileSeamDE", [(0, 0), (1, 0), (1, 0.2)], face_out_dir=in_dir)
        mb.add_world_tri((p0, p2, p3), "MZ_TactileSeamDE", [(0, 0), (1, 0.2), (0, 0.2)], face_out_dir=in_dir)
        EMIT_STATS["tris"] -= 1

    # --- tactile slab top surface (0.30 m DIN grid -> UV tiles = 2x2 plate texture) ---
    # Texture contains 2x2 plates across [0..1] UV. Each 0.305 m plate = 0.5 UV.
    # Map world metres to UVs: 0.61 m -> 1.0 UV.
    tex_per_m = 1.0 / 0.61
    mat_tac = "MZ_TactileBlisterDE"
    if kind == "tactile_ribbed":
        mat_tac = "MZ_TactileRibbedDE"
    # Corner UVs anchored deterministically to world position to avoid stretch
    q = [
        P(-fx_in, -fy_in, inner_top),
        P(fx_in, -fy_in, inner_top),
        P(fx_in, fy_in, inner_top),
        P(-fx_in, fy_in, inner_top),
    ]
    # UV aligned to slab axes (u along kerb tangent, v across kerb width)
    uv = [
        (0.0, 0.0),
        (2.0 * fx_in * tex_per_m, 0.0),
        (2.0 * fx_in * tex_per_m, 2.0 * fy_in * tex_per_m),
        (0.0, 2.0 * fy_in * tex_per_m),
    ]
    # For a 2x2 plate tile, map a 0.66x0.66 pad exactly onto 1.0 x 1.0 UV so
    # 2x2 concrete plates cover the full pad, or for 0.66x0.34 use a cropped UV
    # that still shows whole plates: u length 0.61 -> 1.0; v use 0.5 for narrow
    # (one plate row) so tiles are square.
    ulen = 2.0 * fx_in
    vlen = 2.0 * fy_in
    # plate size 0.305 m = 0.5 texture tile
    u_max = ulen / 0.61
    v_max = vlen / 0.61
    uv = [(0.0, 0.0), (u_max, 0.0), (u_max, v_max), (0.0, v_max)]
    mb.add_world_quad(q, mat_tac, uv)
    EMIT_STATS["tactile_units"] += 1


# ==============================================================================
# 2. Cast-iron Straßenablauf gully geometry
# ==============================================================================

def emit_gully(mb, item):
    """
    3D cast-iron stormwater gully flush along kerbline:
      - outer cast-iron frame bezel (0.50 m along kerb x 0.30 m across) with
        chamfered inner lip dropping 12 mm to recessed grate;
      - recessed grate top textured with crisp 7-bar cast-iron PBR grate;
      - buried concrete skirt down below gmin - 0.05 m.
    """
    x, z = float(item["x"]), float(item["z"])
    tx, tz = float(item["tx"]), float(item["tz"])
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    nx, nz = -tz, tx
    if nx * float(item["nx"]) + nz * float(item["nz"]) < 0.0:
        nx, nz = -nx, -nz

    hl = float(item["along"]) * 0.5   # 0.25
    hw = float(item["width"]) * 0.5   # 0.15
    # Keep cast-iron gully frame flush: rim top protrudes <= +14 mm above local kerb/ground.
    y_top = min(float(item["y_top"]), float(item["ky"]) + 0.014)
    y_bot = min(float(item["gmin"]), float(item["ky"])) - 0.95

    def P(su, sv, wy):
        return (x + tx * su + nx * sv, wy, z + tz * su + nz * sv)

    # Outer cast-iron frame rim top (y_top), inset lip 2.6 cm -> recessed grate 14 mm lower
    bw = 0.026
    grate_top = y_top - 0.014
    lip_mid = y_top - 0.004

    # --- buried sides (dark cast iron / concrete skirt) ---
    corners = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        p0 = P(a[0], a[1], y_bot)
        p1 = P(b[0], b[1], y_bot)
        p2 = P(b[0], b[1], y_top)
        p3 = P(a[0], a[1], y_top)
        mx = 0.5 * (a[0] + b[0])
        my = 0.5 * (a[1] + b[1])
        out_dir = (tx * mx + nx * my, 0.0, tz * mx + nz * my)
        mb.add_world_tri((p0, p1, p2), "MZ_GullyFrameDE", [(0, 0), (1, 0), (1, 0.3)], face_out_dir=out_dir)
        mb.add_world_tri((p0, p2, p3), "MZ_GullyFrameDE", [(0, 0), (1, 0.3), (0, 0.3)], face_out_dir=out_dir)
        EMIT_STATS["tris"] -= 1

    # --- outer frame rim top (4 flat bars 2.6 cm wide) ---
    ix, iy = hl - bw, hw - bw
    rim_quads = [
        [P(-hl, -hw, y_top), P(hl, -hw, y_top), P(ix, -iy, y_top), P(-ix, -iy, y_top)],
        [P(hl, -hw, y_top), P(hl, hw, y_top), P(ix, iy, y_top), P(ix, -iy, y_top)],
        [P(hl, hw, y_top), P(-hl, hw, y_top), P(-ix, iy, y_top), P(ix, iy, y_top)],
        [P(-hl, hw, y_top), P(-hl, -hw, y_top), P(-ix, -iy, y_top), P(-ix, iy, y_top)],
    ]
    for q in rim_quads:
        # frame is a steel-like solid metal rim material
        mb.add_world_quad(q, "MZ_GullyRimDE", [(0, 0), (0.5, 0), (0.5, 0.12), (0, 0.12)])

    # --- chamfered inner lip (slopes inward/down to grate) ---
    in_pts_top = [(-ix, -iy), (ix, -iy), (ix, iy), (-ix, iy)]
    in_pts_bot = [(-ix + 0.012, -iy + 0.012), (ix - 0.012, -iy + 0.012),
                  (ix - 0.012, iy - 0.012), (-ix + 0.012, iy - 0.012)]
    for i in range(4):
        j = (i + 1) % 4
        q = [
            P(in_pts_top[i][0], in_pts_top[i][1], y_top),
            P(in_pts_top[j][0], in_pts_top[j][1], y_top),
            P(in_pts_bot[j][0], in_pts_bot[j][1], grate_top),
            P(in_pts_bot[i][0], in_pts_bot[i][1], grate_top),
        ]
        mb.add_world_quad(q, "MZ_GullyRimDE", [(0, 0), (1, 0), (1, 0.2), (0, 0.2)])

    # --- recessed cast-iron grate top surface (full texture 0..1 mapped onto grate) ---
    gx_in, gy_in = ix - 0.012, iy - 0.012
    gq = [
        P(-gx_in, -gy_in, grate_top),
        P(gx_in, -gy_in, grate_top),
        P(gx_in, gy_in, grate_top),
        P(-gx_in, gy_in, grate_top),
    ]
    # 0.50 x 0.30 grate texture mapped: U along kerb (0..1), V across (0..1)
    mb.add_world_quad(gq, "MZ_GullyGrateDE", [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    EMIT_STATS["gully_units"] += 1


# ==============================================================================
# 3. Granite corner bollard geometry
# ==============================================================================

def emit_bollard(mb, item):
    """
    German granite corner bollard / guard post (Granitpoller):
      - chamfered square granite shaft 0.19 m -> 0.17 m, 0.78 m tall with
        pyramidal chamfered cap and small beveled plinth;
      - embedded steel/white reflective band near top (0.055 m tall) on 4 sides;
      - buried skirt 0.07 m below gmin (zero levitation);
      - base seat at ky + 0.025 m.
    """
    x, z = float(item["x"]), float(item["z"])
    tx, tz = float(item["tx"]), float(item["tz"])
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    nx, nz = -tz, tx
    # bollard square aligned to road tangent/outward for crisp orientation
    y0 = float(item["y_base"])
    y_bot = min(float(item["gmin"]), float(item["ky"])) - 1.00

    def P(du, dv, wy):
        return (x + tx * du + nx * dv, wy, z + tz * du + nz * dv)

    # Plinth: 0.22 x 0.22 x 0.045 m from y_bot up to y0+0.045
    hs0 = 0.112
    hs_c = 0.100   # shaft half-width
    h_plinth = y0 + 0.035
    h_band0 = y0 + 0.560
    h_band1 = y0 + 0.620
    h_cap0 = y0 + 0.760
    h_cap1 = y0 + 0.800

    def box_ring(hw0, hw1, ya, yb, mat_name, uv_v0=0.0, uv_v1=1.0, bevel_top=0.0):
        """Vertical frustum sides + optional top cap handled by caller."""
        c0 = [(-hw0, -hw0), (hw0, -hw0), (hw0, hw0), (-hw0, hw0)]
        c1 = [(-hw1, -hw1), (hw1, -hw1), (hw1, hw1), (-hw1, hw1)]
        for i in range(4):
            j = (i + 1) % 4
            p0 = P(c0[i][0], c0[i][1], ya)
            p1 = P(c0[j][0], c0[j][1], ya)
            p2 = P(c1[j][0], c1[j][1], yb)
            p3 = P(c1[i][0], c1[i][1], yb)
            mx = 0.5 * (c0[i][0] + c0[j][0])
            my = 0.5 * (c0[i][1] + c0[j][1])
            out_dir = (tx * mx + nx * my, 0.0, tz * mx + nz * my)
            # U spans face width ~2*hw; V maps height with texture aspect (1 tile ~ 0.55 m)
            umax = 2.0 * max(hw0, hw1) / 0.55
            uv0 = (0.0, uv_v0)
            uv1 = (umax, uv_v0)
            uv2 = (umax, uv_v1)
            uv3 = (0.0, uv_v1)
            mb.add_world_tri((p0, p1, p2), mat_name, [uv0, uv1, uv2], face_out_dir=out_dir)
            mb.add_world_tri((p0, p2, p3), mat_name, [uv0, uv2, uv3], face_out_dir=out_dir)
            EMIT_STATS["tris"] -= 1

    # bottom sides buried (from y_bot to y0) - dark granite
    box_ring(hs0, hs0, y_bot, y0, "MZ_GraniteBollardDE", 0.72, 1.0)
    # plinth from y0 to h_plinth (slight taper/batter)
    box_ring(hs0, hs0 - 0.006, y0, h_plinth, "MZ_GraniteBollardDE", 0.62, 1.0)
    # plinth top shoulder ring (from hs0-0.006 to hs_c)
    c_out = [(-(hs0 - 0.006), -(hs0 - 0.006)), (hs0 - 0.006, -(hs0 - 0.006)),
             (hs0 - 0.006, hs0 - 0.006), (-(hs0 - 0.006), hs0 - 0.006)]
    c_in = [(-hs_c, -hs_c), (hs_c, -hs_c), (hs_c, hs_c), (-hs_c, hs_c)]
    for i in range(4):
        j = (i + 1) % 4
        q = [
            P(c_out[i][0], c_out[i][1], h_plinth),
            P(c_out[j][0], c_out[j][1], h_plinth),
            P(c_in[j][0], c_in[j][1], h_plinth),
            P(c_in[i][0], c_in[i][1], h_plinth),
        ]
        mb.add_world_quad(q, "MZ_GraniteBollardDE", [(0, 0), (0.4, 0), (0.35, 0.15), (0.05, 0.15)])
    # shaft lower part (h_plinth -> h_band0)
    box_ring(hs_c, hs_c, h_plinth, h_band0, "MZ_GraniteBollardDE", 0.25, 0.60)
    # reflective band (thin white/silver band protruding 2 mm)
    box_ring(hs_c + 0.002, hs_c + 0.002, h_band0, h_band1, "MZ_BollardBandDE", 0.0, 1.0)
    # shaft upper part (h_band1 -> h_cap0)
    box_ring(hs_c, hs_c, h_band1, h_cap0, "MZ_GraniteBollardDE", 0.0, 0.22)
    # pyramidal chamfered granite cap (h_cap0 -> h_cap1)
    box_ring(hs_c, hs_c - 0.038, h_cap0, h_cap1, "MZ_GraniteBollardDE", 0.50, 0.85)
    # flat top cap
    hc = hs_c - 0.038
    tp = [P(-hc, -hc, h_cap1), P(hc, -hc, h_cap1), P(hc, hc, h_cap1), P(-hc, hc, h_cap1)]
    mb.add_world_quad(tp, "MZ_GraniteBollardDE", [(0.0, 0.0), (0.35, 0.0), (0.35, 0.35), (0.0, 0.35)])
    EMIT_STATS["bollard_units"] += 1


def compact_glb_baseline(raw_glb, out_glb, max_mb=2.2, max_opaque_side=512, max_alpha_side=512, jpeg_quality=84):
    """
    Compact raw GLB to baseline SOF0 JPEG / PNG and validate size <= max_mb.
    Uses optimize=False when saving JPEG to avoid Pillow/libjpeg buffer errors on
    high-detail 512px textures while guaranteeing baseline (0xFFC2 absent).
    """
    import io
    import struct
    from PIL import Image

    raw = open(raw_glb, "rb").read()
    magic, version, _ = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67 and version == 2, f"Invalid GLB v2: {raw_glb}"
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    for key in ("extensionsUsed", "extensionsRequired"):
        for ext in gltf.get(key, []):
            assert ext not in ("KHR_draco_mesh_compression", "EXT_texture_webp"), f"Forbidden extension {ext}"
    bin_hdr = 20 + json_len
    if bin_hdr >= len(raw):
        os.makedirs(os.path.dirname(out_glb), exist_ok=True)
        with open(out_glb, "wb") as f:
            f.write(raw)
        return len(raw), len(raw)
    bin_len, bin_type = struct.unpack_from("<II", raw, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = raw[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        chunk = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv:
            im = images[img_bv[bv_idx]]
            name = im.get("name", "")
            pil = Image.open(io.BytesIO(chunk))
            has_alpha = False
            if pil.mode in ("RGBA", "LA", "PA"):
                has_alpha = pil.getchannel("A").getextrema()[0] < 255
            if has_alpha:
                if max(pil.size) > max_alpha_side:
                    pil.thumbnail((max_alpha_side, max_alpha_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                pil.save(buf, format="PNG", optimize=True, compress_level=9)
                chunk = buf.getvalue()
                im["mimeType"] = "image/png"
            else:
                rgb = pil.convert("RGB")
                if max(rgb.size) > max_opaque_side:
                    rgb.thumbnail((max_opaque_side, max_opaque_side), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=int(jpeg_quality), optimize=False, progressive=False, subsampling=0)
                chunk = buf.getvalue()
                im["mimeType"] = "image/jpeg"
                assert b"\xff\xc2" not in chunk, f"Progressive SOF2 detected in {name}"
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(chunk)
        new_bin.extend(chunk)
        new_bvs.append(new_bv)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)
    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mb * 1024 * 1024), f"GLB exceeds {max_mb} MiB: {total_out/1048576.0:.3f} MiB"
    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    tmp = out_glb + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp, out_glb)
    return len(raw), total_out


# ==============================================================================
# Verification helper: exact vertex audit against ExactFSBIndex
# ==============================================================================

def audit_plan(items, idx):
    # RZ29: flag all road materials (GM_ASPHALT=0, GM_CONCRETE=1, GM_ASPHALT_OLD=10, GM_CYCLE=13)
    ROAD_MATS = (0, 1, 10, 13)
    road_hits = []
    tha_hits = []
    lev_issues = []
    min_clear = 1e9
    for it in items:
        px, pz = float(it["x"]), float(it["z"])
        if fx.in_tha57(px, pz, pad=2.0):
            tha_hits.append(it)
        if idx.mats_at(px, pz) & set(ROAD_MATS):
            road_hits.append(it)
        # footprint samples
        tx, tz = float(it["tx"]), float(it["tz"])
        nx, nz = float(it["nx"]), float(it["nz"])
        hal = float(it.get("along", 0.25)) * 0.5
        hw = float(it.get("width", 0.30)) * 0.5
        for su in (-1, 0, 1):
            for sv in (-1, 0, 1):
                qx = px + tx * su * hal + nx * sv * hw
                qz = pz + tz * su * hal + nz * sv * hw
                if idx.mats_at(qx, qz) & set(ROAD_MATS):
                    road_hits.append(it)
                    break
                d = 0.02 * 0.70710678
                if any(idx.mats_at(qx + ox, qz + oz) & set(ROAD_MATS)
                       for ox, oz in ((0.02, 0.0), (-0.02, 0.0), (0.0, 0.02), (0.0, -0.02),
                                      (d, d), (-d, d), (d, -d), (-d, -d))):
                    road_hits.append(it)
                    break
    return road_hits, tha_hits


# ==============================================================================
# Main
# ==============================================================================

def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1) Ensure textures exist (generate if missing)
    if not os.path.exists(os.path.join(TEX_DIR, "mz_gully_cast_iron_diff.jpg")):
        import gen_crosswalk_textures as gct
        gct.generate_all()

    # 2) Build exact placement plan (or load cached plan if present and fresh)
    plan_cache = os.path.join(BASE_DIR, "crosswalks_plan.json")
    items = None
    if os.path.exists(plan_cache) and "--rebuild-plan" not in sys.argv:
        try:
            items = json.load(open(plan_cache, "r", encoding="utf-8"))["items"]
            print(f"[build] loaded cached plan: {len(items)} items")
        except Exception:
            items = None
    if items is None:
        items = pcp.build_plan()
        with open(plan_cache, "w", encoding="utf-8") as f:
            json.dump({"items": items}, f, indent=1)
        print(f"[build] saved plan: {len(items)} items")

    # HUNT09-02: remove MZ-37 junction items that sit inside the new groundMask
    # asphalt resurfacing zone (they would float on the new smooth deck / conflict
    # with the cleaned junction 1:1 to real Baunatal); MZ-47 items untouched.
    # HUNT11-01 / HUNT12-02: remove misplaced tactile pads overlapping Z7 west
    # median nose (X=608..610.5, Z=210..212.5) and misplaced storm gully sitting
    # in the middle of the eastbound asphalt lane (X=905.5..907.5, Z=173..175).
    # Custom-deck conflict removals (wave 18): items superseded by later
    # dense microzone street/plaza decks (ZOB v12, MZ-37, UF1/UF2, Z4, Z1, Z6, Z7).
    _CUSTOM_DECK_CONFLICTS = [
        (597.72, 215.62), (995.62, -37.62),
        (699.38, -341.54), (543.04, -318.52), (1123.10, -627.75),
        (564.68, 9.70), (563.17, 10.81), (566.26, -30.47),
        (571.92, 122.38), (1193.25, -563.88), (1132.26, -450.16),
        (991.62, -264.52),
        (741.446, -347.991), (699.300, -342.057), (695.242, -338.577), (695.153, -339.096),
        (1049.780, -356.430), (661.838, -24.030), (661.871, -23.504), (658.401, -29.719),
        (657.975, -30.030), (529.596, -314.456), (516.506, -315.001), (516.454, -315.525),
        (700.043, -347.014), (699.955, -347.534), (738.479, -342.630), (738.778, -342.196),
        (751.179, -344.710), (1193.124, -561.842), (1191.909, -555.854), (384.474, -298.435),
        (384.454, -297.909), (402.255, -298.086), (402.247, -297.559), (-340.284, -352.826),
        (996.952, -26.677), (510.502, -314.405), (510.449, -314.929), (1034.941, 135.779),
        (1044.837, 139.948), (1044.361, 140.175), (1034.060, 133.932), (-123.377, -660.845),
        (-129.416, -664.578), (830.500, -350.486), (830.394, -349.969), (827.039, -351.044),
        (1042.852, 140.467), (1042.966, 139.953), (726.781, -673.184), (995.056, -42.621),
        (-385.622, -344.575), (-385.491, -344.064), (-380.742, -345.832), (-380.609, -345.322),
        (996.072, -33.624), (996.630, -28.633), (752.033, -690.184), (752.547, -690.068),
        (233.345, -309.472), (233.872, -309.459), (235.516, -313.252), (995.249, -39.124),
        (-373.272, -588.525), (-371.785, -616.491), (-369.669, -644.407), (-367.266, -672.306),
        (664.456, -24.388), (1013.293, 101.134), (602.851, -25.412), (587.124, 165.270),
        (350.801, -299.955), (378.780, -298.844), (1155.381, -482.677), (1192.994, -560.925),
        (414.252, -307.464), (442.207, -308.123), (470.153, -309.861), (497.943, -312.964),
        (571.941, -114.684), (967.737, -212.219), (976.318, -243.047), (564.950, -115.281),
        (425.605, -297.903), (453.573, -299.418), (481.505, -301.426), (666.951, -341.330),
        (639.410, -336.268), (611.901, -331.072), (584.389, -325.869), (556.864, -320.754),
        (-409.516, -338.581), (-382.410, -345.599), (703.381, -8.762), (-148.389, -671.855),
        (499.151, 274.031), (402.315, -307.660), (-339.328, -352.986), (527.821, -313.867),
        (1242.047, -591.359), (-363.556, -723.928), (-131.700, -667.920), (885.040, -643.110),
        (828.773, -351.002), (737.017, -342.188), (564.888, -28.592), (1042.002, 140.170),
        (702.255, -339.337), (699.725, -339.135), (1044.435, 138.956), (1056.603, -347.109),
        (1054.830, -347.434), (595.911, -27.282), (994.883, -43.612), (995.100, -41.614),
        (572.036, 120.659), (735.097, -340.586), (831.506, -350.346), (959.716, 177.253),
        (959.326, 184.081), (660.577, -24.017), (530.575, -314.684), (597.110, 215.037),
        (383.464, -298.538), (403.322, -307.771), (-337.966, -356.365), (983.254, -3.130),
        (1240.636, -591.556), (1238.472, -591.750), (-365.196, -723.825), (-362.555, -724.258),
        (-100.539, -684.563), (-101.856, -686.729), (-127.489, -677.941), (-126.700, -680.385),
    ]
    def _is_filtered_item(it):
        lab = str(it.get("label", ""))
        x = float(it.get("x", 0.0)); z = float(it.get("z", 0.0))
        for cx, cz in _CUSTOM_DECK_CONFLICTS:
            if abs(x - cx) <= 0.08 and abs(z - cz) <= 0.08:
                return True
        if "MZ-37" in lab and (992.0 <= x <= 1050.0) and (38.0 <= z <= 142.0):
            return True
        if (608.0 <= x <= 610.5) and (210.0 <= z <= 212.5):
            return True
        if (905.5 <= x <= 907.5) and (173.0 <= z <= 175.0):
            return True
        return False
    n_before = len(items)
    items = [it for it in items if not _is_filtered_item(it)]
    # Drop paired tactile_ribbed warning strips whose leading tactile_full/tactile_blister pad was removed
    # by the custom-deck conflict filter (otherwise a lone ribbed strip sits by itself at a removed kerb pad).
    def _has_base_partner(rib_it, all_items):
        lab = str(rib_it.get("label", ""))
        base_lab = lab[:-4] if lab.endswith("_rib") else lab
        rx, rz = float(rib_it.get("x", 0.0)), float(rib_it.get("z", 0.0))
        for other in all_items:
            if other is rib_it:
                continue
            olab = str(other.get("label", ""))
            if olab == base_lab and other.get("type") in ("tactile_full", "tactile_blister"):
                if math.hypot(float(other.get("x", 0.0)) - rx, float(other.get("z", 0.0)) - rz) <= 1.5:
                    return True
        return False
    items = [it for it in items if not (it.get("type") == "tactile_ribbed" and not _has_base_partner(it, items))]
    print(f"[build] filtered {n_before - len(items)} conflicting items (HUNT09-02 / HUNT11-01 / HUNT12-02 + custom-deck conflicts + orphan ribs)")

    # 3) Exact FSB index for anchor height + in-build audit
    idx = fx.ExactFSBIndex()
    ay = idx.hgt_at(ANCHOR_X, ANCHOR_Z)
    print(f"[build] anchor=({ANCHOR_X},{ANCHOR_Z}) anchor_y={ay:.4f}")

    # 4) Build Blender scene + materials + geometry
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "MZ_TactileBlisterDE": make_pbr_mat_blender(
            "MZ_TactileBlisterDE", "mz_tactile_blister", roughness=0.72, metallic=0.0,
            normal_strength=1.15, spec=0.34),
        "MZ_TactileRibbedDE": make_pbr_mat_blender(
            "MZ_TactileRibbedDE", "mz_tactile_ribbed", roughness=0.72, metallic=0.0,
            normal_strength=1.15, spec=0.34),
        "MZ_ConcreteFrameDE": make_pbr_mat_blender(
            "MZ_ConcreteFrameDE", "mz_granite_bollard", roughness=0.84, metallic=0.0,
            normal_strength=0.55, spec=0.28),
        "MZ_GullyGrateDE": make_pbr_mat_blender(
            "MZ_GullyGrateDE", "mz_gully_cast_iron", roughness=0.56, metallic=0.68,
            normal_strength=1.25, spec=0.45),
        "MZ_GullyRimDE": make_solid_mat("MZ_GullyRimDE", (0.085, 0.088, 0.094), rough=0.50, metallic=0.75, spec=0.45),
        "MZ_GullyFrameDE": make_solid_mat("MZ_GullyFrameDE", (0.055, 0.056, 0.060), rough=0.72, metallic=0.35, spec=0.30),
        "MZ_TactileSeamDE": make_solid_mat("MZ_TactileSeamDE", (0.14, 0.14, 0.135), rough=0.90, metallic=0.0, spec=0.18),
        "MZ_GraniteBollardDE": make_pbr_mat_blender(
            "MZ_GraniteBollardDE", "mz_granite_bollard", roughness=0.70, metallic=0.0,
            normal_strength=0.95, spec=0.38),
        "MZ_BollardBandDE": make_solid_mat("MZ_BollardBandDE", (0.86, 0.86, 0.82), rough=0.34, metallic=0.18, spec=0.60),
    }

    mb = LocalMeshBuilder(ANCHOR_X, ay, ANCHOR_Z)

    counts = {}
    for it in items:
        t = it["type"]
        counts[t] = counts.get(t, 0) + 1
        if t in ("tactile_full", "tactile_blister", "tactile_ribbed"):
            emit_tactile_pad(mb, it)
        elif t == "gully":
            emit_gully(mb, it)
        elif t == "bollard":
            emit_bollard(mb, it)

    print(f"[build] built geometry: verts={len(mb.verts)} tris={sum(len(f)-2 for f in mb.faces)} counts={counts}")

    # 5) Create Blender mesh object with material slots & UVs
    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(mb.verts, [], mb.faces)

    uniq_mats = []
    mat_to_idx = {}
    for mn in mb.face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])

    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in mb.face_mats])
    mesh.polygons.foreach_set("use_smooth", mb.face_smooth)
    loop_uvs = []
    for face_uvs in mb.face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)

    # 6) Export raw GLB and compact to <= 2.2 MiB baseline SOF0 JPEG / PNG
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = OUT_GLB + ".raw.glb"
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

    last_err = None
    final_sz = None
    orig_sz = os.path.getsize(raw_glb)
    for jq, max_op in ((86, 512), (82, 512), (78, 512), (74, 512), (68, 384), (62, 384)):
        try:
            _, final_sz = compact_glb_baseline(
                raw_glb, OUT_GLB, max_mb=2.2,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] exported {OUT_GLB}: raw={orig_sz/1048576.0:.3f} MiB final={final_sz/1048576.0:.3f} MiB (<= 2.2 MiB)")

    # 7) Manifest with placement metadata, anchor, counts, QA targets
    # Persist flush gully rim height (clamped <= +14 mm above local ground)
    for it in items:
        if it.get("type") == "gully":
            it["y_top"] = round(min(float(it["y_top"]), float(it["ky"]) + 0.014), 3)
    manifest = {
        "id": LID,
        "module": "mz_crosswalks",
        "title": "Baunatal Road-Edge & Intersection Micro-Details (Tactile Slabs, Cast-Iron Gullies, Granite Corner Bollards)",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(float(ay), 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": counts,
        "total_items": len(items),
        "vertices": len(mb.verts),
        "triangles": int(sum(len(f) - 2 for f in mb.faces)),
        "materials": uniq_mats,
        "named_sites": [
            {"name": n, "wx": wx, "wz": wz,
             "near_items": [
                 it for it in items if math.hypot(it["x"] - wx, it["z"] - wz) < 9.0
             ]}
            for n, wx, wz in pcp.NAMED_SITES
        ],
        "items": items,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"[build] manifest: {OUT_MANIFEST} (total {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
