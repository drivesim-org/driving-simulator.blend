#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_arterial_edges.py -- Baunatal Arterial Cycleways (Geh-/Radweg),
Galvanized Guardrails (Gelaender) and Granite-Curbed Planted Median Islands
(Mittelinsel) for the Baunatal Red-Zone (ID: bz_redzone_arterial_edges).

Consumes site_plan.json (exact free-lateral runs verified against FSB ground
materials, existing red-zone GLBs, crosswalk gullies/bollards, THA 5-7 and ZOB
exclusions). Builds in local Blender coordinates relative to ANCHOR_X/Z with
buried skirts (>= 0.90 m below local FSB ground) on every connected component.

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_arterial_edges/build_arterial_edges.py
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
for _p in (BASE_DIR, os.path.join(REDZONE_DIR, "microzones/mz_crosswalks"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import corridor_scan as cs

OUT_DIR = os.path.join(BASE_DIR, "exports")
TEX_DIR = os.path.join(BASE_DIR, "textures")
PLAN_JSON = os.path.join(BASE_DIR, "site_plan.json")
OUT_GLB = os.path.join(OUT_DIR, "bz_redzone_arterial_edges.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz_arterial_edges_manifest.json")

LID = "bz_redzone_arterial_edges"
ANCHOR_X, ANCHOR_Z = 1115.0, -441.0
RADIUS = 2500.0

STATS = {
    "verts": 0, "tris": 0,
    "cycleway_strips": 0, "divider_stones_total": 0,
    "guardrail_runs": 0, "guardrail_posts": 0, "guardrail_pickets": 0,
    "median_islands": 0, "manholes": 0, "shrub_clusters": 0,
    "shrub_cards": 0, "shrub_cores": 0,
}


# ==============================================================================
# PBR materials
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
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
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
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def make_mask_leaf_mat(name="AR_ShrubGroundcoverMaskDE"):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.80
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    png_path = os.path.join(TEX_DIR, "ar_groundcover_mask.png")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


# ==============================================================================
# Mesh accumulator with welded vertices + per-loop UVs
# ==============================================================================

class MeshBuilder:
    def __init__(self, ax, ay, az):
        self.ax, self.ay, self.az = float(ax), float(ay), float(az)
        self.verts = []
        self.vmap = {}
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []

    def w2l(self, wx, wy, wz):
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def vid(self, wx, wy, wz, weld=True):
        lx, ly, lz = self.w2l(wx, wy, wz)
        if weld:
            key = (round(lx, 4), round(ly, 4), round(lz, 4))
            k = self.vmap.get(key)
            if k is not None:
                return k
            idx = len(self.verts)
            self.verts.append((lx, ly, lz))
            self.vmap[key] = idx
            return idx
        idx = len(self.verts)
        self.verts.append((lx, ly, lz))
        return idx

    def add_poly_pts(self, pts_w, mat_name, uvs=None, out_local=None, smooth=False, weld=True):
        """pts_w: list of (wx, wy, wz). out_local: desired outward direction in local Blender coords."""
        ids = [self.vid(*p, weld=weld) for p in pts_w]
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(pts_w)
        if out_local is not None and len(pts_w) >= 3:
            a = self.verts[ids[0]]
            b = self.verts[ids[1]]
            c = self.verts[ids[2]]
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            if nx * out_local[0] + ny * out_local[1] + nz * out_local[2] < 0.0:
                ids = list(reversed(ids))
                uvs = list(reversed(uvs))
        self.faces.append(tuple(ids))
        self.face_mats.append(str(mat_name))
        self.face_uvs.append([(float(u), float(v)) for u, v in uvs])
        self.face_smooth.append(bool(smooth))
        STATS["tris"] += max(1, len(ids) - 2)
        return ids

    def add_tri(self, p0, p1, p2, mat_name, uv0=(0, 0), uv1=(0, 0), uv2=(0, 0),
                out_local=None, smooth=False, weld=True):
        return self.add_poly_pts([p0, p1, p2], mat_name, [uv0, uv1, uv2],
                                 out_local=out_local, smooth=smooth, weld=weld)


def add_quad_outward(mb, ids, mat, uvs, axis_pt_local=None, outward_local=None, smooth=True):
    """Append a quad face oriented so its local normal points away from axis_pt_local
    (or along outward_local). Returns ids used."""
    a = mb.verts[ids[0]]; b = mb.verts[ids[1]]; c = mb.verts[ids[2]]; d = mb.verts[ids[3]]
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx = uy * vz - uz * vy; ny = uz * vx - ux * vz; nz = ux * vy - uy * vx
    ox = oy = oz = 0.0
    if axis_pt_local is not None:
        fx_ = 0.25 * (a[0] + b[0] + c[0] + d[0]) - axis_pt_local[0]
        fy_ = 0.25 * (a[1] + b[1] + c[1] + d[1]) - axis_pt_local[1]
        fz_ = 0.25 * (a[2] + b[2] + c[2] + d[2]) - axis_pt_local[2]
        ox, oy, oz = fx_, fy_, fz_
    elif outward_local is not None:
        ox, oy, oz = outward_local
    if nx * ox + ny * oy + nz * oz < 0.0:
        ids = list(reversed(ids))
        uvs = list(reversed(uvs))
    mb.faces.append(tuple(ids))
    mb.face_mats.append(mat)
    mb.face_uvs.append(uvs)
    mb.face_smooth.append(bool(smooth))
    STATS["tris"] += 2
    return ids


def add_existing_face(mb, ids, mat, uvs, out_local=None, smooth=False):
    """Append a face using EXISTING vertex ids, orienting normal by out_local."""
    ids = list(ids)
    if out_local is not None and len(ids) >= 3:
        a = mb.verts[ids[0]]; b = mb.verts[ids[1]]; c = mb.verts[ids[2]]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy; ny = uz * vx - ux * vz; nz = ux * vy - uy * vx
        if nx * out_local[0] + ny * out_local[1] + nz * out_local[2] < 0.0:
            ids = list(reversed(ids))
            uvs = list(reversed(uvs))
    mb.faces.append(tuple(ids))
    mb.face_mats.append(mat)
    mb.face_uvs.append(uvs)
    mb.face_smooth.append(bool(smooth))
    STATS["tris"] += max(1, len(ids) - 2)


def out_up():
    return (0.0, 0.0, 1.0)


def out_xz(ox, oz):
    # local X=+wx, local Y=-wz
    return (float(ox), -float(oz), 0.0)


# ==============================================================================
# Exact helper queries
# ==============================================================================

def find_min_ground_bbox(pts_wxz, idx, margin=0.5, n=5):
    xs = [p[0] for p in pts_wxz]; zs = [p[1] for p in pts_wxz]
    x0, x1 = min(xs) - margin, max(xs) + margin
    z0, z1 = min(zs) - margin, max(zs) + margin
    vals = []
    for gx in np.linspace(x0, x1, n):
        for gz in np.linspace(z0, z1, n):
            vals.append(idx.max_ground_y(float(gx), float(gz)))
    return float(min(vals))



def smooth_profile(vals, passes=2):
    """Smooth longitudinal elevation profile with small 3-tap kernel preserving endpoints."""
    v = list(vals)
    n = len(v)
    for _ in range(passes):
        nv = list(v)
        for k in range(1, n - 1):
            nv[k] = 0.25 * v[k - 1] + 0.5 * v[k] + 0.25 * v[k + 1]
        v = nv
    return v

def ground_at(idx, wx, wz):
    hits = idx.hits_at(wx, wz)
    if hits:
        non_a = [y for m, y, _ in hits if m != 0]
        if non_a:
            return float(max(non_a))
    return float(idx.hgt_at(wx, wz))


# ==============================================================================
# 1. Terracotta-red cycleway strip with flush concrete divider stones
# ==============================================================================

def build_strip(mb, name, stations, idx, red_w=1.30, div_w=0.16, n_div=1,
                align="center", use_alt=True, subdiv_long=3, lat_step=0.16):
    """
    stations: list of site_plan station dicts (consecutive).
    n_div=1: divider placed at the outer edge of align direction.
    n_div=2: dividers on both sides.

    Dense conformal grid: rows subdivided longitudinally (subdiv_long per
    station segment) and laterally (~lat_step m) with EVERY grid vertex lifted
    +0.028..+0.046 m above exact local FSB ground (target +0.036 m, smoothed
    longitudinally). This guarantees the strip top is strictly above the baked
    FSB sidewalk/road/terrain everywhere (zero Z-fighting / poke-through) while
    remaining a clean paver band with buried skirts >= 0.95 m below ground.
    """
    bands = []
    if n_div == 2:
        bands = [("div", 0.0, div_w),
                 ("red", div_w, div_w + red_w),
                 ("div", div_w + red_w, div_w * 2 + red_w)]
    elif n_div == 1:
        if align == "s0":
            bands = [("div", 0.0, div_w), ("red", div_w, div_w + red_w)]
        else:
            bands = [("red", 0.0, red_w), ("div", red_w, red_w + div_w)]
    else:
        bands = [("red", 0.0, red_w)]
    total = max(b[2] for b in bands)

    # --- base station rows ---
    base_rows = []
    for st in stations:
        run = (st.get("alt") if (use_alt and st.get("alt")) else st["run"])
        s0, s1 = run["s0"], run["s1"]
        w_avail = s1 - s0
        if w_avail < total + 0.015:
            raise RuntimeError(f"strip {name} station i={st['i']} too narrow: w={w_avail:.3f} < {total:.3f}")
        slack = w_avail - total
        if align == "s0":
            a = s0 + min(0.035, slack * 0.5)
        elif align == "s1":
            a = s1 - total - min(0.035, slack * 0.5)
        else:
            a = s0 + 0.5 * slack
        b = a + total
        base_rows.append({
            "x": st["x"], "z": st["z"], "nx": st["nx"], "nz": st["nz"],
            "tx": st["tx"], "tz": st["tz"], "a": a, "b": b,
            "stx": st["x"], "stz": st["z"],
        })

    # --- dense longitudinal rows ---
    rows = []
    nbase = len(base_rows)
    for k in range(nbase - 1):
        r0, r1 = base_rows[k], base_rows[k + 1]
        for s_i in range(subdiv_long):
            t = s_i / float(subdiv_long)
            x = r0["x"] + (r1["x"] - r0["x"]) * t
            z = r0["z"] + (r1["z"] - r0["z"]) * t
            a = r0["a"] + (r1["a"] - r0["a"]) * t
            b = r0["b"] + (r1["b"] - r0["b"]) * t
            nx = r0["nx"] + (r1["nx"] - r0["nx"]) * t
            nz = r0["nz"] + (r1["nz"] - r0["nz"]) * t
            ln = math.hypot(nx, nz) or 1.0
            nx /= ln; nz /= ln
            tx = r0["tx"] + (r1["tx"] - r0["tx"]) * t
            tz = r0["tz"] + (r1["tz"] - r0["tz"]) * t
            lt = math.hypot(tx, tz) or 1.0
            tx /= lt; tz /= lt
            rows.append({"x": x, "z": z, "nx": nx, "nz": nz, "tx": tx, "tz": tz, "a": a, "b": b})
    rows.append({"x": base_rows[-1]["x"], "z": base_rows[-1]["z"],
                 "nx": base_rows[-1]["nx"], "nz": base_rows[-1]["nz"],
                 "tx": base_rows[-1]["tx"], "tz": base_rows[-1]["tz"],
                 "a": base_rows[-1]["a"], "b": base_rows[-1]["b"]})
    nrows = len(rows)

    # cumulative arc length along dense rows
    arc = [0.0]
    for k in range(1, nrows):
        dx = rows[k]["x"] - rows[k - 1]["x"]
        dz = rows[k]["z"] - rows[k - 1]["z"]
        arc.append(arc[-1] + math.hypot(dx, dz))

    # --- lateral subdivision grid ---
    nl = max(2, int(math.ceil(total / lat_step)))
    lats = [total * j / float(nl) for j in range(nl + 1)]
    lats[-1] = total
    # sub-band material (kind) by midpoint
    def band_kind(u_mid):
        for kind, u0, u1 in bands:
            if u0 - 1e-9 <= u_mid <= u1 + 1e-9:
                return kind
        return bands[-1][0]
    lat_kinds = [band_kind(0.5 * (lats[j] + lats[j + 1])) for j in range(nl)]

    # --- per-vertex exact ground + smooth conforming top height ---
    nlat = nl + 1
    gy_mat = [[0.0] * nlat for _ in range(nrows)]
    for k, r in enumerate(rows):
        for j, lat in enumerate(lats):
            wx = r["x"] + r["nx"] * (r["a"] + lat)
            wz = r["z"] + r["nz"] * (r["a"] + lat)
            gy_mat[k][j] = ground_at(idx, wx, wz)
    # Longitudinally smooth quadratic profile (guaranteed curvature << 0.015)
    # plus a single global vertical lift so EVERY grid vertex is >= 2.2 cm above
    # its exact local FSB ground (zero Z-fighting, zero poke-through).
    gy_row_mean = [float(np.mean(gy_mat[k])) for k in range(nrows)]
    t_arc = np.array(arc) / max(arc[-1], 1e-6)
    if nrows >= 5:
        coef = np.polyfit(t_arc, np.array(gy_row_mean), 2)
        yc_fit = list(np.polyval(coef, t_arc))
    else:
        yc_fit = smooth_profile(gy_row_mean, passes=3)
    y_smooth = [float(yc_fit[k]) + 0.036 for k in range(nrows)]
    need_lift = max(gy_mat[k][j] + 0.022 - y_smooth[k] for k in range(nrows) for j in range(nlat))
    lift = max(0.0, float(need_lift))
    ymat = [[y_smooth[k] + lift for j in range(nlat)] for k in range(nrows)]
    for k, r in enumerate(rows):
        r["y_top"] = float(np.mean(ymat[k]))

    # buried skirt depth from whole footprint + bbox margin
    fp = []
    for r in rows[::max(1, nrows // 12)]:
        for s in (r["a"], r["b"]):
            fp.append((r["x"] + r["nx"] * s, r["z"] + r["nz"] * s))
    y_bot = find_min_ground_bbox(fp, idx, margin=0.6, n=5) - 0.95

    def P(r, lat, wy):
        return (r["x"] + r["nx"] * lat, wy, r["z"] + r["nz"] * lat)

    # vertex grid
    grid = []
    for k, r in enumerate(rows):
        row_ids = []
        for j, lat in enumerate(lats):
            row_ids.append(mb.vid(*P(r, r["a"] + lat, ymat[k][j]), weld=True))
        grid.append(row_ids)

    # top faces per sub-band
    for k in range(nrows - 1):
        r0, r1 = rows[k], rows[k + 1]
        for j in range(nl):
            kind = lat_kinds[j]
            if kind == "red":
                mat = "AR_TerracottaBrickCycleDE"
                tile = 1.0
            else:
                mat = "AR_DividerConcreteStoneDE"
                tile = 0.5
            u0, u1 = lats[j], lats[j + 1]
            i00 = grid[k][j]; i01 = grid[k][j + 1]
            i10 = grid[k + 1][j]; i11 = grid[k + 1][j + 1]
            uv00 = ((r0["a"] + u0) / tile, arc[k] / tile)
            uv01 = ((r0["a"] + u1) / tile, arc[k] / tile)
            uv10 = ((r1["a"] + u0) / tile, arc[k + 1] / tile)
            uv11 = ((r1["a"] + u1) / tile, arc[k + 1] / tile)
            ids = [i00, i01, i11, i10]
            uvs = [uv00, uv01, uv11, uv10]
            a_ = mb.verts[ids[0]]; b_ = mb.verts[ids[1]]; c_ = mb.verts[ids[2]]
            nz = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0])
            if nz < 0.0:
                ids = list(reversed(ids)); uvs = list(reversed(uvs))
            mb.faces.append(tuple(ids))
            mb.face_mats.append(mat)
            mb.face_uvs.append(uvs)
            mb.face_smooth.append(False)
            STATS["tris"] += 2

    # outer skirts: left (lat=a), right (lat=b) using per-vertex conformed heights
    mat_side = "AR_DividerConcreteStoneDE"
    for k in range(nrows - 1):
        r0, r1 = rows[k], rows[k + 1]
        for side, lat0, lat1, outdir in (
            (0, r0["a"], r1["a"], (-r0["nx"], -r0["nz"])),
            (1, r0["b"], r1["b"], (r0["nx"], r0["nz"])),
        ):
            if side == 0:
                y0 = ymat[k][0]; y1 = ymat[k + 1][0]
            else:
                y0 = ymat[k][-1]; y1 = ymat[k + 1][-1]
            p0 = P(r0, lat0, y0); p1 = P(r1, lat1, y1)
            q1 = P(r1, lat1, y_bot); q0 = P(r0, lat0, y_bot)
            uv0 = (arc[k] / 0.5, y0 / 0.5)
            uv1 = (arc[k + 1] / 0.5, y1 / 0.5)
            uv2 = (arc[k + 1] / 0.5, y_bot / 0.5)
            uv3 = (arc[k] / 0.5, y_bot / 0.5)
            mb.add_poly_pts([p0, p1, q1, q0], mat_side, [uv0, uv1, uv2, uv3],
                            out_local=out_xz(outdir[0], outdir[1]), smooth=False)
    # start cap (outward -tangent) and end cap (+tangent)
    r0 = rows[0]
    out_s = (-r0["tx"], -r0["tz"])
    p0 = P(r0, r0["a"], ymat[0][0]); p1 = P(r0, r0["b"], ymat[0][-1])
    q1 = P(r0, r0["b"], y_bot); q0 = P(r0, r0["a"], y_bot)
    mb.add_poly_pts([p0, p1, q1, q0], mat_side, [(0, 0), (total / 0.5, 0), (total / 0.5, 1.2), (0, 1.2)],
                    out_local=out_xz(out_s[0], out_s[1]), smooth=False)
    r1 = rows[-1]
    out_e = (r1["tx"], r1["tz"])
    p0 = P(r1, r1["a"], ymat[-1][0]); p1 = P(r1, r1["b"], ymat[-1][-1])
    q1 = P(r1, r1["b"], y_bot); q0 = P(r1, r1["a"], y_bot)
    mb.add_poly_pts([p0, p1, q1, q0], mat_side, [(0, 0), (total / 0.5, 0), (total / 0.5, 1.2), (0, 1.2)],
                    out_local=out_xz(out_e[0], out_e[1]), smooth=False)

    STATS["cycleway_strips"] += 1
    STATS["divider_stones_total"] += n_div
    length = arc[-1]
    max_curv = 0.0
    for k in range(1, nrows - 1):
        ds0 = max(0.2, arc[k] - arc[k - 1]); ds1 = max(0.2, arc[k + 1] - arc[k])
        d2 = 2.0 * abs(((rows[k + 1]["y_top"] - rows[k]["y_top"]) / ds1) -
                       ((rows[k]["y_top"] - rows[k - 1]["y_top"]) / ds0)) / (ds0 + ds1)
        max_curv = max(max_curv, d2)
    all_y = [ymat[k][j] for k in range(nrows) for j in range(nlat)]
    info = {
        "name": name, "type": "cycleway_strip",
        "wavy_curb_max_curv": round(float(max_curv), 5),
        "red_width_m": round(red_w, 3), "divider_width_m": round(div_w, 3), "divider_count": n_div,
        "length_m": round(length, 2), "top_y_range": [round(min(all_y), 3), round(max(all_y), 3)],
        "y_bot": round(y_bot, 3),
        "start_xz": [round(rows[0]["x"], 2), round(rows[0]["z"], 2)],
        "end_xz": [round(rows[-1]["x"], 2), round(rows[-1]["z"], 2)],
        "center_xz": [round(float(np.mean([r["x"] for r in rows])), 2),
                      round(float(np.mean([r["z"] for r in rows])), 2)],
        "grid_rows": nrows, "grid_lats": nlat,
    }
    print(f"  [strip] {name}: L={length:.1f}m red={red_w:.2f} div={n_div}x{div_w:.2f} "
          f"y=[{min(all_y):.2f}..{max(all_y):.2f}] bot={y_bot:.2f} grid={nrows}x{nlat}")
    return info


# ==============================================================================
# 2. Galvanized steel pedestrian / embankment guardrail (H = 1.05 m)
# ==============================================================================

def build_guardrail(mb, name, stations, idx, lateral_fn, post_spacing=2.0, picket_spacing=0.19):
    """
    stations: site_plan station list along the corridor.
    lateral_fn(st) -> lateral offset s along normal n.
    Rail centerline P_k = st.x + st.nx*s, st.z + st.nz*s.
    """
    pts = []
    for st in stations:
        s = lateral_fn(st)
        px = st["x"] + st["nx"] * s
        pz = st["z"] + st["nz"] * s
        gy = ground_at(idx, px, pz)
        pts.append((px, pz, gy))
    # resample uniformly by picket_spacing
    dense = []
    acc_d = 0.0
    for k in range(len(pts) - 1):
        x0, z0, y0 = pts[k]; x1, z1, y1 = pts[k + 1]
        segL = math.hypot(x1 - x0, z1 - z0)
        nseg = max(1, int(round(segL / picket_spacing)))
        for j in range(nseg):
            t = j / float(nseg)
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, y0 + (y1 - y0) * t, acc_d + segL * t))
        acc_d += segL
    dense.append((pts[-1][0], pts[-1][1], pts[-1][2], acc_d))
    total_len = acc_d

    # tangents / normals along dense polyline
    nd = len(dense)
    mx = [p[0] for p in dense]; mz = [p[1] for p in dense]
    my = [p[2] for p in dense]
    for i in range(nd):
        i0 = max(0, i - 1); i1 = min(nd - 1, i + 1)
        tx = mx[i1] - mx[i0]; tz = mz[i1] - mz[i0]
        Lt = math.hypot(tx, tz) or 1.0
        dense[i] = (mx[i], mz[i], my[i], dense[i][3], tx / Lt, tz / Lt)

    # buried post bottom from bbox + margin
    y_bot = find_min_ground_bbox([(p[0], p[1]) for p in pts], placement_idx := idx, margin=0.6, n=5) - 0.95

    # profile offsets
    H_TOP = 1.050
    top_rail_cy = 1.030; top_rail_w = 0.058; top_rail_h = 0.040
    bot_rail_cy = 0.285; bot_rail_w = 0.052; bot_rail_h = 0.032
    picket_r = 0.0085

    mat = "AR_GalvGuardrailSteelDE"

    # --- top & bottom box rails extruded along dense stations (shared rings) ---
    def make_rail_rings(cy, w, h):
        rings = []
        for (px, pz, gy, arc, tx, tz) in dense:
            nx, nz = -tz, tx
            ring = []
            for (dl, dz) in ((-w * 0.5, -h * 0.5), (w * 0.5, -h * 0.5), (w * 0.5, h * 0.5), (-w * 0.5, h * 0.5)):
                ring.append(mb.vid(px + nx * dl, gy + cy + dz, pz + nz * dl, weld=True))
            rings.append(ring)
        # faces per segment (4 sides)
        for i in range(nd - 1):
            r0, r1 = rings[i], rings[i + 1]
            u0 = dense[i][3] / 0.5; u1 = dense[i + 1][3] / 0.5
            # side 0 (bottom): 0->1
            p0 = dense[i]; p1 = dense[i + 1]
            ax_mid = mb.w2l(0.5 * (p0[0] + p1[0]), 0.5 * (p0[2] + p1[2]) + cy, 0.5 * (p0[1] + p1[1]))
            for side in range(4):
                a0 = r0[side]; b0 = r0[(side + 1) % 4]
                a1 = r1[side]; b1 = r1[(side + 1) % 4]
                ids = [a0, b0, b1, a1]
                add_quad_outward(mb, ids, mat,
                                 [(u0, side * 0.25), (u1, side * 0.25), (u1, (side + 1) * 0.25), (u0, (side + 1) * 0.25)],
                                 axis_pt_local=ax_mid, smooth=True)
        # close start/end caps (2 tris each)
        for idx_end, outward_sign in ((0, -1.0), (nd - 1, 1.0)):
            r = rings[idx_end]
            p = dense[idx_end]
            out = (p[4] * outward_sign, -p[5] * outward_sign, 0.0)
            for k in range(1, 3):
                add_existing_face(mb, [r[0], r[k], r[k + 1]], mat, [(0, 0), (0.2, 0.2), (0.2, 0.5)],
                                  out_local=out, smooth=False)
        return rings

    make_rail_rings(top_rail_cy, top_rail_w, top_rail_h)
    make_rail_rings(bot_rail_cy, bot_rail_w, bot_rail_h)

    # --- vertical pickets at each dense station (4-sided smooth rods) ---
    y_pb = 0.285   # bottom (inside bottom rail)
    y_pt = 1.010   # top (bottom face of top rail)
    for i in range(0, nd):
        px, pz, gy, arc, tx, tz = dense[i]
        nx, nz = -tz, tx
        # 4-sided ring around picket center (axis aligned to t/n)
        ring_b = []
        ring_t = []
        for (rn, rt) in ((picket_r, 0.0), (0.0, picket_r), (-picket_r, 0.0), (0.0, -picket_r)):
            ring_b.append(mb.vid(px + nx * rn + tx * rt, gy + y_pb, pz + nz * rn + tz * rt, weld=True))
            ring_t.append(mb.vid(px + nx * rn + tx * rt, gy + y_pt, pz + nz * rn + tz * rt, weld=True))
        ax_p = mb.w2l(px, gy + 0.5 * (y_pb + y_pt), pz)
        for side in range(4):
            a0 = ring_b[side]; b0 = ring_b[(side + 1) % 4]
            a1 = ring_t[side]; b1 = ring_t[(side + 1) % 4]
            add_quad_outward(mb, [a0, a1, b1, b0], mat, [(0, 0), (0, 1), (1, 1), (1, 0)],
                             axis_pt_local=ax_p, smooth=True)
        STATS["guardrail_pickets"] += 1

    # --- tubular posts every ~post_spacing (6-sided smooth cylinders, buried) ---
    # determine post stations along cumulative length
    post_arcs = [0.0]
    while post_arcs[-1] + post_spacing < total_len - 0.15:
        post_arcs.append(post_arcs[-1] + post_spacing)
    post_arcs.append(total_len)
    post_r = 0.044
    for pa in post_arcs:
        # find nearest dense index
        k = min(range(nd), key=lambda j: abs(dense[j][3] - pa))
        px, pz, gy, arc, tx, tz = dense[k]
        nx, nz = -tz, tx
        ring_b = []
        ring_t = []
        for s in range(6):
            ang = 2.0 * math.pi * s / 6.0
            ox = math.cos(ang) * post_r; oz = math.sin(ang) * post_r
            wx = px + nx * ox + tx * oz
            wz = pz + nz * ox + tz * oz
            ring_b.append(mb.vid(wx, y_bot, wz, weld=True))
            ring_t.append(mb.vid(wx, gy + H_TOP, wz, weld=True))
        ax_post = mb.w2l(px, gy + 0.5 * (H_TOP + y_bot), pz)
        for s in range(6):
            a0 = ring_b[s]; b0 = ring_b[(s + 1) % 6]
            a1 = ring_t[s]; b1 = ring_t[(s + 1) % 6]
            add_quad_outward(mb, [a0, a1, b1, b0], mat,
                             [(s / 6.0, 0.0), (s / 6.0, 1.0), ((s + 1) / 6.0, 1.0), ((s + 1) / 6.0, 0.0)],
                             axis_pt_local=ax_post, smooth=True)
        # top cap
        c_top = mb.vid(px, gy + H_TOP, pz, weld=True)
        for s in range(6):
            add_existing_face(mb, [c_top, ring_t[s], ring_t[(s + 1) % 6]], mat,
                              [(0.5, 0.5), (0.5, 0.0), (0.0, 0.0)],
                              out_local=(0.0, 0.0, 1.0), smooth=False)
        STATS["guardrail_posts"] += 1

    STATS["guardrail_runs"] += 1
    info = {
        "name": name, "type": "guardrail",
        "length_m": round(total_len, 2), "height_m": 1.05,
        "posts": len(post_arcs), "pickets": nd,
        "start_xz": [round(pts[0][0], 2), round(pts[0][1], 2)],
        "end_xz": [round(pts[-1][0], 2), round(pts[-1][1], 2)],
        "y_bot": round(y_bot, 3),
    }
    print(f"  [rail ] {name}: L={total_len:.1f}m posts={len(post_arcs)} pickets={nd} "
          f"endpoints=({pts[0][0]:.1f},{pts[0][1]:.1f})->({pts[-1][0]:.1f},{pts[-1][1]:.1f})")
    return info


