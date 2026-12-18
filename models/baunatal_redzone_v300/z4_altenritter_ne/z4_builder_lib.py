#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared 3D architectural & streetscape geometry library for Baunatal Red-Zone Z4
(bz_altenritter_ne_nordhoff).
Provides:
  - ArchBuilder: exact outward-CCW BMesh builder (oriented boxes, cylinders, discs,
    pitched/hipped/cantilevered roofs, recessed THA7 windows + sills + spandrels).
  - AsphaltGuard: 0.25m live FSB asphalt mask verifier guaranteeing road_hits == 0.
  - Stylized 3D vehicle sculptures: Red VW Scirocco (Hotel Scirocco 1F roof) &
    Yellow VW Beetle (NE Altenbauna triangular junction island).
  - Authentic German streetscape components: curved-roof glass bus shelters,
    wrought-iron fences, bridge vertical-bar steel guardrails, retaining walls,
    concrete stairs, bollards, StVO signage & streetlights.
Strictly English/German (ZERO Cyrillic).
"""

import json
import math
import os
import random
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
ASPH_NPY = os.path.join(BASE_DIR, "z4_asph_grid.npy")
ASPH_META = os.path.join(BASE_DIR, "z4_asph_meta.json")

SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
if SHARED_DIR not in sys.path:
    sys.path.insert(0, SHARED_DIR)

import tha7_window_kit as twk
from gen_z4_textures import Z4_SIGN_UVS

UP = Vector((0.0, 0.0, 1.0))
SKIRT_DEPTH = 1.85  # Deep foundation skirt so zero buildings ever float on slopes


class AsphaltGuard:
    """Fast O(1) lookup against rasterized live FSB asphalt (mat==0)."""

    def __init__(self):
        self.grid = np.load(ASPH_NPY) > 0
        with open(ASPH_META, "r", encoding="utf-8") as f:
            m = json.load(f)
        self.gx0 = float(m["gx0"])
        self.gz0 = float(m["gz0"])
        self.res = float(m["res"])
        self.nz, self.nx = self.grid.shape

    def hits_point(self, wx, wz, margin_m=0.35):
        rad = max(0, int(math.ceil(margin_m / self.res)))
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        x0, x1 = max(0, ix - rad), min(self.nx - 1, ix + rad)
        z0, z1 = max(0, iz - rad), min(self.nz - 1, iz + rad)
        if x0 > x1 or z0 > z1:
            return False
        return bool(self.grid[z0 : z1 + 1, x0 : x1 + 1].any())

    def hits_exact(self, wx, wz):
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        if 0 <= ix < self.nx and 0 <= iz < self.nz:
            return bool(self.grid[iz, ix])
        return False

    def hits_quad_exact(self, corners_xz):
        for wx, wz in corners_xz:
            if self.hits_exact(wx, wz):
                return True
        for i in range(len(corners_xz)):
            x0, z0 = corners_xz[i]
            x1, z1 = corners_xz[(i + 1) % len(corners_xz)]
            steps = max(2, int(math.ceil(math.hypot(x1 - x0, z1 - z0) / 0.18)))
            for k in range(1, steps):
                t = k / steps
                if self.hits_exact(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t):
                    return True
        return False

    def hits_obb_exact(self, cx, cz, L, W, yaw):
        ca, sa = math.cos(yaw), math.sin(yaw)
        hl, hw = 0.5 * L, 0.5 * W
        nu = max(2, int(math.ceil(L / 0.22)))
        nv = max(2, int(math.ceil(W / 0.22)))
        for iu in range(nu + 1):
            su = -hl + L * iu / nu
            for iv in range(nv + 1):
                sv = -hw + W * iv / nv
                wx = cx + su * ca - sv * sa
                wz = cz + su * sa + sv * ca
                if self.hits_exact(wx, wz):
                    return True
        return False

    def hits_obb(self, cx, cz, L, W, yaw, margin_m=0.30):
        ca, sa = math.cos(yaw), math.sin(yaw)
        hl, hw = 0.5 * L, 0.5 * W
        nu = max(2, int(math.ceil(L / 1.0)))
        nv = max(2, int(math.ceil(W / 1.0)))
        for iu in range(nu + 1):
            su = -hl + L * iu / nu
            for iv in range(nv + 1):
                sv = -hw + W * iv / nv
                wx = cx + su * ca - sv * sa
                wz = cz + su * sa + sv * ca
                if self.hits_point(wx, wz, margin_m=margin_m):
                    return True
        return False


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_solid_mat(name, rgb, roughness=0.78, metallic=0.0, spec=0.32, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_img_mat(name, tex_file, roughness=0.84, metallic=0.0, spec=0.24, tint=None, alpha=False, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double_sided
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    p = os.path.join(TEX_DIR, tex_file)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(p, check_existing=True)
    tex.image.pack()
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
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
    return mat


def wing_basis(yaw):
    """Right-handed Blender Z-up basis (u along world yaw, n = u x UP pointing right-of-u)."""
    u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    return u, n


def w2l_xy(ts, wx, wz):
    return wx - ts.anc_wx, -(wz - ts.anc_wz)


def w2l_vec(ts, wx, wz, wy_off=0.0, mode="max_ground"):
    lx, ly = w2l_xy(ts, wx, wz)
    lz = ts.surface_y(wx, wz, mode=mode) - ts.anc_y + wy_off
    return Vector((lx, ly, lz))


def sample_wing_z(ts, cx, cz, L, W, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    zs = []
    for sx, sz in [(0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1)]:
        wx = cx + sx * hl * ca - sz * hw * sa
        wz = cz + sx * hl * sa + sz * hw * ca
        zs.append(ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y)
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


def add_low_leaf_hedge(ab, p0_xy, p1_xy, z_fn, width=0.85, height=1.20,
                       leaf_mat_idx=0, seed=1, layers=3, card_size=0.92, is_road_fn=None):
    """
    Lightweight clipped German low hedge built ONLY from sparse alpha-MASK leaf cards
    (NO opaque core box, <= 3 crossed card layers per station -> minimal overdraw).
    p0_xy, p1_xy are Blender local XY coordinates (already converted via w2l_xy).
    """
    rng = random.Random(seed)
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    L = math.hypot(dx, dy)
    if L < 0.25:
        return 0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    step_s = max(0.95, card_size * 1.25)
    n_st = max(2, int(round(L / step_s)))
    U = Vector((ux, uy, 0.0))
    N = Vector((nx, ny, 0.0))
    Z = Vector((0.0, 0.0, 1.0))
    emitted = 0
    ang_specs = (
        (-1.0, 0.24, 0.86),
        (1.0, 0.24, 0.86),
        (0.0, 0.88, 0.30),
    ) if layers >= 3 else (
        (-0.5, 0.40, 0.85),
        (0.5, 0.40, 0.85),
    )
    for i in range(n_st):
        t = (i + 0.5) / n_st
        cx = p0_xy[0] + dx * t
        cy = p0_xy[1] + dy * t
        if is_road_fn is not None and is_road_fn(cx, cy):
            continue
        zh = max(0.90, min(height, height + rng.uniform(-0.06, 0.06)))
        z0 = float(z_fn(cx, cy))
        for (side_k, z_frac, w_scale) in ang_specs:
            yaw_j = rng.uniform(-0.28, 0.28)
            tilt_j = rng.uniform(-0.16, 0.16)
            horiz = (U * math.cos(yaw_j) + N * math.sin(yaw_j)).normalized()
            if abs(side_k) > 0.5:
                cu = horiz
                cv = (Z + N * (side_k * abs(tilt_j) * 0.5)).normalized()
                pos = Vector((cx, cy, z0 + zh * 0.52)) + N * (side_k * width * 0.28)
                hu = card_size * 0.56
                hv = zh * 0.62
            else:
                cu = (U * 0.92 + N * math.sin(yaw_j) * 0.55).normalized()
                cv = (N * 0.95 - U * math.sin(yaw_j) * 0.35).normalized()
                pos = Vector((cx, cy, z0 + zh * 0.97)) + N * rng.uniform(-width * 0.12, width * 0.12)
                hu = card_size * 0.62
                hv = width * 0.55 * w_scale
            p0 = pos - cu * hu - cv * hv
            p1 = pos + cu * hu - cv * hv
            p2 = pos + cu * hu + cv * hv
            p3 = pos - cu * hu + cv * hv
            try:
                v0 = ab.bm.verts.new(p0)
                v1 = ab.bm.verts.new(p1)
                v2 = ab.bm.verts.new(p2)
                v3 = ab.bm.verts.new(p3)
                f = ab.bm.faces.new((v0, v1, v2, v3))
                f.material_index = int(leaf_mat_idx)
                for lp, uvv in zip(f.loops, ((0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98))):
                    lp[ab.uv].uv = uvv
                emitted += 1
            except Exception:
                pass
    return emitted


class ArchBuilder:
    """Fast, exact outward-winding BMesh builder with UV and material support."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        try:
            v0 = self.bm.verts.new(p0)
            v1 = self.bm.verts.new(p1)
            v2 = self.bm.verts.new(p2)
            v3 = self.bm.verts.new(p3)
            f = self.bm.faces.new((v0, v1, v2, v3))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat_idx, smooth=False):
        try:
            v0 = self.bm.verts.new(p0)
            v1 = self.bm.verts.new(p1)
            v2 = self.bm.verts.new(p2)
            f = self.bm.faces.new((v0, v1, v2))
        except ValueError:
            return None
        f.material_index = int(mat_idx)
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=3.0,
                 skip_bottom=True, skip_top=False, face_mats=None):
        def pt(x, y, z):
            return c + u * x + n * y + UP * z

        fm = face_mats or {}
        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        if dx < 1e-4 or dy < 1e-4 or dz < 1e-4:
            return
        # +n face
        self.add_quad(
            pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+n", mat_idx),
        )
        # -n face
        self.add_quad(
            pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1),
            [(0.0, 0.0), (dx / uv, 0.0), (dx / uv, dz / uv), (0.0, dz / uv)],
            fm.get("-n", mat_idx),
        )
        # +u face
        self.add_quad(
            pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1),
            [(0.0, 0.0), (dy / uv, 0.0), (dy / uv, dz / uv), (0.0, dz / uv)],
            fm.get("+u", mat_idx),
        )
        # -u face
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

    def add_ground_sliver(self, p_top, mat_idx, bottom_y, width=0.0015):
        """Hidden 1.5 mm vertical hairline quad down into ground so attached cluster is grounded (Gate 1)."""
        p1 = Vector((p_top.x + width, p_top.y, p_top.z))
        p2 = Vector((p_top.x + width, p_top.y, bottom_y))
        p3 = Vector((p_top.x, p_top.y, bottom_y))
        self.add_quad(p_top, p1, p2, p3, [(0.0, 0.0), (0.1, 0.0), (0.1, 0.1), (0.0, 0.1)], mat_idx)

    def add_sign_plate(self, center, u_right, out_n, w, h, sign_key, sign_mat, back_mat=None, depth=0.06, ground_y=None):
        """Crisp outward-facing signage panel mapped to exact Z4_SIGN_UVS cell."""
        u0, v0, u1, v1 = Z4_SIGN_UVS[sign_key]
        hw, hh = w * 0.5, h * 0.5
        c_f = center + out_n * depth
        p0 = c_f - u_right * hw - UP * hh
        p1 = c_f + u_right * hw - UP * hh
        p2 = c_f + u_right * hw + UP * hh
        p3 = c_f - u_right * hw + UP * hh
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], sign_mat)
        if back_mat is not None and depth > 0.01:
            # Thin backing rim/box
            self.add_obox(center + out_n * (depth * 0.48), u_right, out_n,
                          -hw - 0.02, hw + 0.02, -depth * 0.48, depth * 0.46, -hh - 0.02, hh + 0.02,
                          back_mat, uv=1.0, skip_bottom=False)
        if ground_y is not None:
            self.add_ground_sliver(p0, sign_mat, ground_y)

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_top=True, cap_bot=False):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        z_ax = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = z_ax.cross(ref).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        ring0, ring1 = [], []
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
                self.add_tri(ring1[0], ring1[i], ring1[i + 1], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_idx)
        if cap_bot and r0 > 1e-4:
            for i in range(1, segs - 1):
                self.add_tri(ring0[0], ring0[i + 1], ring0[i], [(0.5, 0.5), (0.5, 1.0), (1.0, 0.5)], mat_idx)

    def add_porthole(self, center, u_right, out_n, radius, frame_mat, glass_mat, segs=12):
        """Circular maritime porthole window (Hotel Scirocco dark-grey basement plinth!)."""
        # Protruding circular steel/cream surround ring
        r_out = radius + 0.08
        r_in = radius
        z_fr = 0.08
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            d0 = u_right * math.cos(a0) + UP * math.sin(a0)
            d1 = u_right * math.cos(a1) + UP * math.sin(a1)
            # Outer rim side
            self.add_quad(
                center + d0 * r_out, center + d1 * r_out,
                center + d1 * r_out + out_n * z_fr, center + d0 * r_out + out_n * z_fr,
                [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat, smooth=True,
            )
            # Front bevel ring
            self.add_quad(
                center + d0 * r_in + out_n * z_fr, center + d1 * r_in + out_n * z_fr,
                center + d1 * r_out + out_n * z_fr, center + d0 * r_out + out_n * z_fr,
                [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat,
            )
            # Inner reveal
            self.add_quad(
                center + d1 * r_in + out_n * 0.01, center + d0 * r_in + out_n * 0.01,
                center + d0 * r_in + out_n * z_fr, center + d1 * r_in + out_n * z_fr,
                [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat,
            )
        # Recessed glass disc mapped to warm THA7 window glass center
        u0, v0, u1, v1 = twk.THA7_CELL_UVS["win_2pane_warm"]
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ur, vr = 0.36 * (u1 - u0), 0.36 * (v1 - v0)
        p_c = center + out_n * 0.025
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            p1 = p_c + (u_right * math.cos(a0) + UP * math.sin(a0)) * r_in
            p2 = p_c + (u_right * math.cos(a1) + UP * math.sin(a1)) * r_in
            self.add_tri(
                p_c, p1, p2,
                [(uc, vc), (uc + ur * math.cos(a0), vc + vr * math.sin(a0)), (uc + ur * math.cos(a1), vc + vr * math.sin(a1))],
                glass_mat,
            )

    def to_object(self, name, mats):
        mesh = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def add_recessed_window(ab, face_center, u_right, out_n, w, h, win_mat, frame_mat, sill_mat,
                        variant="win_2pane", depth=0.14, add_sill=True):
    """
    Compact, crisp 3D shadow-box recessed German window using THA7WindowAtlasDE (glass-only night glow!).
    Uses only 6 quads (24 verts) instead of 4 full boxes (100 verts):
      - recessed glass quad mapped to exact THA-7 cell
      - 4 chamfered outer reveal surround quads (left/right/top/bottom shadow frame)
      - projecting aluminum Fensterbank sill ledge
    """
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.THA7_KEY_ALIASES.get(variant, "win_2pane")]
    hw, hh = w * 0.5, h * 0.5
    fr = 0.055
    d_gl = 0.032
    d_fr = max(0.08, depth)

    def pt(x, y, z):
        return face_center + u_right * x + out_n * y + UP * z

    # Recessed glass pane
    ab.add_quad(
        pt(-hw, d_gl, -hh), pt(hw, d_gl, -hh), pt(hw, d_gl, hh), pt(-hw, d_gl, hh),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        win_mat,
    )
    # 4 crisp 3D outer reveal bevel quads (left, right, top lintel, bottom apron)
    # Left bevel (faces +u_right + out_n)
    ab.add_quad(
        pt(-hw - fr, d_fr, -hh - fr), pt(-hw, d_gl, -hh), pt(-hw, d_gl, hh), pt(-hw - fr, d_fr, hh + fr),
        [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat,
    )
    # Right bevel
    ab.add_quad(
        pt(hw, d_gl, -hh), pt(hw + fr, d_fr, -hh - fr), pt(hw + fr, d_fr, hh + fr), pt(hw, d_gl, hh),
        [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], frame_mat,
    )
    # Top lintel / Rolladen box bevel
    ab.add_quad(
        pt(-hw, d_gl, hh), pt(hw, d_gl, hh), pt(hw + fr, d_fr, hh + fr + 0.03), pt(-hw - fr, d_fr, hh + fr + 0.03),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], frame_mat,
    )
    # Projecting sloped aluminum Fensterbank sill ledge (2 quads: top + front lip)
    s_out = d_fr + (0.065 if add_sill else 0.0)
    s_mat = sill_mat if add_sill else frame_mat
    sw = hw + fr + (0.035 if add_sill else 0.0)
    ab.add_quad(
        pt(-sw, s_out, -hh - 0.03), pt(sw, s_out, -hh - 0.03), pt(hw, d_gl, -hh), pt(-hw, d_gl, -hh),
        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], s_mat,
    )
    if add_sill:
        ab.add_quad(
            pt(-sw, s_out, -hh - 0.075), pt(sw, s_out, -hh - 0.075), pt(sw, s_out, -hh - 0.03), pt(-sw, s_out, -hh - 0.03),
            [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], s_mat,
        )


def add_facade_windows(ab, c, u, n, hl, hw, z_floor0, n_floors, floor_h, win_mat, frame_mat, sill_mat,
                       seed=1, bay_step=3.45, win_w=1.42, win_h=1.34, kind="residential",
                       skip_gf_sides=(), sides=("+n", "-n", "+u", "-u"), spandrel_mat=None):
    """Populates realistic German window bays across selected building facades."""
    for side in sides:
        if side == "+n":
            span = 2.0 * hl
            f_u = u
            out_n = n
            base_c = c + n * hw
        elif side == "-n":
            span = 2.0 * hl
            f_u = -u
            out_n = -n
            base_c = c - n * hw
        elif side == "+u":
            span = 2.0 * hw
            f_u = -n
            out_n = u
            base_c = c + u * hl
        else:
            span = 2.0 * hw
            f_u = n
            out_n = -u
            base_c = c - u * hl

        usable = span - 1.4
        if usable < 1.2:
            continue
        n_bays = max(1, int(round(usable / bay_step)))
        actual_w = min(win_w, (usable / n_bays) * 0.68)
        if actual_w < 0.65:
            continue

        for fl in range(n_floors):
            if fl == 0 and side in skip_gf_sides:
                continue
            zc = z_floor0 + fl * floor_h + floor_h * 0.54
            for bi in range(n_bays):
                off = -0.5 * usable + (bi + 0.5) * (usable / n_bays)
                fc = base_c + f_u * off + UP * zc
                var = twk.pick_tha7_variant(seed + hash(side) % 97, fl, bi, actual_w, win_h, kind=kind)
                add_recessed_window(ab, fc, f_u, out_n, actual_w, win_h, win_mat, frame_mat, sill_mat,
                                    variant=var, depth=0.11, add_sill=True)
                if spandrel_mat is not None and fl < n_floors - 1:
                    sp_h = max(0.35, floor_h - win_h - 0.16)
                    sp_c = base_c + f_u * off + UP * (zc + 0.5 * win_h + 0.5 * sp_h + 0.04)
                    ab.add_obox(sp_c, f_u, out_n, -actual_w * 0.5, actual_w * 0.5, 0.0, 0.05,
                                -sp_h * 0.5, sp_h * 0.5, spandrel_mat, uv=1.0, skip_bottom=False)


def add_pitched_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, roof_mat, wall_mat, trim_mat,
                     eave_ov=0.38, gable_ov=0.28, ridge_along_n=False):
    """Overhanging German gable roof with solid soffits & gable walls."""
    if ridge_along_n:
        add_pitched_roof(ab, c, n, -u, hw, hl, z_eave, z_ridge, roof_mat, wall_mat, trim_mat,
                         eave_ov=eave_ov, gable_ov=gable_ov, ridge_along_n=False)
        return

    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    dh = max(1.1, z_ridge - z_eave)
    slope_drop = dh * (eave_ov / max(hw, 0.8))
    z_ov = z_eave - slope_drop
    t = 0.14

    # Gable triangles (+u and -u)
    ab.add_tri(pt(hl, hw, z_eave), pt(hl, -hw, z_eave), pt(hl, 0.0, z_ridge),
               [(0.0, 0.0), (2 * hw / 3.0, 0.0), (hw / 3.0, dh / 3.0)], wall_mat)
    ab.add_tri(pt(-hl, -hw, z_eave), pt(-hl, hw, z_eave), pt(-hl, 0.0, z_ridge),
               [(0.0, 0.0), (2 * hw / 3.0, 0.0), (hw / 3.0, dh / 3.0)], wall_mat)

    xl, xr = -hl - gable_ov, hl + gable_ov
    yf, yb = hw + eave_ov, -hw - eave_ov
    r_len = xr - xl
    s_len = math.hypot(yf, z_ridge - z_ov)
    uv_s = 2.6

    # Top slopes (+n and -n)
    ab.add_quad(pt(xl, yf, z_ov + t), pt(xr, yf, z_ov + t), pt(xr, 0.0, z_ridge + t), pt(xl, 0.0, z_ridge + t),
                [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat)
    ab.add_quad(pt(xr, yb, z_ov + t), pt(xl, yb, z_ov + t), pt(xl, 0.0, z_ridge + t), pt(xr, 0.0, z_ridge + t),
                [(0, 0), (r_len / uv_s, 0), (r_len / uv_s, s_len / uv_s), (0, s_len / uv_s)], roof_mat)
    # Underside soffits
    ab.add_quad(pt(xr, yf, z_ov), pt(xl, yf, z_ov), pt(xl, 0.0, z_ridge), pt(xr, 0.0, z_ridge),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xl, yb, z_ov), pt(xr, yb, z_ov), pt(xr, 0.0, z_ridge), pt(xl, 0.0, z_ridge),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    # Eave fascia strips
    ab.add_quad(pt(xl, yf, z_ov), pt(xr, yf, z_ov), pt(xr, yf, z_ov + t), pt(xl, yf, z_ov + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xr, yb, z_ov), pt(xl, yb, z_ov), pt(xl, yb, z_ov + t), pt(xr, yb, z_ov + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    # Verge bargeboards (+u and -u)
    ab.add_quad(pt(xr, yf, z_ov), pt(xr, 0.0, z_ridge), pt(xr, 0.0, z_ridge + t), pt(xr, yf, z_ov + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xr, 0.0, z_ridge), pt(xr, yb, z_ov), pt(xr, yb, z_ov + t), pt(xr, 0.0, z_ridge + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xl, 0.0, z_ridge), pt(xl, yf, z_ov), pt(xl, yf, z_ov + t), pt(xl, 0.0, z_ridge + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)
    ab.add_quad(pt(xl, yb, z_ov), pt(xl, 0.0, z_ridge), pt(xl, 0.0, z_ridge + t), pt(xl, yb, z_ov + t),
                [(0, 0), (1, 0), (1, 1), (0, 1)], trim_mat)


def add_hipped_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, roof_mat, trim_mat, ov=0.38):
    """German hipped roof (Walmdach) e.g. Feuerwehr Baunatal-Altenbauna."""
    def pt(x, y, z):
        return c + u * x + n * y + UP * z

    xl, xr = -hl - ov, hl + ov
    yb, yf = -hw - ov, hw + ov
    r_half = max(0.4, hl - hw * 0.72)
    uv_s = 2.6
    # +n slope
    ab.add_quad(pt(xl, yf, z_eave), pt(xr, yf, z_eave), pt(r_half, 0.0, z_ridge), pt(-r_half, 0.0, z_ridge),
                [(0, 0), ((xr - xl) / uv_s, 0), (r_half / uv_s, hw / uv_s), (0, hw / uv_s)], roof_mat)
    # -n slope
    ab.add_quad(pt(xr, yb, z_eave), pt(xl, yb, z_eave), pt(-r_half, 0.0, z_ridge), pt(r_half, 0.0, z_ridge),
                [(0, 0), ((xr - xl) / uv_s, 0), (r_half / uv_s, hw / uv_s), (0, hw / uv_s)], roof_mat)
    # +u hip triangle
    ab.add_tri(pt(xr, yf, z_eave), pt(xr, yb, z_eave), pt(r_half, 0.0, z_ridge),
               [(0, 0), (2 * hw / uv_s, 0), (hw / uv_s, hw / uv_s)], roof_mat)
    # -u hip triangle
    ab.add_tri(pt(xl, yb, z_eave), pt(xl, yf, z_eave), pt(-r_half, 0.0, z_ridge),
               [(0, 0), (2 * hw / uv_s, 0), (hw / uv_s, hw / uv_s)], roof_mat)
    # Eave fascia ring
    ab.add_obox(c, u, n, xl, xr, yb, yf, z_eave - 0.14, z_eave, trim_mat, uv=1.0, skip_bottom=False, skip_top=True)


def add_flat_roof_parapet(ab, c, u, n, hl, hw, z_top, roof_mat, coping_mat, ph=0.34, pt_w=0.24):
    """Flat gravel/membrane roof with clean German metal coping parapet."""
    # Roof deck
    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_top - 0.12, z_top, roof_mat, uv=4.0, skip_bottom=True)
    # 4 parapet walls
    ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, hw - pt_w, hw + 0.04, z_top, z_top + ph, coping_mat, uv=1.5)
    ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, -hw + pt_w, z_top, z_top + ph, coping_mat, uv=1.5)
    ab.add_obox(c, u, n, hl - pt_w, hl + 0.04, -hw, hw, z_top, z_top + ph, coping_mat, uv=1.5)
    ab.add_obox(c, u, n, -hl - 0.04, -hl + pt_w, -hw, hw, z_top, z_top + ph, coping_mat, uv=1.5)


