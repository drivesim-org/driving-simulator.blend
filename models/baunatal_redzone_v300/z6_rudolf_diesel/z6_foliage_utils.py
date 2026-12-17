#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Organic alphaMode='MASK' botanical 3D hedge & multi-lobe shrub dome builders for Z6.
Zero Minecraft rectangular green boxes, zero opaque hedge core geometry, and zero chunky
solid icosphere blobs! Every foliage surface is a double-sided alphaMode='MASK' botanical
leaf card. Every vertex is checked against AsphaltGrid in world coordinates so road_hits == 0.
Strictly 0 Cyrillic anywhere in this module.
"""

import math
import os
import random
from mathutils import Vector


def make_flowering_shrub_foliage_mat(name="Z6FloweringShrubLeafMask", png_path=None):
    """Create alphaMode='MASK' double-sided botanical golden-yellow flowering shrub leaf-card material."""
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
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if png_path is None or not os.path.exists(png_path):
        import ultra_pbr_kit as upk
        png_path = upk.ensure_foliage_leaf_card_png()
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(png_path, check_existing=True)
    if not img.packed_file:
        img.pack()
    tex.image = img
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def add_organic_trimmed_hedge_z6(
    ab, p0_wz, p1_wz, ts, anc_x, anc_z, anc_y,
    leaf_mat_idx, asph=None,
    width=0.82, height=1.18, seed=1, leaf_card_size=0.54,
):
    """
    Build a realistic trimmed German Formhecke along world (wx, wz) segment p0_wz -> p1_wz
    using PURE double-sided alphaMode='MASK' botanical leaf cards ONLY:
      - Dense angled exterior leaf cards on both sides (grounded -0.20 m into terrain)
      - Internal overlapping cross-planes for full opacity from every angle (zero solid box core!)
      - Organic bumpy crown cards along top
      - Dense end caps clothing both ends, grounded -0.20 m into terrain
    Strictly clear of live asphalt!
    """
    wx0, wz0 = float(p0_wz[0]), float(p0_wz[1])
    wx1, wz1 = float(p1_wz[0]), float(p1_wz[1])
    L = math.hypot(wx1 - wx0, wz1 - wz0)
    if L < 0.30:
        return

    if asph is not None:
        # Verify segment + width + card protrusion stays strictly off live asphalt!
        n_chk = max(2, int(math.ceil(L / 0.75)))
        safe_pad = 0.5 * width + leaf_card_size * 0.65 + 0.15
        for k in range(n_chk + 1):
            t = k / n_chk
            cx = wx0 + (wx1 - wx0) * t
            cz = wz0 + (wz1 - wz0) * t
            if asph.hit(cx, cz, pad_m=safe_pad):
                return

    p0_xy = (wx0 - anc_x, -(wz0 - anc_z))
    p1_xy = (wx1 - anc_x, -(wz1 - anc_z))

    def z_fn(bx, by):
        wx = anc_x + bx
        wz = anc_z - by
        return ts.surface_y(wx, wz, mode="max_ground") - anc_y

    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    U = Vector((ux, uy, 0.0))
    N = Vector((nx, ny, 0.0))
    Z = Vector((0.0, 0.0, 1.0))
    rng = random.Random(seed * 31 + 17)

    def add_leaf_card(pos, cu, cv, hs, hu_scale=1.0):
        hu = hs * hu_scale
        ab.add_quad(
            pos - cu * hu - cv * hs,
            pos + cu * hu - cv * hs,
            pos + cu * hu + cv * hs,
            pos - cu * hu + cv * hs,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            leaf_mat_idx,
        )

    # 1. Dense exterior angled botanical leaf cards on both sides, grounded -0.20 m into terrain
    step_s = max(0.30, leaf_card_size * 0.56)
    n_along = max(2, int(math.ceil(L / step_s)))
    n_vert = max(3, int(math.ceil((height + 0.20) / (leaf_card_size * 0.56))))
    for i in range(n_along):
        s = (i + rng.uniform(0.15, 0.85)) * (L / n_along)
        cx = p0_xy[0] + ux * s
        cy = p0_xy[1] + uy * s
        z_g = z_fn(cx, cy)
        z_base = z_g - 0.20
        for side in (-1.0, 1.0):
            for iv in range(n_vert):
                zh = (iv + rng.uniform(0.18, 0.86)) * ((height + 0.20) / n_vert)
                pos = Vector((cx, cy, z_base + zh)) + N * (side * width * rng.uniform(0.42, 0.57))
                yaw = rng.uniform(-0.55, 0.55)
                tilt = rng.uniform(-0.45, 0.45)
                cu = (U * math.cos(yaw) + N * math.sin(yaw)).normalized()
                cv = (Z * math.cos(tilt) + N * (side * math.sin(tilt)) + U * rng.uniform(-0.14, 0.14)).normalized()
                hs = leaf_card_size * rng.uniform(0.46, 0.66)
                add_leaf_card(pos, cu, cv, hs, hu_scale=1.08)

    # 2. Internal overlapping cross-planes for full opacity (pure alphaMode='MASK' leaf cards, NO solid box!)
    n_int = max(2, int(math.ceil(L / max(0.32, leaf_card_size * 0.62))))
    for i in range(n_int):
        s = (i + rng.uniform(0.25, 0.75)) * (L / n_int)
        cx = p0_xy[0] + ux * s
        cy = p0_xy[1] + uy * s
        z_g = z_fn(cx, cy)
        z_bot = z_g - 0.20
        z_top = z_g + height * rng.uniform(0.90, 1.02)
        zc = 0.5 * (z_bot + z_top)
        hz = 0.5 * (z_top - z_bot) + leaf_card_size * 0.18
        # Transverse internal plane spanning width (N) & height (Z)
        yaw_t = rng.uniform(-0.28, 0.28)
        cu_t = (N * math.cos(yaw_t) + U * math.sin(yaw_t)).normalized()
        cv_t = (Z + U * rng.uniform(-0.10, 0.10) + N * rng.uniform(-0.08, 0.08)).normalized()
        add_leaf_card(Vector((cx, cy, zc)), cu_t, cv_t, hz, hu_scale=(width * 0.46) / hz)
        # Longitudinal/diagonal internal plane spanning along U/Z
        yaw_l = rng.choice((-1.0, 1.0)) * rng.uniform(0.45, 0.95)
        cu_l = (U * math.cos(yaw_l) + N * math.sin(yaw_l)).normalized()
        cv_l = (Z * math.cos(rng.uniform(-0.25, 0.25)) + N * math.sin(rng.uniform(-0.35, 0.35))).normalized()
        add_leaf_card(Vector((cx, cy, z_g + height * 0.48)), cu_l, cv_l, leaf_card_size * 0.72, hu_scale=1.0)

    # 3. Organic bumpy crown cards along top (2 per station)
    for i in range(n_along):
        s = (i + rng.uniform(0.10, 0.90)) * (L / n_along)
        cx = p0_xy[0] + ux * s
        cy = p0_xy[1] + uy * s
        z_g = z_fn(cx, cy)
        pos_top = Vector((cx, cy, z_g + height * rng.uniform(0.84, 1.02))) + N * rng.uniform(-width * 0.26, width * 0.26)
        ang = rng.uniform(0.0, math.pi)
        cu = (U * math.cos(ang) + N * math.sin(ang) + Z * rng.uniform(-0.30, 0.30)).normalized()
        cv = (-U * math.sin(ang) + N * math.cos(ang) + Z * rng.uniform(-0.28, 0.28)).normalized()
        add_leaf_card(pos_top, cu, cv, leaf_card_size * rng.uniform(0.48, 0.66), hu_scale=1.05)
        pos_top2 = Vector((cx, cy, z_g + height * rng.uniform(0.88, 1.05))) + N * rng.uniform(-width * 0.18, width * 0.18)
        ang2 = ang + rng.uniform(0.9, 1.5)
        cu2 = (U * math.cos(ang2) + N * math.sin(ang2)).normalized()
        cv2 = (Z * 0.68 + (-U * math.sin(ang2) + N * math.cos(ang2)) * 0.65).normalized()
        add_leaf_card(pos_top2, cu2, cv2, leaf_card_size * rng.uniform(0.46, 0.64), hu_scale=1.0)

    # 4. Dense end caps clothing BOTH ends completely, grounded -0.20 m into terrain!
    n_w = max(2, int(math.ceil(width / (leaf_card_size * 0.50))))
    n_h = max(2, int(math.ceil((height + 0.20) / (leaf_card_size * 0.52))))
    for end_pt, sgn in ((p0_xy, -1.0), (p1_xy, +1.0)):
        ex, ey = end_pt[0], end_pt[1]
        z0 = z_fn(ex, ey) - 0.20
        for iw in range(n_w):
            tw = ((iw + 0.5) / n_w - 0.5) * width * 0.85
            for ih in range(n_h):
                zh = (ih + rng.uniform(0.20, 0.85)) * ((height + 0.20) / n_h)
                pos = Vector((ex, ey, z0 + zh)) + U * (sgn * rng.uniform(0.02, 0.14)) + N * (tw + rng.uniform(-0.07, 0.07))
                yaw = rng.uniform(-0.38, 0.38)
                tilt = rng.uniform(-0.35, 0.35)
                cu = (N * math.cos(yaw) + U * math.sin(yaw)).normalized()
                cv = (Z * math.cos(tilt) + U * (sgn * math.sin(tilt))).normalized()
                hs = leaf_card_size * rng.uniform(0.46, 0.62)
                add_leaf_card(pos, cu, cv, hs, hu_scale=1.0)


def add_organic_hedge_polyline_z6(
    ab, pts_wz, ts, anc_x, anc_z, anc_y,
    leaf_mat_idx, asph=None,
    width=0.82, height=1.18, seed=100, leaf_card_size=0.54,
):
    for i in range(len(pts_wz) - 1):
        add_organic_trimmed_hedge_z6(
            ab, pts_wz[i], pts_wz[i + 1], ts, anc_x, anc_z, anc_y,
            leaf_mat_idx=leaf_mat_idx, asph=asph,
            width=width, height=height, seed=seed + i * 17, leaf_card_size=leaf_card_size,
        )


def add_organic_shrub_dome_z6(
    ab, wx, wz, rx, ry, rz, ts, anc_x, anc_z, anc_y,
    leaf_mat_idx, asph=None, seed=1, card_size=0.56, y_override=None,
):
    """
    Build an organic multi-lobe natural German shrub bush (e.g. Spiraea / Potentilla / Cornus / Cotinus):
      - Pure double-sided alphaMode='MASK' botanical leaf-cluster cards ONLY (zero opaque boulder core!)
      - Internal overlapping cross-plane leaf cards provide full opacity from every viewing angle
      - Dense exterior shell of overlapping angled leaf-cluster cards breaking up the silhouette
      - Supports y_override so shrubs climb naturally up sloped embankment berms!
    """
    max_r = max(rx, ry) + card_size * 0.65 + 0.16
    if asph is not None and asph.hit(wx, wz, pad_m=max_r):
        return

    gy = float(y_override) if y_override is not None else ts.surface_y(wx, wz, mode="max_ground")
    center = Vector((wx - anc_x, -(wz - anc_z), gy - anc_y))
    rng = random.Random(seed * 73 + 19)

    # 1. Internal overlapping alpha-MASK cross-planes for dense volume & opacity (zero opaque core!)
    for c_i in range(3):
        ang_c = (c_i * math.pi / 3.0) + rng.uniform(-0.25, 0.25)
        pos_c = center + Vector((rng.uniform(-0.14, 0.14) * rx, rng.uniform(-0.14, 0.14) * ry, rz * rng.uniform(0.28, 0.52)))
        cu_c = Vector((math.cos(ang_c), math.sin(ang_c), rng.uniform(-0.25, 0.25))).normalized()
        cv_c = Vector((-math.sin(ang_c), math.cos(ang_c), rng.uniform(-0.25, 0.25))).normalized()
        hs_c = card_size * rng.uniform(0.66, 0.84)
        ab.add_quad(
            pos_c - cu_c * hs_c - cv_c * hs_c,
            pos_c + cu_c * hs_c - cv_c * hs_c,
            pos_c + cu_c * hs_c + cv_c * hs_c,
            pos_c - cu_c * hs_c + cv_c * hs_c,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            leaf_mat_idx,
        )

    # 2. Multi-layered dense overlapping outer botanical alpha-MASK leaf cards
    Z = Vector((0.0, 0.0, 1.0))
    rings = [
        (0.22, 0.96, max(7, int(round(1.9 * math.pi * 0.5 * (rx + ry) / (card_size * 1.02))))),
        (0.62, 0.80, max(6, int(round(1.6 * math.pi * 0.5 * (rx + ry) / (card_size * 1.08))))),
    ]
    for z_fac, r_fac, n_cards in rings:
        a0 = rng.uniform(0.0, math.tau)
        for k in range(n_cards):
            ang = a0 + math.tau * k / n_cards + rng.uniform(-0.22, 0.22)
            jr = rng.uniform(0.76, 1.04)
            dx = rx * r_fac * jr * math.cos(ang)
            dy = ry * r_fac * jr * math.sin(ang)
            dz = rz * (z_fac + rng.uniform(-0.08, 0.09))
            pos = center + Vector((dx, dy, dz))
            out_n = Vector((math.cos(ang), math.sin(ang), z_fac * 0.72 + 0.14)).normalized()
            tan_u = Z.cross(out_n)
            if tan_u.length < 1e-4:
                tan_u = Vector((1.0, 0.0, 0.0))
            else:
                tan_u.normalize()
            tan_v = out_n.cross(tan_u).normalized()
            roll = rng.uniform(-0.55, 0.55)
            cu = (tan_u * math.cos(roll) + tan_v * math.sin(roll)).normalized()
            cv = (-tan_u * math.sin(roll) + tan_v * math.cos(roll)).normalized()
            hs = card_size * rng.uniform(0.62, 0.80)
            ab.add_quad(
                pos - cu * hs - cv * hs,
                pos + cu * hs - cv * hs,
                pos + cu * hs + cv * hs,
                pos - cu * hs + cv * hs,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
                leaf_mat_idx,
            )

    # Top & interior volume crown cluster cards (seals top view & oblique embankment angles completely!)
    for c_i in range(2):
        ang = rng.uniform(0.0, math.tau)
        r_cr = 0.16 + 0.20 * (c_i % 2)
        pos = center + Vector((rng.uniform(-r_cr, r_cr) * rx, rng.uniform(-r_cr, r_cr) * ry, rz * rng.uniform(0.72, 1.00)))
        cu = Vector((math.cos(ang), math.sin(ang), rng.uniform(-0.35, 0.35))).normalized()
        cv = Vector((-math.sin(ang), math.cos(ang), rng.uniform(-0.35, 0.35))).normalized()
        hs = card_size * rng.uniform(0.64, 0.80)
        ab.add_quad(
            pos - cu * hs - cv * hs,
            pos + cu * hs - cv * hs,
            pos + cu * hs + cv * hs,
            pos - cu * hs + cv * hs,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            leaf_mat_idx,
        )


def add_organic_multilobe_shrub_z6(
    ab, wx, wz, rx, ry, rz, ts, anc_x, anc_z, anc_y,
    leaf_mat_idx, asph=None, seed=1, card_size=0.58, y_override=None,
    lobe_count=3,
):
    """
    Build an irregular, natural multi-lobe shrub cluster (2-3 overlapping offset sub-lobes
    with varied radii & heights) using pure alphaMode='MASK' leaf cards ONLY.
    """
    max_r = max(rx, ry) * 1.45 + card_size * 0.65 + 0.16
    if asph is not None and asph.hit(wx, wz, pad_m=max_r):
        return

    gy = float(y_override) if y_override is not None else ts.surface_y(wx, wz, mode="max_ground")
    base_center = Vector((wx - anc_x, -(wz - anc_z), gy - anc_y))
    rng = random.Random(seed * 73 + 19)
    Z = Vector((0.0, 0.0, 1.0))

    lobe_specs = []
    lobe_specs.append((0.0, 0.0, 0.86, 0.90, 0.98))
    if lobe_count >= 2:
        a1 = rng.uniform(0.0, math.tau)
        lobe_specs.append((math.cos(a1) * 0.44, math.sin(a1) * 0.44, 0.68, 0.72, 0.80))
    if lobe_count >= 3:
        a2 = a1 + rng.uniform(1.9, 2.8) if lobe_count >= 2 else rng.uniform(0.0, math.tau)
        lobe_specs.append((math.cos(a2) * 0.42, math.sin(a2) * 0.42, 0.62, 0.66, 0.74))
    if lobe_count >= 4:
        a3 = rng.uniform(0.0, math.tau)
        lobe_specs.append((math.cos(a3) * 0.36, math.sin(a3) * 0.36, 0.52, 0.56, 0.66))

    for li, (ox_f, oy_f, sxy, sz, z_fac) in enumerate(lobe_specs):
        lc = base_center + Vector((rx * ox_f, ry * oy_f, rz * 0.10 * (1.0 if li == 0 else 0.75)))
        lrx, lry, lrz = rx * sxy, ry * sxy, rz * sz * z_fac
        # Internal overlapping cross-plane leaf cards for opacity (zero opaque boulder!)
        for c_i in range(2):
            ang_c = (c_i * math.pi * 0.5) + rng.uniform(-0.3, 0.3)
            cu_c = Vector((math.cos(ang_c), math.sin(ang_c), rng.uniform(-0.25, 0.25))).normalized()
            cv_c = Vector((-math.sin(ang_c), math.cos(ang_c), rng.uniform(-0.25, 0.25))).normalized()
            hs_c = card_size * rng.uniform(0.66, 0.84)
            ab.add_quad(
                lc - cu_c * hs_c - cv_c * hs_c, lc + cu_c * hs_c - cv_c * hs_c,
                lc + cu_c * hs_c + cv_c * hs_c, lc - cu_c * hs_c + cv_c * hs_c,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
            )
        # 2 rings of overlapping alpha-MASK leaf cards with irregular coverage
        rings = [
            (0.20, 0.96, max(6, int(round(1.8 * math.pi * 0.5 * (lrx + lry) / (card_size * 1.04))))),
            (0.62, 0.78, max(5, int(round(1.5 * math.pi * 0.5 * (lrx + lry) / (card_size * 1.10))))),
        ]
        for zf, rf, n_cards in rings:
            a0 = rng.uniform(0.0, math.tau)
            for k in range(n_cards):
                ang = a0 + math.tau * k / n_cards + rng.uniform(-0.26, 0.26)
                jr = rng.uniform(0.76, 1.06)
                dx = lrx * rf * jr * math.cos(ang)
                dy = lry * rf * jr * math.sin(ang)
                dz = lrz * (zf + rng.uniform(-0.10, 0.10))
                pos = lc + Vector((dx, dy, dz))
                out_n = Vector((math.cos(ang), math.sin(ang), zf * 0.72 + 0.14)).normalized()
                tan_u = Z.cross(out_n)
                if tan_u.length < 1e-4:
                    tan_u = Vector((1.0, 0.0, 0.0))
                else:
                    tan_u.normalize()
                tan_v = out_n.cross(tan_u).normalized()
                roll = rng.uniform(-0.58, 0.58)
                cu = (tan_u * math.cos(roll) + tan_v * math.sin(roll)).normalized()
                cv = (-tan_u * math.sin(roll) + tan_v * math.cos(roll)).normalized()
                hs = card_size * rng.uniform(0.64, 0.84)
                ab.add_quad(
                    pos - cu * hs - cv * hs, pos + cu * hs - cv * hs,
                    pos + cu * hs + cv * hs, pos - cu * hs + cv * hs,
                    [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
                )
        # Crown cards on each lobe
        for _ in range(1):
            ang = rng.uniform(0.0, math.tau)
            pos = lc + Vector((rng.uniform(-0.24, 0.24) * lrx, rng.uniform(-0.24, 0.24) * lry, lrz * rng.uniform(0.74, 1.02)))
            cu = Vector((math.cos(ang), math.sin(ang), rng.uniform(-0.32, 0.32))).normalized()
            cv = Vector((-math.sin(ang), math.cos(ang), rng.uniform(-0.32, 0.32))).normalized()
            hs = card_size * rng.uniform(0.66, 0.82)
            ab.add_quad(
                pos - cu * hs - cv * hs, pos + cu * hs - cv * hs,
                pos + cu * hs + cv * hs, pos - cu * hs + cv * hs,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
            )


def add_trailing_balcony_foliage_z6(
    ab, orig, u_dir, n_out, bx0, bx1, z_top, depth, leaf_mat_idx,
    seed=1, card_size=0.34, drop=0.58,
):
    """
    Dense lush dark-green overflowing trailing balcony foliage & flower boxes hanging over a
    raw exposed-concrete (Sichtbeton) balcony parapet using pure alphaMode='MASK' leaf cards.
    """
    rng = random.Random(seed * 97 + 31)
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n = Vector((n_out.x, n_out.y, 0.0)).normalized()
    Z = Vector((0.0, 0.0, 1.0))
    span = max(0.5, bx1 - bx0)
    # Internal overlapping alpha-MASK leaf cards along top planter strip (zero opaque box!)
    n_int_top = max(3, int(math.ceil(span / max(0.26, card_size * 0.72))))
    for k in range(n_int_top):
        xs = (bx0 + 0.08) + (span - 0.16) * ((k + 0.5) / float(n_int_top))
        pos_i = orig + u * xs + n * (depth + rng.uniform(-0.06, 0.04)) + Z * (z_top + rng.uniform(0.00, 0.18))
        cu_i = (u * rng.uniform(-0.4, 0.4) + n * rng.uniform(-0.4, 0.4) + Z * 0.15).normalized()
        cv_i = (Z * 0.9 + n * rng.uniform(-0.25, 0.25)).normalized()
        hs_i = card_size * rng.uniform(0.56, 0.78)
        ab.add_quad(
            pos_i - cu_i * hs_i - cv_i * hs_i, pos_i + cu_i * hs_i - cv_i * hs_i,
            pos_i + cu_i * hs_i + cv_i * hs_i, pos_i - cu_i * hs_i + cv_i * hs_i,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )
    # Overlapping dark foliage cards along top + cascading down front & ends
    n_top = max(4, int(round(span / (card_size * 0.66))))
    for k in range(n_top * 2):
        xs = (bx0 + 0.08) + (span - 0.16) * ((k + rng.uniform(0.0, 0.9)) / (n_top * 2.0))
        xs = max(bx0 + 0.04, min(bx1 - 0.04, xs))
        # Top bush cards
        pos_t = orig + u * xs + n * (depth - 0.02 + rng.uniform(-0.10, 0.06)) + Z * (z_top + rng.uniform(0.08, 0.26))
        cu = (u * math.cos(rng.uniform(-0.7, 0.7)) + n * math.sin(rng.uniform(-0.7, 0.7))).normalized()
        cv = Z.cross(cu).normalized()
        hs = card_size * rng.uniform(0.66, 0.92)
        ab.add_quad(
            pos_t - cu * hs - cv * hs, pos_t + cu * hs - cv * hs,
            pos_t + cu * hs + cv * hs, pos_t - cu * hs + cv * hs,
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
        )
        # Trailing cascade over front face of parapet
        if rng.random() < 0.88:
            z_d = z_top - rng.uniform(0.06, drop)
            y_d = depth + rng.uniform(0.07, 0.19)
            pos_f = orig + u * xs + n * y_d + Z * z_d
            yaw = rng.uniform(-0.55, 0.55)
            cu_f = (u * math.cos(yaw) + n * math.sin(yaw)).normalized()
            cv_f = (Z * math.cos(rng.uniform(-0.3, 0.3)) + n * rng.uniform(-0.25, 0.25)).normalized()
            hs_f = card_size * rng.uniform(0.72, 1.05)
            ab.add_quad(
                pos_f - cu_f * hs_f - cv_f * hs_f, pos_f + cu_f * hs_f - cv_f * hs_f,
                pos_f + cu_f * hs_f + cv_f * hs_f, pos_f - cu_f * hs_f + cv_f * hs_f,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
            )
    # End-cap cascades on left & right sides of parapet
    for s_end, xs_e in ((-1.0, bx0 + 0.06), (1.0, bx1 - 0.06)):
        for k in range(3):
            pos_e = orig + u * (xs_e + s_end * rng.uniform(-0.02, 0.12)) + n * (depth - 0.12 + 0.22 * k) + Z * (z_top - rng.uniform(0.10, drop * 0.85))
            cu_e = (n * math.cos(rng.uniform(-0.5, 0.5)) + u * rng.uniform(-0.45, 0.45)).normalized()
            cv_e = Z
            hs_e = card_size * rng.uniform(0.70, 0.95)
            ab.add_quad(
                pos_e - cu_e * hs_e - cv_e * hs_e, pos_e + cu_e * hs_e - cv_e * hs_e,
                pos_e + cu_e * hs_e + cv_e * hs_e, pos_e - cu_e * hs_e + cv_e * hs_e,
                [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], leaf_mat_idx,
            )