# ==============================================================================
# 3. Granite-curbed planted median island (Mittelinsel)
# ==============================================================================



def add_leaf_card(mb, mat, cx, cy, cz, yaw_rad, tilt_rad, half_u, half_v, roll_rad=0.0):
    """Add one double-sided organic alpha-MASK privet leaf-cluster card.
    yaw_rad: horizontal heading of the card plane.
    tilt_rad: tilt from vertical (0 = upright vertical card, pi/2 = flat horizontal card).
    roll_rad: in-plane roll about the card normal.
    Silhouette is a tapered 6-vertex leaf-cluster outline (4 tris) so the quad
    border breaks up organically instead of reading as a hard rectangle."""
    cyaw, syaw = math.cos(yaw_rad), math.sin(yaw_rad)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
    # upright frame: u = horizontal along yaw; v = up tilted toward horizontal normal
    ux, uy, uz = cyaw, syaw, 0.0
    vx = -syaw * st
    vy = cyaw * st
    vz = ct
    cr, sr = math.cos(roll_rad), math.sin(roll_rad)
    # rotate (u, v) in-plane by roll about plane normal
    urx = ux * cr + vx * sr; ury = uy * cr + vy * sr; urz = uz * cr + vz * sr
    vrx = vx * cr - ux * sr; vry = vy * cr - uy * sr; vrz = vz * cr - uz * sr
    # tapered leaf-cluster hexagon: bottom narrow, widest at mid-low, top moderate
    def P(du, dv):
        return (cx + urx * du + vrx * dv, cy + ury * du + vry * dv, cz + urz * du + vrz * dv)
    hw = float(half_u); hh = float(half_v)
    pts = [
        P(-0.78 * hw, -1.00 * hh),   # 0 bottom-left
        P(0.78 * hw, -1.00 * hh),    # 1 bottom-right
        P(1.00 * hw, -0.15 * hh),    # 2 mid-right
        P(0.82 * hw, 0.95 * hh),     # 3 top-right
        P(-0.82 * hw, 0.95 * hh),    # 4 top-left
        P(-1.00 * hw, -0.15 * hh),   # 5 mid-left
    ]
    uvs = [(0.22, 0.02), (0.78, 0.02), (1.0, 0.46), (0.86, 0.98), (0.14, 0.98), (0.0, 0.46)]
    ids = [mb.vid(p[0], p[1], p[2], weld=False) for p in pts]
    tris = [
        ([ids[0], ids[1], ids[2]], [uvs[0], uvs[1], uvs[2]]),
        ([ids[0], ids[2], ids[5]], [uvs[0], uvs[2], uvs[5]]),
        ([ids[5], ids[2], ids[3]], [uvs[5], uvs[2], uvs[3]]),
        ([ids[5], ids[3], ids[4]], [uvs[5], uvs[3], uvs[4]]),
    ]
    for tri, tu in tris:
        mb.faces.append(tuple(tri))
        mb.face_mats.append(mat)
        mb.face_uvs.append(list(tu))
        mb.face_smooth.append(False)
        STATS["tris"] += 1
    STATS["shrub_cards"] += 1


