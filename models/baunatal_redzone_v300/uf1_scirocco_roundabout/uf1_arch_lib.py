#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ultra-Fidelity 1:1 Architectural & Streetscape Craftsmanship Library for UF-1
(Big Eastern Roundabout & Hotel Scirocco, Baunatal Red Zone v3.0.0).

Built atop Poly Haven full PBR textures (baseColor + normalTexture + roughnessMap)
via ultra_pbr_kit.py, with true 3D craftsmanship:
  - Deep 18-22cm recessed German windows (frames, mullions, Rollladenkasten, sloped sills, THA7 glass)
  - 24-segment bevelled circular maritime portholes (Bullaugen) with recessed reveal & THA7 glass
  - 850+ tri smooth sculpted 3D Red VW Scirocco II coupe (roof cradles, spoiler, headlights, rims)
  - Ornate wrought-iron fence panels (rails, pickets, diamond & scroll rings)
  - Miniature gabled stone garden lantern posts, octagonal dark-timber garden kiosk, granite boulders
  - Overhanging German pitched roofs with soffits, ridge caps, chimneys, gutters & corner downspouts
  - True 3D recessed loggia balconies, deep commercial shopfronts, segmented 1.0m bevelled granite curbstones
  - Cast-iron storm drains (Gully), modern German streetlamps, StVO signs with rear clamp brackets.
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

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
Z4_DIR = os.path.join(REDZONE_DIR, "z4_altenritter_ne")
UF1_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(UF1_DIR, "textures")

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, Z4_DIR, UF1_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ultra_pbr_kit as upk
import tha7_window_kit as twk
from gen_uf1_textures import UF1_SIGN_UVS, UF1_STVO_UVS

UP = Vector((0.0, 0.0, 1.0))
SKIRT_DEPTH = 1.90
TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]

# Exact 17 hero buildings transferred from bz_z4_nordhoff_scirocco -> uf1_hotel_scirocco_corners
UF1_BUILDING_IDS = {
    "z4_b103",  # Hotel Scirocco 1F dining bay (portholes, blue ribs, Red VW Scirocco on roof)
    "z4_b129",  # Hotel Scirocco 4F main hotel + cantilevered blue penthouse
    "z4_b128",  # Hotel Scirocco east rear wing
    "z4_b102",  # Lohweg 1 5F cream apartment slab with balcony stacks (left behind Scirocco)
    "z4_b097",  # Kirchbaunaer Str 3 - Lattemann Immobilien (orange loggias + grey parapets)
    "z4_b092",  # Kirchbaunaer Str 5 - Laptopklinik (wood balconies + blue shopfront)
    "z4_b107",  # Kirchbaunaer Str 3 rear garage
    "z4_b096",  # Kirchbaunaer Str 5 rear annex
    "z4_b138",  # Kirchbaunaer Str 5 rear garage
    "z4_b113",  # Heinrich-Nordhoff-Str 8 - 10F Brutalist Concrete Tower (mustard/crimson balconies)
    "z4_b133",  # Heinrich-Nordhoff-Str 8 - Parkdeck west entrance
    "z4_b109",  # Heinrich-Nordhoff-Str 8 - Parkdeck east deck & spiral stair
    "z4_b120",  # Heinrich-Nordhoff-Str 13 - City Doener corner
    "z4_b104",  # Heinrich-Nordhoff-Str 11 - Nimet Markt south
    "z4_b119",  # Heinrich-Nordhoff-Str 9 - Nimet Markt north
    "z4_b099",  # Heinrich-Nordhoff-Str 7 - Neue Apotheke west wing
    "z4_b125",  # Heinrich-Nordhoff-Str 7 - Neue Apotheke main corner
}

RB_CX = 1071.90
RB_CZ = -341.35
UF1_STREET_RADIUS = 88.0  # Clean radial handoff boundary with trimmed bz_z4_streetscape_roundabouts

ANCHORS = {
    "uf1_hotel_scirocco_corners":     (1098.0, -340.0, 165.0),
    "uf1_east_roundabout_streetscape": (1071.9, -341.35, 130.0),
}


class AsphaltGuard:
    """Exact 0.25m live FSB asphalt grid PLUS exact FSB road-triangle guard (mats 0,1,10,13)."""

    def __init__(self):
        self.grid = np.load(os.path.join(Z4_DIR, "z4_asph_grid.npy")) > 0
        with open(os.path.join(Z4_DIR, "z4_asph_meta.json"), "r", encoding="utf-8") as f:
            m = json.load(f)
        self.gx0 = float(m["gx0"])
        self.gz0 = float(m["gz0"])
        self.res = float(m["res"])
        self.nz, self.nx = self.grid.shape
        # Exact live FSB road triangles (GM_ASPHALT 0, GM_CONCRETE 1, GM_ASPHALT_OLD 10, GM_CYCLE 13)
        # in the UF1/Z4 ROI so coarse 0.25m mat0 raster never allows vertex hits on road mats!
        import redzone_common as rc
        import baunatal_core_fsb_utils as fsu
        self.rtris = []
        self.rgrid = {}
        rx0, rx1, rz0, rz1 = 975.0, 1225.0, -475.0, -235.0
        for ix_t, iz_t in TILES:
            tp = os.path.join(rc.FSB_CACHE, f"{ix_t}_{iz_t}.fsb")
            if not os.path.exists(tp):
                continue
            hdr, payload = fsu._read_fsb(tp)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gwx = tcx + gp[:, 0] * 0.02
            gwz = tcz + gp[:, 2] * 0.02
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            gm = ga8[gidx[:, 0]]
            xs, zs = gwx[gidx], gwz[gidx]
            keep = (
                (xs.max(axis=1) >= rx0) & (xs.min(axis=1) <= rx1)
                & (zs.max(axis=1) >= rz0) & (zs.min(axis=1) <= rz1)
                & np.isin(gm, [0, 1, 10, 13])
            )
            for tri in gidx[keep]:
                ti = len(self.rtris)
                t = np.stack([gwx[tri], gwz[tri]], axis=1)
                self.rtris.append(t)
                txmin, txmax = float(t[:, 0].min()), float(t[:, 0].max())
                tzmin, tzmax = float(t[:, 1].min()), float(t[:, 1].max())
                for gx_i in range(int(math.floor(txmin / 4.0)), int(math.floor(txmax / 4.0)) + 1):
                    for gz_i in range(int(math.floor(tzmin / 4.0)), int(math.floor(tzmax / 4.0)) + 1):
                        self.rgrid.setdefault((gx_i, gz_i), []).append(ti)
        self.rtris = np.array(self.rtris, dtype=np.float64) if self.rtris else np.zeros((0, 3, 2), dtype=np.float64)

    def is_asphalt_px(self, ix, iz):
        if 0 <= ix < self.nx and 0 <= iz < self.nz:
            return bool(self.grid[iz, ix])
        return False

    def exact_road_dist(self, wx, wz):
        if len(self.rtris) == 0:
            return 99.0
        best = 99.0
        px, pz = float(wx), float(wz)
        for ti in self.rgrid.get((int(math.floor(px / 4.0)), int(math.floor(pz / 4.0))), ()):
            t = self.rtris[ti]
            a0, a1 = float(t[0, 0]), float(t[0, 1])
            b0, b1 = float(t[1, 0]), float(t[1, 1])
            c0, c1 = float(t[2, 0]), float(t[2, 1])
            v0x, v0z = b0 - a0, b1 - a1
            v1x, v1z = c0 - a0, c1 - a1
            v2x, v2z = px - a0, pz - a1
            d00 = v0x * v0x + v0z * v0z
            d01 = v0x * v1x + v0z * v1z
            d11 = v1x * v1x + v1z * v1z
            d20 = v2x * v0x + v2z * v0z
            d21 = v2x * v1x + v2z * v1z
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-12:
                continue
            inv = 1.0 / den
            u = (d11 * d20 - d01 * d21) * inv
            v = (d00 * d21 - d01 * d20) * inv
            if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0 + 1e-4:
                return 0.0
            for ex0, ez0, ex1, ez1 in ((a0, a1, b0, b1), (b0, b1, c0, c1), (c0, c1, a0, a1)):
                dx, dz = ex1 - ex0, ez1 - ez0
                l2 = dx * dx + dz * dz
                if l2 < 1e-12:
                    tpar = 0.0
                else:
                    tpar = ((px - ex0) * dx + (pz - ez0) * dz) / l2
                    if tpar < 0.0:
                        tpar = 0.0
                    elif tpar > 1.0:
                        tpar = 1.0
                dist = math.hypot(px - (ex0 + tpar * dx), pz - (ez0 + tpar * dz))
                if dist < best:
                    best = dist
        return best

    def hits_exact(self, wx, wz):
        """Exact pixel + exact FSB road triangle check with 3.5 cm safety margin."""
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        if 0 <= ix < self.nx and 0 <= iz < self.nz and self.grid[iz, ix]:
            return True
        return self.exact_road_dist(wx, wz) <= 0.035

    def hits_quad_exact(self, corners_xz):
        """Checks all corners + dense edge samples against exact audit_glb grid."""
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

    def hits_point(self, wx, wz, margin_m=0.30):
        rad = max(0, int(math.ceil(margin_m / self.res)))
        ix = int(round((wx - self.gx0) / self.res))
        iz = int(round((wz - self.gz0) / self.res))
        x0, x1 = max(0, ix - rad), min(self.nx - 1, ix + rad)
        z0, z1 = max(0, iz - rad), min(self.nz - 1, iz + rad)
        if x0 <= x1 and z0 <= z1 and bool(self.grid[z0 : z1 + 1, x0 : x1 + 1].any()):
            return True
        return self.exact_road_dist(wx, wz) <= max(0.0, float(margin_m))

    def hits_obb(self, cx, cz, L, W, yaw, margin_m=0.25):
        ca, sa = math.cos(yaw), math.sin(yaw)
        hl, hw = 0.5 * L, 0.5 * W
        nu = max(2, int(math.ceil(L / 0.75)))
        nv = max(2, int(math.ceil(W / 0.75)))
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


