#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-094 Cycle 3 helpers: hero close-up architecture, garden fences, steep-lane
curb chunks, retail/transit props, conforming RM zebra crosswalks, roof skylights
and solar PV arrays."""
from __future__ import annotations

import math
import random

from mapkit import furniture_de


# ---------------------------------------------------------------------------
# Material registration
# ---------------------------------------------------------------------------

def register_c3_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("PlasterTerracottaDE", (0.78, 0.55, 0.44), 0.82, 0.0, 0.22),
        ("PlasterApricotDE", (0.85, 0.72, 0.55), 0.82, 0.0, 0.22),
        ("PlasterCreamWarmDE", (0.87, 0.82, 0.70), 0.82, 0.0, 0.22),
        ("ShutterSageDE", (0.44, 0.54, 0.42), 0.62, 0.05, 0.25),
        ("ShutterBlueDE", (0.24, 0.34, 0.48), 0.58, 0.08, 0.28),
        ("ShutterCreamDE", (0.84, 0.80, 0.70), 0.62, 0.03, 0.25),
        ("ShutterBurgundyDE", (0.42, 0.16, 0.16), 0.62, 0.05, 0.25),
        ("PlayRedDE", (0.76, 0.24, 0.16), 0.64, 0.02, 0.25),
        ("PlayYellowDE", (0.88, 0.72, 0.18), 0.64, 0.02, 0.25),
        ("PlayBlueDE", (0.20, 0.46, 0.74), 0.64, 0.02, 0.25),
        ("PlayGreenDE", (0.24, 0.56, 0.34), 0.64, 0.02, 0.25),
        ("PaddockWhiteDE", (0.82, 0.80, 0.74), 0.78, 0.0, 0.20),
        ("RM_ZebraWhiteDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        ("SolarPVBlueDE", (0.055, 0.105, 0.25), 0.24, 0.30, 0.45),
        ("ChainLinkSteelDE", (0.42, 0.45, 0.46), 0.50, 0.45, 0.30),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Ensure furniture textured materials (solar panel PV, NVV timetable) are bound.
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Low-level geometry primitives (world coords: x East, y Up, z South)
# ---------------------------------------------------------------------------

def emit_wquad(scene, wpts, mat, nx_ref=None, nz_ref=None, force_up=False, uvs=None, smooth=False):
    lpts = [scene.to_local(*p) for p in wpts]
    if force_up:
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, smooth=smooth, force_up=True)
        return
    a, b, c, d = lpts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx_ref is not None and (cnx * nx_ref + cny * (-nz_ref)) < 0.0:
        lpts = [a, d, c, b]
    if uvs is not None:
        if lpts[0] is not a:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)
    else:
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, smooth=smooth)


def emit_wtri(scene, wpts, mat, nx_ref, nz_ref, uvs=None, smooth=False):
    lpts = [scene.to_local(*p) for p in wpts]
    a, b, c = lpts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if (cnx * nx_ref + cny * (-nz_ref)) < 0.0:
        lpts = [a, c, b]
        if uvs is not None:
            uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_up_quad(scene, wpts, mat, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Emit a quad whose normal points upward (+Y world), with explicit UV rect."""
    lp = [scene.to_local(*p) for p in wpts]
    a, b, c, d = lp
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    # upward normal is local +Z
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    u0, v0, u1, v1 = uv_rect
    if nz >= 0.0:
        pts = [a, b, c, d]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        pts = [a, d, c, b]
        uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_hexa(scene, pts8, mat, skip_bottom=False, uv_s=1.0, skip_faces=()):
    """Add a convex hexahedron from 8 world points (ring p0..p3 at end A, p4..p7 at end B).
    Shares 8 vertices (minimal vertex budget) and auto-orients faces outward."""
    lp = [scene.to_local(*p) for p in pts8]
    cx = sum(p[0] for p in lp) / 8.0
    cy = sum(p[1] for p in lp) / 8.0
    cz = sum(p[2] for p in lp) / 8.0
    vids = [scene.mesh.add_vert(*p) for p in lp]
    faces = [
        ("bottom", (0, 3, 2, 1)),
        ("top", (4, 5, 6, 7)),
        ("s0", (0, 1, 5, 4)),
        ("s1", (1, 2, 6, 5)),
        ("s2", (2, 3, 7, 6)),
        ("s3", (3, 0, 4, 7)),
    ]
    for fname, idx4 in faces:
        if skip_bottom and fname == "bottom":
            continue
        if fname in skip_faces:
            continue
        a, b, c, d = (lp[idx4[0]], lp[idx4[1]], lp[idx4[2]], lp[idx4[3]])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        fcx = (a[0] + b[0] + c[0] + d[0]) * 0.25 - cx
        fcy = (a[1] + b[1] + c[1] + d[1]) * 0.25 - cy
        fcz = (a[2] + b[2] + c[2] + d[2]) * 0.25 - cz
        dot = nx * fcx + ny * fcy + nz * fcz
        order = idx4 if dot >= 0.0 else (idx4[0], idx4[3], idx4[2], idx4[1])
        ids = [vids[k] for k in order]
        scene.mesh.add_face(ids, mat, uvs=[(0.0, 0.0), (uv_s, 0.0), (uv_s, uv_s), (0.0, uv_s)], smooth=False)