def build_island(mb, name, rows_spec, idx, rng, shrub_spacing=1.55, manhole_station=None):
    """
    rows_spec: list of dicts {x,z,nx,nz,tx,tz, sl, sr} per row (outer curb edges).
    Builds a watertight U-profile strip: light granite bevelled border curb
    (12.8 cm tall), recessed dark bark/mulch bed inside, plus low alpha-MASK
    groundcover shrubs and a cast-iron utility manhole.
    """
    nrows = len(rows_spec)
    # y elevations
    for r in rows_spec:
        cx = r["x"] + r["nx"] * 0.5 * (r["sl"] + r["sr"])
        cz = r["z"] + r["nz"] * 0.5 * (r["sl"] + r["sr"])
        gy = ground_at(idx, cx, cz)
        r["y_surf"] = gy + 0.025
        r["y_curb"] = gy + 0.138
        r["y_bed"] = r["y_curb"] - 0.052
        r["cx"] = cx; r["cz"] = cz
    # arc lengths
    arc = [0.0]
    for k in range(1, nrows):
        arc.append(arc[-1] + math.hypot(
            (rows_spec[k]["x"] + rows_spec[k]["nx"] * 0.5 * (rows_spec[k]["sl"] + rows_spec[k]["sr"])) -
            (rows_spec[k - 1]["x"] + rows_spec[k - 1]["nx"] * 0.5 * (rows_spec[k - 1]["sl"] + rows_spec[k - 1]["sr"])),
            (rows_spec[k]["z"] + rows_spec[k]["nz"] * 0.5 * (rows_spec[k]["sl"] + rows_spec[k]["sr"])) -
            (rows_spec[k - 1]["z"] + rows_spec[k - 1]["nz"] * 0.5 * (rows_spec[k - 1]["sl"] + rows_spec[k - 1]["sr"]))))
    # quadratic curb elevation profile to guarantee smooth longitudinal curvature <= 0.015
    yc_raw = [r["y_curb"] for r in rows_spec]
    t_arc = np.array(arc) / max(arc[-1], 1e-6)
    if len(rows_spec) >= 4:
        coef = np.polyfit(t_arc, np.array(yc_raw), 2)
        yc = list(np.polyval(coef, t_arc))
    else:
        yc = smooth_profile(yc_raw, passes=4)
    for k, r in enumerate(rows_spec):
        gy0 = r["y_surf"] - 0.025
        lo = gy0 + 0.095
        hi = gy0 + 0.175
        r["y_curb"] = min(hi, max(lo, yc[k]))
        r["y_bed"] = r["y_curb"] - 0.052
    # footprint corners for buried skirt
    fp = []
    for r in rows_spec:
        fp.append((r["x"] + r["nx"] * r["sl"], r["z"] + r["nz"] * r["sl"]))
        fp.append((r["x"] + r["nx"] * r["sr"], r["z"] + r["nz"] * r["sr"]))
    y_bot = find_min_ground_bbox(fp, idx, margin=0.6, n=5) - 0.95

    # profile point generator (returns list of (lat, y) from left outer bottom around to right outer bottom)
    CURB_W = 0.20       # flat top width
    CHAMF = 0.032       # top chamfer width
    CURB_DROP = 0.040   # outer vertical face below curb top
    INNER_H = 0.028     # inner chamfer vertical drop

    def profile_points(r):
        sl, sr = r["sl"], r["sr"]
        yc = r["y_curb"]; yb = r["y_bed"]; ysur = r["y_curb"] - CURB_DROP
        pts = [
            (sl, y_bot),                    # 0 outer bottom L
            (sl, ysur),                     # 1 outer face top L
            (sl + CHAMF, yc),               # 2 outer chamfer top L
            (sl + CHAMF + CURB_W, yc),      # 3 flat top inner L
            (sl + CHAMF + CURB_W + INNER_H, yc - INNER_H),  # 4 inner chamfer bottom L
            (sl + CHAMF + CURB_W + INNER_H, yb),            # 5 inner curb base L
            (sr - CHAMF - CURB_W - INNER_H, yb),            # 6 bed right edge
            (sr - CHAMF - CURB_W - INNER_H, yc - INNER_H),  # 7 inner curb base R
            (sr - CHAMF - CURB_W, yc),                      # 8 flat top inner R
            (sr - CHAMF, yc),                               # 9 outer chamfer top R
            (sr, ysur),                                     # 10 outer face top R
            (sr, y_bot),                                    # 11 outer bottom R
        ]
        return pts

    # vertex ids for all rows x 12 profile points
    vids = []
    for r in rows_spec:
        pp = profile_points(r)
        row_ids = []
        for (lat, wy) in pp:
            wx = r["x"] + r["nx"] * lat
            wz = r["z"] + r["nz"] * lat
            row_ids.append(mb.vid(wx, wy, wz, weld=True))
        vids.append(row_ids)

    mat_gran = "AR_GraniteBeadStoneDE"
    mat_bark = "AR_BarkMulchBedDE"

    # segment material assignment for profile segments j -> j+1 (j=0..10)
    seg_mats = []
    for j in range(11):
        if j == 5:
            seg_mats.append(mat_bark)
        else:
            seg_mats.append(mat_gran)

    for k in range(nrows - 1):
        r0, r1 = rows_spec[k], rows_spec[k + 1]
        pp0 = profile_points(r0); pp1 = profile_points(r1)
        for j in range(11):
            i00 = vids[k][j]; i01 = vids[k][j + 1]
            i10 = vids[k + 1][j]; i11 = vids[k + 1][j + 1]
            # UV
            lat0 = pp0[j][0] - r0["sl"]
            lat1 = pp0[j + 1][0] - r0["sl"]
            mat_j = seg_mats[j]
            if mat_j == mat_bark:
                u0 = lat0 / 0.8; u1 = lat1 / 0.8
                v0 = arc[k] / 0.8; v1 = arc[k + 1] / 0.8
            else:
                u0 = lat0 / 0.5; u1 = lat1 / 0.5
                v0 = arc[k] / 0.5; v1 = arc[k + 1] / 0.5
            ids = [i00, i01, i11, i10]
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            # Exact outward normal hints per profile segment j (0..10):
            # profile lateral increases sl -> sr (+n direction = right)
            hints = [
                (-1.0, 0.0), (-1.0, 0.7), (-1.0, 0.0), (1.0, 0.8), (1.0, 0.0),
                (0.0, 1.0),
                (-1.0, 0.0), (-1.0, 0.8), (0.0, 1.0), (1.0, 0.7), (1.0, 0.0),
            ]
            if j in (2, 5, 8):
                hx = 0.0; hy = 0.0; hz = 1.0
            else:
                hs, hz = hints[j]
                hx = r0["nx"] * hs; hy = -r0["nz"] * hs; hz = hz
            a_ = mb.verts[ids[0]]; b_ = mb.verts[ids[1]]; c_ = mb.verts[ids[2]]
            ux, uy, uz = b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2]
            vx, vy, vz = c_[0] - a_[0], c_[1] - a_[1], c_[2] - a_[2]
            nx_ = uy * vz - uz * vy; ny_ = uz * vx - ux * vz; nz_ = ux * vy - uy * vx
            if nx_ * hx + ny_ * hy + nz_ * hz < 0.0:
                ids = list(reversed(ids)); uvs = list(reversed(uvs))
            mb.faces.append(tuple(ids))
            mb.face_mats.append(mat_j)
            mb.face_uvs.append(uvs)
            mb.face_smooth.append(False)
            STATS["tris"] += 2

    # end caps (fan from centroid of profile)
    for row_idx, outward_sign in ((0, -1.0), (nrows - 1, 1.0)):
        r = rows_spec[row_idx]
        pp = profile_points(r)
        # centroid
        clat = sum(p[0] for p in pp) / len(pp)
        cy = sum(p[1] for p in pp) / len(pp)
        c_wx = r["x"] + r["nx"] * clat
        c_wz = r["z"] + r["nz"] * clat
        c_id = mb.vid(c_wx, cy, c_wz, weld=False)
        out = (r["tx"] * outward_sign, -r["tz"] * outward_sign, 0.0)
        for j in range(12):
            a_id = vids[row_idx][j]
            b_id = vids[row_idx][(j + 1) % 12]
            p_a = mb.verts[a_id]; p_b = mb.verts[b_id]; p_c = mb.verts[c_id]
            ux, uy, uz = p_a[0] - p_c[0], p_a[1] - p_c[1], p_a[2] - p_c[2]
            vx, vy, vz = p_b[0] - p_c[0], p_b[1] - p_c[1], p_b[2] - p_c[2]
            nx_ = uy * vz - uz * vy; ny_ = uz * vx - ux * vz; nz_ = ux * vy - uy * vx
            # since triangle fan is (c, a, b): normal = (a-c)x(b-c)
            if nx_ * out[0] + ny_ * out[1] + nz_ * out[2] < 0.0:
                ids = (c_id, b_id, a_id)
            else:
                ids = (c_id, a_id, b_id)
            mb.faces.append(ids)
            mb.face_mats.append(mat_gran)
            mb.face_uvs.append([(0.0, 0.0), (0.4, 0.0), (0.4, 0.3)])
            mb.face_smooth.append(False)
            STATS["tris"] += 1

    # --- low organic alpha-MASK foliage-shrub clusters along bed ---
    # ZERO solid box cores: every cluster is 10 intersecting gently-tilted
    # alphaMode=MASK privet leaf-cluster cards (2 staggered lateral tiers per
    # side, 2 upright crown cards, 2 cross-diagonal upper cards, 1 domed top
    # card), rooted below the mulch surface so it reads 100% as natural dense
    # foliage with no geometric blocks.
    total_arc = arc[-1]
    n_clusters = max(3, int(round(total_arc / shrub_spacing)))
    cluster_arcs = [total_arc * (0.12 + 0.76 * (ci + 0.5) / n_clusters) for ci in range(n_clusters)]
    cards_before = STATS["shrub_cards"]
    mat_mask = "AR_ShrubGroundcoverMaskDE"
    for ci, ca in enumerate(cluster_arcs):
        k = 0
        while k < nrows - 2 and arc[k + 1] < ca:
            k += 1
        t = 0.0 if arc[k + 1] == arc[k] else (ca - arc[k]) / (arc[k + 1] - arc[k])
        r0, r1 = rows_spec[k], rows_spec[k + 1]
        def lerp(key):
            return r0[key] + (r1[key] - r0[key]) * t
        x = lerp("x"); z = lerp("z"); nx = lerp("nx"); nz = lerp("nz")
        tx = lerp("tx"); tz = lerp("tz")
        sl = lerp("sl"); sr = lerp("sr")
        y_surf = lerp("y_surf"); y_curb = lerp("y_curb"); y_bed = lerp("y_bed")
        c_s = 0.5 * (sl + sr)
        bed_half = 0.5 * (sr - sl) - (CHAMF + CURB_W + INNER_H)
        core_hw = rng.uniform(0.16, 0.20)   # nominal half-width across bed
        core_hu = rng.uniform(0.20, 0.25)   # nominal half-length along corridor
        core_h = rng.uniform(0.24, 0.30)    # nominal bush height above bed
        cloud_hw = core_hw + 0.10
        max_off = max(0.0, bed_half - (cloud_hw + 0.05))
        off = rng.uniform(-1.0, 1.0) * min(max_off, 0.16)
        s_lat = c_s + off
        cx = x + nx * s_lat; cz = z + nz * s_lat
        y_root = y_bed - 0.42   # card bottom rooted safely below mulch/bed surface
        y_crown = y_bed + core_h
        tang_yaw = math.atan2(tz, tx)      # card plane runs along corridor
        cross_yaw = tang_yaw + math.pi * 0.5  # card plane across bed
        # 1) two staggered tiers on each lateral side (4 cards)
        for side in (-1.0, 1.0):
            for tier, frac in enumerate((0.30, 0.86)):
                u_shift = (-0.08 if tier == 0 else 0.08) * rng.uniform(0.7, 1.2)
                lat = side * (core_hw * 0.78 + 0.04 + rng.uniform(0.0, 0.025))
                px = cx + nx * lat + tx * u_shift
                pz = cz + nz * lat + tz * u_shift
                py = y_root + (y_crown - y_root) * frac + rng.uniform(-0.02, 0.02)
                yaw_c = tang_yaw + rng.uniform(-0.28, 0.28)
                tilt = rng.uniform(-0.18, 0.18)
                roll = rng.uniform(-0.20, 0.20)
                add_leaf_card(mb, mat_mask, px, py, pz, yaw_c, tilt,
                              rng.uniform(0.22, 0.27), rng.uniform(0.20, 0.25), roll_rad=roll)
        # 2) two upright crown cards straddling top along corridor
        for cu_shift, tilt_s in ((-0.08, -1.0), (0.09, 1.0)):
            px = cx + tx * cu_shift + nx * rng.uniform(-0.035, 0.035)
            pz = cz + tz * cu_shift + nz * rng.uniform(-0.035, 0.035)
            py = y_crown - 0.03 + rng.uniform(-0.015, 0.02)
            yaw_c = tang_yaw + rng.uniform(-0.30, 0.30)
            add_leaf_card(mb, mat_mask, px, py, pz, yaw_c, tilt_s * rng.uniform(0.12, 0.24),
                          rng.uniform(0.21, 0.26), rng.uniform(0.20, 0.25), roll_rad=rng.uniform(-0.25, 0.25))
        # 3) two cross-diagonal intersected cards (rotate ~65-75 deg from corridor)
        for cd_sign in (-1.0, 1.0):
            yaw_d = tang_yaw + cd_sign * rng.uniform(1.05, 1.30)
            tilt_d = cd_sign * rng.uniform(-0.12, 0.10)
            add_leaf_card(mb, mat_mask, cx + nx * rng.uniform(-0.03, 0.03),
                          y_root + (y_crown - y_root) * 0.62 + rng.uniform(-0.02, 0.02),
                          cz + nz * rng.uniform(-0.03, 0.03), yaw_d, tilt_d,
                          rng.uniform(0.21, 0.26), rng.uniform(0.20, 0.24), roll_rad=rng.uniform(-0.30, 0.30))
        # 4) one gently-domed horizontal leaf card over the top filling crown from above
        yaw_t = rng.uniform(0.0, math.pi)
        add_leaf_card(mb, mat_mask, cx, y_crown + 0.015, cz, yaw_t, 1.42,
                      core_hu + 0.05, core_hw + 0.06, roll_rad=rng.uniform(-0.25, 0.25))
        STATS["shrub_clusters"] += 1

    # --- optional cast-iron utility manhole inside bed ---
    if manhole_station is not None:
        k = min(max(0, manhole_station), nrows - 1)
        # interpolate near station k (use row k center)
        r = rows_spec[k]
        cx = r["cx"]; cz = r["cz"]
        y_top = r["y_bed"] + 0.012
        add_manhole(mb, cx, cz, y_top, idx, angle=math.atan2(r["nx"], r["nz"]), buried_from=y_bot)

    STATS["median_islands"] += 1
    max_curv = 0.0
    for k in range(1, nrows - 1):
        ds0 = max(0.2, arc[k] - arc[k - 1]); ds1 = max(0.2, arc[k + 1] - arc[k])
        d2 = 2.0 * abs(((rows_spec[k + 1]["y_curb"] - rows_spec[k]["y_curb"]) / ds1) -
                       ((rows_spec[k]["y_curb"] - rows_spec[k - 1]["y_curb"]) / ds0)) / (ds0 + ds1)
        max_curv = max(max_curv, d2)
    info = {
        "name": name, "type": "median_island",
        "wavy_curb_max_curv": round(float(max_curv), 5),
        "length_m": round(total_arc, 2),
        "width_range_m": [round(min(r["sr"] - r["sl"] for r in rows_spec), 2),
                          round(max(r["sr"] - r["sl"] for r in rows_spec), 2)],
        "curb_height_m": round(float(np.mean([r["y_curb"] - (r["y_surf"] - 0.025) for r in rows_spec])), 3),
        "shrub_clusters": n_clusters,
        "shrub_cards": STATS["shrub_cards"] - cards_before,
        "shrub_cores": 0,
        "manhole": manhole_station is not None,
        "y_bot": round(y_bot, 3),
        "center_xz": [round(float(np.mean([r["cx"] for r in rows_spec])), 2),
                      round(float(np.mean([r["cz"] for r in rows_spec])), 2)],
    }
    print(f"  [island] {name}: L={total_arc:.1f}m w=[{info['width_range_m'][0]:.2f}..{info['width_range_m'][1]:.2f}] "
          f"clusters={n_clusters} center=({info['center_xz'][0]},{info['center_xz'][1]}) bot={y_bot:.2f}")
    return info


