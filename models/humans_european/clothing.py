# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Separate layered 3D European clothing, hairstyles, headwear, accessories,
and detailed footwear builders fitted cleanly over the anatomical base bodies
from `anatomy.py` with zero z-fighting, zero skin clipping, and zero floating parts.
"""

import math

import bmesh
import bpy
from mathutils import Euler, Vector

import anatomy as A


# ---------------------------------------------------------------------------
# Geometry utility helpers for clothing trims, pockets, straps, buttons
# ---------------------------------------------------------------------------

def _append_bmesh(dst_bm, src_bm):
    """Merge `src_bm` into `dst_bm` and free `src_bm`."""
    me_tmp = bpy.data.meshes.new("_tmp_merge")
    src_bm.to_mesh(me_tmp)
    src_bm.free()
    dst_bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)


def _add_beveled_box(bm, center, size, rot_euler=(0.0, 0.0, 0.0), bevel_w=0.002):
    """Add a cleanly chamfered 3D box (pocket, buckle, lapel tab, sole lug) into `bm`."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=Vector(size), verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        res_b = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel_w, segments=1,
            affect="EDGES", clamp_overlap=True
        )
        verts = [v for v in (set(verts) | set(res_b.get("verts", []))) if v.is_valid]
    if any(abs(a) > 1e-6 for a in rot_euler):
        bmesh.ops.rotate(bm, matrix=Euler(rot_euler, "XYZ").to_matrix(), verts=verts)
    bmesh.ops.translate(bm, vec=Vector(center), verts=verts)
    return verts


def _add_button(bm, pos, normal_dir, radius=0.0075, thickness=0.0038):
    """Add a clean cylindrical 3D button oriented along `normal_dir`."""
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=8,
        radius1=radius, radius2=radius * 0.92, depth=thickness
    )
    verts = res["verts"]
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(Vector(normal_dir).normalized())
    bmesh.ops.rotate(bm, matrix=q.to_matrix(), verts=verts)
    bmesh.ops.translate(bm, vec=Vector(pos), verts=verts)
    return verts


def _add_tube_curve(bm, points, radii, segs=8, cap_ends=True):
    """Sweep a circular or elliptical cross-section along a 3D polyline."""
    pts = [Vector(p) for p in points]
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        if idx == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[idx + 1] - pts[idx - 1]).normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        n1 = tang.cross(ref).normalized()
        n2 = tang.cross(n1).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            if isinstance(rad, tuple):
                rx, ry = rad
                v = bm.verts.new(pt + n1 * (math.cos(a) * rx) + n2 * (math.sin(a) * ry))
            else:
                v = bm.verts.new(pt + (n1 * math.cos(a) + n2 * math.sin(a)) * rad)
            ring.append(v)
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    if cap_ends:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def _add_curved_patch(bm, sections, z_vals, th_vals, off_outer, off_inner):
    """Build a smoothly curved 3D fabric patch hugging `sections` (pockets, storm flaps, knee pads)."""
    o_grid, i_grid = [], []
    for zz in z_vals:
        sec = _interp_sections(sections, zz)
        ro, ri = [], []
        for th in th_vals:
            po = A._sample_ring_point(th, sec["rx"] + off_outer, sec["ry"] + off_outer,
                                      sec.get("cx", 0.0), sec.get("cy", 0.0), zz, sec.get("h"))
            pi_ = A._sample_ring_point(th, sec["rx"] + off_inner, sec["ry"] + off_inner,
                                       sec.get("cx", 0.0), sec.get("cy", 0.0), zz, sec.get("h"))
            ro.append(bm.verts.new(po))
            ri.append(bm.verts.new(pi_))
        o_grid.append(ro)
        i_grid.append(ri)
    nr, nc = len(z_vals), len(th_vals)
    for r in range(nr - 1):
        for c in range(nc - 1):
            bm.faces.new((o_grid[r][c], o_grid[r][c + 1], o_grid[r + 1][c + 1], o_grid[r + 1][c]))
            bm.faces.new((i_grid[r][c + 1], i_grid[r][c], i_grid[r + 1][c], i_grid[r + 1][c + 1]))
    for c in range(nc - 1):
        bm.faces.new((o_grid[0][c + 1], o_grid[0][c], i_grid[0][c], i_grid[0][c + 1]))
        bm.faces.new((o_grid[-1][c], o_grid[-1][c + 1], i_grid[-1][c + 1], i_grid[-1][c]))
    for r in range(nr - 1):
        bm.faces.new((i_grid[r][0], o_grid[r][0], o_grid[r + 1][0], i_grid[r + 1][0]))
        bm.faces.new((o_grid[r][-1], i_grid[r][-1], i_grid[r + 1][-1], o_grid[r + 1][-1]))


def _interp_sections(sections, z_query):
    """Linearly interpolate a cross-section dict at height `z_query` (always sorted ascending Z)."""
    secs = sorted(sections, key=lambda s: s["z"])
    if z_query <= secs[0]["z"]:
        s = dict(secs[0])
        s["z"] = z_query
        return s
    if z_query >= secs[-1]["z"]:
        s = dict(secs[-1])
        s["z"] = z_query
        return s
    for i in range(len(secs) - 1):
        s0, s1 = secs[i], secs[i + 1]
        if s0["z"] <= z_query <= s1["z"]:
            t = (z_query - s0["z"]) / max(1e-6, (s1["z"] - s0["z"]))
            h0 = s0.get("h", {})
            h1 = s1.get("h", {})
            keys = set(h0.keys()) | set(h1.keys())
            hm = {}
            for k in keys:
                dflt = 1.0 if "scale" in k else 0.0
                hm[k] = h0.get(k, dflt) * (1.0 - t) + h1.get(k, dflt) * t
            return {
                "z": z_query,
                "cx": s0.get("cx", 0.0) * (1.0 - t) + s1.get("cx", 0.0) * t,
                "cy": s0.get("cy", 0.0) * (1.0 - t) + s1.get("cy", 0.0) * t,
                "rx": s0["rx"] * (1.0 - t) + s1["rx"] * t,
                "ry": s0["ry"] * (1.0 - t) + s1["ry"] * t,
                "h": hm,
            }
    return dict(secs[-1])


def _slice_sections(sections, z_values):
    """Sample interpolated cross-sections at sorted ascending Z heights."""
    return [_interp_sections(sections, z) for z in sorted(z_values)]


def _surface_point_at(sections, z, theta, extra_offset=0.0):
    """Evaluate exact 3D point on an interpolated section at angle theta + offset."""
    sec = _interp_sections(sections, z)
    return A._sample_ring_point(
        theta, sec["rx"] + extra_offset, sec["ry"] + extra_offset,
        sec.get("cx", 0.0), sec.get("cy", 0.0), z, sec.get("h", None)
    )


# ---------------------------------------------------------------------------
# 1. Hairstyles & Headgear
# ---------------------------------------------------------------------------