def add_box8(scene, cx, cz, y0, y1, sx, sz, mat, yaw=0.0, skip_bottom=True):
    """Vertical oriented box (8 shared verts) from y0 to y1."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5
    corners = [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
    pts = []
    for yy in (y0, y1):
        for lx, lz in corners:
            pts.append((cx + lx * ca - lz * sa, yy, cz + lx * sa + lz * ca))
    add_hexa(scene, pts, mat, skip_bottom=skip_bottom)


def add_beam(scene, a, b, w, h, mat, skip_ends=False):
    """Sloped rectangular beam from world point a to b (centerline endpoints). 8 verts."""
    ax, ay, az = a
    bx, by, bz = b
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    dx, dy, dz = dx / L, dy / L, dz / L
    sx, sz = -dz, dx
    sl = math.sqrt(sx * sx + sz * sz)
    if sl < 1e-5:
        sx, sz, sl = 1.0, 0.0, 1.0
    sx, sz = sx / sl, sz / sl
    ux = -sz * dy
    uy = sz * dx - sx * dz
    uz = sx * dy
    ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    if ul < 1e-5:
        ux, uy, uz, ul = 0.0, 1.0, 0.0, 1.0
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    if uy < 0.0:
        ux, uy, uz = -ux, -uy, -uz
    hw, hh = w * 0.5, h * 0.5
    cs_ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    pts = []
    for ox, oy, oz in (a, b):
        for cs, cu in cs_ring:
            pts.append((ox + sx * hw * cs + ux * hh * cu,
                        oy + uy * hh * cu,
                        oz + sz * hw * cs + uz * hh * cu))
    skip_faces = ("s0", "s1", "s2", "s3") if skip_ends else ()
    add_hexa(scene, pts, mat, skip_bottom=False, skip_faces=skip_faces)


def add_compact_window_h(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple",
                         with_sill=False, shutter_mat=None):
    """Local copy of compact proud-framed window helper (for hero retail buildings)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    try:
        for _uu in (u0 - 0.16, u1 + 0.16):
            for _dd in (0.06, 0.16):
                if scene.is_asphalt(p0x + ux * _uu + nx * _dd, p0z + uz * _uu + nz * _dd):
                    return
    except Exception:
        pass

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    quad(u0 - 0.11, u1 + 0.11, y0 - 0.11, y1 + 0.11, 0.030, frame_mat)
    quad(u0, u1, y0, y1, 0.040, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style != "simple":
        quad(uc - 0.042, uc + 0.042, y0, y1, 0.048, frame_mat)
    if style == "shuttered" and shutter_mat:
        sw = min(ww * 0.44, 0.50)
        quad(u0 - sw - 0.022, u0 - 0.022, y0, y1, 0.036, shutter_mat)
        quad(u1 + 0.022, u1 + sw + 0.022, y0, y1, 0.036, shutter_mat)
    if with_sill:
        quad(u0 - 0.12, u1 + 0.12, y0 - 0.135, y0 - 0.065, 0.085, frame_mat)


# ---------------------------------------------------------------------------
# Lightweight organic privet hedge (alphaMode=MASK leaf cards + inner dark body)
# ---------------------------------------------------------------------------

def _line_clear_wide(scene, a, b, half_w=1.05, step=0.85):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 0.5:
        return False
    nx, nz = -dz / L, dx / L
    n = max(1, int(math.ceil(L / step)))
    for k in range(n + 1):
        t = k / float(n)
        x, z = a[0] + dx * t, a[1] + dz * t
        if not (BBOX_MARGIN[0] + 2.0 <= x <= BBOX_MARGIN[1] - 2.0 and BBOX_MARGIN[2] + 2.0 <= z <= BBOX_MARGIN[3] - 2.0):
            return False
        for s in (-half_w, -half_w * 0.5, 0.0, half_w * 0.5, half_w):
            px, pz = x + nx * s, z + nz * s
            if not (BBOX_MARGIN[0] + 1.5 <= px <= BBOX_MARGIN[1] - 1.5 and BBOX_MARGIN[2] + 1.5 <= pz <= BBOX_MARGIN[3] - 1.5):
                return False
            if scene.is_asphalt(px, pz):
                return False
    return True


def _build_compact_hedge(scene, a, b, height=1.08, width=0.78, seed=1, step=0.85):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    nst = max(2, int(round(L / step)))
    rng = random.Random(int(seed))
    stations = []
    for i in range(nst + 1):
        t = i / float(nst)
        wx, wz = a[0] + dx * t, a[1] + dz * t
        gy = float(scene.fsb.hgt_at(wx, wz))
        stations.append((wx, wz, gy))
    bw = width * 0.48
    h_sc = height * 0.80
    rings = []
    for i, (wx, wz, gy) in enumerate(stations):
        i0 = max(0, i - 1)
        i1 = min(nst, i + 1)
        tx, tz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        hl = bw * 0.5
        yb = gy - 0.20
        yt = gy + h_sc
        rings.append([
            (wx + nx * hl, yb, wz + nz * hl),
            (wx - nx * hl, yb, wz - nz * hl),
            (wx - nx * hl * 0.74, yt, wz - nz * hl * 0.74),
            (wx + nx * hl * 0.74, yt, wz + nz * hl * 0.74),
        ])
    body_mat = "BotanicalLeafDarkDE"
    for i in range(nst):
        a0, b0, c0, d0 = rings[i]
        a1, b1, c1, d1 = rings[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1), (a0, b0, a1, b1)):
            l0 = scene.to_local(*pa0)
            l1 = scene.to_local(*pb0)
            l2 = scene.to_local(*pb1)
            l3 = scene.to_local(*pa1)
            vids = [scene.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
            scene.mesh.add_face(vids, body_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    card = 0.46
    for i, (wx, wz, gy) in enumerate(stations):
        i0 = max(0, i - 1)
        i1 = min(nst, i + 1)
        tx, tz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ux, uz = tx / tl, tz / tl
        nx, nz = -uz, ux

        def emit_card(px, py, pz, yaw_rad, tilt_rad, size):
            cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
            ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
            u_vec = (cy * ct, st, sy * ct)
            v_vec = (-sy, 0.90, cy)
            c_loc = scene.to_local(px, py, pz)
            mat_c = "BotanicalLeafMaskDE" if ((i + int(yaw_rad * 10)) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.54, size * 0.50, mat_name=mat_c)

        for side in (-1.0, 1.0):
            for tier in (0.30, 0.72, 0.98):
                lat = side * (0.5 * width * (1.0 - 0.16 * max(0.0, tier - 0.75) / 0.25) + rng.uniform(-0.05, 0.07))
                y_cur = gy + height * tier + rng.uniform(-0.04, 0.05)
                px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
                pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                emit_card(px, y_cur, pz, yaw_c, rng.uniform(-0.35, 0.35), card * rng.uniform(0.88, 1.12))
        for kt in (-0.30, 0.0, 0.30):
            lat = kt * width
            px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
            pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
            y_cur = gy + height * 0.99 - 0.10 * (kt * 2.0) ** 2 + rng.uniform(-0.04, 0.05)
            emit_card(px, y_cur, pz, rng.uniform(0, math.tau), math.pi * 0.5 + rng.uniform(-0.5, 0.5),
                      card * rng.uniform(0.90, 1.12))
        if i in (0, nst):
            sgn = -1.0 if i == 0 else 1.0
            for iw in (-0.26, 0.0, 0.26):
                for ih in (0.32, 0.72, 1.0):
                    ex = wx + ux * sgn * rng.uniform(0.02, 0.14) + nx * iw * width
                    ez = wz + uz * sgn * rng.uniform(0.02, 0.14) + nz * iw * width
                    ey = gy + height * ih + rng.uniform(-0.04, 0.05)
                    yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.5, 0.5)
                    emit_card(ex, ey, ez, yaw_c, rng.uniform(-0.35, 0.35), card * rng.uniform(0.85, 1.05))


def add_compact_hedge(scene, seg, height=1.08, width=0.78, seed=1, max_off=4.5):
    """Terrain-draped privet hedge; slides laterally off asphalt and rolls back on any vertex incursion."""
    (x0, z0), (x1, z1) = seg
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    hw = width * 0.5 + 0.62
    for off in (0.0, 0.7, -0.7, 1.4, -1.4, 2.0, -2.0, 2.7, -2.7, 3.4, -3.4, max_off, -max_off):
        pa = (x0 + nx * off, z0 + nz * off)
        pb = (x1 + nx * off, z1 + nz * off)
        if not _line_clear_wide(scene, pa, pb, half_w=hw, step=0.85):
            continue
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            _build_compact_hedge(scene, pa, pb, height=height, width=width, seed=seed)
        except Exception:
            _rollback_c3(scene, v0, f0, cp0)
            continue
        if _check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            return True
        _rollback_c3(scene, v0, f0, cp0)
    return False


# ---------------------------------------------------------------------------
# Roof skylights & tilted solar PV arrays
# ---------------------------------------------------------------------------

def _roof_slope_info(bh):
    if getattr(bh, "roof", None) not in ("gable", "hip"):
        return []
    if getattr(bh, "n_edges", 0) != 4:
        return []
    faces = bh.faces
    L0 = faces["0"]["L"]
    L1 = faces["1"]["L"]
    slope_edges = (0, 2) if L0 >= L1 else (1, 3)
    ov = 0.32
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + float(getattr(bh, "roof_h", 1.8))
    out = []
    for ei in slope_edges:
        fr = faces[str(ei)]
        opp = faces[str((ei + 2) % 4)]
        dx = opp["p0"][0] - fr["p0"][0]
        dz = opp["p0"][1] - fr["p0"][1]
        D = abs(dx * fr["nx"] + dz * fr["nz"])
        if D < 2.8:
            continue
        tan_t = (y_r - y_e) / (0.5 * D + ov)
        U = (-fr["nx"], tan_t, -fr["nz"])
        ul = math.sqrt(U[0] ** 2 + U[1] ** 2 + U[2] ** 2) or 1.0
        U = (U[0] / ul, U[1] / ul, U[2] / ul)
        E = (fr["ux"], 0.0, fr["uz"])
        N = (E[1] * U[2] - E[2] * U[1], E[2] * U[0] - E[0] * U[2], E[0] * U[1] - E[1] * U[0])
        if N[1] < 0.0 or (N[0] * fr["nx"] + N[2] * fr["nz"]) < 0.0:
            N = (-N[0], -N[1], -N[2])
        out.append({"edge": ei, "fr": fr, "D": D, "y_e": y_e, "y_r": y_r, "ov": ov, "N": N, "L": fr["L"]})
    return out


def _slope_pt(sl, u, d, off=0.0):
    fr = sl["fr"]
    wx = fr["p0"][0] + fr["ux"] * u - fr["nx"] * d
    wz = fr["p0"][1] + fr["uz"] * u - fr["nz"] * d
    wy = sl["y_e"] + (sl["y_r"] - sl["y_e"]) * (d + sl["ov"]) / (0.5 * sl["D"] + sl["ov"])
    return (wx + sl["N"][0] * off, wy + sl["N"][1] * off, wz + sl["N"][2] * off)


def add_roof_skylights_and_solar(scene, bh, idx, area, roof, n_edges):
    if roof not in ("gable", "hip") or n_edges != 4:
        return
    if area < 32.0 or area > 560.0:
        return
    sls = _roof_slope_info(bh)
    if not sls:
        return
    south = max(sls, key=lambda sl: sl["fr"]["nz"])
    has_solar = False
    if (south["fr"]["nz"] > 0.25 and south["D"] >= 5.2 and south["L"] >= 6.5 and idx % 3 == 0):
        L = south["L"]
        D = south["D"]
        n_cols = 3 if L >= 10.5 else 2
        pw, gap = 1.18, 0.10
        tot_w = n_cols * pw + (n_cols - 1) * gap
        if tot_w <= L - 1.6:
            u0 = 0.5 * L - 0.5 * tot_w
            d0 = max(0.8, D * 0.24)
            ph = min(1.12, D * 0.20)
            d1 = d0 + ph
            if d1 < 0.5 * D - 0.15:
                for c in range(n_cols):
                    ua = u0 + c * (pw + gap)
                    ub = ua + pw
                    p00 = _slope_pt(south, ua, d0, 0.10)
                    p10 = _slope_pt(south, ub, d0, 0.10)
                    p11 = _slope_pt(south, ub, d1, 0.17)
                    p01 = _slope_pt(south, ua, d1, 0.17)
                    emit_up_quad(scene, [p00, p10, p11, p01], "FurnDE_SolarPanel", uv_rect=(0.0, 0.0, 1.0, 1.0))
                for dd in (d0 + 0.16, d1 - 0.16):
                    pA = _slope_pt(south, u0 - 0.05, dd, 0.055)
                    pB = _slope_pt(south, u0 + tot_w + 0.05, dd, 0.055)
                    add_beam(scene, pA, pB, 0.045, 0.045, "GalvSteelDE")
                has_solar = True
    if (not has_solar and idx % 3 == 2) or (has_solar and idx % 2 == 0):
        return
    sl = sls[(idx // 3) % len(sls)]
    if has_solar and sl is south:
        others = [s for s in sls if s is not south]
        if others:
            sl = others[0]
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
    f00 = _slope_pt(sl, u0 - 0.08, d0 - 0.09, 0.032)
    f10 = _slope_pt(sl, u1 + 0.08, d0 - 0.09, 0.032)
    f11 = _slope_pt(sl, u1 + 0.08, d1 + 0.09, 0.032)
    f01 = _slope_pt(sl, u0 - 0.08, d1 + 0.09, 0.032)
    emit_up_quad(scene, [f00, f10, f11, f01], "GalvSteelDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    g00 = _slope_pt(sl, u0, d0, 0.045)
    g10 = _slope_pt(sl, u1, d0, 0.045)
    g11 = _slope_pt(sl, u1, d1, 0.045)
    g01 = _slope_pt(sl, u0, d1, 0.045)
    emit_up_quad(scene, [g00, g10, g11, g01], "THA7WindowAtlasDE", uv_rect=(0.06, 0.08, 0.44, 0.88))


# ---------------------------------------------------------------------------
# Garden fences (wooden / picket / chain-link) with gate posts
# ---------------------------------------------------------------------------

BBOX_MARGIN = (1504.0, 2596.0, -10696.0, -9554.0)


def _check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    for v in scene.mesh.verts[v0:]:
        wx = v[0] + ax
        wz = -v[1] + az
        if scene.is_asphalt(wx, wz):
            return False
    return True


def _rollback_c3(scene, v0, f0, cp0):
    del scene.mesh.faces[f0:]
    del scene.mesh.face_mats[f0:]
    del scene.mesh.face_uvs[f0:]
    del scene.mesh.face_smooth[f0:]
    del scene.mesh.verts[v0:]
    del scene.curb_profiles[cp0:]


def _line_clear(scene, a, b, clear_r=0.24, step=0.65):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 0.5:
        return False
    n = max(1, int(math.ceil(L / step)))
    for k in range(n + 1):
        t = k / float(n)
        x, z = a[0] + dx * t, a[1] + dz * t
        if not (BBOX_MARGIN[0] + 2.0 <= x <= BBOX_MARGIN[1] - 2.0 and BBOX_MARGIN[2] + 2.0 <= z <= BBOX_MARGIN[3] - 2.0):
            return False
        if scene.is_asphalt(x, z):
            return False
        for r in (clear_r, clear_r * 0.55):
            for j in range(8):
                ang = j * math.pi / 4.0
                if scene.is_asphalt(x + r * math.cos(ang), z + r * math.sin(ang)):
                    return False
    return True


def _build_fence(scene, a, b, style="wood", height=1.05, seed=1):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    ux, uz = dx / L, dz / L
    yaw = math.atan2(uz, ux)
    span = 2.35 if style != "chainlink" else 2.6
    nspans = max(2, int(round(L / span)))
    span_l = L / nspans
    gys = []
    for i in range(nspans + 1):
        t = i * span_l
        px, pz = a[0] + ux * t, a[1] + uz * t
        gys.append(float(scene.fsb.hgt_at(px, pz)))
    gate_span = nspans // 2
    if style == "chainlink":
        post_mat = "ChainLinkSteelDE"
        rail_mat = "ChainLinkSteelDE"
        post_w = 0.065
        post_h = 1.30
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
    # posts
    for i in range(nspans + 1):
        t = i * span_l
        px, pz = a[0] + ux * t, a[1] + uz * t
        gy = gys[i]
        is_gatepost = (i == gate_span or i == gate_span + 1)
        if is_gatepost:
            pw = 0.15
            add_box8(scene, px, pz, gy - 0.35, gy + post_h + 0.22, pw, pw, post_mat, yaw=yaw)
            add_box8(scene, px, pz, gy + post_h + 0.22, gy + post_h + 0.29, pw + 0.06, pw + 0.06, post_mat, yaw=yaw)
        else:
            add_box8(scene, px, pz, gy - 0.35, gy + post_h, post_w, post_w, post_mat, yaw=yaw)
    # gate leaf on gate_span (closed)
    g0t = gate_span * span_l
    g1t = (gate_span + 1) * span_l
    gy0, gy1 = gys[gate_span], gys[gate_span + 1]
    if style == "chainlink":
        for lv in (0.16, 0.65, 1.18):
            p0 = (a[0] + ux * g0t, gy0 + lv, a[1] + uz * g0t)
            p1 = (a[0] + ux * g1t, gy1 + lv, a[1] + uz * g1t)
            add_beam(scene, p0, p1, 0.035, 0.035, rail_mat)
        # diagonal gate brace
        add_beam(scene, (a[0] + ux * g0t, gy0 + 0.18, a[1] + uz * g0t),
                 (a[0] + ux * g1t, gy1 + 1.16, a[1] + uz * g1t), 0.03, 0.03, "GalvSteelDE")
    else:
        for lv in (0.24, 0.78):
            p0 = (a[0] + ux * g0t, gy0 + lv, a[1] + uz * g0t)
            p1 = (a[0] + ux * g1t, gy1 + lv, a[1] + uz * g1t)
            add_beam(scene, p0, p1, 0.045, 0.09, rail_mat)
        add_beam(scene, (a[0] + ux * g0t, gy0 + 0.28, a[1] + uz * g0t),
                 (a[0] + ux * g1t, gy1 + 0.74, a[1] + uz * g1t), 0.035, 0.06, rail_mat)
        nsl = max(2, int(round((g1t - g0t) / 0.34)))
        for k in range(1, nsl):
            tt = g0t + (g1t - g0t) * k / float(nsl)
            gy_t = gy0 + (gy1 - gy0) * (k / float(nsl))
            px, pz = a[0] + ux * tt, a[1] + uz * tt
            add_box8(scene, px, pz, gy_t + 0.18, gy_t + height - 0.05, 0.07, 0.022, rail_mat, yaw=yaw)
    # regular spans
    for i in range(nspans):
        if i == gate_span:
            continue
        t0, t1 = i * span_l, (i + 1) * span_l
        x0, z0 = a[0] + ux * t0, a[1] + uz * t0
        x1, z1 = a[0] + ux * t1, a[1] + uz * t1
        gy0, gy1 = gys[i], gys[i + 1]
        if style == "chainlink":
            for lv in (0.16, 0.65, 1.18):
                add_beam(scene, (x0, gy0 + lv, z0), (x1, gy1 + lv, z1), 0.032, 0.032, rail_mat)
            # diagonal lattice wires (2 per span)
            add_beam(scene, (x0, gy0 + 0.18, z0), (x1, gy1 + 1.14, z1), 0.018, 0.018, rail_mat)
            add_beam(scene, (x0, gy0 + 1.14, z0), (x1, gy1 + 0.18, z1), 0.018, 0.018, rail_mat)
        else:
            for lv in (0.44, 0.86):
                add_beam(scene, (x0, gy0 + lv, z0), (x1, gy1 + lv, z1), 0.035, 0.085, rail_mat)
            if style == "picket":
                nsl = max(2, int(round(span_l / 0.32)))
                for k in range(1, nsl):
                    tt = k / float(nsl)
                    px = x0 + (x1 - x0) * tt
                    pz = z0 + (z1 - z0) * tt
                    gy_t = gy0 + (gy1 - gy0) * tt
                    add_box8(scene, px, pz, gy_t + 0.18, gy_t + height - 0.04, 0.065, 0.022, rail_mat, yaw=yaw)


def add_garden_fence(scene, seg, style="wood", height=1.05, seed=1, prefer_yard_side=True):
    """Add terrain-following wooden/picket/chain-link fence with gate posts; rolls back if any vertex on asphalt.
    Cycle 4: chain-link delegates to ks094_c4_helpers alpha-MASK diamond wire-mesh fence builder."""
    if style == "chainlink":
        try:
            import ks094_c4_helpers as c4
            return c4.add_garden_fence_c4(scene, seg, style=style, height=height, seed=seed,
                                          prefer_yard_side=prefer_yard_side)
        except Exception as _e:
            print("c4 chainlink fence fallback:", _e)
    (x0, z0), (x1, z1) = seg
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    offsets = [0.0, 0.85, -0.85, 1.35, -1.35, 1.95, -1.95]
    if prefer_yard_side:
        # score side with more clearance from asphalt (yard side)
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
        if not _line_clear(scene, pa, pb, clear_r=0.26):
            continue
        v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
        try:
            _build_fence(scene, pa, pb, style=style, height=height, seed=seed)
        except Exception:
            _rollback_c3(scene, v0, f0, cp0)
            continue
        if _check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
            return True
        _rollback_c3(scene, v0, f0, cp0)
    return False


# ---------------------------------------------------------------------------
# Steep-lane grade-following beveled granite curb chunks (<= 8 m)
# ---------------------------------------------------------------------------

def _curb_top_bin_worst_c3(p_xz, y_top):
    n = len(p_xz)
    if n < 2:
        return 0.0, 0.0
    pts = [(float(p_xz[i, 0]), float(p_xz[i, 1]), float(y_top[i])) for i in range(n)]
    cxs, czs, cys = [], [], []
    for i in range(n - 1):
        x0, z0, y0 = pts[i]
        x1, z1, y1 = pts[i + 1]
        cxs.append((2.0 * x0 + x1) / 3.0)
        czs.append((2.0 * z0 + z1) / 3.0)
        cys.append((2.0 * y0 + y1) / 3.0)
        cxs.append((x0 + 2.0 * x1) / 3.0)
        czs.append((z0 + 2.0 * z1) / 3.0)
        cys.append((y0 + 2.0 * y1) / 3.0)
    m = len(cxs)
    if m < 2:
        return 0.0, 0.0
    mx = sum(cxs) / m
    mz = sum(czs) / m
    sxx = sum((x - mx) ** 2 for x in cxs)
    szz = sum((z - mz) ** 2 for z in czs)
    sxz = sum((cxs[k] - mx) * (czs[k] - mz) for k in range(m))
    tr = sxx + szz
    det = sxx * szz - sxz * sxz
    disc = math.sqrt(max(0.0, tr * tr / 4.0 - det))
    lam = tr / 2.0 + disc
    if abs(sxz) > 1e-12:
        ax, az = lam - szz, sxz
    elif sxx >= szz:
        ax, az = 1.0, 0.0
    else:
        ax, az = 0.0, 1.0
    al = math.hypot(ax, az) or 1.0
    ax, az = ax / al, az / al
    u = [(cxs[k] - mx) * ax + (czs[k] - mz) * az for k in range(m)]
    u0 = min(u)
    if max(u) - u0 < 3.0:
        return 0.0, 0.0
    bins = {}
    for k in range(m):
        b = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(b, []).append(cys[k])
    by = []
    for _, v in sorted(bins.items()):
        v.sort()
        ln = len(v)
        by.append(v[ln // 2] if ln % 2 == 1 else 0.5 * (v[ln // 2 - 1] + v[ln // 2]))
    if len(by) < 2:
        return 0.0, 0.0
    ws = max(abs(by[i + 1] - by[i]) for i in range(len(by) - 1))
    wc = 0.0
    for i in range(1, len(by) - 1):
        d2 = abs((by[i + 1] - by[i]) - (by[i] - by[i - 1]))
        if d2 > wc:
            wc = d2
    return ws, wc


def add_steep_curb_chunks(scene, streets_osm, rect, bld_polys, max_chunks=4, chunk_len=7.0, bbox=None):
    """Close sidewalk/curb gaps on steep hillside lanes using <=8 m grade-following
    beveled granite curb chunks (auditor 1m-bin smoothness + vertex asphalt clearance checked)."""
    x0, x1, z0, z1 = rect
    bb = bbox if bbox is not None else list(BBOX_MARGIN)

    def pdist(px, pz, ax, az, bx, bz):
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        if l2 < 1e-9:
            return math.hypot(px - ax, pz - az)
        t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
        return math.hypot(px - (ax + dx * t), pz - (az + dz * t))

    def near_bld(px, pz, rad=1.15):
        for bx0, bx1, bz0, bz1, poly in bld_polys:
            if px < bx0 - rad or px > bx1 + rad or pz < bz0 - rad or pz > bz1 + rad:
                continue
            n = len(poly)
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                if pdist(px, pz, a[0], a[1], b[0], b[1]) < rad:
                    return True
        return False

    existing = []
    for cp in scene.curb_profiles:
        for p in cp["pts_xz"]:
            existing.append((float(p[0]), float(p[1])))

    placed = 0
    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("primary", "secondary", "tertiary", "residential", "unclassified"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or []) if len(p) >= 2]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 9.0:
                continue
            ux, uz = dx / L, dz / L
            for side in (1, -1):
                nx, nz = -uz * side, ux * side
                nst = int(L)
                stations = []
                for k in range(nst + 1):
                    t = k / max(1, nst)
                    mx, mz = a[0] + dx * t, a[1] + dz * t
                    if not (x0 + 6.0 <= mx <= x1 - 6.0 and z0 + 6.0 <= mz <= z1 - 6.0) or not scene.is_asphalt(mx, mz):
                        stations.append(None)
                        continue
                    d = 0.0
                    while d < 9.0 and scene.is_asphalt(mx + nx * d, mz + nz * d):
                        d += 0.15
                    if d < 1.4 or d > 5.5:
                        stations.append(None)
                        continue
                    qx, qz = mx + nx * (d + 0.62), mz + nz * (d + 0.62)
                    stations.append((qx, qz))
                cur = []
                for q in stations + [None]:
                    if q is not None:
                        cur.append(q)
                        continue
                    n_chunk_st = int(round(chunk_len)) + 1
                    si = 0
                    while si + n_chunk_st <= len(cur) and placed < max_chunks:
                        chunk = cur[si:si + n_chunk_st]
                        ok = True
                        for px, pz in chunk:
                            if not (x0 + 3.0 <= px <= x1 - 3.0 and z0 + 3.0 <= pz <= z1 - 3.0):
                                ok = False
                                break
                            if not (bb[0] + 4.0 <= px <= bb[1] - 4.0 and bb[2] + 4.0 <= pz <= bb[3] - 4.0):
                                ok = False
                                break
                            if scene.is_asphalt(px, pz) or near_bld(px, pz, 1.1):
                                ok = False
                                break
                            if any(math.hypot(px - ex, pz - ez) < 1.8 for ex, ez in existing):
                                ok = False
                                break
                        if ok:
                            skirt = 0.30
                            prof = None
                            bad = True
                            p_xz = yt = None
                            for attempt in range(3):
                                v0, f0, cp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
                                try:
                                    prof = scene.add_curb_ribbon(chunk, curb_h=0.12, width=0.18, skirt_depth=skirt,
                                                                 style="granite_de", guard_asphalt=True)
                                except Exception:
                                    prof = None
                                if prof is None:
                                    break
                                p_xz = prof.get("pts_xz")
                                yt = prof.get("y_top")
                                bad = p_xz is None or yt is None or len(p_xz) < 3
                                if not bad:
                                    ws, wc = _curb_top_bin_worst_c3(p_xz, yt)
                                    if ws > 0.0385 or wc > 0.077:
                                        bad = True
                                if not bad and not _check_new_verts_off_asphalt_c3(scene, v0, f0, cp0):
                                    bad = True
                                # replicate auditor component levitation check (span <= 8 m => bottom_y - fsb_min <= 0.05)
                                if not bad:
                                    ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
                                    # local coords: (x East, y North=-z, z Up=y) -> world (x, y_up, z_south)
                                    wv = [(v[0] + ax_, v[2] + ay_, -v[1] + az_) for v in scene.mesh.verts[v0:]]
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
                                        gaps_b = [q[1] - float(scene.fsb.surface_y(q[0], q[2], mode="max_ground")) for q in sub]
                                        gaps_b.sort()
                                        gap = gaps_b[min(len(gaps_b) - 1, int(len(gaps_b) * 0.10))] if gaps_b else (lo_y - fsb_min)
                                    if gap > 0.04:
                                        need = gap - 0.02 + 0.14
                                        _rollback_c3(scene, v0, f0, cp0)
                                        skirt += need
                                        continue
                                break
                            if prof is not None and not bad:
                                existing.extend([(float(p[0]), float(p[1])) for p in p_xz])
                                placed += 1
                                si += n_chunk_st
                                continue
                            if prof is not None:
                                # ensure rollback for current failed attempt
                                try:
                                    _rollback_c3(scene, v0, f0, cp0)
                                except Exception:
                                    pass
                        si += n_chunk_st
                    cur = []
                if placed >= max_chunks:
                    break
            if placed >= max_chunks:
                break
        if placed >= max_chunks:
            break
    return placed


# ---------------------------------------------------------------------------
# Conforming RM_ZebraWhiteDE flush crosswalks
# ---------------------------------------------------------------------------

def add_rm_zebra_conf(scene, cx, cz, road_deg, half_span, width=2.8, subdiv=4, mat="RM_ZebraWhiteDE"):
    """Flush subdivided RM_ZebraWhiteDE crosswalk conforming each vertex to road_y + 0.018 m."""
    a = math.radians(road_deg)
    px, pz = -math.sin(a), math.cos(a)
    x0, z0 = cx - px * half_span, cz - pz * half_span
    x1, z1 = cx + px * half_span, cz + pz * half_span
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.20, (L - 5.0) * 0.12)
    usable = L - 2.0 * margin
    n_bars = max(2, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    quads = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.5), min(L - 0.02, uc + bar_w * 0.5)
        for si in range(subdiv):
            va = -width * 0.5 + width * si / float(subdiv)
            vb = -width * 0.5 + width * (si + 1) / float(subdiv)
            pts = [
                (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
            ]
            if not all(scene.is_asphalt(qx, qz) for qx, qz in pts):
                continue
            rys = [float(scene.fsb.surface_y(qx, qz, mode="road")) for qx, qz in pts]
            if max(rys) - min(rys) > 0.085:
                continue
            lpts = [scene.to_local(qx, ry + 0.018, qz) for (qx, qz), ry in zip(pts, rys)]
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
            e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            idxs = [scene.mesh.add_vert(*p) for p in lpts]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            quads += 1
    return quads


# ---------------------------------------------------------------------------
# Transit / retail street furniture
# ---------------------------------------------------------------------------

def add_bike_rack(scene, wx, wz, yaw=0.0, hoops=3, spacing=0.78, mat="GalvSteelDE"):
    gy = float(scene.fsb.hgt_at(wx, wz))
    ca, sa = math.cos(yaw), math.sin(yaw)
    for i in range(hoops):
        ox = (i - (hoops - 1) * 0.5) * spacing
        # hoop plane perpendicular to array line: hoop legs offset along local y
        for sy in (-0.29, 0.29):
            lx, lz = ox, sy
            px = wx + lx * ca - lz * sa
            pz = wz + lx * sa + lz * ca
            add_beam(scene, (px, gy - 0.12, pz), (px, gy + 0.80, pz), 0.05, 0.05, mat)
        pA0x = wx + ox * ca - (-0.29) * sa
        pA0z = wz + ox * sa + (-0.29) * ca
        pA1x = wx + ox * ca - (0.29) * sa
        pA1z = wz + ox * sa + (0.29) * ca
        add_beam(scene, (pA0x, gy + 0.80, pA0z), (pA1x, gy + 0.80, pA1z), 0.05, 0.05, mat)


def add_waste_bin(scene, wx, wz, yaw=0.0, style="pole"):
    gy = float(scene.fsb.hgt_at(wx, wz))
    if style == "pole":
        add_box8(scene, wx, wz, gy - 0.12, gy + 0.42, 0.07, 0.07, "GalvSteelDE", yaw=yaw)
        add_box8(scene, wx, wz, gy + 0.42, gy + 0.98, 0.34, 0.34, "FurnDE_AnthraciteSteel", yaw=yaw, skip_bottom=False)
        add_box8(scene, wx, wz, gy + 0.98, gy + 1.04, 0.38, 0.38, "RedSteelDE", yaw=yaw, skip_bottom=False)
    else:
        add_box8(scene, wx, wz, gy - 0.10, gy + 0.86, 0.44, 0.44, "GalvSteelDE", yaw=yaw)
        add_box8(scene, wx, wz, gy + 0.86, gy + 0.93, 0.48, 0.48, "FurnDE_AnthraciteSteel", yaw=yaw)


def add_nvv_timetable_board(scene, wx, wz, yaw=0.0):
    """Freestanding glass NVV timetable display case on two steel posts."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    ca, sa = math.cos(yaw), math.sin(yaw)
    for sx in (-0.34, 0.34):
        px = wx + sx * ca
        pz = wz + sx * sa
        add_box8(scene, px, pz, gy - 0.15, gy + 2.16, 0.06, 0.06, "GalvSteelDE", yaw=yaw)
    add_box8(scene, wx, wz, gy + 1.08, gy + 2.10, 0.82, 0.09, "FurnDE_AnthraciteSteel", yaw=yaw, skip_bottom=False)
    add_box8(scene, wx, wz, gy + 2.10, gy + 2.16, 0.88, 0.16, "GalvSteelDE", yaw=yaw, skip_bottom=False)
    # timetable faces front & back
    nx, nz = -sa, ca
    for sgn in (1.0, -1.0):
        o = 0.052 * sgn
        p0 = (wx - 0.34 * ca + nx * o, gy + 1.16, wz - 0.34 * sa + nz * o)
        p1 = (wx + 0.34 * ca + nx * o, gy + 1.16, wz + 0.34 * sa + nz * o)
        p2 = (wx + 0.34 * ca + nx * o, gy + 2.02, wz + 0.34 * sa + nz * o)
        p3 = (wx - 0.34 * ca + nx * o, gy + 2.02, wz - 0.34 * sa + nz * o)
        emit_wquad(scene, [p0, p1, p2, p3], "FurnDE_NVV_Timetable", nx_ref=nx * sgn, nz_ref=nz * sgn,
                   uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def add_blade_sign(scene, wx, wy, wz, yaw, text, bg_rgb=(30, 38, 48), fg_rgb=(246, 244, 236), out_len=1.05):
    """Projecting double-sided shop blade sign on steel bracket."""
    key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    nx, nz = math.cos(yaw), math.sin(yaw)
    tx, tz = -nz, nx
    tip = (wx + nx * out_len, wy, wz + nz * out_len)
    add_beam(scene, (wx, wy + 0.12, wz), (tip[0], wy + 0.12, tip[2]), 0.05, 0.05, "GalvSteelDE")
    cx, cz = tip[0] + nx * 0.42, tip[2] + nz * 0.42
    w, h = 0.82, 0.22
    # dark frame box behind
    add_box8(scene, cx, cz, wy - h * 0.5 - 0.03, wy + h * 0.5 + 0.03, 0.07, w + 0.06, "DarkMetalFrameDE", yaw=yaw)
    for sgn in (1.0, -1.0):
        ox, oz = nx * 0.045 * sgn, nz * 0.045 * sgn
        p0 = (cx + ox - tx * w * 0.5, wy - h * 0.5, cz + oz - tz * w * 0.5)
        p1 = (cx + ox + tx * w * 0.5, wy - h * 0.5, cz + oz + tz * w * 0.5)
        p2 = (cx + ox + tx * w * 0.5, wy + h * 0.5, cz + oz + tz * w * 0.5)
        p3 = (cx + ox - tx * w * 0.5, wy + h * 0.5, cz + oz - tz * w * 0.5)
        emit_wquad(scene, [p0, p1, p2, p3], key, nx_ref=nx * sgn, nz_ref=nz * sgn,
                   uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def add_standing_sign(scene, wx, wz, yaw=0.0, text="HEUTE FRISCH", bg_rgb=(36, 44, 40)):
    """Small A-frame pavement menu/chalkboard sign in front of bakery/cafe."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=(244, 240, 228))
    nx, nz = -math.sin(yaw), math.cos(yaw)
    tx, tz = math.cos(yaw), math.sin(yaw)
    # A-frame two boards leaning together
    for sgn in (1.0, -1.0):
        top = (wx, gy + 1.02, wz)
        b0 = (wx - tx * 0.30 + nx * 0.20 * sgn, gy - 0.02, wz - tz * 0.30 + nz * 0.20 * sgn)
        b1 = (wx + tx * 0.30 + nx * 0.20 * sgn, gy - 0.02, wz + tz * 0.30 + nz * 0.20 * sgn)
        by = gy + 0.06
        b0 = (b0[0], by, b0[2])
        b1 = (b1[0], by, b1[2])
        p0 = (b0[0] + nx * 0.012 * sgn, gy + 0.06, b0[2] + nz * 0.012 * sgn)
        p1 = (b1[0] + nx * 0.012 * sgn, gy + 0.06, b1[2] + nz * 0.012 * sgn)
        p2 = (top[0] + nx * 0.012 * sgn, gy + 0.96, top[2] + nz * 0.012 * sgn)
        p3 = (top[0] - tx * 0.0 + nx * 0.012 * sgn, gy + 0.96, top[2])
        p3 = (wx - tx * 0.0 + nx * 0.012 * sgn, gy + 0.96, wz + nz * 0.012 * sgn)
        # build trapezoid-ish rect using bottom and top bars of width 0.42
        t0 = (wx - tx * 0.23 + nx * 0.012 * sgn, gy + 0.94, wz - tz * 0.23 + nz * 0.012 * sgn)
        t1 = (wx + tx * 0.23 + nx * 0.012 * sgn, gy + 0.94, wz + tz * 0.23 + nz * 0.012 * sgn)
        emit_wquad(scene, [p0, p1, t1, t0], key, nx_ref=nx * sgn, nz_ref=nz * sgn,
                   uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------------------
# Retail hero buildings
# ---------------------------------------------------------------------------

def _add_retail_windows(scene, bh, floors, floor_h, edge_bays, skip_ground=(), frame_mat="WhiteFrameDE",
                        shutter_mats=None):
    edge_bays = dict(edge_bays)
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        nb = edge_bays.get(ei, max(2, int(round(L / 3.2))))
        u_off = min(0.95, L * 0.09)
        usable = max(0.9, L - 2.0 * u_off)
        bay_w = usable / float(nb)
        ww = min(1.35, bay_w * 0.46)
        wh = min(1.40, floor_h - 1.02)
        if wh < 0.7:
            continue
        for fl in range(floors):
            if fl == 0 and ei in skip_ground:
                continue
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.85
            if wy0 + wh > bh.eave_y - 0.18:
                wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.18 - wh)
            for b in range(nb):
                uc = u_off + bay_w * (b + 0.5)
                sh = None
                style = "casement" if b % 2 == 0 else "simple"
                if shutter_mats and fl >= 1 and (b + fl) % 2 == 0:
                    style = "shuttered"
                    sh = shutter_mats[(ei + b) % len(shutter_mats)]
                add_compact_window_h(scene, fr, uc, wy0, ww, wh, frame_mat, style=style,
                                     with_sill=(fl == 0), shutter_mat=sh)


def build_hero_wolfhager_bakery(scene, fp, bld):
    """Baeckerei / Cafe corner building at Wolfhager Str. x Daspelstr. (way/140910783)."""
    bh = scene.add_building(
        footprint_xz=fp, floors=3, floor_h=3.12, roof="hip",
        roof_mat="roof_slate_de", wall_mat="PlasterOchreDE", plinth_h=0.65,
        mask=False, collider=True, name="wolfhager_baeckerei",
    )
    try:
        bh.add_shopfront("1", ground_h=3.15, sign_text="BAECKEREI AM DASPEL",
                         awning_color=(136, 32, 26), frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
        bh.add_shopfront("0", ground_h=3.05, sign_text="CAFE HARLESHAUSEN",
                         awning_color=(24, 86, 58), frame_mat="DarkMetalFrameDE", margin_ratio=0.10)
    except Exception:
        pass
    _add_retail_windows(scene, bh, 3, 3.12, {0: 2, 1: 3, 2: 3, 3: 3}, skip_ground=(0, 1),
                        frame_mat="WhiteFrameDE", shutter_mats=["ShutterBurgundyDE", "ShutterCreamDE"])
    try:
        bh.add_entry_door("2", center_u=bh.faces["2"]["L"] * 0.5, width=1.08, height=2.2,
                          frame_mat="WhiteFrameDE", door_mat="TimberDarkDE", with_canopy=True)
    except Exception:
        pass
    bh.flush_faces()
    # projecting bakery blade sign on the Wolfhager corner (face 1 near corner 1->2)
    fr = bh.faces["1"]
    u = fr["L"] * 0.16
    px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * 0.06
    pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * 0.06
    try:
        add_blade_sign(scene, px, bh.plinth_top_y + 3.35, pz, math.atan2(fr["nz"], fr["nx"]),
                       "BAECKEREI", bg_rgb=(120, 28, 24), out_len=1.05)
    except Exception:
        pass
    return bh


def build_hero_wolfhager_friseur(scene, fp, bld):
    """Corner apartment + Friseur shopfront on Wolfhager Str. (way/140910774)."""
    bh = scene.add_building(
        footprint_xz=fp, floors=3, floor_h=3.12, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        mask=False, collider=True, name="wolfhager_friseur",
    )
    try:
        bh.add_shopfront("1", ground_h=3.05, sign_text="FRISEUR JUNGFERNKOPF",
                         awning_color=(38, 50, 104), frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
    except Exception:
        pass
    _add_retail_windows(scene, bh, 3, 3.12, {0: 2, 1: 2, 2: 2, 3: 2}, skip_ground=(1,),
                        frame_mat="WhiteFrameDE", shutter_mats=["ShutterBlueDE", "ShutterCreamDE"])
    try:
        bh.add_entry_door("2", center_u=bh.faces["2"]["L"] * 0.42, width=1.05, height=2.18,
                          frame_mat="WhiteFrameDE", door_mat="TimberLightDE", with_canopy=True)
    except Exception:
        pass
    bh.flush_faces()
    return bh


def build_hero_freibad_kiosk(scene, fp, bld):
    """Freibad Harleshausen kiosk building (way/94575119) with shopfront & awning facing the NVV stops."""
    bh = scene.add_building(
        footprint_xz=fp, floors=2, floor_h=3.55, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.65,
        mask=False, collider=True, name="freibad_kiosk",
    )
    try:
        bh.add_shopfront("2", ground_h=3.30, sign_text="FREIBAD KIOSK",
                         awning_color=(190, 62, 28), frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
    except Exception:
        pass
    _add_retail_windows(scene, bh, 2, 3.55, {0: 4, 1: 2, 2: 5, 3: 2}, skip_ground=(2,),
                        frame_mat="WhiteFrameDE", shutter_mats=["ShutterSageDE", "ShutterCreamDE"])
    try:
        bh.add_entry_door("3", center_u=bh.faces["3"]["L"] * 0.45, width=1.08, height=2.2,
                          frame_mat="WhiteFrameDE", door_mat="TimberDarkDE", with_canopy=True)
    except Exception:
        pass
    bh.flush_faces()
    return bh


def build_hero_firnskuppen_cafe(scene, fp, bld):
    """Cafe Firnskuppe corner house at Daspelstr. x Firnskuppenstr. (way/233594011)."""
    bh = scene.add_building(
        footprint_xz=fp, floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        mask=False, collider=True, name="firnskuppen_cafe",
    )
    try:
        bh.add_shopfront("2", ground_h=2.92, sign_text="CAFE FIRNSKUPPE",
                         awning_color=(26, 96, 70), frame_mat="DarkMetalFrameDE", margin_ratio=0.08)
    except Exception:
        pass
    _add_retail_windows(scene, bh, 2, 2.95, {0: 2, 1: 2, 2: 2, 3: 2}, skip_ground=(2,),
                        frame_mat="WhiteFrameDE", shutter_mats=["ShutterGreenDE", "ShutterCreamDE"])
    try:
        bh.add_entry_door("3", center_u=bh.faces["3"]["L"] * 0.5, width=1.02, height=2.12,
                          frame_mat="WhiteFrameDE", door_mat="TimberLightDE", with_canopy=True)
    except Exception:
        pass
    bh.flush_faces()
    fr = bh.faces["2"]
    u = fr["L"] * 0.14
    px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * 0.06
    pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * 0.06
    try:
        add_blade_sign(scene, px, bh.plinth_top_y + 3.15, pz, math.atan2(fr["nz"], fr["nx"]),
                       "CAFE", bg_rgb=(24, 84, 62), out_len=0.95)
    except Exception:
        pass
    return bh


# ---------------------------------------------------------------------------
# HEILHAUS kindergarten (rotunda, colored mullions, projecting canopy, play yard)
# ---------------------------------------------------------------------------

def _add_cone_roof_h(scene, cx, y_eave, cz, radius, height, mat, segs=16, overhang=0.55, cap_oculus=0.65):
    r_top = max(0.28, cap_oculus)
    y_tip = y_eave + height
    apex = scene.to_local(cx, y_tip, cz)
    ring = []
    r_in = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        px = cx + (radius + overhang) * math.cos(ang)
        pz = cz + (radius + overhang) * math.sin(ang)
        ring.append(scene.to_local(px, y_eave, pz))
        r_in.append(scene.to_local(cx + radius * math.cos(ang), y_eave, cz + radius * math.sin(ang)))
    for i in range(segs):
        j = (i + 1) % segs
        p0, p1 = ring[i], ring[j]
        a0 = scene.mesh.add_vert(*p0)
        a1 = scene.mesh.add_vert(*p1)
        at = scene.mesh.add_vert(*apex)
        e1 = (p0[0] - p1[0], p0[1] - p1[1], p0[2] - p1[2])
        e2 = (apex[0] - p1[0], apex[1] - p1[1], apex[2] - p1[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        ang_m = 2.0 * math.pi * (i + 0.5) / segs
        out_x, out_y = math.cos(ang_m), -math.sin(ang_m)
        if cnx * out_x + cny * out_y >= 0.0:
            idx = (a0, a1, at)
            u0 = i * 0.45
            u1 = (i + 1) * 0.45
        else:
            idx = (a1, a0, at)
            u0 = (i + 1) * 0.45
            u1 = i * 0.45
        scene.mesh.add_face(idx, mat, uvs=[(u0, 0.0), (u1, 0.0), ((u0 + u1) * 0.5, height * 0.42)], smooth=True)
        b0 = scene.mesh.add_vert(*r_in[i])
        b1 = scene.mesh.add_vert(*r_in[j])
        scene.mesh.add_face((b1, b0, a1, a0), "plinth_dark_de", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    y_crown = y_tip + 0.12
    scene.mesh.add_cylinder_world(apex[0], apex[1], apex[2] - 0.05, y_crown - scene.anchor_y, r_top, "GalvSteelDE", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(apex[0], apex[1], y_crown - scene.anchor_y, y_tip + 2.3 - scene.anchor_y, 0.07, "GalvSteelDE", segs=6, cap_top=True)


def _hex_col_window(scene, fr_c, uc, wy0, ww, wh, color_mat, frame_mat="TimberLightDE"):
    """Kindergarten drum window with colored timber surround + colored mullions."""
    ux, uz, nx, nz = fr_c["ux"], fr_c["uz"], fr_c["nx"], fr_c["nz"]
    p0x, p0z = fr_c["p0"]

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    # colored timber surround boards
    quad(u0 - 0.19, u0 - 0.05, y0 - 0.03, y1 + 0.03, 0.045, color_mat)
    quad(u1 + 0.05, u1 + 0.19, y0 - 0.03, y1 + 0.03, 0.045, color_mat)
    quad(u0 - 0.19, u1 + 0.19, y1 + 0.05, y1 + 0.19, 0.045, color_mat)
    quad(u0 - 0.21, u1 + 0.21, y0 - 0.14, y0 - 0.04, 0.075, frame_mat)
    # glass
    quad(u0, u1, y0, y1, 0.035, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # white base frame + colored vertical mullions (2 mullions -> 3 panes) + colored transom
    quad(u0 - 0.02, u0 + 0.04, y0, y1, 0.06, frame_mat)
    quad(u1 - 0.04, u1 + 0.02, y0, y1, 0.06, frame_mat)
    quad(uc - ww * 0.17 - 0.032, uc - ww * 0.17 + 0.032, y0, y1, 0.072, color_mat)
    quad(uc + ww * 0.17 - 0.032, uc + ww * 0.17 + 0.032, y0, y1, 0.072, color_mat)
    quad(u0, u1, y0 + wh * 0.58 - 0.028, y0 + wh * 0.58 + 0.028, 0.068, color_mat)


def build_hero_heilhaus(scene):
    """Upgraded Heilhaus kindergarten: slope-true rotunda plinth, colored timber mullions,
    projecting gabled entrance canopy, low wooden play-yard fence, path & benches."""
    hx, hz = 2379.64, -9844.35
    R = 5.65
    segs = 16
    gmin = min(float(scene.fsb.hgt_at(hx + R * 0.97 * math.cos(k * math.pi / 6), hz + R * 0.97 * math.sin(k * math.pi / 6)))
               for k in range(12))
    gmax = max(float(scene.fsb.hgt_at(hx + R * math.cos(k * math.pi / 4), hz + R * math.sin(k * math.pi / 4)))
               for k in range(8))
    y_eave = gmax + 2.85
    y_bot = gmin - 1.6
    # per-vertex smoothed plinth top following terrain
    y_pl_v = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        gy = float(scene.fsb.hgt_at(hx + R * math.cos(a), hz + R * math.sin(a)))
        y_pl_v.append(max(gmin + 0.55, gy + 0.38))
    for i in range(segs):
        j = (i + 1) % segs
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * j / segs
        am = 0.5 * (a0 + a1)
        nx, nz = math.cos(am), math.sin(am)
        p0x, p0z = hx + R * math.cos(a0), hz + R * math.sin(a0)
        p1x, p1z = hx + R * math.cos(a1), hz + R * math.sin(a1)
        yp0, yp1 = y_pl_v[i], y_pl_v[j]
        emit_wquad(scene, [(p0x, y_bot, p0z), (p1x, y_bot, p1z), (p1x, yp1, p1z), (p0x, yp0, p0z)],
                   "plinth_dark_de", nx_ref=nx, nz_ref=nz)
        emit_wquad(scene, [(p0x, yp0, p0z), (p1x, yp1, p1z), (p1x, y_eave, p1z), (p0x, y_eave, p0z)],
                   "plaster_cream_de", nx_ref=nx, nz_ref=nz)
    _add_cone_roof_h(scene, hx, y_eave, hz, radius=R, height=4.45, mat="roof_clay_de", segs=16, overhang=0.55)
    # roof finial & little ridge cupola vent
    # 8 bays: windows with colored timber mullions, doors at k=1 (SE) & k=5 (NW)
    colors = ["PlayRedDE", "PlayBlueDE", "PlayYellowDE", "PlayGreenDE"]
    bay_base = {}
    for k in range(8):
        ang = 2.0 * math.pi * (k + 0.5) / 8.0
        gb = float(scene.fsb.hgt_at(hx + 5.72 * math.cos(ang), hz + 5.72 * math.sin(ang)))
        ypl_mid = 0.5 * (y_pl_v[k] + y_pl_v[(k + 1) % segs])
        bay_base[k] = (gb, ypl_mid)
        px, pz = hx + (R + 0.03) * math.cos(ang), hz + (R + 0.03) * math.sin(ang)
        tx, tz = -math.sin(ang), math.cos(ang)
        nx, nz = math.cos(ang), math.sin(ang)
        fr_c = {"p0": (px - tx * 0.80, pz - tz * 0.80), "ux": tx, "uz": tz, "nx": nx, "nz": nz, "L": 1.6}
        if k in (1, 5):
            yd0 = ypl_mid + 0.03
            yd1 = min(y_eave - 0.22, yd0 + 2.22)
            # red timber double entrance door with glass portholes + dark surround
            emit_wquad(scene, [(px - tx * 0.66 + nx * 0.04, yd0, pz - tz * 0.66 + nz * 0.04),
                               (px + tx * 0.66 + nx * 0.04, yd0, pz + tz * 0.66 + nz * 0.04),
                               (px + tx * 0.66 + nx * 0.04, yd1, pz + tz * 0.66 + nz * 0.04),
                               (px - tx * 0.66 + nx * 0.04, yd1, pz - tz * 0.66 + nz * 0.04)],
                       "PlayRedDE", nx_ref=nx, nz_ref=nz)
            emit_wquad(scene, [(px - tx * 0.03 + nx * 0.06, yd0, pz - tz * 0.03 + nz * 0.06),
                               (px + tx * 0.03 + nx * 0.06, yd0, pz + tz * 0.03 + nz * 0.06),
                               (px + tx * 0.03 + nx * 0.06, yd1, pz + tz * 0.03 + nz * 0.06),
                               (px - tx * 0.03 + nx * 0.06, yd1, pz - tz * 0.03 + nz * 0.06)],
                       "TimberDarkDE", nx_ref=nx, nz_ref=nz)
            for sgn in (-1.0, 1.0):
                guc = px + tx * (0.30 * sgn) + nx * 0.055
                guz = pz + tz * (0.30 * sgn) + nz * 0.055
                fr_g = {"p0": (guc - tx * 0.17, guz - tz * 0.17), "ux": tx, "uz": tz, "nx": nx, "nz": nz, "L": 0.34}
                emit_wquad(scene, [(fr_g["p0"][0] + nx * 0.08, yd0 + 1.12, fr_g["p0"][1] + nz * 0.08),
                                   (fr_g["p0"][0] + tx * 0.34 + nx * 0.08, yd0 + 1.12, fr_g["p0"][1] + tz * 0.34 + nz * 0.08),
                                   (fr_g["p0"][0] + tx * 0.34 + nx * 0.08, yd0 + 1.50, fr_g["p0"][1] + tz * 0.34 + nz * 0.08),
                                   (fr_g["p0"][0] + nx * 0.08, yd0 + 1.50, fr_g["p0"][1] + nz * 0.08)],
                           "THA7WindowAtlasDE", nx_ref=nx, nz_ref=nz, uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        else:
            wy0 = max(gb + 0.82, ypl_mid + 0.28)
            wh = min(1.45, y_eave - 0.22 - wy0)
            if wh > 0.8:
                _hex_col_window(scene, fr_c, 0.80, wy0, 1.30, wh, colors[k % len(colors)])
    # 4) projecting gabled timber entrance canopy on SE door (k=1, angle 67.5 deg)
    ang = math.radians(67.5)
    nx_, nz_ = math.cos(ang), math.sin(ang)
    tx_, tz_ = -math.sin(ang), math.cos(ang)
    yaw_can = math.atan2(nz_, nx_)
    gb1, ypl1 = bay_base[1]
    y_deck = ypl1 - 0.02

    def cpt(r, lat, y):
        return (hx + nx_ * r + tx_ * lat, y, hz + nz_ * r + tz_ * lat)

    # timber/granite entrance deck & step following local terrain
    g_deck_in = float(scene.fsb.hgt_at(*cpt(5.8, 0, 0)[0:3:2]))
    deck_cx, deck_cz = cpt(6.85, 0, 0)[0], cpt(6.85, 0, 0)[2]
    add_box8(scene, deck_cx, deck_cz, min(g_deck_in, gb1) - 0.55, y_deck, 2.55, 3.15, "TimberLightDE", yaw=yaw_can, skip_bottom=False)
    step_x, step_z = cpt(8.42, 0, 0)[0], cpt(8.42, 0, 0)[2]
    g_step = float(scene.fsb.hgt_at(step_x, step_z))
    add_box8(scene, step_x, step_z, g_step - 0.35, max(g_step + 0.06, y_deck - 0.18), 0.78, 2.35, "granite_de", yaw=yaw_can, skip_bottom=False)
    # outer posts + beams
    y_post_top = y_deck + 2.55
    for lat in (-1.42, 1.42):
        px, py, pz = cpt(7.85, lat, 0)
        gy_p = float(scene.fsb.hgt_at(px, pz))
        add_box8(scene, px, pz, gy_p - 0.40, y_post_top, 0.14, 0.14, "TimberDarkDE", yaw=yaw_can)
        # knee braces
        add_beam(scene, cpt(7.85, lat, y_post_top - 0.62), cpt(7.05, lat, y_post_top - 0.08), 0.08, 0.10, "TimberLightDE")
        add_beam(scene, cpt(7.85, lat, y_post_top - 0.62), cpt(7.85, lat * 0.62, y_post_top - 0.08), 0.08, 0.10, "TimberLightDE")
    # outer cross beam & wall ledger
    add_beam(scene, cpt(7.85, -1.68, y_post_top + 0.08), cpt(7.85, 1.68, y_post_top + 0.08), 0.15, 0.20, "TimberDarkDE")
    add_beam(scene, cpt(5.75, -1.68, y_deck + 3.30), cpt(5.75, 1.68, y_deck + 3.30), 0.16, 0.20, "TimberDarkDE")
    # side tie beams from wall to outer posts
    for lat in (-1.42, 1.42):
        add_beam(scene, cpt(5.75, lat, y_deck + 2.90), cpt(7.85, lat, y_post_top + 0.10), 0.12, 0.16, "TimberDarkDE")
    # ridge beam & rafters
    ridge_in = cpt(5.72, 0.0, y_deck + 3.72)
    ridge_out = cpt(8.30, 0.0, y_post_top + 0.58)
    add_beam(scene, ridge_in, ridge_out, 0.14, 0.18, "TimberDarkDE")
    # pitched clay roof slopes
    y_eave_side = y_post_top + 0.22
    for sgn in (-1.0, 1.0):
        eave_in = cpt(5.60, sgn * 1.95, y_deck + 3.10)
        eave_out = cpt(8.45, sgn * 1.95, y_eave_side)
        pA_in = cpt(5.60, 0.0, y_deck + 3.83)
        pA_out = cpt(8.45, 0.0, y_post_top + 0.70)
        emit_wquad(scene, [eave_in, eave_out, pA_out, pA_in], "roof_clay_de", force_up=True)
        # white bargeboard along outer gable edge
        add_beam(scene, cpt(8.46, 0.0, y_post_top + 0.66), cpt(8.46, sgn * 1.98, y_eave_side - 0.03), 0.07, 0.15, "WhiteFrameDE")
    # gable end triangle timber infill
    emit_wtri(scene, [cpt(7.92, -1.42, y_post_top + 0.14), cpt(7.92, 1.42, y_post_top + 0.14), cpt(7.92, 0.0, y_post_top + 0.66)],
              "TimberLightDE", nx_ref=nx_, nz_ref=nz_,
              uvs=[(0, 0), (1.4, 0), (0.7, 0.5)])
    add_beam(scene, cpt(7.92, 0.0, y_post_top + 0.10), cpt(7.92, 0.0, y_post_top + 0.86), 0.09, 0.09, "TimberDarkDE")
    # 5) low wooden play-yard fence (arc r=9.6, gap from 24 deg to 104 deg for entrance/path)
    rf = 9.60
    arc_start, arc_end = math.radians(106.0), math.radians(384.0)
    n_posts = 19
    post_pts = []
    for i in range(n_posts + 1):
        ang_i = arc_start + (arc_end - arc_start) * i / float(n_posts)
        px = hx + rf * math.cos(ang_i)
        pz = hz + rf * math.sin(ang_i)
        gy = float(scene.fsb.hgt_at(px, pz))
        post_pts.append((px, pz, gy))
        yaw_i = ang_i + math.pi * 0.5
        add_box8(scene, px, pz, gy - 0.32, gy + 0.98, 0.105, 0.105, "TimberLightDE", yaw=yaw_i)
    for i in range(n_posts):
        x0, z0, g0 = post_pts[i]
        x1, z1, g1 = post_pts[i + 1]
        for lv in (0.36, 0.80):
            add_beam(scene, (x0, g0 + lv, z0), (x1, g1 + lv, z1), 0.035, 0.075, "TimberLightDE")
        # vertical laths
        seg_l = math.hypot(x1 - x0, z1 - z0)
        nsl = max(3, int(round(seg_l / 0.40)))
        yaw_b = math.atan2(z1 - z0, x1 - x0)
        for k in range(1, nsl):
            tt = k / float(nsl)
            px = x0 + (x1 - x0) * tt
            pz = z0 + (z1 - z0) * tt
            gy_t = g0 + (g1 - g0) * tt
            add_box8(scene, px, pz, gy_t + 0.16, gy_t + 0.84, 0.062, 0.020, "TimberLightDE", yaw=yaw_b)
    # 6) stepping-stone garden path from canopy step to footway + play-yard branch
    path_pts = [
        (2382.65, -9835.70), (2382.45, -9834.85), (2382.25, -9834.00), (2382.15, -9833.15),
        (2381.60, -9832.35), (2380.75, -9832.35),
    ]
    for k, (sx, sz) in enumerate(path_pts):
        # verify off asphalt at corners
        corners = [(sx + dx, sz + dz) for dx, dz in ((-0.42, -0.28), (0.42, -0.28), (0.42, 0.28), (-0.42, 0.28))]
        if any(scene.is_asphalt(qx, qz) for qx, qz in corners):
            continue
        gy_s = float(scene.fsb.hgt_at(sx, sz))
        ang_k = (k * 0.25 - 0.2)
        add_box8(scene, sx, sz, gy_s - 0.10, gy_s + 0.045, 0.82, 0.54, "granite_de", yaw=ang_k, skip_bottom=False)
    # play yard bench (lightweight timber) + garden bench via furniture_de (safe placement)
    bx, bz = 2371.4, -9847.8
    gy_b = float(scene.fsb.hgt_at(bx, bz))
    yaw_b = math.atan2(-9844.35 - bz, hx - bx) + math.pi * 0.5
    # legs + slats facing rotunda
    for sgn in (-0.62, 0.62):
        ox = math.cos(yaw_b) * sgn
        oz = math.sin(yaw_b) * sgn
        add_box8(scene, bx + ox, bz + oz, gy_b - 0.22, gy_b + 0.44, 0.09, 0.42, "TimberDarkDE", yaw=yaw_b)
    add_beam(scene, (bx - math.cos(yaw_b) * 0.82, gy_b + 0.44, bz - math.sin(yaw_b) * 0.82),
             (bx + math.cos(yaw_b) * 0.82, gy_b + 0.44, bz + math.sin(yaw_b) * 0.82), 0.44, 0.06, "TimberLightDE")
    add_beam(scene, (bx - math.cos(yaw_b) * 0.82, gy_b + 0.76, bz - math.sin(yaw_b) * 0.82),
             (bx + math.cos(yaw_b) * 0.82, gy_b + 0.76, bz + math.sin(yaw_b) * 0.82), 0.06, 0.26, "TimberLightDE")
    # 7) annex sunroom (kept, with light windows)
    annex_cx, annex_cz = hx + 5.6, hz + 3.2
    ayaw = math.radians(32.0)
    ca_a, sa_a = math.cos(ayaw), math.sin(ayaw)

    def _rect(cx_, cz_, yw_, hl_, hw_):
        c_, s_ = math.cos(yw_), math.sin(yw_)
        return [(cx_ - hl_ * c_ + hw_ * s_, cz_ - hl_ * s_ - hw_ * c_),
                (cx_ + hl_ * c_ + hw_ * s_, cz_ + hl_ * s_ - hw_ * c_),
                (cx_ + hl_ * c_ - hw_ * s_, cz_ + hl_ * s_ + hw_ * c_),
                (cx_ - hl_ * c_ - hw_ * s_, cz_ - hl_ * s_ + hw_ * c_)]

    ax_fp = scene.add_building(
        footprint_xz=_rect(annex_cx, annex_cz, ayaw, 2.3, 1.65), floors=1, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.5,
        mask=False, collider=True, name="heilhaus_annex",
    )
    for ei in range(4):
        fr = ax_fp.faces[str(ei)]
        L = fr["L"]
        nb = 2 if L > 3.0 else 1
        for b in range(nb):
            uc = L * (b + 0.5) / nb
            add_compact_window_h(scene, fr, uc, ax_fp.plinth_top_y + 0.82, 1.05, 1.30, "WhiteFrameDE",
                                 style="casement", with_sill=True)
    ax_fp.flush_faces()
    scene.register_collision_box("heilhaus_rotunda_col", "building", hx, hz, 10.2, 10.2, 0.0, gmin, round(y_eave - gmin + 4.45, 2))
    return y_eave


# ---------------------------------------------------------------------------
# REITHALLE riding hall upgrades
# ---------------------------------------------------------------------------

def _arched_window(scene, p0x, p0z, ux, uz, nx, nz, uc, y0, ww, y_top, glass_mat="THA7WindowAtlasDE",
                   frame_mat="DarkMetalFrameDE", surround_mat="brick_red_de", sill_mat="SandstoneBuffDE"):
    """Tall round-headed arched window with masonry surround, keystone, sill and glazing bars."""
    r = ww * 0.5
    y_c = y_top - r

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(u_a, y_a, u_b, y_b, d, mat, uv=None):
        wpts = [pt(u_a, y_a, d), pt(u_b, y_a, d), pt(u_b, y_b, d), pt(u_a, y_b, d)]
        if uv is not None:
            emit_wquad(scene, wpts, mat, nx_ref=nx, nz_ref=nz, uvs=uv)
        else:
            emit_wquad(scene, wpts, mat, nx_ref=nx, nz_ref=nz)

    # sill block (projects 0.16)
    add_box8(scene, pt(uc, y0 - 0.08, 0.10)[0], pt(uc, y0 - 0.08, 0.10)[2], y0 - 0.16, y0 + 0.02,
             ww + 0.62, 0.34, sill_mat, yaw=math.atan2(uz, ux))
    # straight jamb surrounds
    for sgn in (-1.0, 1.0):
        ua = uc + sgn * (r - 0.02)
        ub = uc + sgn * (r + 0.26)
        u0_, u1_ = min(ua, ub), max(ua, ub)
        q(u0_, y0, u1_, y_c, 0.075, surround_mat)
    # arch surround ring (inner r, outer r+0.28), 6 segments
    r_out = r + 0.28
    nseg = 6
    for k in range(nseg):
        a0 = math.pi * k / nseg
        a1 = math.pi * (k + 1) / nseg
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # inner/outer points (arch opens upward on wall: y = y_c + sin(a)*r, u = uc + cos(a)*r)
        pi0 = pt(uc + c0 * r, y_c + s0 * r, 0.075)
        po0 = pt(uc + c0 * r_out, y_c + s0 * r_out, 0.075)
        po1 = pt(uc + c1 * r_out, y_c + s1 * r_out, 0.075)
        pi1 = pt(uc + c1 * r, y_c + s1 * r, 0.075)
        emit_wquad(scene, [pi0, po0, po1, pi1], surround_mat, nx_ref=nx, nz_ref=nz)
    # keystone
    ks_u0, ks_u1 = uc - 0.16, uc + 0.16
    q(ks_u0, y_c + r_out - 0.12, ks_u1, y_top + 0.20, 0.13, "SandstoneBuffDE")
    # glass rectangle
    q(uc - r + 0.03, y0 + 0.03, uc + r - 0.03, y_c, 0.02, glass_mat, uv=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # glazing bars: 2 vertical mullions + transoms + arch fan spokes
    for sgn in (-0.34, 0.34):
        q(uc + sgn * ww - 0.035, y0 + 0.05, uc + sgn * ww + 0.035, y_c, 0.07, frame_mat)
    for yy in (y0 + (y_c - y0) * 0.36, y0 + (y_c - y0) * 0.70):
        q(uc - r + 0.04, yy - 0.035, uc + r - 0.04, yy + 0.035, 0.07, frame_mat)
    q(uc - 0.04, y_c - 0.04, uc + 0.04, y_c + 0.05, 0.085, frame_mat)
    # arch glass fan (tris) + radiating spokes
    for k in range(nseg):
        a0 = math.pi * k / nseg
        a1 = math.pi * (k + 1) / nseg
        ctr = pt(uc, y_c, 0.02)
        pA = pt(uc + math.cos(a0) * (r - 0.03), y_c + math.sin(a0) * (r - 0.03), 0.02)
        pB = pt(uc + math.cos(a1) * (r - 0.03), y_c + math.sin(a1) * (r - 0.03), 0.02)
        emit_wtri(scene, [ctr, pA, pB], glass_mat, nx_ref=nx, nz_ref=nz,
                  uvs=[(0.25, 0.05), (0.05, 0.40), (0.45, 0.40)])
    for ang_d in (45.0, 90.0, 135.0):
        ar = math.radians(ang_d)
        p_in = pt(uc, y_c, 0.07)
        p_out = pt(uc + math.cos(ar) * (r - 0.02), y_c + math.sin(ar) * (r - 0.02), 0.07)
        # thin radial spoke beam (small box via 2 short quads)
        sx = math.cos(ar) * 0.035
        sy = math.sin(ar) * 0.035
        wpts = [(p_in[0] - sx, p_in[1] - sy, p_in[2]), (p_out[0] - sx, p_out[1] - sy, p_out[2]),
                (p_out[0] + sx, p_out[1] + sy, p_out[2]), (p_in[0] + sx, p_in[1] + sy, p_in[2])]
        emit_wquad(scene, wpts, frame_mat, nx_ref=nx, nz_ref=nz)


def _add_buttress(scene, base_pt, ux, uz, nx, nz, y_plinth, y_eave):
    """Three-step masonry buttress with stone cap at world xz = base_pt (on wall line)."""
    yaw = math.atan2(uz, ux)
    wx, wz = base_pt
    steps = [
        (0.95, 0.40, y_plinth - 0.35, y_plinth + 2.45, "brick_red_de", 0.20),
        (0.78, 0.32, y_plinth + 2.45, y_plinth + 5.05, "brick_red_de", 0.16),
        (0.62, 0.24, y_plinth + 5.05, y_eave - 0.16, "brick_red_de", 0.12),
    ]
    for w_side, thick, y0, y1, mat, off in steps:
        cx = wx + nx * off
        cz = wz + nz * off
        add_box8(scene, cx, cz, y0, y1, w_side, thick, mat, yaw=yaw, skip_bottom=False)
    # sloped stone cap (weathering) as small 8-vertex prism
    w_cap, t_cap = 0.72, 0.30
    off_c = 0.12
    cx = wx + nx * off_c
    cz = wz + nz * off_c
    y_lo = y_eave - 0.16
    y_hi = y_eave + 0.02
    ca, sa = math.cos(yaw), math.sin(yaw)
    # top slopes outward: outer edge lower than inner
    hw = w_cap * 0.5
    o_in, o_out = -t_cap * 0.35, t_cap * 0.65
    # ring points bottom (at wall offsets) -> top
    def wpt_w(lx, ly, lz):
        return (cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca)
    b0 = wpt_w(-hw, y_lo, o_in)
    b1 = wpt_w(hw, y_lo, o_in)
    b2 = wpt_w(hw, y_lo, o_out)
    b3 = wpt_w(-hw, y_lo, o_out)
    t0 = wpt_w(-hw * 0.9, y_hi, o_in + t_cap * 0.25)
    t1 = wpt_w(hw * 0.9, y_hi, o_in + t_cap * 0.25)
    t2 = wpt_w(hw * 0.9, y_hi - 0.14, o_out)
    t3 = wpt_w(-hw * 0.9, y_hi - 0.14, o_out)
    add_hexa(scene, [b0, b1, b2, b3, t0, t1, t2, t3], "SandstoneBuffDE", skip_bottom=True)


def build_hero_reithalle(scene):
    """Upgraded Reithalle riding hall: stepped masonry buttresses, arched window surrounds,
    timber entrance porch and white stable paddock fencing."""
    cx, cz = 2435.6, -9619.5
    yaw = math.radians(-136.1)
    L, W = 44.5, 25.0
    ca, sa = math.cos(yaw), math.sin(yaw)
    gmin = min(float(scene.fsb.hgt_at(cx + sx * L * 0.5 * ca - sz * W * 0.5 * sa,
                                      cz + sx * L * 0.5 * sa + sz * W * 0.5 * ca))
               for sx in (-1, 1) for sz in (-1, 1))
    gmin = min(gmin, float(scene.fsb.hgt_at(cx, cz)) - 0.2)
    y_base = gmin - 1.8
    y_plinth = gmin + 0.55
    y_eave = gmin + 8.95

    def wpt(u, y, v):
        return (cx + u * ca - v * sa, y, cz + u * sa + v * ca)

    hl, hw = L * 0.5, W * 0.5
    corners = [wpt(-hl, 0, -hw), wpt(hl, 0, -hw), wpt(hl, 0, hw), wpt(-hl, 0, hw)]
    # side frames dict to reuse
    side_frames = {}
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[2] - p0[2]
        Ls = math.hypot(dx, dz)
        ux, uz = dx / Ls, dz / Ls
        nx, nz = uz, -ux
        mx, mz = (p0[0] + p1[0]) * 0.5, (p0[2] + p1[2]) * 0.5
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        side_frames[i] = (p0, p1, Ls, ux, uz, nx, nz)
        # plinth band + wall
        emit_wquad(scene, [(p0[0], y_base, p0[2]), (p1[0], y_base, p1[2]),
                           (p1[0], y_plinth, p1[2]), (p0[0], y_plinth, p0[2])],
                   "plinth_dark_de", nx_ref=nx, nz_ref=nz)
        emit_wquad(scene, [(p0[0], y_plinth, p0[2]), (p1[0], y_plinth, p1[2]),
                           (p1[0], y_eave, p1[2]), (p0[0], y_eave, p0[2])],
                   "brick_sand_de", nx_ref=nx, nz_ref=nz)
        if i in (0, 2):
            n_bays = 6
            for b in range(n_bays + 1):
                # stepped masonry buttress at every bay boundary
                ub = Ls * b / n_bays
                bx = p0[0] + ux * ub
                bz = p0[2] + uz * ub
                _add_buttress(scene, (bx, bz), ux, uz, nx, nz, y_plinth, y_eave)
            for b in range(n_bays):
                uc = Ls * (b + 0.5) / n_bays
                px, pz = p0[0] + ux * uc, p0[2] + uz * uc
                if i == 0 and b in (0, 3, 5):
                    emit_wquad(scene, [(px - ux * 2.05 + nx * 0.04, y_plinth, pz - uz * 2.05 + nz * 0.04),
                                       (px + ux * 2.05 + nx * 0.04, y_plinth, pz + uz * 2.05 + nz * 0.04),
                                       (px + ux * 2.05 + nx * 0.04, y_plinth + 3.60, pz + uz * 2.05 + nz * 0.04),
                                       (px - ux * 2.05 + nx * 0.04, y_plinth + 3.60, pz - uz * 2.05 + nz * 0.04)],
                               "TimberDarkDE", nx_ref=nx, nz_ref=nz, uvs=[(0, 0), (2.5, 0), (2.5, 2.0), (0, 2.0)])
                    emit_wquad(scene, [(px - ux * 2.20 + nx * 0.09, y_plinth + 3.60, pz - uz * 2.20 + nz * 0.09),
                                       (px + ux * 2.20 + nx * 0.09, y_plinth + 3.60, pz + uz * 2.20 + nz * 0.09),
                                       (px + ux * 2.20 + nx * 0.09, y_plinth + 3.88, pz + uz * 2.20 + nz * 0.09),
                                       (px - ux * 2.20 + nx * 0.09, y_plinth + 3.88, pz - uz * 2.20 + nz * 0.09)],
                               "WhiteFrameDE", nx_ref=nx, nz_ref=nz)
                else:
                    _arched_window(scene, p0[0], p0[2], ux, uz, nx, nz, uc, y_plinth + 0.72, 2.25,
                                   y_eave - 0.42, glass_mat="THA7WindowAtlasDE", frame_mat="DarkMetalFrameDE",
                                   surround_mat="brick_red_de")
        else:
            # gable end: corner pilasters, 3 tall arched windows & round oculus in brick surround
            mpx, mpz = (p0[0] + p1[0]) * 0.5, (p0[2] + p1[2]) * 0.5
            for sgn in (-1.0, 1.0):
                qx = p0[0] + ux * (Ls * 0.5 + sgn * (Ls * 0.5 - 0.45)) + nx * 0.12
                qz = p0[2] + uz * (Ls * 0.5 + sgn * (Ls * 0.5 - 0.45)) + nz * 0.12
                add_box8(scene, qx, qz, y_plinth, y_eave, 0.75, 0.28, "brick_red_de", yaw=math.atan2(uz, ux), skip_bottom=False)
            for k_w in (-3.35, 0.0, 3.35):
                _arched_window(scene, p0[0], p0[2], ux, uz, nx, nz, Ls * 0.5 + k_w, gmin + 2.35, 1.75,
                               gmin + 5.55, glass_mat="THA7WindowAtlasDE", frame_mat="DarkMetalFrameDE",
                               surround_mat="brick_red_de")
            gapex = 3.35
            y_ridge = y_eave + gapex
            emit_wtri(scene, [(p0[0], y_eave, p0[2]), (p1[0], y_eave, p1[2]), (mpx, y_ridge, mpz)],
                      "brick_sand_de", nx_ref=nx, nz_ref=nz,
                      uvs=[(0, 0), (Ls * 0.3, 0), (Ls * 0.15, gapex * 0.3)])
            # round oculus with stone ring + radial spokes
            ocy = y_eave + 1.45
            ocx, ocz = mpx + nx * 0.05, mpz + nz * 0.05
            orad = 0.80
            nseg_o = 10
            for k_o in range(nseg_o):
                a0 = 2.0 * math.pi * k_o / nseg_o
                a1 = 2.0 * math.pi * (k_o + 1) / nseg_o
                p0a = (ocx + ux * math.cos(a0) * orad, ocy + math.sin(a0) * orad, ocz + uz * math.cos(a0) * orad)
                p1a = (ocx + ux * math.cos(a1) * orad, ocy + math.sin(a1) * orad, ocz + uz * math.cos(a1) * orad)
                emit_wtri(scene, [(ocx - nx * 0.01, ocy, ocz - nz * 0.01), p0a, p1a], "THA7WindowAtlasDE",
                          nx_ref=nx, nz_ref=nz, uvs=[(0.25, 0.5), (0.05, 0.2), (0.45, 0.2)])
                o0a = (ocx + ux * math.cos(a0) * (orad + 0.26), ocy + math.sin(a0) * (orad + 0.26), ocz + uz * math.cos(a0) * (orad + 0.26))
                o1a = (ocx + ux * math.cos(a1) * (orad + 0.26), ocy + math.sin(a1) * (orad + 0.26), ocz + uz * math.cos(a1) * (orad + 0.26))
                emit_wquad(scene, [p0a, o0a, o1a, p1a], "SandstoneBuffDE", nx_ref=nx, nz_ref=nz)
            for k_o in range(5):
                ang_o = math.pi * k_o / 5.0
                pa = (ocx, ocy, ocz)
                pb = (ocx + ux * math.cos(ang_o) * orad, ocy + math.sin(ang_o) * orad, ocz + uz * math.cos(ang_o) * orad)
                add_beam(scene, pa, pb, 0.06, 0.06, "DarkMetalFrameDE")
    # 2) Monitor clerestory roof (same as Cycle 2, slightly richer glazing bars)
    ov = 0.45
    y_lo = y_eave - 0.05
    y_mid = y_eave + 2.05
    y_hi = y_eave + 3.55
    hwm = hw * 0.36
    emit_wquad(scene, [wpt(-hl - ov, y_lo, -hw - ov), wpt(hl + ov, y_lo, -hw - ov),
                       wpt(hl + 0.3, y_mid, -hwm), wpt(-hl - 0.3, y_mid, -hwm)], "roof_metal_de", force_up=True)
    emit_wquad(scene, [wpt(-hl - ov, y_lo, hw + ov), wpt(hl + ov, y_lo, hw + ov),
                       wpt(hl + 0.3, y_mid, hwm), wpt(-hl - 0.3, y_mid, hwm)], "roof_metal_de", force_up=True)
    emit_wquad(scene, [wpt(-hl, y_lo - 0.25, -hw), wpt(-hl, y_lo - 0.25, hw),
                       wpt(-hl, y_lo, hw), wpt(-hl, y_lo, -hw)], "plinth_dark_de", nx_ref=-ca, nz_ref=-sa)
    emit_wquad(scene, [wpt(hl, y_lo - 0.25, -hw), wpt(hl, y_lo - 0.25, hw),
                       wpt(hl, y_lo, hw), wpt(hl, y_lo, -hw)], "plinth_dark_de", nx_ref=ca, nz_ref=sa)
    y_lt = y_mid + 1.20
    emit_wquad(scene, [wpt(-hl, y_mid, -hwm), wpt(hl, y_mid, -hwm),
                       wpt(hl, y_lt, -hwm), wpt(-hl, y_lt, -hwm)], "RoofMetalLightDE", nx_ref=-sa, nz_ref=ca)
    emit_wquad(scene, [wpt(-hl, y_mid, hwm), wpt(hl, y_mid, hwm),
                       wpt(hl, y_lt, hwm), wpt(-hl, y_lt, hwm)], "RoofMetalLightDE", nx_ref=sa, nz_ref=-ca)
    g_y0, g_y1 = y_mid + 0.22, y_mid + 0.96
    emit_wquad(scene, [wpt(-hl + 0.4, g_y0, -hwm - 0.025), wpt(hl - 0.4, g_y0, -hwm - 0.025),
                       wpt(hl - 0.4, g_y1, -hwm - 0.025), wpt(-hl + 0.4, g_y1, -hwm - 0.025)],
               "THA7WindowAtlasDE", nx_ref=-sa, nz_ref=ca, uvs=[(0, 0), (8.0, 0), (8.0, 1.0), (0, 1.0)])
    emit_wquad(scene, [wpt(-hl + 0.4, g_y0, hwm + 0.025), wpt(hl - 0.4, g_y0, hwm + 0.025),
                       wpt(hl - 0.4, g_y1, hwm + 0.025), wpt(-hl + 0.4, g_y1, hwm + 0.025)],
               "THA7WindowAtlasDE", nx_ref=sa, nz_ref=-ca, uvs=[(0, 0), (8.0, 0), (8.0, 1.0), (0, 1.0)])
    # vertical clerestory mullions / ribs
    for k_m in range(13):
        u_m = -hl + 0.8 + k_m * (L - 1.6) / 12.0
        add_beam(scene, wpt(u_m, g_y0, -hwm - 0.04), wpt(u_m, g_y1 + 0.22, -hwm - 0.04), 0.12, 0.08, "RoofMetalLightDE")
        add_beam(scene, wpt(u_m, g_y0, hwm + 0.04), wpt(u_m, g_y1 + 0.22, hwm + 0.04), 0.12, 0.08, "RoofMetalLightDE")
    emit_wtri(scene, [wpt(-hl, y_lt, -hwm), wpt(-hl, y_lt, hwm), wpt(-hl, y_hi, 0.0)],
              "roof_metal_de", nx_ref=-ca, nz_ref=-sa, uvs=[(0, 0), (2.5, 0), (1.25, 1.2)])
    emit_wtri(scene, [wpt(hl, y_lt, -hwm), wpt(hl, y_lt, hwm), wpt(hl, y_hi, 0.0)],
              "roof_metal_de", nx_ref=ca, nz_ref=sa, uvs=[(0, 0), (2.5, 0), (1.25, 1.2)])
    emit_wquad(scene, [wpt(-hl - 0.35, y_lt, -hwm - 0.22), wpt(hl + 0.35, y_lt, -hwm - 0.22),
                       wpt(hl + 0.35, y_hi, 0.0), wpt(-hl - 0.35, y_hi, 0.0)], "RoofMetalLightDE", force_up=True)
    emit_wquad(scene, [wpt(-hl - 0.35, y_lt, hwm + 0.22), wpt(hl + 0.35, y_lt, hwm + 0.22),
                       wpt(hl + 0.35, y_hi, 0.0), wpt(-hl - 0.35, y_hi, 0.0)], "RoofMetalLightDE", force_up=True)
    for k in range(9):
        u = -hl + 0.6 + k * (L - 1.2) / 8.0
        pm = wpt(u, y_mid + 0.12, 0.0)
        add_box8(scene, pm[0], pm[2], y_mid + 0.04, y_mid + 0.22, 0.24, W * 0.72 + 0.1, "GalvSteelDE", yaw=yaw, skip_bottom=False)
        apx = wpt(u, y_hi, 0.0)
        add_box8(scene, apx[0], apx[2], y_mid + 0.25, y_hi - 0.05, 0.22, 0.22, "GalvSteelDE", yaw=yaw, skip_bottom=True)
    # 3) timber gabled entrance porch on NE long side (i=2) near center bay
    p0, p1, Ls, ux, uz, nx, nz = side_frames[2]
    uc = Ls * (2.0 + 0.5) / 6.0
    bx = p0[0] + ux * uc
    bz = p0[2] + uz * uc
    yawk = math.atan2(uz, ux)  # box long axis along wall tangent
    # careful: add_box8 sx is along local x rotated by yaw -> along tangent when yaw = atan2(uz,ux)
    y_deck = gmin + 0.66

    def ppt(u_lat, d_out, y):
        return (bx + ux * u_lat + nx * d_out, y, bz + uz * u_lat + nz * d_out)

    add_box8(scene, p0[0] + ux * uc + nx * 1.05, p0[2] + uz * uc + nz * 1.05,
             gmin - 0.45, y_deck, 3.60, 2.10, "TimberLightDE", yaw=yawk, skip_bottom=False)
    # steps
    add_box8(scene, p0[0] + ux * uc + nx * 2.32, p0[2] + uz * uc + nz * 2.32,
             gmin - 0.35, y_deck - 0.20, 2.40, 0.62, "granite_de", yaw=yawk, skip_bottom=False)
    add_box8(scene, p0[0] + ux * uc + nx * 2.92, p0[2] + uz * uc + nz * 2.92,
             gmin - 0.35, y_deck - 0.38, 2.10, 0.58, "granite_de", yaw=yawk, skip_bottom=False)
    # outer timber posts
    y_post_top = y_deck + 2.72
    for lat in (-1.52, 1.52):
        px, py, pz = ppt(lat, 2.02, 0.0)
        gy_p = float(scene.fsb.hgt_at(px, pz))
        add_box8(scene, px, pz, min(gmin, gy_p) - 0.35, y_post_top, 0.17, 0.17, "TimberDarkDE", yaw=yawk)
        add_beam(scene, ppt(lat, 2.02, y_post_top - 0.68), ppt(lat, 1.25, y_post_top - 0.14), 0.09, 0.12, "TimberLightDE")
        add_beam(scene, ppt(lat, 2.02, y_post_top - 0.68), ppt(lat * 0.55, 2.02, y_post_top - 0.14), 0.09, 0.12, "TimberLightDE")
    # cross & side beams
    add_beam(scene, ppt(-1.78, 2.02, y_post_top + 0.08), ppt(1.78, 2.02, y_post_top + 0.08), 0.17, 0.22, "TimberDarkDE")
    add_beam(scene, ppt(-1.78, 0.04, y_deck + 3.38), ppt(1.78, 0.04, y_deck + 3.38), 0.17, 0.22, "TimberDarkDE")
    for lat in (-1.52, 1.52):
        add_beam(scene, ppt(lat, 0.04, y_deck + 3.02), ppt(lat, 2.02, y_post_top + 0.10), 0.13, 0.17, "TimberDarkDE")
    # ridge + pitched clay porch roof
    r_in = ppt(0.0, 0.00, y_deck + 3.86)
    r_out = ppt(0.0, 2.55, y_post_top + 0.78)
    add_beam(scene, r_in, r_out, 0.14, 0.18, "TimberDarkDE")
    for sgn in (-1.0, 1.0):
        eave_in = ppt(sgn * 2.08, -0.10, y_deck + 3.18)
        eave_out = ppt(sgn * 2.08, 2.62, y_post_top + 0.34)
        pA_in = ppt(0.0, -0.14, y_deck + 3.82)
        pA_out = ppt(0.0, 2.60, y_post_top + 0.84)
        emit_wquad(scene, [eave_in, eave_out, pA_out, pA_in], "roof_clay_de", force_up=True)
        add_beam(scene, ppt(0.0, 2.66, y_post_top + 0.80), ppt(sgn * 2.12, 2.66, y_post_top + 0.30), 0.08, 0.17, "WhiteFrameDE")
    emit_wtri(scene, [ppt(-1.52, 2.10, y_post_top + 0.14), ppt(1.52, 2.10, y_post_top + 0.14), ppt(0.0, 2.10, y_post_top + 0.80)],
              "TimberLightDE", nx_ref=nx, nz_ref=nz, uvs=[(0, 0), (1.4, 0), (0.7, 0.5)])
    add_beam(scene, ppt(0.0, 2.10, y_post_top + 0.08), ppt(0.0, 2.10, y_post_top + 1.05), 0.10, 0.10, "TimberDarkDE")
    # double timber entrance doors in wall behind porch
    uc_in = uc
    emit_wquad(scene, [(p0[0] + ux * (uc_in - 1.05) + nx * 0.06, y_plinth, p0[2] + uz * (uc_in - 1.05) + nz * 0.06),
                       (p0[0] + ux * (uc_in + 1.05) + nx * 0.06, y_plinth, p0[2] + uz * (uc_in + 1.05) + nz * 0.06),
                       (p0[0] + ux * (uc_in + 1.05) + nx * 0.06, y_plinth + 2.45, p0[2] + uz * (uc_in + 1.05) + nz * 0.06),
                       (p0[0] + ux * (uc_in - 1.05) + nx * 0.06, y_plinth + 2.45, p0[2] + uz * (uc_in - 1.05) + nz * 0.06)],
               "TimberDarkDE", nx_ref=nx, nz_ref=nz, uvs=[(0, 0), (2.0, 0), (2.0, 2.2), (0, 2.2)])
    emit_wquad(scene, [(p0[0] + ux * (uc_in - 0.04) + nx * 0.09, y_plinth, p0[2] + uz * (uc_in - 0.04) + nz * 0.09),
                       (p0[0] + ux * (uc_in + 0.04) + nx * 0.09, y_plinth, p0[2] + uz * (uc_in + 0.04) + nz * 0.09),
                       (p0[0] + ux * (uc_in + 0.04) + nx * 0.09, y_plinth + 2.45, p0[2] + uz * (uc_in + 0.04) + nz * 0.09),
                       (p0[0] + ux * (uc_in - 0.04) + nx * 0.09, y_plinth + 2.45, p0[2] + uz * (uc_in - 0.04) + nz * 0.09)],
               "WhiteFrameDE", nx_ref=nx, nz_ref=nz)
    # 4) white painted stable paddock fencing on SW side (v negative)
    u_min, u_max = -18.5, 18.5
    v_in, v_out = -(hw + 1.75), -(hw + 8.25)
    paddock_sides = [
        ((u_min, v_in), (u_max, v_in), True),      # inner long side (gate gap center)
        ((u_min, v_out), (u_max, v_out), True),    # outer long side (gate gap)
        ((u_min, v_in), (u_min, v_out), False),
        ((u_max, v_in), (u_max, v_out), False),
    ]
    for (ua, va), (ub, vb), has_gate in paddock_sides:
        seg_l = math.hypot(ub - ua, vb - va)
        nsp = max(2, int(round(seg_l / 2.55)))
        for i in range(nsp + 1):
            t = i / float(nsp)
            uu = ua + (ub - ua) * t
            vv = va + (vb - va) * t
            wx, _, wz = wpt(uu, 0, vv)
            gy = float(scene.fsb.hgt_at(wx, wz))
            yaw_p = math.atan2(ub - ua, vb - va) if False else math.atan2(vb - va, ub - ua)
            # convert u,v tangent to world angle
            txw = ca * (ub - ua) - sa * (vb - va)
            tzw = sa * (ub - ua) + ca * (vb - va)
            yaw_w = math.atan2(tzw, txw)
            is_corner = (i == 0 or i == nsp)
            if is_corner:
                add_box8(scene, wx, wz, gy - 0.35, gy + 1.52, 0.17, 0.17, "PaddockWhiteDE", yaw=yaw_w)
                add_box8(scene, wx, wz, gy + 1.52, gy + 1.60, 0.23, 0.23, "PaddockWhiteDE", yaw=yaw_w)
            else:
                add_box8(scene, wx, wz, gy - 0.32, gy + 1.32, 0.11, 0.11, "PaddockWhiteDE", yaw=yaw_w)
        # rails between posts (3 levels) with gate gap at center on long sides
        for i in range(nsp):
            t0 = i / float(nsp)
            t1 = (i + 1) / float(nsp)
            tm = 0.5 * (t0 + t1)
            if has_gate and abs(tm - 0.5) < 0.5 / nsp + 1e-6:
                continue
            u0, v0 = ua + (ub - ua) * t0, va + (vb - va) * t0
            u1, v1 = ua + (ub - ua) * t1, va + (vb - va) * t1
            w0 = wpt(u0, 0, v0)
            w1 = wpt(u1, 0, v1)
            g0 = float(scene.fsb.hgt_at(w0[0], w0[2]))
            g1 = float(scene.fsb.hgt_at(w1[0], w1[2]))
            for lv in (0.44, 0.84, 1.22):
                add_beam(scene, (w0[0], g0 + lv, w0[2]), (w1[0], g1 + lv, w1[2]), 0.045, 0.11, "PaddockWhiteDE")
        if has_gate:
            # gate posts + closed 3-bar paddock gate centered at t=0.5 (width ~3.2m)
            uc_u, uc_v = 0.5 * (ua + ub), 0.5 * (va + vb)
            du, dv = (ub - ua) / seg_l, (vb - va) / seg_l
            g_half = 1.65
            pA_u, pA_v = uc_u - du * g_half, uc_v - dv * g_half
            pB_u, pB_v = uc_u + du * g_half, uc_v + dv * g_half
            wA = wpt(pA_u, 0, pA_v)
            wB = wpt(pB_u, 0, pB_v)
            gA = float(scene.fsb.hgt_at(wA[0], wA[2]))
            gB = float(scene.fsb.hgt_at(wB[0], wB[2]))
            txw = ca * du - sa * dv
            tzw = sa * du + ca * dv
            yaw_w = math.atan2(tzw, txw)
            for wP, gP in ((wA, gA), (wB, gB)):
                add_box8(scene, wP[0], wP[2], gP - 0.35, gP + 1.62, 0.18, 0.18, "PaddockWhiteDE", yaw=yaw_w)
                add_box8(scene, wP[0], wP[2], gP + 1.62, gP + 1.71, 0.24, 0.24, "PaddockWhiteDE", yaw=yaw_w)
            for lv in (0.28, 0.66, 1.04):
                add_beam(scene, (wA[0], gA + lv, wA[2]), (wB[0], gB + lv, wB[2]), 0.045, 0.095, "PaddockWhiteDE")
            add_beam(scene, (wA[0], gA + 0.30, wA[2]), (wB[0], gB + 1.02, wB[2]), 0.04, 0.085, "PaddockWhiteDE")
            # vertical gate stiles
            for wP, gP in ((wA, gA), (wB, gB)):
                add_beam(scene, (wP[0], gP + 0.26, wP[2]), (wP[0], gP + 1.08, wP[2]), 0.05, 0.07, "PaddockWhiteDE")
    scene.register_collision_box("reithalle_main_col", "building", cx, cz, L - 1.8, W - 1.2, math.degrees(yaw), gmin, 11.5)
    return y_hi


# ---------------------------------------------------------------------------
# Lightweight street furniture (replaces heavy detail-mesh props to free vertex budget)
# ---------------------------------------------------------------------------

def add_timber_bench(scene, wx, wz, yaw=0.0, length=1.75):
    """German park bench: 2 cast-iron end frames, slatted timber seat & backrest (~96 verts)."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    ca, sa = math.cos(yaw), math.sin(yaw)
    nx, nz = -sa, ca  # local forward (seat faces +normal)

    def l2w(lx, ly, lz):
        return (wx + lx * ca + lz * nx, ly, wz + lx * sa + lz * nz)

    hl = length * 0.5
    # cast-iron end frames
    for sgn in (-1.0, 1.0):
        lx = sgn * (hl - 0.16)
        add_box8(scene, *l2w(lx, 0, 0.0)[0:3:2], gy - 0.18, gy + 0.44, 0.07, 0.48, "FurnDE_AnthraciteSteel", yaw=yaw)
        p0 = l2w(lx, gy + 0.42, -0.20)
        p1 = l2w(lx, gy + 0.86, -0.34)
        add_beam(scene, p0, p1, 0.06, 0.06, "FurnDE_AnthraciteSteel")
    # seat slats (4)
    for k in range(4):
        lz = -0.21 + k * 0.135
        p0 = l2w(-hl, gy + 0.45, lz)
        p1 = l2w(hl, gy + 0.45, lz)
        add_beam(scene, p0, p1, 0.105, 0.035, "TimberLightDE")
    # backrest slats (3)
    for k in range(3):
        yy = gy + 0.56 + k * 0.115
        lz = -0.24 - k * 0.032
        p0 = l2w(-hl, yy, lz)
        p1 = l2w(hl, yy, lz)
        add_beam(scene, p0, p1, 0.095, 0.032, "TimberLightDE")


def add_drop_bollard(scene, wx, wz, yaw=0.0, style="drop_post"):
    """Compact German drop-post / StVO bollard (~24 verts instead of 456)."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    add_box8(scene, wx, wz, gy - 0.22, gy + 0.88, 0.105, 0.105, "FurnDE_AnthraciteSteel", yaw=yaw)
    add_box8(scene, wx, wz, gy + 0.88, gy + 0.96, 0.115, 0.115, "FurnDE_WhiteReflective", yaw=yaw)
    add_box8(scene, wx, wz, gy + 0.58, gy + 0.68, 0.112, 0.112, "FurnDE_RedReflective", yaw=yaw)


def add_pole_bin_compact(scene, wx, wz, yaw=0.0):
    """Pole-mounted litter bin (~64 verts) at junction nodes."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    add_box8(scene, wx, wz, gy - 0.15, gy + 1.02, 0.07, 0.07, "GalvSteelDE", yaw=yaw)
    add_box8(scene, wx, wz, gy + 0.48, gy + 0.95, 0.33, 0.33, "FurnDE_AnthraciteSteel", yaw=yaw, skip_bottom=False)
    add_box8(scene, wx, wz, gy + 0.95, gy + 1.01, 0.37, 0.37, "RedSteelDE", yaw=yaw, skip_bottom=False)


# ---------------------------------------------------------------------------
# Cycle 3 per-block hedge/fence/zebra tables & orchestrator
# ---------------------------------------------------------------------------

C3_HEDGE_RUNS = {
    "w1": [
        ((1507.8, -9632.2), (1525.3, -9636.1), 1.12, 0.80, 702),
        ((1513.7, -9642.3), (1531.3, -9646.2), 1.06, 0.76, 703),
        ((1693.6, -9672.2), (1711.2, -9677.5), 1.10, 0.80, 704),
        ((1699.4, -9683.7), (1717.3, -9687.5), 1.08, 0.78, 705),
    ],
    "w1b": [
        ((1854.7, -9586.8), (1869.3, -9598.6), 1.08, 0.78, 706),
        ((1731.1, -9681.6), (1747.0, -9685.0), 1.10, 0.80, 707),
        ((1759.1, -9677.8), (1772.7, -9690.7), 1.08, 0.78, 708),
        ((1798.7, -9686.9), (1812.7, -9700.2), 1.08, 0.78, 709),
    ],
    "w2a": [
        ((1895.4, -9602.1), (1908.6, -9603.9), 1.06, 0.78, 711),
        ((1930.0, -9607.5), (1945.7, -9610.5), 1.10, 0.80, 712),
        ((1953.5, -9779.9), (1941.9, -9776.7), 1.08, 0.78, 713),
        ((1951.9, -9749.6), (1937.4, -9757.8), 1.10, 0.80, 714),
        ((1887.4, -9718.5), (1903.2, -9722.0), 1.08, 0.78, 715),
    ],
    "w2b": [
        ((1978.0, -9596.3), (1975.3, -9613.5), 1.08, 0.78, 721),
        ((2072.5, -9808.8), (2056.8, -9805.0), 1.10, 0.80, 722),
        ((2049.0, -9803.1), (2033.4, -9799.4), 1.08, 0.78, 723),
        ((2021.7, -9796.6), (2006.1, -9792.7), 1.08, 0.78, 724),
        ((2074.6, -9676.6), (2061.8, -9687.0), 1.08, 0.78, 725),
    ],
    "w3": [
        ((2106.2, -9640.1), (2110.6, -9658.3), 1.08, 0.78, 731),
        ((2203.8, -9752.4), (2220.8, -9760.2), 1.10, 0.80, 732),
        ((2142.7, -9592.1), (2154.4, -9603.2), 1.06, 0.76, 733),
        ((2166.8, -9628.0), (2178.7, -9639.2), 1.08, 0.78, 734),
        ((2190.2, -9613.6), (2205.6, -9605.0), 1.08, 0.78, 735),
    ],
    "w3b": [
        ((2238.9, -9583.6), (2251.7, -9572.7), 1.08, 0.78, 736),
        ((2261.9, -9576.7), (2271.9, -9562.9), 1.08, 0.78, 737),
        ((2283.4, -9742.7), (2265.1, -9744.2), 1.10, 0.80, 738),
        ((2287.9, -9749.4), (2299.4, -9760.9), 1.08, 0.78, 739),
    ],
    "e1n": [
        ((2546.9, -10436.8), (2563.7, -10435.8), 1.08, 0.78, 741),
        ((2574.7, -10445.0), (2590.8, -10444.1), 1.08, 0.78, 742),
    ],
    "e1": [
        ((2514.7, -10200.8), (2510.1, -10183.1), 1.10, 0.80, 743),
        ((2521.9, -10189.7), (2515.9, -10172.5), 1.08, 0.78, 744),
        ((2501.3, -10157.5), (2498.0, -10139.4), 1.08, 0.78, 745),
        ((2506.0, -10117.4), (2523.8, -10112.3), 1.10, 0.80, 746),
        ((2516.6, -10123.5), (2534.2, -10118.0), 1.08, 0.78, 747),
    ],
    "e2n": [
        ((2589.0, -10016.6), (2573.3, -10012.8), 1.08, 0.78, 751),
        ((2567.3, -10007.3), (2566.2, -9991.0), 1.08, 0.78, 752),
        ((2591.0, -9957.0), (2575.1, -9960.6), 1.08, 0.78, 753),
        ((2559.5, -10016.0), (2547.9, -10025.0), 1.10, 0.80, 754),
    ],
    "e2s": [
        ((2416.8, -9805.6), (2410.4, -9820.8), 1.08, 0.78, 755),
        ((2556.2, -9907.3), (2568.2, -9892.9), 1.08, 0.78, 756),
        ((2538.2, -9842.3), (2536.4, -9826.3), 1.08, 0.78, 757),
        ((2535.5, -9818.4), (2533.2, -9802.0), 1.08, 0.78, 758),
    ],
    "e3n": [
        ((2547.1, -9681.7), (2537.0, -9694.1), 1.08, 0.78, 761),
        ((2518.1, -9719.8), (2507.3, -9726.2), 1.06, 0.76, 762),
        ((2588.8, -9731.6), (2572.6, -9732.4), 1.08, 0.78, 763),
    ],
    "e3s": [
        ((2572.8, -9650.9), (2566.0, -9659.2), 1.08, 0.78, 771),
        ((2528.5, -9587.0), (2511.7, -9583.0), 1.08, 0.78, 772),
        ((2502.7, -9583.5), (2486.1, -9581.3), 1.08, 0.78, 773),
    ],
}

C3_FENCE_RUNS = {
    "w1": [
        ((1560.0, -9625.5), (1577.5, -9630.2), "wood", 1.05),
        ((1614.0, -9620.5), (1630.0, -9624.2), "chainlink", 1.18),
        ((1708.0, -9674.2), (1719.0, -9677.6), "picket", 1.02),
    ],
    "w1b": [
        ((1858.5, -9590.5), (1872.5, -9600.5), "wood", 1.05),
        ((1735.0, -9688.5), (1750.5, -9692.0), "picket", 1.00),
        ((1763.0, -9685.0), (1777.0, -9696.5), "chainlink", 1.18),
        ((1803.0, -9694.5), (1817.5, -9704.5), "wood", 1.05),
    ],
    "w2a": [
        ((1888.5, -9602.6), (1906.5, -9605.6), "wood", 1.05),
        ((1933.5, -9610.6), (1948.5, -9613.4), "chainlink", 1.18),
        ((1955.5, -9762.0), (1944.5, -9759.2), "picket", 1.00),
        ((1949.5, -9750.4), (1939.5, -9755.6), "wood", 1.05),
    ],
    "w2b": [
        ((1971.5, -9600.0), (1969.8, -9612.0), "picket", 1.02),
        ((2075.5, -9809.5), (2060.5, -9805.8), "wood", 1.05),
        ((2050.5, -9804.0), (2037.0, -9800.6), "chainlink", 1.18),
        ((2075.5, -9674.5), (2064.5, -9684.0), "wood", 1.05),
    ],
    "w3": [
        ((2103.5, -9643.5), (2107.5, -9658.0), "wood", 1.05),
        ((2213.5, -9760.5), (2225.0, -9766.0), "chainlink", 1.18),
        ((2141.0, -9595.5), (2150.5, -9604.4), "picket", 1.00),
        ((2164.0, -9627.0), (2174.5, -9636.5), "wood", 1.05),
        ((2175.0, -9609.5), (2192.0, -9600.5), "picket", 1.00),
    ],
    "w3b": [
        ((2240.5, -9580.5), (2253.5, -9570.0), "wood", 1.05),
        ((2263.5, -9574.0), (2274.5, -9560.5), "picket", 1.00),
        ((2281.5, -9746.0), (2267.5, -9747.5), "chainlink", 1.18),
    ],
    "e1n": [
        ((2548.5, -10439.5), (2564.0, -10438.6), "wood", 1.05),
        ((2576.0, -10447.5), (2589.5, -10446.6), "picket", 1.00),
    ],
    "e1": [
        ((2516.5, -10195.0), (2512.5, -10181.0), "picket", 1.00),
        ((2523.5, -10183.5), (2518.5, -10169.0), "wood", 1.05),
        ((2503.0, -10152.5), (2500.0, -10137.5), "chainlink", 1.18),
        ((2516.0, -10122.0), (2530.5, -10118.0), "wood", 1.05),
    ],
    "e2n": [
        ((2571.0, -10014.5), (2560.5, -10018.0), "wood", 1.05),
        ((2569.5, -10004.0), (2569.0, -9993.0), "picket", 1.00),
        ((2588.5, -9959.0), (2577.0, -9962.0), "chainlink", 1.18),
    ],
    "e2s": [
        ((2419.5, -9808.5), (2413.5, -9823.0), "wood", 1.05),
        ((2555.0, -9911.0), (2565.5, -9899.0), "picket", 1.00),
        ((2539.5, -9840.0), (2538.0, -9827.0), "wood", 1.05),
        ((2536.8, -9816.0), (2535.0, -9804.0), "chainlink", 1.18),
    ],
    "e3n": [
        ((2549.5, -9678.5), (2540.5, -9689.0), "picket", 1.00),
        ((2520.0, -9718.0), (2510.0, -9723.8), "wood", 1.05),
        ((2587.0, -9734.5), (2574.0, -9735.2), "chainlink", 1.18),
    ],
    "e3s": [
        ((2575.5, -9650.0), (2567.5, -9658.5), "picket", 1.00),
        ((2526.5, -9584.5), (2512.5, -9581.0), "wood", 1.05),
        ((2500.5, -9580.0), (2488.0, -9578.2), "chainlink", 1.18),
    ],
}

C3_ZEBRAS = {
    "w1": [(1690.0, -9884.0, 55.1, 3.5, 2.8)],
    "w1b": [(1730.0, -9845.0, 42.2, 3.5, 2.8)],
    "w2a": [(1910.0, -9608.0, 170.4, 3.0, 2.6), (1800.0, -9701.0, 166.3, 3.0, 2.6)],
    "w2b": [(1986.5, -9738.3, 33.9, 4.0, 2.8), (1990.0, -9746.0, 33.9, 4.5, 2.8)],
    "w3": [(2125.8, -9574.0, 78.6, 3.5, 2.8), (2134.0, -9593.5, 141.5, 2.8, 2.8), (2330.0, -9788.0, 137.2, 3.0, 2.6)],
    "e1": [(2520.0, -10195.0, 109.2, 3.0, 2.6), (2505.0, -10125.0, 17.6, 3.0, 2.6)],
    "e2s": [(2358.0, -9812.0, 134.7, 2.8, 2.8), (2363.0, -9817.0, 134.7, 2.8, 2.8)],
    "e3n": [(2525.0, -9705.0, 57.9, 3.0, 2.6), (2420.0, -9782.0, 38.3, 3.0, 2.6)],
    "e3s": [(2532.0, -9590.0, 120.3, 3.0, 2.6)],
}


def add_c3_block_details(scene, key, rect, bld_polys, streets_osm, bbox):
    """Add Cycle 3 details per sub-block: steep-lane curb chunks, compact long hedges,
    garden fences, conforming RM_ZebraWhiteDE crosswalks."""
    stats = {"hedges": 0, "fences": 0, "chunks": 0, "zebra_quads": 0}
    stats["chunks"] = add_steep_curb_chunks(scene, streets_osm, rect, bld_polys, max_chunks=4, chunk_len=7.0, bbox=bbox)
    for (a, b, hgt, wd, sd) in C3_HEDGE_RUNS.get(key, []):
        if add_compact_hedge(scene, [a, b], height=hgt, width=wd, seed=sd):
            stats["hedges"] += 1
    for (a, b, style, hgt) in C3_FENCE_RUNS.get(key, []):
        if add_garden_fence(scene, [a, b], style=style, height=hgt, seed=int(a[0] * 3 + b[1])):
            stats["fences"] += 1
    for (zx, zz, rdg, hs, wd) in C3_ZEBRAS.get(key, []):
        stats["zebra_quads"] += add_rm_zebra_conf(scene, zx, zz, rdg, hs, width=wd, subdiv=4)
    return stats
