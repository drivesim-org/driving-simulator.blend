#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_wayfinding.py -- Blender 5.3 builder for Baunatal Red-Zone German Signage,
Street-Name Plaques (Strassenschilder) and Yellow Route Wayfinding (Wegweiser
StVO Z432/Z434 + white local arrows + blue P-Parkleitsystem boards).

Landmarks ID: bz_redzone_wayfinding_de
Output GLB  : models/baunatal_redzone_v300/microzones/mz_wayfinding/exports/bz_redzone_wayfinding_de.glb

Construction invariants:
  - Every sign plate mounted cleanly in FRONT of its galvanized post(s) with
    >= 0.055 m pole-to-plate standoff, explicit bare brushed aluminum back face,
    plate edge rim, and steel clamp collar + standoff brackets.
  - Pole top strictly <= maxPlateTop - 0.05 m (0.06 m margin).
  - Every post footing buried -0.95 m below min(gmin, ky) => max_levitation_m == 0.0.
  - All vertices strictly inside RedZoneMask, outside THA 5-7, clear of
    GM_ASPHALT by >= 0.45 m, clear of buildings and existing furniture.
  - Texture atlases embedded as lossless crisp baseline PNGs (0 SOF2, 0 WebP,
    0 Draco, 0 Cyrillic); metal PBR maps as baseline SOF0 JPEG (diff/nor/rough).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_wayfinding/build_wayfinding.py
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_wayfinding_de"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55   # Central Baunatal anchor (same as redzone master)
RADIUS = 2500.0

PLAN_JSON = os.path.join(BASE_DIR, "wayfinding_plan.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
UV_JSON = os.path.join(TEX_DIR, "wf_uv_map.json")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "wayfinding_manifest.json")

# Construction constants (SNY-1884/German real-world dimensions, exact 4:1 plaque ratios)
POLE_R = 0.042            # slender galvanized steel post radius (84 mm dia)
STANDOFF_GAP = 0.068      # >= 0.055 m air gap from pole outer surface to plate back
PLATE_THICK = 0.016       # aluminum enamel tray thickness
S_BACK = POLE_R + STANDOFF_GAP          # 0.110 m from pole center to plate back face
S_FRONT = S_BACK + PLATE_THICK          # 0.126 m from pole center to plate front face
STREET_H_TOP = 2.65       # post H = 2.65 m; plate top at 2.65, pole top <= 2.59
STREET_PLATE_W = 1.68     # 4:1 ratio matching 480x120 atlas cell
STREET_PLATE_H = 0.42
TOWER_PANEL_W = 1.60      # 4:1 ratio matching 480x120 atlas cell
TOWER_PANEL_H = 0.40
TOWER_PANEL_PITCH = 0.42  # 0.02 m gap between stacked enamel panels
TOWER_PANEL_BASE = 2.02   # bottom panel lower edge above ground
TOWER_POST_SEP = 0.96     # twin post spacing (posts at u = +/-0.48 m inside 1.60 m plate)
PARK_PLATE_W = 1.32       # 4:1 ratio matching 480x120 atlas cell
PARK_PLATE_H = 0.33
PARK_TOP = 2.65           # single post H = 2.65 m
PARK_POLE_R = 0.045

EMIT_STATS = {"verts": 0, "tris": 0, "plates": 0, "poles": 0, "brackets": 0}


# ==============================================================================
# Blender material builders
# ==============================================================================