def build_hair_and_hat(style, prof, head_meta, mats, col, head_pivot, prefix=""):
    """
    Build sculpted 3D European hair and optional hats/caps embedded cleanly
    over `head_meta['eval_head_point']` with natural hairlines & zero z-fighting.
    """
    eval_pt = head_meta["eval_head_point"]
    z_c, y_c = head_meta["z_c"], head_meta["y_c"]
    rx, ry, rz = head_meta["rx"], head_meta["ry"], head_meta["rz"]
    objs = []

    def build_hair_cap_shell(name, mat, hairline_fn, thickness_fn, n_u=28, n_v=14):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        center = Vector((0.0, y_c, z_c))
        p_crown = eval_pt(0.0, 0.0)
        d_crown = (p_crown - center).normalized()
        top_v = bm.verts.new(p_crown + d_crown * thickness_fn(0.0, 1.0))

        rings = []
        for iv in range(1, n_v + 1):
            frac = iv / float(n_v)
            ring = []
            for iu in range(n_u):
                theta = (2.0 * math.pi * iu) / n_u
                if theta > math.pi:
                    theta -= 2.0 * math.pi
                phi_max = hairline_fn(theta)
                phi = frac * phi_max
                nz = math.cos(phi)
                p = eval_pt(theta, phi)
                out_dir = (p - center).normalized()
                if iv == n_v:
                    thick = -0.0025
                elif iv == n_v - 1:
                    thick = thickness_fn(theta, nz) * 0.42
                else:
                    thick = thickness_fn(theta, nz)
                ring.append(bm.verts.new(p + out_dir * thick))
            rings.append(ring)

        for iu in range(n_u):
            iun = (iu + 1) % n_u
            bm.faces.new((top_v, rings[0][iun], rings[0][iu]))

        for iv in range(len(rings) - 1):
            r0, r1 = rings[iv], rings[iv + 1]
            v0, v1 = iv / float(n_v), (iv + 1) / float(n_v)
            for iu in range(n_u):
                iun = (iu + 1) % n_u
                f = bm.faces.new((r0[iu], r0[iun], r1[iun], r1[iu]))
                for loop, uv in zip(f.loops, ((iu / n_u, v0), ((iu + 1) / n_u, v0),
                                              ((iu + 1) / n_u, v1), (iu / n_u, v1))):
                    loop[uv_layer].uv = uv

        return A.finish_mesh_object(f"{prefix}{name}", bm, mat, col, head_pivot)

    if style == "short_parted":
        def hl(th):
            at = abs(th)
            # Authentic European male hairline: soft straight forehead, subtle temple recess,
            # clean sideburn in front of ear, ear arch, tapered nape
            if at < 0.72:
                # Natural gently curved forehead hairline (NOT an inverted V!)
                return 0.92 + 0.05 * math.cos(th * 2.2) + 0.14 * ((at / 0.72) ** 2.2)
            if at < 1.15:
                # Sideburn descending cleanly in front of ear
                u = (at - 0.72) / 0.43
                return 1.06 + 0.62 * math.sin(u * math.pi * 0.5)
            if at < 1.72:
                # Ear arch cutout
                ear_dip = 0.22 * math.exp(-((at - 1.48) / 0.22) ** 2)
                return 1.68 - ear_dip
            t = (at - 1.72) / (math.pi - 1.72)
            return 1.68 + 0.50 * (t ** 0.85)

        def thk(th, nz):
            base = 0.0065 + 0.0075 * max(0.0, nz) ** 0.9
            part_dip = -0.0028 * math.exp(-((th + 0.62) / 0.18) ** 2) * max(0.0, nz)
            quiff = 0.0060 * math.exp(-((th - 0.16) / 0.65) ** 2) * math.exp(-((nz - 0.62) / 0.30) ** 2)
            strands = 0.0014 * math.sin(th * 18.0 + nz * 3.0)
            return max(0.0032, base + part_dip + quiff + strands)

        objs.append(build_hair_cap_shell("Hair_ShortParted", mats["Hair"], hl, thk))

    elif style == "short_wavy":
        def hl(th):
            at = abs(th)
            if at < 0.78:
                return 1.04 + 0.03 * math.sin(th * 8.0) + 0.10 * ((at / 0.78) ** 2)
            if at < 1.15:
                u = (at - 0.78) / 0.37
                return 1.14 + 0.54 * math.sin(u * math.pi * 0.5)
            if at < 1.70:
                return 1.68 - 0.22 * math.exp(-((at - 1.48) / 0.22) ** 2)
            t = (at - 1.70) / (math.pi - 1.70)
            return 1.68 + 0.48 * (t ** 0.85)

        def thk(th, nz):
            base = 0.0080 + 0.0085 * max(0.0, nz)
            waves = 0.0024 * math.sin(th * 11.0 + nz * 7.0) * max(0.25, nz + 0.2)
            crown_lift = 0.0045 * math.exp(-((nz - 0.70) / 0.28) ** 2)
            return max(0.0035, base + waves + crown_lift)

        objs.append(build_hair_cap_shell("Hair_ShortWavy", mats["Hair"], hl, thk))

    elif style == "shoulder_flowing":
        def hl(th):
            at = abs(th)
            if at < 0.72:
                return 0.90 + 0.20 * ((at / 0.72) ** 1.6)
            if at < 1.35:
                return 1.10 + 0.80 * ((at - 0.72) / 0.63)
            return 2.08

        def thk(th, nz):
            base = 0.0080 + 0.0065 * max(0.0, nz)
            part = -0.0032 * math.exp(-((th - 0.12) / 0.14) ** 2) * max(0.0, nz)
            side_vol = 0.0065 * math.exp(-((abs(th) - 1.35) / 0.50) ** 2) * math.exp(-((nz - 0.18) / 0.48) ** 2)
            waves = 0.0014 * math.sin(th * 14.0 + nz * 5.0)
            return max(0.0040, base + part + side_vol + waves)

        objs.append(build_hair_cap_shell("Hair_Crown", mats["Hair"], hl, thk))

        # Sculpted shoulder-length flowing hair curtain
        bm_d = bmesh.new()
        n_arc = 18
        n_rows = 8
        th_start = 0.96
        th_end = 2.0 * math.pi - 0.96
        outer_grid, inner_grid = [], []
        for ir in range(n_rows):
            t = ir / (n_rows - 1.0)
            zz = (z_c + 0.34 * rz) - t * (rz * 1.92)
            back_flare = 0.022 * (t ** 1.35) + 0.005 * math.sin(t * math.pi * 2.0)
            width_flare = 0.015 * math.sin(t * math.pi * 0.85) + 0.008 * t
            r_x = rx + 0.015 + width_flare
            r_y = ry + 0.015 + back_flare
            thick = 0.013 * (1.0 - 0.45 * t)
            row_o, row_i = [], []
            for ia in range(n_arc):
                u = ia / (n_arc - 1.0)
                th = th_start + u * (th_end - th_start)
                edge_f = math.sin(u * math.pi)
                z_cur = zz + (1.0 - edge_f) * 0.024 * t
                wave = 0.0028 * math.sin(u * 14.0 + t * 5.0) * edge_f
                px = (r_x + wave) * math.sin(th)
                py = y_c + (r_y + wave) * math.cos(th) - 0.014 * t * (0.4 + 0.6 * edge_f)
                row_o.append(bm_d.verts.new((px, py, z_cur)))
                ix = max(0.0, r_x - thick) * math.sin(th)
                iy = y_c + max(0.0, r_y - thick) * math.cos(th) - 0.014 * t * (0.4 + 0.6 * edge_f)
                row_i.append(bm_d.verts.new((ix, iy, z_cur)))
            outer_grid.append(row_o)
            inner_grid.append(row_i)

        for ir in range(n_rows - 1):
            for ia in range(n_arc - 1):
                bm_d.faces.new((outer_grid[ir][ia], outer_grid[ir][ia + 1],
                                outer_grid[ir + 1][ia + 1], outer_grid[ir + 1][ia]))
                bm_d.faces.new((inner_grid[ir][ia + 1], inner_grid[ir][ia],
                                inner_grid[ir + 1][ia], inner_grid[ir + 1][ia + 1]))
        for ir in range(n_rows - 1):
            bm_d.faces.new((inner_grid[ir][0], outer_grid[ir][0],
                            outer_grid[ir + 1][0], inner_grid[ir + 1][0]))
            bm_d.faces.new((outer_grid[ir][-1], inner_grid[ir][-1],
                            inner_grid[ir + 1][-1], outer_grid[ir + 1][-1]))
        for ia in range(n_arc - 1):
            bm_d.faces.new((inner_grid[0][ia], inner_grid[0][ia + 1],
                            outer_grid[0][ia + 1], outer_grid[0][ia]))
            bm_d.faces.new((outer_grid[-1][ia], outer_grid[-1][ia + 1],
                            inner_grid[-1][ia + 1], inner_grid[-1][ia]))
        objs.append(A.finish_mesh_object(f"{prefix}Hair_Drape", bm_d, mats["Hair"], col, head_pivot))

    elif style == "ponytail_chic":
        def hl(th):
            at = abs(th)
            if at < 0.78:
                return 0.90 + 0.16 * ((at / 0.78) ** 1.8)
            if at < 1.62:
                return 1.50 - 0.16 * math.exp(-((at - 1.48) / 0.22) ** 2)
            t = (at - 1.62) / (math.pi - 1.62)
            return 1.50 + 0.66 * t

        def thk(th, nz):
            return 0.0075 + 0.0055 * max(0.0, nz) + 0.0011 * math.sin(th * 18.0)

        objs.append(build_hair_cap_shell("Hair_SweptCrown", mats["Hair"], hl, thk))

        tie_pos = Vector((0.0, y_c - ry * 1.03, z_c + rz * 0.24))
        bm_tie = bmesh.new()
        _add_tube_curve(bm_tie, [
            tie_pos + Vector((0.022 * math.cos(a), 0.008, 0.022 * math.sin(a)))
            for a in [2.0 * math.pi * k / 12 for k in range(13)]
        ], [0.0072] * 13, segs=6, cap_ends=False)
        objs.append(A.finish_mesh_object(f"{prefix}Hair_Tie", bm_tie, mats["Accessory"], col, head_pivot))

        bm_pt = bmesh.new()
        pt_curve = [
            tie_pos + Vector((0.0, +0.016, 0.004)),
            tie_pos + Vector((0.0, -0.022, 0.006)),
            tie_pos + Vector((0.0, -0.056, -0.026)),
            tie_pos + Vector((0.0, -0.070, -0.088)),
            tie_pos + Vector((0.0, -0.066, -0.155)),
            tie_pos + Vector((0.0, -0.052, -0.215)),
            tie_pos + Vector((0.0, -0.044, -0.248)),
        ]
        pt_rads = [
            (0.019, 0.019), (0.025, 0.024), (0.032, 0.027), (0.034, 0.026),
            (0.028, 0.022), (0.018, 0.015), (0.006, 0.006),
        ]
        _add_tube_curve(bm_pt, pt_curve, pt_rads, segs=10, cap_ends=True)
        objs.append(A.finish_mesh_object(f"{prefix}Hair_Ponytail", bm_pt, mats["Hair"], col, head_pivot))

    elif style == "senior_flat_cap":
        def hl(th):
            at = abs(th)
            if at < 0.90:
                return 0.96 + 0.36 * ((at / 0.90) ** 2)
            if at < 1.65:
                return 1.62 - 0.18 * math.exp(-((at - 1.48) / 0.22) ** 2)
            t = (at - 1.65) / (math.pi - 1.65)
            return 1.62 + 0.58 * t

        def thk(th, nz):
            return 0.0060 + 0.0038 * max(0.0, nz) + 0.001 * math.sin(th * 20.0)

        objs.append(build_hair_cap_shell("Hair_SeniorTrim", mats["Hair"], hl, thk))

        bm_cap = bmesh.new()
        cap_secs = [
            {"z": z_c + rz * 0.24, "cx": 0.0, "cy": y_c + 0.006, "rx": rx * 1.09, "ry": ry * 1.09},
            {"z": z_c + rz * 0.56, "cx": 0.0, "cy": y_c + 0.018, "rx": rx * 1.24, "ry": ry * 1.26,
             "h": {"front_y_scale": 1.12}},
            {"z": z_c + rz * 0.86, "cx": 0.0, "cy": y_c + 0.012, "rx": rx * 1.15, "ry": ry * 1.15,
             "h": {"front_y_scale": 1.08}},
            {"z": z_c + rz * 1.03, "cx": 0.0, "cy": y_c + 0.002, "rx": rx * 0.80, "ry": ry * 0.80},
        ]
        _append_bmesh(bm_cap, A.build_loft_bmesh(cap_secs, n_seg=22, cap_bottom=True, cap_top=True,
                                                 cap_round_top=0.012))
        visor_secs = [
            {"z": z_c + rz * 0.23, "cx": 0.0, "cy": y_c + ry * 0.62, "rx": rx * 0.96, "ry": ry * 0.72},
            {"z": z_c + rz * 0.30, "cx": 0.0, "cy": y_c + ry * 0.70, "rx": rx * 0.92, "ry": ry * 0.68},
        ]
        _append_bmesh(bm_cap, A.build_loft_bmesh(visor_secs, n_seg=14, cap_bottom=True, cap_top=True))
        objs.append(A.finish_mesh_object(f"{prefix}Hat_FlatCap", bm_cap, mats["Accessory"], col, head_pivot))

    elif style == "child_tousled":
        def hl(th):
            at = abs(th)
            if at < 0.82:
                return 1.10 + 0.045 * math.sin(th * 7.0 + 0.5) + 0.14 * ((at / 0.82) ** 2)
            if at < 1.18:
                u = (at - 0.82) / 0.36
                return 1.24 + 0.44 * math.sin(u * math.pi * 0.5)
            if at < 1.68:
                return 1.68 - 0.20 * math.exp(-((at - 1.48) / 0.24) ** 2)
            t = (at - 1.68) / (math.pi - 1.68)
            return 1.68 + 0.54 * (t ** 0.85)

        def thk(th, nz):
            base = 0.0095 + 0.0090 * max(0.0, nz)
            tufts = 0.0026 * math.sin(th * 11.0 + nz * 7.0) + 0.0016 * math.cos(th * 7.0 - nz * 5.0)
            return max(0.0040, base + tufts)

        objs.append(build_hair_cap_shell("Hair_ChildTousled", mats["Hair"], hl, thk))

    elif style == "worker_cap":
        def hl(th):
            at = abs(th)
            if at < 0.90:
                return 1.00 + 0.40 * ((at / 0.90) ** 2)
            if at < 1.65:
                return 1.60 - 0.18 * math.exp(-((at - 1.48) / 0.22) ** 2)
            t = (at - 1.65) / (math.pi - 1.65)
            return 1.60 + 0.58 * t

        def thk(th, nz):
            return 0.0055 + 0.0035 * max(0.0, nz)

        objs.append(build_hair_cap_shell("Hair_WorkerShort", mats["Hair"], hl, thk))

        bm_wc = bmesh.new()
        wc_secs = [
            {"z": z_c + rz * 0.26, "cx": 0.0, "cy": y_c, "rx": rx * 1.11, "ry": ry * 1.11},
            {"z": z_c + rz * 0.62, "cx": 0.0, "cy": y_c + 0.004, "rx": rx * 1.12, "ry": ry * 1.12},
            {"z": z_c + rz * 0.92, "cx": 0.0, "cy": y_c, "rx": rx * 0.92, "ry": ry * 0.92},
            {"z": z_c + rz * 1.09, "cx": 0.0, "cy": y_c, "rx": rx * 0.42, "ry": ry * 0.42},
        ]
        _append_bmesh(bm_wc, A.build_loft_bmesh(wc_secs, n_seg=20, cap_bottom=True, cap_top=True,
                                                cap_round_top=0.012))

        bm_bill = bmesh.new()
        n_bu, n_bv = 12, 5
        top_g, bot_g = [], []
        for iv in range(n_bv):
            v = iv / (n_bv - 1.0)
            reach = v * 0.072 * (ry / 0.098)
            ang_span = 0.92 * (1.0 - 0.24 * (v ** 1.4))
            rt, rb = [], []
            for iu in range(n_bu):
                u = (iu / (n_bu - 1.0)) * 2.0 - 1.0
                ang = u * ang_span
                arch_z = -0.011 * (u * u) * (0.4 + 0.6 * v) - 0.010 * v
                bx = (rx * 1.06 + reach * 0.16) * math.sin(ang)
                by = y_c + (ry * 1.02 + reach) * math.cos(ang * 0.85)
                bz = z_c + rz * 0.29 + arch_z
                thick = 0.0048 * (1.0 - 0.28 * v)
                rt.append(bm_bill.verts.new((bx, by, bz + thick * 0.5)))
                rb.append(bm_bill.verts.new((bx, by, bz - thick * 0.5)))
            top_g.append(rt)
            bot_g.append(rb)
        for iv in range(n_bv - 1):
            for iu in range(n_bu - 1):
                bm_bill.faces.new((top_g[iv][iu], top_g[iv][iu + 1],
                                   top_g[iv + 1][iu + 1], top_g[iv + 1][iu]))
                bm_bill.faces.new((bot_g[iv][iu + 1], bot_g[iv][iu],
                                   bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1]))
        for iu in range(n_bu - 1):
            bm_bill.faces.new((top_g[-1][iu], top_g[-1][iu + 1], bot_g[-1][iu + 1], bot_g[-1][iu]))
            bm_bill.faces.new((bot_g[0][iu], bot_g[0][iu + 1], top_g[0][iu + 1], top_g[0][iu]))
        for iv in range(n_bv - 1):
            bm_bill.faces.new((bot_g[iv][0], top_g[iv][0], top_g[iv + 1][0], bot_g[iv + 1][0]))
            bm_bill.faces.new((top_g[iv][-1], bot_g[iv][-1], bot_g[iv + 1][-1], top_g[iv + 1][-1]))
        _append_bmesh(bm_wc, bm_bill)
        objs.append(A.finish_mesh_object(f"{prefix}Hat_WorkCap", bm_wc, mats["Accessory"], col, head_pivot))

        bm_cm = bmesh.new()
        _add_button(bm_cm, (0.0, y_c, z_c + rz * 1.18), (0.0, 0.0, 1.0), radius=0.008, thickness=0.004)
        _add_beveled_box(bm_cm, (0.0, y_c - ry * 1.11, z_c + rz * 0.30), (0.022, 0.006, 0.012), bevel_w=0.001)
        objs.append(A.finish_mesh_object(f"{prefix}Hat_WorkCapMetal", bm_cm, mats["MetalTrim"], col, head_pivot))

    return objs


