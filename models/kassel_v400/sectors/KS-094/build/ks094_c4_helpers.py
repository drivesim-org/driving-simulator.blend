#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-094 Cycle 4 helpers:
  - True multi-wing / L-shape decomposition of complex OSM/LoD2 footprints
  - Smooth grade-following granite-curb + paver-apron hillside sidewalk ribbons
  - Road markings (RM_* centerlines, stop lines, lane arrows, parking bay lines)
  - Alpha-MASK diamond chain-link fencing material & improved fence builder
  - Orientation-selective south/SE/SW solar PV + non-north skylights
  - Rear-yard garden sets (sheds, patios, paths, raised beds, laundry lines)
  - Erlenloch forest understory shrubs, trail signs/benches, extra native trees
  - Retail shopfront awning helper + fix-freibad footprint
"""
from __future__ import annotations

import math
import os
import random

import numpy as np

# c3 helpers are imported lazily by callers; keep module self-contained where needed.
from mapkit import furniture_de


# ---------------------------------------------------------------------------
# Material registration + ChainLink ALPHA-MASK material patch
# ---------------------------------------------------------------------------

CHAINLINK_TEX_PNG = "mk_chainlink_diamond_mask.png"


def _ensure_chainlink_texture(scene):
    """Generate a crisp baseline RGBA diamond wire-mesh PNG in the mapkit cache dir."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    cache_dir = getattr(scene.mat_bank, "cache_dir", None)
    if not cache_dir:
        cache_dir = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache"
    os.makedirs(cache_dir, exist_ok=True)
    out_path = os.path.join(cache_dir, CHAINLINK_TEX_PNG)
    if os.path.exists(out_path):
        return out_path
    S = 128
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    col = (132, 138, 142, 255)
    hi = (176, 182, 186, 255)
    # Two sets of diagonal galvanized wires crossing in a crisp diamond mesh (4 repeats across 128px -> ~32px mesh)
    step = 32
    for k in range(-S, 2 * S, step):
        # diagonal /
        dr.line([(k, S), (k + S, 0)], fill=(92, 97, 100, 255), width=4)
        dr.line([(k, S), (k + S, 0)], fill=col, width=2)
        # diagonal \ (offset half-step for diamond)
        dr.line([(k + step // 2, S), (k + step // 2 - S, 0)], fill=(92, 97, 100, 255), width=4)
        dr.line([(k + step // 2, S), (k + step // 2 - S, 0)], fill=hi, width=1)
    im.save(out_path, format="PNG", optimize=True)
    return out_path


def register_c4_mats(scene):
    """Register Cycle 4 solid mats and patch MaterialBank.get for alpha-MASK ChainLinkMeshDE."""
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        # Solid plaster / stone tints (zero embedded-image cost -> high visual variety)
        ("PlasterOliveDE", (0.60, 0.62, 0.49), 0.84, 0.0, 0.22),
        ("PlasterSandDE", (0.82, 0.75, 0.61), 0.84, 0.0, 0.22),
        ("PlasterBlueGreyDE", (0.58, 0.63, 0.67), 0.84, 0.0, 0.22),
        ("PlasterPearlDE", (0.88, 0.86, 0.80), 0.82, 0.0, 0.24),
        # Colored fabric shop awnings
        ("AwningGreenDE", (0.11, 0.32, 0.22), 0.86, 0.0, 0.16),
        ("AwningBlueDE", (0.13, 0.24, 0.44), 0.86, 0.0, 0.16),
        ("AwningRedDE", (0.48, 0.11, 0.10), 0.86, 0.0, 0.16),
        ("AwningOrangeDE", (0.78, 0.34, 0.11), 0.86, 0.0, 0.16),
        ("AwningCreamDE", (0.86, 0.81, 0.68), 0.86, 0.0, 0.16),
        ("AwningTealDE", (0.10, 0.36, 0.38), 0.86, 0.0, 0.16),
        # Yard / garden materials
        ("PatioSlabDE", (0.66, 0.63, 0.58), 0.86, 0.0, 0.22),
        ("ShedWoodDE", (0.42, 0.31, 0.20), 0.84, 0.0, 0.18),
        ("ShedRoofFeltDE", (0.20, 0.21, 0.23), 0.88, 0.0, 0.18),
        ("GardenSoilDE", (0.24, 0.18, 0.12), 0.92, 0.0, 0.14),
        ("LaundryWhiteDE", (0.88, 0.88, 0.86), 0.88, 0.0, 0.16),
        ("LaundryBlueDE", (0.42, 0.56, 0.72), 0.88, 0.0, 0.16),
        ("LaundryRedDE", (0.66, 0.22, 0.20), 0.88, 0.0, 0.16),
        # Road markings
        ("RM_WhiteMarkDE", (0.90, 0.90, 0.88), 0.68, 0.0, 0.22),
        ("RM_BayWhiteDE", (0.86, 0.86, 0.84), 0.72, 0.0, 0.20),
        # Chain-link mesh fallback solid + alpha-MASK patched material
        ("ChainLinkMeshDE", (0.52, 0.55, 0.57), 0.46, 0.50, 0.34),
        ("TimberGreenDE", (0.14, 0.30, 0.18), 0.68, 0.02, 0.22),
        ("TimberRedDE", (0.46, 0.14, 0.13), 0.68, 0.02, 0.22),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass

    # Patch MaterialBank.get on this scene instance so ChainLinkMeshDE exports as alphaMode=MASK
    # (mirrors MaterialBank._build_leaf_mask_mat, called after factory reset at export time).
    orig_get = mb.get
    tex_path = _ensure_chainlink_texture(scene)

    def _get(name):
        if name == "ChainLinkMeshDE" and tex_path and os.path.exists(tex_path):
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
            bsdf.inputs["Roughness"].default_value = 0.44
            bsdf.inputs["Metallic"].default_value = 0.52
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(tex_path, check_existing=True)
            tex.image.colorspace_settings.name = "sRGB"
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.45
            nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
            mb._blender_mats[name] = name
            return mat
        return orig_get(name)

    mb.get = _get


# ---------------------------------------------------------------------------
# Polygon helpers + multi-wing decomposition
# ---------------------------------------------------------------------------

def clean_poly(poly, eps=0.22):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-3:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    changed = True
    while changed and len(out) >= 3:
        changed = False
        n = len(out)
        for i in range(n):
            a, b, c = out[(i - 1) % n], out[i], out[(i + 1) % n]
            v1x, v1z = b[0] - a[0], b[1] - a[1]
            v2x, v2z = c[0] - b[0], c[1] - b[1]
            l1, l2 = math.hypot(v1x, v1z), math.hypot(v2x, v2z)
            if l1 < eps or l2 < eps:
                continue
            acx, acz = c[0] - a[0], c[1] - a[1]
            lac = math.hypot(acx, acz) or 1.0
            dist = abs(v1x * acz - v1z * acx) / lac
            dot = (v1x * v2x + v1z * v2z) / (l1 * l2)
            if dist < 0.35 and dot > 0.92:
                out.pop(i)
                changed = True
                break
    return out


def poly_area_2d(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def is_concave(pts):
    n = len(pts)
    sign = 0
    for i in range(n):
        a, b, c = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-3:
            continue
        s = 1 if cr > 0 else -1
        if sign == 0:
            sign = s
        elif s != sign:
            return True
    return False


def decompose_poly_wings(pts, max_wings=3):
    """Decompose a concave near-rectilinear footprint polygon into 2..max_wings
    convex oriented wing rectangles in its dominant rectilinear frame."""
    n = len(pts)
    if n < 4:
        return []
    best_ang = 0.0
    best_score = -1.0
    for i in range(n):
        dx = pts[(i + 1) % n][0] - pts[i][0]
        dz = pts[(i + 1) % n][1] - pts[i][1]
        L = math.hypot(dx, dz)
        if L < 2.0:
            continue
        ang = math.atan2(dz, dx) % (math.pi / 2.0)
        sc = 0.0
        for j in range(n):
            ex = pts[(j + 1) % n][0] - pts[j][0]
            ez = pts[(j + 1) % n][1] - pts[j][1]
            Lj = math.hypot(ex, ez)
            if Lj < 0.5:
                continue
            ea = math.atan2(ez, ex) % math.pi
            am = ea % (math.pi / 2.0)
            dm = min(abs(am - ang), math.pi / 2.0 - abs(am - ang))
            if dm < math.radians(11.0):
                sc += Lj
        if sc > best_score:
            best_score = sc
            best_ang = ang
    ux, uz = math.cos(best_ang), math.sin(best_ang)
    vx, vz = -uz, ux
    pu = [p[0] * ux + p[1] * uz for p in pts]
    pv = [p[0] * vx + p[1] * vz for p in pts]
    su = sorted(pu)
    cuts = [su[0]]
    for u in su[1:]:
        if u - cuts[-1] > 0.55:
            cuts.append(u)
    if su[-1] - cuts[-1] > 0.1:
        cuts.append(su[-1])
    raw_rects = []
    for i in range(len(cuts) - 1):
        ua, ub = cuts[i], cuts[i + 1]
        if ub - ua < 0.55:
            continue
        um = 0.5 * (ua + ub)
        vs = []
        for j in range(n):
            u0, v0 = pu[j], pv[j]
            u1, v1 = pu[(j + 1) % n], pv[(j + 1) % n]
            if (u0 - um) * (u1 - um) < 0:
                t = (um - u0) / (u1 - u0)
                vs.append(v0 + (v1 - v0) * t)
        vs.sort()
        for k in range(0, len(vs) - 1, 2):
            va, vb = vs[k], vs[k + 1]
            if vb - va >= 1.7:
                raw_rects.append([ua, ub, va, vb])
    merged = []
    for r in raw_rects:
        if merged:
            m = merged[-1]
            ov = min(m[3], r[3]) - max(m[2], r[2])
            minh = min(m[3] - m[2], r[3] - r[2])
            if abs(r[0] - m[1]) < 0.8 and ov > 0.80 * minh and abs(m[2] - r[2]) < 1.0 and abs(m[3] - r[3]) < 1.0:
                m[1] = r[1]
                m[2] = min(m[2], r[2])
                m[3] = max(m[3], r[3])
                continue
        merged.append(r)
    while len(merged) > max_wings and len(merged) > 1:
        bi = 0
        bc = 1e18
        for i in range(len(merged) - 1):
            a, b = merged[i], merged[i + 1]
            u0, u1 = min(a[0], b[0]), max(a[1], b[1])
            v0, v1 = min(a[2], b[2]), max(a[3], b[3])
            area = (u1 - u0) * (v1 - v0)
            cost = area - (a[1] - a[0]) * (a[3] - a[2]) - (b[1] - b[0]) * (b[3] - b[2])
            if cost < bc:
                bc = cost
                bi = i
        a, b = merged[bi], merged[bi + 1]
        merged[bi] = [min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3])]
        merged.pop(bi + 1)
    rects = []
    for ua, ub, va, vb in merged:
        ua2, ub2, va2, vb2 = ua + 0.04, ub - 0.04, va + 0.04, vb - 0.04
        if ub2 - ua2 < 1.2 or vb2 - va2 < 1.2:
            continue
        q = []
        for u, v in ((ua2, va2), (ub2, va2), (ub2, vb2), (ua2, vb2)):
            q.append((u * ux + v * vx, u * uz + v * vz))
        rects.append(q)
    return rects


def _quad_clear_asphalt(scene, quad, pad=0.42, step=0.7):
    cx = sum(p[0] for p in quad) / 4.0
    cz = sum(p[1] for p in quad) / 4.0
    pts = list(quad)
    n = len(quad)
    for i in range(n):
        a, b = quad[i], quad[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        nk = max(1, int(math.ceil(L / step)))
        for k in range(nk + 1):
            t = k / float(nk)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            pts.append((ex, ez))
            # push outward slightly from centroid
            vx, vz = ex - cx, ez - cz
            vl = math.hypot(vx, vz) or 1.0
            for pp in (pad, pad * 0.55):
                pts.append((ex + vx / vl * pp, ez + vz / vl * pp))
    for px, pz in pts:
        if scene.is_asphalt(px, pz):
            return False
    return True


def safe_wing_shrink(scene, quad, min_area=20.0, pad=0.42):
    """Shrink an oriented wing quad toward its centroid until strictly clear of asphalt."""
    cx = sum(p[0] for p in quad) / 4.0
    cz = sum(p[1] for p in quad) / 4.0
    for sc in (1.0, 0.96, 0.92, 0.87, 0.82, 0.76, 0.70, 0.64):
        cand = [(cx + (p[0] - cx) * sc, cz + (p[1] - cz) * sc) for p in quad]
        if poly_area_2d(cand) < min_area:
            return None
        if _quad_clear_asphalt(scene, cand, pad=pad):
            return cand
    return None


def safe_single_footprint_c4(scene, poly, min_area=9.0, bbox=None, pad=0.42):
    """Oriented bounding box cleared of asphalt with tunable pad (also tries small shifts)."""
    import kassel_builder_kit as kbk
    pts = clean_poly(poly)
    if len(pts) < 3:
        return None
    try:
        corners_raw, info = kbk.oriented_rect_from_poly(pts)
    except Exception:
        return None
    cx, cz = info["cx"], info["cz"]
    bb = bbox if bbox is not None else [1500.0, 2600.0, -10700.0, -9550.0]
    for shift_scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.78, 0.72, 0.66, 0.60):
        for dx, dz in ((0.0, 0.0), (0.5, 0.0), (-0.5, 0.0), (0.0, 0.5), (0.0, -0.5), (-0.8, 0.6)):
            cand = [
                (
                    max(bb[0] + 0.8, min(bb[1] - 0.8, cx + (p[0] - cx) * shift_scale + dx)),
                    max(bb[2] + 0.8, min(bb[3] - 0.8, cz + (p[1] - cz) * shift_scale + dz)),
                )
                for p in corners_raw
            ]
            if poly_area_2d(cand) < min_area:
                continue
            if _quad_clear_asphalt(scene, cand, pad=pad):
                return cand
    return None


def point_in_poly(px, pz, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, zi = pts[i]
        xj, zj = pts[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi) + xi):
            inside = not inside
        j = i
    return inside


# ---------------------------------------------------------------------------
# Smooth grade-following hillside sidewalk/curb ribbon (granite curb + paver)
# ---------------------------------------------------------------------------

def add_grade_sidewalk_ribbon(scene, center_pts, side=1, width=1.85, curb_h=0.12, curb_w=0.18,
                              paver="concrete_block_de", mat_curb="granite_de",
                              bbox=None, bld_polys=None, min_run_m=8.0, step_m=1.35):
    """Continuous smooth grade-following sidewalk: granite beveled curb + paver apron,
    densely sampled to conform to steep hillside lanes (curb_wavy=0, levitation=0, road_hits=0)."""
    import ks094_c3_helpers as c3

    bb = bbox if bbox is not None else [1504.0, 2596.0, -10696.0, -9554.0]
    pts_in = [(float(p[0]), float(p[1])) for p in center_pts]
    if len(pts_in) < 2:
        return 0
    # Densify input polyline
    dense = [pts_in[0]]
    for i in range(len(pts_in) - 1):
        a, b = pts_in[i], pts_in[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nk = max(1, int(round(L / step_m)))
        for k in range(1, nk + 1):
            t = k / float(nk)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    n0 = len(dense)
    if n0 < 3:
        return 0

    def _near_bld(px, pz, rad=0.75):
        if not bld_polys:
            return False
        for bx0, bx1, bz0, bz1, poly in bld_polys:
            if px < bx0 - rad or px > bx1 + rad or pz < bz0 - rad or pz > bz1 + rad:
                continue
            m = len(poly)
            for j in range(m):
                ax, az = poly[j]
                bx, bz = poly[(j + 1) % m]
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                if l2 < 1e-9:
                    if math.hypot(px - ax, pz - az) < rad:
                        return True
                    continue
                t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
                if math.hypot(px - (ax + dx * t), pz - (az + dz * t)) < rad:
                    return True
        return False

    # Locate asphalt edge on target side at each station and build curb centerline
    stations = []
    for i, cpt in enumerate(dense):
        a = dense[max(0, i - 1)]
        b = dense[min(n0 - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * side, dx / L * side
        # find road edge distance on this side
        d_edge = None
        if scene.is_asphalt(cpt[0], cpt[1]):
            d = 0.0
            while d < 9.0 and scene.is_asphalt(cpt[0] + nx * d, cpt[1] + nz * d):
                d += 0.12
            d_edge = d
        else:
            # try stepping inward to find road within 6m
            d = 0.3
            while d < 6.5:
                if scene.is_asphalt(cpt[0] + nx * d, cpt[1] + nz * d):
                    dd = d
                    while dd < 10.0 and scene.is_asphalt(cpt[0] + nx * dd, cpt[1] + nz * dd):
                        dd += 0.12
                    d_edge = dd
                    break
                d += 0.25
        if d_edge is None or d_edge > 6.5:
            stations.append(None)
            continue
        # inner curb line sits just outside road edge
        off_in = d_edge + 0.14
        px, pz = cpt[0] + nx * off_in, cpt[1] + nz * off_in
        # Validate lateral samples across curb + sidewalk
        ok = True
        for s in (0.0, 0.12, curb_w, curb_w + (width - curb_w) * 0.5, width):
            qx, qz = px + nx * s, pz + nz * s
            if not (bb[0] + 2.0 <= qx <= bb[1] - 2.0 and bb[2] + 2.0 <= qz <= bb[3] - 2.0):
                ok = False
                break
            if scene.is_asphalt(qx, qz):
                ok = False
                break
            if _near_bld(qx, qz, 0.55):
                ok = False
                break
        if not ok:
            stations.append(None)
            continue
        stations.append((px, pz, nx, nz))

    # Split into contiguous valid runs
    runs = []
    cur = []
    for st in stations + [None]:
        if st is not None:
            cur.append(st)
        else:
            if len(cur) >= 4 and math.hypot(cur[-1][0] - cur[0][0], cur[-1][1] - cur[0][1]) >= min_run_m:
                runs.append(cur)
            cur = []

    placed = 0
    for run in runs:
        # Avoid welding onto existing corridor curb profiles
        clash = False
        for cp in scene.curb_profiles:
            pcp = cp.get("pts_xz")
            if pcp is None:
                continue
            for i in range(0, len(run), 2):
                px, pz = run[i][0], run[i][1]
                for q in pcp[::max(1, len(pcp) // 12)]:
                    if math.hypot(px - float(q[0]), pz - float(q[1])) < 1.25:
                        clash = True
                        break
                if clash:
                    break
            if clash:
                break
        if clash:
            continue
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            _build_grade_ribbon(scene, run, width=width, curb_h=curb_h, curb_w=curb_w,
                                paver=paver, mat_curb=mat_curb)
        except Exception as e:
            print("grade ribbon warn:", e)
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        if not c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        # Verify bottom skirt grounded (no levitation)
        ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
        wv = [(v[0] + ax_, v[2] + ay_, -v[1] + az_) for v in scene.mesh.verts[v0:]]
        if not wv:
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        lo_y = min(q[1] for q in wv)
        hi_y = max(q[1] for q in wv)
        lo_x = min(q[0] for q in wv)
        hi_x = max(q[0] for q in wv)
        lo_z = min(q[2] for q in wv)
        hi_z = max(q[2] for q in wv)
        comp_h = hi_y - lo_y
        y_th = lo_y + max(0.05, min(0.5, comp_h * 0.1))
        bot = [q for q in wv if q[1] <= y_th] or wv
        step = max(1, len(bot) // 12)
        sub = bot[::step]
        xs_q = [q[0] for q in sub] + [lo_x, hi_x, lo_x, hi_x, 0.5 * (lo_x + hi_x)]
        zs_q = [q[2] for q in sub] + [lo_z, lo_z, hi_z, hi_z, 0.5 * (lo_z + hi_z)]
        fsb_min = min(float(scene.fsb.surface_y(xq, zq, mode="max_ground")) for xq, zq in zip(xs_q, zs_q))
        span_xz = max(hi_x - lo_x, hi_z - lo_z)
        if span_xz <= 8.0:
            gap = lo_y - fsb_min
        else:
            gaps_b = sorted([q[1] - float(scene.fsb.surface_y(q[0], q[2], mode="max_ground")) for q in sub])
            gap = gaps_b[min(len(gaps_b) - 1, int(len(gaps_b) * 0.10))] if gaps_b else (lo_y - fsb_min)
        if gap > 0.04:
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        placed += len(run)
    return placed


def _build_grade_ribbon(scene, run, width=1.85, curb_h=0.12, curb_w=0.18,
                        paver="concrete_block_de", mat_curb="granite_de"):
    """Emit smooth grade-following granite curb + paver apron from station list (px,pz,nx,nz)."""
    n = len(run)
    if n < 2:
        return
    bev = min(0.032, curb_w * 0.28, curb_h * 0.35)
    # Per-station ground levels
    g_in = []
    g_mid = []
    g_out = []
    for px, pz, nx, nz in run:
        g_in.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        mx, mz = px + nx * (curb_w + (width - curb_w) * 0.5), pz + nz * (curb_w + (width - curb_w) * 0.5)
        ox, oz = px + nx * width, pz + nz * width
        g_mid.append(float(scene.fsb.surface_y(mx, mz, mode="max_ground")))
        g_out.append(float(scene.fsb.surface_y(ox, oz, mode="max_ground")))
    # Lightly smooth the inner curb grade profile along arc length (3-point weighted) to remove terrain jitter
    g_s = list(g_in)
    for _ in range(2):
        nxt = g_s[:]
        for i in range(1, n - 1):
            nxt[i] = 0.25 * g_s[i - 1] + 0.5 * g_s[i] + 0.25 * g_s[i + 1]
        g_s = nxt
    y_curb = [g_s[i] + curb_h for i in range(n)]
    y_mid = []
    y_out = []
    for i in range(n):
        px, pz, nx, nz = run[i]
        mx, mz = px + nx * (curb_w + (width - curb_w) * 0.5), pz + nz * (curb_w + (width - curb_w) * 0.5)
        ox, oz = px + nx * width, pz + nz * width
        # Keep paver apron flush with curb top, or slightly above rising terrain (never buried)
        ym = max(y_curb[i], float(scene.fsb.surface_y(mx, mz, mode="max_ground")) + 0.040)
        yo = max(y_curb[i], float(scene.fsb.surface_y(ox, oz, mode="max_ground")) + 0.040)
        y_mid.append(ym)
        y_out.append(yo)
    # Gently smooth y_mid/y_out so no jitter
    for arr in (y_mid, y_out):
        for _ in range(2):
            nxt = arr[:]
            for i in range(1, n - 1):
                nxt[i] = 0.25 * arr[i - 1] + 0.5 * arr[i] + 0.25 * arr[i + 1]
            arr[:] = nxt

    # Build cross-section rings per station
    rings = []
    for i in range(n):
        px, pz, nx, nz = run[i]
        yc = y_curb[i]
        ym = y_mid[i]
        yo = y_out[i]
        ox, oz = px + nx * width, pz + nz * width
        y_base_in = g_s[i] - 0.50
        y_base_out = g_out[i] - 0.50
        rings.append({
            "in_bot": (px + nx * (-0.05), y_base_in, pz + nz * (-0.05)),
            "riser_top": (px, yc - bev, pz),
            "bev_top": (px + nx * bev, yc, pz + nz * bev),
            "curb_out": (px + nx * curb_w, yc, pz + nz * curb_w),
            "mid": (px + nx * (curb_w + (width - curb_w) * 0.5), ym, pz + nz * (curb_w + (width - curb_w) * 0.5)),
            "out_top": (ox, yo, oz),
            "out_bot": (ox, y_base_out, oz),
        })

    def wq(p0, p1, p2, p3, mat, nx_ref, nz_ref, force_up=False):
        import ks094_c3_helpers as c3
        if force_up:
            c3.emit_wquad(scene, [p0, p1, p2, p3], mat, force_up=True)
        else:
            c3.emit_wquad(scene, [p0, p1, p2, p3], mat, nx_ref=nx_ref, nz_ref=nz_ref)

    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        nx = run[i][2]
        nz = run[i][3]
        # Road-side riser (faces road = -n)
        wq(r0["in_bot"], r1["in_bot"], r1["riser_top"], r0["riser_top"], mat_curb, -nx, -nz)
        # Bevel (up + road-side)
        wq(r0["riser_top"], r1["riser_top"], r1["bev_top"], r0["bev_top"], mat_curb, -nx, -nz)
        # Curb flat top
        wq(r0["bev_top"], r1["bev_top"], r1["curb_out"], r0["curb_out"], mat_curb, 0.0, 0.0, force_up=True)
        # Paver apron (two lateral strips)
        wq(r0["curb_out"], r1["curb_out"], r1["mid"], r0["mid"], paver, 0.0, 0.0, force_up=True)
        wq(r0["mid"], r1["mid"], r1["out_top"], r0["out_top"], paver, 0.0, 0.0, force_up=True)
        # Outer buried skirt
        wq(r0["out_top"], r1["out_top"], r1["out_bot"], r0["out_bot"], paver, nx, nz)
    # End caps
    for r, sgn in ((rings[0], -1.0), (rings[-1], 1.0)):
        wq(r["riser_top"], r["bev_top"], r["out_top"], (r["out_top"][0], r["in_bot"][1], r["out_top"][2]),
           mat_curb, 0.0, 0.0, force_up=True)


# ---------------------------------------------------------------------------
# Road markings (RM_* flush conforming decals)
# ---------------------------------------------------------------------------

def _road_y_at(scene, x, z):
    try:
        return float(scene.fsb.surface_y(x, z, mode="road"))
    except Exception:
        return float(scene.fsb.hgt_at(x, z))


def emit_rm_poly_quad(scene, pts_xz, mat="RM_WhiteMarkDE", lift=0.018, require_asphalt=True):
    """Emit an upward quad with per-vertex road_y + lift; skips if off asphalt or too steep."""
    import ks094_c3_helpers as c3
    if len(pts_xz) == 4:
        pts = list(pts_xz)
    elif len(pts_xz) == 3:
        pts = [pts_xz[0], pts_xz[1], pts_xz[2], pts_xz[2]]
    else:
        return 0
    if require_asphalt:
        if any(not scene.is_asphalt(qx, qz) for qx, qz in pts[:3]):
            return 0
        # also check centroid
        cx = sum(p[0] for p in pts) / 4.0
        cz = sum(p[1] for p in pts) / 4.0
        if not scene.is_asphalt(cx, cz):
            return 0
    ys = [_road_y_at(scene, qx, qz) for qx, qz in pts]
    if require_asphalt:
        if max(ys) - min(ys) > 0.085:
            return 0
    if len(pts_xz) == 3:
        wpts = [(pts[0][0], ys[0] + lift, pts[0][1]),
                (pts[1][0], ys[1] + lift, pts[1][1]),
                (pts[2][0], ys[2] + lift, pts[2][1])]
        c3.emit_wtri(scene, wpts, mat, 0.0, 0.0, smooth=False)
        return 1
    # check degenerate
    area = abs((pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0]))
    if area < 0.005:
        return 0
    wpts = [(pts[k][0], ys[k] + lift, pts[k][1]) for k in range(4)]
    # ensure upward winding via force_up
    lpts = [scene.to_local(*p) for p in wpts]
    a, b, c, d = lpts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    # In local coords X East, Y North, Z Up -> upward normal is +Z = e1x*e2y - e1y*e2x
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        lpts = [a, d, c, b]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return 1


def emit_rm_local_rect(scene, cx, cz, yaw_deg, u_long, v_lat, width, mat="RM_WhiteMarkDE", lift=0.018, require_asphalt=True):
    """Emit a stripe of given width centered at local-long position u_long, lateral v_lat, aligned to yaw."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw = width * 0.5
    corners = [
        (u_long - hw, v_lat - hw),
        (u_long + hw, v_lat - hw),
        (u_long + hw, v_lat + hw),
        (u_long - hw, v_lat + hw),
    ]
    pts = []
    for lu, lv in corners:
        # world coordinates: x along local u rotated by rad; v perpendicular
        pts.append((cx + lu * ca - lv * sa, cz + lu * sa + lv * ca))
    return emit_rm_poly_quad(scene, pts, mat=mat, lift=lift, require_asphalt=require_asphalt)


def add_rm_line(scene, p0, p1, width=0.14, mat="RM_WhiteMarkDE", solid=True, dash=2.2, gap=2.6, subdiv=2.0):
    """Conforming dashed or solid RM_ line along p0->p1 on asphalt."""
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.4:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    hw = width * 0.5
    quads = 0
    if solid:
        spans = [(0.0, L)]
    else:
        spans = []
        t = 0.0
        while t + 0.6 <= L:
            t1 = min(L, t + dash)
            if t1 - t > 0.6:
                spans.append((t, t1))
            t += dash + gap

    def emit_seg(ua, ub):
        nonlocal quads
        nl = max(1, int(math.ceil((ub - ua) / subdiv)))
        for k in range(nl):
            a = ua + (ub - ua) * k / nl
            b = ua + (ub - ua) * (k + 1) / nl
            pts = [
                (x0 + ux * a + vx * hw, z0 + uz * a + vz * hw),
                (x0 + ux * b + vx * hw, z0 + uz * b + vz * hw),
                (x0 + ux * b - vx * hw, z0 + uz * b - vz * hw),
                (x0 + ux * a - vx * hw, z0 + uz * a - vz * hw),
            ]
            quads += emit_rm_poly_quad(scene, pts, mat=mat)
    for ua, ub in spans:
        emit_seg(ua, ub)
    return quads


def add_rm_stopline(scene, cx, cz, heading_deg, half_width=2.8, thickness=0.40, mat="RM_WhiteMarkDE"):
    """Thick solid stop line perpendicular to travel heading_deg (0=east, 90=north)."""
    rad = math.radians(heading_deg)
    # travel direction
    fx, fz = math.cos(rad), -math.sin(rad)
    # perpendicular
    px, pz = -fz, fx
    quads = 0
    # split across width in 1.4m chunks for slope conformance
    nseg = max(1, int(math.ceil(2.0 * half_width / 1.4)))
    for k in range(nseg):
        va = -half_width + (2.0 * half_width) * k / nseg
        vb = -half_width + (2.0 * half_width) * (k + 1) / nseg
        pts = [
            (cx + px * va - fx * thickness * 0.5, cz + pz * va - fz * thickness * 0.5),
            (cx + px * vb - fx * thickness * 0.5, cz + pz * vb - fz * thickness * 0.5),
            (cx + px * vb + fx * thickness * 0.5, cz + pz * vb + fz * thickness * 0.5),
            (cx + px * va + fx * thickness * 0.5, cz + pz * va + fz * thickness * 0.5),
        ]
        quads += emit_rm_poly_quad(scene, pts, mat=mat)
    return quads


def add_rm_arrow(scene, cx, cz, heading_deg, length=3.0, shaft_w=0.22, head_w=0.82, head_len=0.95, mat="RM_WhiteMarkDE"):
    """Flush directional lane arrow (straight) oriented along heading_deg (0=East, 90=North)."""
    rad = math.radians(heading_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    px, pz = -fz, fx
    quads = 0

    def pt(u, v):
        return (cx + fx * u + px * v, cz + fz * u + pz * v)
    # shaft: split into 2 pieces along length
    u0 = -length * 0.5
    u1 = length * 0.5 - head_len
    for k in range(2):
        ua = u0 + (u1 - u0) * k / 2.0
        ub = u0 + (u1 - u0) * (k + 1) / 2.0
        quads += emit_rm_poly_quad(scene, [pt(ua, -shaft_w * 0.5), pt(ub, -shaft_w * 0.5),
                                           pt(ub, shaft_w * 0.5), pt(ua, shaft_w * 0.5)], mat=mat)
    # arrowhead: trapezoid base at u1 width head_w tapering to tip at length*0.5
    u_tip = length * 0.5
    u_mid = u1 + head_len * 0.42
    u_base = u1
    quads += emit_rm_poly_quad(scene, [pt(u_base, -head_w * 0.5), pt(u_mid, -head_w * 0.28),
                                       pt(u_mid, head_w * 0.28), pt(u_base, head_w * 0.5)], mat=mat)
    # tip triangle
    quads += emit_rm_poly_quad(scene, [pt(u_mid, -head_w * 0.28), pt(u_tip, 0.0), pt(u_mid, head_w * 0.28)], mat=mat)
    return quads


def add_parking_bay_markings(scene, cx, cz, yaw_deg, bays=3, bay_len=4.8, depth=2.25, mat="RM_BayWhiteDE",
                             require_asphalt=False, lift=0.016):
    """Painted curb-side parking bay lines: back line + stall dividers + end line.
    Works on off-asphalt parking pockets (terrain-conformed) or asphalt laybys."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw_l = bay_len * 0.5
    hw_d = depth * 0.5
    total_l = bays * bay_len
    quads = 0
    # Outer back line parallel to long axis
    nseg = max(1, int(math.ceil(total_l / 2.2)))
    for side in (-1.0, 1.0):
        for k in range(nseg):
            ua = -total_l * 0.5 + total_l * k / nseg
            ub = -total_l * 0.5 + total_l * (k + 1) / nseg
            pts = []
            for u, v in ((ua, side * hw_d - 0.05), (ub, side * hw_d - 0.05),
                         (ub, side * hw_d + 0.05), (ua, side * hw_d + 0.05)):
                wx = cx + u * ca - v * sa
                wz = cz + u * sa + v * ca
                if require_asphalt:
                    if not scene.is_asphalt(wx, wz):
                        pts = []
                        break
                    yy = _road_y_at(scene, wx, wz) + lift
                else:
                    if scene.is_asphalt(wx, wz):
                        pts = []
                        break
                    yy = max(float(scene.fsb.surface_y(wx, wz, mode="max_ground")), float(scene.fsb.hgt_at(wx, wz))) + lift
                pts.append((wx, yy, wz))
            if len(pts) == 4:
                lpts = [scene.to_local(*p) for p in pts]
                a, b, c, d = lpts
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
                if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                    lpts = [a, d, c, b]
                idxs = [scene.mesh.add_vert(*p) for p in lpts]
                scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                quads += 1
    # Stall divider ticks
    for b in range(bays + 1):
        u = -total_l * 0.5 + b * bay_len
        pts_xz = []
        for v in (-hw_d, 0.0, hw_d):
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            if require_asphalt:
                if not scene.is_asphalt(wx, wz):
                    pts_xz = []
                    break
            elif scene.is_asphalt(wx, wz):
                pts_xz = []
                break
            pts_xz.append((wx, wz))
        if len(pts_xz) == 3:
            for k in range(2):
                a, b2 = pts_xz[k], pts_xz[k + 1]
                dx, dz = b2[0] - a[0], b2[1] - a[1]
                L = math.hypot(dx, dz) or 1.0
                nx_, nz_ = -dz / L * 0.05, dx / L * 0.05
                quad = [(a[0] - nx_, a[1] - nz_), (b2[0] - nx_, b2[1] - nz_),
                        (b2[0] + nx_, b2[1] + nz_), (a[0] + nx_, a[1] + nz_)]
                if require_asphalt:
                    quads += emit_rm_poly_quad(scene, quad, mat=mat, lift=lift, require_asphalt=True)
                else:
                    ys = [max(float(scene.fsb.surface_y(qx, qz, mode="max_ground")), float(scene.fsb.hgt_at(qx, qz))) + lift for qx, qz in quad]
                    if max(ys) - min(ys) > 0.14:
                        continue
                    wpts = [(quad[i][0], ys[i], quad[i][1]) for i in range(4)]
                    lpts = [scene.to_local(*p) for p in wpts]
                    aa, bb, cc, dd = lpts
                    e1 = (bb[0] - aa[0], bb[1] - aa[1], bb[2] - aa[2])
                    e2 = (dd[0] - aa[0], dd[1] - aa[1], dd[2] - aa[2])
                    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                        lpts = [aa, dd, cc, bb]
                    idxs = [scene.mesh.add_vert(*p) for p in lpts]
                    scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                    quads += 1
    return quads


# ---------------------------------------------------------------------------
# Improved chain-link alpha-MASK fence builder (plus wood/picket)
# ---------------------------------------------------------------------------

def _build_fence_c4(scene, a, b, style="wood", height=1.05, seed=1):
    import ks094_c3_helpers as c3
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    ux, uz = dx / L, dz / L
    yaw = math.atan2(uz, ux)
    span = 2.35 if style != "chainlink" else 2.55
    nspans = max(2, int(round(L / span)))
    span_l = L / nspans
    gys = []
    for i in range(nspans + 1):
        t = i * span_l
        px, pz = a[0] + ux * t, a[1] + uz * t
        gys.append(float(scene.fsb.hgt_at(px, pz)))
    gate_span = nspans // 2
    if style == "chainlink":
        post_mat = "ChainLinkMeshDE"
        rail_mat = "GalvSteelDE"
        post_w = 0.062
        post_h = 1.28
        mesh_mat = "ChainLinkMeshDE"
    elif style == "picket":
        post_mat = "TimberLightDE"
        rail_mat = "TimberLightDE"
        post_w = 0.11
        post_h = height + 0.12
    else:
        post_mat = "TimberLightDE"
        rail_mat = "TimberLightDE"
        post_w = 0.11
        post_h = height + 0.10
    for i in range(nspans + 1):
        t = i * span_l
        px, pz = a[0] + ux * t, a[1] + uz * t
        gy = gys[i]
        is_gatepost = (i == gate_span or i == gate_span + 1)
        if is_gatepost:
            pw = 0.15 if style != "chainlink" else 0.08
            add_box = c3.add_box8
            pm = post_mat if style != "chainlink" else "GalvSteelDE"
            add_box(scene, px, pz, gy - 0.35, gy + post_h + 0.20, pw, pw, pm, yaw=yaw)
            add_box(scene, px, pz, gy + post_h + 0.20, gy + post_h + 0.27, pw + 0.06, pw + 0.06, pm, yaw=yaw)
        else:
            pm = post_mat if style != "chainlink" else "GalvSteelDE"
            c3.add_box8(scene, px, pz, gy - 0.35, gy + post_h, post_w, post_w, pm, yaw=yaw)

    def emit_mesh_panel(x0, z0, y0a, y0b, x1, z1, y1a, y1b, h_total=1.18, uv_w=0.45):
        # Panel vertical quad between (x0,z0) and (x1,z1) from y_bottom to y_bottom+h_total
        px_len = math.hypot(x1 - x0, z1 - z0)
        nx_, nz_ = -(z1 - z0) / max(px_len, 1e-4), (x1 - x0) / max(px_len, 1e-4)
        p00 = scene.to_local(x0, y0a + 0.08, z0)
        p10 = scene.to_local(x1, y1a + 0.08, z1)
        p11 = scene.to_local(x1, y1b, z1)
        p01 = scene.to_local(x0, y0b, z0)
        u_tile = max(1.0, round(px_len / uv_w))
        v_tile = max(1.5, round(h_total / uv_w))
        idxs = [scene.mesh.add_vert(*p) for p in (p00, p10, p11, p01)]
        scene.mesh.add_face(idxs, mesh_mat, uvs=[(0.0, 0.0), (u_tile, 0.0), (u_tile, v_tile), (0.0, v_tile)], smooth=False)
        # back face (double-sided for shading robustness)
        idxs2 = [scene.mesh.add_vert(*p) for p in (p10, p00, p01, p11)]
        scene.mesh.add_face(idxs2, mesh_mat, uvs=[(0.0, 0.0), (u_tile, 0.0), (u_tile, v_tile), (0.0, v_tile)], smooth=False)

    # Gate leaf
    g0t = gate_span * span_l
    g1t = (gate_span + 1) * span_l
    gy0, gy1 = gys[gate_span], gys[gate_span + 1]
    gx0, gz0 = a[0] + ux * g0t, a[1] + uz * g0t
    gx1, gz1 = a[0] + ux * g1t, a[1] + uz * g1t
    if style == "chainlink":
        for lv in (0.12, 0.70, 1.24):
            c3.add_beam(scene, (gx0, gy0 + lv, gz0), (gx1, gy1 + lv, gz1), 0.032, 0.032, rail_mat)
        emit_mesh_panel(gx0, gz0, gy0, gy0 + 1.22, gx1, gz1, gy1, gy1 + 1.22, h_total=1.12)
        c3.add_beam(scene, (gx0, gy0 + 0.16, gz0), (gx1, gy1 + 1.14, gz1), 0.028, 0.028, rail_mat)
        c3.add_beam(scene, (gx0, gy0 + 0.50, gz0), (gx1, gy1 + 0.50, gz1), 0.022, 0.022, rail_mat)
    else:
        for lv in (0.24, 0.78):
            c3.add_beam(scene, (gx0, gy0 + lv, gz0), (gx1, gy1 + lv, gz1), 0.045, 0.09, rail_mat)
        c3.add_beam(scene, (gx0, gy0 + 0.28, gz0), (gx1, gy1 + 0.74, gz1), 0.035, 0.06, rail_mat)
        nsl = max(2, int(round((g1t - g0t) / 0.34)))
        for k in range(1, nsl):
            tt = g0t + (g1t - g0t) * k / float(nsl)
            gy_t = gy0 + (gy1 - gy0) * (k / float(nsl))
            px, pz = a[0] + ux * tt, a[1] + uz * tt
            c3.add_box8(scene, px, pz, gy_t + 0.18, gy_t + height - 0.05, 0.07, 0.022, rail_mat, yaw=yaw)

    for i in range(nspans):
        if i == gate_span:
            continue
        t0, t1 = i * span_l, (i + 1) * span_l
        x0, z0 = a[0] + ux * t0, a[1] + uz * t0
        x1, z1 = a[0] + ux * t1, a[1] + uz * t1
        gy0, gy1 = gys[i], gys[i + 1]
        if style == "chainlink":
            for lv in (0.12, 0.70, 1.24):
                c3.add_beam(scene, (x0, gy0 + lv, z0), (x1, gy1 + lv, z1), 0.032, 0.032, rail_mat)
            emit_mesh_panel(x0, z0, gy0, gy0 + 1.22, x1, z1, gy1, gy1 + 1.22, h_total=1.12)
        else:
            for lv in (0.44, 0.86):
                c3.add_beam(scene, (x0, gy0 + lv, z0), (x1, gy1 + lv, z1), 0.035, 0.085, rail_mat)
            if style == "picket":
                nsl = max(2, int(round(span_l / 0.32)))
                for k in range(1, nsl):
                    tt = k / float(nsl)
                    px = x0 + (x1 - x0) * tt
                    pz = z0 + (z1 - z0) * tt
                    gy_t = gy0 + (gy1 - gy0) * tt
                    c3.add_box8(scene, px, pz, gy_t + 0.18, gy_t + height - 0.04, 0.065, 0.022, rail_mat, yaw=yaw)


def add_garden_fence_c4(scene, seg, style="wood", height=1.05, seed=1, prefer_yard_side=True):
    import ks094_c3_helpers as c3
    (x0, z0), (x1, z1) = seg
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    offsets = [0.0, 0.85, -0.85, 1.35, -1.35, 1.95, -1.95]
    if prefer_yard_side:
        def side_dist(sgn):
            dmin = 99.0
            for t in (0.2, 0.5, 0.8):
                mx, mz = x0 + dx * t + nx * 0.85 * sgn, z0 + dz * t + nz * 0.85 * sgn
                dd = 0.0
                while dd < 4.0 and not scene.is_asphalt(mx + nx * sgn * dd, mz + nz * sgn * dd):
                    dd += 0.15
                dmin = min(dmin, dd)
            return dmin
        if side_dist(-1.0) > side_dist(1.0):
            offsets = [0.0, -0.85, 0.85, -1.35, 1.35, -1.95, 1.95]
    for off in offsets:
        pa = (x0 + nx * off, z0 + nz * off)
        pb = (x1 + nx * off, z1 + nz * off)
        if not c3._line_clear(scene, pa, pb, clear_r=0.26):
            continue
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            _build_fence_c4(scene, pa, pb, style=style, height=height, seed=seed)
        except Exception as e:
            print("fence c4 warn:", e)
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        if c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            return True
        c3._rollback_c3(scene, v0, f0, cp0)
    return False


# ---------------------------------------------------------------------------
# Orientation-selective roof skylights + south/SE/SW solar PV
# ---------------------------------------------------------------------------

def add_roof_skylights_and_solar_v2(scene, bh, idx, area, roof, n_edges, allow_solar=True, allow_skylight=True):
    """South/SE/SW-only solar PV (horizontal eave normal nz >= 0.62, no N/E/W panels)
    and non-north skylights, using flush conforming quads."""
    import ks094_c3_helpers as c3
    if roof not in ("gable", "hip") or n_edges != 4:
        return
    if area < 32.0 or area > 560.0:
        return
    sls = c3._roof_slope_info(bh)
    if not sls:
        return
    south = max(sls, key=lambda sl: sl["fr"]["nz"])
    has_solar = False
    # Strictly true south/SE/SW roof slopes (within ~52 deg of due south) and deterministic selection
    if allow_solar and (south["fr"]["nz"] >= 0.62) and (south["D"] >= 5.0) and (south["L"] >= 6.2) and (idx % 2 == 0):
        L = south["L"]
        D = south["D"]
        n_cols = 3 if L >= 10.0 else 2
        pw, gap = 1.18, 0.10
        tot_w = n_cols * pw + (n_cols - 1) * gap
        if tot_w <= L - 1.5:
            u0 = 0.5 * L - 0.5 * tot_w
            d0 = max(0.8, D * 0.24)
            ph = min(1.12, D * 0.20)
            d1 = d0 + ph
            if d1 < 0.5 * D - 0.15:
                for c in range(n_cols):
                    ua = u0 + c * (pw + gap)
                    ub = ua + pw
                    p00 = c3._slope_pt(south, ua, d0, 0.10)
                    p10 = c3._slope_pt(south, ub, d0, 0.10)
                    p11 = c3._slope_pt(south, ub, d1, 0.17)
                    p01 = c3._slope_pt(south, ua, d1, 0.17)
                    c3.emit_up_quad(scene, [p00, p10, p11, p01], "FurnDE_SolarPanel", uv_rect=(0.0, 0.0, 1.0, 1.0))
                for dd in (d0 + 0.16, d1 - 0.16):
                    pA = c3._slope_pt(south, u0 - 0.05, dd, 0.055)
                    pB = c3._slope_pt(south, u0 + tot_w + 0.05, dd, 0.055)
                    c3.add_beam(scene, pA, pB, 0.045, 0.045, "GalvSteelDE")
                has_solar = True
    if not allow_skylight:
        return
    if (not has_solar and idx % 3 == 2) or (has_solar and idx % 2 == 0):
        return
    # pick a non-north slope for skylight (south/east/west)
    cand_sls = [s for s in sls if s["fr"]["nz"] > -0.12]
    if not cand_sls:
        return
    sl = cand_sls[(idx // 3) % len(cand_sls)]
    L = sl["L"]
    D = sl["D"]
    if L < 5.2 or D < 4.2:
        return
    frac_u = (0.34, 0.50, 0.66)[(idx * 7) % 3]
    uc = L * frac_u
    sw, sh = 0.72, 1.02
    d_c = D * 0.28 + (idx % 3) * 0.14
    if d_c + sh * 0.5 >= 0.5 * D - 0.12:
        return
    d0 = d_c - sh * 0.5
    d1 = d_c + sh * 0.5
    u0 = max(0.6, uc - sw * 0.5)
    u1 = min(L - 0.6, uc + sw * 0.5)
    if u1 - u0 < 0.45:
        return
    f00 = c3._slope_pt(sl, u0 - 0.08, d0 - 0.09, 0.032)
    f10 = c3._slope_pt(sl, u1 + 0.08, d0 - 0.09, 0.032)
    f11 = c3._slope_pt(sl, u1 + 0.08, d1 + 0.09, 0.032)
    f01 = c3._slope_pt(sl, u0 - 0.08, d1 + 0.09, 0.032)
    c3.emit_up_quad(scene, [f00, f10, f11, f01], "GalvSteelDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    g00 = c3._slope_pt(sl, u0, d0, 0.045)
    g10 = c3._slope_pt(sl, u1, d0, 0.045)
    g11 = c3._slope_pt(sl, u1, d1, 0.045)
    g01 = c3._slope_pt(sl, u0, d1, 0.045)
    c3.emit_up_quad(scene, [g00, g10, g11, g01], "THA7WindowAtlasDE", uv_rect=(0.06, 0.08, 0.44, 0.88))


# ---------------------------------------------------------------------------
# Custom colored canvas awnings + fix Freibad footprint
# ---------------------------------------------------------------------------

def add_colored_awning(scene, fr, u0, u1, y_top, depth=0.95, drop=0.36, valance=0.14,
                       mat="AwningGreenDE", max_try_depth=0.95):
    """Emit sloped fabric awning with underside & hanging valance; reduces depth/stays off asphalt."""
    import ks094_c3_helpers as c3
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    for dep in (depth, depth * 0.72, depth * 0.50, depth * 0.32):
        # verify outer edge vertices off GM_ASPHALT
        ok = True
        for u in (u0 + 0.02, u0 + 0.08, 0.25 * u0 + 0.75 * u1, 0.5 * (u0 + u1), 0.75 * u0 + 0.25 * u1, u1 - 0.08, u1 - 0.02):
            for dd in (dep + 0.06, dep * 0.55):
                px = p0x + ux * u + nx * dd
                pz = p0z + uz * u + nz * dd
                if scene.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        d_in = 0.08
        p0 = (p0x + ux * u0 + nx * d_in, y_top, p0z + uz * u0 + nz * d_in)
        p1 = (p0x + ux * u1 + nx * d_in, y_top, p0z + uz * u1 + nz * d_in)
        y_lo = y_top - drop
        p2 = (p0x + ux * u1 + nx * (d_in + dep), y_lo, p0z + uz * u1 + nz * (d_in + dep))
        p3 = (p0x + ux * u0 + nx * (d_in + dep), y_lo, p0z + uz * u0 + nz * (d_in + dep))
        # top fabric (faces up + outward)
        c3.emit_wquad(scene, [p0, p1, p2, p3], mat, nx_ref=nx, nz_ref=nz)
        # underside (reverse winding)
        c3.emit_wquad(scene, [p3, p2, p1, p0], mat, nx_ref=-nx, nz_ref=-nz)
        # front valance
        p2v = (p2[0], y_lo - valance, p2[2])
        p3v = (p3[0], y_lo - valance, p3[2])
        c3.emit_wquad(scene, [p3, p2, p2v, p3v], mat, nx_ref=nx, nz_ref=nz)
        c3.emit_wquad(scene, [p3v, p2v, p2, p3], mat, nx_ref=-nx, nz_ref=-nz)
        # side cheek triangles
        try:
            tri_a = scene.to_local(p0[0], p0[1], p0[2])
            tri_b = scene.to_local(p3[0], p3[1], p3[2])
            tri_c = scene.to_local(p3v[0], p3v[1], p3v[2])
            scene.mesh.add_tri_world(tri_a, tri_b, tri_c, mat, uvs=[(0, 0), (1, 0.4), (0, 0.4)])
            scene.mesh.add_tri_world(scene.to_local(*p1), scene.to_local(*p2v), scene.to_local(*p2), mat, uvs=[(0, 0), (0, 0.4), (1, 0.4)])
        except Exception:
            pass
        return True
    return False


# ---------------------------------------------------------------------------
# Rear-yard garden sets: shed + patio + stepping-stone path + raised beds / laundry
# ---------------------------------------------------------------------------

def _yard_spot_clear(scene, wx, wz, r=2.8, bld_polys=None, min_road=3.5):
    import ks094_c3_helpers as c3
    # margin sample rubber-stamp
    for rad in (0.8, r):
        for k in range(12):
            ang = k * math.pi / 6.0
            px, pz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (1506.0 <= px <= 2594.0 and -10694.0 <= pz <= -9556.0):
                return False
            if scene.is_asphalt(px, pz):
                return False
            if bld_polys:
                for bx0, bx1, bz0, bz1, poly in bld_polys:
                    if bx0 - 1.2 <= px <= bx1 + 1.2 and bz0 - 1.2 <= pz <= bz1 + 1.2:
                        if point_in_poly(px, pz, poly) or any(
                            math.hypot(px - poly[j][0], pz - poly[j][1]) < 2.2 for j in range(len(poly))
                        ):
                            return False
    # check road clearance ring
    for k in range(12):
        ang = k * math.pi / 6.0
        if scene.is_asphalt(wx + min_road * math.cos(ang), wz + min_road * math.sin(ang)):
            return False
    # elevation variation over 5x4 footprint
    ys = []
    for dx, dz in ((0, 0), (2.2, 0), (-2.2, 0), (0, 1.8), (0, -1.8), (2.0, 1.5), (-2.0, -1.5)):
        ys.append(float(scene.fsb.hgt_at(wx + dx, wz + dz)))
    if max(ys) - min(ys) > 2.8:
        return False
    return True


def build_yard_set(scene, wx, wz, yaw, seed=1, style="shed"):
    """Build a compact lived-in backyard set: timber shed + patio + stepping stones + beds/laundry."""
    import ks094_c3_helpers as c3
    rng = random.Random(seed)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def l2w(lu, lv):
        return (wx + lu * ca - lv * sa, wz + lu * sa + lv * ca)

    # 1) Patio slab 3.4 x 2.4 (terrain-conforming grid 2x2, buried border)
    py_wx, py_wz = l2w(0.0, 0.0)
    p_xs = [-1.7, 0.0, 1.7]
    p_zs = [-1.2, 0.0, 1.2]
    grid_y = []
    for iz, lv in enumerate(p_zs):
        row = []
        for lu in p_xs:
            gx, gz = l2w(lu, lv)
            row.append(float(scene.fsb.hgt_at(gx, gz)) + 0.038)
        grid_y.append(row)
    for ix in range(2):
        for iz in range(2):
            q = []
            for (lu, lv) in ((p_xs[ix], p_zs[iz]), (p_xs[ix + 1], p_zs[iz]), (p_xs[ix + 1], p_zs[iz + 1]), (p_xs[ix], p_zs[iz + 1])):
                gx, gz = l2w(lu, lv)
                yy = grid_y[iz if lu == p_xs[ix] else iz + 1][ix if lv == p_zs[iz] else ix + 1]
                q.append((gx, yy, gz))
            # simpler: direct lookup
            yy0 = grid_y[iz][ix]
            yy1 = grid_y[iz][ix + 1]
            yy2 = grid_y[iz + 1][ix + 1]
            yy3 = grid_y[iz + 1][ix]
            gx0, gz0 = l2w(p_xs[ix], p_zs[iz])
            gx1, gz1 = l2w(p_xs[ix + 1], p_zs[iz])
            gx2, gz2 = l2w(p_xs[ix + 1], p_zs[iz + 1])
            gx3, gz3 = l2w(p_xs[ix], p_zs[iz + 1])
            c3.emit_wquad(scene, [(gx0, yy0, gz0), (gx1, yy1, gz1), (gx2, yy2, gz2), (gx3, yy3, gz3)],
                          "PatioSlabDE", force_up=True)
    # patio edge coping skirt (buried)
    for (lu0, lv0, lu1, lv1, sgn) in (
        (-1.7, -1.2, 1.7, -1.2, -1), (1.7, 1.2, -1.7, 1.2, 1),
        (-1.7, 1.2, -1.7, -1.2, -1), (1.7, -1.2, 1.7, 1.2, 1),
    ):
        a = l2w(lu0, lv0)
        b = l2w(lu1, lv1)
        ya = float(scene.fsb.hgt_at(a[0], a[1])) + 0.04
        yb = float(scene.fsb.hgt_at(b[0], b[1])) + 0.04
        # outward normal from patio center
        mx, mz = 0.5 * (a[0] + b[0]) - wx, 0.5 * (a[1] + b[1]) - wz
        ml = math.hypot(mx, mz) or 1.0
        nx_, nz_ = mx / ml, mz / ml
        c3.emit_wquad(scene, [(a[0], ya - 0.22, a[1]), (b[0], yb - 0.22, b[1]), (b[0], yb, b[1]), (a[0], ya, a[1])],
                      "PatioSlabDE", nx_ref=nx_, nz_ref=nz_)

    # 2) Timber garden shed placed at local (+2.6, +0.3) or behind patio
    shx, shz = l2w(2.9, 0.2)
    sh_corners = [l2w(2.9 - 1.15, 0.2 - 0.85), l2w(2.9 + 1.15, 0.2 - 0.85),
                  l2w(2.9 + 1.15, 0.2 + 0.85), l2w(2.9 - 1.15, 0.2 + 0.85)]
    s_gmin = min(float(scene.fsb.hgt_at(q[0], q[1])) for q in sh_corners)
    s_gmax = max(float(scene.fsb.hgt_at(q[0], q[1])) for q in sh_corners)
    y_s0 = s_gmin - 0.35
    y_s1 = s_gmax + 2.05
    c3.add_box8(scene, shx, shz, y_s0, y_s1, 2.30, 1.70, "ShedWoodDE", yaw=yaw, skip_bottom=False)
    # mono-pitch shed roof slab (overhang 0.18)
    y_roof_hi = y_s1 + 0.45
    r0a = l2w(2.9 - 1.35, 0.2 - 1.05)
    r1a = l2w(2.9 + 1.35, 0.2 - 1.05)
    r2a = l2w(2.9 + 1.35, 0.2 + 1.05)
    r3a = l2w(2.9 - 1.35, 0.2 + 1.05)
    c3.emit_wquad(scene, [(r0a[0], y_s1 + 0.06, r0a[1]), (r1a[0], y_s1 + 0.06, r1a[1]),
                          (r2a[0], y_roof_hi, r2a[1]), (r3a[0], y_roof_hi, r3a[1])],
                  "ShedRoofFeltDE", force_up=True)
    # roof gable cheek triangles
    c3.emit_wtri(scene, [(r0a[0], y_s1 + 0.06, r0a[1]), (r3a[0], y_s1 + 0.06, r3a[1]), (r3a[0], y_roof_hi, r3a[1])],
                 "ShedWoodDE", nx_ref=-sa, nz_ref=ca)
    c3.emit_wtri(scene, [(r1a[0], y_s1 + 0.06, r1a[1]), (r2a[0], y_roof_hi, r2a[1]), (r2a[0], y_s1 + 0.06, r2a[1])],
                 "ShedWoodDE", nx_ref=sa, nz_ref=-ca)
    # shed door + tiny window on front face (local -Z side facing patio)
    door_pts = [l2w(2.9 - 0.42, 0.2 - 0.86), l2w(2.9 + 0.10, 0.2 - 0.86),
                l2w(2.9 + 0.10, 0.2 - 0.86), l2w(2.9 - 0.42, 0.2 - 0.86)]
    d0 = l2w(2.9 - 0.42, 0.2 - 0.875)
    d1 = l2w(2.9 - 0.02, 0.2 - 0.875)
    c3.emit_wquad(scene, [(d0[0], y_s1 - 1.65, d0[1]), (d1[0], y_s1 - 1.65, d1[1]),
                          (d1[0], y_s1 - 0.10, d1[1]), (d0[0], y_s1 - 0.10, d0[1])],
                  "TimberDarkDE", nx_ref=-sa, nz_ref=ca)

    # 3) Stepping-stone path from patio toward shed / yard edge
    path_len = 4
    for k in range(path_len):
        lu = -2.9 - k * 0.95
        lv = (k % 2) * 0.35 - 0.15
        px, pz = l2w(lu, lv)
        if scene.is_asphalt(px, pz):
            break
        gy_p = float(scene.fsb.hgt_at(px, pz))
        c3.add_box8(scene, px, pz, gy_p - 0.12, gy_p + 0.035, 0.72, 0.52, "PatioSlabDE", yaw=yaw + 0.08 * (k - 1), skip_bottom=False)

    # 4) Raised vegetable bed or rotary laundry line
    if style == "laundry":
        # 2 posts + crossbar + clothes lines & laundry cloths at local (-1.2, 2.4)
        lx0, lz0 = l2w(-1.4, 2.2)
        lx1, lz1 = l2w(1.4, 2.2)
        gy0 = float(scene.fsb.hgt_at(lx0, lz0))
        gy1 = float(scene.fsb.hgt_at(lx1, lz1))
        c3.add_box8(scene, lx0, lz0, gy0 - 0.3, gy0 + 1.85, 0.08, 0.08, "GalvSteelDE", yaw=yaw)
        c3.add_box8(scene, lx1, lz1, gy1 - 0.3, gy1 + 1.85, 0.08, 0.08, "GalvSteelDE", yaw=yaw)
        for off in (0.0, 0.35, 0.70):
            c3.add_beam(scene, (lx0, gy0 + 1.72, lz0 + off * 0.0), (lx1, gy1 + 1.72, lz1 + off * 0.0), 0.025, 0.025, "GalvSteelDE")
        # hanging laundry cloths
        cloth_mats = ["LaundryWhiteDE", "LaundryBlueDE", "LaundryRedDE", "LaundryWhiteDE"]
        for k in range(4):
            t = 0.2 + 0.2 * k
            cx_l = lx0 + (lx1 - lx0) * t
            cz_l = lz0 + (lz1 - lz0) * t
            gy_l = gy0 + (gy1 - gy0) * t
            cm = cloth_mats[k % len(cloth_mats)]
            c3.emit_wquad(scene, [(cx_l - 0.28 * ca, gy_l + 1.70, cz_l - 0.28 * sa),
                                  (cx_l + 0.28 * ca, gy_l + 1.70, cz_l + 0.28 * sa),
                                  (cx_l + 0.28 * ca, gy_l + 1.18, cz_l + 0.28 * sa),
                                  (cx_l - 0.28 * ca, gy_l + 1.18, cz_l - 0.28 * sa)],
                          cm, nx_ref=-sa, nz_ref=ca)
    else:
        # Raised vegetable bed 2.0 x 0.9, height 0.34 with dark soil top + green foliage row
        bx, bz = l2w(-1.2, 2.2)
        gy_b = min(float(scene.fsb.hgt_at(*l2w(-1.2 + u, 2.2 + v))) for u in (-1.0, 1.0) for v in (-0.45, 0.45))
        c3.add_box8(scene, bx, bz, gy_b - 0.20, gy_b + 0.34, 2.05, 0.92, "ShedWoodDE", yaw=yaw, skip_bottom=False)
        c3.add_box8(scene, bx, bz, gy_b + 0.28, gy_b + 0.335, 1.85, 0.74, "GardenSoilDE", yaw=yaw, skip_bottom=False)
        # low leafy greens cards
        for k in range(4):
            lu = -0.70 + 0.46 * k
            px, pz = l2w(-1.2 + lu, 2.2)
            c_loc = scene.to_local(px, gy_b + 0.52, pz)
            yaw_f = rng.uniform(0, math.tau)
            scene.add_foliage_card(c_loc, (math.cos(yaw_f), math.sin(yaw_f), 0.0), (0.0, 0.0, 1.0), 0.26, 0.22,
                                   mat_name="BotanicalLeafMaskDE")
    return True


def add_yard_amenities(scene, rect, bld_polys, seed=400, max_sets=5, min_sep=24.0):
    """Scatter lived-in backyard sets (shed + patio + path + beds/laundry) across clear yards."""
    import ks094_c3_helpers as c3
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_sets = 0
    tries = 0
    while n_sets < max_sets and tries < 320:
        tries += 1
        wx = rng.uniform(x0 + 6.0, x1 - 6.0)
        wz = rng.uniform(z0 + 6.0, z1 - 6.0)
        # keep residential yards band away from distant forest north
        if wz < -10040.0:
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < min_sep for p in placed):
            continue
        if not _yard_spot_clear(scene, wx, wz, r=3.4, bld_polys=bld_polys, min_road=3.2):
            continue
        yaw = rng.uniform(0.0, math.tau)
        style = "laundry" if (n_sets % 2 == 1) else "raised"
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            build_yard_set(scene, wx, wz, yaw, seed=seed + n_sets * 17, style=style)
        except Exception as e:
            print("yard set warn:", e)
            c3._rollback_c3(scene, v0, f0, cp0)
            continue
        if c3._check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            placed.append((wx, wz))
            n_sets += 1
        else:
            c3._rollback_c3(scene, v0, f0, cp0)
    return n_sets


# ---------------------------------------------------------------------------
# Forest understory shrub clusters + Erlenloch trail furniture
# ---------------------------------------------------------------------------

def add_shrub_cluster(scene, wx, wz, seed=1, height=1.25, spread=0.55):
    """Compact multi-card understory shrub grounded below local terrain (0 levitation)."""
    rng = random.Random(seed)
    gy = float(scene.fsb.hgt_at(wx, wz))
    n_cards = rng.randint(4, 6)
    for k in range(n_cards):
        ang = rng.uniform(0, math.tau)
        ox = rng.uniform(-spread, spread) * 0.65
        oz = rng.uniform(-spread, spread) * 0.65
        h = height * rng.uniform(0.72, 1.15)
        half_u = 0.46 * rng.uniform(0.85, 1.25)
        half_v = h * 0.5 + 0.12
        cy = gy + h * 0.5 - 0.14
        c_loc = scene.to_local(wx + ox, cy, wz + oz)
        # mostly upright card with subtle lean; bottom remains below terrain
        yaw_u = ang
        u_vec = (math.cos(yaw_u), math.sin(yaw_u), rng.uniform(-0.16, 0.16))
        v_vec = (-math.sin(yaw_u) * 0.18, math.cos(yaw_u) * 0.18, 0.96)
        mat_c = "BotanicalLeafMaskDE" if (k % 3 != 0) else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_loc, u_vec, v_vec, half_u, half_v, mat_name=mat_c)


def add_understory_scatter(scene, rect, bld_polys, count=40, seed=800, min_bld_dist=9.0):
    """Deterministically scatter understory shrub clusters off asphalt & away from buildings."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    n_ok = 0
    tries = 0
    while n_ok < count and tries < count * 35:
        tries += 1
        wx = rng.uniform(x0 + 5.0, x1 - 5.0)
        wz = rng.uniform(z0 + 5.0, z1 - 5.0)
        if scene.is_asphalt(wx, wz):
            continue
        # ensure 1.0m road clearance
        bad = False
        for k in range(6):
            aa = k * math.pi / 3.0
            if scene.is_asphalt(wx + 1.2 * math.cos(aa), wz + 1.2 * math.sin(aa)):
                bad = True
                break
        if bad:
            continue
        if bld_polys:
            for bx0, bx1, bz0, bz1, poly in bld_polys:
                if bx0 - min_bld_dist <= wx <= bx1 + min_bld_dist and bz0 - min_bld_dist <= wz <= bz1 + min_bld_dist:
                    if point_in_poly(wx, wz, poly) or any(
                        math.hypot(wx - poly[j][0], wz - poly[j][1]) < min_bld_dist for j in range(len(poly))
                    ):
                        bad = True
                        break
                if bad:
                    break
        if bad:
            continue
        if any(math.hypot(wx - p[0], wz - p[1]) < 4.5 for p in placed):
            continue
        try:
            add_shrub_cluster(scene, wx, wz, seed=seed * 3 + n_ok * 19, height=rng.uniform(0.95, 1.55), spread=0.62)
            placed.append((wx, wz))
            n_ok += 1
        except Exception:
            continue
    return n_ok


def add_trail_signpost(scene, wx, wz, labels=("ERLENLOCH", "SANDWEG"), yaw=0.0, height=2.45):
    """Wooden Wanderweg signpost with directional plank boards."""
    import ks094_c3_helpers as c3
    gy = float(scene.fsb.hgt_at(wx, wz))
    c3.add_box8(scene, wx, wz, gy - 0.35, gy + height, 0.13, 0.13, "TimberDarkDE", yaw=yaw)
    # top cap
    c3.add_box8(scene, wx, wz, gy + height, gy + height + 0.08, 0.19, 0.19, "TimberLightDE", yaw=yaw)
    for k, lb in enumerate(labels):
        yb = gy + height - 0.30 - k * 0.36
        side = 1.0 if (k % 2 == 0) else -1.0
        key = scene.mat_bank.make_shop_sign_tex(lb, bg_rgb=(112, 78, 36), fg_rgb=(248, 244, 230))
        # board extends sideways from post
        bx = wx + math.cos(yaw + math.pi * 0.5) * side * 0.52
        bz = wz + math.sin(yaw + math.pi * 0.5) * side * 0.52
        c3.add_box8(scene, bx, bz, yb - 0.04, yb + 0.21, 0.92, 0.045, "TimberLightDE", yaw=yaw + (0.0 if side > 0 else math.pi), skip_bottom=False)
        # text face front & back
        tx, tz = math.cos(yaw), math.sin(yaw)
        nx_, nz_ = -tz, tx
        for sgn in (-1.0, 1.0):
            o = 0.028 * sgn
            p0 = (bx - 0.42 * tx + nx_ * o, yb, bz - 0.42 * tz + nz_ * o)
            p1 = (bx + 0.42 * tx + nx_ * o, yb, bz + 0.42 * tz + nz_ * o)
            p2 = (bx + 0.42 * tx + nx_ * o, yb + 0.18, bz + 0.42 * tz + nz_ * o)
            p3 = (bx - 0.42 * tx + nx_ * o, yb + 0.18, bz - 0.42 * tz + nz_ * o)
            c3.emit_wquad(scene, [p0, p1, p2, p3], key, nx_ref=nx_ * sgn, nz_ref=nz_ * sgn, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def add_trail_barrier(scene, a, b, style="timber"):
    """Wooden forest trail gate/barrier (Schranke) between two posts."""
    import ks094_c3_helpers as c3
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    yaw = math.atan2(dz, dx)
    ca, cz_ = float(a[0]), float(a[1])
    xa, za = a[0] - dx * 0.35, a[1] - dz * 0.35
    xb, zb = b[0] + dx * 0.35, b[1] + dz * 0.35
    for px, pz in ((xa, za), (xb, zb)):
        gy = float(scene.fsb.hgt_at(px, pz))
        c3.add_box8(scene, px, pz, gy - 0.4, gy + 1.25, 0.18, 0.18, "TimberDarkDE", yaw=yaw, skip_bottom=False)
    g0 = float(scene.fsb.hgt_at(a[0], a[1]))
    g1 = float(scene.fsb.hgt_at(b[0], b[1]))
    for lv in (0.55, 0.95):
        c3.add_beam(scene, (a[0], g0 + lv, a[1]), (b[0], g1 + lv, b[1]), 0.07, 0.14, "TimberLightDE")
    # diagonal brace
    c3.add_beam(scene, (a[0], g0 + 0.58, a[1]), (b[0], g1 + 0.92, b[1]), 0.05, 0.09, "TimberLightDE")


# ---------------------------------------------------------------------------
# Auto garden hedges/fences along secondary lanes (closes gaps)
# ---------------------------------------------------------------------------

def auto_hedges_fences(scene, streets_osm, rect, bld_polys, seed=900, max_hedges=4, max_fences=3):
    """Scan residential lanes inside rect and place terrain-draped hedges & alpha chain-link/wood fences
    in gaps strictly off asphalt and buildings."""
    import ks094_c3_helpers as c3
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    n_h = 0
    n_f = 0
    cand_streets = []
    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("residential", "unclassified", "service"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if not (x0 + 8.0 <= a[0] <= x1 - 8.0 and z0 + 8.0 <= a[1] <= z1 - 8.0):
                continue
            if not (x0 + 8.0 <= b[0] <= x1 - 8.0 and z0 + 8.0 <= b[1] <= z1 - 8.0):
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 12.0:
                continue
            cand_streets.append((a, b, L))
    rng.shuffle(cand_streets)
    for a, b, L in cand_streets:
        if n_h >= max_hedges and n_f >= max_fences:
            break
        dx, dz = b[0] - a[0], b[1] - a[1]
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # try several offsets along lane, both sides, run length 12-16m
        for t_start in (0.18, 0.42, 0.62):
            if n_h >= max_hedges and n_f >= max_fences:
                break
            run_l = min(14.0, L * 0.52)
            p0x = a[0] + dx * t_start
            p0z = a[1] + dz * t_start
            p1x = p0x + ux * run_l
            p1z = p0z + uz * run_l
            for side in (1.0, -1.0):
                # find asphalt edge distance on this side mid-run
                mx, mz = 0.5 * (p0x + p1x), 0.5 * (p0z + p1z)
                d = 0.0
                if not scene.is_asphalt(mx, mz):
                    continue
                while d < 8.0 and scene.is_asphalt(mx + nx * side * d, mz + nz * side * d):
                    d += 0.15
                if d >= 7.5:
                    continue
                off = d + 1.7
                qa = (p0x + nx * side * off, p0z + nz * side * off)
                qb = (p1x + nx * side * off, p1z + nz * side * off)
                if not (x0 + 3.0 <= qa[0] <= x1 - 3.0 and x0 + 3.0 <= qb[0] <= x1 - 3.0):
                    continue
                if not (z0 + 3.0 <= qa[1] <= z1 - 3.0 and z0 + 3.0 <= qb[1] <= z1 - 3.0):
                    continue
                # avoid building proximity
                near_b = False
                for bx0, bx1, bz0, bz1, poly in bld_polys:
                    for t in (0.0, 0.5, 1.0):
                        sx_ = qa[0] + (qb[0] - qa[0]) * t
                        sz_ = qa[1] + (qb[1] - qa[1]) * t
                        if bx0 - 1.0 <= sx_ <= bx1 + 1.0 and bz0 - 1.0 <= sz_ <= bz1 + 1.0:
                            near_b = True
                            break
                    if near_b:
                        break
                if near_b:
                    continue
                if n_f < max_fences and rng.random() < 0.38:
                    style = rng.choice(("chainlink", "wood", "picket", "chainlink"))
                    hgt = 1.18 if style == "chainlink" else 1.02
                    if add_garden_fence_c4(scene, [qa, qb], style=style, height=hgt, seed=seed + n_f * 13):
                        n_f += 1
                        break
                elif n_h < max_hedges:
                    if c3.add_compact_hedge(scene, [qa, qb], height=rng.uniform(1.02, 1.14), width=0.78,
                                            seed=seed + 100 + n_h * 11):
                        n_h += 1
                        break
    return {"auto_hedges": n_h, "auto_fences": n_f}


# ---------------------------------------------------------------------------
# Retail / shopfront helper on regular buildings (with custom colored awning)
# ---------------------------------------------------------------------------

def upgrade_retail_building(scene, bh, bld, main_face_idx, shop_text, awning_mat,
                            blade_text=None, blade_side=1, awning_depth=0.95,
                            shutter_mats=None, floors_override=None):
    """Add a customized ground-floor shopfront + colored canvas awning + blade sign to an existing building."""
    import ks094_c3_helpers as c3
    floors = floors_override or bh.floors
    fl_h = bh.floor_h
    try:
        bh.add_shopfront(str(main_face_idx), ground_h=min(3.25, fl_h * 1.02), sign_text=shop_text,
                         awning_color=None, frame_mat="DarkMetalFrameDE", margin_ratio=0.075)
    except Exception as e:
        print("retail shopfront warn:", e)
        return False
    # Add custom colored canvas awning just above shopfront glazing (below fascia)
    fr = bh.faces[str(main_face_idx)]
    L = fr["L"]
    u0 = max(0.35, L * 0.09)
    u1 = min(L - 0.35, L * 0.91)
    y_aw = bh.plinth_top_y + min(2.45, min(3.25, fl_h * 1.02) - 0.55)
    bh.flush_faces()
    add_colored_awning(scene, fr, u0, u1, y_aw, depth=awning_depth, drop=0.34, valance=0.13, mat=awning_mat)
    # upper floor windows with shutters on main face and compact on others
    try:
        nb = max(2, min(4, int(round(L / 3.1))))
        bays_map = {int(main_face_idx): nb}
        for ei in range(bh.n_edges):
            if ei == int(main_face_idx):
                continue
            Lf = bh.faces[str(ei)]["L"]
            if Lf >= 4.0:
                bays_map[ei] = max(1, min(3, int(round(Lf / 3.4))))
        # Only upper floors (skip ground floor on main face)
        u_off = min(0.95, L * 0.09)
        usable = max(0.9, L - 2.0 * u_off)
        bw = usable / float(nb)
        ww = min(1.35, bw * 0.48)
        wh = min(1.42, fl_h - 1.00)
        if wh >= 0.75:
            for fl in range(1, floors):
                fl_y0 = bh.plinth_top_y + fl * fl_h
                wy0 = fl_y0 + 0.86
                if wy0 + wh > bh.eave_y - 0.18:
                    wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
                for b in range(nb):
                    uc = u_off + bw * (b + 0.5)
                    sm = None
                    sty = "casement"
                    if shutter_mats and ((b + fl) % 2 == 0):
                        sty = "shuttered"
                        sm = shutter_mats[(b + fl) % len(shutter_mats)]
                    c3.add_compact_window_h(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", style=sty,
                                            with_sill=(fl == 1), shutter_mat=sm)
        # other faces: all floors
        for ei in range(bh.n_edges):
            if ei == int(main_face_idx):
                continue
            fr2 = bh.faces[str(ei)]
            L2 = fr2["L"]
            if L2 < 3.8:
                continue
            nb2 = bays_map.get(ei, 1)
            uo2 = min(0.95, L2 * 0.10)
            us2 = max(0.8, L2 - 2.0 * uo2)
            bw2 = us2 / float(nb2)
            ww2 = min(1.30, bw2 * 0.48)
            for fl in range(floors):
                fl_y0 = bh.plinth_top_y + fl * fl_h
                wy02 = fl_y0 + 0.86
                if wy02 + wh > bh.eave_y - 0.18:
                    wy02 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
                for b in range(nb2):
                    uc2 = uo2 + bw2 * (b + 0.5)
                    c3.add_compact_window_h(scene, fr2, uc2, wy02, ww2, wh, "WhiteFrameDE",
                                            style="casement" if fl == 0 else "simple", with_sill=(fl == 0))
    except Exception as e:
        print("retail windows warn:", e)
    # Blade sign near main face start (only if bracket + sign board stay strictly off GM_ASPHALT)
    if blade_text:
        try:
            u = min(1.6, fr["L"] * 0.16)
            px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * 0.07
            pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * 0.07
            yaw_out = math.atan2(fr["nz"] * blade_side, fr["nx"] * blade_side)
            # Check blade sweep from wall out to out_len + sign width
            b_ok = True
            for dd in (0.2, 0.6, 1.0, 1.45, 1.95):
                for lat in (-0.45, 0.0, 0.45):
                    qx = px + math.cos(yaw_out) * dd - math.sin(yaw_out) * lat
                    qz = pz + math.sin(yaw_out) * dd + math.cos(yaw_out) * lat
                    if scene.is_asphalt(qx, qz):
                        b_ok = False
                        break
                if not b_ok:
                    break
            if b_ok:
                c3.add_blade_sign(scene, px, bh.plinth_top_y + min(3.15, fl_h + 0.2), pz, yaw_out,
                                  blade_text, bg_rgb=(26, 42, 52), fg_rgb=(246, 244, 236), out_len=0.98)
        except Exception as e:
            print("blade sign warn:", e)
    return True