def wing_basis(yaw):
    """Right-handed Blender Z-up basis: u along world yaw, n = u x UP pointing right-of-u."""
    u = Vector((math.cos(yaw), -math.sin(yaw), 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    return u, n


def w2l_xy(ts, wx, wz):
    return wx - ts.anc_wx, -(wz - ts.anc_wz)


def l2w_xy(ts, lx, ly):
    return ts.anc_wx + lx, ts.anc_wz - ly


def sample_wing_z(ts, cx, cz, L, W, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hl, hw = L * 0.5, W * 0.5
    zs = []
    for sx, sz in [(0, 0), (-1, -1), (1, -1), (1, 1), (-1, 1)]:
        wx = cx + sx * hl * ca - sz * hw * sa
        wz = cz + sx * hl * sa + sz * hw * ca
        zs.append(ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y)
    return min(zs), max(zs), zs[0]


def pick_road_side(u, n, cx, cz, target_wx, target_wz):
    d = Vector((target_wx - cx, -(target_wz - cz), 0.0))
    if d.length < 1e-3:
        return "+n"
    d.normalize()
    cands = [("+n", n.dot(d)), ("-n", (-n).dot(d)), ("+u", u.dot(d)), ("-u", (-u).dot(d))]
    return max(cands, key=lambda kv: kv[1])[0]


def face_frame(c, u, n, hl, hw, side):
    if side == "+n":
        return c + n * hw, u, n, 2.0 * hl
    if side == "-n":
        return c - n * hw, -u, -n, 2.0 * hl
    if side == "+u":
        return c + u * hl, -n, u, 2.0 * hw
    return c - u * hl, n, -u, 2.0 * hw


def make_solid_mat(name, rgb, roughness=0.72, metallic=0.0, spec=0.35, double_sided=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def make_local_img_mat(name, img_path, roughness=0.45, metallic=0.0, spec=0.36,
                       double_sided=False, nor_path=None, normal_strength=0.95, alpha_clip=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_clip:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.42
        if hasattr(mat, "surface_render_method"):
            try:
                mat.surface_render_method = "DITHERED"
            except Exception:
                pass
    if nor_path and os.path.isfile(nor_path):
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(nor_path, check_existing=True)
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_pbr_mat(name, diff_file, nor_file=None, rough_file=None,
                 base_color_factor=(1.0, 1.0, 1.0, 1.0), tint=None,
                 roughness=0.84, metallic=0.0, normal_strength=0.85,
                 max_dim=512, uv_scale=(1.0, 1.0), double_sided=False):
    """Wrapper around ultra_pbr_kit.make_polyhaven_pbr_mat supporting shared baseColorFactor."""
    mat = upk.make_polyhaven_pbr_mat(
        name=name,
        diff_file=diff_file,
        nor_file=nor_file,
        rough_file=rough_file,
        tint=tint,
        base_color_factor=base_color_factor,
        roughness=roughness,
        metallic=metallic,
        normal_strength=normal_strength,
        max_dim=max_dim,
        uv_scale=uv_scale,
    )
    mat.use_backface_culling = not double_sided
    return mat


def add_low_leaf_hedge(bm, uv_layer, p0_xy, p1_xy, z_fn, width=0.85, height=1.25,
                       leaf_mat_idx=0, seed=1, layers=3, card_size=0.95, is_road_fn=None):
    """
    Lightweight clipped German low hedge built ONLY from sparse alpha-MASK leaf cards
    (NO opaque core box, <= 3 crossed card layers per station -> minimal overdraw).
    p0_xy, p1_xy are Blender local XY coords (already transformed via w2l_xy).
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
    # 3 card orientations (front, back, transverse/crown) = exactly 3 quads per station.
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
        # gentle organic height variation (+-6cm), clamped to [1.0 .. height]
        zh = max(0.95, min(height, height + rng.uniform(-0.06, 0.06)))
        z0 = float(z_fn(cx, cy))
        for (side_k, z_frac, w_scale) in ang_specs:
            yaw_j = rng.uniform(-0.28, 0.28)
            tilt_j = rng.uniform(-0.16, 0.16)
            horiz = (U * math.cos(yaw_j) + N * math.sin(yaw_j)).normalized()
            if abs(side_k) > 0.5:
                # vertical side-facing leaf card slightly staggered front/back
                cu = horiz
                cv = (Z + N * (side_k * abs(tilt_j) * 0.5)).normalized()
                pos = Vector((cx, cy, z0 + zh * 0.52)) + N * (side_k * width * 0.28)
                hu = card_size * 0.56
                hv = zh * 0.62
            else:
                # near-horizontal top crown card bridging the clipped hedge top
                cu = (U * 0.92 + N * math.sin(yaw_j) * 0.55).normalized()
                cv = (N * 0.95 - U * math.sin(yaw_j) * 0.35).normalized()
                pos = Vector((cx, cy, z0 + zh * 0.97)) + N * rng.uniform(-width * 0.12, width * 0.12)
                hu = card_size * 0.62
                hv = width * 0.55 * w_scale
            v0 = bm.verts.new(pos - cu * hu - cv * hv)
            v1 = bm.verts.new(pos + cu * hu - cv * hv)
            v2 = bm.verts.new(pos + cu * hu + cv * hv)
            v3 = bm.verts.new(pos - cu * hu + cv * hv)
            try:
                f = bm.faces.new((v0, v1, v2, v3))
                f.material_index = int(leaf_mat_idx)
                for lp, uvv in zip(f.loops, ((0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98))):
                    lp[uv_layer].uv = uvv
                emitted += 1
            except ValueError:
                pass
    return emitted


class UF1Builder:
    """High-precision BMesh geometry builder with outward normals, UVs, and architectural micro-assets."""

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

    def add_obox(self, c, u, n, x0, x1, y0, y1, z0, z1, mat_idx, uv=2.8,
                 skip_bottom=True, skip_top=False, skip_back=False, face_mats=None):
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
        if not skip_back:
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

    def add_cyl(self, p0, p1, r0, r1, segs, mat_idx, cap_bot=False, cap_top=True, smooth=True):
        axis = p1 - p0
        L = axis.length
        if L < 1e-4:
            return
        ez = axis / L
        ref = Vector((0.0, 0.0, 1.0)) if abs(ez.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        ex = ez.cross(ref).normalized()
        ey = ez.cross(ex).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = ex * math.cos(a) + ey * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i],
                          [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, L), (i / segs, L)],
                          mat_idx, smooth=smooth)
        if cap_top and r1 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(p1, ring1[i], ring1[j], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_idx)
        if cap_bot and r0 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(p0, ring0[j], ring0[i], [(0.5, 0.5), (1.0, 0.5), (0.5, 1.0)], mat_idx)

    def add_uv_plate(self, center, u, n, width, height, uv_rect, mat_idx, back_mat=None, depth=0.05):
        u0, v0, u1, v1 = uv_rect
        hw, hh = width * 0.5, height * 0.5
        if back_mat is not None and depth > 0.005:
            self.add_obox(center, u, n, -hw, hw, 0.0, depth, -hh, hh, back_mat, uv=1.0, skip_bottom=False)
        f_off = depth + 0.006 if back_mat is not None else 0.012
        p0 = center - u * hw - UP * hh + n * f_off
        p1 = center + u * hw - UP * hh + n * f_off
        p2 = center + u * hw + UP * hh + n * f_off
        p3 = center - u * hw + UP * hh + n * f_off
        self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_idx)

    def add_sign_plate(self, center, u, n, width, height, sign_key, mat_idx, back_mat=None, depth=0.05, atlas="signs"):
        uv_map = UF1_SIGN_UVS if atlas == "signs" else UF1_STVO_UVS
        self.add_uv_plate(center, u, n, width, height, uv_map[sign_key], mat_idx, back_mat=back_mat, depth=depth)

    # ------------------------------------------------------------------
    # TRUE 3D ARCHITECTURAL DEEP RECESSED WINDOW (ultra-lean 32-vert deep shadow-box!)
    # ------------------------------------------------------------------
    def add_deep_window(self, center, u, n, width, height,
                        win_mat, frame_mat, sill_mat, wall_reveal_mat,
                        variant="win_2pane", depth=0.18,
                        add_sill=True, add_rollladen=True, rollladen_mat=None,
                        mullions=0, transom=False):
        hw, hh = width * 0.5, height * 0.5
        ft = 0.075
        proj = max(0.08, min(0.14, depth * 0.68))
        lint_h = 0.16 if add_rollladen else ft
        top_m = (rollladen_mat if (add_rollladen and rollladen_mat is not None) else frame_mat)

        def pt(x, y, z):
            return center + u * x + n * y + UP * z

        # Left & right deep reveal jambs (inner shadow cheek + front lip only -> 8 verts/jamb!)
        # Left jamb inner cheek faces +u; front face faces +n
        self.add_quad(pt(-hw + ft, 0.0, -hh), pt(-hw + ft, proj, -hh), pt(-hw + ft, proj, hh - lint_h), pt(-hw + ft, 0.0, hh - lint_h), [(0,0),(0.2,0),(0.2,1),(0,1)], frame_mat)
        self.add_quad(pt(-hw, proj, -hh), pt(-hw + ft, proj, -hh), pt(-hw + ft, proj, hh - lint_h), pt(-hw, proj, hh - lint_h), [(0,0),(0.1,0),(0.1,1),(0,1)], frame_mat)
        # Right jamb inner cheek faces -u; front face faces +n
        self.add_quad(pt(hw - ft, proj, -hh), pt(hw - ft, 0.0, -hh), pt(hw - ft, 0.0, hh - lint_h), pt(hw - ft, proj, hh - lint_h), [(0,0),(0.2,0),(0.2,1),(0,1)], frame_mat)
        self.add_quad(pt(hw - ft, proj, -hh), pt(hw, proj, -hh), pt(hw, proj, hh - lint_h), pt(hw - ft, proj, hh - lint_h), [(0,0),(0.1,0),(0.1,1),(0,1)], frame_mat)

        # Top lintel / Rollladenkasten shutter box (front face + underside shadow soffit!)
        p_top = proj + (0.02 if add_rollladen else 0.0)
        self.add_quad(pt(-hw, p_top, hh - lint_h), pt(hw, p_top, hh - lint_h), pt(hw, p_top, hh + 0.03), pt(-hw, p_top, hh + 0.03), [(0,0),(1,0),(1,0.2),(0,0.2)], top_m)
        self.add_quad(pt(-hw, 0.0, hh - lint_h), pt(hw, 0.0, hh - lint_h), pt(hw, p_top, hh - lint_h), pt(-hw, p_top, hh - lint_h), [(0,0),(1,0),(1,0.2),(0,0.2)], top_m)

        # Optional 3D mullions / horizontal transom bar (used on Hotel Scirocco hero wood windows!)
        if mullions >= 1 and width >= 1.2:
            for mi in range(1, mullions + 1):
                mx = -hw + width * (mi / (mullions + 1))
                self.add_quad(pt(mx - 0.028, 0.068, -hh + 0.02), pt(mx + 0.028, 0.068, -hh + 0.02),
                              pt(mx + 0.028, 0.068, hh - lint_h), pt(mx - 0.028, 0.068, hh - lint_h), [(0,0),(0.1,0),(0.1,1),(0,1)], frame_mat)
        if transom:
            tz = hh * 0.34
            self.add_quad(pt(-hw + ft, 0.082, tz - 0.036), pt(hw - ft, 0.082, tz - 0.036),
                          pt(hw - ft, 0.082, tz + 0.036), pt(-hw + ft, 0.082, tz + 0.036), [(0,0),(1,0),(1,0.1),(0,0.1)], frame_mat)
            self.add_quad(pt(-hw + ft, 0.02, tz - 0.036), pt(hw - ft, 0.02, tz - 0.036),
                          pt(hw - ft, 0.082, tz - 0.036), pt(-hw + ft, 0.082, tz - 0.036), [(0,0),(1,0),(1,0.1),(0,0.1)], frame_mat)

        # Projecting sloped 3D aluminum / stone sill (Fensterbank: top sloped face + front drip lip = 8 verts!)
        if add_sill:
            ps = proj + 0.075
            sw = hw + 0.06
            self.add_quad(pt(-sw, ps, -hh - 0.015), pt(sw, ps, -hh - 0.015), pt(sw, 0.0, -hh + 0.015), pt(-sw, 0.0, -hh + 0.015), [(0,0),(1,0),(1,0.2),(0,0.2)], sill_mat)
            self.add_quad(pt(-sw, ps, -hh - 0.065), pt(sw, ps, -hh - 0.065), pt(sw, ps, -hh - 0.015), pt(-sw, ps, -hh - 0.015), [(0,0),(1,0),(1,0.1),(0,0.1)], sill_mat)

        # Recessed THA7WindowAtlasDE glazing plane (glass-only warm night glow!)
        u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.THA7_KEY_ALIASES.get(variant, "win_2pane")]
        gw = hw - ft * 0.90
        gh_bot = -hh + 0.01
        gh_top = hh - lint_h + 0.01
        g_off = 0.022
        self.add_quad(
            pt(-gw, g_off, gh_bot), pt(gw, g_off, gh_bot),
            pt(gw, g_off, gh_top), pt(-gw, g_off, gh_top),
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_mat,
        )

    # ------------------------------------------------------------------
    # TRUE 3D BEVELLED CIRCULAR MARITIME PORTHOLE (Hotel Scirocco Bullaugen!)
    # ------------------------------------------------------------------
    def add_porthole_window(self, center, u, n, radius, outer_ring_mat, inner_bevel_mat, win_mat, segs=24):
        """
        Authentic Hotel Scirocco Bullauge porthole (step_103.png):
        thick bevelled charcoal outer ring, recessed sloped inner throat,
        circular THA7WindowAtlasDE warm glazing pane!
        """
        r_out = radius * 1.24
        r_mid = radius * 1.12
        r_in = radius * 0.94
        d_front = 0.14
        d_bevel = 0.10
        d_glass = 0.025

        # Use clean inner glass region of win_2pane_warm cell for warm night glow
        u0, v0, u1, v1 = twk.THA7_CELL_UVS["win_2pane_warm"]
        uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        ur, vr = 0.34 * (u1 - u0), 0.34 * (v1 - v0)

        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            d0 = u * math.cos(a0) + UP * math.sin(a0)
            d1 = u * math.cos(a1) + UP * math.sin(a1)

            # Outer cylinder flange from wall (0.0) to bevel edge (d_bevel)
            po0_b, po1_b = center + d0 * r_out, center + d1 * r_out
            po0_f, po1_f = po0_b + n * d_bevel, po1_b + n * d_bevel
            self.add_quad(po0_b, po1_b, po1_f, po0_f, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], outer_ring_mat, smooth=True)

            # Front chamfered face (r_out -> r_mid, d_bevel -> d_front)
            pm0_f, pm1_f = center + d0 * r_mid + n * d_front, center + d1 * r_mid + n * d_front
            self.add_quad(po0_f, po1_f, pm1_f, pm0_f, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], outer_ring_mat, smooth=True)

            # Inner recessed throat sloping back to glass (r_mid @ d_front -> r_in @ d_glass)
            pi0_g, pi1_g = center + d0 * r_in + n * d_glass, center + d1 * r_in + n * d_glass
            self.add_quad(pm0_f, pm1_f, pi1_g, pi0_g, [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], inner_bevel_mat, smooth=True)

            # Circular recessed glass wedge (THA7WindowAtlasDE)
            uv0 = (uc, vc)
            uv1 = (uc + math.cos(a0) * ur, vc + math.sin(a0) * vr)
            uv2 = (uc + math.cos(a1) * ur, vc + math.sin(a1) * vr)
            self.add_tri(center + n * d_glass, pi0_g, pi1_g, [uv0, uv1, uv2], win_mat)

    # ------------------------------------------------------------------
    # ORNAMENTAL WROUGHT-IRON FENCE PANEL (crisp forged square bars + scroll diamonds!)
    # ------------------------------------------------------------------
    def add_wrought_iron_panel(self, p_center, u, n, span, z_bot, z_top, iron_mat):
        hs = span * 0.5
        # Top, sub-top & bottom forged flat iron rails
        self.add_obox(p_center, u, n, -hs, hs, -0.022, 0.022, z_top - 0.032, z_top, iron_mat, uv=1.0, skip_bottom=False)
        self.add_obox(p_center, u, n, -hs, hs, -0.018, 0.018, z_top - 0.14, z_top - 0.115, iron_mat, uv=1.0, skip_bottom=False)
        self.add_obox(p_center, u, n, -hs, hs, -0.022, 0.022, z_bot, z_bot + 0.032, iron_mat, uv=1.0, skip_bottom=False)

        # Slender square forged vertical pickets every ~0.18m (authentic square iron bars!)
        n_pk = max(6, int(round(span / 0.18)))
        for i in range(n_pk):
            ox = -hs + 0.08 + (span - 0.16) * i / max(1, n_pk - 1)
            self.add_obox(p_center + u * ox, u, n, -0.011, 0.011, -0.011, 0.011, z_bot, z_top + 0.03, iron_mat, uv=0.5, skip_bottom=True)

        # Delicate ornamental square-diamond scroll loops along upper frieze + 3 central scroll medallions!
        z_ring = z_top - 0.075
        r_ring = 0.046
        n_rings = max(4, int(round(span / 0.38)))
        for ri in range(n_rings):
            rx = -hs + 0.18 + (span - 0.36) * ri / max(1, n_rings - 1)
            rc_p = p_center + u * rx + UP * z_ring
            for k in range(4):
                a0 = 0.5 * math.pi * k
                a1 = 0.5 * math.pi * (k + 1)
                q0 = rc_p + u * (math.cos(a0) * r_ring) + UP * (math.sin(a0) * r_ring)
                q1 = rc_p + u * (math.cos(a1) * r_ring) + UP * (math.sin(a1) * r_ring)
                # Forged ribbon segment (2-quad strip visible from both sides)
                d_v = (q1 - q0)
                if d_v.length > 1e-4:
                    perp = d_v.cross(n).normalized() * 0.010
                    self.add_quad(q0 - perp + n * 0.012, q1 - perp + n * 0.012, q1 + perp + n * 0.012, q0 + perp + n * 0.012, [(0,0),(1,0),(1,1),(0,1)], iron_mat)
                    self.add_quad(q1 - perp - n * 0.012, q0 - perp - n * 0.012, q0 + perp - n * 0.012, q1 + perp - n * 0.012, [(0,0),(1,0),(1,1),(0,1)], iron_mat)

        z_mid = 0.5 * (z_bot + z_top - 0.12)
        for sx in (-0.28, 0.0, 0.28):
            if abs(sx * span) > hs - 0.22:
                continue
            mc = p_center + u * (sx * span) + UP * z_mid
            for k in range(6):
                a0 = 2.0 * math.pi * k / 6
                a1 = 2.0 * math.pi * (k + 1) / 6
                q0 = mc + u * (math.cos(a0) * 0.115) + UP * (math.sin(a0) * 0.115)
                q1 = mc + u * (math.cos(a1) * 0.115) + UP * (math.sin(a1) * 0.115)
                d_v = (q1 - q0)
                if d_v.length > 1e-4:
                    perp = d_v.cross(n).normalized() * 0.012
                    self.add_quad(q0 - perp + n * 0.014, q1 - perp + n * 0.014, q1 + perp + n * 0.014, q0 + perp + n * 0.014, [(0,0),(1,0),(1,1),(0,1)], iron_mat)
                    self.add_quad(q1 - perp - n * 0.014, q0 - perp - n * 0.014, q0 + perp - n * 0.014, q1 + perp - n * 0.014, [(0,0),(1,0),(1,1),(0,1)], iron_mat)

    # ------------------------------------------------------------------
    # MINIATURE GABLED GARDEN LANTERN POST (exact step_103.png!)
    # ------------------------------------------------------------------
    def add_garden_lantern_post(self, base_pos, u, n, stone_mat, roof_mat, glass_mat, height=1.28):
        # Stepped square granite/cream post + lantern box with tiny overhanging pitched gable roof!
        self.add_obox(base_pos, u, n, -0.14, 0.14, -0.14, 0.14, -0.25, 0.12, stone_mat, uv=1.0)
        self.add_obox(base_pos, u, n, -0.095, 0.095, -0.095, 0.095, 0.12, height - 0.34, stone_mat, uv=1.0)
        # Lantern base sill
        z_l0 = height - 0.34
        z_l1 = height - 0.08
        self.add_obox(base_pos, u, n, -0.15, 0.15, -0.15, 0.15, z_l0 - 0.04, z_l0, stone_mat, uv=1.0, skip_bottom=False)
        # Warm frosted glass lantern box
        self.add_obox(base_pos, u, n, -0.095, 0.095, -0.095, 0.095, z_l0, z_l1, glass_mat, uv=0.5)
        # 4 tiny corner mullions
        for su in (-0.11, 0.11):
            for sn in (-0.11, 0.11):
                self.add_obox(base_pos + u * su + n * sn, u, n, -0.018, 0.018, -0.018, 0.018, z_l0, z_l1 + 0.02, stone_mat, uv=0.5)
        # Tiny overhanging pitched gable roof cap!
        rw, rd, rh = 0.22, 0.18, 0.15
        p_e0 = base_pos - u * rw - n * rd + UP * z_l1
        p_e1 = base_pos + u * rw - n * rd + UP * z_l1
        p_e2 = base_pos + u * rw + n * rd + UP * z_l1
        p_e3 = base_pos - u * rw + n * rd + UP * z_l1
        r0 = base_pos - n * rd + UP * (z_l1 + rh)
        r1 = base_pos + n * rd + UP * (z_l1 + rh)
        self.add_quad(p_e0, p_e3, r1, r0, [(0, 0), (1, 0), (1, 1), (0, 1)], roof_mat)
        self.add_quad(p_e2, p_e1, r0, r1, [(0, 0), (1, 0), (1, 1), (0, 1)], roof_mat)
        self.add_tri(p_e0, p_e1, r0, [(0, 0), (1, 0), (0.5, 1)], stone_mat)
        self.add_tri(p_e2, p_e3, r1, [(0, 0), (1, 0), (0.5, 1)], stone_mat)

    # ------------------------------------------------------------------
    # OCTAGONAL DARK-TIMBER GARDEN KIOSK PAVILION (step_103.png!)
    # ------------------------------------------------------------------
    def add_octagonal_garden_pavilion(self, base_pos, radius, h_wall, h_roof, wall_mat, roof_mat, trim_mat):
        segs = 8
        z0 = -0.35
        r_eave = radius * 1.24
        # Base octagonal walls
        bot, top, eave = [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs + math.pi / 8.0
            ca, sa = math.cos(a), math.sin(a)
            bot.append(base_pos + Vector((ca * radius, sa * radius, z0)))
            top.append(base_pos + Vector((ca * radius, sa * radius, h_wall)))
            eave.append(base_pos + Vector((ca * r_eave, sa * r_eave, h_wall - 0.14)))
        apex = base_pos + UP * (h_wall + h_roof)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(bot[i], bot[j], top[j], top[i], [(0, 0), (1.4, 0), (1.4, 1.4), (0, 1.4)], wall_mat)
            # Soffit underside
            self.add_quad(top[j], top[i], eave[i], eave[j], [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], trim_mat)
            # Pyramidal shingled roof facet
            self.add_tri(eave[i], eave[j], apex, [(0, 0), (1.8, 0), (0.9, 1.8)], roof_mat)
        # Roof finial
        self.add_cyl(apex - UP * 0.08, apex + UP * 0.24, 0.06, 0.02, 6, trim_mat)

    # ------------------------------------------------------------------
    # NATURAL SCULPTED GRANITE BOULDER (Findling beside stairs, step_103.png!)
    # ------------------------------------------------------------------
    def add_granite_boulder(self, center_pos, rx, ry, rz, stone_mat, seed=103):
        rng = random.Random(seed)
        rings = 5
        segs = 8
        pts = []
        for ir in range(1, rings):
            phi = math.pi * ir / rings
            r_ring = []
            for iseg in range(segs):
                th = 2.0 * math.pi * iseg / segs
                jit = rng.uniform(0.84, 1.16)
                x = math.sin(phi) * math.cos(th) * rx * jit
                y = math.sin(phi) * math.sin(th) * ry * jit
                z = (math.cos(phi) * 0.5 + 0.42) * rz * jit
                r_ring.append(center_pos + Vector((x, y, z)))
            pts.append(r_ring)
        top_p = center_pos + Vector((0.0, 0.0, rz * 0.96))
        bot_p = center_pos + Vector((0.0, 0.0, -0.15))
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            self.add_tri(top_p, pts[0][iseg], pts[0][jn], [(0.5, 0.5), (1, 0), (0, 1)], stone_mat, smooth=True)
            self.add_tri(bot_p, pts[-1][jn], pts[-1][iseg], [(0.5, 0.5), (1, 0), (0, 1)], stone_mat, smooth=True)
            for ir in range(len(pts) - 1):
                self.add_quad(pts[ir][iseg], pts[ir + 1][iseg], pts[ir + 1][jn], pts[ir][jn],
                              [(0, 0), (0.8, 0), (0.8, 0.8), (0, 0.8)], stone_mat, smooth=True)

    # ------------------------------------------------------------------
    # ENHANCED SMOOTH 3D RED VW SCIROCCO II COUPE (Hotel Scirocco roof!)
    # ------------------------------------------------------------------
    def add_scirocco_roof_car(self, center_xyz, yaw_rad, scale,
                              body_mat, glass_mat, tire_mat, chrome_mat, light_mat, amber_mat, mount_mat):
        """Calls ultra_pbr_kit.add_smooth_vw_car_sculpture('scirocco') + adds authentic
        Scirocco II steel roof mounting cradles, rear matte-black spoiler, side mirrors,
        black body molding strip, amber indicators & red taillights."""
        upk.add_smooth_vw_car_sculpture(
            self.bm, self.uv, center_xyz, yaw_rad, scale=scale, variant="scirocco",
            body_mat_idx=body_mat, glass_mat_idx=glass_mat, tire_mat_idx=tire_mat,
            chrome_mat_idx=chrome_mat, light_mat_idx=light_mat, half_buried=False,
        )
        c_y, s_y = math.cos(yaw_rad), math.sin(yaw_rad)
        u_f = Vector((c_y, s_y, 0.0))
        n_l = Vector((-s_y, c_y, 0.0))
        c0 = Vector(center_xyz)
        # 4 dark steel mounting cradles under tires down into roof deck
        for wx_c in (-1.22, 1.22):
            for sy in (-0.76, 0.76):
                cp = c0 + u_f * (wx_c * scale) + n_l * (sy * scale)
                self.add_obox(cp, u_f, n_l, -0.22 * scale, 0.22 * scale, -0.14 * scale, 0.14 * scale,
                              -0.38 * scale, 0.10 * scale, mount_mat, uv=1.0, skip_bottom=False)
        # Iconic black rear decklid lip spoiler on 1980s VW Scirocco II
        self.add_obox(c0 + u_f * (-1.92 * scale), u_f, n_l, -0.14 * scale, 0.14 * scale,
                      -0.70 * scale, 0.70 * scale, 0.90 * scale, 1.00 * scale, tire_mat, uv=1.0, skip_bottom=False)
        # Amber corner front turn signals + front license plate
        for sy in (-0.70, 0.70):
            self.add_obox(c0 + u_f * (1.96 * scale) + n_l * (sy * scale), u_f, n_l,
                          -0.06 * scale, 0.08 * scale, -0.09 * scale, 0.09 * scale,
                          0.54 * scale, 0.67 * scale, amber_mat, uv=0.5, skip_bottom=False)
        self.add_obox(c0 + u_f * (2.11 * scale), u_f, n_l, -0.02 * scale, 0.03 * scale,
                      -0.26 * scale, 0.26 * scale, 0.32 * scale, 0.44 * scale, light_mat, uv=0.5, skip_bottom=False)
        # Black side mirrors
        for sy in (-0.82, 0.82):
            self.add_obox(c0 + u_f * (0.48 * scale) + n_l * (sy * scale), u_f, n_l,
                          -0.07 * scale, 0.07 * scale, -0.09 * scale, 0.09 * scale,
                          0.86 * scale, 0.97 * scale, tire_mat, uv=0.5, skip_bottom=False)
        # Visible dark-glass greenhouse overlay (glass loft inside body hull is occluded):
        sec_top = [
            (-2.02, 0.88, 0.66), (-1.82, 0.96, 0.72), (-1.15, 1.18, 0.66),
            (-1.15, 1.18, 0.66), (-0.45, 1.30, 0.60), (0.35, 1.29, 0.60),
            (1.05, 0.86, 0.70), (1.85, 0.76, 0.70), (2.04, 0.68, 0.64),
        ]

        def _z_top(x):
            if x <= sec_top[0][0]:
                return sec_top[0][1]
            for k in range(len(sec_top) - 1):
                x0, z0, _ = sec_top[k]
                x1, z1, _ = sec_top[k + 1]
                if x <= x1:
                    t = (x - x0) / max(1e-6, x1 - x0)
                    return z0 + (z1 - z0) * t
            return sec_top[-1][1]

        def _w_top(x):
            if x <= sec_top[0][0]:
                return sec_top[0][2]
            for k in range(len(sec_top) - 1):
                x0, _, w0 = sec_top[k]
                x1, _, w1 = sec_top[k + 1]
                if x <= x1:
                    t = (x - x0) / max(1e-6, x1 - x0)
                    return w0 + (w1 - w0) * t
            return sec_top[-1][2]

        def _ptc(lx, ly, lz):
            return c0 + u_f * (lx * scale) + n_l * (ly * scale) + UP * (lz * scale)

        for xa, xb, wk in ((0.38, 1.00, 0.86), (-1.75, -0.50, 0.86)):
            za = _z_top(xa) + 0.055
            zb = _z_top(xb) + 0.055
            wa = _w_top(xa) * wk
            wb = _w_top(xb) * wk
            self.add_quad(_ptc(xa, -wa, za), _ptc(xb, -wb, zb), _ptc(xb, wb, zb), _ptc(xa, wa, za),
                          [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
        for side_s in (-1.0, 1.0):
            for xa, xb, ztop_s in ((-0.95, -0.25, 1.14), (-0.25, 0.55, 1.10)):
                y_bot = 0.805 * side_s
                y_top_s = 0.715 * side_s
                if side_s > 0:
                    self.add_quad(_ptc(xa, y_bot, 0.92), _ptc(xa, y_top_s, ztop_s),
                                  _ptc(xb, y_top_s, ztop_s), _ptc(xb, y_bot, 0.92),
                                  [(0, 0), (0, 1), (1, 1), (1, 0)], glass_mat)
                else:
                    self.add_quad(_ptc(xa, y_bot, 0.92), _ptc(xb, y_bot, 0.92),
                                  _ptc(xb, y_top_s, ztop_s), _ptc(xa, y_top_s, ztop_s),
                                  [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

    # ------------------------------------------------------------------
    # MODERN GERMAN HATCHBACK / MPV PARKED CAR (Golf / Touran — #73, #72, #84!)
    # ------------------------------------------------------------------
    def add_parked_hatchback_car(self, center_xyz, yaw_rad, scale=0.96, variant="golf",
                                 body_mat=0, glass_mat=0, tire_mat=0, rim_mat=0,
                                 light_mat=0, tail_mat=0):
        """Outward-normal verified modern German hatchback ('golf') or compact MPV/wagon ('passat')
        with closed dark underbody floorpan, bevelled bumper/hood/roof profile, 12-segment cylindrical
        dark rubber tires + 10-segment silver alloy hubcaps sitting flush at z=0, dark reflective
        windows with B-pillars, headlights, red taillights, and front/rear license plates."""
        c_y, s_y = math.cos(yaw_rad), math.sin(yaw_rad)
        u_f = Vector((c_y, s_y, 0.0))
        n_l = Vector((-s_y, c_y, 0.0))
        c0 = Vector(center_xyz)

        def _pt(lx, ly, lz):
            return c0 + u_f * (lx * scale) + n_l * (ly * scale) + UP * (lz * scale)

        is_mpv = (variant in ("passat", "touran", "mpv"))
        if is_mpv:
            # Modern VW Touran / Passat Variant MPV (~4.42m x 1.78m x 1.58m)
            secs = [
                (-2.16, 0.74, 0.80, 0.82, 0.65, 0.22, 0.52, 0.84, 1.44),
                (-1.92, 0.82, 0.88, 0.89, 0.71, 0.18, 0.50, 0.88, 1.55),
                (-0.82, 0.83, 0.89, 0.90, 0.72, 0.17, 0.50, 0.90, 1.58),
                ( 0.40, 0.83, 0.89, 0.90, 0.72, 0.17, 0.50, 0.89, 1.56),
                ( 1.16, 0.82, 0.88, 0.87, 0.75, 0.18, 0.48, 0.82, 0.96),
                ( 1.88, 0.78, 0.84, 0.83, 0.71, 0.19, 0.46, 0.72, 0.82),
                ( 2.14, 0.68, 0.75, 0.74, 0.63, 0.23, 0.44, 0.62, 0.69),
            ]
            wx_f, wx_r, wr, wy_w = 1.32, -1.34, 0.315, 0.78
            cab_x0, cab_x1, cab_z0, cab_z1 = -1.84, 1.04, 0.90, 1.48
        else:
            # Modern VW Golf VII/VIII hatchback (~4.20m x 1.76m x 1.46m)
            secs = [
                (-2.04, 0.72, 0.79, 0.81, 0.64, 0.22, 0.50, 0.80, 1.30),
                (-1.78, 0.81, 0.87, 0.88, 0.69, 0.18, 0.48, 0.85, 1.42),
                (-0.74, 0.82, 0.88, 0.89, 0.70, 0.17, 0.48, 0.87, 1.46),
                ( 0.36, 0.82, 0.88, 0.89, 0.70, 0.17, 0.48, 0.86, 1.45),
                ( 1.10, 0.81, 0.87, 0.86, 0.73, 0.18, 0.46, 0.79, 0.92),
                ( 1.80, 0.77, 0.83, 0.82, 0.69, 0.19, 0.44, 0.70, 0.79),
                ( 2.06, 0.66, 0.74, 0.73, 0.62, 0.23, 0.42, 0.60, 0.67),
            ]
            wx_f, wx_r, wr, wy_w = 1.25, -1.27, 0.31, 0.77
            cab_x0, cab_x1, cab_z0, cab_z1 = -1.68, 0.96, 0.87, 1.38

        # 9-vertex smooth bevelled ring profile; j=0->1 is closed dark underbody floorpan!
        rings = []
        for lx, hwb, hwl, hwm, hwt, zb, zl, zm, zt in secs:
            pts_r = [
                _pt(lx, -hwb, zb),
                _pt(lx,  hwb, zb),
                _pt(lx,  hwl, zl),
                _pt(lx,  hwm, zm),
                _pt(lx,  hwt, zt),
                _pt(lx,  0.0, zt + 0.03),
                _pt(lx, -hwt, zt),
                _pt(lx, -hwm, zm),
                _pt(lx, -hwl, zl),
            ]
            rings.append([self.bm.verts.new(p) for p in pts_r])
        np_r = len(rings[0])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(np_r):
                jn = (j + 1) % np_r
                try:
                    # Verified outward normal: (r0[jn]-r0[j]) x (r1[j]-r0[j]) points strictly OUTWARD!
                    f = self.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                    f.material_index = int(tire_mat if j == 0 else body_mat)
                    f.smooth = (j != 0)
                    for lp in f.loops:
                        lp[self.uv].uv = (0.5, 0.5)
                except ValueError:
                    pass
        # Rear cap (-u_f normal = rings[0]) and Front cap (+u_f normal = reversed(rings[-1]))
        for r_cap, rev in ((rings[0], False), (rings[-1], True)):
            try:
                f = self.bm.faces.new(list(reversed(r_cap)) if rev else r_cap)
                f.material_index = int(body_mat)
                for lp in f.loops:
                    lp[self.uv].uv = (0.5, 0.5)
            except ValueError:
                pass

        # Dark reflective windshield, rear hatchback glass & split side windows (+2.8cm proud of lofted door skin so never buried!)
        ws_b0, ws_b1 = _pt(cab_x1 + 0.14, -0.68, cab_z0 + 0.02), _pt(cab_x1 + 0.14, 0.68, cab_z0 + 0.02)
        ws_t1, ws_t0 = _pt(0.38, 0.63, cab_z1 + 0.035), _pt(0.38, -0.63, cab_z1 + 0.035)
        self.add_quad(ws_b0, ws_b1, ws_t1, ws_t0, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

        rw_b0, rw_b1 = _pt(secs[0][0] - 0.032, 0.64, cab_z0 + 0.01), _pt(secs[0][0] - 0.032, -0.64, cab_z0 + 0.01)
        rw_t1, rw_t0 = _pt(cab_x0 - 0.035, -0.59, cab_z1 + 0.015), _pt(cab_x0 - 0.035, 0.59, cab_z1 + 0.015)
        self.add_quad(rw_b0, rw_b1, rw_t1, rw_t0, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

        for sy in (-1.0, 1.0):
            y_gb = sy * 0.912
            y_gt = sy * 0.742
            # Rear passenger window + Front driver window separated by B-pillar gap at lx = -0.22..-0.08
            for xa_w, xb_w, xt_a, xt_b in (
                (cab_x0 + 0.14, -0.22, cab_x0 + 0.18, -0.22),
                (-0.08, cab_x1 - 0.12, -0.08, 0.34),
            ):
                sg0 = _pt(xa_w, y_gb, cab_z0 + 0.01)
                sg1 = _pt(xb_w, y_gb, cab_z0)
                sg2 = _pt(xt_b, y_gt, cab_z1 - 0.01)
                sg3 = _pt(xt_a, y_gt, cab_z1 - 0.01)
                if sy > 0:
                    self.add_quad(sg0, sg1, sg2, sg3, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)
                else:
                    self.add_quad(sg1, sg0, sg3, sg2, [(0, 0), (1, 0), (1, 1), (0, 1)], glass_mat)

        # Outward-verified decals: white front/rear license plates, dark grille, white headlights & red wrap-around taillights!
        xf_n, xr_n = secs[-1][0] + 0.024, secs[0][0] - 0.024
        self.add_quad(_pt(xf_n - 0.004, -0.46, 0.44), _pt(xf_n - 0.004, 0.46, 0.44),
                      _pt(xf_n - 0.004, 0.46, 0.54), _pt(xf_n - 0.004, -0.46, 0.54), [(0,0),(1,0),(1,1),(0,1)], tire_mat)
        self.add_quad(_pt(xf_n, -0.26, 0.30), _pt(xf_n, 0.26, 0.30),
                      _pt(xf_n, 0.26, 0.41), _pt(xf_n, -0.26, 0.41), [(0,0),(1,0),(1,1),(0,1)], light_mat)
        self.add_quad(_pt(xr_n - 0.012, 0.27, 0.50), _pt(xr_n - 0.012, -0.27, 0.50),
                      _pt(xr_n - 0.012, -0.27, 0.62), _pt(xr_n - 0.012, 0.27, 0.62), [(0,0),(1,0),(1,1),(0,1)], light_mat)
        for sy in (-0.52, 0.52):
            self.add_quad(_pt(xf_n - 0.02, sy - 0.15, 0.52), _pt(xf_n - 0.02, sy + 0.15, 0.52),
                          _pt(xf_n - 0.02, sy + 0.15, 0.64), _pt(xf_n - 0.02, sy - 0.15, 0.64), [(0,0),(1,0),(1,1),(0,1)], light_mat)
            self.add_quad(_pt(xr_n - 0.012, sy + 0.20, 0.66), _pt(xr_n - 0.012, sy - 0.20, 0.66),
                          _pt(xr_n - 0.012, sy - 0.20, 0.80), _pt(xr_n - 0.012, sy + 0.20, 0.80), [(0,0),(1,0),(1,1),(0,1)], tail_mat)

        # 4 full 12-segment cylindrical dark rubber tires (r~0.31m, width=0.21m) + 12-seg silver alloy hubcaps sitting flush at z=0!
        nw = 12
        for wx_w in (wx_f, wx_r):
            for sy in (-1.0, 1.0):
                yin = sy * (wy_w - 0.12)
                yout = sy * (wy_w + 0.09)
                yrim = sy * (wy_w + 0.096)
                v_in = [self.bm.verts.new(_pt(wx_w + wr * math.cos(k * math.tau / nw), yin, wr + wr * math.sin(k * math.tau / nw))) for k in range(nw)]
                v_out = [self.bm.verts.new(_pt(wx_w + wr * math.cos(k * math.tau / nw), yout, wr + wr * math.sin(k * math.tau / nw))) for k in range(nw)]
                v_rim = [self.bm.verts.new(_pt(wx_w + wr * 0.62 * math.cos(k * math.tau / nw), yrim, wr + wr * 0.62 * math.sin(k * math.tau / nw))) for k in range(nw)]
                for k in range(nw):
                    kn = (k + 1) % nw
                    q_t = (v_in[k], v_out[k], v_out[kn], v_in[kn]) if sy > 0 else (v_out[k], v_in[k], v_in[kn], v_out[kn])
                    try:
                        ft = self.bm.faces.new(q_t)
                        ft.material_index = int(tire_mat)
                        ft.smooth = True
                        for lp in ft.loops:
                            lp[self.uv].uv = (0.5, 0.5)
                    except ValueError:
                        pass
                # Outward sidewall cap (+n_l when sy>0 => reversed(ring_vs); -n_l when sy<0 => ring_vs!)
                for ring_vs, m_idx in ((v_out, tire_mat), (v_rim, rim_mat)):
                    try:
                        fc = self.bm.faces.new(list(reversed(ring_vs)) if sy > 0 else ring_vs)
                        fc.material_index = int(m_idx)
                        for lp in fc.loops:
                            lp[self.uv].uv = (0.5, 0.5)
                    except ValueError:
                        pass

    # ------------------------------------------------------------------
    # CRAFTED GERMAN PITCHED ROOF (Overhang + Soffit + Ridge + Gutters + Downspouts + Chimney)
    # ------------------------------------------------------------------
    def add_pitched_roof_crafted(self, c, u, n, hl, hw, z_eave, z_ridge, z_ground,
                                 roof_mat, gable_mat, fascia_mat, gutter_mat, chimney_mat,
                                 ov_eave=0.48, ov_gable=0.35, add_gutters=True, add_chimney=True, seed=1):
        """Authentic pitched roof with ridge running along u."""
        # Gable end triangles (+u and -u)
        for sign in (-1.0, 1.0):
            gx = sign * hl
            p0 = c + u * gx - n * hw + UP * z_eave
            p1 = c + u * gx + n * hw + UP * z_eave
            p2 = c + u * gx + UP * z_ridge
            if sign > 0:
                self.add_tri(p1, p0, p2, [(0, 0), (2 * hw / 3.0, 0), (hw / 3.0, (z_ridge - z_eave) / 3.0)], gable_mat)
            else:
                self.add_tri(p0, p1, p2, [(0, 0), (2 * hw / 3.0, 0), (hw / 3.0, (z_ridge - z_eave) / 3.0)], gable_mat)

        # Overhanging sloped roof decks (+n and -n slopes)
        slope = (z_ridge - z_eave) / max(hw, 0.5)
        ze_drop = z_eave - ov_eave * slope
        th = 0.16  # roof deck thickness
        hl_o = hl + ov_gable
        hw_o = hw + ov_eave
        slope_len = math.hypot(hw_o, z_ridge - ze_drop)

        for side in (1.0, -1.0):
            e0 = c - u * hl_o + n * (side * hw_o) + UP * ze_drop
            e1 = c + u * hl_o + n * (side * hw_o) + UP * ze_drop
            r0 = c - u * hl_o + UP * z_ridge
            r1 = c + u * hl_o + UP * z_ridge
            if side > 0:
                self.add_quad(e0 + UP * th, e1 + UP * th, r1 + UP * th, r0 + UP * th,
                              [(0, 0), (2 * hl_o / 2.6, 0), (2 * hl_o / 2.6, slope_len / 2.6), (0, slope_len / 2.6)], roof_mat)
                # Eave fascia board + soffit
                self.add_quad(e0, e1, e1 + UP * th, e0 + UP * th, [(0, 0), (2 * hl_o, 0), (2 * hl_o, 0.2), (0, 0.2)], fascia_mat)
                w0 = c - u * hl_o + n * (side * hw) + UP * ze_drop
                w1 = c + u * hl_o + n * (side * hw) + UP * ze_drop
                self.add_quad(w0, w1, e1, e0, [(0, 0), (2 * hl_o, 0), (2 * hl_o, 0.4), (0, 0.4)], fascia_mat)
            else:
                self.add_quad(e1 + UP * th, e0 + UP * th, r0 + UP * th, r1 + UP * th,
                              [(0, 0), (2 * hl_o / 2.6, 0), (2 * hl_o / 2.6, slope_len / 2.6), (0, slope_len / 2.6)], roof_mat)
                self.add_quad(e1, e0, e0 + UP * th, e1 + UP * th, [(0, 0), (2 * hl_o, 0), (2 * hl_o, 0.2), (0, 0.2)], fascia_mat)
                w0 = c - u * hl_o + n * (side * hw) + UP * ze_drop
                w1 = c + u * hl_o + n * (side * hw) + UP * ze_drop
                self.add_quad(e0, e1, w1, w0, [(0, 0), (2 * hl_o, 0), (2 * hl_o, 0.4), (0, 0.4)], fascia_mat)

        # Ridge cap beam (Firstziegel)
        self.add_obox(c, u, n, -hl_o - 0.04, hl_o + 0.04, -0.14, 0.14, z_ridge + th - 0.02, z_ridge + th + 0.14, fascia_mat, uv=1.5, skip_bottom=False)

        # 3D Half-round Roof Gutters (Regenrinne) & Corner Vertical Downspouts (Fallrohr)
        if add_gutters:
            for side in (1.0, -1.0):
                p0_g = c - u * (hl_o - 0.1) + n * (side * (hw_o + 0.04))
                p1_g = c + u * (hl_o - 0.1) + n * (side * (hw_o + 0.04))
                upk.add_gutter_and_downspout(
                    self.bm, self.uv,
                    (p0_g.x, p0_g.y), (p1_g.x, p1_g.y),
                    ze_drop + 0.04, z_ground, gutter_mat,
                    downspout_end=(1 if side > 0 else 0),
                )

        # Brick chimney with concrete coping cap & flashing
        if add_chimney and hl >= 4.0:
            rng = random.Random(seed + 71)
            ch_u = rng.uniform(-hl * 0.45, hl * 0.45)
            ch_n = rng.choice([-1.0, 1.0]) * hw * 0.24
            ch_c = c + u * ch_u + n * ch_n
            self.add_obox(ch_c, u, n, -0.42, 0.42, -0.34, 0.34, z_eave + 0.5, z_ridge + 1.05, chimney_mat, uv=1.4)
            self.add_obox(ch_c, u, n, -0.48, 0.48, -0.40, 0.40, z_ridge + 1.05, z_ridge + 1.15, fascia_mat, uv=1.0, skip_bottom=False)

    # ------------------------------------------------------------------
    # TRUE 3D RECESSED LOGGIA BALCONY (Lattemann orange loggia / Laptopklinik / 10F Tower!)
    # ------------------------------------------------------------------
    def add_balcony_unit(self, center, u, n, width, depth, height,
                         slab_mat, parapet_mat, back_mat, win_mat, frame_mat,
                         style="solid_parapet", rail_mat=None, projecting=False, cheek_mat=None):
        hw = width * 0.5
        cm = cheek_mat if cheek_mat is not None else slab_mat
        if projecting:
            # True cantilevered 3D projecting balcony stack (open side view or solid concrete end cheeks sticking out!)
            self.add_obox(center, u, n, -hw - 0.04, hw + 0.04, -0.05, depth + 0.06, -0.10, 0.12, slab_mat, uv=1.8, skip_bottom=False)
            # Low concrete side return parapets + front parapet so balcony reads as a crisp projecting 3D tray in silhouette!
            rm = rail_mat if rail_mat is not None else frame_mat
            self.add_obox(center, u, n, -hw - 0.02, -hw + 0.12, 0.0, depth + 0.04, 0.12, 1.06, cm, uv=1.8, skip_bottom=False)
            self.add_obox(center, u, n, hw - 0.12, hw + 0.02, 0.0, depth + 0.04, 0.12, 1.06, cm, uv=1.8, skip_bottom=False)
            self.add_obox(center, u, n, -hw - 0.02, hw + 0.02, depth - 0.12, depth + 0.04, 0.12, 1.06, parapet_mat, uv=2.0, skip_bottom=False)
            self.add_obox(center, u, n, -hw - 0.03, hw + 0.03, -0.02, depth + 0.05, 1.06, 1.12, rm, uv=1.0, skip_bottom=False)
            # Dark shadowed doorway/window on the building wall behind the projecting balcony
            self.add_obox(center, u, n, -hw * 0.88, hw * 0.88, -0.02, 0.04, 0.12, height - 0.04, back_mat, uv=2.0)
            self.add_deep_window(
                center + n * 0.04 + UP * (height * 0.50), u, n,
                min(width * 0.68, 2.20), min(height * 0.78, 2.05),
                win_mat, frame_mat, slab_mat, back_mat,
                variant="win_balcony", depth=0.10, add_sill=False, add_rollladen=False,
                rollladen_mat=frame_mat, mullions=1,
            )
            return

        # Recessed colored/shaded back wall slightly proud of main wall (+0.02m) + side cheek walls
        self.add_obox(center, u, n, -hw, hw, 0.0, 0.05, 0.0, height, back_mat, uv=2.2)
        self.add_obox(center, u, n, -hw, -hw + 0.16, 0.0, depth, 0.0, height, cm, uv=1.8, skip_bottom=False)
        self.add_obox(center, u, n, hw - 0.16, hw, 0.0, depth, 0.0, height, cm, uv=1.8, skip_bottom=False)
        # Floor slab with crisp drip edge + ceiling soffit slab
        self.add_obox(center, u, n, -hw - 0.04, hw + 0.04, 0.0, depth + 0.06, -0.08, 0.12, slab_mat, uv=1.8, skip_bottom=False)
        # Recessed French balcony door + window on the back wall
        self.add_deep_window(
            center + n * 0.05 + UP * (height * 0.50), u, n,
            min(width * 0.66, 2.10), min(height * 0.78, 2.05),
            win_mat, frame_mat, slab_mat, back_mat,
            variant="win_balcony", depth=0.10, add_sill=False, add_rollladen=True,
            rollladen_mat=frame_mat, mullions=1,
        )
        # Front parapet or timber/steel railing
        rm = rail_mat if rail_mat is not None else frame_mat
        if style == "solid_parapet":
            self.add_obox(center, u, n, -hw - 0.02, hw + 0.02, depth - 0.12, depth + 0.04, 0.12, 1.06, parapet_mat, uv=2.0, skip_bottom=False)
            # Metal coping rail on top of parapet
            self.add_obox(center, u, n, -hw - 0.03, hw + 0.03, depth - 0.13, depth + 0.05, 1.06, 1.12, rm, uv=1.0, skip_bottom=False)
        else:
            # Horizontal slatted wood / metal railing with end posts + balusters
            self.add_obox(center, u, n, -hw, hw, depth - 0.05, depth + 0.03, 1.02, 1.08, rm, uv=1.0, skip_bottom=False)
            for sz in (0.28, 0.52, 0.76):
                self.add_obox(center, u, n, -hw + 0.08, hw - 0.08, depth - 0.04, depth + 0.02, sz, sz + 0.16, parapet_mat, uv=1.4, skip_bottom=False)
            for sx in (-hw + 0.08, 0.0, hw - 0.08):
                self.add_obox(center + u * sx, u, n, -0.03, 0.03, depth - 0.05, depth + 0.03, 0.12, 1.06, rm, uv=1.0, skip_bottom=False)

    # ------------------------------------------------------------------
    # TRUE 3D GERMAN COMMERCIAL SHOPFRONT BAY
    # ------------------------------------------------------------------
    def add_shopfront_row(self, fc0, fu, fn, span, z_ground, h_gf,
                          plinth_mat, frame_mat, win_mat, sign_key, sign_mat, fascia_mat,
                          produce_poster=False):
        """Full ground-floor German shopfront with recessed glazing, black mullions, entry door & crisp fascia."""
        hs = span * 0.47
        # Dark stallriser plinth below glass
        self.add_obox(fc0, fu, fn, -hs, hs, 0.0, 0.14, z_ground - 0.15, z_ground + 0.36, plinth_mat, uv=1.8)
        # Upper sign fascia box + crisp sign plate
        z_f0 = z_ground + h_gf - 0.72
        z_f1 = z_ground + h_gf + 0.04
        self.add_obox(fc0, fu, fn, -hs - 0.08, hs + 0.08, 0.0, 0.24, z_f0, z_f1, fascia_mat, uv=1.8, skip_bottom=False)
        if sign_key:
            sw = min(span * 0.80, 9.5)
            self.add_sign_plate(fc0 + UP * (0.5 * (z_f0 + z_f1)), fu, fn, sw, (z_f1 - z_f0) * 0.88,
                                sign_key, sign_mat, back_mat=fascia_mat, depth=0.25)

        # Shopfront recessed glazing bays with crisp dark steel mullions
        n_bays = max(3, int(round((2 * hs) / 2.25)))
        bw = (2 * hs) / n_bays
        z_g0 = z_ground + 0.36
        z_g1 = z_f0 - 0.04
        for i in range(n_bays):
            bx = -hs + (i + 0.5) * bw
            # Flanking vertical mullions
            self.add_obox(fc0 + fu * (-hs + i * bw), fu, fn, -0.045, 0.045, 0.0, 0.14, z_ground, z_f0, frame_mat, uv=1.0)
            if produce_poster and (i % 2 == 1):
                self.add_sign_plate(fc0 + fu * bx + UP * (0.5 * (z_g0 + z_g1)), fu, fn, bw - 0.14, (z_g1 - z_g0) * 0.90,
                                    "nimet_produce", sign_mat, back_mat=frame_mat, depth=0.05)
            else:
                # Recessed warm reflective display glass (THA7WindowAtlasDE!)
                u0, v0, u1, v1 = twk.THA7_CELL_UVS["win_2pane_warm" if (i % 2 == 0) else "win_3pane_mirror"]
                p0 = fc0 + fu * (bx - bw * 0.46) + UP * z_g0 + fn * 0.03
                p1 = fc0 + fu * (bx + bw * 0.46) + UP * z_g0 + fn * 0.03
                p2 = fc0 + fu * (bx + bw * 0.46) + UP * z_g1 + fn * 0.03
                p3 = fc0 + fu * (bx - bw * 0.46) + UP * z_g1 + fn * 0.03
                self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_mat)
        self.add_obox(fc0 + fu * hs, fu, fn, -0.045, 0.045, 0.0, 0.14, z_ground, z_f0, frame_mat, uv=1.0)
        # Top transom & bottom kickplate
        self.add_obox(fc0, fu, fn, -hs, hs, 0.0, 0.14, z_g1, z_f0, frame_mat, uv=1.0, skip_bottom=False)

    # ------------------------------------------------------------------
    # GERMAN StVO SIGN POST WITH 3D REAR CLAMP BRACKETS
    # ------------------------------------------------------------------
    def add_stvo_sign_post(self, base_pos, yaw_deg, sign_items, pole_mat, stvo_mat, back_mat, h_pole=2.65, double_sided=False):
        """
        sign_items: list of (sign_key, width, height, z_offset_from_top) stacked down the pole!
        Includes concrete collar base, cylindrical galvanized pole, 3D rear clamp brackets & sign plates.
        """
        # Small concrete socket collar + deeply buried galvanized steel pole (Round 2 anti-levitation)
        self.add_cyl(base_pos - UP * 0.48, base_pos + UP * 0.06, 0.095, 0.085, 8, back_mat, cap_top=True)
        self.add_cyl(base_pos - UP * 0.46, base_pos + UP * h_pole, 0.042, 0.038, 8, pole_mat, cap_top=True)
        rad = math.radians(yaw_deg)
        u_s, n_s = wing_basis(rad)
        for sign_key, sw, sh, dz_top in sign_items:
            zc = h_pole - dz_top
            sc = base_pos + UP * zc + n_s * 0.045
            # 2 rear mounting clamp rings around pole
            for cz_off in (-sh * 0.28, sh * 0.28):
                self.add_obox(base_pos + UP * (zc + cz_off), u_s, n_s, -0.055, 0.055, -0.045, 0.055, -0.018, 0.018, back_mat, uv=0.5, skip_bottom=False)
            self.add_sign_plate(sc, u_s, n_s, sw, sh, sign_key, stvo_mat, back_mat=back_mat, depth=0.028, atlas="stvo")
            if double_sided:
                sc_b = base_pos + UP * zc - n_s * 0.045
                self.add_sign_plate(sc_b, -u_s, -n_s, sw, sh, sign_key, stvo_mat, back_mat=back_mat, depth=0.028, atlas="stvo")

    # ------------------------------------------------------------------
    # MODERN SLENDER GERMAN LED STREETLAMP (step_103_shot_1/2/3!)
    # ------------------------------------------------------------------
    def add_modern_streetlamp(self, base_pos, arm_yaw_deg, pole_mat, housing_mat, lens_mat, h_lamp=7.5, arm_len=0.72):
        # Tapered galvanized mast + base collar + angled slim arm + flat LED luminaire
        self.add_cyl(base_pos - UP * 0.48, base_pos + UP * 0.55, 0.095, 0.088, 8, pole_mat)
        self.add_cyl(base_pos + UP * 0.55, base_pos + UP * h_lamp, 0.082, 0.046, 8, pole_mat)
        rad = math.radians(arm_yaw_deg)
        arm = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
        u_a = Vector((-arm.y, arm.x, 0.0))
        p_top = base_pos + UP * (h_lamp - 0.04)
        p_tip = base_pos + arm * arm_len + UP * (h_lamp + 0.14)
        self.add_cyl(p_top, p_tip, 0.040, 0.032, 6, pole_mat)
        # Sleek anthracite LED luminaire head + underside frosted lens
        hc = p_tip + arm * 0.12
        self.add_obox(hc, u_a, arm, -0.14, 0.14, -0.26, 0.26, -0.045, 0.055, housing_mat, uv=1.0, skip_bottom=False)
        self.add_obox(hc, u_a, arm, -0.11, 0.11, -0.20, 0.20, -0.058, -0.042, lens_mat, uv=0.5, skip_bottom=False)

    # ------------------------------------------------------------------
    # SEGMENTED BEVELLED GRANITE CURBSTONES (~1.0m blocks with dark joints!)
    # ------------------------------------------------------------------
    def add_segmented_curb_run(self, pts_xy, z_fn, curb_mat, joint_mat,
                               width=0.22, h_above=0.14, seg_len=1.0,
                               gully_mat=None, gully_every=15):
        """
        Build individual ~1.0m bevelled granite curbstones along ordered polyline pts_xy
        (in Blender local XY), with subtle 1.8cm dark mortar joints and optional
        cast-iron storm drain grates (Gully) placed right along the curb face!
        All vertices lie strictly inside the non-asphalt side (inward along normal).
        """
        if len(pts_xy) < 2:
            return 0
        # Resample polyline cleanly to ~seg_len spacing
        acc_pts = [pts_xy[0]]
        carry = 0.0
        for i in range(len(pts_xy) - 1):
            p0 = pts_xy[i]
            p1 = pts_xy[i + 1]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy)
            if L < 1e-4:
                continue
            d = seg_len - carry
            while d <= L:
                t = d / L
                acc_pts.append((p0[0] + dx * t, p0[1] + dy * t))
                d += seg_len
            carry = L - (d - seg_len)
        if math.hypot(pts_xy[-1][0] - acc_pts[-1][0], pts_xy[-1][1] - acc_pts[-1][1]) > 0.25:
            acc_pts.append(pts_xy[-1])

        count = 0
        for i in range(len(acc_pts) - 1):
            p0, p1 = acc_pts[i], acc_pts[i + 1]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy)
            if L < 0.22:
                continue
            ux, uy = dx / L, dy / L
            # Left normal (inward away from road when polyline runs CCW around road / CW around island)
            nx, ny = -uy, ux
            u_v = Vector((ux, uy, 0.0))
            n_v = Vector((nx, ny, 0.0))
            mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            z0 = z_fn(mx, my)
            mc = Vector((mx, my, 0.0))

            # True 45-degree bevelled granite curbstone (3 sleek visible quads: front face, 45-deg chamfer, top!)
            # Saves 3.3x vertices over stacked boxes while looking sharper and cleaner!
            hl_s = max(0.08, L * 0.5 - 0.012)
            def qpt(du, dn, dz):
                return mc + u_v * du + n_v * dn + UP * dz
            # Outward road-facing vertical face (n=0, z0-0.08 -> z0+h_above-0.035)
            # Check normal: u_v x UP = (uy, -ux, 0) = -n_v! So (-hl -> +hl, bot -> top) faces -n_v (toward road!)
            self.add_quad(
                qpt(-hl_s, 0.0, z0 - 0.45), qpt(hl_s, 0.0, z0 - 0.45),
                qpt(hl_s, 0.0, z0 + h_above - 0.035), qpt(-hl_s, 0.0, z0 + h_above - 0.035),
                [(0, 0), (L, 0), (L, 0.22), (0, 0.22)], curb_mat,
            )
            # 45-deg bevel chamfer (n=0..0.038, z_mid..z_top)
            self.add_quad(
                qpt(-hl_s, 0.0, z0 + h_above - 0.035), qpt(hl_s, 0.0, z0 + h_above - 0.035),
                qpt(hl_s, 0.038, z0 + h_above), qpt(-hl_s, 0.038, z0 + h_above),
                [(0, 0.22), (L, 0.22), (L, 0.30), (0, 0.30)], curb_mat,
            )
            # Top flat granite stone face (n=0.038..width, z_top)
            self.add_quad(
                qpt(-hl_s, 0.038, z0 + h_above), qpt(hl_s, 0.038, z0 + h_above),
                qpt(hl_s, width, z0 + h_above), qpt(-hl_s, width, z0 + h_above),
                [(0, 0.30), (L, 0.30), (L, 0.55), (0, 0.55)], curb_mat,
            )
            # Dark mortar joint seam (2 slim quads between adjacent curbstones!)
            jg0, jg1 = hl_s, L * 0.5 + 0.012
            self.add_quad(
                qpt(jg0, 0.008, z0 - 0.30), qpt(jg1, 0.008, z0 - 0.30),
                qpt(jg1, 0.008, z0 + h_above - 0.025), qpt(jg0, 0.008, z0 + h_above - 0.025),
                [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)], joint_mat,
            )
            self.add_quad(
                qpt(jg0, 0.025, z0 + h_above - 0.008), qpt(jg1, 0.025, z0 + h_above - 0.008),
                qpt(jg1, width, z0 + h_above - 0.008), qpt(jg0, width, z0 + h_above - 0.008),
                [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)], joint_mat,
            )

            # Periodic cast-iron German Gully storm drain grate right on curb inner/gutter lip
            if gully_mat is not None and gully_every > 0 and (count % gully_every == gully_every // 2):
                # Place grate flush just inside the curb edge (strictly off asphalt!)
                gc = mc + n_v * (width + 0.18) + UP * (z0 + 0.008)
                self.add_quad(
                    gc - u_v * 0.24 - n_v * 0.18,
                    gc + u_v * 0.24 - n_v * 0.18,
                    gc + u_v * 0.24 + n_v * 0.18,
                    gc - u_v * 0.24 + n_v * 0.18,
                    [(0, 0), (1, 0), (1, 1), (0, 1)],
                    gully_mat,
                )
            count += 1
        return count

    def to_object(self, name, mats):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def export_uf1_glb(name, builder, mats, export_dir, final_glb, max_mb=3.45, extra_stats=None):
    import baunatal_core_fsb_utils as fsu
    import redzone_common as rc

    os.makedirs(export_dir, exist_ok=True)
    obj = builder.to_object(name, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    blend_path = os.path.join(export_dir, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(export_dir, f"{name}_raw.glb")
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

    for jq, max_op in ((82, 1024), (76, 1024), (74, 768), (70, 768), (66, 640), (62, 512), (56, 512), (50, 448)):
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, final_glb, max_mb=max_mb, max_opaque_side=max_op, max_alpha_side=1024, jpeg_quality=jq,
            )
            break
        except AssertionError:
            if jq == 50:
                raise
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=max_mb)
    print(f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB (raw {orig_sz / 1048576:.2f} MiB), ok={ok}, errors={rep['errors']}")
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