# ---------------------------------------------------------------------------
# 2. Sleeves Helper (STRICTLY ASCENDING Z — follows exact anatomical arm curve!)
# ---------------------------------------------------------------------------

def _build_sleeves(prof, rig, mat_sleeve, mat_cuff, col, style="long",
                   offset_upper=0.012, offset_fore=0.011, prefix=""):
    """Build separate fitted 3D sleeves on UpperArm_R/L and Forearm_R/L."""
    objs = []
    for tag, sign in (("R", 1.0), ("L", -1.0)):
        ua_secs = A.get_upper_arm_sections(prof, sign)
        if style == "short":
            z_end = -prof.upper_arm_len * 0.56
            zs = [z_end, -prof.upper_arm_len * 0.34, -prof.upper_arm_len * 0.16, -0.008]
            s_sub = _slice_sections(ua_secs, zs)
            bm_s = A.add_thick_tube_wall(None, s_sub, n_seg=14, thickness=0.0042,
                                         offset=offset_upper, close_bottom=True, close_top=False)
            # Smooth deltoid shoulder cap meeting trapezius slope cleanly (no shoulder pads!)
            bm_cap = A.build_loft_bmesh(s_sub[-2:], n_seg=14, cap_bottom=False, cap_top=True,
                                        cap_round_top=prof.uarm_r * 0.62, offset=offset_upper)
            _append_bmesh(bm_s, bm_cap)
            objs.append(A.finish_mesh_object(f"{prefix}Sleeve_Upper_{tag}", bm_s, mat_sleeve,
                                             col, rig[f"UpperArm_{tag}"]))
            c_sub = _slice_sections(ua_secs, [z_end - 0.006, z_end + 0.016])
            bm_cf = A.add_thick_tube_wall(None, c_sub, n_seg=14, thickness=0.0038,
                                          offset=offset_upper + 0.002, close_bottom=True, close_top=True)
            objs.append(A.finish_mesh_object(f"{prefix}Sleeve_Cuff_{tag}", bm_cf, mat_cuff,
                                             col, rig[f"UpperArm_{tag}"]))
        else:
            bm_ua = A.build_loft_bmesh(ua_secs, n_seg=14, cap_bottom=True, cap_top=True,
                                       cap_round_bottom=prof.elbow_r * 0.94,
                                       cap_round_top=prof.uarm_r * 0.62,
                                       offset=offset_upper)
            objs.append(A.finish_mesh_object(f"{prefix}Sleeve_Upper_{tag}", bm_ua, mat_sleeve,
                                             col, rig[f"UpperArm_{tag}"]))

            fa_secs = A.get_forearm_sections(prof, sign)
            Lw = prof.forearm_len * 0.82
            z_end = -Lw * (0.58 if style == "three_quarter" else 0.94)
            zs = [z_end, z_end * 0.68, z_end * 0.34, 0.006]
            f_sub = _slice_sections(fa_secs, zs)

            bm_fa = A.add_thick_tube_wall(None, f_sub, n_seg=14, thickness=0.0042,
                                          offset=offset_fore, close_bottom=True, close_top=False)
            # Smooth elbow dome cap bulging UPWARD (+Z) into UpperArm elbow socket!
            bm_ecap = A.build_loft_bmesh(f_sub[-2:], n_seg=14, cap_bottom=False, cap_top=True,
                                         cap_round_top=prof.elbow_r * 0.94, offset=offset_fore)
            _append_bmesh(bm_fa, bm_ecap)
            objs.append(A.finish_mesh_object(f"{prefix}Sleeve_Fore_{tag}", bm_fa, mat_sleeve,
                                             col, rig[f"Forearm_{tag}"]))

            c_sub = _slice_sections(fa_secs, [z_end - 0.010, z_end + 0.022])
            bm_cf = A.add_thick_tube_wall(None, c_sub, n_seg=14, thickness=0.0040,
                                          offset=offset_fore + 0.0022, close_bottom=True, close_top=True)
            objs.append(A.finish_mesh_object(f"{prefix}Sleeve_Cuff_{tag}", bm_cf, mat_cuff,
                                             col, rig[f"Forearm_{tag}"]))
    return objs


# ---------------------------------------------------------------------------
# 3. Upper Garments (7 authentic European archetypes)
# ---------------------------------------------------------------------------