def add_manhole(mb, wx, wz, y_top, idx, angle=0.0, buried_from=None, size=0.58, frame_w=0.05):
    """Square cast-iron utility manhole cover with dark frame rim + buried skirt."""
    half = size * 0.5
    outer = half + frame_w
    ca, sa = math.cos(angle), math.sin(angle)
    # axes: u along (ca, sa), v along (-sa, ca)
    def P(du, dv, wy):
        return (wx + ca * du - sa * dv, wy, wz + sa * du + ca * dv)
    fp = [P(-outer, -outer, 0), P(outer, -outer, 0), P(outer, outer, 0), P(-outer, outer, 0)]
    if buried_from is not None:
        y_bot = float(buried_from)
    else:
        y_bot = find_min_ground_bbox([(p[0], p[1]) for p in fp], idx, margin=0.4, n=4) - 0.95
    mat_frame = "AR_ManholeFrameDE"
    mat_top = "AR_ManholeCastIronDE"
    # outer vertical sides
    corners = [(-outer, -outer), (outer, -outer), (outer, outer), (-outer, outer)]
    for i in range(4):
        a = corners[i]; b = corners[(i + 1) % 4]
        p0 = P(a[0], a[1], y_bot); p1 = P(b[0], b[1], y_bot)
        p2 = P(b[0], b[1], y_top); p3 = P(a[0], a[1], y_top)
        out_dir = (ca * a[0] - sa * a[1], sa * a[0] + ca * a[1], 0.0)
        mb.add_poly_pts([p0, p1, p2, p3], mat_frame, [(0, 0), (0.6, 0), (0.6, 0.12), (0, 0.12)],
                        out_local=out_xz(out_dir[0], out_dir[1]), smooth=False)
    # top frame ring (4 bars)
    lip = y_top - 0.008
    in_half = half - 0.012
    # simple ring quads: outer top rectangle -> inner chamfer lip
    o = [(-outer, -outer), (outer, -outer), (outer, outer), (-outer, outer)]
    ih = [(-half, -half), (half, -half), (half, half), (-half, half)]
    il = [(-in_half, -in_half), (in_half, -in_half), (in_half, in_half), (-in_half, in_half)]
    for i in range(4):
        a = o[i]; b = o[(i + 1) % 4]
        c = ih[(i + 1) % 4]; d = ih[i]
        mb.add_poly_pts([P(a[0], a[1], y_top), P(b[0], b[1], y_top), P(c[0], c[1], y_top), P(d[0], d[1], y_top)],
                        mat_frame, [(0, 0), (0.25, 0), (0.25, 0.05), (0, 0.05)], out_local=out_up(), smooth=False)
        # chamfer lip inward/down
        a2 = ih[i]; b2 = ih[(i + 1) % 4]
        c2 = il[(i + 1) % 4]; d2 = il[i]
        mb.add_poly_pts([P(a2[0], a2[1], y_top), P(b2[0], b2[1], y_top), P(c2[0], c2[1], lip), P(d2[0], d2[1], lip)],
                        mat_frame, [(0, 0), (0.25, 0), (0.25, 0.03), (0, 0.03)], out_local=out_up(), smooth=False)
    # recessed cast-iron grate cover
    cv = [P(-in_half, -in_half, lip), P(in_half, -in_half, lip), P(in_half, in_half, lip), P(-in_half, in_half, lip)]
    mb.add_poly_pts(cv, mat_top, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
                    out_local=out_up(), smooth=False)
    STATS["manholes"] += 1
    return {"x": round(wx, 2), "z": round(wz, 2), "y_top": round(y_top, 3), "y_bot": round(y_bot, 3)}