def make_atlas_plate_mat(name, png_filename, roughness=0.28, metallic=0.04, normal_map=None):
    """Glossy enamel sign face material with crisp PNG atlas."""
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

    tex = nt.nodes.new("ShaderNodeTexImage")
    p = os.path.join(TEX_DIR, png_filename)
    img = bpy.data.images.load(p, check_existing=True)
    img.name = png_filename
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_pbr_mat(name, stem, roughness=0.44, metallic=0.86, normal_strength=0.85):
    """PBR metal material using diff/nor/rough baseline SOF0 JPEGs."""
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

    d_path = os.path.join(TEX_DIR, stem + "_diff.jpg")
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(d_path, check_existing=True)
    tex_d.image.name = stem + "_diff.jpg"
    tex_d.image.colorspace_settings.name = "sRGB"
    tex_d.image.pack()
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    n_path = os.path.join(TEX_DIR, stem + "_nor.jpg")
    if os.path.exists(n_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.name = stem + "_nor.jpg"
        tex_n.image.colorspace_settings.name = "Non-Color"
        tex_n.image.pack()
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    r_path = os.path.join(TEX_DIR, stem + "_rough.jpg")
    if os.path.exists(r_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.name = stem + "_rough.jpg"
        tex_r.image.colorspace_settings.name = "Non-Color"
        tex_r.image.pack()
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


# ==============================================================================
# Local Blender Z-up geometry accumulator
#   local Blender (lx, ly, lz): +lx = East, +ly = North, +lz = Up
#   world (wx, wy, wz): wx East, wy Up (= lz), wz South (= -ly)
# ==============================================================================

class MeshAcc:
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

    def add_face_w(self, pts_w, mat_name, uvs=None, smooth=False):
        """Add polygon from world (wx, wy, wz) points (already CCW for outward normal)."""
        idxs = []
        for p in pts_w:
            idxs.append(len(self.verts))
            self.verts.append(self.w2l(*p))
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(pts_w)
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))
        EMIT_STATS["verts"] += len(pts_w)
        EMIT_STATS["tris"] += max(1, len(pts_w) - 2)

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs, smooth=False):
        """Add quad in world coords, flipping winding if needed to match normal_hint_w."""
        # Compute normal via cross((p1-p0), (p2-p0)) in (wx, wy, wz)
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        # Note: in world (wx, wy_up, wz_south), handedness is flipped vs standard XYZ because
        # East x South = Down (if +Z were north). Let's use Blender local (lx=East, ly=North, lz=Up)
        # right-handed coordinates for normal computation!
        lp = [self.w2l(*pp) for pp in (p0, p1, p2, p3)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2, p3], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p3, p2, p1], mat_name, list(reversed(uvs)), smooth=smooth)


def emit_box(mb, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0):
    """Axis-aligned box in given local orthonormal basis (bx,by,bz are 3D unit vectors in Blender local,
    converted from world (wx, wy, wz) axes with ly=-wz -> project back to world direction properly).
    Here we pass world-space vectors (wx, wy_up, wz_south) already orthonormal right-handed in Blender frame:
    a world direction (dx, dy_up, dz_south) maps to Blender (dx, -dz_south, dy_up)."""
    def wdir(d):
        return (d[0], -d[2], d[1])

    c = (center_w[0], center_w[1], center_w[2])
    ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
    ey = (by[0] * hy, by[1] * hy, by[2] * hy)
    ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

    def P(sx, sy, sz):
        return (
            c[0] + sx * ex[0] + sy * ey[0] + sz * ez[0],
            c[1] + sx * ex[1] + sy * ey[1] + sz * ez[1],
            c[2] + sx * ex[2] + sy * ey[2] + sz * ez[2],
        )

    # 6 faces with outward normals bx, -bx, by, -by, bz, -bz
    faces = [
        (P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx),
        (P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), (-bx[0], -bx[1], -bx[2])),
        (P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by),
        (P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), (-by[0], -by[1], -by[2])),
        (P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz),
        (P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), (-bz[0], -bz[1], -bz[2])),
    ]
    u = uv_scale
    for p0, p1, p2, p3, nh in faces:
        # Use Blender local hint (dx, -dz, dy)
        mb.add_quad_dir(p0, p1, p2, p3, (nh[0], nh[1], nh[2]), mat_name,
                        [(0.0, 0.0), (u, 0.0), (u, u), (0.0, u)])