def build_upper_garment(archetype, prof, rig, mats, col, prefix=""):
    """Build separate layered 3D upper garments with full shoulder/trapezius coverage."""
    objs = []
    t_secs = A.get_torso_sections(prof)
    sz = prof.shoulder_z
    hz = prof.head_z
    torso = rig["Torso"]

    def make_torso_shell(name, z_min, z_max, n_rings, mat, offset_fn,
                         thickness=0.0055, close_bottom=True, close_top=True, n_seg=22):
        zs = [z_min + (z_max - z_min) * (i / (n_rings - 1.0)) for i in range(n_rings)]
        sub = _slice_sections(t_secs, zs)
        bm = A.add_thick_tube_wall(None, sub, n_seg=n_seg, thickness=thickness,
                                   offset_fn=offset_fn, close_bottom=close_bottom,
                                   close_top=close_top)
        return A.finish_mesh_object(f"{prefix}{name}", bm, mat, col, torso)

    def add_belt(z_belt, base_offset, mat_belt, mat_buckle, width=0.032):
        sub = _slice_sections(t_secs, [z_belt - width * 0.5, z_belt + width * 0.5])
        bm_b = A.add_thick_tube_wall(None, sub, n_seg=22, thickness=0.0042,
                                     offset=base_offset + 0.0045, close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Belt_Strap", bm_b, mat_belt, col, torso))
        p_f = _surface_point_at(t_secs, z_belt, 0.0, base_offset + 0.006)
        bm_bk = bmesh.new()
        _add_beveled_box(bm_bk, p_f, (0.042, 0.010, width * 1.15), bevel_w=0.002)
        objs.append(A.finish_mesh_object(f"{prefix}Belt_Buckle", bm_bk, mat_buckle, col, torso))

    def add_scarf(mat_scarf, z_base, with_tail=True):
        """Cozy sculpted 3D knitted wool scarf wrapping neck + flat draped wool chest tail."""
        bm_sc = bmesh.new()
        sc_secs = [
            {"z": z_base - 0.016, "cx": 0.0, "cy": prof.head_y * 0.7 + 0.006,
             "rx": prof.neck_rx * 1.56, "ry": prof.neck_ry * 1.54},
            {"z": z_base + 0.016, "cx": 0.0, "cy": prof.head_y * 0.8 + 0.008,
             "rx": prof.neck_rx * 1.66, "ry": prof.neck_ry * 1.66},
            {"z": z_base + 0.048, "cx": 0.0, "cy": prof.head_y * 0.9 + 0.004,
             "rx": prof.neck_rx * 1.52, "ry": prof.neck_ry * 1.54},
            {"z": z_base + 0.066, "cx": 0.0, "cy": prof.head_y + 0.002,
             "rx": prof.neck_rx * 1.24, "ry": prof.neck_ry * 1.26},
        ]
        bm_wrap = A.add_thick_tube_wall(
            None, sc_secs, n_seg=22, thickness=0.014,
            offset_fn=lambda si, z, th, sec: 0.0025 * math.sin(th * 6.0 + si * 1.2),
            close_bottom=True, close_top=True
        )
        _append_bmesh(bm_sc, bm_wrap)

        if with_tail:
            # Flat cozy folded wool scarf tail hugging the chest contour cleanly (no floating noodle!)
            z_tail = [z_base - 0.22, z_base - 0.16, z_base - 0.10, z_base - 0.04, z_base + 0.01]
            th_tail = [-0.42, -0.32, -0.22, -0.12]
            _add_curved_patch(bm_sc, t_secs, z_tail, th_tail, off_outer=0.029, off_inner=0.017)
        objs.append(A.finish_mesh_object(f"{prefix}Accessory_Scarf", bm_sc, mat_scarf, col, torso))

    def add_lapels(z_bot, z_top, mat_lapel, base_off, width=0.056):
        """Build crisp flat tailored European notched lapels hugging the chest cleanly."""
        bm_lp = bmesh.new()
        n_r = 5
        for sign in (-1.0, 1.0):
            o_g, i_g = [], []
            for r in range(n_r):
                t = r / (n_r - 1.0)
                zz = z_bot + t * (z_top - z_bot)
                # Inner fold edge near center V -> outer notched lapel edge sweeping across upper chest
                th_in = sign * (0.04 + 0.16 * t)
                lapel_span = (0.14 + 0.34 * math.sin(t * math.pi * 0.85)) * (width / 0.056)
                th_out = th_in + sign * lapel_span
                sec = _interp_sections(t_secs, zz)
                ro, ri = [], []
                for c in range(3):
                    u = c / 2.0
                    th = th_in + u * (th_out - th_in)
                    ro.append(bm_lp.verts.new(
                        A._sample_ring_point(th, sec["rx"] + base_off + 0.0055,
                                             sec["ry"] + base_off + 0.0065,
                                             sec.get("cx", 0.0), sec.get("cy", 0.0), zz, sec.get("h"))
                    ))
                    ri.append(bm_lp.verts.new(
                        A._sample_ring_point(th, sec["rx"] + base_off - 0.001,
                                             sec["ry"] + base_off - 0.001,
                                             sec.get("cx", 0.0), sec.get("cy", 0.0), zz, sec.get("h"))
                    ))
                o_g.append(ro)
                i_g.append(ri)
            for r in range(n_r - 1):
                for c in range(2):
                    bm_lp.faces.new((o_g[r][c], o_g[r][c + 1], o_g[r + 1][c + 1], o_g[r + 1][c]))
                    bm_lp.faces.new((i_g[r][c + 1], i_g[r][c], i_g[r + 1][c], i_g[r + 1][c + 1]))
            for c in range(2):
                bm_lp.faces.new((o_g[0][c + 1], o_g[0][c], i_g[0][c], i_g[0][c + 1]))
                bm_lp.faces.new((o_g[-1][c], o_g[-1][c + 1], i_g[-1][c + 1], i_g[-1][c]))
            for r in range(n_r - 1):
                bm_lp.faces.new((i_g[r][0], o_g[r][0], o_g[r + 1][0], i_g[r + 1][0]))
                bm_lp.faces.new((o_g[r][-1], i_g[r][-1], i_g[r + 1][-1], o_g[r + 1][-1]))
        objs.append(A.finish_mesh_object(f"{prefix}Coat_Lapels", bm_lp, mat_lapel, col, torso))

    # ------------------------------------------------------------------
    # Archetype-specific upper clothing
    # ------------------------------------------------------------------
    if archetype == "human_male_jacket":
        # Inner crew-neck shirt layer (Accessory) peeking cleanly at neck
        objs.append(make_torso_shell(
            "Shirt_Inner", 0.06, hz + 0.004, 8, mats["Accessory"],
            lambda si, z, th, sec: 0.0075, thickness=0.004, n_seg=20
        ))

        # Outer tailored bomber/field jacket body (full shoulder/trapezius coverage up to collar!)
        def jkt_off(si, z, th, sec):
            ease = 0.0175 if z <= sz + 0.01 else 0.0145
            if z < 0.06:
                ease = 0.0135
            if abs(th) < 0.14:
                ease += 0.002
            return ease

        objs.append(make_torso_shell("Jacket_Body", 0.00, hz - 0.003, 10, mats["Top"],
                                     jkt_off, thickness=0.0065, n_seg=22))
        objs.append(make_torso_shell("Jacket_HemBand", -0.015, 0.042, 3, mats["Top"],
                                     lambda si, z, th, sec: 0.015, thickness=0.0055, n_seg=22))

        # Stand/folded bomber collar
        col_secs = [
            {"z": hz - 0.022, "cx": 0.0, "cy": prof.head_y * 0.85,
             "rx": prof.neck_rx * 1.48, "ry": prof.neck_ry * 1.38},
            {"z": hz + 0.014, "cx": 0.0, "cy": prof.head_y * 0.92,
             "rx": prof.neck_rx * 1.32, "ry": prof.neck_ry * 1.24},
            {"z": hz + 0.036, "cx": 0.0, "cy": prof.head_y * 0.95,
             "rx": prof.neck_rx * 1.36, "ry": prof.neck_ry * 1.28},
        ]
        bm_col = A.add_thick_tube_wall(None, col_secs, n_seg=20, thickness=0.0075,
                                       close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Jacket_Collar", bm_col, mats["Top"], col, torso))

        # Front 3D metallic zipper strip & slider pull
        bm_zip = bmesh.new()
        z_pts = [_surface_point_at(t_secs, 0.01 + t * (hz - 0.038), 0.0, 0.020)
                 for t in [i / 8.0 for i in range(9)]]
        _add_tube_curve(bm_zip, z_pts, [(0.0052, 0.0038)] * len(z_pts), segs=6, cap_ends=True)
        p_pull = _surface_point_at(t_secs, hz - 0.055, 0.0, 0.0235)
        _add_beveled_box(bm_zip, p_pull, (0.008, 0.005, 0.018), bevel_w=0.001)
        objs.append(A.finish_mesh_object(f"{prefix}Jacket_Zipper", bm_zip, mats["MetalTrim"], col, torso))

        # Side welt pockets & curved left chest flap pocket
        bm_pk = bmesh.new()
        for sign in (-1.0, 1.0):
            p_p = _surface_point_at(t_secs, 0.13, sign * 0.62, 0.0175)
            _add_beveled_box(bm_pk, p_p, (0.015, 0.015, 0.112),
                             rot_euler=(0.0, sign * 0.24, -sign * 0.55), bevel_w=0.0025)
        _add_curved_patch(bm_pk, t_secs, [0.34, 0.375], [-0.62, -0.45, -0.28],
                          off_outer=0.023, off_inner=0.015)
        objs.append(A.finish_mesh_object(f"{prefix}Jacket_Pockets", bm_pk, mats["Top"], col, torso))

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Top"], col, style="long",
                                   offset_upper=0.014, offset_fore=0.013, prefix=prefix))

    elif archetype == "human_male_casual":
        # Tailored European short-sleeve polo shirt tucked cleanly into chinos waistband!
        def polo_off(si, z, th, sec):
            if z < 0.13:
                return 0.0085
            return 0.0125 if z <= sz + 0.01 else 0.0115

        objs.append(make_torso_shell("Polo_Body", 0.085, hz - 0.002, 9, mats["Top"],
                                     polo_off, thickness=0.0045, n_seg=22))

        # Folded European polo collar
        c_secs = [
            {"z": hz - 0.018, "cx": 0.0, "cy": prof.head_y * 0.85,
             "rx": prof.neck_rx * 1.44, "ry": prof.neck_ry * 1.36},
            {"z": hz + 0.020, "cx": 0.0, "cy": prof.head_y * 0.92,
             "rx": prof.neck_rx * 1.24, "ry": prof.neck_ry * 1.18},
            {"z": hz - 0.004, "cx": 0.0, "cy": prof.head_y * 0.88,
             "rx": prof.neck_rx * 1.52, "ry": prof.neck_ry * 1.42},
        ]
        bm_col = A.add_thick_tube_wall(None, c_secs, n_seg=20, thickness=0.0055,
                                       close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Polo_Collar", bm_col, mats["Top"], col, torso))

        # Front placket trim (Accessory) + 2 buttons (MetalTrim)
        bm_pl = bmesh.new()
        pl_pts = [_surface_point_at(t_secs, hz - 0.145 + t * 0.130, 0.0, 0.0135)
                  for t in (0.0, 0.35, 0.70, 1.0)]
        _add_tube_curve(bm_pl, pl_pts, [(0.015, 0.0042)] * 4, segs=6, cap_ends=True)
        objs.append(A.finish_mesh_object(f"{prefix}Polo_Placket", bm_pl, mats["Accessory"], col, torso))

        bm_bt = bmesh.new()
        for zb in (hz - 0.056, hz - 0.104):
            pb = _surface_point_at(t_secs, zb, 0.0, 0.0165)
            _add_button(bm_bt, pb, (0.0, 1.0, 0.12), radius=0.0052, thickness=0.003)
        objs.append(A.finish_mesh_object(f"{prefix}Polo_Buttons", bm_bt, mats["MetalTrim"], col, torso))

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Top"], col, style="short",
                                   offset_upper=0.0105, prefix=prefix))

    elif archetype == "human_female_coat":
        # Knee-length tailored wool trench coat with full trapezius coverage + A-line skirt
        coat_hem_z = -prof.thigh_len * 0.82
        n_skirt = 5
        upper_zs = [0.0 + (hz - 0.003) * (i / 8.0) for i in range(9)]
        s_hip = _interp_sections(t_secs, 0.0)
        coat_secs = []
        for i in range(n_skirt):
            t = 1.0 - (i / float(n_skirt))
            zz = coat_hem_z * t
            flare = 1.0 + 0.30 * (t ** 1.15)
            coat_secs.append({
                "z": zz, "cx": 0.0, "cy": -0.008 + 0.010 * t,
                "rx": (s_hip["rx"] + 0.018) * flare,
                "ry": (s_hip["ry"] + 0.030) * (1.0 + 0.40 * (t ** 1.1)),
                "h": {"glute_lobes": prof.glute_lobes * (1.0 - t) * 0.65, "sq": -0.02},
            })
        for zz in upper_zs:
            sec = _interp_sections(t_secs, zz)
            ease = 0.0135 if zz > sz + 0.01 else (0.015 if abs(zz - 0.21) < 0.07 else 0.018)
            sec["rx"] += ease
            sec["ry"] += ease
            coat_secs.append(sec)

        bm_coat = A.add_thick_tube_wall(None, coat_secs, n_seg=24, thickness=0.007,
                                        close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Coat_Body", bm_coat, mats["Top"], col, torso))

        add_lapels(0.24, hz - 0.008, mats["Top"], base_off=0.0175, width=0.056)
        col_s = [
            {"z": hz - 0.022, "cx": 0.0, "cy": prof.head_y * 0.85 - 0.004,
             "rx": prof.neck_rx * 1.66, "ry": prof.neck_ry * 1.52},
            {"z": hz + 0.032, "cx": 0.0, "cy": prof.head_y * 0.92 - 0.006,
             "rx": prof.neck_rx * 1.72, "ry": prof.neck_ry * 1.56},
        ]
        bm_cc = A.add_thick_tube_wall(None, col_s, n_seg=20, thickness=0.0075,
                                      close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Coat_Collar", bm_cc, mats["Top"], col, torso))

        bm_bt = bmesh.new()
        for zb in (0.07, 0.16, 0.27):
            for sign in (-1.0, 1.0):
                pb = _surface_point_at(t_secs, zb, sign * 0.20, 0.020)
                _add_button(bm_bt, pb, (sign * 0.18, 1.0, 0.0), radius=0.0088, thickness=0.0042)
        objs.append(A.finish_mesh_object(f"{prefix}Coat_Buttons", bm_bt, mats["MetalTrim"], col, torso))

        add_belt(0.205, base_offset=0.016, mat_belt=mats["Accessory"],
                 mat_buckle=mats["MetalTrim"], width=0.036)

        # Curved rear trench storm yoke + side hip welt pockets
        bm_pk = bmesh.new()
        for sign in (-1.0, 1.0):
            pp = _surface_point_at(t_secs, 0.04, sign * 0.58, 0.0195)
            _add_beveled_box(bm_pk, pp, (0.016, 0.018, 0.118),
                             rot_euler=(0.0, sign * 0.22, -sign * 0.50), bevel_w=0.0025)
        # Smooth contoured rear storm yoke following upper back curvature!
        _add_curved_patch(
            bm_pk, t_secs, [0.27, 0.34, 0.41],
            [math.pi - 0.95 + (1.90 * k / 6.0) for k in range(7)],
            off_outer=0.024, off_inner=0.015
        )
        objs.append(A.finish_mesh_object(f"{prefix}Coat_Details", bm_pk, mats["Top"], col, torso))

        add_scarf(mats["Accessory"], hz - 0.016, with_tail=True)

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Accessory"], col, style="long",
                                   offset_upper=0.013, offset_fore=0.012, prefix=prefix))

    elif archetype == "human_female_dress":
        # Layer 1: Fitted dress inner bodice (Bottom) up to boat-neckline collar
        objs.append(make_torso_shell(
            "Dress_Bodice", 0.17, hz - 0.014, 7, mats["Bottom"],
            lambda si, z, th, sec: 0.0085, thickness=0.0042, n_seg=20
        ))

        # Sculpted pleated midi skirt with generous rear glute ease (ZERO skin poke-through!)
        skirt_hem_z = -prof.thigh_len * 0.90
        s_waist = _interp_sections(t_secs, 0.20)
        s_hip = _interp_sections(t_secs, -0.02)
        n_sk = 9
        n_seg_sk = 36  # 12 crisp radial accordion pleats
        sk_secs = []
        for i in range(n_sk):
            t = i / (n_sk - 1.0)
            zz = skirt_hem_z + t * (0.20 - skirt_hem_z)
            if zz >= 0.0:
                u = zz / 0.20
                rx_b = (s_hip["rx"] + 0.018) * (1.0 - u) + (s_waist["rx"] + 0.012) * u
                ry_b = (s_hip["ry"] + 0.032) * (1.0 - u) + (s_waist["ry"] + 0.014) * u
                cy_b = -0.010 * (1.0 - u) + 0.006 * u
                gl_w = prof.glute_lobes * (1.0 - u) * 0.95
            else:
                d = (-zz) / (-skirt_hem_z)
                rx_b = (s_hip["rx"] + 0.018) * (1.0 + 0.44 * (d ** 1.05))
                ry_b = (s_hip["ry"] + 0.034) * (1.0 + 0.50 * (d ** 1.05))
                cy_b = -0.012 + 0.014 * d
                gl_w = prof.glute_lobes * max(0.0, 1.0 - d * 1.8) * 0.95
            sk_secs.append({"z": zz, "cx": 0.0, "cy": cy_b, "rx": rx_b, "ry": ry_b,
                            "h": {"glute_lobes": gl_w}})

        def pleat_off(si, z, th, sec):
            d = max(0.0, (0.20 - z) / (0.20 - skirt_hem_z))
            return 0.0095 * (d ** 1.2) * math.sin(12.0 * th)

        bm_sk = A.add_thick_tube_wall(None, sk_secs, n_seg=n_seg_sk, thickness=0.0048,
                                      offset_fn=pleat_off, close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Dress_PleatedSkirt", bm_sk, mats["Bottom"], col, torso))

        # Layer 2: Tailored open-front European cardigan (Top) covering shoulders fully up to neck!
        bm_cd = bmesh.new()
        n_cr, n_ca = 8, 20
        zs_c = [0.18 + (hz - 0.006 - 0.18) * (i / (n_cr - 1.0)) for i in range(n_cr)]
        o_grid, i_grid = [], []
        for ir, zz in enumerate(zs_c):
            t_h = ir / (n_cr - 1.0)
            gap_th = 0.18 + 0.16 * math.sin(t_h * math.pi * 0.85)
            th_s = gap_th
            th_e = 2.0 * math.pi - gap_th
            row_o, row_i = [], []
            for ia in range(n_ca):
                th = th_s + (ia / (n_ca - 1.0)) * (th_e - th_s)
                if th > math.pi:
                    th -= 2.0 * math.pi
                off = 0.0135 if zz > sz + 0.01 else 0.0155
                po = _surface_point_at(t_secs, zz, th, off)
                pi_ = _surface_point_at(t_secs, zz, th, off - 0.0052)
                row_o.append(bm_cd.verts.new(po))
                row_i.append(bm_cd.verts.new(pi_))
            o_grid.append(row_o)
            i_grid.append(row_i)

        for ir in range(n_cr - 1):
            for ia in range(n_ca - 1):
                bm_cd.faces.new((o_grid[ir][ia], o_grid[ir][ia + 1],
                                 o_grid[ir + 1][ia + 1], o_grid[ir + 1][ia]))
                bm_cd.faces.new((i_grid[ir][ia + 1], i_grid[ir][ia],
                                 i_grid[ir + 1][ia], i_grid[ir + 1][ia + 1]))
        for ir in range(n_cr - 1):
            bm_cd.faces.new((i_grid[ir][0], o_grid[ir][0], o_grid[ir + 1][0], i_grid[ir + 1][0]))
            bm_cd.faces.new((o_grid[ir][-1], i_grid[ir][-1], i_grid[ir + 1][-1], o_grid[ir + 1][-1]))
        for ia in range(n_ca - 1):
            bm_cd.faces.new((o_grid[0][ia + 1], o_grid[0][ia], i_grid[0][ia], i_grid[0][ia + 1]))
            bm_cd.faces.new((o_grid[-1][ia], o_grid[-1][ia + 1], i_grid[-1][ia + 1], i_grid[-1][ia]))
        objs.append(A.finish_mesh_object(f"{prefix}Cardigan_Body", bm_cd, mats["Top"], col, torso))

        add_belt(0.205, base_offset=0.015, mat_belt=mats["Accessory"],
                 mat_buckle=mats["MetalTrim"], width=0.022)

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Top"], col, style="three_quarter",
                                   offset_upper=0.011, offset_fore=0.010, prefix=prefix))

    elif archetype == "human_senior_coat":
        coat_hem_z = -prof.thigh_len * 0.78
        s_hip = _interp_sections(t_secs, 0.0)
        coat_secs = []
        for i in range(5):
            t = 1.0 - (i / 5.0)
            zz = coat_hem_z * t
            flare = 1.0 + 0.16 * t
            coat_secs.append({
                "z": zz, "cx": 0.0, "cy": 0.006 * t,
                "rx": (s_hip["rx"] + 0.020) * flare,
                "ry": (s_hip["ry"] + 0.026) * (1.0 + 0.22 * t),
            })
        for i in range(9):
            zz = (hz - 0.003) * (i / 8.0)
            sec = _interp_sections(t_secs, zz)
            ease = 0.0145 if zz > sz + 0.01 else 0.0195
            sec["rx"] += ease
            sec["ry"] += ease
            coat_secs.append(sec)

        bm_oc = A.add_thick_tube_wall(None, coat_secs, n_seg=22, thickness=0.0075,
                                      close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Overcoat_Body", bm_oc, mats["Top"], col, torso))

        add_lapels(0.28, hz - 0.008, mats["Top"], base_off=0.0195, width=0.050)
        col_s = [
            {"z": hz - 0.020, "cx": 0.0, "cy": prof.head_y * 0.85,
             "rx": prof.neck_rx * 1.56, "ry": prof.neck_ry * 1.44},
            {"z": hz + 0.028, "cx": 0.0, "cy": prof.head_y * 0.92,
             "rx": prof.neck_rx * 1.60, "ry": prof.neck_ry * 1.48},
        ]
        bm_col = A.add_thick_tube_wall(None, col_s, n_seg=20, thickness=0.0075,
                                       close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Overcoat_Collar", bm_col, mats["Top"], col, torso))

        bm_bt = bmesh.new()
        for zb in (0.04, 0.14, 0.24, 0.34):
            pb = _surface_point_at(t_secs, zb, 0.04, 0.0215)
            _add_button(bm_bt, pb, (0.0, 1.0, 0.0), radius=0.0092, thickness=0.0042)
        objs.append(A.finish_mesh_object(f"{prefix}Overcoat_Buttons", bm_bt, mats["MetalTrim"], col, torso))

        bm_pk = bmesh.new()
        for sign in (-1.0, 1.0):
            pp = _surface_point_at(t_secs, 0.04, sign * 0.56, 0.021)
            _add_beveled_box(bm_pk, pp, (0.092, 0.014, 0.034),
                             rot_euler=(0.0, 0.0, -sign * 0.48), bevel_w=0.0025)
        objs.append(A.finish_mesh_object(f"{prefix}Overcoat_Pockets", bm_pk, mats["Top"], col, torso))

        add_scarf(mats["Accessory"], hz - 0.018, with_tail=False)

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Top"], col, style="long",
                                   offset_upper=0.015, offset_fore=0.014, prefix=prefix))

    elif archetype == "human_child_hoodie":
        def hood_off(si, z, th, sec):
            if z > sz + 0.01:
                return 0.0135
            if z < 0.025:
                return 0.013
            return 0.017

        objs.append(make_torso_shell("Hoodie_Body", -0.024, hz - 0.002, 9, mats["Top"],
                                     hood_off, thickness=0.0055, n_seg=20))
        objs.append(make_torso_shell("Hoodie_WaistRib", -0.030, 0.018, 3, mats["Accessory"],
                                     lambda si, z, th, sec: 0.014, thickness=0.0048, n_seg=20))

        # Front kangaroo pouch pocket (curved patch hugging hoodie tummy!)
        bm_kp = bmesh.new()
        _add_curved_patch(bm_kp, t_secs, [0.030, 0.080, 0.125],
                          [-0.54 + (1.08 * k / 6.0) for k in range(7)],
                          off_outer=0.026, off_inner=0.014)
        objs.append(A.finish_mesh_object(f"{prefix}Hoodie_KangarooPocket", bm_kp, mats["Top"], col, torso))

        # Draped 3D hood resting cleanly behind neck & upper back
        bm_hd = bmesh.new()
        hd_curve = [
            _surface_point_at(t_secs, hz - 0.012, 0.62, 0.018),
            _surface_point_at(t_secs, hz - 0.008, 1.48, 0.024),
            _surface_point_at(t_secs, hz - 0.032, 2.32, 0.042),
            _surface_point_at(t_secs, hz - 0.048, math.pi, 0.056),
            _surface_point_at(t_secs, hz - 0.032, -2.32, 0.042),
            _surface_point_at(t_secs, hz - 0.008, -1.48, 0.024),
            _surface_point_at(t_secs, hz - 0.012, -0.62, 0.018),
        ]
        hd_rads = [
            (0.015, 0.017), (0.023, 0.026), (0.033, 0.040), (0.040, 0.048),
            (0.033, 0.040), (0.023, 0.026), (0.015, 0.017),
        ]
        _add_tube_curve(bm_hd, hd_curve, hd_rads, segs=10, cap_ends=True)
        objs.append(A.finish_mesh_object(f"{prefix}Hoodie_DrapedHood", bm_hd, mats["Top"], col, torso))

        bm_cord = bmesh.new()
        bm_ag = bmesh.new()
        for sign in (-1.0, 1.0):
            c_pts = [
                _surface_point_at(t_secs, hz - 0.014, sign * 0.28, 0.017),
                _surface_point_at(t_secs, hz - 0.065, sign * 0.25, 0.019),
                _surface_point_at(t_secs, hz - 0.120, sign * 0.23, 0.0195),
            ]
            _add_tube_curve(bm_cord, c_pts, [0.0036, 0.0034, 0.0032], segs=5, cap_ends=True)
            _add_beveled_box(bm_ag, c_pts[-1] + Vector((0.0, 0.0, -0.007)),
                             (0.0055, 0.0055, 0.014), bevel_w=0.001)
        objs.append(A.finish_mesh_object(f"{prefix}Hoodie_Drawstrings", bm_cord, mats["Accessory"], col, torso))
        objs.append(A.finish_mesh_object(f"{prefix}Hoodie_Aglets", bm_ag, mats["MetalTrim"], col, torso))

        objs.extend(_build_sleeves(prof, rig, mats["Top"], mats["Accessory"], col, style="long",
                                   offset_upper=0.012, offset_fore=0.011, prefix=prefix))

    elif archetype == "human_worker_hivis":
        # Layer 1: Dark navy work jacket covering entire torso & trapezius cleanly up to collar
        objs.append(make_torso_shell(
            "WorkJacket_Under", -0.02, hz - 0.002, 7, mats["Accessory"],
            lambda si, z, th, sec: 0.0125, thickness=0.0045, n_seg=14
        ))
        wc_secs = [
            {"z": hz - 0.020, "cx": 0.0, "cy": prof.head_y * 0.85,
             "rx": prof.neck_rx * 1.44, "ry": prof.neck_ry * 1.36},
            {"z": hz + 0.026, "cx": 0.0, "cy": prof.head_y * 0.92,
             "rx": prof.neck_rx * 1.32, "ry": prof.neck_ry * 1.24},
        ]
        bm_wcol = A.add_thick_tube_wall(None, wc_secs, n_seg=16, thickness=0.0065,
                                        close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}WorkJacket_Collar", bm_wcol, mats["Accessory"], col, torso))

        objs.extend(_build_sleeves(prof, rig, mats["Accessory"], mats["Accessory"], col, style="long",
                                   offset_upper=0.0135, offset_fore=0.0125, prefix=prefix))

        # Layer 2: EN ISO 20471 Hi-Vis Safety Vest (+7 mm outside work jacket!)
        objs.append(make_torso_shell(
            "HiVis_VestBody", 0.01, sz + 0.025, 6, mats["Top"],
            lambda si, z, th, sec: 0.0190, thickness=0.0052, n_seg=18
        ))
        bm_vs = bmesh.new()
        for sign in (-1.0, 1.0):
            pts = []
            for j in range(6):
                u = j / 5.0
                if u <= 0.5:
                    t = u * 2.0
                    zz = (sz - 0.04) + t * 0.088
                    th = sign * (0.48 + 0.25 * t)
                else:
                    t = (u - 0.5) * 2.0
                    zz = (sz + 0.048) - t * 0.088
                    th = sign * (math.pi - 0.55 - 0.25 * (1.0 - t))
                pts.append(_surface_point_at(t_secs, min(hz - 0.014, zz), th, 0.0185))
            _add_tube_curve(bm_vs, pts, [(0.040, 0.007)] * len(pts), segs=5, cap_ends=True)
        objs.append(A.finish_mesh_object(f"{prefix}HiVis_ShoulderYoke", bm_vs, mats["Top"], col, torso))

        # Layer 3: Crisp 3D EN ISO 20471 Retroreflective Silver Bands (MetalTrim)
        bm_ref = bmesh.new()
        for z_band in (0.085, 0.205):
            b_secs = _slice_sections(t_secs, [z_band - 0.024, z_band + 0.024])
            bm_b = A.add_thick_tube_wall(None, b_secs, n_seg=18, thickness=0.004,
                                         offset=0.0232, close_bottom=True, close_top=True)
            _append_bmesh(bm_ref, bm_b)
        for sign in (-1.0, 1.0):
            f_pts = [_surface_point_at(t_secs, 0.21 + t * (sz + 0.025 - 0.21), sign * 0.46, 0.0235)
                     for t in [i / 4.0 for i in range(5)]]
            _add_tube_curve(bm_ref, f_pts, [(0.023, 0.004)] * len(f_pts), segs=5, cap_ends=True)
            b_pts = [_surface_point_at(t_secs, 0.21 + t * (sz + 0.025 - 0.21),
                                       sign * (math.pi - 0.46), 0.0235)
                     for t in [i / 4.0 for i in range(5)]]
            _add_tube_curve(bm_ref, b_pts, [(0.023, 0.004)] * len(b_pts), segs=5, cap_ends=True)
        z_pts = [_surface_point_at(t_secs, 0.02 + t * (sz - 0.07), 0.0, 0.024)
                 for t in [i / 5.0 for i in range(6)]]
        _add_tube_curve(bm_ref, z_pts, [(0.0052, 0.0038)] * len(z_pts), segs=5, cap_ends=True)
        objs.append(A.finish_mesh_object(f"{prefix}HiVis_ReflectiveStripes", bm_ref,
                                         mats["MetalTrim"], col, torso))

    return objs