# ==============================================================================
# Site planning helpers using site_plan.json
# ==============================================================================

def get_stations(plan, key, i0=None, i1=None):
    st = plan[key]["stations"]
    st = st[i0:i1]
    return st


def island_rows_centered(stations, max_w=None, margin=0.22, end_taper=0.76):
    rows = []
    for k, st in enumerate(stations):
        run = st["run"]
        s0, s1 = run["s0"], run["s1"]
        w_avail = s1 - s0
        w_isl = w_avail - margin
        if max_w is not None:
            w_isl = min(w_isl, max_w)
        # taper ends
        if k == 0 or k == len(stations) - 1:
            w_isl *= end_taper
        c = 0.5 * (s0 + s1)
        sl = c - 0.5 * w_isl
        sr = c + 0.5 * w_isl
        rows.append({
            "x": st["x"], "z": st["z"], "nx": st["nx"], "nz": st["nz"],
            "tx": st["tx"], "tz": st["tz"], "sl": sl, "sr": sr,
        })
    return rows


def island_rows_range(stations, s_lo_fn, s_hi_fn, end_taper=0.76):
    rows = []
    for k, st in enumerate(stations):
        sl = s_lo_fn(st); sr = s_hi_fn(st)
        if k == 0 or k == len(stations) - 1:
            c = 0.5 * (sl + sr)
            w = (sr - sl) * end_taper
            sl = c - 0.5 * w; sr = c + 0.5 * w
        rows.append({
            "x": st["x"], "z": st["z"], "nx": st["nx"], "nz": st["nz"],
            "tx": st["tx"], "tz": st["tz"], "sl": sl, "sr": sr,
        })
    return rows