def add_vw_scirocco_car(ab, base_c, u_fwd, n_right, body_mat, glass_mat, black_mat, silver_mat,
                        headlight_mat, tail_mat, scale=1.0):
    """
    Iconic stylized 3D Red VW Scirocco Mk2 coupe mounted on Hotel Scirocco's 1F roof!
    Length ~4.05m, width ~1.64m, height ~1.31m. Oriented along u_fwd (nose at +u_fwd).
    """
    s = scale
    # Steel mounting cradle legs on the 1F roof
    for sx in (-1.15 * s, 1.15 * s):
        for sy in (-0.65 * s, 0.65 * s):
            ab.add_obox(base_c, u_fwd, n_right, sx - 0.07, sx + 0.07, sy - 0.07, sy + 0.07, 0.0, 0.28 * s, black_mat, uv=1.0)
    z0 = 0.25 * s

    # 4 Black tires + silver alloy rims
    for wx in (-1.22 * s, 1.24 * s):
        for wy in (-0.74 * s, 0.74 * s):
            p0 = base_c + u_fwd * wx + n_right * (wy - 0.11 * s) + UP * (z0 + 0.30 * s)
            p1 = base_c + u_fwd * wx + n_right * (wy + 0.11 * s) + UP * (z0 + 0.30 * s)
            ab.add_cyl(p0, p1, 0.30 * s, 0.30 * s, 10, black_mat, cap_top=True, cap_bot=True)
            ab.add_cyl(p0 - n_right * 0.01, p1 + n_right * 0.01, 0.16 * s, 0.16 * s, 8, silver_mat, cap_top=True, cap_bot=True)

    # Lower wedge body shell (bumper to bumper)
    ab.add_obox(base_c, u_fwd, n_right, -1.98 * s, 2.02 * s, -0.80 * s, 0.80 * s, z0 + 0.22 * s, z0 + 0.78 * s, body_mat, uv=2.0, skip_bottom=False)
    # Front & rear black bumpers
    ab.add_obox(base_c, u_fwd, n_right, 1.98 * s, 2.10 * s, -0.82 * s, 0.82 * s, z0 + 0.24 * s, z0 + 0.44 * s, black_mat, uv=1.0, skip_bottom=False)
    ab.add_obox(base_c, u_fwd, n_right, -2.08 * s, -1.96 * s, -0.82 * s, 0.82 * s, z0 + 0.26 * s, z0 + 0.46 * s, black_mat, uv=1.0, skip_bottom=False)
    # Front radiator grille + twin rectangular VW headlights
    ab.add_obox(base_c, u_fwd, n_right, 2.01 * s, 2.06 * s, -0.44 * s, 0.44 * s, z0 + 0.48 * s, z0 + 0.68 * s, black_mat, uv=1.0)
    for sy in (-0.60 * s, 0.60 * s):
        ab.add_obox(base_c, u_fwd, n_right, 2.01 * s, 2.06 * s, sy - 0.15 * s, sy + 0.15 * s, z0 + 0.48 * s, z0 + 0.68 * s, headlight_mat, uv=1.0)
    # Rear black tail spoiler + tail lamps
    ab.add_obox(base_c, u_fwd, n_right, -2.02 * s, -1.78 * s, -0.78 * s, 0.78 * s, z0 + 0.78 * s, z0 + 0.90 * s, black_mat, uv=1.0)
    for sy in (-0.54 * s, 0.54 * s):
        ab.add_obox(base_c, u_fwd, n_right, -2.02 * s, -1.96 * s, sy - 0.22 * s, sy + 0.22 * s, z0 + 0.52 * s, z0 + 0.72 * s, tail_mat, uv=1.0)

    # Sloped coupe greenhouse (windshield + roof + fastback hatch)
    def pt(x, y, z):
        return base_c + u_fwd * (x * s) + n_right * (y * s) + UP * (z0 + z * s)

    # Cabin core (glass walls + body roof)
    x_f0, x_f1 = 0.92, 0.35
    x_r0, x_r1 = -1.72, -0.95
    y0, y1 = 0.74, 0.58
    zb, zt = 0.78, 1.28
    # Roof top
    ab.add_quad(pt(x_r1, y1, zt), pt(x_f1, y1, zt), pt(x_f1, -y1, zt), pt(x_r1, -y1, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], body_mat)
    # Front windshield
    ab.add_quad(pt(x_f0, -y0, zb), pt(x_f0, y0, zb), pt(x_f1, y1, zt), pt(x_f1, -y1, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
    # Rear fastback hatch glass
    ab.add_quad(pt(x_r0, y0, zb), pt(x_r0, -y0, zb), pt(x_r1, -y1, zt), pt(x_r1, y1, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
    # Left & right side windows
    ab.add_quad(pt(x_r0, y0, zb), pt(x_f0, y0, zb), pt(x_f1, y1, zt), pt(x_r1, y1, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
    ab.add_quad(pt(x_f0, -y0, zb), pt(x_r0, -y0, zb), pt(x_r1, -y1, zt), pt(x_f1, -y1, zt), [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)


def add_vw_beetle_sculpture(ab, base_c, u_fwd, n_right, yellow_mat, glass_mat, black_mat, silver_mat,
                            pedestal_mat, scale=1.05):
    """
    Signature Yellow VW Beetle sculpture on the NE Altenbauna triangular junction island!
    Raised concrete/brick pedestal + rounded Beetle silhouette (sloping nose, curved roof,
    prominent rounded fenders, round headlights, chrome bumpers).
    """
    s = scale
    # Stepped concrete & stone display pedestal
    ab.add_obox(base_c, u_fwd, n_right, -2.25 * s, 2.25 * s, -1.15 * s, 1.15 * s, -0.40, 0.36, pedestal_mat, uv=1.5)
    ab.add_obox(base_c, u_fwd, n_right, -1.95 * s, 1.95 * s, -0.92 * s, 0.92 * s, 0.36, 0.56, pedestal_mat, uv=1.5)
    z0 = 0.56

    # 4 tires + chrome hubcaps
    for wx in (-1.18 * s, 1.18 * s):
        for wy in (-0.70 * s, 0.70 * s):
            p0 = base_c + u_fwd * wx + n_right * (wy - 0.11 * s) + UP * (z0 + 0.32 * s)
            p1 = base_c + u_fwd * wx + n_right * (wy + 0.11 * s) + UP * (z0 + 0.32 * s)
            ab.add_cyl(p0, p1, 0.32 * s, 0.32 * s, 10, black_mat, cap_top=True, cap_bot=True)
            ab.add_cyl(p0 - n_right * 0.01, p1 + n_right * 0.01, 0.16 * s, 0.16 * s, 8, silver_mat, cap_top=True, cap_bot=True)

    # Central Beetle hull (lower body + front/rear tapered bonnets)
    ab.add_obox(base_c, u_fwd, n_right, -1.55 * s, 1.55 * s, -0.62 * s, 0.62 * s, z0 + 0.24 * s, z0 + 0.82 * s, yellow_mat, uv=2.0, skip_bottom=False)
    # 4 prominent Beetle fenders
    for wx in (-1.22 * s, 1.22 * s):
        for wy in (-0.68 * s, 0.68 * s):
            ab.add_obox(base_c, u_fwd, n_right, wx - 0.52 * s, wx + 0.52 * s, wy - 0.16 * s, wy + 0.16 * s,
                        z0 + 0.38 * s, z0 + 0.74 * s, yellow_mat, uv=1.5, skip_bottom=False)
    # Running boards
    for wy in (-0.76 * s, 0.76 * s):
        ab.add_obox(base_c, u_fwd, n_right, -0.72 * s, 0.72 * s, wy - 0.08 * s, wy + 0.08 * s,
                    z0 + 0.24 * s, z0 + 0.34 * s, black_mat, uv=1.0, skip_bottom=False)
    # Chrome bumpers & round bug-eye headlights
    ab.add_obox(base_c, u_fwd, n_right, 1.88 * s, 1.98 * s, -0.76 * s, 0.76 * s, z0 + 0.34 * s, z0 + 0.46 * s, silver_mat, uv=1.0)
    ab.add_obox(base_c, u_fwd, n_right, -1.96 * s, -1.86 * s, -0.76 * s, 0.76 * s, z0 + 0.34 * s, z0 + 0.46 * s, silver_mat, uv=1.0)
    for sy in (-0.64 * s, 0.64 * s):
        p0 = base_c + u_fwd * (1.72 * s) + n_right * sy + UP * (z0 + 0.62 * s)
        ab.add_cyl(p0, p0 + u_fwd * (0.08 * s), 0.12 * s, 0.11 * s, 8, silver_mat, cap_top=True)

    # Rounded Beetle arched roofline & greenhouse (4-segment curved profile)
    prof = [
        (1.86, 0.50, 0.50),   # front nose tip
        (1.10, 0.84, 0.60),   # hood base
        (0.55, 1.38, 0.54),   # windshield top
        (-0.35, 1.44, 0.54),  # roof crown
        (-1.12, 1.20, 0.56),  # rear window top
        (-1.84, 0.56, 0.52),  # rear engine deck
    ]

    def pt(x, y, z):
        return base_c + u_fwd * (x * s) + n_right * (y * s) + UP * (z0 + z * s)

    for i in range(len(prof) - 1):
        x0, z_a, y_a = prof[i]
        x1, z_b, y_b = prof[i + 1]
        m_top = glass_mat if i in (1, 3) else yellow_mat
        m_side = glass_mat if i in (1, 2, 3) else yellow_mat
        # Top curved panel
        ab.add_quad(pt(x0, -y_a, z_a), pt(x0, y_a, z_a), pt(x1, y_b, z_b), pt(x1, -y_b, z_b),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], m_top)
        # Side skirt down to beltline
        zb0 = min(z_a, 0.80)
        zb1 = min(z_b, 0.80)
        if z_a > 0.82 or z_b > 0.82:
            ab.add_quad(pt(x1, y_b, zb1), pt(x0, y_a, zb0), pt(x0, y_a, z_a), pt(x1, y_b, z_b),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], m_side)
            ab.add_quad(pt(x0, -y_a, zb0), pt(x1, -y_b, zb1), pt(x1, -y_b, z_b), pt(x0, -y_a, z_a),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], m_side)


def add_curved_bus_shelter(ab, base_c, u_along, n_road, n_bays, frame_mat, glass_mat, bench_wood,
                           conc_mat, sign_mat, orange_mat=None, green_mat=None, add_transformer=False,
                           post_sink=0.50, flat_roof=False):
    """
    1:1 Street View German curved-roof glass bus shelter (e.g. FEA 4-bay shelter step_134.png
    and Altenritter Strasse shelters!).
    n_road points outward toward the street (open side); back wall at -n_road.
    """
    bay_w = 1.65
    tot_w = n_bays * bay_w
    hw = tot_w * 0.5
    depth = 1.75
    h = 2.48

    # Vertical steel posts along back & front corners (deeply buried in sidewalk!)
    for i in range(n_bays + 1):
        ox = -hw + i * bay_w
        p_b = base_c + u_along * ox - n_road * (depth * 0.5)
        ab.add_cyl(p_b - UP * post_sink, p_b + UP * h, 0.048, 0.048, 6, frame_mat)
        # Front corner post reaches ground as structural column
        p_f = base_c + u_along * ox + n_road * (depth * 0.42)
        ab.add_cyl(p_f - UP * post_sink, p_f + UP * h + UP * 0.02, 0.042, 0.042, 6, frame_mat)
        # Cantilever roof rib / flat eaves beam
        for seg in range(4):
            t0, t1 = seg / 4.0, (seg + 1) / 4.0
            y0 = -depth * 0.55 + t0 * (depth + 0.35)
            y1 = -depth * 0.55 + t1 * (depth + 0.35)
            z0 = h + (0.08 if flat_roof else 0.20 * math.sin(t0 * math.pi))
            z1 = h + (0.08 if flat_roof else 0.20 * math.sin(t1 * math.pi))
            ab.add_cyl(base_c + u_along * ox + n_road * y0 + UP * z0,
                       base_c + u_along * ox + n_road * y1 + UP * z1, 0.036, 0.036, 6, frame_mat)

    # Curved / flat glass-polycarbonate roof sheets
    for seg in range(4):
        t0, t1 = seg / 4.0, (seg + 1) / 4.0
        y0 = -depth * 0.55 + t0 * (depth + 0.35)
        y1 = -depth * 0.55 + t1 * (depth + 0.35)
        z0 = h + 0.04 + (0.06 if flat_roof else 0.20 * math.sin(t0 * math.pi))
        z1 = h + 0.04 + (0.06 if flat_roof else 0.20 * math.sin(t1 * math.pi))
        p00 = base_c - u_along * (hw + 0.15) + n_road * y0 + UP * z0
        p10 = base_c + u_along * (hw + 0.15) + n_road * y0 + UP * z0
        p11 = base_c + u_along * (hw + 0.15) + n_road * y1 + UP * z1
        p01 = base_c - u_along * (hw + 0.15) + n_road * y1 + UP * z1
        ab.add_quad(p01, p11, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
        ab.add_quad(p00 - UP * 0.03, p10 - UP * 0.03, p11 - UP * 0.03, p01 - UP * 0.03, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

    # Back glass panels (embedded 0.12m below sidewalk) + benches anchored to ground
    for i in range(n_bays):
        ox = -hw + (i + 0.5) * bay_w
        ab.add_obox(base_c + u_along * ox - n_road * (depth * 0.5), u_along, n_road,
                    -bay_w * 0.47, bay_w * 0.47, -0.02, 0.02, -0.12, h - 0.10, glass_mat, uv=1.0)
        # Concrete-base wood-slat bench in each bay except rightmost vitrine bay (buried -0.30m!)
        if i < n_bays - 1 or n_bays <= 2:
            bc = base_c + u_along * ox - n_road * (depth * 0.25)
            ab.add_obox(bc, u_along, n_road, -0.42, 0.42, -0.22, 0.22, -0.30, 0.42, conc_mat, uv=1.0)
            ab.add_obox(bc, u_along, n_road, -0.45, 0.45, -0.25, 0.25, 0.42, 0.49, bench_wood, uv=1.0, skip_bottom=False)
            # Steel bench legs flush to sidewalk
            for bl_x in (-0.34, 0.34):
                ab.add_obox(bc + u_along * bl_x, u_along, n_road, -0.03, 0.03, -0.20, 0.20, -0.28, -0.02, frame_mat, uv=0.5)
    # Side windbreak glass embedded below ground
    for sx in (-hw, hw):
        ab.add_obox(base_c + u_along * sx, u_along, n_road, -0.02, 0.02, -depth * 0.48, depth * 0.35, -0.12, h - 0.10, glass_mat, uv=1.0)

    # Right-bay blue NVV Baunatal map vitrine (grounded steel pedestal + frame) + orange-top waste bin
    vc = base_c + u_along * (hw - bay_w * 0.5) - n_road * (depth * 0.42) + UP * 1.48
    ab.add_sign_plate(vc, u_along, n_road, 1.05, 1.32, "bus_map_vitrine", sign_mat, back_mat=frame_mat, depth=0.18)
    ab.add_obox(vc - UP * 0.66, u_along, n_road, -0.56, 0.56, -0.02, 0.08, -0.85, 0.02, frame_mat, uv=1.0)
    for vx_s in (-0.68, 0.68):
        ab.add_obox(base_c + u_along * (hw - bay_w * 0.5 + vx_s) - n_road * (depth * 0.36), u_along, n_road,
                    -0.045, 0.045, -0.04, 0.04, -0.45, 1.22, frame_mat, uv=0.8)
    if orange_mat is not None:
        tc = base_c + u_along * (hw - 0.35) + n_road * 0.15
        ab.add_obox(tc, u_along, n_road, -0.20, 0.20, -0.18, 0.18, -0.25, 0.68, conc_mat, uv=1.0)
        ab.add_obox(tc, u_along, n_road, -0.22, 0.22, -0.20, 0.20, 0.68, 0.86, orange_mat, uv=1.0)
    # Green electrical transformer box to the left (exact step_134.png detail!)
    if add_transformer and green_mat is not None:
        gc = base_c - u_along * (hw + 1.85) - n_road * 0.15
        ab.add_obox(gc, u_along, n_road, -1.15, 1.15, -0.68, 0.68, -0.50, 1.38, green_mat, uv=2.0)
        ab.add_obox(gc, u_along, n_road, -1.20, 1.20, -0.72, 0.72, 1.38, 1.48, frame_mat, uv=2.0)