# ---------------------------------------------------------------------------
# 4. Lower Garments (STRICTLY ASCENDING Z — follows calf & thigh contours!)
# ---------------------------------------------------------------------------

def build_lower_garment(style, prof, rig, mats, col, prefix=""):
    """Build separate fitted 3D lower garments across Pelvis, Thigh_R/L, and Shin_R/L."""
    objs = []
    t_secs = A.get_torso_sections(prof)
    pelvis = rig["Pelvis"]

    if style == "bare_legs":
        pel_sub = _slice_sections(t_secs, [-0.095, -0.02, 0.06, 0.14])
        bm_sh = A.build_loft_bmesh(pel_sub, n_seg=18, cap_bottom=True, cap_top=True,
                                   cap_round_bottom=0.024, offset=0.006)
        objs.append(A.finish_mesh_object(f"{prefix}Dress_UnderShorts", bm_sh, mats["Bottom"], col, pelvis))
        return objs

    cfg = {
        "slim_jeans":    dict(off_p=0.010, off_t=0.011, off_s=0.012, belt=True,  cuff=True,  back_pk=True,  cargo=False),
        "chinos":        dict(off_p=0.011, off_t=0.012, off_s=0.013, belt=True,  cuff=False, back_pk=True,  cargo=False),
        "tights":        dict(off_p=0.005, off_t=0.005, off_s=0.006, belt=False, cuff=False, back_pk=False, cargo=False),
        "wool_trousers": dict(off_p=0.013, off_t=0.015, off_s=0.017, belt=False, cuff=False, back_pk=False, cargo=False),
        "cargo_work":    dict(off_p=0.013, off_t=0.016, off_s=0.018, belt=True,  cuff=False, back_pk=True,  cargo=True),
    }[style]

    k_z = prof.shoulder_z / 0.49
    z_top_waist = 0.125 * k_z
    z_bot_pel = -0.105 * k_z
    pel_sub = _slice_sections(t_secs, [z_bot_pel, -0.035 * k_z, 0.035 * k_z, z_top_waist])
    bm_pel = A.build_loft_bmesh(pel_sub, n_seg=22, cap_bottom=True, cap_top=True,
                                cap_round_bottom=0.028, offset=cfg["off_p"])
    objs.append(A.finish_mesh_object(f"{prefix}Trousers_Pelvis", bm_pel, mats["Bottom"], col, pelvis))

    # Subtle tailored rear patch pockets seated cleanly over lower glutes
    if cfg["back_pk"]:
        bm_bp = bmesh.new()
        z_pk = [-0.078 * k_z, -0.042 * k_z, -0.008 * k_z]
        for sign in (-1.0, 1.0):
            base_th = math.pi - 0.56 if sign > 0 else -math.pi + 0.56
            ths = [base_th - 0.22, base_th, base_th + 0.22]
            _add_curved_patch(bm_bp, t_secs, z_pk, ths,
                              off_outer=cfg["off_p"] + 0.0038, off_inner=cfg["off_p"] - 0.002)
        objs.append(A.finish_mesh_object(f"{prefix}Trousers_BackPockets", bm_bp, mats["Bottom"], col, pelvis))

    if cfg["belt"]:
        z_bl = z_top_waist - 0.015 * k_z
        b_sub = _slice_sections(t_secs, [z_bl - 0.015, z_bl + 0.015])
        bm_bl = A.add_thick_tube_wall(None, b_sub, n_seg=22, thickness=0.004,
                                      offset=cfg["off_p"] + 0.0045, close_bottom=True, close_top=True)
        objs.append(A.finish_mesh_object(f"{prefix}Trousers_Belt", bm_bl, mats["Accessory"], col, pelvis))
        pb = _surface_point_at(t_secs, z_bl, 0.0, cfg["off_p"] + 0.006)
        bm_bk = bmesh.new()
        _add_beveled_box(bm_bk, pb, (0.040, 0.009, 0.034), bevel_w=0.002)
        objs.append(A.finish_mesh_object(f"{prefix}Trousers_BeltBuckle", bm_bk, mats["MetalTrim"], col, pelvis))

    # Thigh & Shin trouser legs (ascending Z, seamless outward knee & hip dome balls!)
    for tag, sign in (("R", 1.0), ("L", -1.0)):
        th_secs = A.get_thigh_sections(prof, sign)
        bm_th = A.build_loft_bmesh(th_secs, n_seg=14, cap_bottom=True, cap_top=True,
                                   cap_round_bottom=prof.knee_r * 0.98,
                                   cap_round_top=prof.thigh_rx * 0.96,
                                   offset=cfg["off_t"])
        objs.append(A.finish_mesh_object(f"{prefix}Trousers_Thigh_{tag}", bm_th, mats["Bottom"],
                                         col, rig[f"Thigh_{tag}"]))

        sh_secs = A.get_shin_sections(prof, sign)
        z_hem = -prof.shin_len * (0.98 if style == "tights" else 0.93)
        s_zs = [z_hem, -prof.shin_len * 0.65, -prof.shin_len * 0.35,
                -prof.shin_len * 0.15, 0.010]
        s_sub = _slice_sections(sh_secs, s_zs)

        def shin_off(si, z, th, sec):
            base = cfg["off_s"]
            if style in ("wool_trousers", "cargo_work") and si <= 1:
                return base + 0.013 * (1.0 - si * 0.45)
            if style in ("slim_jeans", "chinos") and si == 0:
                return base + 0.006
            return base

        bm_sh = A.add_thick_tube_wall(None, s_sub, n_seg=14, thickness=0.0045,
                                      offset_fn=shin_off, close_bottom=True, close_top=False)
        # Outward upward (+Z) knee dome ball overlapping Thigh trouser knee seamlessly!
        bm_kcap = A.build_loft_bmesh(s_sub[-2:], n_seg=14, cap_bottom=False, cap_top=True,
                                     cap_round_top=prof.knee_r * 0.98, offset=cfg["off_s"])
        _append_bmesh(bm_sh, bm_kcap)
        objs.append(A.finish_mesh_object(f"{prefix}Trousers_Shin_{tag}", bm_sh, mats["Bottom"],
                                         col, rig[f"Shin_{tag}"]))

        if cfg["cuff"]:
            cf_sub = _slice_sections(sh_secs, [z_hem - 0.004, z_hem + 0.022])
            bm_cf = A.add_thick_tube_wall(None, cf_sub, n_seg=14, thickness=0.0042,
                                          offset=cfg["off_s"] + 0.009, close_bottom=True, close_top=True)
            objs.append(A.finish_mesh_object(f"{prefix}Jeans_Cuff_{tag}", bm_cf, mats["Bottom"],
                                             col, rig[f"Shin_{tag}"]))

        if cfg["cargo"]:
            bm_cg = bmesh.new()
            th_mid = _interp_sections(th_secs, -prof.thigh_len * 0.44)
            px = sign * (th_mid["rx"] + cfg["off_t"] + 0.006)
            _add_beveled_box(bm_cg, (px, -0.005, -prof.thigh_len * 0.44),
                             (0.020, 0.102, 0.122), bevel_w=0.003)
            objs.append(A.finish_mesh_object(f"{prefix}Cargo_Pocket_{tag}", bm_cg, mats["Bottom"],
                                             col, rig[f"Thigh_{tag}"]))
            bm_cf = bmesh.new()
            _add_beveled_box(bm_cf, (px + sign * 0.003, -0.005, -prof.thigh_len * 0.31),
                             (0.020, 0.108, 0.034), bevel_w=0.002)
            objs.append(A.finish_mesh_object(f"{prefix}Cargo_PocketFlap_{tag}", bm_cf, mats["Accessory"],
                                             col, rig[f"Thigh_{tag}"]))

            bm_kp = bmesh.new()
            _add_curved_patch(
                bm_kp, sh_secs, [-0.115, -0.055, 0.015],
                [-1.10 + (2.20 * k / 4.0) for k in range(5)],
                off_outer=cfg["off_s"] + 0.009, off_inner=cfg["off_s"] - 0.001
            )
            objs.append(A.finish_mesh_object(f"{prefix}Work_KneePad_{tag}", bm_kp, mats["Accessory"],
                                             col, rig[f"Shin_{tag}"]))

    return objs