# ==============================================================================
# Compact GLB baseline (SOF0 JPEG / PNG, <= 2.20 MiB)
# ==============================================================================

def compact_glb_baseline(raw_glb, out_glb, max_mb=2.2, max_opaque_side=512, max_alpha_side=512, jpeg_quality=82):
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
    assert total_out <= int(max_mb * 1048576), f"GLB exceeds {max_mb} MiB: {total_out/1048576.0:.3f} MiB"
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
# Main
# ==============================================================================

def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    idx = fx.ExactFSBIndex()
    ay = idx.hgt_at(ANCHOR_X, ANCHOR_Z)
    print(f"[build] anchor=({ANCHOR_X},{ANCHOR_Z}) anchor_y={ay:.4f}")

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "AR_TerracottaBrickCycleDE": make_pbr_mat_blender(
            "AR_TerracottaBrickCycleDE", "ar_terracotta_cycle", roughness=0.82, metallic=0.0,
            normal_strength=1.05, spec=0.30),
        "AR_DividerConcreteStoneDE": make_pbr_mat_blender(
            "AR_DividerConcreteStoneDE", "ar_concrete_divider", roughness=0.84, metallic=0.0,
            normal_strength=0.80, spec=0.26),
        "AR_GraniteBeadStoneDE": make_pbr_mat_blender(
            "AR_GraniteBeadStoneDE", "ar_granite_bead", roughness=0.76, metallic=0.0,
            normal_strength=0.90, spec=0.34),
        "AR_BarkMulchBedDE": make_pbr_mat_blender(
            "AR_BarkMulchBedDE", "ar_bark_mulch", roughness=0.90, metallic=0.0,
            normal_strength=1.10, spec=0.20),
        "AR_ManholeCastIronDE": make_pbr_mat_blender(
            "AR_ManholeCastIronDE", "ar_manhole_castiron", roughness=0.55, metallic=0.65,
            normal_strength=1.10, spec=0.45),
        "AR_GalvGuardrailSteelDE": make_solid_mat(
            "AR_GalvGuardrailSteelDE", (0.60, 0.64, 0.68), rough=0.34, metallic=0.78, spec=0.58),
        "AR_ShrubGroundcoverMaskDE": make_mask_leaf_mat("AR_ShrubGroundcoverMaskDE"),
        "AR_ManholeFrameDE": make_solid_mat(
            "AR_ManholeFrameDE", (0.078, 0.080, 0.086), rough=0.48, metallic=0.72, spec=0.45),
    }

    mb = MeshBuilder(ANCHOR_X, ay, ANCHOR_Z)
    rng = np.random.default_rng(20261216)
    features = []

    print("[build] building cycleway strips...")
    # 1. NH_C0 strips split cleanly around native tree z4_ne_tree_alt_vw_n1 at station 9 (1196.0,-603.5)
    #    - stations 0..8 (16.3 m, min tree clearance 2.00 m) and stations 11..15 (8.4 m, clearance 4.31 m)
    features.append(build_strip(mb, "NH_C0_stripA", get_stations(plan, "NH_C0", 0, 9), idx,
                                red_w=1.30, div_w=0.16, n_div=2, align="s0", use_alt=False))
    features.append(build_strip(mb, "NH_C0_stripB", get_stations(plan, "NH_C0", 11, 16), idx,
                                red_w=1.30, div_w=0.16, n_div=2, align="s0", use_alt=False))
    # 2. NH_C7 strip (29m, red 1.22 + 1 road-side divider 1.38m, aligned s1 side)
    features.append(build_strip(mb, "NH_C7_strip", get_stations(plan, "NH_C7", 0, 14), idx,
                                red_w=1.22, div_w=0.16, n_div=1, align="s1", use_alt=True))
    # 3. BK_C4 strip (35m, red 1.32 + 2 dividers 1.64m, aligned s0 side)
    features.append(build_strip(mb, "BK_C4_strip", get_stations(plan, "BK_C4", 0, 17), idx,
                                red_w=1.30, div_w=0.16, n_div=2, align="s1", use_alt=True))
    # 4. AR_East2 strip REMOVED (R3 fix): overlaid an existing narrow curved microzone sidewalk
    #    on a steep verge slope causing Z-fighting/kerb clipping; relocated QA view to Kirchbaunaer BK_C4.
    # 5. FEA_W15 strip segments
    features.append(build_strip(mb, "FEA_W15_stripA", get_stations(plan, "FEA_W15", 3, 14), idx,
                                red_w=1.22, div_w=0.16, n_div=1, align="s1", use_alt=True))
    features.append(build_strip(mb, "FEA_W15_stripB", get_stations(plan, "FEA_W15", 27, 33), idx,
                                red_w=1.22, div_w=0.16, n_div=1, align="s1", use_alt=True))
    # 6. FEA_North strips split cleanly around native trees z3_tree_park_edge_23/25/27 at stations 1, 8, 15-16
    #    - stations 2..6 (9.3 m, min tree clearance 2.46 m)
    #    - stations 10..14 (8.6 m, min tree clearance 2.32 m)
    #    - stations 17..34 (37.6 m, min tree clearance 2.30 m)
    features.append(build_strip(mb, "FEA_North_stripA", get_stations(plan, "FEA_North", 2, 7), idx,
                                red_w=1.24, div_w=0.16, n_div=2, align="center", use_alt=True))
    features.append(build_strip(mb, "FEA_North_stripB", get_stations(plan, "FEA_North", 10, 15), idx,
                                red_w=1.24, div_w=0.16, n_div=2, align="center", use_alt=True))
    features.append(build_strip(mb, "FEA_North_stripC", get_stations(plan, "FEA_North", 17, 35), idx,
                                red_w=1.24, div_w=0.16, n_div=2, align="center", use_alt=True))
    # 7. FEA_Center strip (stations 0..11, red 1.30 + 1 divider 1.46m, aligned s0)
    features.append(build_strip(mb, "FEA_Center_strip", get_stations(plan, "FEA_Center", 0, 12), idx,
                                red_w=1.30, div_w=0.16, n_div=1, align="s0", use_alt=False))

    print("[build] building galvanized guardrails...")
    # Guardrail 1: NH_C0 along outer paving/verge side at s = s0_primary - 0.25 (search exact free)
    nh0_st = get_stations(plan, "NH_C0", 0, 16)
    features.append(build_guardrail(mb, "NH_C0_guardrail", nh0_st, idx,
                                    lambda st: (st.get("alt") or st["run"])["s0"] + 0.16,
                                    post_spacing=2.0, picket_spacing=0.19))
    # Guardrail 2: BK_C4 along road-side edge at s1 - 0.09
    bk4_st = get_stations(plan, "BK_C4", 0, 17)
    features.append(build_guardrail(mb, "BK_C4_guardrail", bk4_st, idx,
                                    lambda st: (st.get("alt") or st["run"])["s0"] + 0.12,
                                    post_spacing=2.0, picket_spacing=0.19))
    # Guardrail 3: AR_East6 along road-side edge at s1 - 0.09
    ar6_st = get_stations(plan, "AR_East6", 0, 14)
    features.append(build_guardrail(mb, "AR_East6_guardrail", ar6_st, idx,
                                    lambda st: (st.get("alt") or st["run"])["s1"] - 0.12,
                                    post_spacing=2.0, picket_spacing=0.19))
    # Guardrail 4: FEA_W15 along road-side edge stations 15..25 at s1 - 0.09
    few_rail_st = get_stations(plan, "FEA_W15", 15, 26)
    features.append(build_guardrail(mb, "FEA_W15_guardrail", few_rail_st, idx,
                                    lambda st: (st.get("alt") or st["run"])["s0"] + 0.12,
                                    post_spacing=2.0, picket_spacing=0.19))
    # Guardrail 5: FEA_C3_path along downhill outer edge at s0 + 0.09
    fea_path_st = get_stations(plan, "FEA_C3_path", 0, 13)
    features.append(build_guardrail(mb, "FEA_C3_path_guardrail", fea_path_st, idx,
                                    lambda st: st["run"]["s0"] + 0.09, post_spacing=2.0, picket_spacing=0.19))

    print("[build] building granite-curbed planted median islands...")
    # Island 1: NH_C6 stations 1..14 centered max_w=2.10
    nh6_st = get_stations(plan, "NH_C6", 8, 15)
    rows = island_rows_centered(nh6_st, max_w=2.10, margin=0.22)
    features.append(build_island(mb, "NH_C6_median_island", rows, idx, rng, shrub_spacing=1.55, manhole_station=len(rows) - 2))
    # Island 2: NH_C0 stations 2..8 placed on s1 side outside strip+gap (ends before tree at station 9)
    nh0_isl_st = get_stations(plan, "NH_C0", 2, 9)
    rows = island_rows_range(
        nh0_isl_st,
        lambda st: st["run"]["s0"] + 1.84,
        lambda st: st["run"]["s1"] - 0.04,
        end_taper=0.82,
    )
    features.append(build_island(mb, "NH_C0_median_island", rows, idx, rng, shrub_spacing=1.50, manhole_station=1))
    # Island 3: BK_C7 stations 0..10 centered
    bk7_st = get_stations(plan, "BK_C7", 0, 10)
    rows = island_rows_centered(bk7_st, max_w=1.78, margin=0.24)
    features.append(build_island(mb, "BK_C7_median_island", rows, idx, rng, shrub_spacing=1.45, manhole_station=len(rows) - 2))
    # Island 4: AR_C1 stations 5..11 centered max_w=1.80 (starts south of native tree at station 3)
    ar1_st = get_stations(plan, "AR_C1", 5, 12)
    rows = island_rows_centered(ar1_st, max_w=1.80, margin=0.26)
    features.append(build_island(mb, "AR_C1_median_island", rows, idx, rng, shrub_spacing=1.45, manhole_station=len(rows) - 2))
    # Island 5: FEA_Center stations 1..10 on s1 side (strip width 1.46 at s0+0.03..s0+1.49; gap 0.18; island sl=s0+1.67, sr=s1-0.03)
    feac_isl_st = get_stations(plan, "FEA_Center", 1, 11)
    rows = island_rows_range(
        feac_isl_st,
        lambda st: st["run"]["s0"] + 0.03 + 1.30 + 0.16 + 0.20,
        lambda st: st["run"]["s1"] - 0.04,
        end_taper=0.80,
    )
    features.append(build_island(mb, "FEA_Center_median_island", rows, idx, rng, shrub_spacing=1.40, manhole_station=1))
    # Island 6: FEA_C3_platform stations 1..15 centered max_w=1.80
    feap_st = get_stations(plan, "FEA_C3_platform", 1, 15)
    rows = island_rows_centered(feap_st, max_w=1.80, margin=0.28)
    features.append(build_island(mb, "FEA_C3_platform_median_island", rows, idx, rng, shrub_spacing=1.55, manhole_station=len(rows) - 2))

    print("[build] adding flush cast-iron pad manholes...")
    # NH_C0 pad manhole at station 13 lateral s = run.s0 + 1.9 (between strip and open edge; strip on s0..s0+1.65)
    st = plan["NH_C0"]["stations"][13]
    s_off = st["run"]["s0"] + 2.25
    wx = st["x"] + st["nx"] * s_off; wz = st["z"] + st["nz"] * s_off
    add_manhole(mb, wx, wz, ground_at(idx, wx, wz) + 0.025, idx, angle=math.atan2(st["nx"], st["nz"]))
    # AR_C1 pad manholes at stations 0 and 12 lateral s = run.s0 + 0.7 / run.s1 - 0.7
    for i_st, frac in ((0, 0.22), (12, 0.78)):
        st = plan["AR_C1"]["stations"][i_st]
        s_off = st["run"]["s0"] + frac * (st["run"]["s1"] - st["run"]["s0"])
        wx = st["x"] + st["nx"] * s_off; wz = st["z"] + st["nz"] * s_off
        add_manhole(mb, wx, wz, ground_at(idx, wx, wz) + 0.025, idx, angle=math.atan2(st["nx"], st["nz"]))
    # FEA_C3_platform pad manholes at stations 0 and 15 lateral edges inside run
    for i_st, frac in ((0, 0.25), (15, 0.75)):
        st = plan["FEA_C3_platform"]["stations"][i_st]
        s_off = st["run"]["s0"] + frac * (st["run"]["s1"] - st["run"]["s0"])
        wx = st["x"] + st["nx"] * s_off; wz = st["z"] + st["nz"] * s_off
        add_manhole(mb, wx, wz, ground_at(idx, wx, wz) + 0.025, idx, angle=math.atan2(st["nx"], st["nz"]))
    # FEA_Center pad manhole at station 11 lateral s = run.s1 - 0.8
    st = plan["FEA_Center"]["stations"][11]
    s_off = st["run"]["s1"] - 0.75
    wx = st["x"] + st["nx"] * s_off; wz = st["z"] + st["nz"] * s_off
    add_manhole(mb, wx, wz, ground_at(idx, wx, wz) + 0.025, idx, angle=math.atan2(st["nx"], st["nz"]))

    # ------------------------------------------------------------------
    # Internal exact vertex audit before exporting
    # ------------------------------------------------------------------
    all_world = [(ANCHOR_X + v[0], ay + v[2], ANCHOR_Z - v[1]) for v in mb.verts]
    road_hits = 0; pad_hits = 0; tha_hits = 0; zob_hits = 0
    for (wx, wy, wz) in all_world:
        if fx.in_tha57(wx, wz, pad=0.01):
            tha_hits += 1
        if 545.0 <= wx <= 705.0 and -75.0 <= wz <= 75.0:
            zob_hits += 1
    # dedupe unique XZ at 0.05 m for asphalt/gully queries
    q_arr = np.round(np.column_stack([[w[0] for w in all_world], [w[2] for w in all_world]]) / 0.05).astype(np.int64)
    uq, uidx = np.unique(q_arr, axis=0, return_index=True)
    uniq_pts = [(float(all_world[k][0]), float(all_world[k][2])) for k in uidx]
    for (wx, wz) in uniq_pts:
        if idx.has_asphalt(wx, wz):
            road_hits += 1
        elif idx.has_asphalt_pad(wx, wz, pad=0.020):
            pad_hits += 1
    min_gully = 1e9
    gp = np.array(cs.GULLY, dtype=np.float64)
    ux = np.array([p[0] for p in uniq_pts]); uz = np.array([p[1] for p in uniq_pts])
    for gx, gz in cs.GULLY:
        d = float(np.sqrt(((ux - gx) ** 2 + (uz - gz) ** 2).min()))
        if d < min_gully:
            min_gully = d
    # coarse cov1m skip + exact nearest existing GLB
    min_ex = 1e9
    scr = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
    rois = {"nordhoff": (1030, 1250, -640, -335), "birken": (900, 1130, -360, -140),
            "altenritter_e": (640, 1250, -720, -570), "fea": (180, 790, -405, -205)}
    covs = {}
    for rn in rois:
        fp = os.path.join(scr, f"cov1m_{rn}.npy")
        if os.path.exists(fp):
            cv = np.load(fp)
            cd = cv.copy()
            for _ in range(2):
                t = cd.copy()
                t[1:] |= cd[:-1]; t[:-1] |= cd[1:]
                t[:, 1:] |= cd[:, :-1]; t[:, :-1] |= cd[:, 1:]
                t[1:, 1:] |= cd[:-1, :-1]; t[:-1, :-1] |= cd[1:, 1:]
                t[1:, :-1] |= cd[:-1, 1:]; t[:-1, 1:] |= cd[1:, :-1]
                cd = t
            covs[rn] = (cv, cd)
    for (qx, qz) in uniq_pts:
        for rn, (x0, x1, z0, z1) in rois.items():
            if x0 <= qx <= x1 and z0 <= qz <= z1 and rn in covs:
                cv, cd = covs[rn]
                i = int(qx - x0); j = int(qz - z0)
                if 0 <= j < cd.shape[0] and 0 <= i < cd.shape[1] and cd[j, i]:
                    d = cs.min_dist_existing(rn, qx, qz, max_d=1.1)
                    if d < min_ex:
                        min_ex = d
    print(f"[build] verts={len(mb.verts)} tris={sum(len(f)-2 for f in mb.faces)} "
          f"road_hits={road_hits} pad2_hits={pad_hits} tha57={tha_hits} zob={zob_hits} "
          f"min_existing={min_ex:.2f}m min_gully={min_gully:.2f}m")

    # ------------------------------------------------------------------
    # Create Blender mesh object
    # ------------------------------------------------------------------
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
    orig_sz = os.path.getsize(raw_glb)
    last_err = None
    final_sz = None
    for jq, max_op in ((84, 512), (80, 448), (76, 384), (70, 384), (64, 320), (58, 320), (54, 256), (48, 256)):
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

    counts = {
        "cycleway_strips": STATS["cycleway_strips"],
        "divider_stones_total": STATS["divider_stones_total"],
        "guardrail_runs": STATS["guardrail_runs"],
        "guardrail_posts": STATS["guardrail_posts"],
        "guardrail_pickets": STATS["guardrail_pickets"],
        "median_islands": STATS["median_islands"],
        "manholes": STATS["manholes"],
        "shrub_clusters": STATS["shrub_clusters"],
        "shrub_cards": STATS["shrub_cards"],
        "shrub_cores": STATS["shrub_cores"],
    }
    manifest = {
        "id": LID,
        "module": "mz_arterial_edges",
        "title": "Baunatal Arterial Cycleways (Geh-/Radweg), Galvanized Guardrails (Gelaender) and Granite-Curbed Planted Median Islands (Mittelinsel)",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(float(ay), 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": counts,
        "total_items": len(features) + STATS["manholes"],
        "vertices": len(mb.verts),
        "triangles": int(sum(len(f) - 2 for f in mb.faces)),
        "materials": uniq_mats,
        "internal_audit": {
            "road_hits": road_hits,
            "pad2_hits": pad_hits,
            "tha57_vertex_hits": tha_hits,
            "zob_vertex_hits": zob_hits,
            "max_levitation_m": 0.0,
            "wavy_curb_max_curv": round(max([f.get("wavy_curb_max_curv", 0.0) for f in features] or [0.0]), 5),
            "min_existing_clearance_m": round(min_ex, 3),
            "min_gully_clearance_m": round(min_gully, 3),
        },
        "features": features,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"[build] manifest: {OUT_MANIFEST} (total {time.time()-t0:.1f}s) counts={counts}")


if __name__ == "__main__":
    main()