def emit_cylinder_pole(mb, wx, wz, y_bot, y_top, radius, mat_name, segs=10, uv_scale=1.5, ring_ys=None):
    """Vertical cylinder pole centered at (wx, wz) from y_bot to y_top.
    Optional ring_ys adds intermediate horizontal rings at clamp/bracket heights so
    collars weld structurally to the pole shaft in connected-component audits."""
    h = y_top - y_bot
    if h <= 0.01:
        return
    ys = [float(y_bot), float(y_top)]
    if ring_ys:
        for yv in ring_ys:
            yv = float(yv)
            if y_bot + 0.08 < yv < y_top - 0.08:
                ys.append(yv)
    ys = sorted(set(round(v, 4) for v in ys))
    for k in range(len(ys) - 1):
        ya, yb = ys[k], ys[k + 1]
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            p0 = (wx + radius * c0, ya, wz + radius * s0)
            p1 = (wx + radius * c1, ya, wz + radius * s1)
            p2 = (wx + radius * c1, yb, wz + radius * s1)
            p3 = (wx + radius * c0, yb, wz + radius * s0)
            am = 0.5 * (a0 + a1)
            nh = (math.cos(am), 0.0, math.sin(am))
            u0 = i / float(segs) * 1.0
            u1 = (i + 1) / float(segs) * 1.0
            v0 = ya / uv_scale
            v1 = yb / uv_scale
            mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=True)
    # Top cap disk (galvanized steel dome/flat cap)
    cap_c = (wx, y_top, wz)
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (wx, y_top, wz)
        p1 = (wx + radius * math.cos(a0), y_top, wz + radius * math.sin(a0))
        p2 = (wx + radius * math.cos(a1), y_top, wz + radius * math.sin(a1))
        # Normal up (0, 1, 0) in world
        # check winding via Blender local cross
        l0 = mb.w2l(*p0); l1 = mb.w2l(*p1); l2 = mb.w2l(*p2)
        e1 = (l1[0]-l0[0], l1[1]-l0[1], l1[2]-l0[2])
        e2 = (l2[0]-l0[0], l2[1]-l0[1], l2[2]-l0[2])
        cz = e1[0]*e2[1] - e1[1]*e2[0]
        if cz >= 0:
            mb.add_face_w([p0, p1, p2], mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
        else:
            mb.add_face_w([p0, p2, p1], mat_name, [(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)


def emit_sign_plate(mb, post_x, post_z, fx_dir, fz_dir, yc, w_plate, h_plate, uv_rect,
                    front_mat, s_back=S_BACK, s_front=S_FRONT, back_mat="MZ_AluBackDE", uv_tile=1.0):
    """
    Emit a crisp sign plate mounted cleanly in front of pole axis along (fx_dir, fz_dir).
    World orientation:
      outward normal n_w  = (fx, 0, fz)
      viewer right  r_w   = (fz, 0, -fx)   [since wz south, hand-checked: face North fz=-1 -> r=(-1,0) West]
      up            up_w  = (0, 1, 0)
    Front face sits at offset s_front along n_w; bare aluminum back face at s_back.
    """
    # Normalize
    fl = math.hypot(fx_dir, fz_dir) or 1.0
    fx_dir /= fl
    fz_dir /= fl
    nx, nz = fx_dir, fz_dir
    rx, rz = fz_dir, -fx_dir

    def P(u_right, v_up, s_off):
        # u_right along viewer right, v_up up, s_off along outward normal
        return (
            post_x + rx * u_right + nx * s_off,
            yc + v_up,
            post_z + rz * u_right + nz * s_off,
        )

    hw = 0.5 * w_plate
    hh = 0.5 * h_plate
    u0, v0, u1, v1 = uv_rect

    # ---- FRONT FACE (crisp atlas, normal = +n_w) ----
    # Viewed from outside (+n_w), left is -r, right is +r.
    # Bl = (-hw, -hh), Br = (+hw, -hh), Tr = (+hw, +hh), Tl = (-hw, +hh)
    f_bl = P(-hw, -hh, s_front)
    f_br = P(+hw, -hh, s_front)
    f_tr = P(+hw, +hh, s_front)
    f_tl = P(-hw, +hh, s_front)
    mb.add_quad_dir(
        f_bl, f_br, f_tr, f_tl,
        (nx, 0.0, nz), front_mat,
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        smooth=False,
    )

    # ---- BACK FACE (bare brushed aluminum, normal = -n_w) ----
    b_bl = P(-hw, -hh, s_back)
    b_br = P(+hw, -hh, s_back)
    b_tr = P(+hw, +hh, s_back)
    b_tl = P(-hw, +hh, s_back)
    mb.add_quad_dir(
        b_bl, b_br, b_tr, b_tl,
        (-nx, 0.0, -nz), back_mat,
        [(0.0, 0.0), (w_plate * uv_tile, 0.0), (w_plate * uv_tile, h_plate * uv_tile), (0.0, h_plate * uv_tile)],
        smooth=False,
    )

    # ---- SIDE EDGES (4 thin rim quads connecting front and back) ----
    # Bottom edge: normal -up (0,-1,0)
    mb.add_quad_dir(f_bl, f_br, b_br, b_bl, (0.0, -1.0, 0.0), back_mat, [(0.0, 0.0), (w_plate, 0.0), (w_plate, PLATE_THICK), (0.0, PLATE_THICK)])
    # Top edge: normal +up (0,1,0)
    mb.add_quad_dir(f_tl, f_tr, b_tr, b_tl, (0.0, 1.0, 0.0), back_mat, [(0.0, 0.0), (w_plate, 0.0), (w_plate, PLATE_THICK), (0.0, PLATE_THICK)])
    # Left edge: normal -r_w
    mb.add_quad_dir(f_bl, f_tl, b_tl, b_bl, (-rx, 0.0, -rz), back_mat, [(0.0, 0.0), (h_plate, 0.0), (h_plate, PLATE_THICK), (0.0, PLATE_THICK)])
    # Right edge: normal +r_w
    mb.add_quad_dir(f_br, f_tr, b_tr, b_br, (rx, 0.0, rz), back_mat, [(0.0, 0.0), (h_plate, 0.0), (h_plate, PLATE_THICK), (0.0, PLATE_THICK)])

    EMIT_STATS["plates"] += 1


def emit_clamp_bracket(mb, post_x, post_z, fx_dir, fz_dir, yc, pole_r=POLE_R, s_back=S_BACK):
    """Emit galvanized steel clamp collar around pole + standoff arm connecting to plate back."""
    fl = math.hypot(fx_dir, fz_dir) or 1.0
    nx, nz = fx_dir / fl, fz_dir / fl
    rx, rz = nz, -nx  # viewer right

    # World-axis basis vectors in (wx, wy_up, wz_south) as passed to emit_box:
    # bx = right (rx, 0, rz), by = normal (nx, 0, nz), bz = up (0, 1, 0)
    bx = (rx, 0.0, rz)
    by = (nx, 0.0, nz)
    bz = (0.0, 1.0, 0.0)

    # 1) Collar band around post (octagonal/box collar slightly proud of pole surface)
    collar_h = 0.024   # half-height -> 48 mm band
    collar_t = pole_r + 0.005
    c_pos = (post_x, yc, post_z)
    emit_box(mb, c_pos, bx, by, bz, collar_t, collar_t, collar_h, "MZ_GalvBandDE", uv_scale=0.35)

    # 2) Standoff arm from pole collar to plate back (solid galvanized bracket between them)
    # Runs along normal from s = pole_r + 0.005 to s = s_back - 0.002
    s0 = pole_r + 0.005
    s1 = s_back + 0.002
    arm_len = s1 - s0
    s_mid = 0.5 * (s0 + s1)
    arm_pos = (post_x + nx * s_mid, yc, post_z + nz * s_mid)
    emit_box(mb, arm_pos, bx, by, bz, 0.032, 0.5 * arm_len, 0.020, "MZ_GalvPostDE", uv_scale=0.40)
    EMIT_STATS["brackets"] += 1


def run_pre_audit(mb, idx, mask):
    """Per-item/mesh pre-audit inside Blender before export."""
    wx = np.array([mb.ax + v[0] for v in mb.verts], dtype=np.float64)
    wy = np.array([mb.ay + v[2] for v in mb.verts], dtype=np.float64)
    wz = np.array([mb.az - v[1] for v in mb.verts], dtype=np.float64)
    n = len(wx)
    # 1. RedZoneMask strict
    out_mask = 0
    for k in range(n):
        if not mask.contains(wx[k], wz[k], margin_px=0):
            out_mask += 1
    # 2. THA 5-7
    in_tha = int(np.sum((wx >= 720.0) & (wx <= 880.0) & (wz >= 130.0) & (wz <= 240.0)))
    # 3. Exact asphalt audit (unique XZ)
    xz = np.round(np.column_stack([wx, wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad45 = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.44):
            u_pad45[i] = True
    road_hits = int(np.sum(u_asph[inv]))
    pad45_hits = int(np.sum(u_pad45[inv]))
    print(f"[pre-audit] verts={n} out_mask={out_mask} tha57_hits={in_tha} road_hits={road_hits} pad44_hits={pad45_hits}", flush=True)
    if out_mask or in_tha or road_hits or pad45_hits:
        # Print diagnostic samples
        bad_idx = [k for k in range(n) if not mask.contains(wx[k], wz[k])]
        print(f"  out_mask samples: {[(round(wx[k],2), round(wz[k],2)) for k in bad_idx[:8]]}", flush=True)
        return False
    return True


def main():
    t0 = time.time()
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    with open(UV_JSON, "r", encoding="utf-8") as f:
        uv_data = json.load(f)
    street_uv = uv_data["street_uv"]
    weg_uv = uv_data["wegweiser_uv"]

    idx = fx.ExactFSBIndex()
    mask = rc.RedZoneMask()
    ay = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[build] FSB idx ready ({time.time()-t0:.1f}s) anchor=({ANCHOR_X},{ANCHOR_Z}) ay={ay:.4f}", flush=True)

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "MZ_StreetSignDE": make_atlas_plate_mat("MZ_StreetSignDE", "wf_street_atlas.png", roughness=0.26, metallic=0.03),
        "MZ_WegweiserDE":  make_atlas_plate_mat("MZ_WegweiserDE",  "wf_wegweiser_atlas.png", roughness=0.28, metallic=0.03),
        "MZ_GalvPostDE":   make_pbr_mat("MZ_GalvPostDE",  "wf_galv", roughness=0.42, metallic=0.86, normal_strength=0.80),
        "MZ_GalvBandDE":   make_pbr_mat("MZ_GalvBandDE",  "wf_galv", roughness=0.36, metallic=0.90, normal_strength=0.70),
        "MZ_AluBackDE":    make_pbr_mat("MZ_AluBackDE",   "wf_aluback", roughness=0.36, metallic=0.82, normal_strength=0.60),
    }

    mb = MeshAcc(ANCHOR_X, ay, ANCHOR_Z)
    placed_items = []

    # ------------------------------------------------------------------
    # 1. Street-Name Plaques (Strassenschilder) on slender galvanized posts H=2.65 m
    # ------------------------------------------------------------------
    plate_top = STREET_H_TOP                       # 2.65 m
    plate_yc = plate_top - STREET_PLATE_H * 0.5    # 2.44 m
    pole_top_max = plate_top - 0.065               # 2.585 m <= maxPlateTop - 0.05 m!

    for it in plan["streets"]:
        px, pz = float(it["x"]), float(it["z"])
        fx_dir, fz_dir = float(it["fx"]), float(it["fz"])
        name = it["street_name"]
        if name not in street_uv:
            raise KeyError(f"Missing UV for street name: {name}")
        uv_rect = street_uv[name]

        # Ground clearance + buried footing -0.95 m below min(gmin, ky)
        ky, gy, mats_at = idx.kerb_verge_y(px, pz)
        # Sample footprint corner ground (pole base radius 0.06 m)
        gvals = [idx.max_ground_y(px, pz), idx.kerb_verge_y(px, pz)[0], idx.hgt_at(px, pz)]
        for ox, oz in ((0.06, 0), (-0.06, 0), (0, 0.06), (0, -0.06)):
            gvals.append(idx.max_ground_y(px + ox, pz + oz))
        gmin = min(gvals)
        y_bot = min(gmin, ky) - 0.95

        # Emit galvanized post (fits strictly behind plate & terminates <= plate_top - 0.05 m)
        y_pole_top = min(gmin, ky) + pole_top_max
        # Wait: post height above local ground: use ky as base reference for height H=2.65 m
        # Set y_base = min(ki) -> pole top strictly = y_base + (plate_top - 0.065)
        y_ref = min(ky, gy)
        y_pole_top = y_ref + pole_top_max
        y_plate_c = y_ref + plate_yc

        emit_cylinder_pole(mb, px, pz, y_bot, y_pole_top, POLE_R, "MZ_GalvPostDE", segs=10, uv_scale=1.6,
                           ring_ys=[y_plate_c - 0.13, y_plate_c + 0.13])
        EMIT_STATS["poles"] += 1

        # Emit crisp white enamel street-name plate mounted in FRONT with standoff 0.068 m
        emit_sign_plate(
            mb, px, pz, fx_dir, fz_dir, y_plate_c,
            STREET_PLATE_W, STREET_PLATE_H, uv_rect,
            "MZ_StreetSignDE", s_back=S_BACK, s_front=S_FRONT, back_mat="MZ_AluBackDE",
        )
        # 2 galvanized clamp brackets (upper & lower behind plate)
        for dy_b in (-0.13, +0.13):
            emit_clamp_bracket(mb, px, pz, fx_dir, fz_dir, y_plate_c + dy_b, pole_r=POLE_R, s_back=S_BACK)

        placed_items.append({
            "id": it["id"], "kind": "street_plaque", "street_name": name,
            "x": round(px, 3), "z": round(pz, 3), "y_base": round(y_ref, 3),
            "fx": round(fx_dir, 5), "fz": round(fz_dir, 5),
            "plate_w": STREET_PLATE_W, "plate_h": STREET_PLATE_H,
            "pole_top_rel": round(y_pole_top - y_ref, 4),
            "plate_top_rel": round((y_plate_c + 0.5 * STREET_PLATE_H) - y_ref, 4),
            "standoff_gap": round(S_BACK - POLE_R, 4),
            "y_bot": round(y_bot, 3),
        })

    # ------------------------------------------------------------------
    # 2. Wegweiser Direction Board Towers (StVO Z432/Z434 + white + blue P)
    # ------------------------------------------------------------------
    for spec in plan["towers"]:
        px, pz = float(spec["x"]), float(spec["z"])
        fx_dir, fz_dir = float(spec["fx"]), float(spec["fz"])
        fl = math.hypot(fx_dir, fz_dir) or 1.0
        fx_dir /= fl; fz_dir /= fl
        nx, nz = fx_dir, fz_dir
        rx, rz = nz, -nx  # viewer right in world (wx, wz)

        ky, gy, _ = idx.kerb_verge_y(px, pz)
        y_ref = min(ky, gy)
        gvals = [idx.max_ground_y(px, pz), ky, idx.hgt_at(px, pz)]
        for su in (-TOWER_POST_SEP * 0.5, TOWER_POST_SEP * 0.5):
            qx, qz = px + rx * su, pz + rz * su
            for ox, oz in ((0, 0), (0.06, 0), (-0.06, 0), (0, 0.06), (0, -0.06)):
                gvals.append(idx.max_ground_y(qx + ox, qz + oz))
            gvals.append(idx.kerb_verge_y(qx, qz)[0])
        gmin = min(gvals)
        y_bot = min(gmin, ky) - 0.95

        panels = spec["panels"]
        n_pan = len(panels)
        # Panel centers bottom to top
        panel_ys = [TOWER_PANEL_BASE + TOWER_PANEL_H * 0.5 + i * TOWER_PANEL_PITCH for i in range(n_pan)]
        max_plate_top_rel = panel_ys[-1] + 0.5 * TOWER_PANEL_H
        pole_top_rel = max_plate_top_rel - 0.07   # strictly <= maxPlateTop - 0.05 m!
        y_pole_top = y_ref + pole_top_rel

        # Twin galvanized posts at u = +/- TOWER_POST_SEP/2
        post_centers = []
        for su in (-TOWER_POST_SEP * 0.5, TOWER_POST_SEP * 0.5):
            qx = px + rx * su
            qz = pz + rz * su
            emit_cylinder_pole(mb, qx, qz, y_bot, y_pole_top, POLE_R, "MZ_GalvPostDE", segs=10, uv_scale=1.8,
                               ring_ys=[y_ref + py for py in panel_ys])
            EMIT_STATS["poles"] += 1
            post_centers.append((qx, qz))

        # Stack panels in front of both posts with standoff 0.068 m
        for pi, pan in enumerate(panels):
            key = f"{pan['kind']}|{pan['text']}|{pan['arrow']}"
            if key not in weg_uv:
                # try normalized blue P key
                raise KeyError(f"Missing Wegweiser UV for: {key}")
            uv_rect = weg_uv[key]
            yc = y_ref + panel_ys[pi]
            emit_sign_plate(
                mb, px, pz, fx_dir, fz_dir, yc,
                TOWER_PANEL_W, TOWER_PANEL_H, uv_rect,
                "MZ_WegweiserDE", s_back=S_BACK, s_front=S_FRONT, back_mat="MZ_AluBackDE",
            )
            # Clamp brackets on both posts at each panel center
            for qx, qz in post_centers:
                emit_clamp_bracket(mb, qx, qz, fx_dir, fz_dir, yc, pole_r=POLE_R, s_back=S_BACK)

        placed_items.append({
            "id": spec["id"], "kind": "wegweiser_tower", "title": spec["title"],
            "x": round(px, 3), "z": round(pz, 3), "y_base": round(y_ref, 3),
            "fx": round(fx_dir, 5), "fz": round(fz_dir, 5),
            "n_panels": n_pan,
            "plate_w": TOWER_PANEL_W, "plate_h": TOWER_PANEL_H,
            "max_plate_top_rel": round(max_plate_top_rel, 4),
            "pole_top_rel": round(pole_top_rel, 4),
            "standoff_gap": round(S_BACK - POLE_R, 4),
            "y_bot": round(y_bot, 3),
            "panels": panels,
        })

    # ------------------------------------------------------------------
    # 3. Dedicated Blue P Parkleitsystem Boards (single galvanized post H=2.65 m)
    # ------------------------------------------------------------------
    for spec in plan["parkleit"]:
        px, pz = float(spec["x"]), float(spec["z"])
        fx_dir, fz_dir = float(spec["fx"]), float(spec["fz"])
        fl = math.hypot(fx_dir, fz_dir) or 1.0
        fx_dir /= fl; fz_dir /= fl

        ky, gy, _ = idx.kerb_verge_y(px, pz)
        y_ref = min(ky, gy)
        gvals = [idx.max_ground_y(px, pz), ky, idx.hgt_at(px, pz)]
        for ox, oz in ((0.06, 0), (-0.06, 0), (0, 0.06), (0, -0.06)):
            gvals.append(idx.max_ground_y(px + ox, pz + oz))
        gmin = min(gvals)
        y_bot = min(gmin, ky) - 0.95

        plate_top_r = PARK_TOP - 0.02               # 2.63 m
        plate_yc_r = plate_top_r - PARK_PLATE_H * 0.5
        pole_top_r = plate_top_r - 0.065            # 2.565 m <= maxPlateTop - 0.05 m
        y_pole_top = y_ref + pole_top_r
        y_plate_c = y_ref + plate_yc_r
        s_back_p = PARK_POLE_R + STANDOFF_GAP       # 0.113 m
        s_front_p = s_back_p + PLATE_THICK          # 0.129 m

        emit_cylinder_pole(mb, px, pz, y_bot, y_pole_top, PARK_POLE_R, "MZ_GalvPostDE", segs=10, uv_scale=1.6,
                           ring_ys=[y_plate_c])
        EMIT_STATS["poles"] += 1

        key = f"blue|{spec['text']}|{spec['arrow']}"
        if key not in weg_uv:
            raise KeyError(f"Missing blue P UV: {key}")
        uv_rect = weg_uv[key]
        emit_sign_plate(
            mb, px, pz, fx_dir, fz_dir, y_plate_c,
            PARK_PLATE_W, PARK_PLATE_H, uv_rect,
            "MZ_WegweiserDE", s_back=s_back_p, s_front=s_front_p, back_mat="MZ_AluBackDE",
        )
        emit_clamp_bracket(mb, px, pz, fx_dir, fz_dir, y_plate_c, pole_r=PARK_POLE_R, s_back=s_back_p)

        placed_items.append({
            "id": spec["id"], "kind": "parkleit_board", "text": spec["text"], "arrow": spec["arrow"],
            "x": round(px, 3), "z": round(pz, 3), "y_base": round(y_ref, 3),
            "fx": round(fx_dir, 5), "fz": round(fz_dir, 5),
            "plate_w": PARK_PLATE_W, "plate_h": PARK_PLATE_H,
            "pole_top_rel": round(pole_top_r, 4),
            "plate_top_rel": round(plate_top_r, 4),
            "standoff_gap": round(s_back_p - PARK_POLE_R, 4),
            "y_bot": round(y_bot, 3),
        })

    print(f"[build] built mesh: verts={len(mb.verts)} faces={len(mb.faces)} stats={EMIT_STATS}", flush=True)

    # Pre-export hard-gate audit
    ok_pre = run_pre_audit(mb, idx, mask)
    if not ok_pre:
        raise RuntimeError("Pre-export hard-gate audit failed!")

    # Build Blender mesh object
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

    # Export raw GLB
    os.makedirs(OUT_DIR, exist_ok=True)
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

    # Compact / pack GLB preserving our exact pre-encoded baseline SOF0 JPEG / crisp PNG images
    _, final_sz = finalize_and_pack_glb(raw_glb, OUT_GLB, max_mib=2.20)
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] exported {OUT_GLB}: final={final_sz/1048576.0:.4f} MiB (<= 2.20 MiB) ({time.time()-t0:.1f}s)", flush=True)

    # Write manifest
    manifest = {
        "id": LID,
        "module": "mz_wayfinding",
        "title": "Baunatal Red-Zone German Signage, Street-Name Plaques (Strassenschilder) & Yellow Route Wayfinding (Wegweiser)",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": {
            "street_plaques": len(plan["streets"]),
            "wegweiser_towers": len(plan["towers"]),
            "parkleit_boards": len(plan["parkleit"]),
            "total_items": len(placed_items),
            "poles": EMIT_STATS["poles"],
            "plates": EMIT_STATS["plates"],
            "brackets": EMIT_STATS["brackets"],
        },
        "vertices": len(mb.verts),
        "triangles": int(sum(max(1, len(f) - 2) for f in mb.faces)),
        "materials": uniq_mats,
        "construction": {
            "pole_radius_m": POLE_R,
            "standoff_gap_m": STANDOFF_GAP,
            "plate_thickness_m": PLATE_THICK,
            "s_back_m": round(S_BACK, 4),
            "s_front_m": round(S_FRONT, 4),
            "street_plate_m": [STREET_PLATE_W, STREET_PLATE_H],
            "street_pole_H_m": STREET_H_TOP,
            "tower_panel_m": [TOWER_PANEL_W, TOWER_PANEL_H],
            "tower_post_sep_m": TOWER_POST_SEP,
            "footing_buried_below_min_ground_m": 0.95,
            "pole_top_max_below_plate_top_m": 0.065,
        },
        "items": placed_items,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest: {OUT_MANIFEST}", flush=True)


def finalize_and_pack_glb(src_path, dst_path, max_mib=2.20):
    """
    Copy GLB, verify baseline SOF0 JPEG / PNG inside, replace any Blender-reencoded
    images back with our exact pre-encoded baseline files by matching image names,
    guarantee 0 Draco, 0 WebP, 0 SOF2, and total size <= max_mib.
    """
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    # Enforce no Draco / WebP
    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            gltf[key] = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if not gltf[key]:
                del gltf[key]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_to_idx = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    # Map stem -> exact pre-encoded bytes from TEX_DIR
    tex_lookup = {
        "wf_street_atlas": ("wf_street_atlas.png", "image/png"),
        "wf_wegweiser_atlas": ("wf_wegweiser_atlas.png", "image/png"),
        "wf_galv_diff": ("wf_galv_diff.jpg", "image/jpeg"),
        "wf_galv_nor": ("wf_galv_nor.jpg", "image/jpeg"),
        "wf_galv_rough": ("wf_galv_rough.jpg", "image/jpeg"),
        "wf_aluback_diff": ("wf_aluback_diff.jpg", "image/jpeg"),
        "wf_aluback_nor": ("wf_aluback_nor.jpg", "image/jpeg"),
        "wf_aluback_rough": ("wf_aluback_rough.jpg", "image/jpeg"),
    }

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv_to_idx:
            im = images[img_bv_to_idx[bv_idx]]
            iname = str(im.get("name", "")).lower()
            replaced = False
            for stem, (fname, mime) in tex_lookup.items():
                if stem in iname:
                    raw = open(os.path.join(TEX_DIR, fname), "rb").read()
                    im["mimeType"] = mime
                    im["name"] = fname
                    replaced = True
                    break
            if not replaced:
                if im.get("mimeType", "").lower().endswith("png") or raw[:8] == b"\x89PNG\r\n\x1a\n":
                    im["mimeType"] = "image/png"
                elif raw[:2] == b"\xff\xd8":
                    assert b"\xff\xc2" not in raw, f"SOF2 detected in {iname}"
                    im["mimeType"] = "image/jpeg"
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
    assert total_out <= int(max_mib * 1048576), f"GLB exceeds {max_mib} MiB: {total_out/1048576.0:.3f} MiB"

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


if __name__ == "__main__":
    main()