# ---------------------------------------------------------------------------
# 5. Detailed 3D Footwear (soles resting strictly at world Z = 0.000 m!)
# ---------------------------------------------------------------------------

def build_shoes(style, prof, rig, mats, col, prefix=""):
    """Build detailed sculpted 3D European footwear parented to Foot_R & Foot_L."""
    objs = []
    ankle_h = prof.pelvis_z - prof.thigh_len - prof.shin_len
    L = prof.foot_len
    W = prof.foot_width
    heel_y = -L * 0.27
    toe_y = L * 0.73

    cfg = {
        "sneaker":    dict(sole_h=0.019, heel_drop=0.002, shaft_top=0.012, laces=True,  boot_zip=False, lugs=False, bare_instep=False),
        "trainer":    dict(sole_h=0.022, heel_drop=0.009, shaft_top=0.010, laces=True,  boot_zip=False, lugs=False, bare_instep=False),
        "ankle_boot": dict(sole_h=0.014, heel_drop=0.018, shaft_top=0.058, laces=False, boot_zip=True,  lugs=False, bare_instep=False),
        "dress_flat": dict(sole_h=0.010, heel_drop=0.008, shaft_top=-0.022,laces=False, boot_zip=False, lugs=False, bare_instep=True),
        "derby":      dict(sole_h=0.016, heel_drop=0.012, shaft_top=0.006, laces=True,  boot_zip=False, lugs=False, bare_instep=False),
        "work_boot":  dict(sole_h=0.024, heel_drop=0.012, shaft_top=0.068, laces=True,  boot_zip=False, lugs=True,  bare_instep=False),
    }[style]

    def build_longitudinal_loft(bm, profile_rows, n_seg=12, clamp_z_min=None):
        rings = []
        for yf, rx_w, z_bot, z_top, x_off in profile_rows:
            yy = heel_y + yf * L
            zc = 0.5 * (z_bot + z_top)
            rz_h = max(0.0025, 0.5 * (z_top - z_bot))
            ring = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                px = x_off + rx_w * math.cos(a)
                s_a = math.sin(a)
                pz = zc - rz_h * (abs(s_a) ** 0.72) if s_a < 0.0 else zc + rz_h * (s_a ** 0.90)
                if clamp_z_min is not None and pz < clamp_z_min:
                    pz = clamp_z_min
                ring.append(bm.verts.new((px, yy, pz)))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
        p_b = bm.verts.new((profile_rows[0][4], heel_y - 0.004,
                            0.5 * (profile_rows[0][2] + profile_rows[0][3])))
        p_f = bm.verts.new((profile_rows[-1][4], toe_y + 0.004,
                            0.5 * (profile_rows[-1][2] + profile_rows[-1][3])))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((p_b, rings[0][kn], rings[0][k]))
            bm.faces.new((rings[-1][k], rings[-1][kn], p_f))

    for tag, sign in (("R", 1.0), ("L", -1.0)):
        foot_pivot = rig[f"Foot_{tag}"]
        z0 = -ankle_h
        sh = cfg["sole_h"]
        hd = cfg["heel_drop"]

        bm_sole = bmesh.new()
        sole_rows = [
            (0.00, W * 0.41, z0,         z0 + sh + hd, 0.0),
            (0.16, W * 0.47, z0,         z0 + sh + hd, 0.0),
            (0.35, W * 0.44, z0 + hd * 0.35, z0 + sh + hd * 0.55, sign * 0.002),
            (0.58, W * 0.50, z0,         z0 + sh,      sign * 0.003),
            (0.82, W * 0.53, z0,         z0 + sh,      sign * 0.002),
            (0.95, W * 0.42, z0 + 0.002, z0 + sh * 0.92, -sign * 0.004),
            (1.00, W * 0.24, z0 + 0.005, z0 + sh * 0.85, -sign * 0.007),
        ]
        build_longitudinal_loft(bm_sole, sole_rows, n_seg=12, clamp_z_min=z0)
        if cfg["lugs"]:
            for yf in (0.12, 0.26, 0.60, 0.78):
                _add_beveled_box(bm_sole, (0.0, heel_y + yf * L, z0 + 0.004),
                                 (W * 0.86, 0.016, 0.008), bevel_w=0.0012)
        objs.append(A.finish_mesh_object(f"{prefix}Shoe_Sole_{tag}", bm_sole, mats["ShoeSole"], col, foot_pivot))

        bm_up = bmesh.new()
        zb = z0 + sh * 0.72
        if cfg["bare_instep"]:
            flat_rows = [
                (0.01, W * 0.40, zb + hd * 0.5, zb + 0.044, 0.0),
                (0.18, W * 0.45, zb + hd * 0.4, zb + 0.036, 0.0),
                (0.42, W * 0.43, zb,            zb + 0.020, sign * 0.002),
                (0.68, W * 0.48, zb,            zb + 0.028, sign * 0.002),
                (0.86, W * 0.46, zb,            zb + 0.026, -sign * 0.002),
                (0.98, W * 0.24, zb + 0.002,    zb + 0.018, -sign * 0.007),
            ]
            build_longitudinal_loft(bm_up, flat_rows, n_seg=12)
            objs.append(A.finish_mesh_object(f"{prefix}Shoe_Upper_{tag}", bm_up, mats["Shoes"], col, foot_pivot))

            bm_instep = A.build_loft_bmesh([
                {"z": zb + 0.014, "cx": 0.0, "cy": 0.022, "rx": prof.ankle_r * 1.02, "ry": prof.ankle_r * 1.35},
                {"z": -0.015,     "cx": 0.0, "cy": 0.004, "rx": prof.ankle_r * 0.94, "ry": prof.ankle_r * 1.08},
                {"z": 0.020,      "cx": 0.0, "cy": 0.000, "rx": prof.ankle_r * 0.96, "ry": prof.ankle_r * 1.08},
            ], n_seg=12, cap_bottom=True, cap_top=True)
            objs.append(A.finish_mesh_object(f"{prefix}Foot_InstepSkin_{tag}", bm_instep, mats["Skin"], col, foot_pivot))

            bm_bar = bmesh.new()
            _add_beveled_box(bm_bar, (0.0, heel_y + 0.66 * L, zb + 0.029),
                             (W * 0.55, 0.008, 0.005), bevel_w=0.001)
            objs.append(A.finish_mesh_object(f"{prefix}Shoe_LoaferBar_{tag}", bm_bar, mats["MetalTrim"], col, foot_pivot))
            continue

        toe_h = 0.044 if style == "work_boot" else (0.036 if style in ("sneaker", "trainer") else 0.032)
        upper_rows = [
            (0.01, W * 0.42, zb + hd * 0.5, 0.006, 0.0),
            (0.16, W * 0.46, zb + hd * 0.5, 0.010, 0.0),
            (0.36, W * 0.45, zb + hd * 0.2, 0.004, sign * 0.002),
            (0.56, W * 0.48, zb,            zb + toe_h * 1.38, sign * 0.003),
            (0.78, W * 0.50, zb,            zb + toe_h * 1.05, sign * 0.002),
            (0.93, W * 0.40, zb + 0.002,    zb + toe_h * 0.72, -sign * 0.004),
            (0.99, W * 0.21, zb + 0.005,    zb + toe_h * 0.48, -sign * 0.007),
        ]
        build_longitudinal_loft(bm_up, upper_rows, n_seg=12)

        shaft_top = cfg["shaft_top"]
        shaft_secs = [
            {"z": -0.028, "cx": 0.0, "cy": 0.004, "rx": prof.ankle_r * 1.24, "ry": prof.ankle_r * 1.38},
            {"z": 0.005,  "cx": 0.0, "cy": 0.000, "rx": prof.ankle_r * 1.18, "ry": prof.ankle_r * 1.26},
            {"z": max(0.014, shaft_top), "cx": 0.0, "cy": -0.002,
             "rx": prof.ankle_r * 1.22, "ry": prof.ankle_r * 1.28},
        ]
        _append_bmesh(bm_up, A.build_loft_bmesh(shaft_secs, n_seg=12, cap_bottom=True, cap_top=True))
        objs.append(A.finish_mesh_object(f"{prefix}Shoe_Upper_{tag}", bm_up, mats["Shoes"], col, foot_pivot))

        if cfg["laces"]:
            bm_ac = bmesh.new()
            _add_beveled_box(bm_ac, (0.0, heel_y + 0.44 * L, zb + toe_h * 1.30),
                             (W * 0.46, 0.018, 0.048), rot_euler=(-0.55, 0.0, 0.0), bevel_w=0.0035)
            for j in range(4):
                u = j / 3.0
                ly = heel_y + (0.64 - 0.18 * u) * L
                lz = zb + toe_h * (1.12 + 0.46 * u)
                _add_tube_curve(bm_ac, [(-W * 0.24, ly, lz), (0.0, ly, lz + 0.004), (W * 0.24, ly, lz)],
                                [0.0036, 0.0038, 0.0036], segs=5, cap_ends=True)
            if style == "work_boot":
                c_ring = [
                    {"z": shaft_top - 0.016, "cx": 0.0, "cy": -0.002,
                     "rx": prof.ankle_r * 1.32, "ry": prof.ankle_r * 1.38},
                    {"z": shaft_top + 0.008, "cx": 0.0, "cy": -0.002,
                     "rx": prof.ankle_r * 1.30, "ry": prof.ankle_r * 1.36},
                ]
                _append_bmesh(bm_ac, A.add_thick_tube_wall(None, c_ring, n_seg=14, thickness=0.008,
                                                           close_bottom=True, close_top=True))
            objs.append(A.finish_mesh_object(f"{prefix}Shoe_LacesTrim_{tag}", bm_ac, mats["Accessory"],
                                             col, foot_pivot))

            bm_ey = bmesh.new()
            for j in range(3):
                u = j / 2.0
                ly = heel_y + (0.60 - 0.15 * u) * L
                lz = zb + toe_h * (1.16 + 0.42 * u)
                for s_e in (-1.0, 1.0):
                    _add_button(bm_ey, (s_e * W * 0.26, ly, lz), (s_e * 0.5, 0.2, 0.8),
                                radius=0.0035, thickness=0.003)
            objs.append(A.finish_mesh_object(f"{prefix}Shoe_Eyelets_{tag}", bm_ey, mats["MetalTrim"],
                                             col, foot_pivot))

        if cfg["boot_zip"]:
            bm_bz = bmesh.new()
            zx = -sign * prof.ankle_r * 1.24
            _add_beveled_box(bm_bz, (zx, 0.002, 0.018), (0.006, 0.007, 0.072), bevel_w=0.001)
            _add_beveled_box(bm_bz, (zx - sign * 0.003, 0.002, 0.048), (0.005, 0.008, 0.014), bevel_w=0.001)
            objs.append(A.finish_mesh_object(f"{prefix}Boot_Zipper_{tag}", bm_bz, mats["MetalTrim"],
                                             col, foot_pivot))

    return objs
